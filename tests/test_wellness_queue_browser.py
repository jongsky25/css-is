"""Mobile filtering, accessible review controls and no-script decisions."""
import storage as st
import tzutil as tz
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_wellness import _client_for_id, wellness_org


def test_filter_review_and_confirm_on_phone(seasonal_browser, app_mod, wellness_org, future_weekday):
    conn, emp = wellness_org["conn"], wellness_org["emp"]
    st.create_wellness_claim(conn, emp, tz.today_local().isoformat(), "15:00", "exercise")
    cid = st.create_wellness_claim(conn, emp, future_weekday, "13:15", "hobby", note="Sketching")
    client = _client_for_id(app_mod, wellness_org["chief"])
    context, page = page_for(seasonal_browser, client, viewport={"width": 320, "height": 690},
                             reduced_motion="reduce")
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    try:
        page.goto("http://testserver/approvals#wellness")
        queue = page.locator("#wellness")
        search = queue.get_by_role("searchbox")
        visible = queue.locator(".wq-item:visible")
        queue.locator('[data-filter="today"]').press("Enter")
        assert visible.count() == 1 and "Today" in visible.inner_text()
        search.fill("wsec")
        assert visible.count() == 1
        search.fill("sketching")
        assert not visible.count() and "No matching" in queue.locator(".wq-results").inner_text()
        queue.locator(".wq-clear").click()
        assert visible.count() == 2 and search.evaluate("el => el === document.activeElement")
        search.fill("Sketching")
        assert not visible.count()  # Notes are outside the search.
        page.evaluate(f"location.hash='wellness-{cid}'")
        card = page.locator(f"#wellness-{cid}")
        card.wait_for()
        assert search.input_value() == ""
        card.locator(".wq-deny summary").press("Enter")
        card.locator(".wq-deny summary").press("Enter")
        card.locator(".wq-approve summary").press("Enter")
        assert st.get_wellness_claim(conn, cid)["status"] == "pending"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        card.get_by_role("button", name="Confirm approval").click()
        queue.locator(".flash.ok").wait_for()
        assert st.get_wellness_claim(conn, cid)["status"] == "approved"
        assert visible.count() == 1
    finally:
        context.close()


def test_deny_without_javascript(seasonal_browser, app_mod, wellness_org, future_weekday):
    conn = wellness_org["conn"]
    cid = st.create_wellness_claim(conn, wellness_org["emp"], future_weekday, "09:00", "exercise")
    client = _client_for_id(app_mod, wellness_org["chief"])
    context, page = page_for(seasonal_browser, client, java_script_enabled=False)
    try:
        page.goto("http://testserver/approvals#wellness")
        assert not page.locator(".wq-tools").is_visible()
        page.locator(".wq-deny summary").click()
        field = page.locator(".wq-deny").get_by_label("Message to W-Test Employee (optional)")
        field.fill("Please reschedule.")
        field.press("Enter")
        assert st.get_wellness_claim(conn, cid)["status"] == "pending"
        page.get_by_role("button", name="Confirm denial").click()
        page.locator("#wellness .flash.ok").wait_for()
        claim = st.get_wellness_claim(conn, cid)
        assert claim["status"] == "denied" and claim["decide_note"] == "Please reschedule."
        assert "No pending break" in page.locator("#wellness").inner_text()
    finally:
        context.close()
