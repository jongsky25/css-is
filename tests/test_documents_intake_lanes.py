"""Stage 3 sorted queue with synthetic mail: lanes, one-tap confirm and bulk confirm."""
import pytest
import documents as d
import documents_email as email
import documents_intake as intake
import storage as st
from test_documents_email import setup, signed
from test_documents_email_queue import enable
from test_documents_intake import Drive
from test_documents_intake_sort import mail, send

NOW = '2026-12-05T10:00:00+08:00'


def test_lanes_follow_labels_and_one_tap_confirm_registers(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    due, action, invite, info, other = send(client,
        mail(1, '[URGENT] Submission of the quarterly data'),
        mail(2, 'Request for inputs on the Local Investment Plan'),
        mail(3, 'Invitation to the Leadership Summit'),
        mail(4, '[FYI] Updated program schedule'),
        mail(5, 'Hello'))
    counts = intake.lane_counts(c, user, 'waiting', now=NOW)
    assert counts == {'due': 1, 'action': 1, 'invitations': 1, 'information': 1, 'other': 1, 'all': 5}
    for lane, iid in (('due', due), ('action', action), ('invitations', invite), ('information', info), ('other', other)):
        items = intake.list_page(c, user, 'waiting', lane=lane, now=NOW)[0]
        assert [i['id'] for i in items] == [iid], lane
    assert intake.review_counts(c, user, 'waiting', now=NOW, lane='information')['all'] == 1
    assert intake.next_review(c, user, 'waiting', lane='invitations')['id'] == invite
    # Lanes apply to open work only; unknown names fall back to all.
    assert intake.lane_filter('registered', 'due') == 'all' and intake.lane_filter('waiting', 'x') == 'all'
    row = intake.list_page(c, user, 'waiting', lane='information', now=NOW)[0][0]
    assert row['labels']['type']['value'] == 'For information' and row['draft_type'] == 'For information'

    item = intake.get(c, user, info)
    doc = intake.confirm_suggestions(c, user, info, item['revision'], adapter=Drive())
    assert (doc['type'], doc['direction']) == ('For information', 'IN')
    assert intake.get(c, user, info)['state'] == 'registered'
    assert c.execute("SELECT COUNT(*) FROM document_event WHERE action='intake_confirmed'").fetchone()[0] == 1
    # Mail without a suggested type needs the full review; nothing is claimed.
    with pytest.raises(ValueError, match='no suggested type'):
        intake.confirm_suggestions(c, user, other, intake.get(c, user, other)['revision'], adapter=Drive())
    assert intake.get(c, user, other)['claimed_by'] is None
    # Mail that asks for something keeps the full review before its number (owner's decision 1).
    for iid in (due, action, invite):
        with pytest.raises(ValueError, match='Only For-information mail'):
            intake.confirm_suggestions(c, user, iid, intake.get(c, user, iid)['revision'], adapter=Drive())
        assert intake.get(c, user, iid)['claimed_by'] is None and intake.get(c, user, iid)['state'] == 'waiting'
    assert [i['one_tap'] for i in intake.list_page(c, user, 'waiting', now=NOW)[0]] == [False] * 4
    # A stale revision is refused like any other review action.
    late, = send(client, mail(7, '[FYI] Office closure notice'))
    with pytest.raises(d.Conflict):
        intake.confirm_suggestions(c, user, late, intake.get(c, user, late)['revision'] - 1, adapter=Drive())


def test_one_tap_confirm_checks_attachments_with_drive(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    body = mail(6, '[ADVISORY 2026-0053] Dissemination of guidelines', attachments=[
        {'attachment_id': 'attachment1', 'drive_url': 'https://drive.google.com/file/d/sourcefile12345/view'}])
    body.pop('body_text')
    iid, = send(client, body)
    intake.discover(c, intake.settings(c), {'inbox': 'inbox_folder_123', 'files': [
        {'id': 'sourcefile12345', 'name': 'advisory.pdf', 'fingerprint': 'v1', 'content_key': 'md5-1',
         'mime_type': 'application/pdf', 'size': 100, 'email_attachment': True}]})
    drive = Drive()
    doc = intake.confirm_suggestions(c, user, iid, intake.get(c, user, iid)['revision'], adapter=drive)
    assert doc['type'] == 'Advisory' and [call[0] for call in drive.calls] == ['intake_check']


def test_queue_screen_lanes_one_tap_and_bulk_confirm(app_mod, admin, monkeypatch):
    import documents_operations as ops
    from test_documents_routes import token
    c = st.connect(app_mod.DB); st.init_db(c)
    user = st.get_admin_user(c, 'admin@test.local')
    keys = ['enabled', 'gmail_intake_enabled', 'gmail_mailbox', 'gmail_actor_id',
            'drive_intake_enabled', 'drive_inbox', 'drive_filed', 'drive_actor_id']
    old = {key: st.get_setting(c, 'documents.' + key, '') for key in keys}
    try:
        for role in ('records', 'workflow_admin'):
            c.execute('INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,?,?)', (user['id'], role, 'lanes-http'))
        c.commit()
        for key, value in {'enabled': '1', 'gmail_intake_enabled': '1', 'gmail_mailbox': 'office@example.test',
                           'gmail_actor_id': str(user['id'])}.items():
            st.set_setting(c, 'documents.' + key, value)
        intake.configure(c, user, {'enabled': 'yes', 'inbox': 'inbox_folder_123', 'filed': 'filed_folder_123'})
        ids = [email.ingest(c, mail(20 + n, f'[FYI] Lane check bulletin {n}', message_id=f'1a2e{n}aa'))['intake_id'] for n in range(3)]
        monkeypatch.setattr(ops, 'get_adapter', lambda: Drive())
        page = admin.get('/documents/intake?lane=information&q=Lane+check')
        assert page.status_code == 200, page.text
        assert 'For information (3)' in page.text and 'Confirm and register' in page.text
        # The card shows what will be registered before the one tap.
        assert page.text.count('Registers as: [FYI] Lane check bulletin') == 3
        assert 'Why these labels' in page.text and 'from the subject' in page.text
        assert 'Confirm ticked items' in page.text and page.text.count('Include in bulk confirm') == 3
        csrf = token(page)
        back = '/documents/intake?state=waiting&lane=information&q=Lane+check'
        first = intake.get(c, user, ids[0])
        one = admin.post(f'/documents/intake/{ids[0]}', params={'return_to': back}, follow_redirects=False,
                         data={'csrf': csrf, 'action': 'confirm', 'revision': first['revision']})
        assert one.status_code == 303 and one.headers['location'].startswith(back + '&confirmed='), one.text
        assert intake.get(c, user, ids[0])['state'] == 'registered'
        picks = {f'item:{i}': intake.get(c, user, i)['revision'] for i in ids[1:]}
        bulk = admin.post('/documents/intake/confirm', params={'return_to': back}, follow_redirects=False,
                          data={'csrf': csrf, **picks})
        assert bulk.status_code == 303 and 'confirmed_count=2' in bulk.headers['location'] and 'skipped=0' in bulk.headers['location']
        assert all(intake.get(c, user, i)['state'] == 'registered' for i in ids)
        assert '2 registered with the suggested details' in admin.get(bulk.headers['location']).text
        # A stale pick is skipped and left unclaimed; the others are unaffected.
        late = email.ingest(c, mail(25, '[FYI] Lane check bulletin late', message_id='1a2e9aa'))['intake_id']
        stale = admin.post('/documents/intake/confirm', follow_redirects=False,
                           data={'csrf': csrf, f'item:{late}': intake.get(c, user, late)['revision'] - 1})
        assert 'confirmed_count=0' in stale.headers['location'] and 'skipped=1' in stale.headers['location']
        assert intake.get(c, user, late)['claimed_by'] is None
        too_many = {f'item:{n}': 1 for n in range(1000, 1011)}
        assert admin.post('/documents/intake/confirm', data={'csrf': csrf, **too_many}).status_code == 400
    finally:
        c.execute("DELETE FROM document_role_grant WHERE created_at='lanes-http'"); c.commit()
        for key, value in old.items(): st.set_setting(c, 'documents.' + key, value)
        c.close()
