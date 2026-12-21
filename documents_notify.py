"""Durable document notices, proactive deadlines, escalation and shared task rows."""
from datetime import datetime, date
import documents as d
import documents_permissions as p
import documents_rules as rules
import storage as st
import tzutil as tz
import work_compat
from documents_storage import rows, transaction


def schedule(conn, now=None):
    if not d.enabled(conn):
        return 0
    now=now or tz.now_local()
    count=0
    with transaction(conn):
        for doc in rows(conn,"SELECT * FROM document WHERE status NOT IN ('closed','cancelled') AND canonical_id IS NULL AND due_date IS NOT NULL"):
            import json
            policy=json.loads(doc['policy_json'])
            if not all(k in policy for k in ('cutoff','reminder_time','escalate_chief_days','escalate_director_days')):
                continue  # No invented timing defaults while O03 is open.
            due=date.fromisoformat(doc['due_date'])
            recipients={r[0] for r in conn.execute("SELECT user_id FROM document_assignment_effective WHERE document_id=? AND status NOT IN ('completed','superseded')",(doc['id'],))}
            recipients.add(doc['lead_id'] or doc['creator_id'])
            milestones=[(rules.shift(conn,due,-3),'three_days'),(rules.shift(conn,due,-1),'one_day'),(due,'due')]
            elapsed=[(day,kind) for day,kind in milestones if datetime.fromisoformat(day.isoformat()+'T'+policy['reminder_time'])<=now]
            kind=None
            if now>datetime.fromisoformat(due.isoformat()+'T'+policy['cutoff']):
                kind='overdue'
                days=(now.date()-due).days
                for acct in rows(conn,'SELECT id FROM admin_user WHERE active=1'):
                    if days>=policy['escalate_director_days'] and p.director_seat(conn,acct):
                        recipients.add(acct['id'])
                    elif days>=policy['escalate_chief_days'] and p.officer(conn,acct,doc,include_super=False):
                        recipients.add(acct['id'])
            elif elapsed:
                kind=elapsed[-1][1]  # Delayed scheduler collapses elapsed advance milestones.
            elif doc['priority']=='urgent':
                kind='urgent'
            if kind:
                for uid in recipients:
                    if not p.can_view(conn,{'id':uid},doc):
                        continue
                    # Reassignment naturally gets a recipient-specific key. Deadline
                    # changes get a fresh date; sent history is never destroyed.
                    cycle=conn.execute("SELECT COALESCE(MAX(id),0) FROM document_event WHERE document_id=? AND action='reopen'",(doc['id'],)).fetchone()[0]
                    key=f"deadline:{doc['id']}:{doc['due_date']}:{uid}:{kind}:{cycle}"
                    cur=conn.execute("INSERT INTO document_notice(document_id,user_id,kind,dedup_key,due_at) VALUES (?,?,?,?,?) ON CONFLICT(dedup_key) DO UPDATE SET state='pending',due_at=excluded.due_at WHERE document_notice.state='cancelled'",
                                     (doc['id'],uid,'deadline:'+kind,key,tz.now_iso()))
                    count+=cur.rowcount
        for assignment in rows(conn,"SELECT a.*,d.status AS document_status FROM document_assignment_effective a JOIN document d ON d.id=a.document_id WHERE a.due_date IS NOT NULL AND a.status NOT IN ('completed','superseded') AND d.status NOT IN ('closed','cancelled') AND d.canonical_id IS NULL"):
            doc=d.raw(conn,assignment['document_id'])
            import json
            policy=json.loads(doc['policy_json'])
            if 'reminder_time' not in policy:
                continue
            due=date.fromisoformat(assignment['due_date'])
            milestones=[(rules.shift(conn,due,-3),'three_days'),(rules.shift(conn,due,-1),'one_day'),(due,'due')]
            elapsed=[kind for day,kind in milestones if datetime.fromisoformat(day.isoformat()+'T'+policy['reminder_time'])<=now]
            if not elapsed:
                continue
            kind='overdue' if now.date()>due else elapsed[-1]
            for uid in {assignment['user_id'],doc['lead_id']} - {None}:
                if p.can_view(conn,{'id':uid},doc) and work_compat.can_view_assignments(conn,{'id':uid},doc['id']):
                    cycle=conn.execute("SELECT COALESCE(MAX(id),0) FROM document_event WHERE document_id=? AND action='reopen'",(doc['id'],)).fetchone()[0]
                    key=f"milestone:{assignment['id']}:{assignment['due_date']}:{uid}:{kind}:{cycle}"
                    cur=conn.execute("INSERT INTO document_notice(document_id,user_id,kind,dedup_key,due_at) VALUES (?,?,?,?,?) ON CONFLICT(dedup_key) DO UPDATE SET state='pending',due_at=excluded.due_at WHERE document_notice.state='cancelled'",
                        (doc['id'],uid,'milestone:'+kind,key,now.isoformat()))
                    count+=cur.rowcount
    return count


