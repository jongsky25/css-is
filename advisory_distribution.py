"""Frozen advisory issuance using Documents jobs/dispatch records and existing mail."""
import json
import re
import uuid

import advisory
import advisory_workflow as aw
import advisory_review as review
import documents as d
import documents_jobs as jobs
import documents_permissions as p
from documents_storage import rows, transaction, event
import storage as st
import tzutil as tz
import work

ACTIONS={'issue','retry_delivery','delivery_no_effect','delivery_accepted','publish','unpublish','revise_issued','cancel_issued','grant_release','revoke_release'}


def can_issue(conn,user,record):
    """The preparer, their section team (the advisory's editors), or a Records officer they allowed.
    Everyone else can read an approved advisory but not issue it (owner decision, Dec 16, 2026)."""
    user=p.actor(conn,user)
    if user['id']==record['initiator_id']:return True
    if conn.execute("SELECT 1 FROM document_access WHERE document_id=? AND user_id=? AND source='advisory_editor'",
                    (record['document_id'],user['id'])).fetchone():return True
    return p.has_role(conn,user,'records',record['unit_id']) and bool(conn.execute(
        "SELECT 1 FROM document_access WHERE document_id=? AND user_id=? AND source='advisory_release'",(record['document_id'],user['id'])).fetchone())


def latest(conn,aid):
    found=rows(conn,'SELECT * FROM advisory_issue WHERE advisory_id=? ORDER BY id DESC LIMIT 1',(aid,))
    return found[0] if found else None


def live(conn,issue):
    return not conn.execute("SELECT 1 FROM advisory_issue_action WHERE issue_id=? AND action IN ('cancelled','superseded')",(issue['id'],)).fetchone()


