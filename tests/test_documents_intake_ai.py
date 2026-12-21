"""Stage 5 intake AI with a faked Gemini call: gating, quotes, tiers, background step, review page."""
import json

import httpx
import pytest

import ai_core as ai
import documents_intake as intake
import documents_intake_ai as intake_ai
import storage as st
from test_documents_email import setup, signed
from test_documents_email_queue import enable
from test_documents_intake_sort import mail, send


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    ai.reset_cooldown()
    monkeypatch.setattr(httpx, 'post', lambda *a, **k: (_ for _ in ()).throw(AssertionError('network in a test')))
    for key in ('CSS_GEMINI_API_KEY', 'CSS_GROQ_API_KEY'):
        monkeypatch.delenv(key, raising=False)
    yield
    ai.reset_cooldown()


class Gemini:
    """Records each call; answers with the given parsed JSON."""
    def __init__(self, answer):
        self.answer, self.calls = answer, []

    def __call__(self, prompt, **kw):
        self.calls.append({'prompt': prompt, **kw})
        if isinstance(self.answer, Exception):
            raise self.answer
        return {'text': json.dumps(self.answer), 'parsed': self.answer, 'tokens_in': 1, 'tokens_out': 1,
                'latency_ms': 5, 'model': 'gemini-model'}


def full(call):
    return 'requests' in call['response_schema']['properties']


def turn_on(c, monkeypatch, *, full_reading=True):
    monkeypatch.setenv('CSS_GEMINI_API_KEY', 'test-gemini-key')
    st.set_setting(c, 'ai_mode', 'router')
    st.set_setting(c, 'ai_feature_intake_label', '1')
    st.set_setting(c, 'ai_feature_intake_read', '1' if full_reading else '0')


def units(c):
    return {'s5': st.add_org_unit(c, 'Data Systems, Analytics and Innovation Section', 'section', 'BLHSD/OD4/LHSIID/S5'),
            's7': st.add_org_unit(c, 'Local Health Planning Section', 'section', 'BLHSD/OD3/LHPFD/S7')}


BODY = 'Good day. Kindly submit your comments on the attached guidelines on or before December 18, 2026. Thank you.'


def test_intake_features_are_opt_in_and_full_reading_uses_only_the_existing_gemini_key(setup, monkeypatch):
    c, path, uid, client = setup
    st.set_setting(c, 'ai_mode', 'router')
    fake = Gemini({'summary': 'x'}); monkeypatch.setattr(ai, '_http_generate', fake)
    monkeypatch.setenv('CSS_GROQ_API_KEY', 'test-groq-key'); st.set_setting(c, 'ai_fallback_enabled', '1')
    st.set_setting(c, 'ai_feature_intake_read', '1')
    with pytest.raises(ai.AIUnavailable, match='Gemini is not configured'):
        ai.ask(c, None, 'intake_read', 'p')  # Groq alone never serves the full reading
    monkeypatch.setenv('CSS_GEMINI_API_KEY', 'test-gemini-key')
    with pytest.raises(ai.AIUnavailable):
        ai.ask(c, None, 'intake_label', 'p')  # off until an administrator turns it on
    result, _ = ai.ask(c, None, 'intake_read', 'p')
    assert len(fake.calls) == 1 and result['model'] == 'gemini-model'
    row = c.execute("SELECT provider,prompt_masked FROM ai_interaction WHERE feature='intake_read' ORDER BY id DESC LIMIT 1").fetchone()
    assert row == ('gemini', None)  # email text is never kept in the AI log


