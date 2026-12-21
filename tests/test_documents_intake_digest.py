"""Daily Inbox digest (stage 3 item 11): bell line, opt-in counts-only email, choices page."""
from datetime import datetime, timedelta

import pytest

import documents_intake_digest as digest
import mailer
import storage as st
import tzutil as tz
from test_documents_email import setup, signed  # noqa: F401
from test_documents_email_queue import enable
from test_documents_intake_sort import mail, send

BASE = 'https://office.example.test'


@pytest.fixture
def outbox(monkeypatch):
    import send_reminders
    sent = []
    monkeypatch.setattr(mailer, 'email_configured', lambda: True)
    monkeypatch.setattr(send_reminders, '_send', lambda conn, feature, to, subject, body, html=None:
                        sent.append({'feature': feature, 'to': to, 'subject': subject, 'body': body}) or {'sent': True})
    return sent


def queue(client):
    return send(client, mail(1, 'URGENT: Request for inputs on the Local Investment Plan'),
                mail(2, 'Request for comments on the draft guidelines'),
                mail(3, 'Invitation to the planning workshop'),
                mail(4, 'Automatic reply: Request'))


def test_summary_and_bell_line_for_records_officers_only(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    queue(client)
    s = digest.summary(c, user)
    assert (s['due'], s['action'], s['invitations'], s['open']) == (1, 1, 1, 3)  # the auto-reply was sorted out
    assert s['new'] == 3 and s['new_due'] == 1
    row = digest.bell_row(c, uid)
    assert row == {'text': 'Inbox: 1 due soon · 1 for action (3 new today)', 'url': '/documents/intake?lane=due', 'count': 2}
    pref = digest.save(c, user, 0, 'hide', 'off')
    assert pref['revision'] == 1 and digest.bell_row(c, uid) is None
    with pytest.raises(Exception, match='changed'):
        digest.save(c, user, 0, 'show', 'off')  # stale revision
    with pytest.raises(ValueError):
        digest.save(c, user, 1, 'loud', 'off')
    # Without the records grant there is no line, even with the bell shown.
    digest.save(c, user, 1, 'show', 'off')
    c.execute("DELETE FROM document_role_grant WHERE user_id=? AND role='records'", (uid,)); c.commit()
    assert digest.bell_row(c, uid) is None


def test_email_is_opt_in_counts_only_once_a_day(setup, outbox):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    queue(client)
    now = datetime.fromisoformat(tz.now_iso())
    assert digest.deliver(c, BASE, now=now) == 0  # nobody chose email
    digest.save(c, user, 0, 'show', 'daily')
    assert digest.deliver(c, BASE, dry_run=True, now=now) == 1 and outbox == []
    assert digest.deliver(c, BASE, now=now) == 1
    assert digest.deliver(c, BASE, now=now) == 0  # at most once a day
    m = outbox[0]
    assert m['feature'] == 'job_intake_digest' and m['subject'] == 'Your Inbox digest'
    assert 'Due soon: 1' in m['body'] and 'For action: 1' in m['body'] and BASE + '/documents/intake' in m['body']
    assert 'Investment' not in m['body'] and 'Regional Office' not in m['body']  # no subjects or senders
    assert digest.history(c, user)[0]['state'] == 'sent'
    st.set_email_feature(c, 'job_intake_digest', False)
    assert digest.available(c) is False and digest.deliver(c, BASE, now=now + timedelta(days=1)) == 0


def test_no_email_when_nothing_is_due_or_new(setup, outbox):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    digest.save(c, user, 0, 'show', 'daily')
    assert digest.deliver(c, BASE, now=datetime.fromisoformat(tz.now_iso())) == 0 and outbox == []
    assert digest.bell_row(c, uid) is None


def test_email_preview_is_registered():
    subject, body, html = mailer._PREVIEWS['job_intake_digest']()
    assert subject == 'Your Inbox digest' and 'Sign in to review' in body and '<ul>' in html
    assert 'job_intake_digest' in mailer.FEATURES


def test_digest_page_saves_choices(app_mod, admin):
    from test_documents_routes import token
    c = st.connect(app_mod.DB); st.init_db(c)
    user = st.get_admin_user(c, 'admin@test.local')
    try:
        granted = c.execute("SELECT COUNT(*) FROM document_role_grant WHERE user_id=? AND role='records'", (user['id'],)).fetchone()[0]
        if not granted:
            assert admin.get('/documents/intake/digest').status_code == 200   # The Super Administrator holds the records powers.
        c.execute('INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,?,?)', (user['id'], 'records', 'digest-http'))
        c.commit()
        page = admin.get('/documents/intake/digest')
        assert page.status_code == 200 and 'Daily Inbox digest' in page.text
        rev = digest.preferences(c, user)['revision']
        done = admin.post('/documents/intake/digest', data={'csrf': token(page), 'revision': str(rev), 'bell': 'show', 'email': 'daily'},
                          follow_redirects=False)
        assert done.status_code == 303 and done.headers['location'].endswith('?saved=1')
        assert digest.preferences(c, user)['email'] == 'daily'
        bad = admin.post('/documents/intake/digest', data={'csrf': token(page), 'revision': str(rev), 'bell': 'show', 'email': 'off'})
        assert bad.status_code == 409
    finally:
        c.execute("DELETE FROM document_role_grant WHERE created_at='digest-http'")
        c.execute('DELETE FROM document_intake_digest_pref WHERE user_id=?', (user['id'],))
        c.commit(); c.close()
