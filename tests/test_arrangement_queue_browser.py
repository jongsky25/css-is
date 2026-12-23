"""Phone filters, keyboard confirmation and script-free decisions."""
import storage as st
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_notifications import sent
from tests.test_work_arrangement import _approved, _client_for_id, _open, sept, wa_org


def test_filter_and_decide_flagged_change(seasonal_browser, app_mod, sept, sent):
    conn, staff = sept["conn"], sept["staff"]
    original = _approved(sept, staff[0], "CWW", 0)
    change = st.request_work_arrangement_change(conn, original, staff[0], "WFH", 4)
    for uid in staff[1:5]:
        _approved(sept, uid, "CWW", 4)
    st.create_work_arrangement(conn, staff[5], _open(), "CWW", 4)
    st.create_work_arrangement(conn, staff[2], _open(1), "REG")
    chief = _client_for_id(app_mod, sept["chief"])
    context, page = page_for(seasonal_browser, chief, viewport={"width": 320, "height": 690},
                             reduced_motion="reduce")
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    try:
        page.goto("http://testserver/approvals#awa")
        queue = page.locator("#awa")
        visible = queue.locator(".aq-item:visible")
        assert visible.count() == 3
        queue.locator('[data-filter="flag"]').press("Enter")
        assert visible.count() == 2
        queue.locator('[data-filter="change"]').click()
        assert visible.count() == 1 and "Only 1 on-site" in visible.inner_text()
        search = queue.get_by_role("searchbox")
        search.fill("wasec")
        assert visible.count() == 1
        queue.get_by_role("combobox").select_option(_open(1))
        assert visible.count() == 0 and "No matching" in queue.locator(".aq-results").inner_text()
        queue.locator(".aq-clear").click()
        assert search.evaluate("el => document.activeElement === el")
        search.fill("staff2")
        assert visible.count() == 1
        page.evaluate(f"location.hash='awa-{change}'")
        card = page.locator(f"#awa-{change}")
        card.wait_for()
        assert not search.input_value() and visible.count() == 3
        card.locator(".aq-deny summary").press("Enter")
        card.locator(".aq-deny summary").press("Enter")
        card.locator(".aq-approve summary").press("Enter")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert st.get_work_arrangement(conn, original)["status"] == "approved" and not sent
        card.get_by_role("button", name="Confirm approval").click()
        queue.locator(".flash.ok").wait_for()
        assert st.get_work_arrangement(conn, original)["status"] == "superseded"
        assert st.get_work_arrangement(conn, change)["status"] == "approved"
        assert len(sent) == 1
    finally:
        context.close()


def test_no_scripts_message_and_denial(seasonal_browser, app_mod, wa_org, sent):
    conn = wa_org["conn"]
    wid = st.create_work_arrangement(conn, wa_org["staff"][0], _open(), "REG")
    chief = _client_for_id(app_mod, wa_org["chief"])
    context, page = page_for(seasonal_browser, chief, java_script_enabled=False)
    try:
        page.goto("http://testserver/approvals#awa")
        assert not page.locator(".aq-tools").is_visible()
        page.locator(".aq-deny summary").click()
        field = page.locator(".aq-deny textarea")
        field.fill("Review the schedule.")
        field.press("Enter")
        assert st.get_work_arrangement(conn, wid)["status"] == "pending"
        page.get_by_role("button", name="Confirm denial").click()
        page.locator("#awa .flash.ok").wait_for()
        assert st.get_work_arrangement(conn, wid)["decide_note"] == "Review the schedule."
        assert len(sent) == 1 and "denied" in sent[0]["body"]
    finally:
        context.close()
