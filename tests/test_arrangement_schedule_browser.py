"""Exercise the responsive roster with and without browser scripting."""
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_work_arrangement import _approved, _client_for_id, _open, sept, wa_org

import storage as st


def test_mobile_schedule_filters(seasonal_browser, app_mod, sept):
    conn, staff = sept["conn"], sept["staff"]
    _approved(sept, staff[0])
    st.create_work_arrangement(conn, staff[1], _open(), "CWW", 2)
    st.set_work_arrangement_noawa(conn, staff[2], "On leave", sept["admin"])
    chief = _client_for_id(app_mod, sept["chief"])
    context, page = page_for(seasonal_browser, chief, viewport={"width": 320, "height": 690},
                             reduced_motion="reduce")
    try:
        context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
        page.goto("http://testserver/work-arrangement/schedule?period=" + _open())
        rows = page.locator(".ws-table tbody tr:visible")
        assert rows.count() == 7
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        status = page.locator("#ws-status")
        for key, count in (("approved", 1), ("unfiled", 4), ("noawa", 1), ("pending", 1)):
            status.select_option(key)
            assert rows.count() == count
            assert page.locator(".ws-results").inner_text() == f"Showing {count} of 7 people"
        assert "WA-Test Staff1" in rows.inner_text()
        search = page.locator(".ws-tools input")
        search.fill("staff0")
        assert rows.count() == 0 and "No matches" in page.locator(".ws-results").inner_text()
        assert page.locator(".ws-selected a:visible").count() == 2
        page.get_by_role("button", name="Clear filters").click()
        assert rows.count() == 7 and search.evaluate("el => el === document.activeElement")
        for term, count in (("HPO II", 6), ("wasec", 7), ("staff0", 1)):
            search.fill(term)
            assert rows.count() == count
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    finally:
        context.close()


def test_admin_schedule_works_without_js(seasonal_browser, app_mod, sept):
    admin = _client_for_id(app_mod, sept["admin"]["id"])
    context, page = page_for(seasonal_browser, admin, java_script_enabled=False,
                             viewport={"width": 390, "height": 844})
    try:
        page.goto("http://testserver/work-arrangement/schedule?period=" + _open(1))
        assert page.locator(".ws-tools").is_hidden()
        assert page.locator(".ws-files a:visible").count() == 4
        row = page.locator(".ws-table tbody tr").filter(has_text="WA-Test Staff0")
        row.locator("summary").click()
        assert st.work_arrangement_period_label(st.work_arrangement_period()) in row.inner_text()
        assert row.locator("input[name=remark]").is_visible()
        assert row.locator("input[name=remark]").get_attribute("required") is not None
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    finally:
        context.close()
