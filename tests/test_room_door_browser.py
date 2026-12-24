"""The TV page uses the office clock, survives a network gap and honours privacy changes."""
import rooms
import storage as st
import tzutil as tz
from tests.test_appearance_browser import page_for, seasonal_browser
from tests.test_rooms_display import at, book, conn


def test_office_minute_network_retry_and_address_rotation(seasonal_browser, client, conn, monkeypatch):
    book(conn, "Private workshop", (10,))
    now = at(9, 59).replace(second=58)
    monkeypatch.setattr(tz, "now_local", lambda: now)
    url = "http://testserver/rooms/display/" + rooms.display_token(conn)
    context, page = page_for(seasonal_browser, client)
    try:
        page.clock.install()
        page.goto(url)
        assert page.locator("#state").inner_text().strip() == "Free"
        assert "Until 10 AM" in page.locator(".status").inner_text()
        now = at(10)
        page.clock.fast_forward(2100)
        page.locator('[data-state="busy"]').wait_for(timeout=8000)
        assert "10:00 AM" in page.locator("#clock").inner_text()
        assert "Private workshop" in page.locator(".meeting").inner_text()
        page.route(url, lambda route: route.abort(), times=1)
        page.clock.fast_forward(60000)
        page.locator("#offline").wait_for(timeout=8000)
        assert not page.locator("#door").is_visible()
        st.set_setting(conn, rooms.DISPLAY_TITLES_KEY, "0")
        page.clock.fast_forward(15000)
        page.locator("#door").wait_for(timeout=8000)
        assert "Private workshop" not in page.content() and "Reserved" in page.content()
        rooms.reset_display_token(conn)
        page.clock.fast_forward(60000)
        page.locator("#offline").wait_for(timeout=8000)
        assert not page.locator("#door").count() and "current display address" in page.inner_text("body")
    finally:
        context.close()


def test_maximum_schedule_fits_tv_and_tablet(seasonal_browser, client, conn, monkeypatch):
    monkeypatch.setattr(rooms, "_emit", lambda *args, **kwargs: None)
    for h in range(7, 19):
        book(conn, "Regional planning " + "x" * 90, (h,))
    monkeypatch.setattr(tz, "now_local", lambda: at(10, 15))
    context, page = page_for(seasonal_browser, client, java_script_enabled=False)
    try:
        page.goto("http://testserver/rooms/display/" + rooms.display_token(conn))
        assert page.locator("li").count() == 12
        assert page.locator("li.current").count() == page.locator("li.upcoming").count() == 1
        assert page.locator("aside img").evaluate("img => img.naturalWidth > 0")
        for w, h in [(1920, 1080), (1366, 768), (1024, 600), (768, 1024), (390, 844), (320, 690)]:
            page.set_viewport_size({"width": w, "height": h})
            width, height = page.evaluate("[document.documentElement.scrollWidth, document.documentElement.scrollHeight]")
            assert width <= w and (w < 768 or height <= h), (w, h, width, height)
            qr = page.locator("aside img").bounding_box()
            assert qr["y"] + qr["height"] <= h, (w, h, qr)
    finally:
        context.close()
