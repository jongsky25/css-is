"""Office in a real browser: two people, a bubble, a poke and a walk travel live, across scenes."""
from __future__ import annotations

import os
import re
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
        a.click('#of-tabs [data-scene="office"]')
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
        a.click(f'.of-mate[data-id="{ana}"]')                                    # on leave: no office room picker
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
            for scene, count in (("office", 34), ("cafe", 22), ("field", 7), ("leave", 8)):
                page.locator(f'#of-tabs [data-scene="{scene}"]').click()
                panel = page.locator(f"#of-scene-{scene}")
                mates = panel.locator(".of-mate")
                expect(mates).to_have_count(count)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                sprites = panel.locator(".of-mate:not(.tile)")
                assert sprites.evaluate_all("""els => {
                    const map = els[0].closest('.of-map').getBoundingClientRect();
                    return els.every(el => {
                        const r = el.getBoundingClientRect();
                        return r.width > 0 && r.left >= map.left && r.right <= map.right
                            && r.top >= map.top && r.bottom <= map.bottom;
                    });
                }""")
                if width == 390:
                    panel.screenshot(path=str(tmp_path / f"{scene}.png"),
                                     style="nav.topnav,.of-bar { visibility:hidden !important; }")
                page.locator("#of-list").click()
                for group in panel.locator(".of-spot").all():
                    assert group.locator(".of-mate").evaluate_all("""els => {
                        const boxes = els.map(el => el.getBoundingClientRect());
                        return boxes.every((a,i) => boxes.slice(i+1).every(b =>
                            a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top));
                    }""")
                mates.last.click()
                expect(page.locator("#of-card-name")).to_have_text(mates.last.get_attribute("data-name"))
                page.locator(".of-card-close button").click()
                page.locator("#of-list").click()
                expect(page.locator("#of-room")).to_have_class(re.compile("map-mode"))
        browser.close()


def test_companion_walks_to_greet_a_neighbour(office_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, (ana, ben) = office_server
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1000, "height": 850})
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T12:20:00")
        page.goto(origin + "/office")
        sender = page.locator(f'.of-mate[data-id="{ana}"]')
        receiver = page.locator(f'.of-mate[data-id="{ben}"]')
        expect(sender).to_have_attribute("data-state", "here")
        # Lunch initiates a purposeful trip; a seat animation cannot change coordinates.
        page.evaluate("""el => window.initialFoot = [el.style.getPropertyValue('--x'),el.style.getPropertyValue('--y')]""",
                      sender.element_handle())
        page.wait_for_function("""el => Math.hypot(parseFloat(el.style.getPropertyValue('--x')) - parseFloat(initialFoot[0]),
            parseFloat(el.style.getPropertyValue('--y')) - parseFloat(initialFoot[1])) > 4""",
                               arg=sender.element_handle(), timeout=18000)
        receiver.click()
        page.locator('#of-card [data-kind="high5"]').click()
        expect(receiver.locator(".of-bubble")).to_contain_text("🙌 Ana")
        page.wait_for_function("""([a,b]) => {
            const coord = (e,k) => parseFloat(e.style.getPropertyValue(k));
            return Math.hypot(coord(a,'--x') - coord(b,'--x'), coord(a,'--y') - coord(b,'--y')) < 5;
        }""", arg=[sender.element_handle(),receiver.element_handle()], timeout=20000)
        browser.close()


def test_daily_routines_return_to_desk_and_respect_manual_moves(office_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, (ana, ben) = office_server
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1000, "height": 850})
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T12:20:00")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(origin + "/office")
        actor = page.locator(f'.of-mate[data-id="{ana}"]')
        expect(actor).to_have_attribute("data-state", "here")
        home = actor.evaluate("el => [el.style.getPropertyValue('--x'), el.style.getPropertyValue('--y')]")
        page.clock.run_for(6000)
        expect(actor).to_have_attribute("data-activity", "Lunch")
        expect(page.locator(f'[data-spot="pantry"] .of-mate[data-id="{ana}"]')).to_have_count(1)
        page.clock.run_for(20000)
        page.clock.set_system_time("2026-12-07T13:30:00")
        page.clock.run_for(30000)
        expect(actor).to_have_attribute("data-activity", "Desk time")
        assert actor.evaluate("el => [el.style.getPropertyValue('--x'), el.style.getPropertyValue('--y')]") == home
        actor.click()
        page.locator('#of-card [data-go="lounge"]').click()
        expect(page.locator(f'[data-spot="lounge"] .of-mate[data-id="{ana}"]')).to_have_count(1)
        page.mouse.move(0, 0)
        page.clock.run_for(60000)
        expect(page.locator(f'[data-spot="lounge"] .of-mate[data-id="{ana}"]')).to_have_count(1)
        page.emulate_media(reduced_motion="reduce")
        page.clock.set_system_time("2026-12-08T12:20:00")
        page.clock.run_for(6000)
        expect(page.locator(f'[data-spot="lounge"] .of-mate[data-id="{ana}"]')).to_have_count(1)
        page.emulate_media(reduced_motion="no-preference")
        page.clock.run_for(30000)
        expect(actor).to_have_attribute("data-activity", "Lunch")
        # Offline colleagues stay still; simulated breaks never manufacture presence.
        expect(page.locator(f'.of-mate[data-id="{ben}"]')).to_have_attribute("data-state", "offline")
        assert not errors
        browser.close()