def deliver(conn,base,dry_run=False,advisory_only=False):
    """Email pending document notices. Advisory notices also go out under their own switch (Dec 2, 2026), and
    `advisory_only` (every scheduler tick) sends just those so a step email arrives within minutes."""
    import mailer
    import advisory_review, advisory_workflow, advisory_distribution
    if not d.enabled(conn):
        return 0
    # Cancelled issued advisories: every address it went to is told (Dec 16, 2026), under the issued copy's own switch.
    cancelled=advisory_distribution.deliver_cancellations(conn,dry_run=dry_run)
    if not st.email_feature_enabled(conn,'job_documents'):
        return cancelled
    documents_on=st.get_setting(conn,'documents.sending_enabled','0')=='1'
    advisories_on=advisory_review.sending_allowed(conn)
    if not (documents_on or advisories_on) or (advisory_only and not advisories_on):
        return cancelled
    if not dry_run and documents_on and not advisory_only:
        schedule(conn)
    count=cancelled
    for notice in rows(conn,"SELECT * FROM document_notice WHERE state='pending' AND due_at<=? ORDER BY id",(tz.now_iso(),)):
        is_advisory=notice['kind'].startswith('advisory_') and bool(advisory_workflow.for_document(conn,notice['document_id']))
        if (advisory_only and not is_advisory) or not (advisories_on if is_advisory else documents_on):
            continue                      # stays pending until its own switch is on
        user=st.get_admin_user_by_id(conn,notice['user_id'])
        doc=d.raw(conn,notice['document_id'])
        # Everyone signed in can read advisories (Dec 1, 2026), so their emails go to any active account.
        readable=(bool(user and user.get('active')) if notice['kind'].startswith('advisory_') and advisory_workflow.for_document(conn,doc['id'])
                  else p.can_view(conn,user,doc) if user else False)
        if (not user or not readable or
                (notice['kind'].startswith('advisory_') and not advisory_review.notice_current(conn,doc,notice)) or
                (notice['kind'].startswith('milestone:') and not work_compat.can_view_assignments(conn,user,doc['id']))):
            if not dry_run:
                conn.execute("UPDATE document_notice SET state='revoked' WHERE id=?",(notice['id'],)); conn.commit()
            continue
        if dry_run:
            count+=1; continue
        with transaction(conn):
            changed=conn.execute("UPDATE document_notice SET state='sending',attempts=attempts+1 WHERE id=? AND state='pending'",(notice['id'],)).rowcount
        if not changed:
            continue
        # Minimal email details for documents: no titles, sender, deadlines or attachment links. Advisories are
        # readable by everyone (Dec 1, 2026), so their emails name the advisory, who acted and who acts next.
        managed=advisory_workflow.for_document(conn,doc['id'])
        target='/advisories/'+str(managed['id']) if managed else '/documents/'+str(doc['id'])
        if managed and notice['kind'].startswith('advisory_'):
            subject,body,html=advisory_review.notice_email(conn,doc,notice,base+target)
        else:
            subject,body,html=mailer.document_notice_message(base+target)
        if managed and not mailer.email_configured():
            conn.execute("UPDATE document_notice SET state='failed',error='Email transport is not configured.' WHERE id=?",(notice['id'],));conn.commit()
            continue
        try:
            from send_reminders import _send
            rp=st.get_rp(conn,user['rp_id']) if user.get('rp_id') else None
            recipient=(rp.get('email') if rp else None) or user['username']
            result=_send(conn,'job_documents',recipient,subject,body,html=html)
            state='sent' if result.get('sent') else 'unknown'
        except Exception:
            state='unknown'
        conn.execute('UPDATE document_notice SET state=?,sent_at=?,error=? WHERE id=?',
                     (state,tz.now_iso() if state=='sent' else None,'' if state=='sent' else 'Delivery needs review.',notice['id']))
        conn.commit()
        count+=state=='sent'
    return count


