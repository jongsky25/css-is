"""Stage 4 routing suggestions and the routing keywords page, with synthetic mail and units."""
import pytest
import documents as d
import documents_email as email
import documents_intake as intake
import documents_permissions as p
import documents_routing as routing
import storage as st
from test_documents_email import setup, signed
from test_documents_email_queue import enable
from test_documents_intake_sort import mail, send


def units(c):
    return {'s5': st.add_org_unit(c, 'Data Systems, Analytics and Innovation Section', 'section', 'BLHSD/OD4/LHSIID/S5'),
            'au': st.add_org_unit(c, 'Administrative Unit', 'section', 'BLHSD/ADMIN'),
            's7': st.add_org_unit(c, 'Local Health Planning Section', 'section', 'BLHSD/OD3/LHPFD/S7')}


def test_seed_loads_draft_once_for_existing_units(setup):
    c, path, uid, client = setup
    assert routing.seed(c) == 0 and not routing.keywords(c)  # no interim units yet: nothing loaded, try again later
    u = units(c)
    loaded = routing.seed(c)
    assert loaded == 14 + 17 + 7 and routing.seed(c) == 0
    assert {k['unit_id'] for k in routing.keywords(c)} == set(u.values())
    assert st.get_setting(c, routing.SEEDED_SETTING) == '1'


def test_suggestions_weigh_subject_over_body_and_name_foi_focal(setup):
    c, path, uid, client = setup
    u = units(c); routing.seed(c)
    s = routing.suggest(c, 'Request for dashboard access', 'Please share the database of the LIPH.')
    assert s['unit']['id'] == u['s5'] and s['score'] == 3 and s['confidence'] == 'high'
    assert [m['keyword'] for m in s['matches']] == ['dashboard', 'database']
    assert s['others'][0]['name'] == 'Local Health Planning Section'
    assert 'database of the LIPH' in s['matches'][1]['evidence']
    body = routing.suggest(c, 'Hello', 'Attached is the travel order for signature.')
    assert body['unit']['id'] == u['au'] and body['confidence'] == 'medium'
    # Whole words; short acronyms keep their case.
    assert routing.suggest(c, 'Digitalization summit', '') is None
    assert routing.suggest(c, 'Updated dv template', '') is None
    assert routing.suggest(c, 'DV for payment', '')['unit']['id'] == u['au']
    assert routing.suggest(c, 'Thank you', 'See you.') is None
    foi = routing.suggest(c, '[eFOI] Request for the LGU database', '')
    assert foi['foi'] and foi['focal'] is None and foi['unit']['id'] == u['s5']
    user = {'id': uid}; enable(c, uid)
    routing.set_focal(c, user, str(uid))
    assert routing.suggest(c, 'x', '', 'FOI request')['focal']['id'] == uid
    lead = st.create_admin_user(c, 'chief@example.test', 'h', 's', 'viewer', active=True)
    st.set_section_oic(c, u['s5'], lead)
    assert routing.suggest(c, 'dashboard', '')['lead']['id'] == lead


def test_keyword_changes_are_audited_and_undone(setup):
    c, path, uid, client = setup
    u = units(c); routing.seed(c)
    user = {'id': uid}
    with pytest.raises(p.Denied):
        routing.add(c, user, u['s5'], 'telehealth')
    enable(c, uid)
    kid = routing.add(c, user, u['s5'], ' telehealth ')
    with pytest.raises(ValueError, match='already has'):
        routing.add(c, user, u['s5'], 'Telehealth')
    with pytest.raises(ValueError, match='Choose an active'):
        routing.add(c, user, 99999, 'x-ray')
    assert routing.suggest(c, 'Telehealth rollout', '')['unit']['id'] == u['s5']
    routing.move(c, user, kid, u['s7'])
    assert routing.suggest(c, 'Telehealth rollout', '')['unit']['id'] == u['s7']
    routing.remove(c, user, kid)
    assert routing.suggest(c, 'Telehealth rollout', '') is None
    log = routing.changes(c)
    assert [e['action'] for e in log[:3]] == ['routing_keyword_removed', 'routing_keyword_moved', 'routing_keyword_added']
    assert log[1]['from_unit'] == 'Data Systems, Analytics and Innovation Section' and log[1]['unit'] == 'Local Health Planning Section'
    # Undo the newest first; an older change is refused while a later one stands.
    with pytest.raises(d.Conflict, match='changed again'):
        routing.undo(c, user, log[1]['id'])
    routing.undo(c, user, log[0]['id'])
    with pytest.raises(d.Conflict, match='already undone'):
        routing.undo(c, user, log[0]['id'])
    routing.undo(c, user, log[1]['id'])
    assert routing.suggest(c, 'Telehealth rollout', '')['unit']['id'] == u['s5']
    routing.set_focal(c, user, str(uid))
    focal_event = routing.changes(c)[0]
    assert focal_event['action'] == 'routing_focal_set'
    routing.undo(c, user, focal_event['id'])
    assert routing.focal(c) is None
    assert c.execute("SELECT COUNT(*) FROM document_event WHERE action LIKE 'routing_%'").fetchone()[0] == 7
    assert c.execute("SELECT COUNT(*) FROM audit_log WHERE action LIKE 'document_routing_%'").fetchone()[0] == 7


