"""A calendar item's Google Docs draft can be registered in Documents, and the two then link to each other.

Synthetic data only: no relay, Drive, mail or production database."""
import json
import re

import pytest

import documents as d
import documents_calendar as cal
import documents_registration as registration
import storage as st
import tzutil as tz
from tests.test_documents import registry  # noqa: F401

DRAFT = 'https://docs.google.com/document/d/notice1234567890abc/edit'


def hidden(page, key):
    return re.search(r'name="' + key + r'" value="([^"]+)"', page.text)[1]


@pytest.fixture
def meeting(app_mod, viewer):
    c = st.connect(app_mod.DB)
    st.set_setting(c, 'documents.enabled', '1')
    user = st.get_admin_user(c, 'viewer@test.local')
    entry_id = st.cal_create(c, 'Quarterly planning meeting', '2026-12-20', kind='meeting', audience='people',
                             people=[(user['id'], 'attending')], by=user['username'])
    c.execute("INSERT INTO calendar_entry_doc(entry_id, doc_key, needed, doc_url, doc_state, note, rev, updated_by, updated_at) "
              "VALUES (?, 'notice_of_meeting', 1, ?, 'done', '', 1, ?, ?)", (entry_id, DRAFT, user['username'], tz.now_iso()))
    c.commit()
    yield c, user, entry_id
    c.close()


def register_from_calendar(viewer, entry_id):
    form = viewer.get(f'/documents/new?calendar_entry={entry_id}&calendar_doc=notice_of_meeting')
    assert form.status_code == 200, form.text[:500]
    assert 'id="calendar-draft-note"' in form.text and 'Quarterly planning meeting' in form.text
    assert '>Notice of meeting - Quarterly planning meeting</textarea>' in form.text and 'value="Notice of meeting"' in form.text
    payload = dict(csrf=hidden(form, 'csrf'), submission_id=hidden(form, 'submission_id'), direction='OUT',
                   subject='Notice of meeting - Quarterly planning meeting', type='Notice of meeting',
                   drive_url=DRAFT, calendar_entry=str(entry_id))
    return viewer.post('/documents/new', data=payload, follow_redirects=False)


def test_register_draft_links_both_ways(meeting, viewer):
    c, user, entry_id = meeting
    page = viewer.get(f'/calendar/entries/{entry_id}')
    assert f'/documents/new?calendar_entry={entry_id}&amp;calendar_doc=notice_of_meeting' in page.text
    assert 'id="notice-signature-hint"' in page.text and '{{OFFICE_CONNECT_SIGNATURE}}' in page.text
    saved = register_from_calendar(viewer, entry_id)
    assert saved.status_code == 303
    doc_id = c.execute('SELECT document_id FROM document_calendar WHERE entry_id=?', (entry_id,)).fetchone()[0]
    doc = d.raw(c, doc_id)
    assert doc['direction'] == 'OUT' and doc['number'].startswith('BLHSD-OUT-')
    assert c.execute('SELECT file_id FROM document_file_version WHERE document_id=?', (doc_id,)).fetchone()[0] == 'notice1234567890abc'
    linked = c.execute("SELECT detail_json FROM document_event WHERE document_id=? AND action='calendar_confirmed'", (doc_id,)).fetchone()
    assert json.loads(linked[0])['entry_id'] == entry_id
    page = viewer.get(f'/calendar/entries/{entry_id}')
    assert f'Registered {doc["number"]}' in page.text
    assert 'calendar_doc=notice_of_meeting' not in page.text          # no second registration offered
    record = viewer.get(f'/documents/{doc_id}')
    assert f'href="/calendar/entries/{entry_id}"' in record.text and 'Suggest a calendar follow-up' not in record.text


def test_record_hidden_from_a_calendar_viewer_shows_no_details(meeting, viewer, outsider):
    c, user, entry_id = meeting
    register_from_calendar(viewer, entry_id)
    doc_id = c.execute('SELECT document_id FROM document_calendar WHERE entry_id=?', (entry_id,)).fetchone()[0]
    c.execute("UPDATE document SET visibility='restricted' WHERE id=?", (doc_id,)); c.commit()
    number = d.raw(c, doc_id)['number']
    boss = st.get_admin_user(c, 'encoder@test.local')
    c.execute("INSERT INTO calendar_entry_person(entry_id, user_id, role) VALUES (?, ?, 'attending')", (entry_id, boss['id'])); c.commit()
    seen = cal.for_entry(c, boss, st.cal_get(c, entry_id))
    assert seen['by_key']['notice_of_meeting'] == {'hidden': True} and seen['others'] == []
    page = outsider.get(f'/calendar/entries/{entry_id}')
    assert page.status_code == 200
    assert number not in page.text and 'Notice of meeting - Quarterly' not in page.text
    assert 'Someone has registered this draft in Documents.' in page.text and 'calendar_doc=notice_of_meeting' not in page.text


def test_prefill_refuses_items_and_drafts_out_of_reach(meeting, admin, viewer):
    c, user, entry_id = meeting
    other = st.cal_create(c, 'Someone else', '2026-12-21', kind='meeting', audience='people', people=[], by='nobody')
    assert viewer.get(f'/documents/new?calendar_entry={other}&calendar_doc=notice_of_meeting').status_code == 404
    assert viewer.get(f'/documents/new?calendar_entry={entry_id}&calendar_doc=dpo').status_code == 404      # no DPO draft yet
    assert viewer.get(f'/documents/new?calendar_entry={entry_id}&calendar_doc=bogus').status_code == 404


