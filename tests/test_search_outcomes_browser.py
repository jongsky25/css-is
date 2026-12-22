"""Follow synthetic selections through the browser beacon into UX Insights."""
from time import monotonic

from playwright.sync_api import expect

import auth
import storage as st
from tests.conftest import session_token
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_meals import conn
from tests.test_search_rules import deadlines
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


def test_mobile_search_outcomes(grid_browser, deadlines, app_mod, monkeypatch, tmp_path):
    deadlines.execute("DELETE FROM ui_event")
    deadlines.commit()
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, deadlines, base, has_touch=True, service_workers="block")
        try:
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            page.locator("#cmdkInput").fill("Harbor inspection")
            claim = page.locator("#cmdkResults").get_by_text("Harbor inspection")
            expect(claim).to_be_visible()
            category = page.locator("#cmdk .search-tools select")
            category.select_option("meals")
            expect(page.locator("#cmdk")).to_contain_text("No matches")
            category.select_option("travel")
            claim.tap(timeout=5000)
            expect(page).to_have_url(base + "/travel/f/TF-2610-0002")

            page.goto(base + "/search?q=my+overdue+claims")
            page.locator(".search-list").get_by_text("Harbor inspection").tap(timeout=5000)
            expect(page).to_have_url(base + "/travel/f/TF-2610-0002")
            page.goto(base + "/search?q=Harbor+inspection&category=meals")
            page.goto(base + "/")
            field = page.locator("form[data-search] .gsearch-input")
            field.fill("Harbor inspection")
            expect(page.locator(".gsearch-results")).to_contain_text("Harbor inspection")
            field.press("Enter")
            expect(page).to_have_url(base + "/travel/f/TF-2610-0002")

            # A beacon can finish after the destination document loads.
            until = monotonic() + 5
            while True:
                events = [r for r in st.list_ui_events(deadlines) if r["event_type"].startswith("search")]
                picks = [r for r in events if r["event_type"] == "search_select"]
                if len(picks) >= 3 or monotonic() >= until:
                    break
                page.wait_for_timeout(50)
            assert [r["meta"]["section"] for r in picks] == ["Travel claims"] * 3
            assert "Harbor" not in str(events) and "TF-2610" not in str(events)
            assert [r["meta"]["category"] for r in events if r["event_type"] == "search_empty"] == ["Meals"] * 2
            assert len([r for r in events if r["event_type"] == "search"]) == 5

            admin = st.get_admin_user(deadlines, "admin@test.local")
            context.add_cookies([{"name": auth.COOKIE_NAME, "value": session_token(admin), "url": base}])
            page.goto(base + "/admin/ux-insights")
            cards = page.locator(".side-grid").filter(has_text="Results selected")
            expect(cards).to_contain_text("Travel claims")
            expect(cards).to_contain_text("of 2 empty")
            cards.screenshot(path=str(tmp_path / "search-outcomes.png"))
            assert not errors
        finally:
            context.close()
