"""Manual and Inbox registration share one rule: incoming mail goes to the Director first,
and a record is verified only when the person who registered it may verify it."""
import pytest

import documents as docs
import documents_registration as registration
from tests.test_work import workspace, intake_fields


def register(conn, user, unit, **extra):
    fields = {**intake_fields(unit), 'intake': 'guided', 'submission_id': registration.issue(user), **extra}
    result = registration.register(conn, user, fields)
    return docs.raw(conn, result['document_id'])


@pytest.mark.parametrize('intake', ['guided', 'legacy'])
def test_records_officer_registration_is_verified_and_waits_for_the_director(workspace, intake):
    conn, users, unit, _ = workspace
    doc = register(conn, users[1], unit, intake=intake)
    assert doc['direction'] == 'IN'
    assert doc['verification'] == 'verified' and doc['instruction_state'] == 'pending'
    # Nobody is assigned before the Director's first instruction.
    assert not conn.execute('SELECT 1 FROM document_assignment WHERE document_id=?', (doc['id'],)).fetchone()
    assert docs.fits(doc, 'verify') and not docs.fits(doc, 'assign')


def test_registration_by_someone_who_cannot_verify_waits_for_verification(workspace):
    conn, users, unit, _ = workspace
    doc = register(conn, users[0], unit)
    assert doc['verification'] == 'pending' and doc['instruction_state'] == 'pending'
    # A records officer verifies, then the record is ready for the Director.
    docs.mutate(conn, users[1], doc['id'], doc['revision'], 'verify', {'verification': 'verified', 'reason': 'Checked the scan'})
    assert docs.raw(conn, doc['id'])['verification'] == 'verified'


def test_outgoing_drafts_do_not_wait_for_the_director(workspace):
    conn, users, unit, _ = workspace
    doc = register(conn, users[1], unit, direction='OUT')
    assert doc['instruction_state'] == 'not_required' and doc['verification'] == 'verified'


import documents_permissions as permissions
import work


@pytest.fixture
def director(workspace, monkeypatch):
    conn, users, unit, _ = workspace
    monkeypatch.setattr(permissions, 'director', lambda c, user: user['id'] == users[4]['id'])
    return users[4]


def instruct(conn, director, doc, lead, unit):
    doc = docs.raw(conn, doc['id'])
    return docs.mutate(conn, director, doc['id'], doc['revision'], 'route_instruction',
                       {'lead_id': lead['id'], 'unit_id': unit, 'reason': 'Prepare the reply'})


def pending(conn, doc):
    return conn.execute('SELECT error FROM document_pending_work WHERE document_id=?', (doc['id'],)).fetchone()


def test_new_shared_work_chosen_for_incoming_mail_starts_with_the_directors_instruction(workspace, director):
    conn, users, unit, _ = workspace
    doc = register(conn, users[1], unit, work_mode='new', scenario='activity', outcome='Hold the activity', propose_steps='yes')
    assert doc['instruction_state'] == 'pending' and pending(conn, doc) == ('',)
    assert conn.execute('SELECT COUNT(*) FROM work_case').fetchone()[0] == 0
    instruct(conn, director, doc, users[1], unit)
    case = conn.execute('SELECT id,creator_id FROM work_case').fetchone()
    assert case and case[1] == users[1]['id'] and not pending(conn, doc)
    assert conn.execute('SELECT COUNT(*) FROM work_task WHERE case_id=?', (case[0],)).fetchone()[0] == 2
    assert [d['id'] for d in work.linked_documents(conn, users[1], case[0])] == [doc['id']]


def test_existing_shared_work_is_linked_with_the_instruction(workspace, director):
    conn, users, unit, _ = workspace
    item = work.create(conn, users[1], {'title': 'Existing work', 'outcome': 'A supported result', 'unit_id': unit})
    doc = register(conn, users[1], unit, work_mode='existing', scenario='inputs', case_selection=f"{item['id']}:{item['revision']}")
    assert not work.linked_documents(conn, users[1], item['id'])
    instruct(conn, director, doc, users[1], unit)
    assert [d['id'] for d in work.linked_documents(conn, users[1], item['id'])] == [doc['id']]


def test_work_that_cannot_start_leaves_the_instruction_and_records_why(workspace, director, monkeypatch):
    conn, users, unit, _ = workspace
    doc = register(conn, users[1], unit, work_mode='new', scenario='activity', outcome='Hold the activity')
    def refuse(*args, **kwargs): raise ValueError('That unit no longer accepts new work.')
    monkeypatch.setattr(work, 'create_in_transaction', refuse)
    instruct(conn, director, doc, users[1], unit)
    assert docs.raw(conn, doc['id'])['instruction_state'] == 'issued'
    assert pending(conn, doc) == ('That unit no longer accepts new work.',)
    assert conn.execute("SELECT 1 FROM document_event WHERE document_id=? AND action='pending_work_failed'", (doc['id'],)).fetchone()
    assert conn.execute('SELECT COUNT(*) FROM work_case').fetchone()[0] == 0


def test_record_page_says_the_work_waits_or_why_it_did_not_start(app_mod, viewer):
    import storage as st
    conn = st.connect(app_mod.DB)
    st.set_setting(conn, 'documents.enabled', '1')
    user = st.get_admin_user(conn, 'viewer@test.local')
    doc = docs.register(conn, user, {'subject': 'Invitation', 'type': 'letter', 'direction': 'IN'})
    conn.execute("INSERT INTO document_pending_work(document_id,actor_id,payload_json,created_at) VALUES (?,?,'{}','2026-12-10')", (doc['id'], user['id']))
    conn.commit()
    assert 'starts when the Director gives the first instruction' in viewer.get(f"/documents/{doc['id']}").text
    conn.execute("UPDATE document_pending_work SET error='The work item was closed.'"); conn.commit()
    assert 'could not start: The work item was closed.' in viewer.get(f"/documents/{doc['id']}").text
    conn.close()
