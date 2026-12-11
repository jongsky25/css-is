"""The Super Administrator manages Documents and can act on every record (owner decision, December 11, 2026).

Synthetic data only. Signing still needs an explicit Signatory grant, the role is read from the account rather than the
session, and standing access does not put the Super Administrator on every record's notices."""
import pytest

import documents as d
import documents_permissions as p
import storage as st
from documents_storage import rows
from tests.test_documents import registry, register  # noqa: F401


@pytest.fixture
def boss(registry):
    c, users, unit, _ = registry
    uid = st.create_admin_user(c, 'super@example.test', 'hash', 'salt', 'admin', active=True)
    return st.get_admin_user_by_id(c, uid)


def restricted_record(c, users, unit):
    doc = register(c, users[0], unit)
    doc = d.mutate(c, users[1], doc['id'], doc['revision'], 'access',
                   {'visibility': 'restricted', 'viewers': [users[1]['id']], 'reason': 'Sensitive'})
    return doc


def test_sees_and_lists_every_record_including_restricted_ones(registry, boss):
    c, users, unit, _ = registry
    doc = restricted_record(c, users, unit)
    assert d.get(c, boss, doc['id'])['id'] == doc['id']
    assert doc['id'] in [x['id'] for x in d.list_visible(c, boss)]
    with pytest.raises(p.Denied):                        # ordinary staff still cannot
        d.get(c, users[3], doc['id'])


def test_holds_every_management_role_but_signs_only_with_a_grant(registry, boss):
    c, users, unit, _ = registry
    for role in ('records', 'workflow_admin', 'grant_admin'):
        assert p.has_role(c, boss, role, unit)
    assert not p.has_role(c, boss, 'signatory', unit)
    d.grant(c, boss, boss['id'], 'signatory')            # but can grant it, to anyone including themselves
    assert p.has_role(c, boss, 'signatory', unit)


def test_acts_on_any_record_and_routes_reviews_to_themselves(registry, boss):
    c, users, unit, _ = registry
    doc = register(c, users[0], unit, 'OUT')
    assert p.officer(c, boss, doc) and p.can_work(c, boss, doc) and p.can_release(c, boss, doc)
    doc = d.mutate(c, boss, doc['id'], doc['revision'], 'verify', {'verification': 'verified', 'reason': 'Checked'})
    assert doc['verification'] == 'verified'
    assert p.director(c, boss) and p.director_for(c, boss, unit)


def test_is_not_sent_every_records_notices(registry, boss):
    c, users, unit, _ = registry
    doc = register(c, users[0], unit)
    assert not rows(c, 'SELECT 1 FROM document_notice WHERE document_id=? AND user_id=?', (doc['id'], boss['id']))
    assert not p.officer(c, boss, doc, include_super=False)


def test_a_claimed_role_or_a_deactivated_account_gets_nothing(registry, boss):
    c, users, unit, _ = registry
    doc = restricted_record(c, users, unit)
    forged = {**users[3], 'role': 'admin'}               # the session says admin; the account says otherwise
    assert not p.can_view(c, forged, doc) and not p.has_role(c, forged, 'workflow_admin')
    c.execute('UPDATE admin_user SET active=0 WHERE id=?', (boss['id'],)); c.commit()
    assert not p.can_view(c, boss, doc) and not p.has_role(c, boss, 'grant_admin')
