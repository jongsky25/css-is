"""Document lifecycle. All public writes authenticate and own one immediate transaction.

No module operation sends mail, signs, or reads Drive implicitly. Durable external
operations live in documents_operations; human confirmation gates every transition.
"""
from datetime import datetime, date
from zoneinfo import ZoneInfo
import json
import uuid
import storage as st
import tzutil as tz
import documents_permissions as p
import documents_rules as rules
from documents_storage import rows, transaction, event


class Conflict(ValueError):
    pass


def enabled(conn):
    return st.get_setting(conn, 'documents.enabled', '0') == '1'


def writable(conn):
    if not enabled(conn):
        raise ValueError('Documents is disabled. Existing permitted records remain readable.')


def raw(conn, doc_id):
    found = rows(conn, 'SELECT * FROM document WHERE id=?', (doc_id,))
    return found[0] if found else None


# Actions the record's own state still accepts. mutate() refuses the rest; the record page
# uses fits() so it only offers what would be accepted. Role checks stay with each action.
PENDING_ACTIONS = frozenset({'route_instruction','confirmed_fields','verify','access','receipt','relate','cancel','reopen','deadline'})
FINISHED_ACTIONS = frozenset({'reopen','receipt','relate','history','notice_retry'})
ROUTED_ACTIONS = frozenset({'lead','assign','reevaluate','reconcile','in_action','awaiting_external','close',
                            'review_route','review','directive','milestone','contribution','attach'})


def fits(doc, action):
    """Whether the record's current state accepts this action (not whether this person may take it)."""
    finished = doc['status'] in ('closed','cancelled')
    released = doc['status'] in ('released','awaiting_acknowledgment')
    if action == 'reopen':
        return finished
    if finished:
        return action in FINISHED_ACTIONS
    if doc['instruction_state'] == 'pending' and action in ROUTED_ACTIONS:
        return False
    if action in ('cancel','confirmed_fields','attach'):
        return not released
    if action == 'reconcile':
        return bool(doc['reconcile'])
    if action in ('in_action','awaiting_external'):
        return doc['direction'] == 'IN' and doc['status'] != action
    if action == 'review_route':
        return doc['direction'] == 'OUT' and not released
    if action == 'acknowledge':
        return released
    return True


def get(conn, user, doc_id):
    doc = raw(conn, doc_id)
    p.require_view(conn, user, doc)
    return doc


def mark_instruction_read(conn, user, doc_id, directive_id):
    with transaction(conn):
        user = p.actor(conn, user)
        get(conn, user, doc_id)
        found = conn.execute('''SELECT 1 FROM document_directive x
            JOIN document_instruction_recipient r ON r.directive_id=x.id
            WHERE x.id=? AND x.document_id=? AND r.user_id=?''',
            (directive_id, doc_id, user['id'])).fetchone()
        require(found, 'This instruction was not addressed to you.')
        conn.execute('''INSERT OR IGNORE INTO document_instruction_read(directive_id,user_id,read_at)
            VALUES (?,?,?)''', (directive_id,user['id'],tz.now_iso()))


UNDO_MINUTES = 15


def _within_undo(stamp):
    try:
        then = datetime.fromisoformat(stamp)
        now = tz.now_local()
        if then.tzinfo is None:
            now = now.replace(tzinfo=None)
        return (now - then).total_seconds() <= UNDO_MINUTES * 60
    except (TypeError, ValueError):
        return False


def unmark_instruction_read(conn, user, doc_id, directive_id):
    """Undo a mistaken "Mark read" shortly after it, for the reader only."""
    with transaction(conn):
        user = p.actor(conn, user)
        get(conn, user, doc_id)
        seen = conn.execute('''SELECT s.read_at FROM document_instruction_read s
            JOIN document_directive x ON x.id=s.directive_id
            WHERE s.directive_id=? AND x.document_id=? AND s.user_id=?''',
            (directive_id, doc_id, user['id'])).fetchone()
        require(seen, 'This instruction is not marked read by you.')
        if not _within_undo(seen[0]):
            raise ValueError(f'Marking read can be undone only within {UNDO_MINUTES} minutes.')
        conn.execute('DELETE FROM document_instruction_read WHERE directive_id=? AND user_id=?',
                     (directive_id, user['id']))


def list_visible(conn, user, query='', queue='all', *, snippets=True):
    """Complete permitted set for exports and callers that require every record."""
    import documents_registry
    return documents_registry.list_visible(conn, user, query, queue, snippets=snippets)


def list_page(conn, user, query='', queue='all', **options):
    import documents_registry
    return documents_registry.page(conn, user, query, queue, **options)


def count_visible(conn, user, query='', queue='all'):
    import documents_registry
    return documents_registry.count_visible(conn, user, query, queue)


def instruction_page(conn,user,before=0):
    user=p.actor(conn,user)
    require(p.director(conn,user),'This inbox is for the Director or bureau OIC.')
    # The Director can see preverification records, but restricted records still
    # require explicit access. Filter before LIMIT so page counts reveal no files.
    return rows(conn,"""SELECT d.* FROM document d WHERE instruction_state='pending'
        AND archived_at IS NULL AND canonical_id IS NULL AND status NOT IN ('closed','cancelled')
        AND (?=0 OR d.id<?) AND (visibility<>'restricted' OR EXISTS (
            SELECT 1 FROM document_access a WHERE a.document_id=d.id AND a.user_id=?))
        ORDER BY d.id DESC LIMIT 31""",(before,before,user['id']))


def check(conn, user, doc_id, revision, *, allow_archived=False, allow_advisory=False):
    writable(conn)
    user = p.actor(conn,user)
    doc = get(conn,user,doc_id)
    import advisory_workflow
    if not allow_advisory:
        advisory_workflow.require_unmanaged(conn, doc_id)
    if doc['canonical_id']:
        raise Conflict('This receipt was merged. Open the canonical record.')
    if doc['archived_at'] and not allow_archived:
        raise ValueError('Restore this document before changing it.')
    if conn.execute("SELECT 1 FROM document_job j WHERE document_id=? AND kind IN ('sign','dispatch') AND state IN ('running','unknown') AND (?=0 OR NOT EXISTS (SELECT 1 FROM advisory_delivery a WHERE a.job_id=j.id))", (doc_id,int(allow_advisory))).fetchone():
        raise Conflict('An external operation is running or uncertain. Reconcile its outcome before editing.')
    if doc['revision'] != int(revision):
        raise Conflict(f"This record changed at {doc['updated_at']}; reload revision {doc['revision']} before resubmitting.")
    return user, doc


