"""Human-confirmed calendar links. Document content never enters calendar audiences.

A link runs both ways once made: the record names its calendar item, and the calendar item lists the
records linked to it, but only to people who may see each record. Linking a calendar item's Google Docs
draft is a person's choice made by registering it (a permanent number is used), never automatic."""
import json
import logging
from datetime import date, timedelta
import storage as st
import office_calendar as oc
import documents as d
import documents_permissions as p
from documents_storage import rows, transaction, event
import tzutil as tz


def candidates(conn,user,doc_id,day):
    d.get(conn,user,doc_id)
    when=date.fromisoformat(day)
    return oc.items_between(conn,user,when-timedelta(days=7),when+timedelta(days=7),scope='blend',layers=['entries','activities'])


def confirm(conn,user,doc_id,revision,day,entry_id=None):
    with transaction(conn):
        user,doc=d.check(conn,user,doc_id,revision)
        d.require(p.can_work(conn,user,doc))
        date.fromisoformat(day)
        old=conn.execute('SELECT entry_id FROM document_calendar WHERE document_id=?',(doc_id,)).fetchone()
        if old:
            raise d.Conflict('A calendar entry is already linked. Reschedule it explicitly in Calendar.')
        if entry_id:
            candidate=st.cal_get(conn,int(entry_id))
            ctx=oc.viewer_context(conn,user)
            d.require(candidate and oc.entry_visible(ctx,candidate,oc.entry_owner_paths(conn,candidate)))
        else:
            # A generic private reminder deliberately contains no document title,
            # number, source URL or sender, even if app access is later revoked.
            entry_id=st.cal_create(conn,'Document follow-up',day,audience='people',people=[(user['id'],'attending')],
                                   by=user['username'],audit_it=False,commit=False)
        conn.execute('INSERT INTO document_calendar VALUES (?,?,?,?)',(doc_id,entry_id,user['id'],tz.now_iso()))
        return d.finish(conn,user,doc,'calendar_confirmed',{'entry_id':entry_id,'day':day})


def _file_id(url):
    from documents_operations import validate_drive_url
    try:
        return validate_drive_url(url)[1] if url else ''
    except ValueError:
        return ''


def prefill(conn,user,entry_id,key):
    """Values for the New document form that register a calendar item's Google Docs draft as an Outgoing draft.
    Raises p.Denied when the item is not visible to this person or has no draft of that kind."""
    import activity_docs
    entry=oc.viewable_entry(conn,user,entry_id)
    if entry is None or entry['status']=='cancelled' or key not in activity_docs.DOCS:
        raise p.Denied('Calendar item or draft unavailable.')
    row=activity_docs.get_rows(conn,entry_id).get(key) or {}
    if not _file_id(row.get('doc_url')):
        raise p.Denied('Draft it in Google Docs first, then register it.')
    label=activity_docs.DOCS[key]['label']
    return {'direction':'OUT','subject':f"{label} - {entry['title']}"[:500],'type':label[:100],
            'drive_url':row['doc_url'],'calendar_entry':str(entry['id']),'calendar_title':entry['title'],
            'document_date':tz.today_local().isoformat()}


def link_registered(conn,user,doc,entry_id):
    """Inside the registration transaction: tie a just-registered record to the calendar item it was drafted from.
    The person must still be able to see the item; a record is linked to one item at most."""
    entry=oc.viewable_entry(conn,user,int(entry_id))
    if entry is None:
        raise p.Denied('The calendar item is no longer available to you. Register without it, or open the item again.')
    if conn.execute('SELECT 1 FROM document_calendar WHERE document_id=?',(doc['id'],)).fetchone():
        raise d.Conflict('A calendar entry is already linked.')
    conn.execute('INSERT INTO document_calendar VALUES (?,?,?,?)',(doc['id'],entry['id'],user['id'],tz.now_iso()))
    event(conn,doc['id'],user,'calendar_confirmed',{'entry_id':entry['id'],'day':entry['start_date'],'from_calendar_draft':True})