def bell_rows(conn,user_id,today=None,*,reads=None):
    if not (reads.documents_enabled(conn, {'id': user_id}) if reads is not None else d.enabled(conn)):
        return []
    import work_inbox
    user = p.actor(conn, {'id': user_id})
    today = today or tz.today_local()
    items, cursor = (reads.work_preview(conn, user, today) if reads is not None else
                     work_inbox.page(conn, user, limit=3, today=today))
    result = [{'text':item['action'] + ': ' + item['title'], 'url':item['url'], 'count':1}
              for item in items if item['can_act']]
    if cursor:
        result.append({'text':'Browse My work', 'url':'/work/mine', 'count':0})
    reviews = reads.document_reviews(conn, user) if reads is not None else d.count_visible(conn, user, queue='review')
    if reviews:
        result.append({'text':f'{reviews} document reviews awaiting your decision', 'url':'/approvals', 'count':reviews})
    mentions = rows(conn, '''SELECT x.document_id FROM document_directive x
        JOIN document_instruction_recipient r ON r.directive_id=x.id
        LEFT JOIN document_instruction_read seen ON seen.directive_id=x.id AND seen.user_id=r.user_id
        WHERE r.user_id=? AND seen.directive_id IS NULL
          AND EXISTS(SELECT 1 FROM document_instruction_tag t WHERE t.directive_id=x.id)
        ORDER BY x.id DESC LIMIT 20''', (user_id,))
    visible = [item for item in mentions if p.can_view(conn,user,d.raw(conn,item['document_id']))]
    if visible:
        result.append({'text':f'{len(visible)} unread document instructions',
                       'url':'/documents?queue=mentions', 'count':len(visible)})
    import documents_intake_digest
    inbox = documents_intake_digest.bell_row(conn, user_id)  # records officers; hidden by their own choice
    if inbox:
        result.append(inbox)
    return result


def home_task(conn,user):
    # Compatibility for callers expecting one card. The home page uses the full
    # personal provider and its existing approvals provider instead.
    import work_inbox
    items = work_inbox.home_rows(conn,user)
    return items[0] if items else None


def retry_in_transaction(conn,user,doc,notice_id,note):
    d.writable(conn); user=p.actor(conn,user)
    notice=rows(conn,'SELECT * FROM document_notice WHERE id=? AND document_id=?',(notice_id,doc['id']))
    import advisory_workflow
    managed=advisory_workflow.for_document(conn,doc['id'])
    d.require(notice and (notice[0]['user_id']==user['id'] or p.officer(conn,user,doc)
                         or managed and managed['initiator_id']==user['id']))
    allowed=('failed',) if managed else ('failed','unknown','sending')
    if notice[0]['state'] not in allowed:
        raise ValueError('Only confirmed failed delivery attempts can be retried.' if managed else 'Only unresolved delivery attempts can be retried.')
    if managed:
        import advisory_review
        if not advisory_review.notice_current(conn,doc,notice[0]):raise ValueError('This notice no longer matches the current review stage.')
    d.reason(note)
    conn.execute("UPDATE document_notice SET state='pending',error='' WHERE id=?",(notice_id,))
    from documents_storage import event
    return event(conn,doc['id'],user,'notice_retry',{'notice_id':notice_id,'reason':note})


def retry(conn,user,doc_id,notice_id,note):
    with transaction(conn):
        user=p.actor(conn,user); doc=d.get(conn,user,doc_id)
        retry_in_transaction(conn,user,doc,notice_id,note)
