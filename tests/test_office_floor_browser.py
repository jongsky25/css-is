"""Office floor in a real browser: two people, a bubble and a poke travel live, outside too."""
from __future__ import annotations

import os
import socket
import threading
import time

import pytest

import office_floor as of


@pytest.fixture()
def office_server(app_mod, monkeypatch):
    import auth
    import storage as st
    import uvicorn
    of.reset()
    conn = st.connect(app_mod.DB)
    users = [st.get_admin_user(conn, name) for name in ("admin@test.local", "viewer@test.local")]
    st.set_user_avatar(conn, users[0]["id"], "cat", "Mingming")
    conn.execute("UPDATE admin_user SET nickname='Ana' WHERE id=?", (users[0]["id"],))
    conn.execute("UPDATE admin_user SET nickname='Ben' WHERE id=?", (users[1]["id"],))
    conn.commit(); conn.close()
    # Ana is on leave today: her companion is on the beach, outside the building.
    monkeypatch.setattr(st, "colleague_status_for", lambda conn, viewer, day: {users[0]["id"]: "leave"})
    sock = socket.socket(); sock.bind(("127.0.0.1", 0))
    origin = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app_mod.app, log_level="error", lifespan="off"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 20
    while not server.started:
        assert time.monotonic() < deadline, "Local fixture server did not start"
        time.sleep(.02)
    cookies = [{"name": auth.COOKIE_NAME, "value": app_mod._issue_session(dict(u)), "url": origin} for u in users]
    yield origin, cookies, [u["id"] for u in users]
    server.should_exit = True; thread.join(timeout=10); sock.close(); of.reset()


def test_a_bubble_and_a_poke_reach_the_other_person(office_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies, (ana, ben) = office_server
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pages = []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844})
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.goto(origin + "/office")
            pages.append(page)
        a, b = pages
        expect(b.locator(f'.of-desk[data-id="{ana}"]')).to_have_attribute("data-state", "here", timeout=10000)
        a.fill("#of-text", "<b>Kape</b> tayo?")
        a.click("#of-say button[type=submit]")
        bubble = b.locator(f'.of-zone-leave .of-desk[data-id="{ana}"] .of-bubble')     # on the beach
        expect(bubble).to_have_text("<b>Kape</b> tayo?", timeout=10000)          # shown as text, not HTML
        if os.getenv("CSS_OFFICE_SHOT"):
            b.screenshot(path=os.environ["CSS_OFFICE_SHOT"], full_page=True)
        a.click(f'.of-desk[data-id="{ben}"]')                                    # a tap only opens the card
        expect(a.locator("#of-card")).to_be_visible()
        expect(a.locator("#of-card-name")).to_have_text("Ben")
        expect(b.locator("#of-status")).to_have_text("")
        a.click('#of-card [data-kind="poke"]')
        expect(b.locator("#of-status")).to_have_text("Ana poked you!", timeout=10000)
        expect(a.locator("#of-card")).to_be_hidden()
        b.click(f'.of-zone-leave .of-desk[data-id="{ana}"]')                     # someone outside
        expect(b.locator("#of-card-meta")).to_contain_text("On leave")
        b.click('#of-card [data-kind="wave"]')
        expect(a.locator("#of-status")).to_have_text("Ben waved at you!", timeout=10000)
        browser.close()
