"""Follow signed-in search through to the destination using synthetic travel claims."""
from playwright.sync_api import expect

from tests.test_document_registry_grid_browser import grid_browser
from tests.test_meals import conn
from tests.test_search_rules import deadlines
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


def test_phone_shortcut_to_record_and_back(grid_browser, deadlines, app_mod, monkeypatch, tmp_path):
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, deadlines, base, has_touch=True, service_workers="block")
        try:
            page = context.new_page()
            errors, asked = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/api/ai/**", lambda route: (asked.append(route.request.url), route.abort()))
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            page.locator(".search-shortcuts").get_by_text("Overdue claims").tap()
            expect(page.locator("#cmdkResults a")).to_have_count(2)
            tools = page.locator("#cmdk .search-tools")
            tools.locator("select").select_option("travel")
            # The previous message stays in the DOM, hidden, during the new lookup.
            message = page.locator("#cmdk .search-filter-message")
            expect(message).to_be_visible()
            expect(message).to_have_text("Overdue travel claims")
            expect(page.locator("#cmdkResults a")).to_have_count(2)
            tools.locator("a").tap()
            expect(page.locator(".search-categories [aria-current]")).to_have_text("Travel")
            expect(page.locator("#full-search-query")).to_have_value("my overdue claims")
            expect(page.locator(".search-list a")).to_have_count(2)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            filters = page.locator(".search-filters")
            summary = filters.locator("summary")
            expect(summary).to_be_visible()
            expect(summary).to_contain_text("Travel")
            expect(filters).to_have_js_property("open", False)
            page.set_viewport_size({"width": 320, "height": 568})
            first = page.locator(".search-list a").first
            expect(first).to_be_in_viewport(ratio=1)
            assert summary.bounding_box()["height"] >= 44
            feedback = page.locator("#sfBtn")
            expect(feedback).to_have_css("position", "static")
            assert feedback.bounding_box()["y"] >= page.locator(".search-list").evaluate(
                "el => el.getBoundingClientRect().bottom")
            page.screenshot(path=str(tmp_path / "overdue.png"))
            page.locator(".search-list").get_by_text("Harbor inspection").tap()
            expect(page).to_have_url(base + "/travel/f/TF-2610-0002")
            expect(page.locator("main")).to_contain_text("Harbor inspection")
            page.go_back()
            expect(page.locator(".search-list a")).to_have_count(2)
            expect(page.locator(".search-categories [aria-current]")).to_have_text("Travel")
            summary.focus()
            summary.press("Enter")
            expect(filters.locator("[aria-current]")).to_be_visible()
            summary.press("Space")
            expect(filters).to_have_js_property("open", False)
            page.set_viewport_size({"width": 980, "height": 700})
            expect(filters.locator("[aria-current]")).to_be_visible()
            expect(summary).to_be_hidden()
            assert not errors and not asked
        finally:
            context.close()


def test_desktop_native_form_and_category_recovery(grid_browser, deadlines, app_mod, monkeypatch, tmp_path):
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, deadlines, base, java_script_enabled=False)
        try:
            page = context.new_page()
            page.set_viewport_size({"width": 1280, "height": 900})
            page.goto(base + "/")
            page.locator("#navSearchBtn").click()
            field = page.locator("#full-search-query")
            expect(field).to_be_visible()
            field.fill("Harbor inspection")
            field.press("Enter")
            expect(page.locator(".search-best")).to_contain_text("Harbor inspection")
            page.locator(".search-categories").get_by_text("Meals", exact=True).click()
            expect(page.locator(".search-none")).to_contain_text("No matches")
            page.locator(".search-recovery").get_by_text("Search all categories").click()
            expect(page.locator("#full-search-query")).to_have_value("Harbor inspection")
            expect(page.locator(".search-best")).to_contain_text("Harbor inspection")
            page.screenshot(path=str(tmp_path / "desktop.png"))
            page.locator(".search-best a").click()
            expect(page).to_have_url(base + "/travel/f/TF-2610-0002")
        finally:
            context.close()