def test_validation_keeps_only_quoted_allowed_values():
    us = [{'id': 5, 'name': 'Data Systems, Analytics and Innovation Section'}]
    parsed = {'summary': ' Asks for comments\n on guidelines by Dec 18. ',
              'type': {'value': 'request for inputs or comments', 'quote': 'Kindly submit your comments'},
              'action': {'value': 'for comments', 'quote': 'not in the email at all'},
              'unit': {'value': 'Made-up Office', 'quote': 'Kindly submit your comments'},
              'requests': [{'action': 'Submit comments', 'deadline': '2026-12-18', 'quote': 'on or before December 18, 2026'},
                           {'action': 'Invented', 'deadline': '18 Dec', 'quote': 'Something never written'},
                           {'action': 'Reply', 'deadline': 'soon', 'quote': 'submit your   comments on the attached'}]}
    out = intake_ai.validate(parsed, 'Guidelines', BODY, us, full=True)
    assert out['summary'] == 'Asks for comments on guidelines by Dec 18.'
    assert out['type'] == {'value': 'Request for inputs or comments', 'quote': 'Kindly submit your comments'}
    assert 'action' not in out and 'unit' not in out
    assert out['requests'] == [{'action': 'Submit comments', 'deadline': '2026-12-18', 'quote': 'on or before December 18, 2026'},
                               {'action': 'Reply', 'deadline': '', 'quote': 'submit your comments on the attached'}]
    assert 'requests' not in intake_ai.validate(parsed, 'Guidelines', BODY, us, full=False)


def test_background_step_reads_unlabelled_mail_and_fills_only_empty_type(setup, monkeypatch):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    u = units(c)
    plain, labelled = send(client, mail(1, 'Hello', body_text=BODY),
                           mail(2, 'Request for inputs on the dashboard', body_text='Please send by Friday.'))
    assert intake_ai.run_pending(c) == 0  # nothing happens until an administrator turns it on
    turn_on(c, monkeypatch, full_reading=False)
    fake = Gemini({'summary': 'Asks for comments on the guidelines.',
                   'type': {'value': 'Request for inputs or comments', 'quote': 'Kindly submit your comments'},
                   'action': {'value': 'for comments', 'quote': 'submit your comments on the attached guidelines'},
                   'unit': {'value': 'Local Health Planning Section', 'quote': 'comments on the attached guidelines'}})
    monkeypatch.setattr(ai, '_http_generate', fake)
    assert intake_ai.run_pending(c, limit=5) == 2
    item = intake.get(c, user, plain)
    assert item['ai']['state'] == 'done' and item['ai']['tier'] == 'quick' and item['ai']['unit']['unit_id'] == u['s7']
    assert item['draft']['type'] == 'Request for inputs or comments'
    assert len(fake.calls) == 1 and 'Unit options:' in fake.calls[0]['prompt'] and not full(fake.calls[0])
    # The rules already labelled and routed the second email: nothing was sent.
    assert intake.get(c, user, labelled)['ai']['state'] == 'not_needed'
    assert intake_ai.run_pending(c) == 0


def test_long_or_unsure_mail_gets_full_reading_and_failures_wait_a_day(setup, monkeypatch):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    units(c)
    long_body = BODY + ' ' + 'Background paragraph. ' * 300
    iid, = send(client, mail(3, 'Hello again', body_text=long_body))
    turn_on(c, monkeypatch)
    monkeypatch.setattr(ai, '_http_generate', Gemini(ai.AIBadResponse('bad')))
    assert intake_ai.run_pending(c) == 1
    assert intake.get(c, user, iid)['ai'] == {**intake.get(c, user, iid)['ai'], 'state': 'failed', 'tier': 'full'}
    assert intake_ai.pending(c) == []  # retried on a later day, not every tick
    fake = Gemini({'summary': 's', 'type': {'value': '', 'quote': ''}, 'action': {'value': '', 'quote': ''},
                   'unit': {'value': '', 'quote': ''},
                   'requests': [{'action': 'Submit comments', 'deadline': '2026-12-18', 'quote': 'on or before December 18, 2026'}]})
    monkeypatch.setattr(ai, '_http_generate', fake)
    email = c.execute('SELECT * FROM document_intake_email WHERE primary_intake_id=?', (iid,)).fetchone()
    record = intake_ai.read(c, dict(zip([d[0] for d in c.execute('SELECT * FROM document_intake_email').description], email)))
    assert record['tier'] == 'full' and full(fake.calls[0]) and record['requests'][0]['deadline'] == '2026-12-18'
    assert len(fake.calls[0]['prompt']) > intake_ai.SIMPLE_CHARS