def set_archived(conn, user, doc_id, revision, archive, note):
    """File or restore a terminal record without changing its workflow status."""
    with transaction(conn):
        user, doc = check(conn, user, doc_id, revision, allow_archived=True)
        require(p.has_role(conn,user,'workflow_admin',doc['unit_id']))
        note = reason(note)
        if archive:
            if doc['archived_at']:
                raise ValueError('This document is already archived.')
            if doc['status'] not in ('closed','cancelled'):
                raise ValueError('Close or cancel the document before archiving it.')
            if conn.execute("SELECT 1 FROM document_job WHERE document_id=? AND state IN ('pending','running','unknown')", (doc_id,)).fetchone():
                raise Conflict('Resolve outstanding external operations before archiving.')
            return finish(conn,user,doc,'archive',{'reason':note},
                          {'archived_at':tz.now_iso(),'archived_by':user['id']})
        if not doc['archived_at']:
            raise ValueError('This document is not archived.')
        return finish(conn,user,doc,'restore',{'reason':note},
                      {'archived_at':None,'archived_by':None})


def reason(value):
    value = str(value or '').strip()
    if not value or len(value)>4000:
        raise ValueError('A reason or evidence (up to 4000 characters) is required.')
    return value


def require(ok, message='You are not authorized for this action.'):
    if not ok:
        raise p.Denied(message)


def active_account(conn, uid):
    return p.actor(conn, {'id':int(uid)})


def setup_operator(conn, user):
    user = p.actor(conn, user)
    require(user['role'] == 'admin', 'Only an active system administrator can perform initial setup.')
    return user


def setup_blocker(conn):
    if (st.get_setting(conn, 'documents.admin_setup_completed', '') or
            conn.execute("SELECT 1 FROM document_role_grant WHERE role='grant_admin' LIMIT 1").fetchone()):
        return 'Initial administrator setup is complete. Further role changes belong to the designated Documents grant administrators.'
    if (st.get_setting(conn, 'documents.enabled', '0') != '0' or
            st.get_setting(conn, 'documents.sending_enabled', '0') != '0'):
        return 'Initial setup requires Documents and document sending to be disabled.'
    return ''


def preview_admin_setup(conn, user, usernames, authorization):
    setup_operator(conn, user)
    if setup_blocker(conn):
        raise Conflict(setup_blocker(conn))
    authorization = reason(authorization)
    names = list(dict.fromkeys(str(usernames).replace(',', '\n').lower().split()))
    if not 1 <= len(names) <= 20:
        raise ValueError('Enter between 1 and 20 existing account emails, one per line.')
    accounts = []
    for name in names:
        found = rows(conn, 'SELECT id,username,active FROM admin_user WHERE lower(username)=?', (name,))
        if len(found) != 1 or not found[0]['active']:
            raise ValueError('No unique active account matches ' + name + '. Check Users before continuing.')
        accounts.append({'id': found[0]['id'], 'username': found[0]['username']})
    return {'accounts': accounts, 'authorization': authorization}


def bootstrap_admins(conn, user, preview):
    """One-time, explicitly confirmed grants. Only the Super Administrator holds Documents authority without a grant."""
    with transaction(conn):
        user = setup_operator(conn, user)
        if setup_blocker(conn):
            raise Conflict(setup_blocker(conn))
        accounts = preview['accounts']
        current = preview_admin_setup(conn, user, '\n'.join(a['username'] for a in accounts), preview['authorization'])
        if current != preview:
            raise Conflict('An account changed after preview. Review the accounts again.')
        now = tz.now_iso()
        for account in accounts:
            for role in ('grant_admin', 'workflow_admin'):
                if not conn.execute('SELECT 1 FROM document_role_grant WHERE user_id=? AND role=? AND unit_id IS NULL AND revoked_at IS NULL',
                                    (account['id'], role)).fetchone():
                    conn.execute('INSERT INTO document_role_grant(user_id,role,granted_by,created_at) VALUES (?,?,?,?)',
                                 (account['id'], role, user['id'], now))
        conn.execute('INSERT INTO app_setting(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
                     ('documents.admin_setup_completed', now))
        event(conn, None, user, 'bootstrap_grants', {**current, 'roles': ['grant_admin', 'workflow_admin'], 'method': 'administrator setup page'})
        return current


