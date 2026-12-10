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
