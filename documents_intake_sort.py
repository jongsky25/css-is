"""Intake sorting, stage 1 (docs/DOCUMENT_INTAKE_AGENT_PLAN.md): dismiss noise and group replies.

Rules only, no AI. Everything here is reversible: noise is dismissed with the matching rule as
its reason (returnable from Dismissed), and grouped replies stay in the database, hidden from
the queue while the first email of their conversation is open.
"""
import json
import re
from datetime import datetime, timedelta

import documents as d
import documents_permissions as p
import storage as st
import tzutil as tz
from documents_storage import event

SETTING = 'documents.intake_autosort'
THREAD_DAYS = 30
REPLY_DISMISSED = 'Reply in a dismissed conversation'
REPLY_REGISTERED = 'Reply in the conversation registered as '

GOOGLE_DOMAINS = ('google.com', 'docs.google.com', 'accounts.google.com', 'calendar.google.com')

# key, label shown to people, sender test, subject test. Order matters: the first match wins.
NOISE_RULES = (
    ('office_connect', 'Office Connect message',
     None, r'^summary of failures for google apps script|needs your approval|\boffice connect\b.*\b(reminder|notice|digest)\b'),
    ('google_notice', 'Google notification',
     lambda addr: addr.split('@')[-1] in GOOGLE_DOMAINS and re.search(r'no-?reply|notification', addr.split('@')[0]), None),
    ('auto_reply', 'Automatic reply or delivery notice',
     lambda addr: re.match(r'(mailer-daemon|postmaster)@', addr),
     r'^(automatic reply|auto(matic)?[- ]?reply|out of (the )?office|undeliverable|delivery status notification|mail delivery (failed|subsystem))'),
    ('system_notice', 'System maintenance notice',
     None, r'\b(scheduled )?maintenance of\b|\btemporary inaccessibility\b|\bsystem downtime\b|\bscheduled downtime\b'),
    ('promotion', 'Promotion or advertisement',
     None, r'\brates and packages\b|\bpromo\b|\bspecial offer\b|\bdiscount\b|\bunsubscribe\b'),
)


def enabled(conn):
    return st.get_setting(conn, SETTING, '1') == '1'