def test_review_page_shows_ai_reading_and_reads_on_request(app_mod, admin, monkeypatch):
    import documents_email as email
    from test_documents_routes import token
    c = st.connect(app_mod.DB); st.init_db(c)
    user = st.get_admin_user(c, 'admin@test.local')
    keys = ['documents.enabled', 'documents.gmail_intake_enabled', 'documents.gmail_mailbox', 'documents.gmail_actor_id',
            'documents.drive_intake_enabled', 'documents.drive_inbox', 'documents.drive_filed', 'documents.drive_actor_id',
            'ai_mode', 'ai_feature_intake_label', 'ai_feature_intake_read']
    old = {key: st.get_setting(c, key, None) for key in keys}
    try:
        c.execute('INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,?,?)', (user['id'], 'records', 'intake-ai-http'))
        c.execute('INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,?,?)', (user['id'], 'workflow_admin', 'intake-ai-http'))
        c.commit()
        for key, value in {'enabled': '1', 'gmail_intake_enabled': '1', 'gmail_mailbox': 'office@example.test',
                           'gmail_actor_id': str(user['id'])}.items():
            st.set_setting(c, 'documents.' + key, value)
        intake.configure(c, user, {'enabled': 'yes', 'inbox': 'inbox_folder_123', 'filed': 'filed_folder_123'})
        iid = email.ingest(c, mail(28, 'Hello from the region', body_text=BODY, message_id='a1b2c3aa'))['intake_id']
        page = admin.get(f'/documents/intake/{iid}')
        assert page.status_code == 200 and 'AI reading' not in page.text  # AI off: no section, no button
        turn_on(c, monkeypatch)
        monkeypatch.setattr(ai, '_http_generate', Gemini({
            'summary': 'The region asks for comments on the guidelines.',
            'type': {'value': 'Request for inputs or comments', 'quote': 'Kindly submit your comments'},
            'action': {'value': 'for comments', 'quote': 'Kindly submit your comments'}, 'unit': {'value': '', 'quote': ''}}))
        page = admin.get(f'/documents/intake/{iid}')
        assert 'Read with AI' in page.text
        item = intake.get(c, user, iid)
        done = admin.post(f'/documents/intake/{iid}', data={'csrf': token(page), 'action': 'ai_read', 'revision': item['revision']},
                          follow_redirects=False)
        assert done.status_code == 303 and done.headers['location'].endswith('?ai=done'), done.text
        shown = admin.get(done.headers['location'])
        assert 'The region asks for comments on the guidelines.' in shown.text and '“Kindly submit your comments”' in shown.text
        assert 'Read again with AI' in shown.text and 'Full AI reading' in shown.text
    finally:
        c.execute("DELETE FROM document_role_grant WHERE created_at='intake-ai-http'")
        for key, value in old.items():
            if value is None: c.execute('DELETE FROM app_setting WHERE key=?', (key,))
            else: c.execute('UPDATE app_setting SET value=? WHERE key=?', (value, key))
        c.commit(); c.close()


def test_director_suggestion_falls_back_to_ai_unit(setup):
    import documents as d
    import documents_routing as routing
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    u = units(c)
    iid, = send(client, mail(7, 'Hello', body_text=BODY))
    item = intake.get(c, user, iid)
    from test_documents_intake import Drive
    doc = intake.register(c, user, iid, intake.claim(c, user, iid, item['revision'])['revision'],
                          {**item['draft'], 'type': 'Letter', 'confirmed': 'yes'}, adapter=Drive())
    assert routing.for_document(c, d.raw(c, doc['id'])) is None
    c.execute('UPDATE document_intake_email SET ai_json=? WHERE document_id=?', (json.dumps(
        {'state': 'done', 'unit': {'value': 'Local Health Planning Section', 'unit_id': u['s7'], 'quote': 'comments on the attached'}}), doc['id']))
    c.commit()
    s = routing.for_document(c, d.raw(c, doc['id']))
    assert s['unit']['id'] == u['s7'] and s['confidence'] == 'AI' and s['matches'][0]['ai']
