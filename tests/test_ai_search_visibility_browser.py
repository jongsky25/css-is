"""Visible home/start replies using synthetic responses, never provider traffic."""
import pytest
import storage as st
from playwright.sync_api import expect
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


@pytest.mark.parametrize('width', [390, 1440])
def test_home_pending_fallback_and_answer_remain_visible(grid_browser, app_mod, monkeypatch, width, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv('CSS_BASE_URL', base)
        context = context_for(grid_browser, conn, base, service_workers='block')
        page = context.new_page()
        page.set_viewport_size({'width': width, 'height': 900})
        pending = []
        page.route('**/api/search?*', lambda route: route.fulfill(json=[]))
        page.route('**/api/ai/route', lambda route: pending.append(route))
        try:
            page.goto(base + '/')
            field = page.locator('.oc-search .gsearch-input')
            field.fill('where can i view advisories?')
            # The page now matches directly. Ask remains a separate keyboard choice.
            selected = page.locator('.oc-search a[aria-selected="true"]')
            expect(selected).to_have_attribute('href', '/advisories')
            assert not pending
            field.press('ArrowDown')
            expect(selected).to_have_attribute('data-ask', '')
            field.press('Enter')
            panel = page.locator('.oc-search .palette-ask-answer')
            panel.get_by_text('Thinking…').wait_for()
            assert pending
            # The old 9s browser timer must not abandon a valid slower reply.
            page.wait_for_timeout(9500)
            assert panel.inner_text() == "Thinking…"
            pending.pop(0).fulfill(json={'kind': 'fallback'})
            panel.get_by_text('No assistant answer is available.', exact=False).wait_for()
            link = panel.get_by_role('link', name='see the full search')
            assert link.is_visible()
            page.screenshot(path=str(tmp_path / 'home-ai-fallback.png'), full_page=True)
            assert 'q=where%20can' in link.get_attribute('href')
            assert panel.evaluate('(e)=>e.getBoundingClientRect().width > 100 && e.getBoundingClientRect().height > 20')
            field.fill('how do I find a page with a long question that should wrap on a phone?')
            page.locator('.oc-search a[data-ask]').click()
            panel.get_by_text('Thinking…').wait_for()
            pending.pop(0).fulfill(json={'kind': 'answer', 'text': 'Synthetic answer is visible.', 'interaction_id': None})
            panel.get_by_text('Synthetic answer is visible.').wait_for()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        finally:
            context.close()
    conn.close()


def test_start_visible_submit_and_fallback(grid_browser, app_mod, monkeypatch):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv('CSS_BASE_URL', base)
        context = context_for(grid_browser, conn, base, service_workers='block')
        page = context.new_page()
        page.route('**/api/ai/route', lambda route: route.fulfill(json={'kind': 'fallback'}))
        try:
            page.goto(base + '/start')
            page.locator('#startInput').fill('where can i view advisories?')
            page.get_by_role('button', name='Ask', exact=True).click()
            results = page.locator('#startResults')
            expect(results.locator('a').first).to_have_attribute('href', '/advisories')
            # A location must not silently disappear into the general page.
            page.locator('#startInput').fill('where can i view advisories for Manila?')
            page.get_by_role('button', name='Ask', exact=True).click()
            link = results.get_by_role('link', name='see the full search')
            expect(link).to_be_visible()
            assert 'Manila' in link.get_attribute('href')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        finally:
            context.close()
    conn.close()