def test_usage_counts_matches_and_changed_suggestions(setup):
    c, path, uid, client = setup; enable(c, uid); user = {'id': uid}
    u = units(c); routing.seed(c)
    first, second, other = send(client, mail(1, 'Dashboard access for LGUs'), mail(2, 'Request for the database'),
                                mail(3, 'Travel order for the field visit'))
    c.execute('UPDATE document_intake_email SET document_id=NULL'); c.commit()
    use = routing.usage(c)
    dash = next(k for k in routing.keywords(c) if k['keyword'] == 'dashboard')
    assert use['emails'] == 3 and use['matched'][dash['id']] == 1 and use['suggested'] == {}
    # A registered document whose Director chose another unit counts as changed.
    item = intake.get(c, user, first)
    from test_documents_intake import Drive
    doc = intake.register(c, user, first, intake.claim(c, user, first, item['revision'])['revision'],
                          {**item['draft'], 'confirmed': 'yes'}, adapter=Drive())
    c.execute('UPDATE document SET unit_id=? WHERE id=?', (u['s7'], doc['id'])); c.commit()
    use = routing.usage(c)
    assert use['suggested'] == {u['s5']: 1} and use['changed'] == {u['s5']: 1}
    assert routing.for_document(c, d.raw(c, doc['id']))['unit']['id'] == u['s5']


