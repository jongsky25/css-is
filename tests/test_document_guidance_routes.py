"""The guidance panel points to available controls without changing the record."""
from html.parser import HTMLParser
import json
import re

import pytest
import storage as st
import documents as d
import documents_operations as ops
from tests.test_documents import Adapter


class Targets(HTMLParser):
    def __init__(self,html):
        super().__init__();self.ids=[];self.links=[];self.feed(html)
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:self.ids.append(attrs['id'])
        if tag=='a' and attrs.get('href','').startswith('#'):self.links.append(attrs['href'][1:])


@pytest.fixture
def detail_record(app_mod,viewer):
    c=st.connect(app_mod.DB)
    st.set_setting(c,'documents.enabled','1')
    user=st.get_admin_user(c,'viewer@test.local')
    c.execute("INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,'records','2026-10-21')",(user['id'],));c.commit()
    doc=d.register(c,user,{'subject':'Guided response','type':'memo','direction':'OUT'})
    doc=d.mutate(c,user,doc['id'],doc['revision'],'verify',{'verification':'verified','reason':'Checked'})
    doc=d.mutate(c,user,doc['id'],doc['revision'],'lead',{'user_id':user['id'],'task':'Coordinate response','reason':'Confirmed ownership'})
    yield c,user,doc,f"/documents/{doc['id']}"
    c.close()


def panel(response):
    assert response.status_code in (200,400),response.text[:1000]
    return re.search(r'<section[^>]+id="document-next".*?</section>',response.text,re.S)[0]


def test_detail_action_targets_exist_and_reads_preserve_workflow(detail_record,viewer,admin,monkeypatch,outsider):
    c,user,doc,url=detail_record
    def no_provider(*args,**kwargs):raise AssertionError('A GET called a provider')
    monkeypatch.setattr('documents_workspace.WorkspaceRelay.call',no_provider)
    before=[tuple(r) for r in c.execute('SELECT * FROM document_event WHERE document_id=?',(doc['id'],))]
    response=viewer.get(url)
    guidance=panel(response)
    assert 'What happens next?' in guidance and 'Responsible:' in guidance
    assert 'viewer@test.local' in guidance
    assert 'href="#document-action-attach"' in guidance
    targets=Targets(response.text)
    assert len(targets.ids)==len(set(targets.ids))
    assert all(link in targets.ids for link in Targets(guidance).links)
    assert [tuple(r) for r in c.execute('SELECT * FROM document_event WHERE document_id=?',(doc['id'],))]==before
    assert d.raw(c,doc['id'])['revision']==doc['revision']
    # Staff without a Documents role or seat get nothing; the Super Administrator sees it.
    c.execute("UPDATE document SET visibility='restricted' WHERE id=?",(doc['id'],));c.commit()
    assert outsider.get(url).status_code==404
    assert admin.get(url).status_code==200  # The Super Administrator sees every record, restricted ones included.
    assert 'Guided response' not in outsider.get('/documents').text


def test_failed_action_rerenders_fresh_advice_and_escapes_review_feedback(detail_record,viewer):
    c,user,doc,url=detail_record
    doc=ops.attach(c,user,doc['id'],doc['revision'],'https://drive.google.com/file/d/sourcefile12345/view','material','Draft',Adapter())
    # Retained historical feedback is untrusted text, never executable markup.
    c.execute("INSERT INTO document_review(document_id,version_id,actor_id,decision,reason,delegation_json,created_at) VALUES (?,?,?,'changes_requested',?,'[]','2026-10-21')",(doc['id'],doc['current_version'],user['id'],'<script>steal()</script>'))
    c.execute("UPDATE document SET status='changes_requested' WHERE id=?",(doc['id'],));c.commit()
    response=viewer.get(url);csrf=re.search(r'name="csrf" value="([a-f0-9]+)"',response.text)[1]
    assert 'Attach the revised draft' in panel(response)
    assert '<script>steal()</script>' not in response.text
    assert '&lt;script&gt;steal()&lt;/script&gt;' in response.text
    result=viewer.post(url+'/close',data={'csrf':csrf,'revision':doc['revision'],'closure:outcome':'Premature'},follow_redirects=False)
    assert result.status_code==400
    assert 'Attach the revised draft' in panel(result)
    assert d.raw(c,doc['id'])['status']=='changes_requested'


