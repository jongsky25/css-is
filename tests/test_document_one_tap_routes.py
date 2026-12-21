"""One-tap card steps on For me post to the record's own action route."""
import re
from html import unescape
from urllib.parse import urlsplit, parse_qs

import documents as d
from tests.test_document_guidance_routes import detail_record


def instruction(c, user, doc, text='Check the annex'):
    iid = c.execute("INSERT INTO document_directive(document_id,actor_id,text,created_at) VALUES (?,?,?,'2026-10-21')",
                    (doc['id'], user['id'], text)).lastrowid
    c.execute('INSERT INTO document_instruction_recipient VALUES (?,?)', (iid, user['id']))
    c.execute("INSERT INTO document_instruction_tag VALUES (?,'person',?)", (iid, user['id'])); c.commit()
    return iid


def card_form(page, action):
    """The one-tap form for an action, as the browser would submit it."""
    form = re.search(r'<form method="post" action="([^"]+/' + action + r'[^"]*)" class="doc-card-quick">(.*?)</form>', page, re.S)
    assert form, f'no one-tap form for {action}'
    fields = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', form[2]))
    return unescape(form[1]), fields, form[2]


def assignment(c, doc):
    return c.execute('SELECT id,status,outcome FROM document_assignment WHERE document_id=?', (doc['id'],)).fetchone()


def test_mark_read_is_one_tap_and_returns_to_for_me(detail_record, viewer):
    c, user, doc, url = detail_record
    iid = instruction(c, user, doc)
    page = viewer.get('/documents/actions?step_state=all').text
    action, fields, body = card_form(page, 'instruction_read')
    assert fields['directive_id'] == str(iid) and fields['after'] == 'queue' and fields['revision'] == str(doc['revision'])
    assert '>Mark read</button>' in body and 'name="outcome"' not in body
    response = viewer.post(action, data=fields, follow_redirects=False)
    assert response.status_code == 303, response.text[:500]
    target = urlsplit(response.headers['location'])
    assert target.path == '/documents/actions' and parse_qs(target.query)['done'] == ['read']
    assert c.execute('SELECT 1 FROM document_instruction_read WHERE directive_id=? AND user_id=?', (iid, user['id'])).fetchone()
    after = viewer.get(response.headers['location']).text
    assert 'Instruction marked read.' in after and f'-instruction-{iid}"' not in after


def test_only_initial_acknowledgment_allows_a_blank_note_and_still_checks_revision(detail_record, viewer):
    c, user, doc, url = detail_record
    page = viewer.get('/documents/actions').text
    action, fields, body = card_form(page, 'contribution')
    # Acknowledge is the only choice here, so the note is optional.
    assert 'Progress note (optional)' in body
    assert not re.search(r'<input type="text" name="outcome"[^>]* required', body)
    assert 'name="status" value="acknowledged"' in body
    before = tuple(assignment(c, doc))
    # A change by someone else since the page loaded makes the tap stale.
    d.mutate(c, user, doc['id'], doc['revision'], 'deadline', {'due_date': '2026-12-31', 'reason': 'Moved'})
    stale = viewer.post(action, data={**fields, 'status': 'acknowledged', 'outcome': ''}, follow_redirects=False)
    assert stale.status_code == 409 and tuple(assignment(c, doc)) == before
    fresh = d.get(c, user, doc['id'])['revision']
    # Any other update still needs a note.
    blank = viewer.post(action, data={**fields, 'revision': fresh, 'status': 'submitted', 'outcome': ''}, follow_redirects=False)
    assert blank.status_code == 400 and tuple(assignment(c, doc)) == before
    done = viewer.post(action, data={**fields, 'revision': fresh, 'status': 'acknowledged', 'outcome': ''}, follow_redirects=False)
    assert done.status_code == 303 and parse_qs(urlsplit(done.headers['location']).query)['done'] == ['contribution']
    assert tuple(assignment(c, doc))[1:] == ('acknowledged', before[2])
    # Once acknowledged, the next updates need a note again.
    page = viewer.get('/documents/actions').text
    _, _, body = card_form(page, 'contribution')
    assert re.search(r'<input type="text" name="outcome"[^>]* required', body)


