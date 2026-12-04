"""Office in a real browser: two people, a bubble, a poke and a walk travel live, across scenes."""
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
        expect(b.locator(f'.of-mate[data-id="{ana}"]')).to_have_attribute("data-state", "here", timeout=10000)
        a.fill("#of-text", "<b>Kape</b> tayo?")
        a.click("#of-say button[type=submit]")
        bubble = b.locator(f'.of-scene-leave .of-mate[data-id="{ana}"] .of-bubble')     # on the beach
        expect(bubble).to_have_text("<b>Kape</b> tayo?", timeout=10000)          # shown as text, not HTML
        if os.getenv("CSS_OFFICE_SHOT"):
            b.screenshot(path=os.environ["CSS_OFFICE_SHOT"], full_page=True)
        a.click(f'.of-mate[data-id="{ben}"]')                                    # a tap only opens the card
        expect(a.locator("#of-card")).to_be_visible()
        expect(a.locator("#of-card-name")).to_have_text("Ben")
        expect(b.locator("#of-status")).to_have_text("")
        a.click('#of-card [data-kind="poke"]')
        expect(b.locator("#of-status")).to_have_text("Ana poked you!", timeout=10000)
        expect(a.locator("#of-card")).to_be_hidden()
        b.click('#of-tabs [data-scene="leave"]')                                  # phones show one scene at a time
        expect(b.locator(f'.of-scene-leave .of-mate[data-id="{ana}"]')).to_be_visible()
        expect(b.locator(f'.of-scene-office .of-mate[data-id="{ben}"]')).to_be_hidden()
        b.click(f'.of-scene-leave .of-mate[data-id="{ana}"]')                     # someone at the beach
        expect(b.locator("#of-card-meta")).to_contain_text("On leave")
        b.click('#of-card [data-kind="wave"]')
        expect(a.locator("#of-status")).to_have_text("Ben waved at you!", timeout=10000)
        b.click('#of-tabs [data-scene="office"]')
        b.click(f'.of-mate[data-id="{ben}"]')                                    # tap yourself: walk somewhere
        expect(b.locator("#of-card-actions")).to_be_hidden()
        b.click('#of-card [data-go="pantry"]')
        expect(a.locator(f'[data-spot="pantry"] .of-mate[data-id="{ben}"]')).to_have_count(1, timeout=10000)
        expect(b.locator(f'[data-spot="pantry"] .of-mate[data-id="{ben}"]')).to_have_count(1, timeout=10000)
        a.click('#of-tabs [data-scene="leave"]')
        a.click(f'.of-mate[data-id="{ana}"]')                                    # on leave: no walking
        expect(a.locator("#of-card-go")).to_be_hidden()
        browser.close()


def test_crowded_scenes_keep_every_companion_reachable(office_server, monkeypatch, tmp_path):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, _ = office_server
    floor = of.floor

    def crowded(conn):
        base = floor(conn)[0]
        names = ("Alex", "Charlie de la Cruz", "Drew", "June", "Lou", "Sam", "Wren")
        return [dict(base, id=i, name=names[i % 7], stage=1 + i % 4, kind=("cat", "rabbit", "bird")[i % 3])
                for i in range(100, 171)]

    monkeypatch.setattr(of, "floor", crowded)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {
        **dict.fromkeys(range(134, 156), "wfh"), **dict.fromkeys(range(156, 163), "field"),
        **dict.fromkeys(range(163, 171), "leave")})
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(reduced_motion="reduce", viewport={"width": 390, "height": 844})
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.goto(origin + "/office")
        for width in (320, 390, 1280):
            page.set_viewport_size({"width": width, "height": 844})
            for scene, count in (("office", 56), ("field", 7), ("leave", 8)):
                if width < 960:
                    page.locator(f'#of-tabs [data-scene="{scene}"]').click()
                panel = page.locator(f"#of-scene-{scene}")
                mates = panel.locator(".of-mate")
                expect(mates).to_have_count(count)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                for group in panel.locator(".of-spot").all():
                    buttons = group.locator(".of-mate")
                    assert buttons.evaluate_all("""els => {
                        const boxes = els.map(el => el.getBoundingClientRect());
                        return els.every(el => el.scrollWidth <= el.clientWidth + 1)
                            && boxes.every((a, i) => boxes.slice(i+1).every(b =>
                                a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top));
                    }""")
                if width == 390:
                    panel.screenshot(path=str(tmp_path / f"{scene}.png"),
                                     style="nav.topnav,.of-bar { visibility:hidden !important; }")
                mates.last.click()
                expect(page.locator("#of-card-name")).to_have_text(mates.last.get_attribute("data-name"))
                page.locator(".of-card-close button").click()
            if width < 960:
                page.locator("#of-list").click()
                expect(page.locator("#of-list")).to_have_attribute("aria-pressed", "true")
                page.locator("#of-list").click()
        browser.close()
