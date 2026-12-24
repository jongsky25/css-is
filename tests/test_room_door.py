"""Door availability must account for closures, including individual hours."""
import rooms
import storage as st
import tzutil as tz
from tests.test_rooms_display import S, THU, at, book, conn


def test_closed_hours_interrupt_free_time_and_merge_across_slots(conn):
    book(conn, "Workshop", (14, 15))
    rooms.add_block(conn, "admin@test.local", at(8).date(), S(conn, 10, 11), "Internal note", today=at(8).date())
    rooms.add_block(conn, "admin@test.local", at(8).date(), S(conn, 13), "Separate note", today=at(8).date())
    before = rooms.display_data(conn, at(9, 59))
    assert before["free_until_label"] == "10 AM"
    assert before["next"]["title"] == "Room closed"
    during = rooms.display_data(conn, at(10))
    assert during["current"]["label"] == "10 AM – 12 PM" and during["free_until"] is None
    assert during["next"]["label"] == "1 PM – 2 PM"
    after = rooms.display_data(conn, at(12))
    assert after["current"] is None and after["free_until_label"] == "1 PM"
    assert rooms.display_data(conn, at(14))["current"]["title"] == "Workshop"


def test_door_uses_office_hours_and_12_hour_clock(conn):
    for h, label, period in [(0, "12:00", "AM"), (7, "7:00", "AM"), (12, "12:00", "PM"), (19, "7:00", "PM")]:
        d = rooms.display_data(conn, at(h))
        assert (d["clock"], d["period"]) == (label, period)
        assert d["free_until"] == ("19:00" if 7 <= h < 19 else None)


def test_private_display_keeps_closure_notes_and_display_address_off_screen(client, viewer, conn, monkeypatch):
    monkeypatch.setattr(tz, "now_local", lambda: at(10, 20))
    token = rooms.display_token(conn)
    rooms.add_block(conn, "admin@test.local", THU, S(conn, 10), "Internal note", today=at(8).date())
    for browser, path in ((client, f"/rooms/display/{token}"), (viewer, "/rooms/display")):
        page = browser.get(path)
        assert "Internal note" not in page.text and token not in page.text
        assert "Until 11 AM" in page.text and 'data-state="closed"' in page.text
        assert 'href="/room"' in page.text and page.headers["referrer-policy"] == "no-referrer"
        assert 'http-equiv="refresh" content="60"' in page.text
    st.set_setting(conn, rooms.DISPLAY_TITLES_KEY, "0")
    rooms.add_block(conn, "admin@test.local", THU, None, "Full day note", today=at(8).date())
    closed = client.get(f"/rooms/display/{token}")
    assert "Full day note" not in closed.text and "7 AM – 7 PM" not in closed.text
    assert "No meetings today." in closed.text
    rooms.reset_display_token(conn)
    invalid = client.get(f"/rooms/display/{token}")
    assert invalid.status_code == 404 and invalid.headers["cache-control"] == "no-store"