def test_calendar_link_needs_an_outgoing_draft_and_a_visible_item(meeting):
    c, user, entry_id = meeting
    base = {'subject': 'Notice', 'type': 'Notice of meeting', 'calendar_entry': str(entry_id)}
    with pytest.raises(ValueError, match='Outgoing'):
        registration.register(c, user, {**base, 'direction': 'IN', 'submission_id': registration.issue(user)})
    hidden_entry = st.cal_create(c, 'Private', '2026-12-22', kind='meeting', audience='people', people=[], by='nobody')
    before = c.execute('SELECT COUNT(*) FROM document').fetchone()[0]
    with pytest.raises(d.p.Denied):
        registration.register(c, user, {**base, 'direction': 'OUT', 'calendar_entry': str(hidden_entry),
                                        'submission_id': registration.issue(user)})
    assert c.execute('SELECT COUNT(*) FROM document').fetchone()[0] == before     # nothing numbered


def test_inbox_event_date_prefills_the_follow_up(meeting, viewer):
    c, user, entry_id = meeting
    doc = d.register(c, user, {'subject': 'Invitation to a consultation', 'type': 'Invitation or notice of meeting', 'direction': 'IN'})
    c.execute("INSERT INTO document_intake_email(mailbox, message_id, payload_hash, subject, sender, received_at, attachments_json, "
              "document_id, created_at, labels_json) VALUES ('m', 'x1', 'h', 's', 'a@example.invalid', '2026-12-01T09:00:00', '[]', ?, ?, ?)",
              (doc['id'], tz.now_iso(), json.dumps({'event_date': {'value': '2027-01-14', 'confidence': 'medium'}})))
    c.commit()
    assert cal.event_date_hint(c, doc['id']) == '2027-01-14'
    page = viewer.get(f"/documents/{doc['id']}")
    assert 'Suggest a calendar follow-up' in page.text and 'name="day" type="date" value="2027-01-14"' in page.text


# ---- the registered draft becomes a signable version ------------------------------------------------------------

FILE_URL = 'https://drive.google.com/file/d/notice1234567890abc/view'


def test_registering_attaches_the_draft_as_a_version(meeting, viewer, monkeypatch):
    from tests.test_documents import Adapter
    monkeypatch.setattr('documents_operations.get_adapter', lambda: Adapter())
    c, user, entry_id = meeting
    assert register_from_calendar(viewer, entry_id).status_code == 303
    doc_id = c.execute('SELECT document_id FROM document_calendar WHERE entry_id=?', (entry_id,)).fetchone()[0]
    doc = d.raw(c, doc_id)
    version = c.execute('SELECT role, file_id, fingerprint FROM document_file_version WHERE id=?', (doc['current_version'],)).fetchone()
    assert tuple(version) == ('draft', 'notice1234567890abc', 'v1')
    record = viewer.get(f'/documents/{doc_id}')
    assert 'id="calendar-draft-attach"' not in record.text


def test_when_drive_cannot_confirm_it_the_record_offers_the_draft_to_attach(meeting, viewer, monkeypatch):
    class Down:
        def call(self, *args):
            raise ConnectionError('relay unreachable')
    monkeypatch.setattr('documents_operations.get_adapter', lambda: Down())
    c, user, entry_id = meeting
    assert register_from_calendar(viewer, entry_id).status_code == 303      # registration still stands
    doc_id = c.execute('SELECT document_id FROM document_calendar WHERE entry_id=?', (entry_id,)).fetchone()[0]
    assert d.raw(c, doc_id)['current_version'] is None
    record = viewer.get(f'/documents/{doc_id}')
    assert 'id="calendar-draft-attach"' in record.text
    assert f'name="url" type="url" value="{FILE_URL}"' in record.text
    assert '>Draft made from the calendar item.</textarea>' in record.text


def test_a_registered_calendar_notice_can_be_approved_and_signed(registry):
    from tests.test_documents import Adapter
    import documents_operations as ops
    c, users, unit, _ = registry
    author, records, director = users[0], users[1], users[2]
    d.rule_save(c, records, 'Notice', {'type': 'Notice of meeting', 'lead_id': records['id'], 'policy': {
        'approval': 'director', 'signature_required': True, 'ack_required': False, 'release': ['authority'],
        'closure': ['outcome'], 'cutoff': '17:00', 'reminder_time': '08:00'}}, state='active')
    entry_id = st.cal_create(c, 'Planning meeting', '2026-12-20', kind='meeting', audience='people',
                             people=[(author['id'], 'attending')], by=author['username'])
    c.execute("INSERT INTO calendar_entry_doc(entry_id, doc_key, needed, doc_url, doc_state, note, rev, updated_by, updated_at) "
              "VALUES (?, 'notice_of_meeting', 1, ?, 'done', '', 1, 'x', ?)", (entry_id, DRAFT, tz.now_iso()))
    c.commit()
    fields = cal.prefill(c, author, entry_id, 'notice_of_meeting')
    saved = registration.register(c, author, {**fields, 'submission_id': registration.issue(author)})
    assert cal.attach_draft(c, author, saved['document_id'], Adapter()) == ''
    doc = d.raw(c, saved['document_id'])
    doc = d.mutate(c, records, doc['id'], doc['revision'], 'verify', {'verification': 'verified', 'reason': 'checked'})
    doc = d.mutate(c, records, doc['id'], doc['revision'], 'review_route',
                   {'review_class': 'director', 'reviewer_id': director['id'], 'reason': 'Director signs notices'})
    doc = d.mutate(c, director, doc['id'], doc['revision'], 'review', {'decision': 'approved', 'reason': 'Reviewed'})
    assert doc['status'] == 'approved' and doc['approved_version'] == doc['current_version']
    operation = ops.queue(c, director, doc['id'], doc['revision'], 'sign', {'confirmed_fingerprint': 'v1'})
    ops.execute(c, operation, Adapter())
    assert d.raw(c, doc['id'])['signed_version'] is not None
