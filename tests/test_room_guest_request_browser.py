"""Anonymous guest request journeys starting from the room poster address."""
from playwright.sync_api import expect

import rooms
import storage as st
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_rooms_guest_pages import conn, sid

URL = "http://testserver/room"


def test_keyboard_hours_pending_and_phone_only_recovery(seasonal_browser, client, conn, monkeypatch):
    monkeypatch.setattr(rooms, "_emit", lambda *a, **kw: None)
    day = rooms.public_days(conn)[2]["day"]
    user = st.get_admin_user(conn, "encoder@test.local")["id"]
    rooms.request(conn, title="Staff review", day=day, slot_ids=[sid(conn, 14)], requester_user_id=user)
    rooms.add_block(conn, "admin", day, [sid(conn, 9)], "Private reason")
    context, page = page_for(seasonal_browser, client, viewport={"width": 320, "height": 690})
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    try:
        page.goto(URL)
        page.locator(f'a[href="/room?date={day}"]').press("Enter")
        expect(page.locator(".gr-time")).to_contain_text("Requested")
        assert "Staff review" not in page.content() and "Private reason" not in page.content()
        start, end = page.locator("#rp-from"), page.locator("#rp-to")
        expect(start).to_have_value("")
        expect(end).to_have_value("")
        expect(start.locator(f'option[value="{sid(conn, 9)}"]')).to_be_disabled()
        start.select_option(str(sid(conn, 8)))
        expect(end.locator(f'option[value="{sid(conn, 10)}"]')).to_be_disabled()
        expect(page.get_by_role("button", name="Morning")).to_have_count(0)
        page.get_by_role("button", name="Afternoon").press("Enter")
        expect(page.locator(".gr-selection")).to_contain_text("Another request overlaps")
        expect(page.locator(".gr-review")).to_contain_text("1 PM – 5 PM")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#rp-title").fill("Community meeting")
        page.locator("#rp-name").fill("Alex Guest")
        page.locator("#rp-phone").fill("123")
        page.locator("input[name=consent]").check()
        send = page.get_by_role("button", name="Send my request")
        send.click()
        expect(page.locator("#gr-error")).to_contain_text("at least 7 digits")
        expect(page.locator("#rp-phone")).to_be_focused()
        expect(page.locator("#rp-title")).to_have_value("Community meeting")
        expect(page.locator(".gr-review")).to_contain_text("1 PM – 5 PM")
        page.locator("#rp-phone").fill("5550101234")
        send.click()
        expect(page.get_by_text("Request sent.", exact=False).first).to_be_visible()
        assert conn.execute("SELECT status,ext_phone FROM room_reservation WHERE source='external'").fetchall() == [
            ("requested", "5550101234")]
    finally:
        context.close()


def test_date_change_and_submission_without_scripts(seasonal_browser, client, conn, monkeypatch):
    monkeypatch.setattr(rooms, "_emit", lambda *a, **kw: None)
    days = rooms.public_days(conn)
    first, later = days[0]["day"], days[12]["day"]
    context, page = page_for(seasonal_browser, client, viewport={"width": 390, "height": 844},
                             java_script_enabled=False)
    try:
        page.goto(URL + "?date=" + first)
        expect(page.locator(".gr-quick")).to_be_hidden()
        if rooms.meal_request_reason(first):
            expect(page.locator('input[name="meals"]')).to_have_count(0)
        page.locator("#rp-title").fill("Guest visit")
        page.locator("#rp-name").fill("Alex Guest")
        page.locator("#rp-email").fill("alex@example.invalid")
        page.locator(".gr-change > summary").press("Enter")
        page.locator(".gr-later summary").click()
        page.locator(f'button[value="{later}"]').click()
        expect(page.locator('[name="day"]')).to_have_value(later)
        expect(page.locator("#rp-email")).to_have_value("alex@example.invalid")
        expect(page.locator("#rp-title")).to_have_value("Guest visit")
        assert "alex" not in page.url and not conn.execute("SELECT id FROM room_reservation").fetchall()
        page.locator("#rp-from").select_option(str(sid(conn, 10)))
        page.locator("#rp-to").select_option(str(sid(conn, 10)))
        page.locator("input[name=consent]").check()
        page.get_by_role("button", name="Send my request").click()
        expect(page.get_by_text("Request sent.", exact=False).first).to_be_visible()
        assert conn.execute("SELECT day,title FROM room_reservation").fetchall() == [(later, "Guest visit")]
    finally:
        context.close()
