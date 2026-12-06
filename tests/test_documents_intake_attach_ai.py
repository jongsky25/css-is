"""AI reading of an email attachment's OCR text (`intake_attach`): opt-in, quoted, never stored."""
import json

import httpx
import pytest

import ai_core as ai
import documents_intake as intake
import storage as st
from test_documents_email import setup, signed  # noqa: F401
from test_documents_email_queue import enable
from test_documents_intake_ai import Gemini, units
from test_documents_intake_sort import mail, send

OCR_TEXT = ('MEMORANDUM. To: All Regional Directors. Subject: Submission of the 2027 Local Investment Plan. '
            'All regions are requested to submit their revised plans on or before December 18, 2026. '
            'A private line that must never be stored: room 4B access code.')


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    ai.reset_cooldown()
    monkeypatch.setattr(httpx, 'post', lambda *a, **k: (_ for _ in ()).throw(AssertionError('network in a test')))
    for key in ('CSS_GEMINI_API_KEY', 'CSS_GROQ_API_KEY'):
        monkeypatch.delenv(key, raising=False)
    yield
    ai.reset_cooldown()


class Relay:
    def __init__(self, text=OCR_TEXT):
        self.text, self.calls = text, []

    def call(self, action, payload, operation):
        self.calls.append(action)
        assert action == 'extract' and payload['understanding'] is True
        return {'state': 'confirmed', 'file_id': payload['file_id'], 'content_key': payload['content_key'],
                'fingerprint': payload['fingerprint'], 'suggestions': {'subject': 'Submission of the 2027 LIP'},
                'understanding_text': self.text}


def attachment(c, client):
    body = mail(1, 'FW: memo', attachments=[{'attachment_id': 'a1', 'drive_url': 'https://drive.google.com/file/d/memofile12345/view'}])
    body.pop('body_text')
    send(client, body)
    intake.discover(c, intake.settings(c), {'inbox': 'inbox_folder_123', 'files': [
        {'id': 'memofile12345', 'name': 'LIP memo.pdf', 'fingerprint': 'v1', 'content_key': 'memo-checksum',
         'mime_type': 'application/pdf', 'size': 10, 'email_attachment': True}]})
    return c.execute("SELECT id FROM document_intake WHERE file_id='memofile12345'").fetchone()[0]


def turn_on(c, monkeypatch, attach=True):
    monkeypatch.setenv('CSS_GEMINI_API_KEY', 'test-gemini-key')
    st.set_setting(c, 'ai_mode', 'router')
    st.set_setting(c, 'ai_feature_intake_attach', '1' if attach else '0')


ANSWER = {'summary': 'A memo asking regions to submit revised investment plans by December 18.',
          'type': {'value': 'Memorandum', 'quote': 'MEMORANDUM. To: All Regional Directors.'},
          'action': {'value': 'for action', 'quote': 'All regions are requested to submit their revised plans'},
          'unit': {'value': 'Local Health Planning Section', 'quote': 'Submission of the 2027 Local Investment Plan'},
          'requests': [{'action': 'Submit the revised plan', 'deadline': '2026-12-18', 'quote': 'on or before December 18, 2026'}]}


def test_attachment_ocr_is_read_with_quotes_and_never_stored(setup, monkeypatch):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    u = units(c)
    iid = attachment(c, client)
    fake = Gemini(ANSWER); monkeypatch.setattr(ai, '_http_generate', fake)
    # Off by default: OCR works and nothing goes to AI.
    turn_on(c, monkeypatch, attach=False)
    claimed = intake.claim(c, user, iid, intake.get(c, user, iid)['revision'])
    item = intake.extract(c, user, iid, claimed['revision'], adapter=Relay())
    assert fake.calls == [] and item['ai'] == {}
    turn_on(c, monkeypatch)
    item = intake.extract(c, user, iid, item['revision'], adapter=Relay(), force=True)
    assert len(fake.calls) == 1 and 'Attachment "LIP memo.pdf"' in fake.calls[0]['prompt'] and 'access code' in fake.calls[0]['prompt']
    reading = item['ai']
    assert reading['state'] == 'done' and reading['source'] == 'attachment' and reading['attachment'] == 'LIP memo.pdf'
    assert reading['type']['value'] == 'Memorandum' and reading['unit']['unit_id'] == u['s7']
    assert reading['requests'][0]['deadline'] == '2026-12-18'
    # The OCR text itself is not kept anywhere in the intake tables or the AI log.
    for table in ('document_intake_email', 'document_intake', 'ai_interaction', 'document_event'):
        dump = json.dumps(c.execute(f'SELECT * FROM {table}').fetchall())
        assert 'access code' not in dump, table
    row = c.execute("SELECT provider,prompt_masked FROM ai_interaction WHERE feature='intake_attach'").fetchone()
    assert row == ('gemini', None)
    # Reading the same file again does not ask again; "read again" (force) does.
    item = intake.extract(c, user, iid, item['revision'], adapter=Relay())
    assert len(fake.calls) == 1
    intake.extract(c, user, iid, item['revision'], adapter=Relay(), force=True)
    assert len(fake.calls) == 2


def test_ai_failure_keeps_the_ocr_result(setup, monkeypatch):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    units(c)
    iid = attachment(c, client)
    turn_on(c, monkeypatch)
    monkeypatch.setattr(ai, '_http_generate', Gemini(ai.AIBadResponse('bad')))
    claimed = intake.claim(c, user, iid, intake.get(c, user, iid)['revision'])
    item = intake.extract(c, user, iid, claimed['revision'], adapter=Relay())
    assert item['suggestions']['suggestions']['subject'] == 'Submission of the 2027 LIP'
    assert item['ai']['state'] == 'failed' and item['ai']['source'] == 'attachment'
    import documents_intake_ai as intake_ai
    assert intake_ai.pending(c) == []  # an attachment failure is retried by reading the attachment again
