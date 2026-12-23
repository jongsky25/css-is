"""Phone checks for the daily work arrangement roster."""
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_arrangement_day import DAY, day_team
from tests.test_work_arrangement import _client_for_id, sept, wa_org


def test_day_filters_and_search(seasonal_browser, app_mod, day_team):
    chief = _client_for_id(app_mod, day_team["chief"])
    context, page = page_for(seasonal_browser, chief, viewport={"width": 320, "height": 690},
                             reduced_motion="reduce")
    try:
        context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
        page.goto("http://testserver" + DAY)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator(".wd form .datefix").bounding_box()["width"] >= 160
        assert page.locator(".wd form a").first.bounding_box()["height"] < 50
        assert page.locator(".wd form button").bounding_box()["height"] < 50
        people = page.locator(".wd-group li:visible")
        assert people.count() == 7
        home = page.locator('[data-filter="wfh"]')
        home.click()
        assert home.get_attribute("aria-pressed") == "true"
        assert people.count() == 2 and page.locator(".wd-group:visible").count() == 1
        assert "Pending approval" in people.last.inner_text()
        search = page.locator("#wd-search")
        search.fill("staff0")
        assert people.count() == 1 and "Staff0" in people.inner_text()
        assert page.locator('[data-group="wfh"] h2 b').inner_text() == "1"
        search.fill("staff2")
        assert people.count() == 0
        assert "No matches" in page.locator(".wd-feedback").inner_text()
        page.get_by_role("button", name="Clear filters").click()
        assert people.count() == 7 and search.evaluate("el => el === document.activeElement")
        for term, count in (("WASec", 7), ("HPO II", 6), ("Chief", 1)):
            search.fill(term)
            assert people.count() == count
        search.fill("")
        page.locator('[data-filter="missing"]').click()
        assert people.count() == 2 and page.locator("li[data-missing]:visible").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    finally:
        context.close()


def test_weekday_links_and_picker_without_scripts(seasonal_browser, app_mod, day_team):
    staff = _client_for_id(app_mod, day_team["staff"][0])
    context, page = page_for(seasonal_browser, staff, java_script_enabled=False,
                             viewport={"width": 320, "height": 690})
    try:
        page.goto("http://testserver" + DAY)
        assert page.locator("#wd-search").is_hidden()
        assert page.locator(".wd-group li:visible").count() == 7
        assert page.locator(".wd form input").bounding_box()["width"] >= 160
        page.get_by_role("link", name="Next weekday").click()
        assert "Monday, September 7" in page.locator("#wd-date").inner_text()
        page.get_by_label("Pick a date").fill("2026-09-05")
        page.locator(".wd form button").click()
        assert "weekend" in page.locator(".wd-empty").inner_text()
        page.get_by_text("Back to today").click()
        assert "Friday, September 4" in page.locator("#wd-date").inner_text()
    finally:
        context.close()
