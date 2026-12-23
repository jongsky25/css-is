"""Keyboard, small screens, deep links and server-rendered room decisions."""
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_rooms_approval import _admin_account_is_in_the_section, ask, conn
import rooms


def test_filters_and_competing_link_on_small_screen(seasonal_browser, admin, conn):
    a = ask(conn, "encoder@test.local", title="Budget review")
    b = ask(conn, "viewer@test.local", title="Weekly training")
    single = ask(conn, "encoder@test.local", 13, title="Staff orientation")
    context, page = page_for(seasonal_browser, admin, viewport={"width": 320, "height": 690}, reduced_motion="reduce")
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    try:
        page.goto("http://testserver/approvals#rooms")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator('[data-filter="ready"]').press("Enter")
        visible = page.locator(".rq-item:visible")
        assert visible.count() == 1 and single["title"] in visible.inner_text()
        page.locator('[data-filter="review"]').click()
        assert visible.count() == 2
        search = page.locator("#rq-search")
        search.fill("not in this queue")
        assert visible.count() == 0 and "No matches" in page.locator("#rq-results").inner_text()
        search.fill(a["ref_code"].lower())
        assert visible.count() == 1
        page.get_by_role("link", name="Weekly training").click()
        target = f"#room-{b['id']}"
        page.locator(target + ":focus").wait_for()
        assert visible.count() == 3 and not search.input_value()
        card = page.locator(target)
        card.locator(".rq-approve summary").press("Enter")
        checkbox = card.get_by_role("checkbox")
        assert not checkbox.is_checked()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert len(rooms.list_pending(conn)) == 3
        card.get_by_role("button", name="Confirm approval").click()
        page.locator("#rooms .flash.ok").wait_for()
        assert rooms.get_reservation(conn, b["id"])["status"] == "approved"
        assert rooms.get_reservation(conn, a["id"])["status"] == "requested"
    finally:
        context.close()


def test_decline_without_scripts_requires_reason(seasonal_browser, admin, conn):
    request = ask(conn, "encoder@test.local")
    context, page = page_for(seasonal_browser, admin, java_script_enabled=False)
    try:
        page.goto("http://testserver/approvals#rooms")
        assert not page.locator(".rq-tools").is_visible()
        page.locator(".rq-decline summary").click()
        submit = page.get_by_role("button", name="Confirm decline")
        submit.click()
        assert rooms.get_reservation(conn, request["id"])["status"] == "requested"
        page.locator(".rq-decline textarea").fill("Office training")
        submit.click()
        page.locator("#rooms .flash.ok").wait_for()
        assert "No conference room requests" in page.locator("#rooms").inner_text()
        assert rooms.get_reservation(conn, request["id"])["decide_note"] == "Office training"
    finally:
        context.close()