def test_routing_page_review_page_and_queue(app_mod, admin):
    from test_documents_routes import token
    c = st.connect(app_mod.DB); st.init_db(c)
    user = st.get_admin_user(c, 'admin@test.local')
    keys = ['enabled', 'gmail_intake_enabled', 'gmail_mailbox', 'gmail_actor_id', 'drive_intake_enabled', 'drive_inbox',
            'drive_filed', 'drive_actor_id', 'foi_focal_id', 'routing_seeded']
    old = {key: st.get_setting(c, 'documents.' + key, None) for key in keys}
    made = []
    try:
        assert admin.get('/documents/intake/routing').status_code == 200   # the Super Administrator needs no grant
        for role in ('records', 'workflow_admin'):
            c.execute('INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,?,?)', (user['id'], role, 'routing-http'))
        c.commit()
        for key, value in {'enabled': '1', 'gmail_intake_enabled': '1', 'gmail_mailbox': 'office@example.test',
                           'gmail_actor_id': str(user['id'])}.items():
            st.set_setting(c, 'documents.' + key, value)
        intake.configure(c, user, {'enabled': 'yes', 'inbox': 'inbox_folder_123', 'filed': 'filed_folder_123'})
        unit = c.execute("SELECT id FROM org_unit WHERE path='BLHSD/OD4/LHSIID/S5'").fetchone()
        unit = unit[0] if unit else st.add_org_unit(c, 'Data Systems, Analytics and Innovation Section', 'section', 'BLHSD/OD4/LHSIID/S5')
        made.append(unit)
        # Another test may already have loaded the draft for other units; load it again for this one.
        c.execute("DELETE FROM app_setting WHERE key='documents.routing_seeded'")
        c.execute('DELETE FROM document_routing_keyword WHERE unit_id=?', (unit,)); c.commit()
        page = admin.get('/documents/intake/routing')
        assert page.status_code == 200, page.text
        assert 'Routing keywords' in page.text and 'interoperability' in page.text and 'FOI focal person' in page.text
        csrf = token(page)
        added = admin.post('/documents/intake/routing', data={'csrf': csrf, 'action': 'add', 'unit_id': unit, 'keyword': 'routing check zeta'},
                           follow_redirects=False)
        assert added.status_code == 303 and added.headers['location'].startswith('/documents/intake/routing?saved=add')
        assert 'added “routing check zeta”' in admin.get('/documents/intake/routing').text
        dup = admin.post('/documents/intake/routing', data={'csrf': csrf, 'action': 'add', 'unit_id': unit, 'keyword': 'Routing check zeta'})
        assert dup.status_code == 400 and 'already has this keyword' in dup.text
        trial = admin.get('/documents/intake/routing', params={'try': 'About routing check zeta'})
        assert 'Suggested routing' in trial.text and 'Data Systems, Analytics and Innovation Section' in trial.text
        assert 'No keyword matched' in admin.get('/documents/intake/routing', params={'try': 'nothing here qq'}).text
        iid = email.ingest(c, mail(30, 'Routing check zeta for the LGUs', message_id='7e7a1aa'))['intake_id']
        assert '→ Data Systems, Analytics and Innovation Section' in admin.get('/documents/intake', params={'q': 'Routing check zeta'}).text
        review = admin.get(f'/documents/intake/{iid}')
        assert 'Suggested routing' in review.text and '“routing check zeta” in the subject' in review.text
        log = routing.changes(c)
        undo = admin.post('/documents/intake/routing', data={'csrf': csrf, 'action': 'undo', 'event_id': log[0]['id']}, follow_redirects=False)
        assert undo.status_code == 303
        assert 'routing check zeta' not in [k['keyword'] for k in routing.keywords(c)]
        assert admin.post('/documents/intake/routing', data={'csrf': 'bad', 'action': 'focal', 'focal_id': ''}).status_code == 403
    finally:
        c.execute("DELETE FROM document_role_grant WHERE created_at='routing-http'")
        c.commit()
        for key, value in old.items():
            if value is None: c.execute('DELETE FROM app_setting WHERE key=?', ('documents.' + key,))
            else: st.set_setting(c, 'documents.' + key, value)
        c.commit(); c.close()


def test_director_instruction_form_preselects_suggestion(app_mod, monkeypatch):
    import auth
    from starlette.testclient import TestClient
    from test_documents_routes import session_token
    c = st.connect(app_mod.DB); st.init_db(c)
    old = st.get_setting(c, 'documents.enabled', '0')
    uid = st.create_admin_user(c, 'routing-director@example.test', 'unused', 'unused', 'viewer', active=True)
    st.mark_onboarded(c, uid); user = st.get_admin_user_by_id(c, uid)
    st.set_setting(c, 'documents.enabled', '1')
    unit = c.execute("SELECT id FROM org_unit WHERE path='BLHSD/OD3/MSU'").fetchone()
    unit = unit[0] if unit else st.add_org_unit(c, 'Management Support Unit', 'section', 'BLHSD/OD3/MSU')
    lead = st.create_admin_user(c, 'routing-msu-head@example.test', 'unused', 'unused', 'viewer', active=True)
    st.set_section_oic(c, unit, lead)
    c.execute("INSERT INTO document_routing_keyword(unit_id,keyword,created_at) VALUES (?,?,?)", (unit, 'routing director omega', '2026-12-05'))
    c.commit()
    doc = d.register(c, user, {'subject': 'Routing director omega request', 'type': 'Letter', 'direction': 'IN'})
    c.execute("UPDATE document SET instruction_state='pending' WHERE id=?", (doc['id'],)); c.commit()
    monkeypatch.setattr(p, 'director', lambda conn, actor: True)
    client = TestClient(app_mod.app); client.cookies.set(auth.COOKIE_NAME, session_token(user))
    try:
        page = client.get('/documents/' + str(doc['id']))
        assert page.status_code == 200, page.text
        assert 'Suggested routing' in page.text and 'Lead unit: <strong>Management Support Unit</strong>' in page.text
        assert f'<option value="{unit}" selected>' in page.text and f'<option value="{lead}" selected>' in page.text
    finally:
        c.execute("DELETE FROM document_routing_keyword WHERE keyword='routing director omega'")
        st.set_setting(c, 'documents.enabled', old); c.close(); client.close()