def test_acknowledgment_preserves_existing_note_and_can_be_undone(detail_record, viewer):
    c, user, doc, url = detail_record
    c.execute("UPDATE document_assignment SET outcome='Existing note' WHERE document_id=?", (doc['id'],))
    c.commit()
    before = tuple(assignment(c, doc))
    assert 'Output or progress note (optional)<textarea name="outcome">' in viewer.get(url).text
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'contribution')
    saved = viewer.post(action, data={**fields, 'status': 'acknowledged', 'outcome': '   '}, follow_redirects=False)
    assert saved.status_code == 303
    assert tuple(assignment(c, doc))[1:] == ('acknowledged', 'Existing note')
    assert 'Output or progress note<textarea name="outcome" required>' in viewer.get(url).text
    undo, undo_fields = undo_form(viewer.get(saved.headers['location']).text)
    response = viewer.post(undo, data=undo_fields, follow_redirects=False)
    assert response.status_code == 303 and tuple(assignment(c, doc)) == before


def test_blank_acknowledgment_cannot_rewind_progress(detail_record, viewer):
    c, user, doc, url = detail_record
    aid = assignment(c, doc)[0]
    d.mutate(c, user, doc['id'], doc['revision'], 'contribution',
             {'assignment_id': aid, 'status': 'in_progress', 'outcome': 'Started'})
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'contribution')
    response = viewer.post(action, data={**fields, 'status': 'acknowledged'}, follow_redirects=False)
    assert response.status_code == 400
    assert tuple(assignment(c, doc))[1:] == ('in_progress', 'Started')


def test_one_tap_needs_the_session_form_token(detail_record, viewer):
    c, user, doc, url = detail_record
    iid = instruction(c, user, doc)
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'instruction_read')
    response = viewer.post(action, data={**fields, 'csrf': '0' * 64}, follow_redirects=False)
    assert response.status_code == 403
    assert not c.execute('SELECT 1 FROM document_instruction_read WHERE directive_id=?', (iid,)).fetchone()


def test_one_tap_cannot_act_for_someone_else(detail_record, viewer, admin):
    c, user, doc, url = detail_record
    iid = instruction(c, user, doc)
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'instruction_read')
    token = re.search(r'name="csrf" value="([a-f0-9]+)"', admin.get('/documents/new').text)
    assert token, 'the admin needs a valid form token of their own'
    response = admin.post(action, data={**fields, 'csrf': token[1]}, follow_redirects=False)
    assert response.status_code in (403, 404)
    assert 'form expired' not in response.text
    assert not c.execute('SELECT 1 FROM document_instruction_read WHERE directive_id=?', (iid,)).fetchone()


def test_one_tap_never_returns_off_site(detail_record, viewer):
    c, user, doc, url = detail_record
    instruction(c, user, doc)
    _, fields, _ = card_form(viewer.get('/documents/actions').text, 'instruction_read')
    response = viewer.post(f"{url}/instruction_read?return_to=https://evil.test/documents/actions",
                           data=fields, follow_redirects=False)
    assert response.status_code == 303 and response.headers['location'].startswith(f"/documents/{doc['id']}")


def undo_form(page):
    form = re.search(r'<form method="post" action="([^"]+)" class="doc-notice-undo">(.*?)</form>', page, re.S)
    assert form, 'no Undo in the notice'
    return unescape(form[1]), dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', form[2]))


