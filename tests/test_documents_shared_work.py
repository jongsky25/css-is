"""Shared work folded into For me as a filter (plan item 3.3)."""
import re

import auth
import documents_actions as actions
from tests.conftest import session_token
from tests.test_work import workspace, inbox_case, propose, advance


def cards(html):
    """Only the For me card list, not the global menu's task shortcuts."""
    return html.split('<div class="doc-action-list"', 1)[1].split('>', 1)[1].split('</div>\n', 1)[0]


def test_shared_work_tab_lists_my_tasks_as_cards(workspace, app_mod, monkeypatch):
    from starlette.testclient import TestClient
    c, u, unit, path = workspace
    monkeypatch.setattr(app_mod, 'DB', path)
    item = inbox_case(c, u, unit)
    task = propose(c, u[0], item, unit, u[3]['id'], title='Prepare the regional input', due_date='2026-10-23')
    task = advance(c, u[1], task, 'confirm', owner_id=u[3]['id'])
    with TestClient(app_mod.app) as client:
        client.cookies.set(auth.COOKIE_NAME, session_token(u[3]))
        mine = client.get('/documents/actions').text
        assert 'href="/documents/actions?view=work"' in mine and '>Shared work</a>' in mine
        page = client.get('/documents/actions?view=work')
        assert page.status_code == 200
        card = re.search(r'<article id="work-item-work-task-\d+" class="doc-card doc-shared-card doc-action-card".*?</article>', page.text, re.S)
        assert card, page.text[:2000]
        body = card[0]
        assert 'Prepare the regional input' in body and 'Shared work' in body and 'Acknowledge and start' in body
        assert re.search(r'href="/work/\d+#task-\d+"', body) and 'doc-card-primary' in body
        assert 'aria-current="page">Shared work' in page.text
        waiting = client.get('/documents/actions?view=work&work=waiting').text
        assert 'Prepare the regional input' not in cards(waiting)
        # /work/mine stays available as a link and still lists the same task.
        assert 'Prepare the regional input' in client.get('/work/mine').text
        for bad in ('view=work&work=bogus', 'view=work&before=-3', 'view=work&before=x', 'view=bogus'):
            assert client.get('/documents/actions?' + bad).status_code == 400
        client.cookies.set(auth.COOKIE_NAME, session_token(u[4]))
        assert 'Prepare the regional input' not in cards(client.get('/documents/actions?view=work').text)


def test_shared_work_skips_contributions_already_in_my_next_steps(monkeypatch):
    def item(kind, state, title):
        return {'key': f'work:{kind}:{title}', 'kind': kind, 'state': state, 'title': title, 'context': 'Case',
                'url': '/work/1', 'action': 'Act', 'due_date': None, 'due_label': '', 'waiting': False,
                'can_act': True, 'blocker_reason': '', 'followup_date': None, 'prerequisites': []}
    import work_inbox
    items = [item('task', 'todo', 'task'), item('legacy', 'assigned', 'desk'), item('legacy', 'proposed', 'confirm'),
             item('lead', 'proposed', 'lead')]
    monkeypatch.setattr(work_inbox, 'page', lambda *a, **k: (items, None))
    shown = [card['title'] for card in actions.work_page(None, None, today='2026-10-20')['work_cards']]
    assert shown == ['task', 'confirm', 'lead']
    # Waiting for review keeps every item: My next steps lists none of them.
    waiting = actions.work_page(None, None, waiting=True, today='2026-10-20')['work_cards']
    assert [card['title'] for card in waiting] == ['task', 'desk', 'confirm', 'lead']
    assert all(card['status'] == 'Waiting' for card in waiting)
