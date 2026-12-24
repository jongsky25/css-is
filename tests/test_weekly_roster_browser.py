"""Exercise week navigation and cross-day filtering at phone and desktop widths."""
from playwright.sync_api import expect

import storage as st
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_arrangement_day import day_team, FRIDAY
from tests.test_weekly_roster import ROSTER
from tests.test_work_arrangement import _client_for_id, sept, wa_org


def test_weekly_search_and_holiday_alignment(seasonal_browser, app_mod, day_team):
    chief = _client_for_id(app_mod, day_team["chief"])
    context, page = page_for(seasonal_browser, chief, viewport={"width": 320, "height": 690},
                             reduced_motion="reduce")
    conn = day_team["conn"]
    try:
        st.set_holiday(conn, "2026-09-03", "Local suspension", "suspension")
        context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
        page.goto("http://testserver" + ROSTER)
        columns = page.locator(".wr-column:visible")
        assert columns.count() == 1 and "Planning workshop" in columns.inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator('[data-weekday="2026-09-03"]').click()
        assert "Local suspension" in columns.inner_text()
        assert page.locator("#wr-day-link").get_attribute("href").endswith("day=2026-09-03")
        page.locator("#wr-all").click()
        assert columns.count() == 5
        totals = page.locator("[data-weekday] strong").all_text_contents()
        search = page.locator("#wr-search")
        search.fill("staff0")
        assert "WA-Test Staff0" in page.locator(".wr-board").inner_text()
        assert "WA-Test Staff1" not in page.locator(".wr-board").inner_text()
        assert page.locator("[data-weekday] strong").all_text_contents() == totals
        page.set_viewport_size({"width": 1366, "height": 900})
        friday = page.locator("#wr-" + FRIDAY)
        assert friday.locator("li:visible").count() == 1
        assert friday.bounding_box()["x"] > 1000
        search.fill("no such colleague")
        assert columns.count() == 0 and "No matching names" in page.locator(".wr-feedback").inner_text()
        page.locator("#wr-clear").click()
        assert columns.count() == 5 and search.evaluate("el => el === document.activeElement")
    finally:
        context.close()
        st.delete_holiday(conn, "2026-09-03")


def test_selected_day_drives_scope_and_period(seasonal_browser, app_mod, day_team):
    chief = _client_for_id(app_mod, day_team["chief"])
    context, page = page_for(seasonal_browser, chief, viewport={"width": 390, "height": 844})
    try:
        page.goto("http://testserver" + ROSTER + "?week=2026-09-14")
        page.locator('[data-weekday="2026-09-16"]').click()
        assert page.locator("#wr-period").get_attribute("href").endswith("period=2026-09-16")
        page.get_by_role("link", name="Whole bureau").click()
        expect(page.locator(".wr-board")).to_have_attribute("data-selected", "2026-09-16")
        expect(page.locator(".wr-column:visible")).to_have_count(1)
        assert page.locator(".wr-column:visible").get_attribute("id") == "wr-2026-09-16"
        assert "scope=bureau" in page.get_by_role("link", name="Go to next week").get_attribute("href")
    finally:
        context.close()


def test_roster_without_javascript(seasonal_browser, app_mod, day_team):
    staff = _client_for_id(app_mod, day_team["staff"][0])
    context, page = page_for(seasonal_browser, staff, java_script_enabled=False,
                             viewport={"width": 320, "height": 690})
    try:
        page.goto("http://testserver" + ROSTER)
        assert page.locator(".wr-column:visible").count() == 5
        assert page.locator("#wr-search").is_hidden()
        page.locator('[data-weekday="2026-09-04"]').click()
        assert page.url.endswith("#wr-2026-09-04")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    finally:
        context.close()
