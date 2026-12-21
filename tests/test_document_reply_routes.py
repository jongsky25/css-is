"""Reply on an incoming record opens an outgoing draft that is linked to it on registration."""
import re
from html import unescape

import pytest

import documents as d
import storage as st


@pytest.fixture
def incoming(app_mod, viewer):
    c = st.connect(app_mod.DB)
    st.set_setting(c, 'documents.enabled', '1')
    user = st.get_admin_user(c, 'viewer@test.local')
    c.execute("INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,'records','2026-10-21')", (user['id'],)); c.commit()
    doc = d.register(c, user, {'subject': 'Request for data', 'type': 'letter', 'direction': 'IN', 'sender': 'Regional office'})
    yield c, user, doc
    c.close()


def hidden(page, key):
    found = re.search(r'name="' + key + r'" value="([^"]*)"', page)
    return found and unescape(found[1])


def relations(c, doc):
    return c.execute('SELECT source_id,kind FROM document_relation WHERE target_id=?', (doc['id'],)).fetchall()


def test_reply_link_opens_an_outgoing_draft_and_links_it_on_save(incoming, viewer):
    c, user, doc = incoming
    record = viewer.get(f"/documents/{doc['id']}").text
    assert f'href="/documents/new?reply_to={doc["id"]}">Reply</a>' in record
    page = viewer.get(f"/documents/new?reply_to={doc['id']}")
    assert page.status_code == 200
    form = page.text
    assert hidden(form, 'reply_to') == str(doc['id'])
    assert re.search(r'<option value="OUT" selected>', form)
    assert f"Replying to <a href=\"/documents/{doc['id']}\">{doc['number']}" in form
    assert 'Re: Request for data' in form
    payload = {'csrf': hidden(form, 'csrf'), 'submission_id': hidden(form, 'submission_id'),
               'reply_to': str(doc['id']), 'direction': 'OUT', 'subject': 'Re: Request for data', 'type': 'letter'}
    saved = viewer.post('/documents/new', data=payload, headers={'Accept': 'application/json'})
    assert saved.status_code == 200, saved.text[:500]
    reply_id = saved.json()['document_id']
    assert c.execute('SELECT direction FROM document WHERE id=?', (reply_id,)).fetchone()[0] == 'OUT'
    assert [tuple(r) for r in relations(c, doc)] == [(reply_id, 'reply')]
    # Both records list each other.
    assert f"/documents/{reply_id}\">" in viewer.get(f"/documents/{doc['id']}").text
    assert f"/documents/{doc['id']}\">{doc['number']}" in viewer.get(f"/documents/{reply_id}").text
    # A retry of the same submission links nothing twice.
    again = viewer.post('/documents/new', data=payload, headers={'Accept': 'application/json'})
    assert again.json()['replayed'] and len(relations(c, doc)) == 1


def test_reply_is_outgoing_only_and_needs_access_to_the_record(incoming, viewer, admin, outsider):
    c, user, doc = incoming
    count = lambda: c.execute('SELECT COUNT(*) FROM document').fetchone()[0]
    assert viewer.get('/documents/new?reply_to=999999').status_code == 404
    form = viewer.get(f"/documents/new?reply_to={doc['id']}").text
    base = {'csrf': hidden(form, 'csrf'), 'submission_id': hidden(form, 'submission_id'), 'subject': 'Re: x', 'type': 'letter'}
    before = count()
    wrong_way = viewer.post('/documents/new', data={**base, 'reply_to': str(doc['id']), 'direction': 'IN'})
    assert wrong_way.status_code == 400 and 'A reply is registered as an Outgoing draft.' in wrong_way.text
    missing = viewer.post('/documents/new', data={**base, 'reply_to': '999999', 'direction': 'OUT'})
    assert missing.status_code == 403 and count() == before and not relations(c, doc)
    # Someone who cannot see the record gets no reply form for it.
    assert not d.p.can_view(c, st.get_admin_user(c, 'encoder@test.local'), doc)
    assert outsider.get(f"/documents/new?reply_to={doc['id']}").status_code == 404


def test_outgoing_records_have_no_reply_link(incoming, viewer):
    c, user, doc = incoming
    out = d.register(c, user, {'subject': 'Our letter', 'type': 'letter', 'direction': 'OUT'})
    assert 'reply_to=' not in viewer.get(f"/documents/{out['id']}").text
