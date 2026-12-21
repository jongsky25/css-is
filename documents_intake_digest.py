"""Intake sorting, stage 3 item 11 (docs/DOCUMENT_INTAKE_AGENT_PLAN.md): the daily Inbox digest.

For records officers only (the `records` grant that opens the Inbox):
1. Bell: a live line with the emails due soon and for action, and how many arrived in the last
   day. On by default; each person can hide it.
2. Email: an opt-in daily message sent by the existing daily reminder sweep. Like other document
   email it carries counts and a sign-in link only: no subjects, senders or deadlines. It goes
   out only when something is due soon or new, at most once a day, and an administrator can
   switch it off at /admin/email (`job_intake_digest`).
Telegram is not used: the Telegram daily brief is on demand and has no scheduled delivery.
"""
from datetime import datetime, timedelta
from urllib.parse import urlsplit

import documents as d
import documents_intake as intake
import documents_permissions as p
import mailer
import storage as st
import tzutil as tz
from documents_storage import rows, transaction

FEATURE = 'job_intake_digest'
NEW_HOURS = 24


def preferences(conn, user):
    user = p.actor(conn, user)
    found = rows(conn, 'SELECT * FROM document_intake_digest_pref WHERE user_id=?', (user['id'],))
    return found[0] if found else {'user_id': user['id'], 'bell': 'show', 'email': 'off', 'revision': 0}


def save(conn, user, revision, bell, email):
    with transaction(conn):
        user = intake.reviewer(conn, user)
        current = preferences(conn, user)
        if str(revision) != str(current['revision']):
            raise d.Conflict('Your digest choices changed. Reload and try again.')
        if bell not in ('show', 'hide') or email not in ('off', 'daily'):
            raise ValueError('Choose valid digest options.')
        conn.execute('''INSERT INTO document_intake_digest_pref(user_id,bell,email,revision,updated_at) VALUES (?,?,?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET bell=excluded.bell,email=excluded.email,revision=excluded.revision,
            updated_at=excluded.updated_at''', (user['id'], bell, email, current['revision'] + 1, tz.now_iso()))
    return preferences(conn, user)


def summary(conn, user, now=None):
    """Counts of open emails waiting for review, by lane, and how many arrived in the last day."""
    user = intake.reviewer(conn, user)
    now = now or tz.now_iso()
    lanes = intake.lane_counts(conn, user, 'waiting', now=now)
    since = (datetime.fromisoformat(now) - timedelta(hours=NEW_HOURS)).isoformat(timespec='seconds')
    params = {'viewer': user['id'], 'now': now, 'soon': intake._soon(now), 'query': '', 'since': since}
    new = dict(conn.execute('SELECT ' + intake.LANE_SQL + ',COUNT(*) FROM document_intake i LEFT JOIN document d ON d.id=i.document_id'
                            + intake.LANE_JOIN + 'WHERE ' + intake.QUEUE_VISIBLE + " AND i.state='waiting' AND lane_e.created_at>=:since GROUP BY 1",
                            params))
    attention = intake.review_counts(conn, user, 'attention', now=now)['all']
    return {'open': lanes.get('all', 0), 'due': lanes.get('due', 0), 'action': lanes.get('action', 0),
            'invitations': lanes.get('invitations', 0), 'information': lanes.get('information', 0),
            'new': sum(new.values()), 'new_due': new.get('due', 0), 'new_action': new.get('action', 0),
            'attention': attention}


def bell_row(conn, user_id):
    """One bell line for records officers who keep it shown; None when there is nothing to chase."""
    user = {'id': user_id}
    if not d.enabled(conn) or not intake.can_review(conn, p.actor(conn, user)):
        return None
    if preferences(conn, user)['bell'] != 'show':
        return None
    s = summary(conn, user)
    if not (s['due'] or s['action']):
        return None
    parts = [f"{s['due']} due soon"] if s['due'] else []
    if s['action']:
        parts.append(f"{s['action']} for action")
    text = 'Inbox: ' + ' · '.join(parts) + (f" ({s['new']} new today)" if s['new'] else '')
    return {'text': text, 'url': '/documents/intake?lane=' + ('due' if s['due'] else 'action'), 'count': s['due'] + s['action']}


def available(conn):
    return d.enabled(conn) and st.email_feature_enabled(conn, FEATURE) and mailer.email_configured()


def history(conn, user):
    user = p.actor(conn, user)
    return rows(conn, 'SELECT delivery_date,state FROM document_intake_digest WHERE user_id=? ORDER BY id DESC LIMIT 10', (user['id'],))


def _recipient(conn, user):
    rp = st.get_rp(conn, user['rp_id']) if user.get('rp_id') else None
    recipient = (rp.get('email') if rp else None) or user['username']
    return recipient if recipient and '@' in recipient else ''


def deliver(conn, base, dry_run=False, now=None):
    """Called by the daily reminder sweep. The day is claimed before sending; an uncertain send is never retried."""
    if not available(conn) or urlsplit(base).scheme not in ('https', 'http') or not urlsplit(base).netloc:
        return 0
    now = now or tz.now_local()
    day = now.date().isoformat()
    count = 0
    for pref in rows(conn, "SELECT user_id FROM document_intake_digest_pref WHERE email='daily' ORDER BY user_id"):
        uid = pref['user_id']
        try:
            user = p.actor(conn, {'id': uid})
        except p.Denied:
            continue
        if not intake.can_review(conn, user) or not _recipient(conn, user):
            continue
        if conn.execute('SELECT 1 FROM document_intake_digest WHERE user_id=? AND delivery_date=?', (uid, day)).fetchone():
            continue
        s = summary(conn, user, now.isoformat(timespec='seconds'))
        if not (s['due'] or s['new']):
            continue  # Nothing due soon and nothing new: no email.
        if dry_run:
            count += 1
            continue
        with transaction(conn):
            try:
                batch = conn.execute("INSERT INTO document_intake_digest(user_id,delivery_date,state,created_at) VALUES (?,?,'sending',?)",
                                     (uid, day, tz.now_iso())).lastrowid
            except Exception:
                continue  # Another sweep claimed the day.
        subject, body, html = mailer.intake_digest_message(base.rstrip('/') + '/documents/intake', s)
        try:
            from send_reminders import _send
            result = _send(conn, FEATURE, _recipient(conn, user), subject, body, html=html)
            state = 'sent' if result.get('sent') else 'unknown'
        except Exception:
            state = 'unknown'
        with transaction(conn):
            conn.execute('UPDATE document_intake_digest SET state=? WHERE id=?', (state, batch))
        count += state == 'sent'
    return count
