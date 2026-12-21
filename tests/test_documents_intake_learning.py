"""Stage 6 learning report: noise returns, label and routing corrections, speed and day-end queue."""
import json

import documents_intake as intake
import documents_intake_learning as learning
import storage as st
import tzutil as tz
from test_documents_email import setup, signed  # noqa: F401
from test_documents_email_queue import enable
from test_documents_intake_sort import mail, send
from test_documents_routing import units


def keyword(c, unit_id, word):
    c.execute('INSERT INTO document_routing_keyword(unit_id,keyword,created_by,created_at) VALUES (?,?,?,?)',
              (unit_id, word, None, tz.now_iso()))
    c.commit()


def register(c, user, iid, **changes):
    from test_documents_intake import Drive
    item = intake.get(c, user, iid)
    rev = intake.claim(c, user, iid, item['revision'])['revision']
    return intake.register(c, user, iid, rev, {**item['draft'], **changes, 'confirmed': 'yes'}, adapter=Drive())


def test_report_scores_noise_labels_routing_and_speed(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    u = units(c)
    st.set_setting(c, 'documents.routing_seeded', '1')  # only the keyword below
    keyword(c, u['s7'], 'investment plan')
    noise, kept_noise, real = send(client, mail(1, 'Automatic reply: Request'), mail(2, 'Out of office: Meeting'),
                                   mail(3, 'Request for inputs on the Local Investment Plan', body_text='Please send comments.'))
    intake.requeue(c, user, noise, intake.get(c, user, noise)['revision'])  # a person returned it: the rule was wrong
    assert intake.get(c, user, real)['labels']['type']['value'] == 'Request for inputs or comments'
    doc = register(c, user, real, type='Letter')
    snap = json.loads(c.execute('SELECT routing_json FROM document_intake_email WHERE document_id=?', (doc['id'],)).fetchone()[0])
    assert snap['unit_id'] == u['s7'] and snap['keywords'] == ['investment plan']
    c.execute('UPDATE document SET unit_id=? WHERE id=?', (u['s5'], doc['id'])); c.commit()  # the Director chose another unit

    # The fixture freezes the intake clock; registration stamps documents with the real date.
    r = learning.report(c, tz.now_iso()[:7])
    assert r['noise']['dismissed'] == 2 and r['noise']['returned'] == 1 and r['noise']['kept_share'] == 50
    assert r['noise']['rules'][0] == {'rule': 'Automatic reply or delivery notice', 'dismissed': 2, 'returned': 1}
    r = learning.report(c, doc['created_at'][:7])
    assert r['registered'] == 1
    t = {f['key']: f for f in r['fields']}['type']
    assert (t['suggested'], t['kept'], t['changed']) == (1, 0, 1)
    assert r['corrections'][0] == {'field': 'Type', 'suggested': 'Request for inputs or comments', 'final': 'Letter', 'count': 1}
    assert (r['routing']['suggested'], r['routing']['changed'], r['routing']['estimated']) == (1, 1, 0)
    miss = r['keyword_misses'][0]
    assert miss['keyword'] == 'investment plan' and miss['chosen'] == 'Data Systems, Analytics and Innovation Section (1)'
    assert r['speed']['count'] == 1 and r['speed']['median'] is not None
    # The keyword was later moved: the recorded suggestion still counts, not today's keywords.
    c.execute('UPDATE document_routing_keyword SET unit_id=? WHERE keyword=?', (u['s5'], 'investment plan')); c.commit()
    assert learning.report(c, doc['created_at'][:7])['routing']['changed'] == 1


def test_older_documents_are_scored_with_todays_keywords_and_ai_is_compared(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    u = units(c)
    st.set_setting(c, 'documents.routing_seeded', '1')
    keyword(c, u['au'], 'personnel order')
    iid, = send(client, mail(4, 'Personnel order for the new staff'))
    doc = register(c, user, iid, type='Memorandum')
    c.execute("UPDATE document_intake_email SET routing_json='',ai_json=? WHERE document_id=?", (json.dumps(
        {'state': 'done', 'type': {'value': 'Memorandum', 'quote': 'x'},
         'unit': {'value': 'Administrative Unit', 'unit_id': u['au'], 'quote': 'x'}}), doc['id']))
    c.execute('UPDATE document SET unit_id=? WHERE id=?', (u['au'], doc['id'])); c.commit()
    r = learning.report(c, doc['created_at'][:7])
    assert (r['routing']['kept'], r['routing']['estimated']) == (1, 1)
    ai = {a['label']: a for a in r['ai']}
    assert (ai['Type']['kept'], ai['Lead unit']['kept']) == (1, 1)
    # Nothing from another month.
    assert learning.report(c, '2020-01')['registered'] == 0


def test_day_end_queue_writes_only_on_change(setup):
    c, path, uid, client = setup; enable(c, uid)
    send(client, mail(5, 'Request for inputs'), mail(6, 'Invitation to the planning workshop'))
    assert learning.record_queue(c) == 2
    stamp = c.execute('SELECT recorded_at FROM document_intake_daily').fetchone()[0]
    c.execute("UPDATE document_intake_daily SET recorded_at='unchanged'"); c.commit()
    assert learning.record_queue(c) == 2
    assert c.execute('SELECT recorded_at FROM document_intake_daily').fetchone()[0] == 'unchanged' and stamp
    send(client, mail(7, 'Request for data'))
    assert learning.record_queue(c) == 3
    q = learning.report(c, tz.now_iso()[:7])['queue']
    assert (q['last'], q['highest'], len(q['days'])) == (3, 3, 1)


def test_month_parameter_is_bounded():
    now = tz.now_iso()[:7]
    assert learning.month_of('2026-11') == '2026-11'
    assert learning.month_of('2026-13') == now and learning.month_of("x' OR 1") == now and learning.month_of('') == now


def test_learning_page_needs_records_or_admin_grant(app_mod, admin):
    c = st.connect(app_mod.DB); st.init_db(c)
    user = st.get_admin_user(c, 'admin@test.local')
    try:
        granted = c.execute("SELECT COUNT(*) FROM document_role_grant WHERE user_id=? AND role IN ('records','workflow_admin')",
                            (user['id'],)).fetchone()[0]
        if not granted:
            assert admin.get('/documents/intake/learning').status_code == 200   # The Super Administrator holds the records powers.
        c.execute('INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,?,?)', (user['id'], 'records', 'learning-http'))
        c.commit()
        page = admin.get('/documents/intake/learning?month=bad')
        assert page.status_code == 200 and 'Intake learning report' in page.text and f'Summary for {tz.now_iso()[:7]}' in page.text
        assert 'Sorting out' in page.text and 'Open emails at day end' in page.text
    finally:
        c.execute("DELETE FROM document_role_grant WHERE created_at='learning-http'"); c.commit(); c.close()