def recipients(conn,record):
    roster=[];missing=[];addresses=set(record['payload']['external'])
    if record['payload']['audience'] in ('internal','both'):
        for person in rows(conn,'''SELECT a.id,a.username,r.email FROM admin_user a LEFT JOIN resource_person r ON r.id=a.rp_id
            WHERE a.active=1 AND (a.rp_id IS NULL OR (r.is_internal=1 AND r.archived_at IS NULL)) ORDER BY a.id'''):
            address=(person['email'] or person['username'] or '').strip().casefold()
            valid=bool(len(address)<=254 and re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+',address))
            roster.append({'id':person['id'],'address':address if valid else None})
            if valid:addresses.add(address)
            else:missing.append({'id':person['id'],'name':person['username']})
    return sorted(addresses),missing,roster


def preview(conn,user,aid):
    record=aw.get_visible(conn,user,aid);d.require(can_issue(conn,user,record))
    doc=d.raw(conn,record['document_id']);packet=review.require_current(conn,doc)
    if doc['status']!='approved' or doc['approved_version']!=packet['version_id']:
        raise ValueError('Director approval of the current revision is required before issuance.')
    approved=conn.execute('''SELECT 1 FROM advisory_decision a JOIN document_review r ON r.id=a.review_id
        WHERE a.packet_id=? AND a.stage='director' AND r.decision='approved' AND r.version_id=?''',(packet['id'],packet['version_id'])).fetchone()
    if not approved:raise d.Conflict('Director approval is missing for this exact packet.')
    if conn.execute('SELECT 1 FROM advisory_issue WHERE advisory_id=? AND revision_id=?',(aid,record['current_revision'])).fetchone():
        raise ValueError('This revision was already issued. Save a changed revision before issuing a replacement.')
    addresses,missing,roster=recipients(conn,record)
    pdf=aw.artifact(conn,user,aid,record['current_revision'],'pdf')
    snapshot={'revision':record['revision'],'revision_id':record['current_revision'],'packet':packet['id'],
              'addresses':addresses,'missing':missing,'roster':roster,'pdf_hash':aw.digest(pdf)}
    return {'record':record,'packet':packet,'recipients':addresses,'missing':missing,'roster':roster,
            'pdf_hash':snapshot['pdf_hash'],'confirmation':aw.digest(aw.encoded(snapshot))}


def _queue(conn,user,record,issue,recipient):
    operation=str(uuid.uuid4())
    payload={'advisory_issue_id':issue['id'],'recipients':[recipient],'channel':'direct_email',
             'fingerprint':issue['pdf_hash'],'sender':'configured Office Connect mail transport'}
    conn.execute('INSERT INTO document_job(id,document_id,actor_id,kind,version_id,payload_json,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)',
        (operation,record['document_id'],user['id'],'dispatch',issue['version_id'],aw.encoded(payload),tz.now_iso(),tz.now_iso()))
    conn.execute('INSERT INTO advisory_delivery VALUES (?,?,?)',(operation,issue['id'],recipient))
    return operation


def issue_action(conn,user,issue,action,reason):
    conn.execute('INSERT INTO advisory_issue_action(issue_id,actor_id,action,reason,created_at) VALUES (?,?,?,?,?)',
                 (issue['id'],user['id'],action,reason,tz.now_iso()))


def _stop(conn,user,issue,action,reason):
    if conn.execute("SELECT 1 FROM document_job j JOIN advisory_delivery a ON a.job_id=j.id WHERE a.issue_id=? AND j.state IN ('running','unknown')",(issue['id'],)).fetchone():
        raise d.Conflict('Confirm uncertain or running delivery outcomes before cancelling or superseding this issue.')
    conn.execute("UPDATE document_job SET state='cancelled',recovery_blocked=1 WHERE state='pending' AND id IN (SELECT job_id FROM advisory_delivery WHERE issue_id=?)",(issue['id'],))
    issue_action(conn,user,issue,action,reason)


def mutate_in_transaction(conn,user,record,doc,action,data,reason):
    """Called by the shared advisory idempotent action transaction."""
    d.require(can_issue(conn,user,record))
    if action in ('grant_release','revoke_release'):
        d.require(user['id']==record['initiator_id'])
        target=st.get_admin_user_by_id(conn,int(data.get('target_id') or 0))
        if not target:raise ValueError('Choose an existing staff account.')
        if action=='grant_release':
            target=p.actor(conn,target)
            d.require(p.has_role(conn,target,'records',record['unit_id']),'Choose an account with an existing scoped Records officer grant.')
            conn.execute("INSERT OR IGNORE INTO document_access VALUES (?,?,'advisory_release')",(doc['id'],target['id']))
        else:conn.execute("DELETE FROM document_access WHERE document_id=? AND user_id=? AND source='advisory_release'",(doc['id'],target['id']))
        return review._finish(conn,user,doc,action,reason,{},record,target_id=target['id'])[1]
    if action=='issue':
        planned=preview(conn,user,record['id'])
        if data.get('confirmation')!=planned['confirmation']:raise d.Conflict('The approved copy or the list of people changed since you opened this page. Open "Issue the advisory" again and check the list.')
        if planned['missing'] and data.get('ack_missing')!='1':raise ValueError('Tick the box to confirm you understand some staff will not get an email.')
        if not planned['recipients']:raise ValueError('There is no one to email. Check who the advisory is for before issuing.')
        previous=latest(conn,record['id'])
        if previous and live(conn,previous):_stop(conn,user,previous,'superseded',reason)
        iid=conn.execute('''INSERT INTO advisory_issue(id,advisory_id,revision_id,packet_id,version_id,actor_id,issued_at,
            audience,recipients_json,missing_json,roster_json,pdf_hash,supersedes_id) VALUES (MAX(COALESCE((SELECT MAX(id) FROM advisory_issue),0),
            COALESCE((SELECT MAX(last_issue_id) FROM advisory_retired),0))+1,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (record['id'],record['current_revision'],planned['packet']['id'],planned['packet']['version_id'],user['id'],tz.now_iso(),
             record['payload']['audience'],aw.encoded(planned['recipients']),aw.encoded(planned['missing']),aw.encoded(planned['roster']),
             planned['pdf_hash'],previous['id'] if previous else None)).lastrowid
        issued=latest(conn,record['id'])
        for recipient in planned['recipients']:_queue(conn,user,record,issued,recipient)
        # Publication never silently advances to a newly issued revision.
        if previous:conn.execute('UPDATE advisory_publication SET issue_id=NULL,actor_id=?,updated_at=? WHERE advisory_id=?',(user['id'],tz.now_iso(),record['id']))
        issue_action(conn,user,issued,'issued',reason)
        return review._finish(conn,user,doc,'issued',reason,{'status':'issued'},record,issue_id=iid,recipient_count=len(planned['recipients']))[1]
    issued=latest(conn,record['id'])
    if not issued:raise ValueError('Issue an approved advisory first.')
    if action in ('retry_delivery','delivery_no_effect','delivery_accepted'):
        operation=str(data.get('job_id') or '')
        found=rows(conn,'''SELECT j.*,a.recipient,a.issue_id FROM document_job j JOIN advisory_delivery a ON a.job_id=j.id
            JOIN advisory_issue i ON i.id=a.issue_id WHERE j.id=? AND i.advisory_id=?''',(operation,record['id']))
        if not found:raise ValueError('Choose a delivery attempt for this advisory.')
        job=found[0];target=rows(conn,'SELECT * FROM advisory_issue WHERE id=?',(job['issue_id'],))[0]
        if jobs.active(job):raise d.Conflict('This delivery is still running.')
        if action=='retry_delivery':
            if not live(conn,target) or job['state'] not in ('failed','confirmed_no_effect'):raise ValueError('Retry only a confirmed failed delivery of a current issue.')
            newer=conn.execute('SELECT 1 FROM advisory_delivery a JOIN document_job j ON j.id=a.job_id WHERE a.issue_id=? AND a.recipient=? AND j.rowid>(SELECT rowid FROM document_job WHERE id=?)',(target['id'],job['recipient'],operation)).fetchone()
            if newer:raise ValueError('Use the latest attempt for this recipient.')
            _queue(conn,user,record,target,job['recipient'])
        else:
            if job['state'] not in ('unknown','running'):raise ValueError('Only uncertain delivery needs an evidenced outcome.')
            if action=='delivery_accepted':_record_dispatch(conn,user,record,target,job,'accepted',reason)
            conn.execute("UPDATE document_job SET state=?,recovery_blocked=1,lease_owner=NULL,lease_until=NULL,result_json=?,updated_at=? WHERE id=?",
                ('confirmed' if action=='delivery_accepted' else 'confirmed_no_effect',aw.encoded({'evidence':reason}),tz.now_iso(),operation))
        return review._finish(conn,user,doc,action,reason,{},record,job_id=operation,issue_id=target['id'])[1]
    if not live(conn,issued):raise ValueError('This issue has been cancelled or superseded.')
    if action in ('publish','unpublish'):
        if action=='publish' and issued['audience']=='internal':raise ValueError('Internal-only advisories cannot be published publicly.')
        if action=='publish' and not record.get('event_id'):raise ValueError('A general advisory has no public activity page to show it on.')
        if data.get('issue_id')!=str(issued['id']):raise d.Conflict('Confirm the exact issued version before changing publication.')
        conn.execute('''INSERT INTO advisory_publication VALUES (?,?,?,?) ON CONFLICT(advisory_id) DO UPDATE
            SET issue_id=excluded.issue_id,actor_id=excluded.actor_id,updated_at=excluded.updated_at''',
            (record['id'],issued['id'] if action=='publish' else None,user['id'],tz.now_iso()))
        issue_action(conn,user,issued,action,reason)
        return review._finish(conn,user,doc,action,reason,{},record,issue_id=issued['id'])[1]
    if action=='revise_issued':
        d.require(user['id']==record['initiator_id'])
        if doc['status']!='issued':raise ValueError('There is already a replacement draft in progress.')
        return review._finish(conn,user,doc,'replacement_started',reason,{'status':'draft','approved_version':None,'signed_version':None,'reviewer_id':None},record,issue_id=issued['id'])[1]
    if action=='cancel_issued':
        _stop(conn,user,issued,'cancelled',reason)
        # Everyone the issued copy was (or may have been) sent to is told it is cancelled; copies never sent are not.
        for (recipient,) in conn.execute('''SELECT DISTINCT a.recipient FROM advisory_delivery a JOIN document_job j ON j.id=a.job_id
                WHERE a.issue_id=? AND j.state NOT IN ('pending','cancelled') ORDER BY a.recipient''',(issued['id'],)).fetchall():
            conn.execute('INSERT OR IGNORE INTO advisory_cancel_notice(issue_id,recipient,reason,created_at) VALUES (?,?,?,?)',
                         (issued['id'],recipient,reason or '',tz.now_iso()))
        conn.execute('''INSERT INTO advisory_publication VALUES (?,NULL,?,?) ON CONFLICT(advisory_id)
            DO UPDATE SET issue_id=NULL,actor_id=excluded.actor_id,updated_at=excluded.updated_at''',(record['id'],user['id'],tz.now_iso()))
        return review._finish(conn,user,doc,'issue_cancelled',reason,{'status':'cancelled','approved_version':None},record,issue_id=issued['id'])[1]
    raise ValueError('Choose an issuance action.')


def _record_dispatch(conn,user,record,issue,job,outcome,evidence):
    did=conn.execute('''INSERT INTO document_dispatch(document_id,version_id,operation_id,actor_id,channel,sender,evidence,created_at)
        VALUES (?,?,?,?,?,?,?,?)''',(record['document_id'],issue['version_id'],job['id'],user['id'],'direct_email',
        'configured Office Connect mail transport',evidence,tz.now_iso())).lastrowid
    conn.execute('INSERT INTO document_dispatch_recipient(dispatch_id,recipient,outcome,evidence) VALUES (?,?,?,?)',(did,job['recipient'],outcome,evidence))
    event(conn,record['document_id'],user,'advisory_delivery_recorded',{'issue_id':issue['id'],'dispatch_id':did,'job_id':job['id'],'outcome':outcome})


def pdf_text(pdf):
    """The words printed on the issued PDF, so the email can never disagree with the official copy (owner decision,
    Dec 16, 2026). Empty when the PDF has no readable text."""
    try:
        import io
        from pypdf import PdfReader
        text='\n'.join((page.extract_text() or '') for page in PdfReader(io.BytesIO(pdf)).pages[:4])
    except Exception:
        return ''
    lines=[' '.join(line.split()) for line in text.splitlines()]
    text=re.sub(r'\n{3,}','\n\n','\n'.join(lines)).strip()
    return text[:4000]


def issued_on(issued_at):
    from datetime import datetime
    try:
        when=datetime.fromisoformat(issued_at)
    except (TypeError,ValueError):
        return issued_at or ''
    return f"{when.day} {when:%B %Y}"


def issued_message(conn,record,issue,pdf,image=True):
    """Subject, text and HTML for the issued advisory every recipient gets (owner decision, Dec 16, 2026): its number
    and title, the date, the words on the official copy, and the PDF and image attached. No sign-in link: outside
    partners get it too."""
    import mailer
    from mailer import _e
    details=json.loads(record.get('details_json') or '{}')
    subject_row=conn.execute('SELECT subject FROM document WHERE id=?',(record['document_id'],)).fetchone()
    title=details.get('title') or (subject_row[0] if subject_row else '') or ''
    number=record['number']
    heading=f"Advisory {number}"+(f": {title}" if title else '')
    words=pdf_text(pdf)
    date=issued_on(issue['issued_at'])
    intro=(f"The Bureau of Local Health Systems Development issued this advisory on {date}. "
           +("The official copy is attached as a PDF, with an image you can share." if image else
             "The official copy is attached as a PDF."))
    text=[ 'Good day,','',heading,'',intro]+(['','-'*40,words,'-'*40] if words else [])
    box=(f'<div style="margin:18px 0 0; padding:14px 16px; background:{mailer._BG}; border:1px solid {mailer._BORDER}; '
         f'border-radius:8px; font-family:Arial,Helvetica,sans-serif; font-size:15px; line-height:1.55; color:{mailer._INK}; '
         f'white-space:pre-line;">{_e(words)}</div>') if words else ''
    html=mailer._email_html(greeting='Good day,',heading=heading,intro=_e(intro),extra_html=box)
    return heading[:150],'\n'.join(text),html


def cancellation_message(conn,record,issue,reason):
    """Subject, text and HTML telling a recipient that an advisory they were sent is cancelled. No sign-in link."""
    import mailer
    from mailer import _e
    details=json.loads(record.get('details_json') or '{}')
    subject_row=conn.execute('SELECT subject FROM document WHERE id=?',(record['document_id'],)).fetchone()
    title=details.get('title') or (subject_row[0] if subject_row else '') or ''
    number=record['number']
    heading=f"Cancelled: Advisory {number}"+(f" – {title}" if title else '')
    intro=(f"The Bureau of Local Health Systems Development has cancelled Advisory {number}"
           +(f", “{title}”," if title else '')+f" issued on {issued_on(issue['issued_at'])}. Please disregard it.")
    text=['Good day,','',heading,'',intro]+(['','Reason:','  '+reason] if reason else [])
    box=(f'<div style="margin:18px 0 0; padding:12px 14px; background:{mailer._BG}; border-left:3px solid {mailer._ACCENT}; '
         f'border-radius:4px;"><p style="margin:0 0 6px; font-family:Arial,Helvetica,sans-serif; font-size:13px; '
         f'color:{mailer._SOFT};">Reason</p><p style="margin:0; font-family:Arial,Helvetica,sans-serif; font-size:15px; '
         f'line-height:1.5; color:{mailer._INK}; white-space:pre-line;">{_e(reason)}</p></div>') if reason else ''
    html=mailer._email_html(greeting='Good day,',heading=heading,intro=_e(intro),extra_html=box)
    return heading[:150],'\n'.join(text),html


def deliver_cancellations(conn,dry_run=False):
    """Send pending cancellation emails under the advisory email switch. Each address once; an uncertain send is
    left 'unknown' for a person to check, never resent automatically."""
    import mailer
    from send_reminders import _send
    if not review.sending_allowed(conn) or not st.email_feature_enabled(conn,'document_dispatch'):
        return 0
    pending=rows(conn,"SELECT * FROM advisory_cancel_notice WHERE state='pending' ORDER BY id")
    if dry_run or not pending:
        return len(pending) if dry_run else 0
    if not mailer.email_configured():
        return 0                          # stays pending until mail is set up
    sent=0
    for notice in pending:
        with transaction(conn):
            if not conn.execute("UPDATE advisory_cancel_notice SET state='sending' WHERE id=? AND state='pending'",(notice['id'],)).rowcount:
                continue
        issue=rows(conn,'SELECT * FROM advisory_issue WHERE id=?',(notice['issue_id'],))[0]
        record=rows(conn,'SELECT * FROM advisory_record WHERE id=?',(issue['advisory_id'],))[0]
        try:
            subject,body,html=cancellation_message(conn,record,issue,notice['reason'])
            state='sent' if _send(conn,'document_dispatch',notice['recipient'],subject,body,html=html).get('sent') else 'unknown'
        except Exception:
            state='unknown'
        conn.execute('UPDATE advisory_cancel_notice SET state=?,sent_at=?,error=? WHERE id=?',
                     (state,tz.now_iso() if state=='sent' else None,'' if state=='sent' else 'Delivery needs review.',notice['id']))
        conn.commit()
        sent+=state=='sent'
    return sent


def execute(conn,operation,*,token,reconcile=False):
    """One recipient per durable claim; no transport retry after uncertain execution."""
    import mailer
    with transaction(conn):
        job=jobs.owned(conn,operation,token)
        delivery=rows(conn,'SELECT * FROM advisory_delivery WHERE job_id=?',(operation,))[0]
        issue=rows(conn,'SELECT * FROM advisory_issue WHERE id=?',(delivery['issue_id'],))[0]
        record=aw.for_document(conn,job['document_id']);user=p.actor(conn,{'id':job['actor_id']})
        if reconcile:
            jobs.failed(conn,operation,token,'unknown',blocked=True,note='Check the mail service and record accepted or confirmed no effect. Do not resend an uncertain delivery.')
            return {'state':'unknown'}
        if not live(conn,issue):
            jobs.failed(conn,operation,token,'failed',blocked=True,note='This issue is cancelled or superseded.');return {'state':'failed'}
        d.get(conn,user,job['document_id']);d.require(can_issue(conn,user,record));work.writable(conn)
        if not review.sending_allowed(conn) or not st.email_feature_enabled(conn,'document_dispatch'):
            raise ValueError('Advisory emails are switched off.')
        if not mailer.email_configured():
            jobs.failed(conn,operation,token,'failed',blocked=True,note='Email transport is not configured.');return {'state':'failed'}
        pdf=aw.artifact(conn,user,record['id'],issue['revision_id'],'pdf')
        if aw.digest(pdf)!=issue['pdf_hash'] or job['version_id']!=issue['version_id']:raise d.Conflict('The issued PDF is unavailable.')
        try:png=aw.artifact(conn,user,record['id'],issue['revision_id'],'png')
        except ValueError:png=None            # an older advisory with no saved image still goes out with its PDF
        subject,body,html=issued_message(conn,record,issue,pdf,image=bool(png))
        job.update(delivery)
        conn.execute("UPDATE document_job SET state='running',updated_at=? WHERE id=?",(tz.now_iso(),operation))
    try:
        from send_reminders import _send
        attachments=[(advisory.filename(record['number'],'pdf'),'application/pdf',pdf)]
        if png:attachments.append((advisory.filename(record['number'],'png'),'image/png',png))
        result=_send(conn,'document_dispatch',delivery['recipient'],subject,body,html=html,attachments=attachments)
        if not result.get('sent'):raise ValueError('Unconfirmed delivery')
        with transaction(conn):
            jobs.owned(conn,operation,token)
            _record_dispatch(conn,user,record,issue,job,'accepted','Mail transport accepted this recipient and the issued PDF.')
            jobs.completed(conn,operation,token)
        return {'state':'confirmed'}
    except Exception:
        with transaction(conn):jobs.failed(conn,operation,token,'unknown',blocked=True,note='Mail outcome is uncertain. Check the service before recording an outcome; do not resend.')
        return {'state':'unknown'}


def public_artifact(conn,event_id,fmt):
    record=aw.for_event(conn,event_id)
    publication=conn.execute('SELECT issue_id FROM advisory_publication WHERE advisory_id=?',(record['id'],)).fetchone()
    if publication is None:return aw.existing_public(conn,event_id,fmt)
    if not publication[0]:raise ValueError('This advisory is not published.')
    issue=rows(conn,'SELECT * FROM advisory_issue WHERE id=?',(publication[0],))[0]
    if not live(conn,issue) or issue['audience']=='internal':raise ValueError('This advisory is not published.')
    artifact=rows(conn,'SELECT * FROM advisory_artifact WHERE revision_id=? AND format=?',(issue['revision_id'],fmt))
    if not artifact or aw.digest(artifact[0]['data'])!=artifact[0]['sha256']:raise ValueError('This advisory is unavailable.')
    return artifact[0]['data']


def screen(conn,user,record):
    allowed=can_issue(conn,user,record);issues=rows(conn,'SELECT * FROM advisory_issue WHERE advisory_id=? ORDER BY id DESC',(record['id'],))
    for issued in issues:
        issued['live']=live(conn,issued);issued['missing']=json.loads(issued['missing_json']) if allowed else []
        issued['deliveries']=rows(conn,'''SELECT a.job_id,a.recipient,j.state,j.recovery_note,j.lease_until,
            NOT EXISTS(SELECT 1 FROM advisory_delivery newer JOIN document_job n ON n.id=newer.job_id
              WHERE newer.issue_id=a.issue_id AND newer.recipient=a.recipient AND n.rowid>j.rowid) AS latest
            FROM advisory_delivery a JOIN document_job j ON j.id=a.job_id WHERE a.issue_id=? ORDER BY j.rowid DESC''',(issued['id'],)) if allowed else []
    publication=conn.execute('SELECT issue_id FROM advisory_publication WHERE advisory_id=?',(record['id'],)).fetchone()
    releasers=rows(conn,"SELECT u.id,u.username FROM document_access a JOIN admin_user u ON u.id=a.user_id WHERE a.document_id=? AND a.source='advisory_release'",(record['document_id'],))
    can_assign=user['id']==record['initiator_id']
    choices=[person for person in rows(conn,'SELECT id,username FROM admin_user WHERE active=1 ORDER BY username') if can_assign and p.has_role(conn,person,'records',record['unit_id'])]
    choices += [person for person in releasers if person['id'] not in {candidate['id'] for candidate in choices}]
    return {'can_assign':can_assign,'release_choices':choices,'allowed':allowed,'issues':issues,'publication':publication[0] if publication else None,'releasers':releasers}


def issued_for_user(conn,user,before=0):
    # Every signed-in account sees every live issued advisory (owner decision, Dec 1, 2026).
    p.actor(conn,user)
    return rows(conn,f'''SELECT i.id,i.issued_at,i.revision_id,a.number,json_extract(v.payload_json,'$.content.headline') AS subject FROM advisory_issue i
        JOIN advisory_record a ON a.id=i.advisory_id JOIN document d ON d.id=a.document_id
        JOIN advisory_revision v ON v.id=i.revision_id
        WHERE NOT EXISTS(SELECT 1 FROM advisory_issue_action x WHERE x.issue_id=i.id AND x.action IN ('cancelled','superseded'))
        AND (:before=0 OR i.id<:before) ORDER BY i.id DESC LIMIT 31''',{'before':max(0,before)})


def issued_artifact(conn,user,iid,fmt):
    user=p.actor(conn,user)
    found=rows(conn,'SELECT * FROM advisory_issue WHERE id=?',(iid,))
    if not found or fmt not in ('pdf','png'):raise p.Denied('Issued advisory unavailable.')
    issue=found[0];record=aw.for_document(conn,conn.execute('SELECT document_id FROM advisory_record WHERE id=?',(issue['advisory_id'],)).fetchone()[0])
    # Anyone signed in may open a live issued copy; people with Documents access also see withdrawn ones.
    if not live(conn,issue) and not p.can_view(conn,user,d.raw(conn,record['document_id'])):
        raise p.Denied('Issued advisory unavailable.')
    artifact=rows(conn,'SELECT * FROM advisory_artifact WHERE revision_id=? AND format=?',(issue['revision_id'],fmt))[0]
    if aw.digest(artifact['data'])!=artifact['sha256']:raise ValueError('Issued file unavailable.')
    return artifact['data']