def test_mark_read_can_be_undone_from_the_notice(detail_record, viewer):
    c, user, doc, url = detail_record
    iid = instruction(c, user, doc)
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'instruction_read')
    notice = viewer.get(viewer.post(action, data=fields, follow_redirects=False).headers['location']).text
    undo, undo_fields = undo_form(notice)
    assert '/instruction_unread' in undo and undo_fields['directive_id'] == str(iid)
    response = viewer.post(undo, data=undo_fields, follow_redirects=False)
    assert response.status_code == 303 and parse_qs(urlsplit(response.headers['location']).query)['done'] == ['undone']
    assert not c.execute('SELECT 1 FROM document_instruction_read WHERE directive_id=?', (iid,)).fetchone()
    after = viewer.get(response.headers['location']).text
    assert 'Undone.' in after and f'-instruction-{iid}"' in after and 'doc-notice-undo' not in after


def test_contribution_update_can_be_undone_and_history_keeps_both(detail_record, viewer):
    c, user, doc, url = detail_record
    before = tuple(assignment(c, doc))
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'contribution')
    saved = viewer.post(action, data={**fields, 'status': 'acknowledged', 'outcome': 'On it'}, follow_redirects=False)
    undo, undo_fields = undo_form(viewer.get(saved.headers['location']).text)
    assert '/contribution_undo' in undo
    response = viewer.post(undo, data=undo_fields, follow_redirects=False)
    assert response.status_code == 303, response.text[:500]
    assert tuple(assignment(c, doc)) == before
    history = [r[0] for r in c.execute('SELECT action FROM document_event WHERE document_id=? ORDER BY id', (doc['id'],))]
    assert history[-2:] == ['contribution', 'contribution_undo']
    again = viewer.post(undo, data={**undo_fields, 'revision': d.get(c, user, doc['id'])['revision']}, follow_redirects=False)
    assert again.status_code == 409 and tuple(assignment(c, doc)) == before


def test_undo_is_refused_when_late_or_overtaken(detail_record, viewer, monkeypatch):
    c, user, doc, url = detail_record
    iid = instruction(c, user, doc)
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'instruction_read')
    notice = viewer.get(viewer.post(action, data=fields, follow_redirects=False).headers['location']).text
    undo, undo_fields = undo_form(notice)
    monkeypatch.setattr(d, 'UNDO_MINUTES', -1)
    late = viewer.post(undo, data=undo_fields, follow_redirects=False)
    assert late.status_code == 400 and c.execute('SELECT 1 FROM document_instruction_read WHERE directive_id=?', (iid,)).fetchone()
    monkeypatch.setattr(d, 'UNDO_MINUTES', 15)
    # A contribution changed again after the update cannot be rolled back.
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'contribution')
    saved = viewer.post(action, data={**fields, 'status': 'acknowledged', 'outcome': 'On it'}, follow_redirects=False)
    undo, undo_fields = undo_form(viewer.get(saved.headers['location']).text)
    current = d.get(c, user, doc['id'])
    aid = assignment(c, doc)[0]
    d.mutate(c, user, doc['id'], current['revision'], 'contribution', {'assignment_id': aid, 'status': 'in_progress', 'outcome': 'Started'})
    overtaken = viewer.post(undo, data={**undo_fields, 'revision': d.get(c, user, doc['id'])['revision']}, follow_redirects=False)
    assert overtaken.status_code == 409 and tuple(assignment(c, doc))[1:] == ('in_progress', 'Started')


def test_only_the_person_who_saved_an_update_can_undo_it(detail_record, viewer, admin):
    c, user, doc, url = detail_record
    action, fields, _ = card_form(viewer.get('/documents/actions').text, 'contribution')
    saved = viewer.post(action, data={**fields, 'status': 'acknowledged', 'outcome': 'On it'}, follow_redirects=False)
    undo, undo_fields = undo_form(viewer.get(saved.headers['location']).text)
    token = re.search(r'name="csrf" value="([a-f0-9]+)"', admin.get('/documents/new').text)[1]
    response = admin.post(undo, data={**undo_fields, 'csrf': token}, follow_redirects=False)
    assert response.status_code in (403, 404) and 'form expired' not in response.text
    assert tuple(assignment(c, doc))[1:] == ('acknowledged', 'On it')