def set_module_enabled(conn, user, turn_on, expected_revision, authorization):
    """Explicit module control; enabling never enables delivery."""
    with transaction(conn):
        user = setup_operator(conn, user)
        if turn_on:
            require(p.has_role(conn, user, 'grant_admin'),
                    'Enabling Documents requires an explicit permissions-administrator grant across all units.')
        authorization = reason(authorization)
        revision = st.get_setting(conn, 'documents.settings_revision', '0')
        if str(expected_revision) != revision:
            raise Conflict('Documents settings changed. Reload this page before confirming again.')
        before = {'enabled': st.get_setting(conn, 'documents.enabled', '0'),
                  'sending_enabled': st.get_setting(conn, 'documents.sending_enabled', '0')}
        if turn_on and before['sending_enabled'] != '0':
            raise ValueError('Disable Documents and sending before enabling for testing.')
        after = {'enabled': '1' if turn_on else '0', 'sending_enabled': '0'}
        for key, value in {**{'documents.' + k: v for k, v in after.items()},
                           'documents.settings_revision': str(int(revision) + 1)}.items():
            conn.execute('INSERT INTO app_setting(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, value))
        event(conn, None, user, 'module_enabled' if turn_on else 'module_disabled',
              {'before': before, 'after': after, 'authorization': authorization})


def notify(conn, doc, eid, kind, extra=()):
    import advisory_workflow
    if advisory_workflow.for_document(conn, doc['id']):
        import advisory_review
        return advisory_review.notify(conn,doc,eid,kind)
    recipients = {doc['creator_id'], doc['lead_id']} | set(extra)
    recipients |= {r[0] for r in conn.execute("SELECT user_id FROM document_assignment_effective WHERE document_id=? AND status<>'superseded'",(doc['id'],))}
    recipients |= {r[0] for r in conn.execute('SELECT user_id FROM document_access WHERE document_id=?',(doc['id'],))}
    for acct in rows(conn,'SELECT id FROM admin_user WHERE active=1'):
        a = p.actor(conn,acct)
        if p.officer(conn,a,doc,include_super=False):
            recipients.add(a['id'])
    for uid in recipients - {None}:
        if p.can_view(conn,{'id':uid},doc):
            conn.execute('INSERT OR IGNORE INTO document_notice(document_id,event_id,user_id,kind,dedup_key,due_at) VALUES (?,?,?,?,?,?)',
                         (doc['id'],eid,uid,kind,f'event:{eid}:{uid}',tz.now_iso()))


def finish(conn, user, doc, action, detail, changes=None, extra=()):
    changes = {**(changes or {}), 'revision':doc['revision']+1, 'updated_at':tz.now_iso()}
    conn.execute('UPDATE document SET '+','.join(k+'=?' for k in changes)+' WHERE id=?',(*changes.values(),doc['id']))
    doc = raw(conn,doc['id'])
    if action in ('deadline','milestone','assign','lead','reopen','close','cancel'):
        conn.execute("UPDATE document_notice SET state='cancelled' WHERE document_id=? AND state='pending' AND (kind LIKE 'deadline:%' OR kind LIKE 'milestone:%')",(doc['id'],))
    eid = event(conn,doc['id'],user,action,detail)
    notify(conn,doc,eid,action,extra)
    import work_review
    work_review.invalidate(conn,user,document_id=doc['id'])
    import work_completion
    work_completion.invalidate(conn,user,doc['id'])
    return raw(conn,doc['id'])


def apply_route(conn, doc, evaluation):
    for uid in set(evaluation['leads'] + evaluation['assignees']):
        active_account(conn,uid)
        conn.execute('INSERT OR IGNORE INTO document_access VALUES (?,?,?)',(doc['id'],uid,'routing'))
        internal_due = None
        if doc['due_date'] and 'buffer_days' in evaluation['policy']:
            internal_due = rules.shift(conn,doc['due_date'],-evaluation['policy']['buffer_days']).isoformat()
        conn.execute('INSERT INTO document_assignment(document_id,user_id,role,action,due_date,created_at) VALUES (?,?,?,?,?,?)',
                     (doc['id'],uid,'lead' if uid in evaluation['leads'] else 'contributor','Preliminary coordination',internal_due,tz.now_iso()))


def register(conn, user, fields, now=None):
    with transaction(conn):
        return register_in_transaction(conn, user, fields, now)


def register_in_transaction(conn, user, fields, now=None, suppress_assignments=False, defer_rules=False, *, quiet=False):
    if not conn.in_transaction:
        raise RuntimeError('An active transaction is required')
    writable(conn)
    user = p.actor(conn,user)
    direction = fields.get('direction','IN')
    if direction not in ('IN','OUT'):
        raise ValueError('Choose Incoming or Outgoing.')
    subject, typ = str(fields.get('subject','')).strip(), str(fields.get('type','')).strip()
    if not subject or len(subject)>500 or not typ or len(typ)>100:
        raise ValueError('Subject (up to 500 characters) and type (up to 100) are required.')
    unit = int(fields['unit_id']) if fields.get('unit_id') else None
    if unit and not st.unit_is_active(conn,unit):
        raise ValueError('Unknown unit.')
    # Registration instant, not issue date, governs permanent annual numbering.
    now = now or datetime.now(ZoneInfo('Asia/Manila'))
    if now.tzinfo is None:
        raise ValueError('Registration clock must include a timezone.')
    local = now.astimezone(ZoneInfo('Asia/Manila'))
    seq = conn.execute('INSERT INTO document_sequence(year,direction,value) VALUES (?,?,1) ON CONFLICT(year,direction) DO UPDATE SET value=value+1 RETURNING value',
                       (local.year,direction)).fetchone()[0]
    number = f'BLHSD-{direction}-{local.year}-{seq:06d}'
    timestamp = local.replace(tzinfo=None).isoformat(timespec='seconds')
    due = date.fromisoformat(fields['due_date']).isoformat() if fields.get('due_date') else None
    issued = date.fromisoformat(fields['document_date']).isoformat() if fields.get('document_date') else None
    received = str(fields.get('received_at') or timestamp)
    receipt_time=datetime.fromisoformat(received)
    if receipt_time.tzinfo is not None:
        receipt_time=receipt_time.astimezone(ZoneInfo('Asia/Manila')).replace(tzinfo=None)
    received=receipt_time.isoformat(timespec='seconds')
    sender = str(fields.get('sender','')).strip()[:500]
    evaluation = ({'matches':[], 'leads':[], 'lead_units':[], 'unit_ids':[],
                   'assignees':[], 'policy':{}, 'conflicts':[]} if defer_rules else
                  rules.evaluate(conn,{'subject':subject,'type':typ,'sender':sender}))
    policy = evaluation['policy']
    source = 'explicit' if due else None
    if not due and 'default_days' in policy and 'anchor' in policy:
        anchor = received[:10] if policy['anchor']=='receipt' else timestamp[:10]
        due = rules.shift(conn,anchor,policy['default_days']).isoformat()
        source = 'default'
    lead = evaluation['leads'][0] if not suppress_assignments and len(evaluation['leads'])==1 and len(evaluation.get('lead_units',[]))<=1 else None
    doc_id = conn.execute('''INSERT INTO document(number,direction,subject,type,sender,document_date,received_at,
        creator_id,unit_id,lead_id,status,priority,due_date,original_due_date,due_source,policy_json,matches_json,created_at,updated_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (number,direction,subject,typ,sender,issued,received,user['id'],unit,lead,'registered' if direction=='IN' else 'draft',
         'urgent' if fields.get('priority')=='urgent' else 'normal',due,due,source,json.dumps(policy),json.dumps(evaluation),timestamp,timestamp)).lastrowid
    import documents_understanding
    documents_understanding.save(conn, doc_id, user, fields, timestamp)
    doc = raw(conn,doc_id)
    for ref in str(fields.get('references','')).splitlines():
        if ref.strip():
            conn.execute('INSERT INTO document_reference(document_id,kind,value) VALUES (?,?,?)',(doc_id,'external',ref.strip()[:500]))
    if direction=='IN':
        conn.execute('INSERT INTO document_receipt(document_id,channel,sender,received_at,evidence) VALUES (?,?,?,?,?)',
                     (doc_id,str(fields.get('channel') or 'unspecified')[:100],sender,received,str(fields.get('evidence',''))[:4000]))
    if not suppress_assignments:
        apply_route(conn,doc,evaluation)
    eid = event(conn,doc_id,user,'registered',{'number':number,'routing':evaluation,'scan_missing':not fields.get('drive_url'),'automatic_assignments_suppressed':suppress_assignments})
    if fields.get('drive_url'):
        from documents_operations import validate_drive_url
        url, file_id = validate_drive_url(fields['drive_url'])
        conn.execute('INSERT INTO document_file_version(document_id,url,file_id,fingerprint,role,actor_id,created_at) VALUES (?,?,?,?,?,?,?)',
                     (doc_id,url,file_id,'','reference',user['id'],timestamp))
    if not quiet:
        notify(conn,doc,eid,'registered')
    return doc


def receive(conn, user, doc):
    """The rule shared by Inbox and manual registration, applied inside the registration transaction.

    Incoming mail waits for the Director's first routing instruction before anyone is assigned.
    The record counts as verified when the person who confirmed the source may verify it
    themselves (a records officer for it, or the Director); otherwise it waits for verification."""
    verified = p.officer(conn, user, doc)
    conn.execute('UPDATE document SET verification=?, instruction_state=? WHERE id=?',
                 ('verified' if verified else doc['verification'],
                  'pending' if doc['direction'] == 'IN' else 'not_required', doc['id']))
    return raw(conn, doc['id'])


def rule_save(conn,user,name,body, rule_id=None, revision=None, state='draft'):
    with transaction(conn):
        writable(conn)
        user=p.actor(conn,user)
        require(p.has_role(conn,user,'workflow_admin'))
        rules.validate(body)
        if state not in ('draft','active','disabled') or not str(name).strip():
            raise ValueError('A name and valid rule state are required.')
        for uid in set(body.get('assignees',[]) + ([body['lead_id']] if body.get('lead_id') else [])):
            active_account(conn,uid)
        for unit_id in set(body.get('unit_ids',[]) + ([body['lead_unit_id']] if body.get('lead_unit_id') else [])):
            if not st.unit_is_active(conn,unit_id):
                raise ValueError('Unknown routing unit. Retired units cannot receive new routing.')
        family=None
        if rule_id:
            old=rows(conn,'SELECT * FROM document_rule_version WHERE id=?',(rule_id,))
            if not old or old[0]['revision'] != int(revision):
                raise Conflict('Rule changed; reload it first.')
            family=old[0]['family_id'] or old[0]['id']
            conn.execute("UPDATE document_rule_version SET state=CASE WHEN ?='draft' THEN state ELSE 'disabled' END,revision=revision+1 WHERE id=? OR family_id=?",(state,family,family))
        # Rollback activates a new copy of a chosen old version, keeping history immutable.
        rid=conn.execute('INSERT INTO document_rule_version(name,family_id,body_json,state,actor_id,created_at) VALUES (?,?,?,?,?,?)',
                         (name,family,json.dumps(body,sort_keys=True),state,user['id'],tz.now_iso())).lastrowid
        event(conn,None,user,'rule_saved',{'id':rid,'replaces':rule_id,'state':state,'body':body})
        return rid


def grant(conn,user,target,role,unit=None,revoke_id=None):
    with transaction(conn):
        writable(conn)
        user=p.actor(conn,user)
        require(p.has_role(conn,user,'grant_admin',unit))
        active_account(conn,target)
        if role not in ('records','workflow_admin','grant_admin','signatory'):
            raise ValueError('Unknown document role.')
        if revoke_id:
            found=rows(conn,'SELECT * FROM document_role_grant WHERE id=?',(revoke_id,))
            require(found and p.has_role(conn,user,'grant_admin',found[0]['unit_id']))
            conn.execute('UPDATE document_role_grant SET revoked_at=? WHERE id=?',(tz.now_iso(),revoke_id))
        else:
            conn.execute('INSERT INTO document_role_grant(user_id,role,unit_id,granted_by,created_at) VALUES (?,?,?,?,?)',
                         (target,role,unit,user['id'],tz.now_iso()))
        event(conn,None,user,'grant_changed',{'target':target,'role':role,'unit':unit,'revoked_id':revoke_id})


def closure_facts_sql(alias):
    """Structural evidence flags shared by single-record and paged reads."""
    return f"""(NOT EXISTS(SELECT 1 FROM document x JOIN document_relation r ON r.source_id=x.id
        WHERE r.target_id={alias}.id AND r.kind='reply') OR EXISTS(
        SELECT 1 FROM document x JOIN document_relation r ON r.source_id=x.id
        WHERE r.target_id={alias}.id AND r.kind='reply'
          AND x.status NOT IN ('released','awaiting_acknowledgment','closed'))) AS closure_reply_missing,
        EXISTS(SELECT 1 FROM document_assignment_effective a WHERE a.document_id={alias}.id
          AND a.mandatory=1 AND a.status NOT IN ('completed','superseded')) AS closure_contributions,
        EXISTS(SELECT 1 FROM document_dispatch_recipient r JOIN document_dispatch x ON x.id=r.dispatch_id
          WHERE x.document_id={alias}.id AND r.acknowledged_at IS NULL) AS closure_ack_missing"""


def closure_blockers(conn, doc, policy=None, *, facts=None):
    """Read structural closure gates without submitting evidence or changing state."""
    policy=json.loads(doc['policy_json']) if policy is None else policy
    if facts is None:
        facts=rows(conn,'SELECT '+closure_facts_sql('d')+' FROM document d WHERE d.id=?',(doc['id'],))[0]
    blockers=[]
    def add(code,message):
        blockers.append({'code':code,'message':message})
    if 'closure' not in policy:
        add('policy','A workflow administrator must configure closure evidence for this type.')
    if 'released_reply' in policy.get('closure',[]) and facts['closure_reply_missing']:
        add('reply','A linked outgoing reply must be released before closure.')
    if doc['reconcile'] or not doc['lead_id'] or doc['verification']!='verified':
        add('ownership','Resolve ownership, verification and directives before closure.')
    if facts['closure_contributions']:
        add('contributions','Mandatory contributions are incomplete.')
    if doc['direction']=='OUT' and doc['status'] not in ('released','awaiting_acknowledgment'):
        add('release','Release the outgoing document before closure.')
    if policy.get('ack_required') and facts['closure_ack_missing']:
        add('acknowledgment','Required recipient acknowledgment is missing.')
    return blockers



def record_review_in_transaction(conn,user,doc,decision,note,*,delegation,work_packet_id=None):
    """Shared exact-version decision ledger for Documents policy adapters."""
    if not conn.in_transaction:raise RuntimeError('Review recording requires a transaction')
    return conn.execute('INSERT INTO document_review(document_id,version_id,actor_id,decision,reason,delegation_json,created_at,work_packet_id) VALUES (?,?,?,?,?,?,?,?)',
        (doc['id'],doc['current_version'],user['id'],decision,reason(note),json.dumps(delegation),tz.now_iso(),work_packet_id)).lastrowid


def mutate(conn,user,doc_id,revision,action,data):
    if action.startswith('advisory_'):
        import advisory_workflow, advisory_review
        managed=advisory_workflow.for_document(conn,doc_id)
        if not managed:raise ValueError('This action needs a managed advisory.')
        return advisory_review.mutate(conn,user,managed['id'],revision,action.removeprefix('advisory_'),data)
    with transaction(conn):
        user,doc=check(conn,user,doc_id,revision)
        officer=p.officer(conn,user,doc)
        work=p.can_work(conn,user,doc)
        coordinator=officer or doc['lead_id']==user['id']
        changes={}
        if doc['instruction_state']=='pending' and action not in ('route_instruction','confirmed_fields','verify','access','receipt','relate','cancel','reopen','deadline'):
            raise ValueError('The Director must issue the first routing instruction before work is assigned.')
        import work_compat
        if work_compat.mapping(conn, doc_id) and action in ('assign','lead','contribution','milestone','reevaluate'):
            detail = work_compat.change(conn, user, doc, action, data)
            return finish(conn, user, doc, action, detail, {})
        if doc['status'] in ('closed','cancelled') and action not in ('reopen','receipt','relate'):
            raise ValueError('Reopen this record before further work.')
        if action=='confirmed_fields':
            require(work)
            if doc['status'] in ('released','awaiting_acknowledgment'):
                raise ValueError('Use a linked follow-up to correct a released document.')
            reason(data.get('reason'))
            subject,typ=str(data.get('subject','')).strip(),str(data.get('type','')).strip()
            if not subject or len(subject)>500 or not typ or len(typ)>100:
                raise ValueError('Subject and document type are required within their field limits.')
            changes={'subject':subject,'type':typ,'sender':str(data.get('sender',''))[:500],
                     'verification':'pending','approved_version':None,'signed_version':None,'reconcile':1}
            if doc['direction']=='OUT':
                changes['status']='draft'
        elif action=='verify':
            require(officer)
            value=data.get('verification')
            if value not in ('verified','needs_correction'):
                raise ValueError('Choose Verified or Needs correction.')
            reason(data.get('reason'))
            changes={'verification':value,'visibility':doc['visibility'] if doc['visibility']=='restricted' else ('bureau' if value=='verified' else 'preverification')}
        elif action=='access':
            require(officer)
            if data.get('visibility') not in ('restricted','bureau'):
                raise ValueError('Choose a visibility.')
            reason(data.get('reason'))
            viewers={int(i) for i in data.get('viewers',[])}
            viewers.add(user['id'])
            for uid in viewers:
                active_account(conn,uid)
            conn.execute('DELETE FROM document_access WHERE document_id=?',(doc_id,))
            for uid in viewers:
                conn.execute('INSERT INTO document_access VALUES (?,?,?)',(doc_id,uid,'explicit'))
            changes={'visibility':data['visibility'] if doc['verification']=='verified' or data['visibility']=='restricted' else 'preverification'}
        elif action in ('assign','lead'):
            require(officer)
            uid=int(data['user_id']); active_account(conn,uid)
            reason(data.get('reason'))
            # Restricted content never becomes visible merely through an assignment.
            require(p.can_view(conn,{'id':uid},doc) or doc['visibility']!='restricted','Grant restricted access before assigning this person.')
            conn.execute('INSERT OR IGNORE INTO document_access VALUES (?,?,?)',(doc_id,uid,'assignment'))
            if action=='lead':
                changes['lead_id']=uid
            if data.get('supersede_id'):
                conn.execute("UPDATE document_assignment SET status='superseded' WHERE id=? AND document_id=?",(int(data['supersede_id']),doc_id))
            due=date.fromisoformat(data['due_date']).isoformat() if data.get('due_date') else None
            if due and doc['due_date'] and due>doc['due_date']:
                raise ValueError('A contributor deadline cannot follow the document deadline.')
            conn.execute("INSERT INTO document_assignment(document_id,user_id,role,action,status,due_date,mandatory,created_at) VALUES (?,?,?,?,'assigned',?,?,?)",
                         (doc_id,uid,'lead' if action=='lead' else 'contributor',reason(data.get('task')),due,int(data.get('mandatory',True)),tz.now_iso()))
        elif action=='contribution':
            item=rows(conn,'SELECT * FROM document_assignment WHERE id=? AND document_id=?',(int(data['assignment_id']),doc_id))
            require(item and (coordinator if data.get('status')=='completed' else
                              (item[0]['user_id']==user['id'] or officer)))
            if item[0]['status']=='superseded' or data.get('status') not in ('acknowledged','in_progress','submitted','completed'):
                raise ValueError('Invalid contribution transition.')
            if data['status']=='completed':
                require(coordinator,'The lead or concerned officer confirms completion.')
            # Acknowledging only says the person has it, so the note is optional there.
            if (item[0]['status']=='assigned' and data['status']=='acknowledged'
                    and not str(data.get('outcome') or '').strip()):
                outcome=item[0]['outcome']
            else:
                outcome=reason(data.get('outcome'))
            # History keeps the prior state, so a mistaken update can be undone.
            data={**data,'previous':{'status':item[0]['status'],'outcome':item[0]['outcome']}}
            conn.execute('UPDATE document_assignment SET status=?,outcome=? WHERE id=?',(data['status'],outcome,item[0]['id']))
        elif action=='contribution_undo':
            saved=rows(conn,"SELECT * FROM document_event WHERE id=? AND document_id=? AND action='contribution'",(int(data['event_id']),doc_id))
            require(saved and saved[0]['actor_id']==user['id'],'Only the person who saved this update can undo it.')
            detail=json.loads(saved[0]['detail_json'])
            previous=detail.get('previous')
            if not isinstance(previous,dict):
                raise ValueError('This update cannot be undone.')
            if not _within_undo(saved[0]['occurred_at']):
                raise ValueError(f'An update can be undone only within {UNDO_MINUTES} minutes. Save a new update instead.')
            item=rows(conn,'SELECT * FROM document_assignment WHERE id=? AND document_id=?',(int(detail['assignment_id']),doc_id))
            later=conn.execute('''SELECT 1 FROM document_event WHERE document_id=? AND id>? AND action IN ('contribution','contribution_undo')
                AND json_extract(detail_json,'$.assignment_id') IN (?,?)''',(doc_id,saved[0]['id'],str(detail['assignment_id']),int(detail['assignment_id']))).fetchone()
            if not item or later or item[0]['status']!=detail.get('status'):
                raise Conflict('This contribution changed after the update, so it can no longer be undone.')
            conn.execute('UPDATE document_assignment SET status=?,outcome=? WHERE id=?',(previous['status'],previous['outcome'],item[0]['id']))
            data={'event_id':saved[0]['id'],'assignment_id':item[0]['id'],'restored':previous}
        elif action=='route_instruction':
            import documents_instruction_tags as tags
            require(p.director(conn,user),'Only the Director or bureau OIC can issue this routing instruction.')
            if doc['direction']!='IN' or doc['instruction_state']!='pending':
                raise Conflict('This document is not waiting for its first Director instruction.')
            if doc['verification']!='verified':
                raise ValueError('Confirm the corrected document details before issuing instructions.')
            text=reason(data.get('reason'))
            lead=int(data.get('lead_id') or 0); active_account(conn,lead)
            unit=int(data.get('unit_id') or 0)
            if not st.unit_is_active(conn,unit,('division','office','bureau','section')):
                raise ValueError('Choose the lead office or division.')
            tag_people, tag_sections, tagged = tags.resolve(conn, doc, data, initial=True)
            recipients={lead} | tagged | {int(k.split(':',1)[1]) for k,v in data.items() if k.startswith('recipient:') and v=='yes'}
            if len(recipients)>30: raise ValueError('Choose at most 30 recipients.')
            for uid in recipients: active_account(conn,uid)
            due=date.fromisoformat(data['action_due']).isoformat() if data.get('action_due') else None
            if due and doc['due_date'] and due>doc['due_date']:
                raise ValueError('The action deadline cannot follow the document deadline.')
            directive=conn.execute('INSERT INTO document_directive(document_id,actor_id,text,created_at) VALUES (?,?,?,?)',
                                  (doc_id,user['id'],text,tz.now_iso())).lastrowid
            tags.save(conn, directive, tag_people, tag_sections)
            for uid in recipients:
                conn.execute('INSERT INTO document_instruction_recipient VALUES (?,?)',(directive,uid))
                conn.execute('INSERT OR IGNORE INTO document_access VALUES (?,?,?)',(doc_id,uid,'director_instruction'))
                conn.execute('''INSERT INTO document_assignment(document_id,user_id,role,action,status,due_date,created_at)
                    VALUES (?,?,?,?,'assigned',?,?)''',(doc_id,uid,'lead' if uid==lead else 'contributor',text,due,tz.now_iso()))
            if user['id'] in recipients:
                conn.execute('INSERT INTO document_instruction_read VALUES (?,?,?)',(directive,user['id'],tz.now_iso()))
            evaluation=rules.evaluate(conn,{**doc,'unit_id':unit})
            changes={'instruction_state':'issued','lead_id':lead,'unit_id':unit,'reconcile':0,
                     'policy_json':json.dumps(evaluation['policy']),'matches_json':json.dumps(evaluation)}
            data={**data,'directive_id':directive,'recipients':sorted(recipients)}
        elif action=='instruction_note':
            import documents_instruction_tags as tags
            require(work, 'Only a person working on this document can post an instruction.')
            if doc['instruction_state']=='pending':
                raise ValueError('Wait for the first Director routing instruction.')
            text=reason(data.get('reason'))
            tag_people, tag_sections, recipients=tags.resolve(conn, doc, data)
            directive=conn.execute('''INSERT INTO document_directive(document_id,actor_id,text,created_at,kind)
                VALUES (?,?,?,?,'note')''',(doc_id,user['id'],text,tz.now_iso())).lastrowid
            tags.save(conn,directive,tag_people,tag_sections)
            for uid in recipients:
                conn.execute('INSERT INTO document_instruction_recipient VALUES (?,?)',(directive,uid))
            if user['id'] in recipients:
                conn.execute('INSERT INTO document_instruction_read VALUES (?,?,?)',(directive,user['id'],tz.now_iso()))
            conn.execute('UPDATE document SET revision=revision+1,updated_at=? WHERE id=?',(tz.now_iso(),doc_id))
            eid=event(conn,doc_id,user,'instruction_note',{'directive_id':directive,'reason':text,
                'mentioned_people':sorted(tag_people),'mentioned_sections':sorted(tag_sections)})
            for uid in recipients - {user['id']}:
                conn.execute('''INSERT INTO document_notice(document_id,event_id,user_id,kind,dedup_key,due_at)
                    VALUES (?,?,?,?,?,?)''',(doc_id,eid,uid,'instruction_mention',f'instruction:{directive}:{uid}',tz.now_iso()))
            return raw(conn,doc_id)
        elif action=='directive':
            import documents_instruction_tags as tags
            require(p.director(conn,user))
            tag_people,tag_sections,recipients=tags.resolve(conn,doc,data)
            directive=conn.execute('INSERT INTO document_directive(document_id,actor_id,text,created_at) VALUES (?,?,?,?)',(doc_id,user['id'],reason(data.get('reason')),tz.now_iso())).lastrowid
            tags.save(conn,directive,tag_people,tag_sections)
            for uid in recipients:
                conn.execute('INSERT INTO document_instruction_recipient VALUES (?,?)',(directive,uid))
            if user['id'] in recipients:
                conn.execute('INSERT INTO document_instruction_read VALUES (?,?,?)',(directive,user['id'],tz.now_iso()))
            changes={'reconcile':1,'approved_version':None,'signed_version':None}
            if doc['direction']=='OUT':
                changes['status']='changes_requested'
        elif action=='reconcile':
            require(coordinator)
            reason(data.get('reason')); changes={'reconcile':0}
        elif action=='deadline':
            require(officer)
            reason(data.get('reason'))
            due=date.fromisoformat(data['due_date']).isoformat()
            changes={'due_date':due,'due_source':'authorized_extension'}
            conn.execute("UPDATE document_notice SET state='cancelled' WHERE document_id=? AND state='pending' AND kind LIKE 'deadline:%'",(doc_id,))
        elif action=='milestone':
            require(coordinator)
            reason(data.get('reason'))
            due=date.fromisoformat(data['due_date']).isoformat()
            if doc['due_date'] and due>doc['due_date']:
                raise ValueError('Contributor deadline is after the document deadline.')
            cur=conn.execute('UPDATE document_assignment SET due_date=? WHERE id=? AND document_id=? AND status<>\'superseded\'',(due,int(data['assignment_id']),doc_id))
            if not cur.rowcount:
                raise ValueError('Assignment not found.')
        elif action in ('in_action','awaiting_external'):
            require(work)
            if doc['direction']!='IN':
                raise ValueError('This action applies to incoming documents.')
            reason(data.get('reason')); changes={'status':action}
        elif action=='review_route':
            require(officer)
            if doc['direction']!='OUT' or doc['status'] in ('released','awaiting_acknowledgment'):
                raise ValueError('Only unreleased outgoing drafts can enter review.')
            klass=data.get('review_class')
            if klass not in ('routine','director'):
                raise ValueError('Choose routine authority or Director approval.')
            reviewer=active_account(conn,int(data['reviewer_id']))
            require(p.can_view(conn,reviewer,doc),'Reviewer needs document access.')
            require(p.director_for(conn,reviewer,doc['unit_id']) if klass=='director' else any(s['level'] in ('division','office','bureau') and (s['level']=='bureau' or p.scope_contains(conn,s['id'],doc['unit_id'])) for s in p.seats(conn,reviewer)), 'Reviewer does not hold the required directory authority.')
            if json.loads(doc['policy_json']).get('approval')=='director' and klass!='director':
                raise ValueError('This policy requires Director approval.')
            if not doc['current_version'] or doc['verification']!='verified' or doc['reconcile']:
                raise ValueError('Verify, reconcile directives, and attach an exact version before review.')
            reason(data.get('reason'))
            import work_review
            work_review.prepare(conn,user,doc,data,reviewer)
            changes={'review_class':klass,'reviewer_id':reviewer['id'],'status':'in_review','approved_version':None,'signed_version':None}
        elif action=='review':
            require(doc['reviewer_id']==user['id'])
            require(p.review_authority(conn,user,doc))
            if doc['status']!='in_review' or doc['reconcile'] or not doc['current_version']:
                raise ValueError('This document is not ready for review.')
            import work_review
            packet=work_review.require_current(conn,doc,user)
            if packet and data.get('work_case_id') and int(data['work_case_id'])!=packet['case_id']:
                raise ValueError('Open the work item that requested this consolidation review.')
            if packet and int(data.get('version_id') or 0)!=doc['current_version']:
                raise Conflict('Review the identified exact version before deciding.')
            decision=data.get('decision')
            if decision not in ('approved','changes_requested'):
                raise ValueError('Choose approval or return for revision.')
            record_review_in_transaction(conn,user,doc,decision,data.get('reason'),delegation=p.seats(conn,user),work_packet_id=packet['id'] if packet else None)
            changes={'status':decision,'approved_version':doc['current_version'] if decision=='approved' else None,'signed_version':None}
        elif action=='receipt':
            require(officer)
            conn.execute('INSERT INTO document_receipt(document_id,channel,sender,received_at,evidence) VALUES (?,?,?,?,?)',
                         (doc_id,reason(data.get('channel')),reason(data.get('sender')),datetime.fromisoformat(data['received_at']).isoformat(),reason(data.get('evidence'))))
        elif action=='relate':
            require(work)
            target=get(conn,user,int(data['target_id']))
            if target['id']==doc_id or data.get('kind') not in ('reply','follow_up','related'):
                raise ValueError('Choose a different record and valid relationship.')
            conn.execute('INSERT OR IGNORE INTO document_relation VALUES (?,?,?)',(doc_id,target['id'],data['kind']))
        elif action=='close':
            require(coordinator)
            policy=json.loads(doc['policy_json'])
            if 'closure' not in policy:
                raise ValueError('A workflow administrator must configure closure evidence for this type.')
            evidence=data.get('evidence',{})
            if not isinstance(evidence,dict) or any(not str(evidence.get(k,'')).strip() for k in policy['closure']):
                raise ValueError('Supply all required closure evidence.')
            blockers=closure_blockers(conn,doc,policy)
            if blockers:
                raise ValueError(blockers[0]['message'])
            changes={'status':'closed'}
        elif action=='reopen':
            require(coordinator)
            if doc['status'] not in ('closed','cancelled'):
                raise ValueError('Only closed or cancelled records can be reopened.')
            reason(data.get('reason'))
            if not data.get('due_date'):
                raise ValueError('Confirm a new deadline when reopening.')
            changes={'status':'in_action' if doc['direction']=='IN' else 'draft','due_date':date.fromisoformat(data['due_date']).isoformat(),
                     'approved_version':None,'signed_version':None,'reconcile':1}
        elif action=='cancel':
            require(officer); reason(data.get('reason'))
            if doc['status'] in ('released','awaiting_acknowledgment'):
                raise ValueError('A recorded dispatch cannot be cancelled; record a follow-up instead.')
            changes={'status':'cancelled'}
            conn.execute("UPDATE document_job SET state='cancelled' WHERE document_id=? AND state='pending'",(doc_id,))
        elif action=='reevaluate':
            require(officer)
            evaluation=rules.evaluate(conn,doc)
            if data.get('preview')!=evaluation:
                raise Conflict('Preview current rules before applying the routing diff.')
            reason(data.get('reason'))
            # Prior work/history is retained; proposed assignments are superseded explicitly.
            conn.execute("UPDATE document_assignment SET status='superseded' WHERE document_id=? AND status='proposed'",(doc_id,))
            if doc['visibility']=='restricted':
                for uid in evaluation['leads']+evaluation['assignees']:
                    require(p.can_view(conn,{'id':uid},doc),'Grant restricted access before reevaluation.')
            apply_route(conn,doc,evaluation)
            changes={'matches_json':json.dumps(evaluation),'policy_json':json.dumps(evaluation['policy']),
                     'lead_id':evaluation['leads'][0] if len(evaluation['leads'])==1 and len(evaluation.get('lead_units',[]))<=1 else None,'reconcile':1,
                     'approved_version':None,'signed_version':None}
            if doc['direction']=='OUT':
                changes['status']='changes_requested'
        else:
            raise ValueError('Unknown document action.')
        result=finish(conn,user,doc,action,data,changes)
        if action=='route_instruction':
            import work_intake
            work_intake.start_pending(conn,doc_id)
        return result


def duplicate_candidates(conn,user,doc_id):
    doc=get(conn,user,doc_id)
    # Indexed candidates avoid loading and permission-checking the whole register
    # every time a scan is opened. Final matching preserves normalized subjects.
    candidates=rows(conn, """SELECT d.*,
        EXISTS(SELECT 1 FROM document_reference r JOIN document_reference s ON s.value=r.value
               WHERE r.document_id=d.id AND s.document_id=?) AS same_reference,
        EXISTS(SELECT 1 FROM document_file_version f JOIN document_file_version s ON s.file_id=f.file_id
               WHERE f.document_id=d.id AND s.document_id=?) AS same_file
        FROM document d WHERE d.id<>? AND d.canonical_id IS NULL AND d.archived_at IS NULL
        AND ((d.sender=? AND d.document_date IS ?) OR d.id IN (
            SELECT r.document_id FROM document_reference r JOIN document_reference s ON s.value=r.value WHERE s.document_id=?)
          OR d.id IN (SELECT f.document_id FROM document_file_version f JOIN document_file_version s ON s.file_id=f.file_id WHERE s.document_id=?))
        ORDER BY d.id DESC LIMIT 100""",(doc_id,doc_id,doc_id,doc['sender'],doc['document_date'],doc_id,doc_id))
    return [candidate for candidate in candidates if p.can_view(conn,user,candidate) and
            (candidate['same_reference'] or candidate['same_file'] or
             rules.normalize(candidate['subject'])==rules.normalize(doc['subject']))]


def merge_preview(conn,user,source_id,target_id):
    source,target=get(conn,user,source_id),get(conn,user,target_id)
    require(source_id!=target_id and not source['canonical_id'] and not target['canonical_id'])
    if source['archived_at'] or target['archived_at']:
        raise ValueError('Restore archived documents before merging them.')
    require(p.officer(conn,p.actor(conn,user),source) and p.officer(conn,p.actor(conn,user),target))
    return {'source_id':source_id,'target_id':target_id,'source_revision':source['revision'],'target_revision':target['revision'],
            'source_lead':source['lead_id'],'target_lead':target['lead_id'],'source_due':source['due_date'],'target_due':target['due_date']}


def merge(conn,user,preview,note):
    with transaction(conn):
        writable(conn); user=p.actor(conn,user); reason(note)
        current=merge_preview(conn,user,preview['source_id'],preview['target_id'])
        if current!=preview:
            raise Conflict('Merge preview is stale.')
        source,target=raw(conn,preview['source_id']),raw(conn,preview['target_id'])
        import work_compat
        if work_compat.mapping(conn, source['id']) or work_compat.mapping(conn, target['id']):
            raise ValueError('Reconcile migrated work ownership before merging these records.')
        if source['lead_id']!=target['lead_id'] or source['due_date']!=target['due_date']:
            raise ValueError('Resolve different leads and deadlines before merging.')
        # Retain originals as immutable receipt history. Canonical visibility is the
        # intersection, never union, of prior readership, including pending records.
        # The Super Administrator sees every record anyway, so is not written in as an explicit reader.
        viewers=[r['id'] for r in rows(conn,'SELECT id FROM admin_user WHERE active=1') if not p.super_admin(conn,r)
                 and p.can_view(conn,r,source) and p.can_view(conn,r,target)]
        require(p.can_view(conn,user,source) and p.can_view(conn,user,target))
        conn.execute('DELETE FROM document_access WHERE document_id=?',(target['id'],))
        for uid in viewers:
            conn.execute('INSERT INTO document_access VALUES (?,?,?)',(target['id'],uid,'merge'))
        conn.execute('INSERT INTO document_relation VALUES (?,?,?)',(source['id'],target['id'],'merged'))
        finish(conn,user,target,'merge_received',{'source':source['id'],'reason':note},{'visibility':'restricted'})
        return finish(conn,user,source,'merged',{'target':target['id'],'reason':note},{'canonical_id':target['id']})


def reverse_merge(conn,user,source_id,note):
    """Correct a merge without restoring old broad visibility or deleting history."""
    with transaction(conn):
        writable(conn); user=p.actor(conn,user); reason(note)
        source=get(conn,user,source_id)
        if not source['canonical_id']:
            raise ValueError('This record is not merged.')
        target=get(conn,user,source['canonical_id'])
        if source['archived_at'] or target['archived_at']:
            raise ValueError('Restore archived documents before correcting a merge.')
        require(p.officer(conn,user,source) and p.officer(conn,user,target))
        viewers=[r['id'] for r in rows(conn,'SELECT id FROM admin_user WHERE active=1') if not p.super_admin(conn,r)
                 and p.can_view(conn,r,target)]
        conn.execute('DELETE FROM document_access WHERE document_id=?',(source_id,))
        for uid in viewers:
            conn.execute('INSERT INTO document_access VALUES (?,?,?)',(source_id,uid,'merge_correction'))
        finish(conn,user,target,'merge_corrected',{'source':source_id,'reason':note})
        return finish(conn,user,source,'merge_reversed',{'former_canonical':target['id'],'reason':note},
                      {'canonical_id':None,'visibility':'restricted','reconcile':1})


def metrics(conn,documents,today=None):
    today=today or tz.today_local()
    counts={'unassigned':0,'unacknowledged':0,'due_soon':0,'overdue':0,'review':0,'release':0,'unknown_deadline':0,'known_turnaround':0,'unknown_turnaround':0}
    durations=[]
    for doc in documents:
        live=doc['status'] not in ('closed','cancelled')
        counts['unassigned']+=live and not doc['lead_id']
        counts['unknown_deadline']+=live and not doc['due_date']
        counts['review']+=doc['status']=='in_review'
        counts['release']+=doc['status'] in ('approved','ready_to_release')
        if live and doc['due_date']:
            due=date.fromisoformat(doc['due_date'])
            counts['overdue']+=due<today
            counts['due_soon']+=today<=due<=rules.shift(conn,today,3)
        counts['unacknowledged']+=bool(conn.execute("SELECT 1 FROM document_assignment_effective WHERE document_id=? AND status IN ('proposed','assigned')",(doc['id'],)).fetchone())
        if doc['status']=='closed':
            closed=conn.execute("SELECT occurred_at FROM document_event WHERE document_id=? AND action='close' ORDER BY id DESC LIMIT 1",(doc['id'],)).fetchone()
            if closed:
                durations.append((datetime.fromisoformat(closed[0])-datetime.fromisoformat(doc['created_at'])).total_seconds()/86400)
            else:
                counts['unknown_turnaround']+=1
    counts['known_turnaround']=len(durations)
    counts['average_calendar_days']=round(sum(durations)/len(durations),2) if durations else None
    return counts
