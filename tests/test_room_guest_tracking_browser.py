"""The private tracking page works with a keyboard and without scripts."""
import rooms
from tests.test_appearance_browser import seasonal_browser, page_for
from tests.test_rooms_guest_pages import conn, submit


def test_reference_and_keyboard_withdrawal(seasonal_browser, client, conn):
    path = submit(client, conn, title="Meeting " + "x" * 70)
    context, page = page_for(seasonal_browser, client, viewport={"width": 320, "height": 690}, reduced_motion="reduce")
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    try:
        page.goto("http://testserver" + path)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.evaluate("""() => Object.defineProperty(navigator, 'clipboard',
                         {value: {writeText: async text => {window.copied = text;}}})""")
        copy = page.get_by_role("button", name="Copy reference")
        copy.click()
        expected = conn.execute("SELECT ref_code FROM room_reservation").fetchone()[0]
        assert page.evaluate("window.copied") == expected
        page.evaluate("() => { navigator.clipboard.writeText = async () => { throw Error('denied'); }; }")
        copy.click()
        page.get_by_text("Reference selected.", exact=False).wait_for()
        assert page.evaluate("window.getSelection().toString()") == expected
        toggle = page.locator(".gt-withdraw summary")
        toggle.press("Enter")
        page.get_by_label("Reason (optional)").fill("Plans changed")
        page.keyboard.press("Enter")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        toggle.press("Space")
        assert not page.locator("#gt-reason").is_visible()
        assert conn.execute("SELECT status FROM room_reservation").fetchone()[0] == "requested"
        toggle.press("Enter")
        page.get_by_role("button", name="Confirm withdrawal").press("Enter")
        page.get_by_text("Reservation withdrawn").wait_for()
        assert not page.locator(".gt-withdraw").count()
        assert conn.execute("SELECT status, decide_note FROM room_reservation").fetchone() == ("withdrawn", "Plans changed")
    finally:
        context.close()


def test_review_then_request_an_alternative_without_scripts(seasonal_browser, client, conn):
    path = submit(client, conn).split("?")[0]
    rid = conn.execute("SELECT id FROM room_reservation").fetchone()[0]
    rooms.decline(conn, rid, "admin@test.local", "Unavailable")
    context, page = page_for(seasonal_browser, client, java_script_enabled=False)
    try:
        page.goto("http://testserver" + path)
        assert not page.locator("#gt-copy").is_visible()
        page.locator(".gt-offer summary").first.click()
        assert conn.execute("SELECT count(*) FROM room_reservation").fetchone()[0] == 1
        page.get_by_role("button", name="Send new request").click()
        page.get_by_text("Waiting for approval").wait_for()
        replacement = page.locator("#gt-code").inner_text()
        page.goto("http://testserver" + path)
        assert replacement in page.locator(".gt-status").inner_text()
        assert not page.locator(".gt-offer").count()
    finally:
        context.close()