def test_empty_closure_policy_is_distinct_from_missing_policy(detail_record,viewer):
    c,user,doc,url=detail_record
    c.execute("UPDATE document SET direction='IN',policy_json=? WHERE id=?",(json.dumps({'closure':[]}),doc['id']))
    c.execute("UPDATE document_assignment SET status='completed' WHERE document_id=?",(doc['id'],));c.commit()
    response=viewer.get(url)
    assert 'Review closure requirements' in panel(response)
    assert 'No additional closure evidence is required by this policy.' in response.text
    c.execute("UPDATE document SET policy_json='{}' WHERE id=?",(doc['id'],));c.commit()
    response=viewer.get(url)
    assert 'data-stage="closure_policy"' in panel(response)
    assert 'doc-next-action' not in panel(response)


def test_current_role_changes_remove_next_action(detail_record,viewer):
    c,user,doc,url=detail_record
    c.execute("UPDATE document SET verification='pending' WHERE id=?",(doc['id'],));c.commit()
    assert '#document-action-verify' in panel(viewer.get(url))
    c.execute("UPDATE document_role_grant SET revoked_at='2026-10-21' WHERE user_id=? AND role='records'",(user['id'],));c.commit()
    assert '#document-action-verify' not in panel(viewer.get(url))
    st.set_setting(c,'documents.enabled','0');c.commit()
    assert 'data-stage="disabled"' in panel(viewer.get(url))


def offered(viewer, url):
    """The record-page actions offered, by their form anchors."""
    return set(re.findall(r'id="document-action-([a-z_]+)"', viewer.get(url).text))


def set_state(c, doc, **fields):
    c.execute('UPDATE document SET ' + ','.join(f'{k}=?' for k in fields) + ' WHERE id=?', (*fields.values(), doc['id'])); c.commit()


def test_record_page_offers_only_actions_its_state_accepts(detail_record, viewer):
    c, user, doc, url = detail_record
    open_actions = offered(viewer, url)
    assert {'close', 'cancel', 'confirmed_fields', 'attach', 'review_route'} <= open_actions
    assert not open_actions & {'reopen', 'reconcile', 'acknowledge', 'in_action', 'awaiting_external'}
    set_state(c, doc, reconcile=1)
    assert 'reconcile' in offered(viewer, url)
    set_state(c, doc, reconcile=0, status='released')
    released = offered(viewer, url)
    assert not released & {'cancel', 'confirmed_fields', 'attach', 'review_route', 'reopen'}
    set_state(c, doc, status='closed')
    closed = offered(viewer, url)
    assert {'reopen', 'receipt', 'relate'} <= closed
    assert not closed & {'close', 'cancel', 'verify', 'attach', 'deadline', 'lead', 'assign', 'calendar_preview', 'confirmed_fields'}


def test_incoming_record_offers_only_the_status_it_can_move_to(detail_record, viewer):
    c, user, doc, url = detail_record
    set_state(c, doc, direction='IN', status='registered')
    actions = offered(viewer, url)
    assert {'in_action', 'awaiting_external'} <= actions and 'review_route' not in actions
    set_state(c, doc, status='in_action')
    actions = offered(viewer, url)
    assert 'awaiting_external' in actions and 'in_action' not in actions
    set_state(c, doc, instruction_state='pending')
    actions = offered(viewer, url)
    assert not actions & {'lead', 'assign', 'reevaluate', 'close', 'attach', 'awaiting_external'}
    assert {'verify', 'deadline', 'cancel', 'confirmed_fields'} <= actions


def test_actions_the_page_hides_are_the_ones_the_server_refuses(detail_record):
    c, user, doc, url = detail_record
    assert not d.fits(doc, 'reopen')
    with pytest.raises(ValueError, match='Only closed or cancelled records can be reopened'):
        d.mutate(c, user, doc['id'], doc['revision'], 'reopen', {'due_date': '2026-12-31', 'reason': 'x'})
    set_state(c, doc, status='closed')
    closed = d.get(c, user, doc['id'])
    for action in ('close', 'cancel', 'deadline', 'confirmed_fields'):
        assert not d.fits(closed, action)
        with pytest.raises(ValueError, match='Reopen this record before further work'):
            d.mutate(c, user, doc['id'], closed['revision'], action, {'reason': 'x', 'due_date': '2026-12-31'})
    set_state(c, doc, status='released')
    released = d.get(c, user, doc['id'])
    for action, message in (('cancel', 'A recorded dispatch cannot be cancelled'), ('confirmed_fields', 'Use a linked follow-up')):
        assert not d.fits(released, action)
        with pytest.raises(ValueError, match=message):
            d.mutate(c, user, doc['id'], released['revision'], action, {'reason': 'x', 'subject': 's', 'type': 't'})