@pytest.mark.parametrize("scene", ["office", "field", "leave"])
def test_full_screen_floor_and_tap_destination(office_server, monkeypatch, scene):
    from playwright.sync_api import expect, sync_playwright

    import storage as st

    origin, cookies, (_, ben) = office_server
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {ben: scene})
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(**pw.devices["Pixel 7"], reduced_motion="reduce")
        context.add_cookies([cookies[1]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + "/office")
        actor = page.locator(f'.of-mate[data-id="{ben}"]')
        expect(actor).to_have_attribute("data-state", "here")
        page.locator(f'#of-tabs [data-scene="{scene}"]').tap()
        page.locator("#of-expand").tap()
        viewer = page.locator("#of-viewer")
        floor = viewer.locator(f".of-scene-{scene} .of-map")
        camera = viewer.locator(f".of-scene-{scene} .of-camera")
        for width, height in [(390, 844), (844, 390), (1280, 800), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            expect(page.locator("#of-exit")).to_be_in_viewport()
            page.wait_for_function("""map => {
                const c = map.parentElement.getBoundingClientRect();
                const r = map.getBoundingClientRect();
                return r.width >= Math.min(c.width,c.height*4/3)-1 && r.left >= c.left-1 && r.top >= c.top-1
                    && r.right <= c.right+1 && r.bottom <= c.bottom+1;
            }""", arg=floor.element_handle())
        fit = floor.bounding_box()
        viewer.get_by_role("button", name="Zoom in").tap()
        box = floor.bounding_box()
        assert box["width"] > fit["width"] * 1.4
        x, y = .51, .66
        page.touchscreen.tap(box["x"] + box["width"] * x, box["y"] + box["height"] * y)
        expect(floor.locator(".of-destination")).to_be_visible()
        page.wait_for_function("""el => Math.abs(parseFloat(el.style.getPropertyValue('--x'))-51)<0.5
            && Math.abs(parseFloat(el.style.getPropertyValue('--y'))-66)<0.5""", arg=actor.element_handle())
        moves = []
        page.on("request", lambda req: moves.append(req) if req.url.endswith("/office/move") else None)
        page.mouse.move(155, 440)
        page.mouse.down()
        page.mouse.move(110, 410, steps=6)
        page.mouse.up()
        assert camera.evaluate("c => c.scrollLeft") > 0
        actor.tap()
        expect(page.locator("#of-card")).to_be_visible()
        expect(page.locator("#of-card-go")).to_be_visible(visible=scene == "office")
        page.locator(".of-card-close button").tap()
        viewer.get_by_role("button", name="Fit floor").tap()
        assert abs(floor.bounding_box()["width"] - fit["width"]) < 1
        touch = context.new_cdp_session(page)
        def fingers(kind, xs):
            touch.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [
                {"x": x, "y": 435, "id": i} for i, x in enumerate(xs)]})
        fingers("touchStart", [145, 245])
        fingers("touchMove", [100, 290])
        fingers("touchEnd", [])
        assert floor.bounding_box()["width"] > fit["width"] * 1.7
        assert not moves
        page.locator("#of-exit").tap()
        expect(viewer).to_be_hidden()
        expect(page.locator("#of-expand")).to_be_focused()
        page.keyboard.press("Enter")
        expect(viewer).to_be_visible()
        page.keyboard.press("Escape")
        expect(viewer).to_be_hidden()
        page.reload()
        expect(actor).to_have_attribute("data-state", "here")
        page.wait_for_function("""el => Math.abs(parseFloat(el.style.getPropertyValue('--x'))-51)<0.5
            && Math.abs(parseFloat(el.style.getPropertyValue('--y'))-66)<0.5""", arg=actor.element_handle())
        browser.close()


