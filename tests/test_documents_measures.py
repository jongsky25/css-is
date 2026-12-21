"""Phase 5 measures: registrations by route, time to register and the end-of-day Inbox backlog."""
import json
from datetime import datetime

import pytest

import documents as d
import documents_intake as intake
import documents_measures as measures
import storage as st
from test_documents_email import setup  # noqa: F401  (fixture)
from test_documents_email_queue import enable
from test_documents_intake import Drive
from test_documents_intake_sort import mail, send

NOW = datetime(2026, 12, 10, 12, 0)


@pytest.fixture
def office(app_mod):
    c = st.connect(app_mod.DB)
    st.set_setting(c, 'documents.enabled', '1')
    user = st.get_admin_user(c, 'viewer@test.local')
    c.execute("INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,'records','2026-10-21')", (user['id'],)); c.commit()
    yield c, user
    c.close()


def item(c, key, arrived, state, updated=None, doc=None, email_id=None):
    return c.execute('''INSERT INTO document_intake(file_id,source_folder,original_name,current_name,mime_type,fingerprint,
        content_key,discovered_at,updated_at,state,document_id,email_id) VALUES (?,'f',?,?,'application/pdf',?,?,?,?,?,?,?)''',
        (key, key, key, key, key, arrived, updated or arrived, state, doc, email_id)).lastrowid


def confirmed(c, user, doc, at, detail):
    c.execute("INSERT INTO document_event(document_id,actor_id,action,detail_json,occurred_at,recorded_at) VALUES (?,?,'intake_confirmed',?,?,?)",
              (doc, user['id'], json.dumps(detail), at, at))


def email(c, key, head=None):
    eid = c.execute('''INSERT INTO document_intake_email(mailbox,message_id,payload_hash,subject,sender,received_at,attachments_json,created_at)
        VALUES ('m',?,?,?,'s','2026-12-09T09:00','[]','2026-12-09T09:00')''', (key, key, key)).lastrowid
    c.execute('UPDATE document_intake_email SET thread_head_id=? WHERE id=?', (head or eid, eid))
    return eid


def test_routes_hours_and_end_of_day_backlog(office):
    c, user = office
    reviewed, tapped, manual = (d.register(c, user, {'subject': s, 'type': 'letter', 'direction': 'IN'})['id']
                                for s in ('Reviewed letter', 'Tapped notice', 'Walk-in letter'))
    outgoing = d.register(c, user, {'subject': 'Our reply', 'type': 'letter', 'direction': 'OUT'})['id']
    a = item(c, 'a', '2026-12-08T09:00:00', 'registered', doc=reviewed)
    b = item(c, 'b', '2026-12-08T10:00:00', 'registered', doc=tapped)
    item(c, 'c', '2026-12-09T08:00:00', 'waiting')
    item(c, 'd', '2026-12-07T08:00:00', 'dismissed', updated='2026-12-09T09:00:00')
    head = email(c, 'head')
    item(c, 'e', '2026-12-09T09:00:00', 'waiting', email_id=email(c, 'reply', head))  # reviewed with its first email
    confirmed(c, user, reviewed, '2026-12-08T15:00:00', {'intake_ids': [a], 'one_tap': False})
    confirmed(c, user, tapped, '2026-12-09T10:00:00', {'intake_ids': [b], 'one_tap': True})
    confirmed(c, user, manual, '2026-12-09T11:00:00', {'scenario': 'reference'})  # New document's guided path
    c.commit()

    result = measures.summary(c, NOW, days=60, backlog_days=4)  # the test clock registers on 2026-10-20
    routes = {r['key']: r for r in result['routes']}
    assert (routes['review']['count'], routes['review']['median_hours'], routes['review']['same_day']) == (1, 6.0, 1)
    assert (routes['one_tap']['count'], routes['one_tap']['median_hours'], routes['one_tap']['same_day']) == (1, 24.0, 0)
    assert (result['manual_in'], result['manual_out']) == (1, 1) and outgoing
    assert result['backlog'] == [{'day': '2026-12-07', 'waiting': 1}, {'day': '2026-12-08', 'waiting': 2},
                                 {'day': '2026-12-09', 'waiting': 1}, {'day': '2026-12-10', 'waiting': 1}]
    # Older registrations fall outside a shorter window.
    assert sum(r['count'] for r in measures.summary(c, NOW, days=1)['routes']) == 0


def test_one_tap_registration_is_labelled(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    info, = send(client, mail(4, '[FYI] Updated program schedule'))
    intake.confirm_suggestions(c, user, info, intake.get(c, user, info)['revision'], adapter=Drive())
    detail = json.loads(c.execute("SELECT detail_json FROM document_event WHERE action='intake_confirmed'").fetchone()[0])
    assert detail['one_tap'] is True and detail['intake_ids'] == [info]


def test_admin_sees_measures_on_ux_insights(office, admin, viewer):
    page = admin.get('/admin/ux-insights')
    assert page.status_code == 200
    assert 'id="documents-measures"' in page.text and 'Inbox items still waiting at the end of the day' in page.text
    assert 'Documents measures' not in viewer.get('/admin/ux-insights').text
