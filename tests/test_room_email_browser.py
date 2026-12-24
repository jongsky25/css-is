"""Public email confirmation with keyboard navigation and without JavaScript."""
import rooms
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_rooms_notify_pages import _admin_account_is_in_the_section, ask, conn, link, uid


def test_keyboard_decision_and_reason_at_large_text(seasonal_browser, client, conn):
    res = ask(conn, title="Meeting " + "X" * 75)
    url = link(res["id"], uid(conn, "admin@test.local"))
    context, page = page_for(seasonal_browser, client, viewport={"width": 320, "height": 690})
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    try:
        page.goto("http://testserver" + url)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.get_by_role("button", name="Confirm approval").is_visible()
        page.get_by_role("radio", name="Approve").press("ArrowRight")
        note = page.get_by_label("Reason (required)")
        submit = page.get_by_role("button", name="Confirm decline")
        note.fill("   ")
        submit.click()
        assert note.evaluate("el => document.activeElement === el && !el.validity.valid")
        assert rooms.get_reservation(conn, res["id"])["status"] == "requested"
        note.fill("Please reschedule")
        page.get_by_role("radio", name="Approve").check()
        assert page.get_by_label("Note (optional)").input_value() == "Please reschedule"
        page.get_by_role("radio", name="Decline").check()
        submit.press("Enter")
        page.get_by_role("heading", name="Declined").wait_for()
        assert not page.locator("#rd-form").count()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        saved = rooms.get_reservation(conn, res["id"])
        assert (saved["status"], saved["decide_note"]) == ("declined", "Please reschedule")
    finally:
        context.close()


def test_decline_validation_and_recovery_without_scripts(seasonal_browser, client, conn):
    res = ask(conn)
    context, page = page_for(seasonal_browser, client, java_script_enabled=False)
    try:
        page.goto("http://testserver" + link(res["id"], uid(conn, "admin@test.local"), "decline"))
        button = page.locator("#rd-form button")
        button.click()
        page.locator("#rd-error").wait_for()
        assert page.get_by_role("radio", name="Decline").is_checked()
        assert rooms.get_reservation(conn, res["id"])["status"] == "requested"
        page.locator("#note").fill("Room repairs")
        button.click()
        page.get_by_role("heading", name="Declined").wait_for()
        assert rooms.get_reservation(conn, res["id"])["decide_note"] == "Room repairs"
    finally:
        context.close()