def test_shared_cafe_seat_and_theme_change(office_server, monkeypatch):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (ana, ben) = office_server
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {ana: "wfh", ben: "wfh"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages = []
        for cookie in cookies:
            context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                          has_touch=True, reduced_motion="reduce")
            context.add_cookies([cookie])
            context.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = context.new_page()
            page.goto(origin + "/office")
            expect(page.locator("#of-room")).to_have_attribute("data-scene", "cafe")
            pages.append(page)
        a, b = pages
        left_laptop = '#of-scene-cafe .of-item[data-item="computer"]'
        a.locator(left_laptop).tap()
        for page in pages:
            expect(page.locator(f'.of-mate[data-id="{ana}"]')).to_have_attribute("data-item", "computer")
        b.locator(left_laptop).tap()
        expect(b.locator("#of-status")).to_contain_text("already using")
        b.get_by_role("button", name="Work at the right laptop").click()
        for page in pages:
            expect(page.locator(f'.of-mate[data-id="{ben}"]')).to_have_attribute("data-using", "computer-right")
            expect(page.locator(f'.of-mate[data-id="{ana}"]')).to_have_attribute("data-using", "computer")
        decor = a.locator("#of-scene-cafe .of-decor")
        for season, symbol in [("christmas", "🎄"), ("newyear", "🎆")]:
            a.evaluate("season => document.documentElement.dataset.season = season", season)
            assert symbol in decor.evaluate("el => getComputedStyle(el, '::before').content")
        expect(a.locator(f'.of-mate[data-id="{ana}"]')).to_have_attribute("data-item", "computer")
        assert a.request.post(origin + "/office/move", data={"spot": "pantry"}, headers={"Origin": origin}).status == 400
        a.get_by_role("button", name="Work at the middle laptop").tap()
        expect(b.locator(f'.of-mate[data-id="{ana}"]')).to_have_attribute("data-using", "computer-middle")
        b.locator(left_laptop).tap()
        for page in pages:
            expect(page.locator(f'.of-mate[data-id="{ben}"]')).to_have_attribute("data-using", "computer")
            left = page.locator(f'.of-mate[data-id="{ben}"] .of-name').bounding_box()
            middle = page.locator(f'.of-mate[data-id="{ana}"] .of-name').bounding_box()
            assert left["x"] + left["width"] < middle["x"]
        if os.getenv("CSS_CAFE_SHOT"):
            a.locator("#of-scene-cafe .of-map").screenshot(path=os.environ["CSS_CAFE_SHOT"])
        browser.close()


def test_christmas_hunt_persists_and_only_shares_the_outfit(office_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies, (_, ben) = office_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages = []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.goto(origin + "/office")
            pages.append(page)
        coworker, player = pages
        coworker.locator('#of-tabs [data-scene="office"]').click()
        # Exercise a fast pair of moves deterministically, even on a slow runner.
        player.route("**/office/move", lambda route: route.fulfill(status=429, json={"ok": False}), times=1)
        expect(player.locator("#office-skin")).to_be_hidden()
        for count, key in enumerate(of.PAROLS, 1):
            if count == 2:
                player.locator("#of-expand").click()
                player.emulate_media(reduced_motion="no-preference")
            player.locator(f'[data-parol="{key}"]').click()
            player.get_by_role("button", name="Interact", exact=True).click()
            expect(player.locator("#parol-message")).to_contain_text(f"{count} of 12 collected · {12 - count} left")
            if count < 12:
                player.locator("#parol-close").click()
            if count == 2:
                player.emulate_media(reduced_motion="reduce")
                player.locator("#of-exit").click()
            if count == 7:
                player.reload()
                expect(player.locator("#parol-count")).to_have_text("7 of 12 collected")
                expect(player.locator(".of-parol:visible")).to_have_count(5)
        expect(player.locator("#parol-message")).to_contain_text("Christmas skin unlocked")
        player.locator("#parol-equip").click()
        expect(player.locator("#of-room")).to_have_class(re.compile("christmas-office"))
        expect(coworker.locator(f'.of-mate[data-id="{ben}"] .of-scarf')).to_be_visible()
        expect(coworker.locator("#of-room")).not_to_have_class(re.compile("christmas-office"))
        expect(coworker.locator("#parol-count")).to_have_text("0 of 12 collected")
        player.reload()
        expect(player.locator("#office-skin")).to_have_text("Remove Christmas skin")
        player.locator("#office-skin").click()
        expect(coworker.locator(f'.of-mate[data-id="{ben}"] .of-scarf')).to_be_hidden()
        expect(player.locator("#of-room")).not_to_have_class(re.compile("christmas-office"))
        browser.close()