def linked_entry(conn,user,doc_id):
    """The calendar item a record is linked to, if this person may see it: {id, title, start_date}, else None."""
    found=conn.execute('SELECT entry_id FROM document_calendar WHERE document_id=?',(doc_id,)).fetchone()
    if not found:
        return None
    entry=oc.viewable_entry(conn,user,found[0])
    return {'id':entry['id'],'title':entry['title'],'start_date':entry['start_date']} if entry else {'id':None}


def event_date_hint(conn,doc_id):
    """The event date the Inbox read from the email of an incoming invitation or notice of meeting, or ''."""
    for (labels,) in conn.execute("SELECT labels_json FROM document_intake_email WHERE document_id=? ORDER BY id",(doc_id,)):
        try:
            value=((json.loads(labels or '{}').get('event_date') or {}).get('value') or '')
            return date.fromisoformat(value).isoformat()
        except (ValueError,TypeError,AttributeError):
            continue
    return ''


def for_entry(conn,user,entry):
    """What a calendar item's Documents block shows about registered records, or None when the module is off.
    by_key: for each drafted document, the record registered from it ({'number','url'} when visible, {'hidden':True}
    when one exists that this person may not see). others: other visible records linked to the item.
    Never raises: the calendar page must open regardless."""
    try:
        if not d.enabled(conn):
            return None
        try:
            p.actor(conn,user)
        except p.Denied:
            return None
        import activity_docs
        linked=rows(conn,'''SELECT d.* FROM document_calendar c JOIN document d ON d.id=c.document_id
            WHERE c.entry_id=? AND d.archived_at IS NULL ORDER BY d.id''',(entry['id'],))
        files={}
        for doc in linked:
            files[doc['id']]={r[0] for r in conn.execute('SELECT file_id FROM document_file_version WHERE document_id=?',(doc['id'],)) if r[0]}
        drafts=activity_docs.get_rows(conn,entry['id'])
        by_key,used={},set()
        for key,spec in activity_docs.DOCS.items():
            fid=_file_id((drafts.get(key) or {}).get('doc_url'))
            match=next((doc for doc in linked if fid and fid in files[doc['id']]),None) or \
                next((doc for doc in linked if doc['direction']=='OUT' and doc['type']==spec['label']),None)
            if match:
                used.add(match['id'])
                by_key[key]=({'number':match['number'],'url':f"/documents/{match['id']}",
                              'current':bool(fid) and fid in files[match['id']]}
                             if p.can_view(conn,user,match) else {'hidden':True})
        others=[{'number':doc['number'],'subject':doc['subject'],'url':f"/documents/{doc['id']}"}
                for doc in linked if doc['id'] not in used and p.can_view(conn,user,doc)]
        return {'by_key':by_key,'others':others}
    except Exception:                                    # noqa: BLE001
        logging.getLogger(__name__).warning('Calendar document links unavailable for entry %s',entry.get('id'),exc_info=True)
        return None


ATTACH_NOTE = 'Draft made from the calendar item.'


def draft_reference(conn,doc):
    """The calendar draft's link on a record that has no draft version yet, else ''. Signing needs a draft version."""
    if doc['current_version'] or doc['direction']!='OUT':
        return ''
    if not conn.execute('SELECT 1 FROM document_calendar WHERE document_id=?',(doc['id'],)).fetchone():
        return ''
    found=conn.execute("SELECT url FROM document_file_version WHERE document_id=? AND role='reference' ORDER BY id LIMIT 1",(doc['id'],)).fetchone()
    return found[0] if found else ''


def attach_draft(conn,user,doc_id,adapter=None):
    """Right after a calendar draft is registered, make it the record's draft version so it can be reviewed, approved
    and signed. Drive is asked to confirm the exact version first. Returns '' when attached (or nothing to do), else a
    plain reason; never raises, because the registration itself has already succeeded."""
    try:
        doc=d.get(conn,user,doc_id)
        url=draft_reference(conn,doc)
        if not url:
            return ''
        import documents_operations as ops
        ops.attach(conn,user,doc_id,doc['revision'],url,'material',ATTACH_NOTE,adapter)
        return ''
    except Exception as exc:                             # noqa: BLE001 - the person can attach it on the record
        logging.getLogger(__name__).warning('Calendar draft not attached to document %s: %s',doc_id,type(exc).__name__)
        return 'The draft could not be attached as a version yet. Attach it on the record before review and signing.'