def sender_address(sender):
    found = re.findall(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', str(sender or ''))
    return found[-1].lower() if found else ''


def noise_rule(subject, sender):
    subject = str(subject or '').strip().lower()
    addr = sender_address(sender)
    for key, label, sender_test, subject_test in NOISE_RULES:
        if sender_test and addr and sender_test(addr):
            return key, label
        if subject_test and re.search(subject_test, subject):
            return key, label
    return None


def clean_subject(subject):
    s = str(subject or '').lower()
    s = re.sub(r'^\s*(((re|fw|fwd|aw|sv)\s*(\[\d+\])?\s*:|\[external\])\s*)+', '', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s).strip()
    return s


def thread_key(subject, thread_id=''):
    if thread_id:
        return 'gmail:' + thread_id
    s = clean_subject(subject)
    return 'subject:' + s if len(s) >= 12 else ''


def _set_email_state(conn, email_id, state, reason):
    conn.execute('''UPDATE document_intake SET state=?,error=?,revision=revision+1,updated_at=?,claimed_by=NULL,
        claim_until=NULL WHERE email_id=? AND document_id IS NULL AND filing_state='none' ''',
                 (state, reason, tz.now_iso(), email_id))


def _open_head(conn, email):
    if not email['thread_key']:
        return None
    since = (datetime.fromisoformat(email['received_at'].replace('Z', '+00:00')) - timedelta(days=THREAD_DAYS)).isoformat()
    row = conn.execute('''SELECT e.id FROM document_intake_email e JOIN document_intake i ON i.id=e.primary_intake_id
        WHERE e.thread_key=? AND e.id<>? AND e.thread_head_id IS NULL AND e.id<? AND e.received_at>=?
        AND i.state IN ('waiting','attention') AND i.document_id IS NULL ORDER BY e.id LIMIT 1''',
                       (email['thread_key'], email['id'], email['id'], since)).fetchone()
    return row[0] if row else None


def sort_email(conn, actor, email_id):
    """Sort one staged email inside the caller's transaction. Returns 'noise', 'grouped' or ''."""
    email = conn.execute('SELECT * FROM document_intake_email WHERE id=?', (email_id,)).fetchone()
    cols = [c[0] for c in conn.execute('SELECT * FROM document_intake_email LIMIT 0').description]
    email = dict(zip(cols, email))
    primary = email['primary_intake_id']
    rule = noise_rule(email['subject'], email['sender'])
    if rule:
        _set_email_state(conn, email_id, 'dismissed', 'Sorted out: ' + rule[1])
        event(conn, None, actor, 'intake_auto_dismissed', {'intake_id': primary, 'rule': rule[0]})
        return 'noise'
    head = _open_head(conn, email)
    if head:
        conn.execute('UPDATE document_intake_email SET thread_head_id=? WHERE id=?', (head, email_id))
        event(conn, None, actor, 'intake_grouped', {'intake_id': primary, 'head_email_id': head})
        return 'grouped'
    return ''


def label_email(conn, email_id):
    """Stage 2: store suggested labels and prefill empty review fields of the email's open items."""
    import documents_intake_label as labelling
    subject, body, received = conn.execute('SELECT subject,COALESCE(body_text,\'\'),received_at FROM document_intake_email WHERE id=?',
                                           (email_id,)).fetchone()
    labels = labelling.label(subject, body, received)
    conn.execute('UPDATE document_intake_email SET labels_json=? WHERE id=?', (json.dumps(labels), email_id))
    for iid, draft in conn.execute('''SELECT id,draft_json FROM document_intake WHERE email_id=? AND document_id IS NULL
            AND state IN ('waiting','attention') AND claimed_by IS NULL''', (email_id,)).fetchall():
        old = json.loads(draft or '{}')
        new = labelling.prefill(old, labels)
        if new != old:
            conn.execute('UPDATE document_intake SET draft_json=?,revision=revision+1 WHERE id=?', (json.dumps(new), iid))
    return labels


def on_staged(conn, actor, email_id, thread_id=''):
    conn.execute('UPDATE document_intake_email SET thread_key=? WHERE id=?',
                 (thread_key(conn.execute('SELECT subject FROM document_intake_email WHERE id=?', (email_id,)).fetchone()[0], thread_id), email_id))
    if enabled(conn):
        outcome = sort_email(conn, actor, email_id)
        if not outcome:
            label_email(conn, email_id)
        return outcome
    return ''


def replies(conn, email_id):
    from documents_storage import rows
    return rows(conn, '''SELECT e.id,e.subject,e.sender,e.received_at,e.body_text,e.attachments_json,i.id AS intake_id,i.state
        FROM document_intake_email e JOIN document_intake i ON i.id=e.primary_intake_id
        WHERE e.thread_head_id=? ORDER BY e.received_at,e.id''', (email_id,))


def follow_head(conn, actor, email_id, outcome, number=''):
    """Keep a conversation's replies with its first email: dismissed/registered heads take their open
    replies out of the queue; a head returned to the queue brings back replies it took out."""
    if not email_id:
        return
    reply_ids = [r[0] for r in conn.execute('SELECT id FROM document_intake_email WHERE thread_head_id=?', (email_id,))]
    for rid in reply_ids:
        if outcome == 'restored':
            conn.execute('''UPDATE document_intake SET state='waiting',error='',revision=revision+1,updated_at=?
                WHERE email_id=? AND state='dismissed' AND document_id IS NULL AND (error=? OR error LIKE ?)''',
                         (tz.now_iso(), rid, REPLY_DISMISSED, REPLY_REGISTERED + '%'))
        else:
            conn.execute('''UPDATE document_intake SET state='dismissed',error=?,revision=revision+1,updated_at=?,
                claimed_by=NULL,claim_until=NULL WHERE email_id=? AND state IN ('waiting','attention') AND document_id IS NULL
                AND filing_state='none' ''', (REPLY_REGISTERED + number if outcome == 'registered' else REPLY_DISMISSED, tz.now_iso(), rid))
    if reply_ids:
        event(conn, None, actor, 'intake_conversation_' + outcome, {'head_email_id': email_id, 'replies': len(reply_ids)})


def separate(conn, user, intake_id):
    """Make a grouped reply its own queue item again."""
    import documents_intake as intake
    from documents_storage import transaction
    with transaction(conn):
        user = intake.reviewer(conn, user); d.writable(conn)
        row = conn.execute('''SELECT e.id,e.thread_head_id FROM document_intake i JOIN document_intake_email e ON e.id=i.email_id
            WHERE i.id=?''', (intake_id,)).fetchone()
        if not row or not row[1]:
            raise d.Conflict('This email is not grouped in a conversation.')
        conn.execute('UPDATE document_intake_email SET thread_head_id=NULL,thread_key=? WHERE id=?', ('separated:' + str(row[0]), row[0]))
        conn.execute('''UPDATE document_intake SET state='waiting',error='',revision=revision+1,updated_at=?
            WHERE email_id=? AND state='dismissed' AND document_id IS NULL AND (error=? OR error LIKE ?)''',
                     (tz.now_iso(), row[0], REPLY_DISMISSED, REPLY_REGISTERED + '%'))
        if not conn.execute('SELECT labels_json FROM document_intake_email WHERE id=?', (row[0],)).fetchone()[0]:
            label_email(conn, row[0])
        event(conn, None, user, 'intake_separated', {'intake_id': intake_id, 'head_email_id': row[1]})


def sort_queue(conn, user):
    """Workflow administrators: apply the rules to emails already waiting (oldest first)."""
    import documents_intake as intake
    from documents_storage import transaction
    with transaction(conn):
        user = intake._bulk_admin(conn, user); d.writable(conn)
        ids = [r[0] for r in conn.execute('''SELECT e.id FROM document_intake_email e JOIN document_intake i ON i.id=e.primary_intake_id
            WHERE i.state='waiting' AND i.document_id IS NULL AND i.claimed_by IS NULL AND e.thread_head_id IS NULL
            ORDER BY e.received_at,e.id''')]
        counts = {'noise': 0, 'grouped': 0, 'labelled': 0}
        for eid in ids:
            subject = conn.execute('SELECT subject,thread_key,labels_json FROM document_intake_email WHERE id=?', (eid,)).fetchone()
            if not subject[1]:
                conn.execute('UPDATE document_intake_email SET thread_key=? WHERE id=?', (thread_key(subject[0]), eid))
            outcome = sort_email(conn, user, eid)
            if outcome:
                counts[outcome] += 1
            if not outcome and not subject[2]:
                label_email(conn, eid)
                counts['labelled'] += 1
        event(conn, None, user, 'intake_sorted', counts)
    return counts


def configure(conn, user, value):
    import documents_intake as intake
    from documents_storage import transaction
    with transaction(conn):
        user = intake._bulk_admin(conn, user)
        st.set_setting(conn, SETTING, '1' if value == 'yes' else '0')
        event(conn, None, user, 'intake_autosort_' + ('on' if value == 'yes' else 'off'), {})


def repeats(conn, email_id):
    """Files in this email identical to a file in another intake entry (first copy shown)."""
    from documents_storage import rows
    return rows(conn, '''SELECT i.current_name,MIN(o.id) AS first_id,
        (SELECT o2.document_id FROM document_intake o2 WHERE o2.content_key=i.content_key AND o2.document_id IS NOT NULL LIMIT 1) AS document_id
        FROM document_intake i JOIN document_intake o ON o.content_key=i.content_key AND o.id<i.id
            AND COALESCE(o.email_id,0)<>i.email_id
        WHERE i.email_id=? AND i.content_key NOT LIKE 'pending:%' GROUP BY i.id ORDER BY i.id''', (email_id,))
