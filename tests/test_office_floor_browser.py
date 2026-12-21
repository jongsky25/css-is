"""Office in a real browser: two people, a bubble, a poke and a walk travel live, across scenes."""
from __future__ import annotations

from contextlib import contextmanager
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


def enter_home_scene(page):
    scene = page.locator("#of-room").get_attribute("data-scene")
    page.locator(f'#of-destinations [data-scene="{scene}"]').click()


def open_room_tools(page):
    enter_home_scene(page)
    page.locator("#of-tools").click()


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
            open_room_tools(page)
            pages.append(page)
        a, b = pages
        expect(b.locator(f'.of-mate[data-id="{ana}"]')).to_have_attribute("data-state", "here", timeout=10000)
        a.fill("#of-text", "<b>Kape</b> tayo?")
        a.click("#of-say button[type=submit]")
        bubble = b.locator(f'.of-scene-leave .of-mate[data-id="{ana}"] .of-bubble')     # on the beach
        expect(bubble).to_have_text("<b>Kape</b> tayo?", timeout=10000)          # shown as text, not HTML
        if os.getenv("CSS_OFFICE_SHOT"):
            b.screenshot(path=os.environ["CSS_OFFICE_SHOT"], full_page=True)
        a.locator("#of-open-map").click()
        a.click('#of-destinations [data-scene="office"]')
        a.locator("#of-tools").click()
        ben_mate = a.locator(f'.of-mate[data-id="{ben}"]'); tap(ben_mate)                                    # a tap only opens the card
        expect(a.locator("#of-card")).to_be_visible()
        expect(a.locator("#of-card-name")).to_have_text("Ben")
        expect(b.locator("#of-status")).to_have_text("")
        a.click('#of-card [data-kind="poke"]')
        expect(b.locator("#of-status")).to_have_text("Ana poked you!", timeout=10000)
        expect(a.locator("#of-card")).to_be_hidden()
        b.locator("#of-open-map").click()
        b.click('#of-destinations [data-scene="leave"]')                                  # phones show one scene at a time
        b.locator("#of-tools").click()
        expect(b.locator(f'.of-scene-leave .of-mate[data-id="{ana}"]')).to_be_visible()
        expect(b.locator(f'.of-scene-office .of-mate[data-id="{ben}"]')).to_be_hidden()
        ana_mate = b.locator(f'.of-scene-leave .of-mate[data-id="{ana}"]'); tap(ana_mate)                     # someone at the beach
        expect(b.locator("#of-card-meta")).to_contain_text("On leave")
        b.click('#of-card [data-kind="wave"]')
        expect(a.locator("#of-status")).to_have_text("Ben waved at you!", timeout=10000)
        b.locator("#of-open-map").click()
        b.click('#of-destinations [data-scene="office"]')
        b.locator("#of-tools").click()
        ben_self = b.locator(f'.of-scene-office .of-mate[data-id="{ben}"]'); tap(ben_self)   # tap yourself: walk somewhere
        expect(b.locator("#of-card-actions")).to_be_hidden()
        b.click('#of-card [data-go="pantry"]')
        expect(a.locator(f'[data-spot="pantry"] .of-mate[data-id="{ben}"]')).to_have_count(1, timeout=10000)
        expect(b.locator(f'[data-spot="pantry"] .of-mate[data-id="{ben}"]')).to_have_count(1, timeout=10000)
        a.locator("#of-open-map").click()
        a.click('#of-destinations [data-scene="leave"]')
        a.locator("#of-tools").click()
        ana_self = a.locator(f'.of-scene-leave .of-mate[data-id="{ana}"]'); tap(ana_self)    # on leave: no office room picker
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
                if not page.locator("#of-neighborhood").is_visible():
                    page.locator("#of-open-map").click()
                page.locator(f'#of-destinations [data-scene="{scene}"]').click()
                page.locator("#of-tools").click()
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


def head(locator):
    """A tap point on a companion that nothing covers, trying the head first.

    A lantern at their feet, a chair they sit in or the lunch counter they sit at can
    cover part of them; a person must still be tappable somewhere on their figure.
    A person still walking can move under furniture after the point is chosen, so
    wait until they stand still first."""
    locator.scroll_into_view_if_needed()
    point = locator.evaluate("""async el => {
        const frame = () => new Promise(r => requestAnimationFrame(r));
        let last = '', still = 0;
        for (let i = 0; i < 600; i++) {
            await frame();
            const box = el.getBoundingClientRect(), key = [box.left, box.top, box.width, box.height].join();
            still = key === last ? still + 1 : 0;
            last = key;
            if (still < 5 || el.classList.contains('of-walking')) continue;
            for (const fy of [.2, .12, .3, .4, .5, .6, .7])
                for (const fx of [.5, .35, .65, .25, .75]) {
                    const hit = document.elementFromPoint(box.left + box.width * fx, box.top + box.height * fy);
                    if (hit && el.contains(hit)) return {x: box.width * fx, y: box.height * fy};
                }
            // Another walker can pass in front of a stationary companion.
            if (!el.closest('.of-scene').querySelector('.of-walking')) break;
        }
        return null;
    }""")
    assert point, "the companion is covered everywhere and cannot be tapped"
    return point


def tap(locator, attempts=6):
    """Tap a companion that may still be on its way somewhere.

    A walker can pause long enough to look still, then sit down behind a counter that
    covers the chosen point. Choose a new point when the tap is blocked."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    for attempt in range(attempts):
        try:
            return locator.click(position=head(locator), timeout=5000)
        except PlaywrightTimeout:
            if attempt == attempts - 1:
                raise


def test_companion_walks_to_greet_a_neighbour(office_server, app_mod, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, (ana, ben) = office_server
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    # The reference data has two more active accounts, and all four companions have
    # lunch at 12:20. Two may walk at once, so Ana could queue behind two other trips
    # past the timeout below. With only Ana and Ben on the floor, both walk at once.
    conn = st.connect(app_mod.DB)
    conn.execute("UPDATE admin_user SET active=0 WHERE id NOT IN (?,?)", (ana, ben))
    conn.commit(); conn.close()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1000, "height": 850})
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T12:20:00")
        page.goto(origin + "/office")
        open_room_tools(page)
        sender = page.locator(f'.of-mate[data-id="{ana}"]')
        receiver = page.locator(f'.of-mate[data-id="{ben}"]')
        expect(sender).to_have_attribute("data-state", "here")
        # Lunch initiates a purposeful trip; a seat animation cannot change coordinates.
        page.evaluate("""el => window.initialFoot = [el.style.getPropertyValue('--x'),el.style.getPropertyValue('--y')]""",
                      sender.element_handle())
        page.wait_for_function("""el => Math.hypot(parseFloat(el.style.getPropertyValue('--x')) - parseFloat(initialFoot[0]),
            parseFloat(el.style.getPropertyValue('--y')) - parseFloat(initialFoot[1])) > 4""",
                               arg=sender.element_handle(), timeout=18000)
        stride = sender.locator(".cat-mature .cat-stride")
        expect(stride).to_be_visible()
        expect(stride).to_have_css("animation-name", "of-cat-stride")
        expect(sender.locator(".cat-rest")).to_be_hidden()
        # Tap the head: a parol lantern on Ben's lunch spot may sit over his middle.
        tap(receiver)
        page.locator('#of-card [data-kind="high5"]').click()
        expect(receiver.locator(".of-bubble")).to_contain_text("🙌 Ana")
        page.wait_for_function("""([a,b]) => {
            const coord = (e,k) => parseFloat(e.style.getPropertyValue(k));
            return Math.hypot(coord(a,'--x') - coord(b,'--x'), coord(a,'--y') - coord(b,'--y')) < 5;
        }""", arg=[sender.element_handle(),receiver.element_handle()], timeout=20000)
        browser.close()


# Deliver accepted floor events without depending on network timing.
FLOOR_MOVES = """localStorage.setItem('css_tour_optout','1');
    window.EventSource = class {
        constructor(url) {
            if (url === '/office/stream') window.receive = data => this.onmessage({data:JSON.stringify(data)});
        }
        close() {}
    };
    window.move = (id,x,y,item) => receive({type:'move',id,spot:'desks',point:{x,y},item});"""


def test_companion_conversation_and_passing_wave(office_server, monkeypatch):
    check_companion_conversation(office_server, monkeypatch, "chromium")


def check_companion_conversation(office_server, monkeypatch, engine):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, ids = office_server
    roster = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [p for p in roster(conn) if p["id"] in ids])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T08:00:00")
        page.clock.pause_at("2026-12-07T08:01:00")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.mouse.move(0, 0)
        page.evaluate("([a,b]) => { move(a,45,60); move(b,54,60); }", ids)
        # Once the manual holds expire, the pair can start chatting in place.
        page.clock.set_system_time("2026-12-07T08:12:00")
        page.clock.run_for(650)
        speaker = page.locator("[data-speaking]")
        first = speaker.get_attribute("data-id")
        line = speaker.locator(".of-small-talk").inner_text()
        assert line and line != "•••"
        page.clock.run_for(4200)
        assert speaker.get_attribute("data-id") == first
        assert page.locator("[data-response]").count() == 0
        page.emulate_media(reduced_motion="no-preference")
        page.clock.run_for(600)
        assert speaker.get_attribute("data-id") != first
        assert speaker.locator(".of-small-talk").inner_text() != line
        assert page.locator('[data-response="nod"]').get_attribute("data-id") == first
        assert page.locator("[data-chat-facing].left").count() == 1
        assert page.locator(".of-bubble").count() == 0
        page.evaluate("id => receive({type:'say',from:id,text:'Real message'})", int(first))
        expect(page.locator(".of-bubble")).to_have_text("Real message")
        assert page.locator("[data-chat-facing],[data-response],[data-speaking]").count() == 0

        page.emulate_media(reduced_motion="reduce")
        page.evaluate("([a,b]) => { move(a,45,40); move(b,52,59); }", ids)
        page.clock.run_for(7800)
        assert page.locator("[data-passing]").count() == 0
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("([a,b]) => { move(a,45,60); move(b,52,22); }", ids)
        page.clock.run_for(650)
        assert page.locator('.of-walking[data-passing="wave"]').count() == 1
        assert page.locator('.of-walking[data-passing="reply"]').count() == 1
        assert page.locator(".of-bubble,.of-gesture,[data-greeting]").count() == 0
        page.evaluate("a => move(a,45,48)", ids[0])
        assert page.locator("[data-passing]").count() == 0
        page.clock.run_for(6000)
        for uid, y in zip(ids, (48, 22)):
            actor = page.locator(f'.of-mate[data-id="{uid}"]')
            assert actor.evaluate("el => el.style.getPropertyValue('--y')") == f"{y}%"

        def cross_aisle():
            page.emulate_media(reduced_motion="reduce")
            page.evaluate("([a,b]) => { move(a,42,60); move(b,56,61); }", ids)
            page.emulate_media(reduced_motion="no-preference")
            page.evaluate("([a,b]) => { move(a,62,60); move(b,36,61); }", ids)
            page.clock.run_for(600)

        # Another encounter during the cooldown stays quiet. On a later
        # crossing the lower name moves down until both waves finish.
        cross_aisle()
        assert page.locator("[data-passing]").count() == 0
        page.clock.set_system_time("2026-12-07T08:13:00")
        cross_aisle()
        assert page.locator("[data-passing]").count() == 2
        assert page.locator("[data-lower-name]").get_attribute("data-id") == str(ids[1])
        page.clock.run_for(1600)
        assert page.locator("[data-passing],[data-lower-name]").count() == 0
        browser.close()


def test_office_light(office_server, monkeypatch):
    check_office_light(office_server, monkeypatch, "chromium")


def check_office_light(office_server, monkeypatch, engine):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, (ana, ben) = office_server
    # Only the scripted occupants may take the desk whose glow we check.
    floor_roster = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [p for p in floor_roster(conn) if p["id"] in (ana, ben)])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator, 'hardwareConcurrency', {value:8});
            Object.defineProperty(navigator, 'deviceMemory', {value:8});
        """)
        page = ctx.new_page()
        page.clock.set_fixed_time("2026-12-18T07:00:00")
        page.goto(origin + "/office")
        enter_home_scene(page)
        floor = page.locator("#of-scene-office .of-map")
        light = page.locator(".of-light")
        expect(light).to_be_visible()
        expect(light).to_have_css("pointer-events", "none")
        assert light.bounding_box() == floor.bounding_box()

        def at(hour):
            page.clock.set_fixed_time(f"2026-12-18T{hour}:00:00")
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            return light.evaluate("""el => ['--slant','--reach','--sun','--night','--lamps']
                .map(k => parseFloat(getComputedStyle(el).getPropertyValue(k)))""")

        morning, noon, evening, night = [at(h) for h in ("07", "12", "17", "20")]
        assert morning[0] < noon[0] == 0 < evening[0]
        assert morning[1] > noon[1] < evening[1]
        assert noon[2] > 0 and noon[3:] == [0, 0] and night[2:] == [0, 1, 1]
        assert evening[4] > 0
        expect(floor).to_have_css("background-image", re.compile("garden-office-night[.]webp"))
        at("12")
        expect(floor).to_have_css("background-image", re.compile("garden-office[.]webp"))
        at("20")

        brewer = light.locator(".of-brewer")
        screen = floor.locator('[data-item="computer"] > .of-live-screen')
        page.evaluate("""([a,b]) => {
            move(a,35.2,61,'computer');
            receive({type:'move',id:b,spot:'pantry',point:{x:73,y:80},item:'coffee'});
        }""", [ana, ben])
        expect(brewer).to_be_visible()
        expect(light.locator(".garden-counter")).to_have_css("opacity", "1")
        expect(light.locator(".garden-screen-middle")).to_have_css("opacity", "1")
        expect(light.locator(".garden-butterfly")).to_be_hidden()
        expect(screen).to_be_visible()
        steam = brewer.locator("g path").first
        expect(steam).to_have_css("animation-name", "none")
        page.emulate_media(reduced_motion="no-preference")
        expect(steam).to_have_css("animation-name", "of-steam")
        clouds = light.locator(".of-clouds")
        expect(clouds).to_have_css("animation-name", "none")
        at("12")
        expect(clouds).to_have_css("animation-name", "of-drift")
        expect(light.locator(".garden-butterfly")).to_have_css("animation-name", "garden-flutter")
        page.emulate_media(reduced_motion="reduce")
        expect(clouds).to_have_css("animation-name", "none")
        page.evaluate("([a,b]) => { move(a,45,60); move(b,53,60); }", [ana, ben])
        expect(brewer).to_be_hidden()
        expect(light.locator(".garden-counter")).to_have_css("opacity", "0")
        expect(light.locator(".garden-butterfly")).to_have_css("animation-name", "none")
        expect(screen).to_be_hidden()

        # Feed one walk smooth frames followed by 25 fps without slowing the test runner.
        page.emulate_media(reduced_motion="no-preference")
        quiet_after_fast_start = page.evaluate("""a => {
            const original = window.requestAnimationFrame, queue = [];
            window.requestAnimationFrame = callback => queue.push(callback);
            move(a,45,20);
            let now = performance.now();
            function step(ms) {
                now += ms;
                for (const callback of queue.splice(0)) callback(now);
            }
            for (let i=0; i<20; i++) step(16);
            const quiet = document.querySelector('.of-light').classList.contains('of-quiet');
            for (let i=0; i<36; i++) step(40);
            window.requestAnimationFrame = original;
            queue.forEach(callback => original(callback));
            return quiet;
        }""", ana)
        assert not quiet_after_fast_start
        expect(light).to_have_class(re.compile("of-quiet"))
        expect(clouds).to_have_css("animation-name", "none")
        expect(light.locator(".of-vine").first).to_have_css("animation-name", "none")
        assert at("20")[4] == 1
        browser.close()


def test_floor_idle_gestures(office_server, monkeypatch):
    check_floor_idle_gestures(office_server, monkeypatch, "chromium")


def check_floor_idle_gestures(office_server, monkeypatch, engine):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, ids = office_server
    floor = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [
        dict(p, kind="rabbit", stage=7) for p in floor(conn) if p["id"] in ids])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: dict.fromkeys(ids, setting))
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        ctx.clock.install(time="2026-12-07T08:00:00")
        ctx.clock.pause_at("2026-12-07T08:01:00")
        errors = []
        for setting, spot, motions, detail in (
            ("leave", "beach", ["idle-shore", "idle-rest", "idle-breeze"], ".of-wind"),
            ("wfh", "cafe", ["idle-sip", "idle-read", "idle-window"], ".cafe-cup"),
            ("field", "site", ["idle-inspect", "idle-write", "idle-wipe"], ".of-sprout"),
            ("onsite", "desks", ["stretch", "idle-notes", "idle-glance"], ".of-book"),
        ):
            page = ctx.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin + "/office")
            enter_home_scene(page)
            page.mouse.move(1, 1)
            # Park both companions without a chair or an automatic destination.
            page.evaluate("""([ids,spot]) => {
                window.park = (id,x,y=60) => receive({type:'move', id, spot, point:{x,y}});
                park(ids[0],40,spot==='beach' ? 33 : 60);
                park(ids[1],55);
            }""", [ids, spot])
            idle = page.locator('[data-motion^="idle-"],[data-motion="stretch"],[data-motion="pastime"]')
            page.clock.fast_forward(7200)
            assert idle.count() == 0
            page.emulate_media(reduced_motion="no-preference")
            seen = []
            # CSS runs on the renderer's clock. Finish each animation before
            # advancing the routine clock to the next eligible turn.
            for _ in range(5):
                page.clock.fast_forward(12600)
                assert idle.count() == 1, (setting, seen, errors)
                motion = idle.get_attribute("data-motion")
                if motion != "pastime":
                    assert motion == motions[len(seen)]
                    seen.append(idle.get_attribute("data-id"))
                    if motion == "idle-shore":
                        expect(idle.locator(".rabbit-head")).to_have_css("animation-name", "of-horizon")
                        idle.evaluate("""el => el.getAnimations({subtree:true}).forEach(a => {
                            a.pause(); a.currentTime = 1400;
                        })""")
                        expect(idle.locator(".rabbit-back")).to_have_css("opacity", "1")
                        expect(idle.locator(".av-face-front")).to_have_css("opacity", "0")
                    if motion in ("idle-breeze", "idle-sip", "idle-inspect", "idle-notes"):
                        expect(idle.locator(detail)).to_be_visible()
                    if len(seen) == 3:
                        break
                idle.locator(".of-seat").evaluate("seat => seat.getAnimations().forEach(a => a.finish())")
                expect(idle).to_have_count(0)
                if setting != "onsite":
                    page.clock.fast_forward(1200)
                    assert idle.count() == 0
            assert len(seen) == 3 and seen[0] != seen[1] and seen[0] == seen[2]
            if setting == "leave":
                page.evaluate("id => park(Number(id),65)", seen[-1])
            elif setting == "field":
                page.evaluate("id => receive({type:'say',from:Number(id),text:'Hello'})", seen[-1])
            elif setting == "wfh":
                page.locator("#of-list").evaluate("button => button.click()")
            else:
                page.emulate_media(reduced_motion="reduce")
            expect(idle).to_have_count(0)
            page.close()
        assert not errors
        browser.close()


def test_character_motion(office_server, monkeypatch):
    check_character_motion(office_server, monkeypatch, "chromium")


def check_character_motion(office_server, monkeypatch, engine):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, (ana, ben) = office_server
    roster = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [p for p in roster(conn) if p["id"] in (ana, ben)])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES)
        page = ctx.new_page()
        page.goto(origin + "/office")
        open_room_tools(page)
        actor = page.locator(f'.of-mate[data-id="{ana}"]')
        buddy = page.locator(f'.of-mate[data-id="{ben}"]')
        page.evaluate("""([a,b]) => {
            window.beats = [];
            document.addEventListener('animationstart', e => {
                if (e.target.classList.contains('of-seat')) beats.push(e.animationName);
            });
            // A previous idle routine can leave Ana facing either direction.
            // Start facing right so walking left to the desk requires a turn.
            receive({type:'move',id:a,spot:'pantry',point:{x:86,y:80},item:'dispenser'});
            move(a,45,60); move(b,52.5,60);
            window.greet = kind => receive({type:'poke',from:a,to:b,kind});
            greet('wave');
        }""", [ana, ben])
        expect(buddy.locator(".of-bubble")).to_contain_text("👋")
        assert page.locator("[data-motion]").count() == 0
        page.emulate_media(reduced_motion="no-preference")
        page.wait_for_function("beats.includes('of-stretch')", timeout=12000)
        assert page.locator('[data-motion="stretch"]').count() <= 1

        expect(actor).not_to_have_class(re.compile(r"\bleft\b"))
        page.evaluate("a => move(a,35.2,61,'computer')", ana)
        expect(actor).to_have_attribute("data-using", "computer", timeout=10000)
        page.wait_for_function("beats.includes('of-turn') && beats.includes('of-sit')")
        for kind in ("wave", "poke"):
            page.evaluate("kind => greet(kind)", kind)
            page.wait_for_function("kind => beats.includes('of-' + kind)", arg=kind)
            expect(actor).to_have_attribute("data-using", "computer")

        page.evaluate("a => move(a,45,60)", ana)
        page.wait_for_function("beats.includes('of-rise') && beats.includes('of-stop')")
        page.evaluate("greet('high5')")
        page.wait_for_function("beats.filter(n => n === 'of-high5').length === 2")
        left = actor.locator(".of-name").bounding_box()
        right = buddy.locator(".of-name").bounding_box()
        assert left["x"] + left["width"] <= right["x"]
        assert buddy.locator(".of-gesture,.of-bubble").count() == 1
        # Redirect before the scheduled walk home. The new trip must win.
        page.evaluate("a => move(a,44,60)", ana)
        page.wait_for_function("el => el.style.getPropertyValue('--x') === '44%'", arg=actor.element_handle())
        expect(buddy).not_to_have_attribute("data-greeting", "right")
        # Wait through the 1.1–1.8 second return window and its first step.
        page.wait_for_timeout(2000)
        expect(actor).not_to_have_class(re.compile("of-walking"))
        assert actor.evaluate("el => el.style.getPropertyValue('--x')") == "44%"
        browser.close()


def test_redirect_one_walker_while_another_continues(office_server, monkeypatch):
    check_walker_redirect(office_server, monkeypatch, "chromium")


def check_walker_redirect(office_server, monkeypatch, engine):
    from playwright.sync_api import sync_playwright
    import storage as st

    origin, cookies, (ana, ben) = office_server
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES)
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T08:14:00")
        page.goto(origin + "/office")
        open_room_tools(page)
        page.evaluate("([a,b]) => { move(a,45,60); move(b,53,60); }", [ana, ben])
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("([a,b]) => { move(a,45,20); move(b,53,20); }", [ana, ben])
        page.clock.run_for(900)
        walkers = page.locator(f'.of-walking:is([data-id="{ana}"],[data-id="{ben}"])')
        assert walkers.count() == 2
        # The moving button and its tap target must stay on the same painted
        # point as its feet, including when CSS uses a map-relative translation.
        assert walkers.evaluate_all("""els => els.every(el => {
            const map = el.closest('.of-map').getBoundingClientRect();
            const r = el.getBoundingClientRect();
            const x = parseFloat(el.style.getPropertyValue('--x')) / 100;
            const y = parseFloat(el.style.getPropertyValue('--y')) / 100;
            return Math.abs(r.left + r.width * .5 - map.left - map.width * x) < 1 &&
                Math.abs(r.top + r.height * .88 - map.top - map.height * y) < 1;
        })""")
        page.evaluate("a => move(a,45,48)", ana)
        page.clock.run_for(12000)
        assert walkers.count() == 0
        for uid, goal in ((ana, 48), (ben, 20)):
            actor = page.locator(f'.of-mate[data-id="{uid}"]')
            assert actor.evaluate("el => parseFloat(el.style.getPropertyValue('--y'))") == goal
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
        open_room_tools(page)
        actor = page.locator(f'.of-mate[data-id="{ana}"]')
        expect(actor).to_have_attribute("data-state", "here")
        page.clock.run_for(35000)
        expect(actor).to_have_attribute("data-activity", "Lunch")
        expect(page.locator(f'[data-spot="pantry"] .of-mate[data-id="{ana}"]')).to_have_count(1)
        page.clock.run_for(20000)
        page.clock.set_system_time("2026-12-07T13:30:00")
        page.clock.run_for(30000)
        expect(actor).to_have_attribute("data-activity", "Desk time")
        expect(actor).to_have_attribute("data-using", re.compile("^computer"))
        actor.click()
        page.locator('#of-card [data-go="lounge"]').click()
        expect(page.locator(f'[data-spot="lounge"] .of-mate[data-id="{ana}"]')).to_have_count(1)
        page.mouse.move(0, 0)
        page.clock.run_for(60000)
        expect(page.locator(f'[data-spot="lounge"] .of-mate[data-id="{ana}"]')).to_have_count(1)
        page.emulate_media(reduced_motion="reduce")
        page.clock.run_for(6000)
        expect(page.locator(f'[data-spot="lounge"] .of-mate[data-id="{ana}"]')).to_have_count(1)
        page.emulate_media(reduced_motion="no-preference")
        page.clock.set_system_time("2026-12-08T12:20:00")
        page.clock.run_for(30000)
        expect(actor).to_have_attribute("data-activity", "Lunch")
        # Visual routines preserve the actual presence state.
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
        overview = page.get_by_role("dialog", name="Neighborhood map")
        expect(overview).to_be_visible()
        assert overview.evaluate("el => el.clientWidth === innerWidth && el.clientHeight === innerHeight")
        assert page.evaluate("getComputedStyle(document.documentElement).overflow === 'hidden'")
        actor = page.locator(f'.of-mate[data-id="{ben}"]')
        expect(actor).to_have_attribute("data-state", "here")
        page.locator(f'#of-destinations [data-scene="{scene}"]').tap()
        viewer = page.locator("#of-viewer")
        floor = viewer.locator(f".of-scene-{scene} .of-map")
        camera = viewer.locator(f".of-scene-{scene} .of-camera")

        expect(viewer.locator("#of-places-open")).to_be_visible(visible=scene == "office")
        expect(viewer.locator("#of-me")).to_be_visible(visible=scene == "office")

        def check_view(mode):
            page.wait_for_function("""([map, mode]) => {
                const frame = map.closest(".beach-frame") || map;
                const c = frame.parentElement.getBoundingClientRect();
                const r = frame.getBoundingClientRect();
                const ratio = frame === map ? 4/3 : 1/(.75 + 1/2.1);
                const landscapeBeach = frame !== map && c.width > c.height && c.height <= 500;
                const expected = landscapeBeach && mode === "min" ? Math.min(c.width, c.height / .75) :
                    Math[mode](c.width, c.height*ratio);
                const controls = document.querySelectorAll('.of-controls button:not([hidden])');
                const covers = r.left <= c.left+1 && r.top <= c.top+1
                    && r.right >= c.right-1 && r.bottom >= c.bottom-1;
                const top = landscapeBeach ? map.getBoundingClientRect().top : r.top;
                const fits = r.left >= c.left-1 && top >= c.top-1
                    && r.right <= c.right+1 && r.bottom <= c.bottom+1;
                return (mode === "max" ? covers : fits) && Math.abs(r.width - expected) < 1
                    && Math.abs(c.bottom - innerHeight) < 1 && c.top > 0 && Math.abs(c.width - innerWidth) < 1
                    && [...controls].every(button => {
                        const b = button.getBoundingClientRect();
                        return b.top >= 0 && b.bottom <= c.top && b.left >= 0 && b.right <= innerWidth;
                    });
            }""", arg=[floor.element_handle(), mode])

        for width, height in [(390, 844), (844, 390), (1280, 800), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            expect(page.locator("#of-exit")).to_be_in_viewport()
            check_view("max")
            viewer.get_by_role("button", name="Fit floor").tap()
            check_view("min")
            viewer.get_by_role("button", name="Fill screen").tap()
            check_view("max")
        viewer.get_by_role("button", name="Fit floor").tap()
        fit = floor.bounding_box()
        viewer.get_by_role("button", name="Zoom in").tap()
        viewer.get_by_role("button", name="Zoom out").tap()
        check_view("min")
        viewer.get_by_role("button", name="Zoom in").tap()
        box = floor.bounding_box()
        assert box["width"] > fit["width"] * 1.4
        x, y = .51, .74 if scene == "office" else .66
        # Ben strolls in the field and on the beach. A tap that lands on him opens his card
        # instead of choosing a destination, so if he stands on the point, send him
        # elsewhere first: a chosen destination also ends his strolling for a while.
        clear = """async (map, [actor, x, y]) => {
            const frame = () => new Promise(r => requestAnimationFrame(r));
            let last = '', still = 0;
            for (let i = 0; i < 600 && still < 5; i++) {
                await frame();
                const a = actor.getBoundingClientRect(), key = [a.left, a.top].join();
                still = key === last ? still + 1 : 0;
                last = key;
            }
            const r = map.getBoundingClientRect();
            return document.elementFromPoint(r.left + r.width*x, r.top + r.height*y) === map;
        }"""
        if not floor.evaluate(clear, [actor.element_handle(), x, y]):
            aside_x, aside_y = {"office": (.35, .74), "field": (.35, .66), "leave": (.59, .66)}[scene]
            page.touchscreen.tap(box["x"] + box["width"] * aside_x, box["y"] + box["height"] * aside_y)
            page.wait_for_function(f"([map, actor]) => ({clear})(map, [actor, {x}, {y}])",
                                   arg=[floor.element_handle(), actor.element_handle()], polling=500, timeout=20000)
        box = floor.bounding_box()
        page.touchscreen.tap(box["x"] + box["width"] * x, box["y"] + box["height"] * y)
        marker = floor.locator(".of-destination")
        expect(marker).to_be_visible()
        assert marker.evaluate("el => getComputedStyle(el, '::before').animationName") == "none"
        page.wait_for_function("""([el, x, y]) => Math.abs(parseFloat(el.style.getPropertyValue('--x'))-x)<0.5
            && Math.abs(parseFloat(el.style.getPropertyValue('--y'))-y)<0.5""", arg=[actor.element_handle(), x*100, y*100])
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
        expect(page.locator(f'#of-destinations [data-scene="{scene}"]')).to_be_focused()
        page.keyboard.press("Enter")
        expect(viewer).to_be_visible()
        page.keyboard.press("Escape")
        expect(viewer).to_be_hidden()
        page.reload()
        expect(actor).to_have_attribute("data-state", "here")
        page.wait_for_function("""([el, x, y]) => Math.abs(parseFloat(el.style.getPropertyValue('--x'))-x)<0.5
            && Math.abs(parseFloat(el.style.getPropertyValue('--y'))-y)<0.5""", arg=[actor.element_handle(), x*100, y*100])
        browser.close()


@pytest.mark.parametrize(('newyear', 'phone'), [(False, True), (True, True), (False, False)])
def test_field_water_and_striped_chair(office_server, monkeypatch, admin, newyear, phone, tmp_path):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    if newyear:
        from tests.test_appearance import submit
        assert submit(admin, 'publish', theme='newyear', outfit='default', artwork_present='1',
                      artwork='1', effects='1').status_code == 303
    origin, cookies, (_, uid) = office_server
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {uid: "field"})
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        device = pw.devices["Pixel 7"] if phone else {"viewport": {"width": 1280, "height": 900}, "has_touch": True}
        context = browser.new_context(**device, reduced_motion="reduce" if phone else "no-preference")
        context.add_cookies([cookies[1]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.get_by_role("button", name="Fit floor").tap()
        field = page.locator("#of-scene-field")
        water = field.locator(".field-water")
        expect(water).to_be_visible()
        actor = field.locator(".of-mate.me")
        expect(actor).to_have_attribute("data-state", "here")
        field.get_by_role("button", name="Sit in the striped field chair").tap()
        expect(actor).to_have_attribute("data-using", "chair", timeout=30000)
        for bed in field.locator(".field-bed").all():
            bed.tap()
            expect(actor).to_have_attribute("data-using", bed.get_attribute("data-field-action"), timeout=30000)
            expect(actor.locator(".field-pour-stream")).to_be_visible()
            expect(actor).to_have_class(re.compile(r"\bleft\b"))
            expect(bed.locator(".field-seedlings")).to_have_css("opacity", "1")
            if bed.get_attribute("data-field-action") == "water-path":
                field.locator(".of-map").screenshot(path=tmp_path / "watering.png")
            expect(bed).to_have_class(re.compile("watered"))
            expect(page.locator("#of-viewer-status")).to_have_text("Seedlings watered.")
        expect(field.locator(".watered .field-seedlings")).to_have_count(2)
        field.get_by_role("button", name="Ride the jeep").tap()
        expect(actor).to_have_attribute("data-using", "jeep", timeout=30000)
        assert actor.locator(".of-seat").bounding_box()["width"] == pytest.approx(actor.bounding_box()["width"], abs=1)
        box = field.locator(".of-map").bounding_box()
        page.wait_for_timeout(300)
        page.touchscreen.tap(box["x"] + box["width"] * .51, box["y"] + box["height"] * .66)
        if not phone:
            expect(actor.locator(".field-road-dust")).to_be_visible()
            expect(actor.locator(".field-wheel-spokes").first).to_have_css("animation-name", "field-wheel-turn")
        page.wait_for_function("el => parseFloat(el.style.getPropertyValue('--y')) > 60", arg=actor.element_handle())
        expect(actor.locator(".field-road-dust")).to_be_hidden()
        expect(actor).to_have_attribute("data-using", "jeep", timeout=30000)
        field.locator(".of-map").screenshot(path=tmp_path / "jeep-ride.png")
        field.get_by_role("button", name="Park and get out").tap()
        expect(actor).not_to_have_attribute("data-item", "jeep", timeout=30000)
        field.get_by_role("button", name="Enter the field house").tap()
        expect(actor).to_have_attribute("data-using", "hut", timeout=30000)
        expect(field.locator(".field-interior")).to_be_visible()
        bench = field.get_by_role("button", name="Sit by the window")
        bench.tap()
        expect(field.get_by_role("button", name="Stand up")).to_have_attribute("aria-pressed", "true")
        expect(actor).to_have_attribute("data-hut-place", "bench")
        field.locator(".of-map").screenshot(path=tmp_path / "inside-field-house.png")
        field.get_by_role("button", name="Stand up").tap()
        expect(bench).to_have_attribute("aria-pressed", "false")
        expect(actor).to_have_attribute("data-hut-place", "floor")
        field.get_by_role("button", name="Leave the house").tap()
        expect(field.locator(".field-interior")).to_be_hidden()
        page.emulate_media(reduced_motion="reduce")
        assert water.evaluate("el => !el.getAnimations({subtree:true}).length")
        page.emulate_media(reduced_motion="no-preference")
        current = water.locator(".field-current path").first
        initial = current.evaluate("el => getComputedStyle(el).strokeDashoffset")
        page.wait_for_function("([el,initial]) => getComputedStyle(el).strokeDashoffset !== initial",
                               arg=[current.element_handle(), initial])
        if newyear:
            terrain = field.locator('.of-map')
            art = '/static/img/seasonal/harvest-evening-field.webp'
            assert art in terrain.evaluate('el => getComputedStyle(el).backgroundImage')
            page.evaluate('async url => {const img = new Image(); img.src=url; await img.decode()}', art)
            expect(water.locator('.field-flow-texture')).to_be_hidden()
            firefly = field.locator('.field-firefly').first
            expect(firefly).to_have_css('animation-name', 'field-firefly-drift')
            terrain.screenshot(path=tmp_path / 'harvest-evening-field.png')
            page.emulate_media(reduced_motion='reduce')
            expect(firefly).to_have_css('animation-name', 'none')
            page.emulate_media(reduced_motion='no-preference')
            page.evaluate("document.documentElement.dataset.seasonEffects='0'")
            expect(firefly).to_have_css('animation-name', 'none')
            page.evaluate("document.documentElement.dataset.seasonArtwork='0'")
            assert 'map-field.webp' in terrain.evaluate('el => getComputedStyle(el).backgroundImage')
        browser.close()


def test_four_floor_spacing(office_server, monkeypatch, tmp_path):
    check_four_floor_spacing(office_server, monkeypatch, tmp_path, "chromium")


def check_four_floor_spacing(office_server, monkeypatch, tmp_path, engine):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (ana, _) = office_server
    floor = of.floor
    ids = [ana, *range(100, 134)]

    def roster(conn):
        base = next(p for p in floor(conn) if p["id"] == ana)
        return [dict(base, id=i, name="Ana" if i == ana else f"Guest {i}", stage=7,
                     kind=("rabbit", "cat", "owl", "bird", "dog")[j % 5])
                for j, i in enumerate(ids[:count])]

    monkeypatch.setattr(of, "floor", roster)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: dict.fromkeys(ids, setting))
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        # Start Fill well above the 40rem boundary, including WebKit rounding.
        ctx = browser.new_context(viewport={"width": 390, "height": 900}, reduced_motion="reduce",
                                  timezone_id="Asia/Manila")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        ctx.clock.install(time="2026-12-07T04:00:00Z")
        ctx.clock.pause_at("2026-12-07T04:01:00Z")
        for setting, scene in (("onsite", "office"), ("leave", "leave"), ("wfh", "cafe"), ("field", "field")):
            for count in (4, 8, 25, 35):
                page = ctx.new_page()
                if count == 35:
                    page.add_init_script("let seed=123456; Math.random=()=>((seed=seed*16807%2147483647)/2147483647)")
                page.goto(origin + "/office")
                enter_home_scene(page)
                room = page.locator("#of-scene-" + scene)
                page.mouse.move(1, 1)
                expect(room.locator(".of-mate")).to_have_count(count)
                expect(room.locator(".of-name:visible")).to_have_count(count if count <= 8 else 1)
                page.locator('[data-scale="fit"]').click()
                page.mouse.move(1, 1)
                if scene == "office" and count == 35:
                    # At 320px a small change in font metrics can put the meeting
                    # sign over a walker. Exercise its full allowed width.
                    page.add_style_tag(content=".of-meeting-now { width:12% }")
                for width in (390, 320):
                    page.set_viewport_size({"width": width, "height": 844})
                    expect(room.locator(".of-map")).to_have_css("width", f"{width}px")
                    expect(room.locator(".of-name:visible")).to_have_count(1)
                    expect(room.locator(".me .of-name")).to_be_visible()
                    metrics = room.evaluate("""room => {
                        const rect = el => el.getBoundingClientRect();
                        const buttons = [...room.querySelectorAll('.of-mate,.of-item,.field-bed,.field-landmark,.of-meeting-now')];
                        const blocked = buttons.filter(el => {
                            const r = rect(el.querySelector('.of-seat') || el);
                            return !el.contains(document.elementFromPoint(r.left+r.width/2, r.top+r.height/2));
                        }).map(el => el.dataset.item || el.dataset.fieldAction || el.dataset.id || el.className);
                        const mates = [...room.querySelectorAll('.of-mate')];
                        const office = room.dataset.scene === "office";
                        const target = office ? Math.max(32,rect(room.querySelector('.of-map')).width*.086)
                            : mates.length > 12 ? 32 : 43.2;
                        const art = mates.map(el => rect(el.querySelector('.of-seat')));
                        const errors = mates.map((el,i) => {
                            const b = rect(el), a = art[i];
                            return Math.max(Math.abs(b.width-target), Math.abs(b.height-target*7/6),
                                Math.abs(a.width-(mates.length >= 25 ? Math.max(26,target*.76) : Math.max(29,target*.8))),
                                Math.abs(a.top+.88*a.height-b.top-.88*b.height));
                        });
                        const toolbar = rect(document.querySelector('.of-controls'));
                        const controls = [...document.querySelectorAll('.of-controls button:not([hidden])')].map(rect);
                        const pairs = art.reduce((n,a,i) => n + art.slice(i+1).filter(b =>
                            a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom).length,0);
                        return {blocked, pairs, error:Math.max(...errors), top:toolbar.bottom,
                            rows:new Set(controls.map(b => b.top)).size,
                            fits:controls.every(b => b.left >= 0 && b.right <= innerWidth && b.bottom <= toolbar.bottom),
                            mapTop:rect(room.querySelector('.of-map')).top};
                    }""")
                    assert not metrics["blocked"], (scene, count, width, metrics)
                    if count >= 25:
                        # Count all intersecting art boxes, including transparent margins.
                        limit = {25: {320: 15, 390: 4}, 35: {320: 45, 390: 16}}
                        assert metrics["pairs"] <= limit[count][width], (scene, count, width, metrics)
                    assert metrics["error"] < 1, metrics
                    assert metrics["rows"] == 1 and metrics["fits"], (scene, width, metrics)
                    assert metrics["top"] <= metrics["mapTop"], metrics
                    if count == 35:
                        page.screenshot(path=tmp_path / f"{scene}-{width}.png")
                if count == 35 and engine == "chromium":
                    # Follow a minute of automatic handoffs. Two people may
                    # pass one another, but must not settle on the same spot.
                    page.emulate_media(reduced_motion="no-preference")
                    room.evaluate("""room => {
                        const mates = [...room.querySelectorAll('.of-mate')];
                        window.stacked = [];
                        window.walkers = new Set();
                        window.activeSamples = 0;
                        setInterval(() => {
                            const seen = new Set();
                            let moving = 0;
                            for (const el of mates) {
                                if (el.classList.contains('of-walking')) {
                                    window.walkers.add(el);
                                    moving++;
                                    continue;
                                }
                                const spot = ['--x','--y'].map(k => el.style.getPropertyValue(k)).join(',');
                                if (seen.has(spot)) window.stacked.push(spot);
                                seen.add(spot);
                            }
                            if (moving) window.activeSamples++;
                        },400);
                    }""")
                    for _ in range(150):
                        page.clock.fast_forward(400)
                    walkers, active = page.evaluate("[window.walkers.size, window.activeSamples]")
                    assert walkers, scene
                    if scene == "leave":
                        # In this seeded minute, the beach should have motion for
                        # at least half the samples, shared across the group.
                        assert walkers >= 20 and active >= 75, (walkers, active)
                    assert not page.evaluate("window.stacked"), scene
                    page.emulate_media(reduced_motion="reduce")
                guest = room.locator(".of-mate:not(.me)").first
                guest.hover()
                expect(guest.locator(".of-name")).to_be_visible()
                page.locator("#of-tools").click()
                page.locator("#of-list").click()
                expect(room.locator(".of-name:visible")).to_have_count(count)
                page.close()
        browser.close()


def test_empty_cafe_counter_serves_visitors(office_server):
    from playwright.sync_api import expect, sync_playwright

    origin, cookies, _ = office_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, timezone_id="UTC")
        context.add_cookies([cookies[0]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.clock.set_fixed_time("2026-10-20T07:00:00Z")
        page.goto(origin + "/office")
        page.get_by_role("button", name=re.compile("^Café ·")).tap()
        cafe = page.locator("#of-scene-cafe")
        expect(cafe.locator(".of-scene-empty")).to_be_visible()
        expect(page.locator("#of-room")).to_have_attribute("data-time", "morning")
        expect(cafe.locator(".cafe-light")).to_have_css("background-image", re.compile("repeating-linear-gradient"))
        for action, result in [("Get coffee", "Your coffee is ready."), ("Take a pastry", "You picked a croissant from the case.")]:
            cafe.get_by_role("button", name=action).tap()
            if action == "Take a pastry":
                page.get_by_role("button", name="Butter croissant").tap()
            expect(page.locator("#of-viewer-status")).to_have_text(result)
        page.clock.set_fixed_time("2026-10-20T17:00:00Z")
        page.reload()
        expect(page.locator("#of-room")).to_have_attribute("data-time", "evening")
        expect(cafe.locator(".cafe-light")).to_have_css("background-image", re.compile("radial-gradient"))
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
            open_room_tools(page)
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
        for season, layer in [("christmas", "winter"), ("newyear", "newyear")]:
            a.evaluate("season => Object.assign(document.documentElement.dataset, {season, seasonArtwork:'1'})", season)
            expect(decor.locator(f".{layer}-decor")).to_be_visible()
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
        actor = b.locator(f'.of-mate[data-id="{ana}"]')
        expect(b.locator('.of-scene-cafe [data-item="computer-middle"] > .of-live-screen')).to_be_visible()
        assert actor.locator(".of-seat").bounding_box()["width"] == pytest.approx(actor.bounding_box()["width"], abs=1)
        a.get_by_role("button", name="Take a pastry").tap()
        a.get_by_role("button", name="Blueberry muffin").tap()
        expect(actor).to_have_attribute("data-using", "muffin")
        expect(actor.locator(".cafe-plate")).to_be_visible()
        expect(b.locator('.of-scene-cafe [data-item="computer-middle"] > .of-live-screen')).to_be_hidden()
        time.sleep(.3)  # Separate consecutive moves by the server cooldown.
        a.get_by_role("button", name="Get coffee").tap()
        expect(b.locator(f'.of-mate[data-id="{ana}"]')).to_have_attribute("data-using", "coffee")
        expect(b.locator(".cafe-brew")).to_be_visible()
        time.sleep(.3)
        a.locator('#of-scene-cafe button[data-item="chair"]').tap()
        expect(actor).to_have_attribute("data-using", "chair")
        expect(actor.locator(".cafe-cup")).to_be_visible()
        expect(actor).to_have_attribute("data-pastry", "muffin")
        b.reload()
        open_room_tools(b)
        expect(actor).to_have_attribute("data-pastry", "muffin")
        expect(actor.locator(".cafe-cup")).to_be_visible()
        # Follow a real move in the phone viewer from the side chair to the booth.
        a.get_by_role("button", name="Follow companion").tap()
        camera = a.locator("#of-scene-cafe .of-camera")
        expect(a.locator("#of-viewer")).to_be_visible()
        before = camera.evaluate("e => e.scrollLeft")
        b.locator("#of-scene-cafe").get_by_role("button", name="Sit at the shared booth").tap()
        expect(a.get_by_role("button", name="Join booth")).to_be_visible()
        # The booth is offscreen at this zoom. A keyboard activation leaves
        # the viewport at its original position until the movement event.
        a.get_by_role("button", name="Join booth").evaluate("button => button.focus({preventScroll:true})")
        a.keyboard.press("Enter")
        expect(actor).to_have_attribute("data-using", "booth-inner")
        assert camera.evaluate("e => e.scrollLeft") < before - 50
        expect(a.get_by_role("button", name="Stop following")).to_have_attribute("aria-pressed", "true")
        a.get_by_role("button", name="Fit floor").tap()
        expect(a.get_by_role("button", name="Follow companion")).to_have_attribute("aria-pressed", "false")
        a.locator("#of-tools").tap()
        own = a.locator(f'.of-mate[data-id="{ana}"]')
        for action, attribute, state in [("Eat pastry", "data-pastry", "plate"), ("Sip coffee", "data-empty-cup", "")]:
            own.tap()
            a.get_by_role("button", name=action).tap()
            expect(actor).to_have_attribute(attribute, state)
        reconnect = b.context.new_page()
        reconnect.goto(origin + "/office")
        synced = reconnect.locator(f'.of-mate[data-id="{ana}"]')
        expect(synced).to_have_attribute("data-pastry", "plate")
        expect(synced).to_have_attribute("data-empty-cup", "")
        reconnect.close()
        expect(b.get_by_role("button", name="Talk to the office", exact=True)).to_be_visible()
        b.get_by_role("button", name="Talk to the office", exact=True).tap()
        expect(b.locator("#of-text")).to_be_focused()
        b.locator("#of-text").fill("Coffee break!")
        b.locator("#of-text").press("Enter")
        expect(a.locator(f'.of-mate[data-id="{ben}"] .of-bubble')).to_have_text("Coffee break!")
        if os.getenv("CSS_CAFE_SHOT"):
            a.locator("#of-scene-cafe .of-map").screenshot(path=os.environ["CSS_CAFE_SHOT"])
        browser.close()


def test_office_machine_visits(office_server, monkeypatch):
    check_office_machine_visits(office_server, monkeypatch, "chromium")


@contextmanager
def office_furniture_page(office_server, monkeypatch, engine):
    from playwright.sync_api import sync_playwright
    import storage as st

    origin, cookies, ids = office_server
    floor = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [
        dict(p, kind="cat", stage=5)
        for p in floor(conn) if p["id"] in ids
    ])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.clock.install(time="2026-12-07T08:00:00")
        page.clock.pause_at("2026-12-07T11:00:00")
        page.goto(origin + "/office")
        enter_home_scene(page)
        yield page, ids
        assert not errors
        browser.close()


def check_office_machine_visits(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, ids):
        page.evaluate("""([a,b]) => {
            move(a,24.8,61,'computer-west');
            move(b,72.9,61,'computer-window');
        }""", ids)
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("([a,b]) => {move(a,17,52,'printer'); receive({type:'move',id:b,spot:'pantry',point:{x:86,y:80},item:'dispenser'})}", ids)
        chairs = page.locator(".of-roller[data-rolling]")
        expect(chairs).to_have_count(2)
        assert chairs.first.evaluate("el => getComputedStyle(el,'::after').animationName") == "of-roll-chair"

        page.emulate_media(reduced_motion="reduce")
        page.clock.run_for(100)
        expect(page.locator(".of-roller:visible")).to_have_count(0)
        expect(chairs).to_have_count(0)
        expect(page.locator(".of-item[data-service=busy]")).to_have_count(2)
        output = page.locator(".of-machine .of-output")
        level = page.locator(".of-machine .of-level")
        expect(output).to_be_visible()
        expect(level).to_be_visible()
        expect(output).to_have_css("animation-name", "none")
        page.emulate_media(reduced_motion="no-preference")
        expect(output).to_have_css("animation-name", "of-feed-page")
        expect(level).to_have_css("animation-name", "of-fill-glass")
        page.clock.run_for(3600)
        expect(page.locator(".of-item[data-service=ready]")).to_have_count(2)
        paper = page.locator('[data-carrying="paper"] .of-pantry-prop')
        water = page.locator('[data-carrying="water"] .of-pantry-prop')
        expect(paper).to_be_visible()
        expect(page.locator('[data-moment="page"] .garden-moment')).to_be_visible()
        expect(page.locator('[data-moment="drop"] .garden-moment')).to_be_visible()
        expect(water).to_have_css("animation-name", "of-lift-glass")
        page.clock.run_for(4500)
        expect(water).to_have_count(0)
        expect(page.locator("[data-moment]")).to_have_count(0)
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("""([a,b]) => {
            move(a,24.8,61,'computer-west');
            receive({type:'release',id:b,spot:'pantry',point:{x:91,y:83}});
        }""", ids)
        expect(page.locator("[data-service]")).to_have_count(0)
        expect(paper).to_be_visible()
        page.clock.run_for(8700)
        expect(paper).to_have_count(0)

        # After the manual hold expires, nearby machines can be used locally.
        page.evaluate("""([a,b]) => {
            move(a,16,57); move(b,84,57);
            Math.random = () => .72;
        }""", ids)
        page.clock.set_system_time("2026-12-07T11:12:00")
        page.clock.run_for(1200)
        expect(page.locator('[data-ambient="printer"]')).to_have_count(1)
        expect(page.locator('[data-ambient="dispenser"]')).to_have_count(1)
        expect(chairs).to_have_count(0)
        # A manual move interrupts the water break while the other errand finishes.
        page.evaluate("b => move(b,72.9,61,'computer-window')", ids[1])
        page.clock.run_for(7800)
        expect(page.locator('[data-ambient^="computer"][data-carrying="paper"]')).to_have_count(1)
        expect(page.locator('.of-mate[data-item="computer-window"]')).to_have_count(1)
        expect(page.locator("[data-service]")).to_have_count(0)


def test_office_places(office_server, monkeypatch):
    check_office_places(office_server, monkeypatch, "chromium")


def check_office_places(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, ids):
        opened = page.locator("#of-places-open")
        guide = page.locator("#of-places")
        follow = guide.locator("[data-follow]")
        plan = guide.locator("#of-plan")
        frame = guide.locator("#of-frame")
        pin = guide.locator("#of-pin")
        camera = page.locator("#of-scene-office .of-camera")
        own = camera.locator(".of-mate.me")
        requests = []
        page.on("request", lambda req: requests.append(req.url) if req.url.endswith("/office/move") else None)
        page.evaluate("id => move(id,24.8,61,'computer-west')", ids[0])
        opened.click()
        expect(guide).to_be_visible()
        expect(guide.locator("[data-view-x]")).to_have_count(9)
        expect(pin).to_be_visible()
        assert abs(pin.evaluate("el => parseFloat(el.style.left)") - 24.8) < .1
        assert frame.bounding_box()["width"] < plan.bounding_box()["width"]
        guide.get_by_role("button", name="TV", exact=True).click()
        expect(guide).to_be_hidden()
        expect(camera.locator('button[data-item="tv"]')).to_be_in_viewport()
        expect(own).to_have_attribute("data-using", "computer-west")
        opened.click()
        assert frame.bounding_box()["x"] > pin.bounding_box()["x"]
        plan.click(position={"x": 20, "y": plan.bounding_box()["height"] * .74})
        expect(camera.locator('button[data-item="bookshelf"]')).to_be_in_viewport()
        opened.click()
        follow.click()
        expect(own).to_be_in_viewport()
        start = camera.evaluate("el => el.scrollLeft")
        opened.click()
        expect(follow).to_have_attribute("aria-pressed", "true")
        page.evaluate("id => move(id,72.9,61,'computer-window')", ids[0])
        assert abs(pin.evaluate("el => parseFloat(el.style.left)") - 72.9) < .1
        assert camera.evaluate("el => el.scrollLeft") > start + 100
        page.keyboard.press("Escape")
        expect(guide).to_be_hidden()
        expect(opened).to_be_visible()
        expect(own).to_be_in_viewport()

        # A manual drag relinquishes the camera without moving the companion.
        page.mouse.move(100, 405)
        page.mouse.down()
        page.mouse.move(183, 405, steps=5)
        page.mouse.up()
        opened.click()
        expect(follow).to_have_attribute("aria-pressed", "false")
        follow.click()
        page.locator('[data-scale="fit"]').click()
        opened.click()
        expect(follow).to_have_attribute("aria-pressed", "false")
        assert abs(frame.bounding_box()["width"] - plan.bounding_box()["width"]) < 1
        page.locator("#of-places-close").click()
        expect(own).to_have_attribute("data-using", "computer-window")
        # The guide belongs only to the Office scene.
        page.locator("#of-exit").click()
        page.locator('#of-destinations [data-scene="field"]').click()
        expect(opened).to_be_hidden()
        assert not requests


def test_office_pinch(office_server, monkeypatch):
    """Moving both fingers scales the picture without resizing every companion."""
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, "chromium") as (page, _):
        floor = page.locator("#of-scene-office .of-map")
        page.locator('[data-scale="fit"]').click()
        page.locator('[data-scale="fit"]').click()  # Start centered in Fill.
        touch = page.context.new_cdp_session(page)
        touch.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 2})

        def fingers(event, *xs):
            touch.send("Input.dispatchTouchEvent", {
                "type": event,
                "touchPoints": [{"x": x, "y": 420, "id": i} for i, x in enumerate(xs)],
            })

        # Chromium can deliver the touch move on the next display frame.
        def wait_for_width(width):
            page.wait_for_function("""width => Math.abs(
                document.querySelector('#of-scene-office .of-map').getBoundingClientRect().width - width
            ) < 1""", arg=width, timeout=5000)

        page.clock.resume()
        start = floor.bounding_box()
        width = floor.evaluate("el => el.offsetWidth")
        fingers("touchStart", 130, 250)
        fingers("touchMove", 115, 295)
        fingers("touchMove", 90, 330)
        wait_for_width(2 * start["width"])
        zoom = floor.bounding_box()
        assert floor.evaluate("el => el.offsetWidth") == width
        # The original midpoint at (190, 420) now sits at (210, 420).
        assert abs(zoom["x"] + (190 - start["x"]) * 2 - 210) < 1
        assert abs(zoom["y"] + (420 - start["y"]) * 2 - 420) < 1
        fingers("touchEnd")
        expect(floor).to_have_css("transform", "none")
        released = floor.bounding_box()
        for key in ("x", "y", "width"):
            assert abs(released[key] - zoom[key]) < 1

        # A cancelled pinch all the way out must leave a centered, usable floor.
        fingers("touchStart", 45, 345)
        fingers("touchMove", 185, 205)
        camera = page.locator("#of-scene-office .of-camera").bounding_box()
        wait_for_width(camera["width"])
        fingers("touchCancel")
        expect(floor).to_have_css("transform", "none")
        fitted = floor.bounding_box()
        assert abs(fitted["width"] - camera["width"]) < 1
        assert abs(fitted["y"] + fitted["height"]/2 - camera["y"] - camera["height"]/2) < 1
        page.locator('[data-scale="up"]').click()
        assert floor.bounding_box()["width"] > fitted["width"]


def test_office_camera_glide(office_server, monkeypatch):
    check_office_camera_glide(office_server, monkeypatch, "chromium")


def check_office_camera_glide(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, (ana, ben)):
        floor = page.locator("#of-scene-office .of-map")
        places = page.locator("#of-places-open")
        tv = page.locator("#of-places").get_by_role("button", name="TV", exact=True)
        me = page.locator("#of-me")
        page.evaluate("""([a,b]) => {
            move(a,24.8,61,'computer-west');
            move(b,72.9,61,'computer-window');
        }""", [ana, ben])
        me.click()
        places.click()
        tv.click()
        active = "el => el.getAnimations().some(a => a.id === 'of-camera-glide')"
        assert not floor.evaluate(active)
        page.get_by_role("button", name="Fit floor").click()
        page.emulate_media(reduced_motion="no-preference")
        places.click()
        # Pause the real map animation to inspect its trajectory independent of machine speed.
        start = floor.bounding_box()
        duration = tv.evaluate("""button => {
            button.click();
            const map = document.querySelector('#of-scene-office .of-map');
            const glide = map.getAnimations().find(a => a.id === 'of-camera-glide');
            glide.pause();
            glide.currentTime = 0;
            return glide.effect.getTiming().duration;
        }""")
        assert 0 < duration <= 320
        initial = floor.bounding_box()
        for key in ("x", "y", "width"):
            assert abs(initial[key] - start[key]) < 1
        floor.evaluate("el => el.getAnimations()[0].currentTime = 60")
        middle = floor.bounding_box()
        assert middle["x"] < start["x"] - 10
        # Interrupt a zoom from Fit floor while it still has space above and below.
        # The point under the finger must stay in place.
        page.mouse.move(200, 420)
        page.mouse.down()
        assert not floor.evaluate(active)
        stopped = floor.bounding_box()
        for key in ("x", "y", "width"):
            assert abs(stopped[key] - middle[key]) < 1.5
        page.mouse.move(240, 420, steps=4)
        page.mouse.up()
        assert floor.bounding_box()["x"] > stopped["x"] + 30

        # A new camera request supersedes the first and leaves no transform behind.
        places.click()
        assert tv.evaluate("""button => {
            const map = document.querySelector('#of-scene-office .of-map');
            button.click();
            const previous = map.getAnimations()[0];
            document.getElementById('of-me').click();
            return previous.playState === 'idle' && map.getAnimations().length === 1;
        }""")
        expect(floor).to_have_css("transform", "none")
        expect(floor.locator(".of-mate.me")).to_be_in_viewport()

        # Rotating during a glide must keep the chosen landmark in view.
        places.click()
        tv.evaluate("""button => {
            button.click();
            document.querySelector('#of-scene-office .of-map').getAnimations()[0].pause();
        }""")
        page.set_viewport_size({"width": 844, "height": 390})
        expect(floor).to_have_css("transform", "none")
        expect(floor.locator('button[data-item="tv"]')).to_be_in_viewport()
        page.locator(".of-light").evaluate("el => el.classList.add('of-quiet')")
        me.click()
        assert not floor.evaluate(active)
        places.click()
        tv.click()
        assert not floor.evaluate(active)
        expect(floor.locator('[data-item="tv"]').first).to_be_in_viewport()


def test_office_me(office_server, monkeypatch):
    check_office_me(office_server, monkeypatch, "chromium")


def check_office_me(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, (ana, ben)):
        me = page.locator("#of-me")
        opened = page.locator("#of-places-open")
        follow = page.locator("#of-places [data-follow]")
        floor = page.locator("#of-scene-office .of-map")
        own = floor.locator(".of-mate.me")
        posts = []
        page.on("request", lambda req: posts.append(req.url) if req.method == "POST" else None)
        page.evaluate("""([a,b]) => {
            move(a,24.8,61,'computer-west');
            move(b,72.9,61,'computer-window');
        }""", [ana, ben])
        opened.click()
        page.locator("#of-show-people").click()
        page.locator(".of-person", has_text="Ben").click()
        expect(me).to_have_attribute("data-direction", "left")
        expect(own).not_to_be_in_viewport()
        zoom = floor.bounding_box()["width"]
        me.press("Enter")
        expect(own).to_be_focused()
        expect(own).to_be_in_viewport()
        expect(own).to_have_attribute("data-using", "computer-west")
        expect(floor.locator(".of-located")).to_have_attribute("data-id", str(ana))
        assert me.get_attribute("data-direction") is None
        assert abs(floor.bounding_box()["width"] - zoom) < 1

        # The camera stays put while the companion crosses the floor.
        opened.click()
        expect(follow).to_have_attribute("aria-pressed", "false")
        page.locator("#of-places").get_by_role("button", name="Window").click()
        expect(me).to_have_attribute("data-direction", "left")
        page.evaluate("""id => receive({type:'move',id,spot:'pantry',
            point:{x:73,y:80},item:'coffee'})""", ana)
        expect(me).to_have_attribute("data-direction", "down right")
        me.click()
        expect(own).to_be_in_viewport()
        expect(own).to_have_attribute("data-using", "coffee")
        assert me.get_attribute("data-direction") is None

        # Wider lettering once pushed Map onto a second row only in Fit mode.
        toolbar = page.locator(".of-controls")
        toolbar.locator("button").evaluate_all("els => els.forEach(el => el.style.letterSpacing = '1px')")
        height = toolbar.bounding_box()["height"]
        for _ in range(3):
            page.locator('[data-scale="fit"]').click()
            assert toolbar.bounding_box()["height"] == height
            fit = floor.bounding_box()["width"]
            me.click()
            assert floor.bounding_box()["width"] > fit * 2
            expect(own).to_be_in_viewport()
        opened.click()
        follow.click()
        me.click()
        page.evaluate("id => move(id,24.8,61,'computer-west')", ana)
        expect(own).to_be_in_viewport()
        opened.click()
        expect(follow).to_have_attribute("aria-pressed", "true")
        assert not posts


def test_office_people(office_server, monkeypatch):
    check_office_people(office_server, monkeypatch, "chromium")


def check_office_people(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, (ana, ben)):
        page.evaluate("""([a,b]) => {
            move(a,24.8,61,'computer-west');
            move(b,35.2,61,'computer');
            document.querySelector('#of-scene-office').classList.add('crowded');
            document.querySelector('.of-mate[data-id="' + b + '"]').dataset.team = 'Équipe';
        }""", [ana, ben])
        posts = []
        page.on("request", lambda req: posts.append(req.url) if req.method == "POST" else None)
        opened = page.locator("#of-places-open")
        people = page.locator("#of-show-people")
        search = page.get_by_role("searchbox", name="Search by name or team")
        rows = page.locator(".of-person")
        match = page.locator(".of-person:visible")
        selected = page.locator(".of-located")
        opened.click()
        people.click()
        expect(rows.locator("strong")).to_have_text(["Ana (you)", "Ben"])
        expect(rows.locator("use[href]")).to_have_count(2)
        search.fill("nobody")
        expect(page.locator("#of-people-count")).to_contain_text("No matches")
        search.fill(" EQUIPE ")
        expect(match.locator("strong")).to_have_text("Ben")
        # Keep the filter and original order as Ben crosses the floor.
        page.evaluate("""id => {
            receive({type:'presence',id,here:true});
            receive({type:'move',id,spot:'pantry',point:{x:73,y:80},item:'coffee'});
        }""", ben)
        expect(match.locator("small")).to_contain_text("Pantry")
        expect(match.locator(".of-person-state")).to_have_text("Here now")
        expect(rows.locator("strong")).to_have_text(["Ana (you)", "Ben"])
        match.press("Enter")
        expect(rows).to_have_count(0)
        expect(selected).to_have_attribute("data-id", str(ben))
        expect(selected).to_be_in_viewport()
        expect(selected).to_be_focused()
        expect(selected.locator(".of-name")).to_be_visible()
        expect(selected).to_have_css("animation-name", "none")
        page.emulate_media(reduced_motion="no-preference")
        expect(selected).to_have_css("animation-name", "of-find")
        page.locator("#of-scene-office .of-light").evaluate("el => el.classList.add('of-quiet')")
        expect(selected).to_have_css("animation-name", "none")
        page.emulate_media(reduced_motion="reduce")
        page.clock.run_for(5100)
        expect(selected).to_have_count(0)

        opened.click()
        expect(page.locator("#of-plan")).to_be_visible()
        people.click()
        expect(search).to_have_value("")
        search.fill("ben")
        expect(match.locator(".of-portrait text")).to_have_text("B")
        expect(rows.locator("use[href]")).to_have_count(0)
        match.click()
        selected.click()
        expect(page.locator("#of-card-name")).to_have_text("Ben")
        expect(selected).to_have_count(0)
        expect(page.locator(".of-mate.me")).to_have_attribute("data-using", "computer-west")
        assert not posts


def test_office_people_keyboard(office_server, monkeypatch):
    check_office_people_keyboard(office_server, monkeypatch, "chromium")


def check_office_people_keyboard(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, (ana, ben)):
        page.evaluate("""([a,b]) => {
            receive({type:'presence',id:a,here:true});
            receive({type:'presence',id:b,online:true});
        }""", [ana, ben])
        guide = page.locator("#of-places")
        search = guide.get_by_role("searchbox")
        here = guide.get_by_role("button", name="Here now", exact=True)
        results = guide.locator(".of-person:visible")
        count = guide.locator("#of-people-count")
        page.locator("#of-places-open").click()
        page.locator("#of-show-people").click()
        here.click()
        expect(here).to_have_attribute("aria-pressed", "true")
        expect(results.locator("strong")).to_have_text("Ana (you)")
        search.fill("ben")
        expect(count).to_have_text("No matches")
        search.press("Enter")
        expect(search).to_be_focused()
        page.evaluate("id => receive({type:'presence',id,here:true})", ben)
        expect(results.locator("strong")).to_have_text("Ben")
        search.fill("")
        search.press("Enter")
        expect(results.first).to_be_focused()
        page.evaluate("id => receive({type:'presence',id,online:true})", ana)
        expect(count).to_have_text("1 companion")
        page.evaluate("id => receive({type:'presence',id,online:false})", ben)
        expect(count).to_have_text("No one here yet")
        here.click()
        expect(results).to_have_count(2)

        here.click()
        page.evaluate("id => receive({type:'presence',id,here:true})", ben)
        expect(results.locator("strong")).to_have_text("Ben")

        # Model a keyboard that changes only the visual viewport, including
        # a viewport that scrolls to keep the input above the keyboard.
        search.fill("ben")
        for width, height, available in [(320, 568, 250), (844, 390, 154), (390, 844, 435)]:
            page.set_viewport_size({"width": width, "height": height})
            page.evaluate("""h => {
                Object.defineProperty(visualViewport, 'height', {value:h, configurable:true});
                visualViewport.dispatchEvent(new Event('resize'));
                Object.defineProperty(visualViewport, 'offsetTop', {value:25, configurable:true});
                visualViewport.dispatchEvent(new Event('scroll'));
            }""", available)
            box = guide.bounding_box()
            assert box["y"] >= 25 and box["y"] + box["height"] <= 25 + available
            for control in (search, here, results, guide.locator("#of-places-close")):
                expect(control).to_be_in_viewport(ratio=0.99)
            expect(search).to_have_value("ben")
        search.dispatch_event("keydown", {"key": "Enter", "isComposing": True})
        expect(search).to_be_focused()
        search.press("Enter")
        expect(page.locator(".of-located")).to_have_attribute("data-id", str(ben))
        expect(guide).to_be_hidden()
        expect(results).to_have_count(0)
        page.locator("#of-places-open").click()
        expect(page.locator("#of-plan")).to_be_visible()
        page.locator("#of-show-people").click()
        expect(here).to_have_attribute("aria-pressed", "false")
        expect(search).to_have_value("")


def test_office_window(office_server, monkeypatch):
    check_office_window(office_server, monkeypatch, "chromium")


def check_office_window(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, ids):
        tray = page.locator('.of-item[data-item="feeder"]')
        visitor = page.locator('.of-mate[data-pose="window"]')
        bird = tray.locator(".of-songbird")
        bugs = tray.locator(".of-fireflies")
        firefly = bugs.locator(".of-firefly").first
        expect(tray).to_be_visible()
        expect(bird).to_have_css("display", "none")
        expect(bugs).to_have_css("display", "none")
        # The violet lantern sits just below the window. The enlarged
        # artwork of a young companion there can reach the feeder's center.
        passer = page.locator(f'.of-mate[data-id="{ids[1]}"]')
        passer.locator(".avwrap").evaluate("el => el.dataset.stage = '1'")
        page.evaluate("id => move(id,47.5,16.67)", ids[1])
        tray.click(trial=True, timeout=4500)
        passer.click(position={"x": 40, "y": 20}, trial=True, timeout=4500)
        page.evaluate("id => move(id,72.9,61,'computer-window')", ids[1])
        page.evaluate("""id => {
            window.watchWindow = () => receive({type:'move',id,spot:'conference',
                                                point:{x:53,y:25},item:'feeder'});
            move(id,56,29);
        }""", ids[0])
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("watchWindow()")
        expect(page.locator('.of-mate[data-item="feeder"]')).to_have_count(1)
        expect(bird).to_have_css("display", "none")
        expect(bird).to_have_css("animation-name", "none")
        page.clock.run_for(3000)
        expect(visitor).to_be_visible()
        expect(bird).to_be_visible()
        expect(bird).to_have_css("animation-name", "of-land")
        expect(firefly).to_have_css("animation-name", "none")
        expect(bugs).to_have_css("display", "none")
        page.emulate_media(reduced_motion="reduce")
        expect(bird).to_have_css("animation-name", "none")
        # A passing companion in the aisle must not intercept taps on
        # the watcher when the entire floor fits on a narrow screen.
        page.set_viewport_size({"width": 320, "height": 568})
        page.locator('[data-scale="fit"]').click()
        page.evaluate("id => move(id,55,32)", ids[1])
        for target in (tray, visitor, passer):
            target.click(trial=True, timeout=4500)
        page.locator('[data-scale="fit"]').click()
        page.set_viewport_size({"width": 390, "height": 844})
        page.clock.set_system_time("2026-12-07T20:00:00")
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(bird).to_have_css("display", "none")
        expect(bugs).to_be_visible()
        sign = page.locator(".of-meeting-now").bounding_box()
        assert visitor.locator(".of-name").bounding_box()["x"] > sign["x"] + sign["width"]
        expect(firefly).to_have_css("animation-name", "none")
        page.emulate_media(reduced_motion="no-preference")
        expect(firefly).to_have_css("animation-name", "of-flit")
        expect(bird).to_have_css("animation-name", "none")
        page.locator(".of-light").evaluate("el => el.classList.add('of-quiet')")
        expect(firefly).to_have_css("animation-name", "none")
        page.locator("#of-tools").click()
        page.locator("#of-list").click()
        expect(bugs).to_have_css("display", "none")
        page.locator("#of-list").click()
        expect(bugs).to_be_visible()
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("id => move(id,24.8,61,'computer-west')", ids[0])
        expect(visitor).to_have_count(0)
        expect(bugs).to_have_css("display", "none")
        assert tray.evaluate("el => el.getAnimations({subtree:true}).length") == 0


def test_office_exercise_mats(office_server, monkeypatch):
    check_office_exercise_mats(office_server, monkeypatch, "chromium")


def check_office_exercise_mats(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, ids):
        page.evaluate("""([a,b]) => {
            window.exercise = (id,item,x) => receive({type:'move',id,spot:'gym',point:{x,y:87},item});
            exercise(a,'jump-rope',32.5);
            exercise(b,'dumbbells',38.5);
        }""", ids)
        active = page.locator('.of-mate[data-workout="active"]')
        cord = page.locator(".of-cord")
        weights = page.locator(".of-bell")
        expect(active).to_have_count(2)
        expect(cord).to_be_visible()
        expect(weights).to_have_count(2)
        expect(cord).to_have_css("animation-name", "none")
        expect(weights.first).to_have_css("animation-name", "none")
        expect(page.locator("#of-wellness")).to_be_hidden()
        page.emulate_media(reduced_motion="no-preference")
        expect(cord).to_have_css("animation-name", "of-spin-cord")
        expect(page.locator('[data-pose="skip"] .of-seat')).to_have_css("animation-name", "of-skip")
        expect(weights.first).to_have_css("animation-name", "of-curl")
        page.locator(".of-light").evaluate("el => el.classList.add('of-quiet')")
        expect(cord).to_have_css("animation-name", "none")
        expect(weights.first).to_have_css("animation-name", "none")
        page.clock.run_for(5400)
        expect(active).to_have_count(2)
        page.clock.run_for(1200)
        expect(page.locator('.of-mate[data-workout="done"]')).to_have_count(2)
        expect(page.locator(".of-set-check:visible")).to_have_count(2)
        expect(page.locator('[data-moment="heart"]')).to_have_count(1)
        expect(page.locator('[data-moment="star"]')).to_have_count(1)
        expect(page.locator("[data-moment] .garden-moment").first).to_have_css("animation-name", "none")
        expect(page.locator(".of-exercise")).to_have_count(0)

        page.emulate_media(reduced_motion="reduce")
        page.evaluate("""([a,b]) => {
            receive({type:'release',id:a,spot:'gym',point:{x:29,y:91}});
            move(b,72.9,61,'computer-window');
        }""", ids)
        expect(page.locator("[data-workout]")).to_have_count(0)
        expect(page.locator(".of-mat-kit:visible")).to_have_count(2)

        # Both walking away and a scheduled break interrupt an unfinished set.
        page.evaluate("([a,b]) => {exercise(a,'jump-rope',32.5); exercise(b,'dumbbells',38.5)}", ids)
        expect(active).to_have_count(2)
        page.evaluate("id => move(id,16,57)", ids[1])
        expect(weights).to_have_count(0)
        updates = dict(settings={}, assignments={ids[0]: dict(spot="gym", label="On a break")},
                       room=None, reservation=None)
        page.route("**/office/context", lambda route: route.fulfill(json=updates))
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(page.locator('.of-mate[data-assigned="On a break"]')).to_have_count(1)
        expect(page.locator("[data-workout],.of-exercise")).to_have_count(0)


def test_office_tv_rally(office_server, monkeypatch):
    check_office_tv_rally(office_server, monkeypatch, "chromium")


def check_office_tv_rally(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, ids):
        ana, ben = ids
        screen = page.locator(".of-rally")
        ball = screen.locator(".of-rally-ball")
        calendar = page.locator(".of-tv-control")
        slides = page.locator(".of-slides")
        expect(screen).to_be_hidden()
        page.evaluate("([a,b]) => {move(a,69,34,'tv'); move(b,92,34,'tv-right')}", ids)
        expect(screen).to_be_visible()
        expect(screen).to_have_css("pointer-events", "none")
        expect(ball).to_have_css("animation-name", "none")
        assert screen.bounding_box()["x"] + screen.bounding_box()["width"] <= calendar.bounding_box()["x"]
        for item in ("tv", "tv-right"):
            page.locator(f'button.of-item[data-item="{item}"]').click(trial=True)

        page.emulate_media(reduced_motion="no-preference")
        expect(ball).to_have_css("animation-name", "of-rally-flight")
        # Seek to the actual point boundary instead of waiting for a full rally.
        page.evaluate("""() => {
            window.cheers = [];
            document.addEventListener("animationstart", event => {
                if (event.animationName === "of-cheer")
                    cheers.push(event.target.closest(".of-mate").dataset.id);
            });
            const shot = document.querySelector(".of-rally-ball").getAnimations()[0];
            shot.currentTime = shot.effect.getComputedTiming().duration + shot.effect.getTiming().delay - 150;
        }""")
        page.wait_for_function("cheers.length === 2", polling=50, timeout=3000)
        assert sorted(page.evaluate("cheers")) == sorted(map(str, ids))
        expect(page.locator(".of-bubble,.of-gesture")).to_have_count(0)
        page.emulate_media(reduced_motion="reduce")

        page.locator("#of-exit").click()
        expect(screen).to_be_hidden()
        enter_home_scene(page)
        expect(screen).to_be_visible()

        # A meeting takes over the TV while the other spectator stays in place.
        meeting = dict(spot="conference", group=-42, label="Planning", url="/calendar/rooms/42")
        updates = dict(settings={}, assignments={ana: meeting},
                       room={"title":"Planning", "until":"12:00"}, reservation=42)
        page.route("**/office/context", lambda route: route.fulfill(json=updates))

        def refresh():
            with page.expect_response("**/office/context"):
                page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")

        refresh()
        expect(slides).to_be_visible()
        expect(screen).to_be_hidden()
        expect(page.locator('[data-using="tv-right"]')).to_have_count(1)
        updates.update(assignments={}, room=None, reservation=None)
        refresh()
        expect(slides).to_be_hidden()
        expect(screen).to_be_visible()
        page.locator(".of-light").evaluate("el => el.classList.add('of-quiet')")
        page.emulate_media(reduced_motion="no-preference")
        expect(ball).to_have_css("animation-name", "none")
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("b => move(b,84,57)", ben)
        expect(screen).to_be_hidden()

        # A spontaneous TV break uses the same screen and stops in list view.
        page.evaluate("([a,b]) => {move(a,16,57); move(b,84,57); Math.random=()=>.26}", ids)
        page.clock.set_system_time("2026-12-07T11:12:00")
        page.clock.run_for(1200)
        expect(page.locator('[data-ambient^="tv"]')).to_have_count(2)
        expect(screen).to_be_visible()
        page.locator("#of-tools").click()
        page.locator("#of-list").click()
        expect(screen).to_be_hidden()
        page.locator("#of-list").click()
        expect(screen).to_be_visible()
        calendar.click()
        expect(page.locator(".of-action-panel #of-week button")).to_have_count(7)


def test_office_reading(office_server, monkeypatch):
    check_office_reading(office_server, monkeypatch, "chromium")


def check_office_reading(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, ids):
        ana, ben = ids
        page.evaluate("""([a,b]) => {
            window.readAt = (id, item, x, y) => receive({type:'move', id, item,
                spot:'lounge', point:{x,y}});
            readAt(a,'bookshelf',7,64);
            move(b,84,57);
        }""", ids)
        reader = page.locator(".of-mate.me")
        cover = reader.locator(".of-pantry-prop")
        book = reader.locator(".of-book")
        lamp = page.locator(".of-reading-light")
        expect(cover).to_be_visible()
        expect(cover).to_have_css("animation-name", "none")
        expect(book).to_be_hidden()
        expect(lamp).to_have_css("opacity", "0")
        expect(lamp).to_have_css("pointer-events", "none")
        page.emulate_media(reduced_motion="no-preference")
        expect(cover).to_have_css("animation-name", "of-pick-book")
        page.evaluate("a => readAt(a,'sofa',20,61)", ana)
        page.clock.run_for(200)
        expect(reader).to_have_attribute("data-carrying", "book")
        expect(cover).to_be_visible()
        expect(lamp).to_have_css("opacity", "0")
        page.emulate_media(reduced_motion="reduce")
        page.clock.run_for(100)
        expect(cover).to_be_hidden()
        expect(book).to_be_visible()
        expect(lamp).to_have_css("opacity", "1")
        expect(reader.locator(".of-book-page")).to_have_css("animation-name", "none")
        page.emulate_media(reduced_motion="no-preference")
        expect(book).to_have_css("animation-name", "of-unfold-book")
        expect(reader.locator(".of-book-page")).to_have_css("animation-name", "of-turn-page")
        page.locator(".of-light").evaluate("el => el.classList.add('of-quiet')")
        expect(reader.locator(".of-book-page")).to_have_css("animation-name", "none")

        # The light stays on until the last reader gets up.
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("([a,b]) => { readAt(b,'sofa-right',26,61); move(a,16,57) }", ids)
        expect(lamp).to_have_css("opacity", "1")
        expect(book).to_be_hidden()
        page.evaluate("b => move(b,84,57)", ben)
        expect(lamp).to_have_css("opacity", "0")

        # A spontaneous shelf visit waits six seconds and takes a free cushion.
        page.evaluate("Math.random = () => .22")
        page.clock.set_system_time("2026-12-07T11:12:00")
        page.clock.run_for(1200)
        browsing = page.locator('[data-ambient="bookshelf"]')
        expect(browsing).to_have_count(1)
        visitor = browsing.get_attribute("data-id")
        # Browsing must not reorder the people list while someone is tapping it.
        page.evaluate("document.getElementById('of-list').click()")
        page.clock.run_for(7200)
        expect(browsing).to_have_attribute("data-id", visitor)
        page.evaluate("document.getElementById('of-list').click()")
        page.clock.run_for(1200)
        seated = page.locator(f'.of-mate[data-id="{visitor}"]')
        expect(seated).to_have_attribute("data-carrying", "book")
        expect(seated).to_have_attribute("data-pose", "sofa")
        expect(lamp).to_have_css("opacity", "1")

        # Redirect the reader before the book reaches the cushion.
        page.evaluate("([a,b]) => { move(b,84,57); readAt(a,'bookshelf',7,64) }", ids)
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("a => readAt(a,'sofa',20,61)", ana)
        page.clock.run_for(300)
        expect(cover).to_be_visible()
        page.evaluate("a => move(a,16,57)", ana)
        expect(cover).to_be_hidden()
        expect(book).to_be_hidden()
        expect(lamp).to_have_css("opacity", "0")


def test_office_companion_interests(office_server, monkeypatch):
    check_companion_interests(office_server, monkeypatch, "chromium")


def check_companion_interests(office_server, monkeypatch, engine):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, _ = office_server
    floor = of.floor

    # Same species, four different interests, no dependency on the roster order.
    def roster(conn):
        base = floor(conn)[0]
        return [dict(base, id=i, name=f"Pet {i}", kind="cat", stage=5) for i in range(100, 104)]

    monkeypatch.setattr(of, "floor", roster)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.clock.install(time="2026-12-07T08:00:00")
        page.clock.pause_at("2026-12-07T11:00:00")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.evaluate("() => [100,101,102,103].forEach((id,i) => move(id,38+i*8,64))")
        hobby = page.locator('[data-motion="pastime"]')
        page.clock.run_for(5200)
        assert hobby.count() == 0
        card = page.locator("#of-card-interest")
        for key, label in (("reader", "Bookworm"), ("music", "Music lover"),
                           ("social", "Social butterfly"), ("player", "Pickleball fan")):
            actor = page.locator(f'.of-mate[data-interest="{key}"]')
            actor.evaluate("el => el.click()")
            expect(card.locator("strong")).to_have_text(label)
            expect(card.locator(".of-pastime")).to_be_visible()
            assert card.evaluate("el => el.scrollWidth <= el.clientWidth")
            page.locator("#of-card").evaluate("el => el.close()")

        page.emulate_media(reduced_motion="no-preference")
        page.clock.run_for(600)
        expect(hobby).to_have_attribute("data-interest", "reader")
        expect(hobby.locator(".of-book")).to_be_visible()
        page.evaluate("receive({type:'say',from:100,text:'A real message'})")
        assert hobby.count() == 0
        expect(page.locator(".of-bubble")).to_have_text("A real message")

        # Each new arrival gets an idle turn before the six-second stretch.
        # The simulated clock advances independently of CSS animation time.
        for uid, key, animation in ((101, "music", "of-melody"), (102, "social", "of-heart"),
                                    (103, "player", "of-dribble")):
            page.emulate_media(reduced_motion="reduce")
            page.evaluate("id => move(id,50,60)", uid)
            page.emulate_media(reduced_motion="no-preference")
            page.clock.run_for(4800)
            expect(hobby).to_have_attribute("data-interest", key)
            expect(hobby.locator(".of-pastime")).to_have_css("animation-name", animation)
            page.emulate_media(reduced_motion="reduce")
            page.evaluate("id => move(id,45,60)", uid)
            assert hobby.count() == 0
            page.emulate_media(reduced_motion="no-preference")
        page.clock.run_for(5000)
        assert hobby.count() == 0
        assert not errors
        browser.close()


def test_office_desk_work(office_server, monkeypatch):
    check_office_desk_work(office_server, monkeypatch, "chromium")


def check_office_desk_work(office_server, monkeypatch, engine):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, ids = office_server
    floor = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [
        dict(p, kind="cat" if p["id"] == ids[0] else "bat", stage=5)
        for p in floor(conn) if p["id"] in ids
    ])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.clock.install(time="2026-12-07T08:00:00")
        page.clock.pause_at("2026-12-07T11:00:00")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.evaluate("""([a,b]) => {
            receive({type:'move',id:a,spot:'pantry',point:{x:73,y:80},item:'coffee'});
            move(b,35.2,61,'computer');
        }""", ids)
        page.clock.run_for(3800)
        page.evaluate("a => move(a,24.8,61,'computer-west')", ids[0])
        worker = page.locator(".of-mate.me")
        screen = page.locator('[data-item="computer-west"] > .of-live-screen')
        key = worker.locator(".of-key-2")
        expect(screen).to_be_visible()
        expect(screen).to_have_css("pointer-events", "none")
        expect(key).to_have_css("animation-name", "none")
        expect(worker).to_have_attribute("data-desk", "idle")
        expect(worker).to_have_attribute("data-carrying", "cup")
        page.evaluate("""() => {
            const el = document.querySelector('.of-mate.me');
            const screen = document.querySelector('[data-item="computer-west"] > .of-live-screen');
            window.workLog = [];
            new MutationObserver(() => workLog.push([el.dataset.desk,screen.dataset.desk,
                screen.dataset.window,el.dataset.carrying])).observe(el,{attributeFilter:['data-desk']});
        }""")
        page.emulate_media(reduced_motion="no-preference")
        page.clock.run_for(1200)
        expect(key).to_have_css("animation-name", "of-type")
        page.clock.run_for(55000)
        log = page.evaluate("workLog")
        assert all(pose == activity for pose, activity, _, _ in log)
        assert {window for _, _, window, _ in log} == {"document", "sheet", "chart"}
        assert {pose for pose, *_ in log} >= {
            "type", "scroll", "think", "click", "sip", "study", "phone", "done", "stretch"
        }
        assert [held for pose, _, _, held in log if pose == "sip"] == ["cup"]
        assert worker.get_attribute("data-carrying") is None
        expect(worker).to_have_attribute("data-item", "computer-west")

        # The slow-frame fallback should keep the window and stop the hands.
        page.evaluate("""b => {
            const original = window.requestAnimationFrame, queue = [];
            window.requestAnimationFrame = cb => queue.push(cb);
            move(b,45,20);
            let now = performance.now();
            for (let i=0; i<36; i++) {
                now += 40;
                for (const cb of queue.splice(0)) cb(now);
            }
            window.requestAnimationFrame = original;
            queue.forEach(cb => original(cb));
        }""", ids[1])
        expect(page.locator(".of-light")).to_have_class(re.compile("of-quiet"))
        page.clock.run_for(800)
        expect(worker).to_have_attribute("data-desk", "idle")
        expect(key).to_have_css("animation-name", "none")
        expect(screen).to_be_visible()
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("([a,b]) => {move(a,62.5,61,'computer-east'); move(b,72.9,61,'computer-window')}", ids)
        expect(screen).to_be_hidden()
        assert page.locator(".of-live-screen[data-window]").count() == 2
        page.evaluate("([a,b]) => {move(a,45,60); move(b,53,60)}", ids)
        page.clock.run_for(5000)
        assert page.locator("[data-desk],.of-live-screen[data-window],.of-desk-tool:visible").count() == 0
        assert not errors
        browser.close()


def test_office_pantry_breaks(office_server, monkeypatch):
    check_office_pantry(office_server, monkeypatch, "chromium")


def check_office_pantry(office_server, monkeypatch, engine):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies, ids = office_server
    floor = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [dict(p, kind="cat", stage=5) for p in floor(conn) if p["id"] in ids])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T08:00:00")
        page.clock.pause_at("2026-12-07T09:05:00")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.mouse.move(0, 0)
        page.clock.run_for(4200)
        seats = page.locator('[data-using^="pantry-seat"]')
        working = page.locator('[data-using^="computer"]')
        cups = page.locator('[data-carrying="cup"]')
        meals = page.locator('[data-carrying="meal"]')
        assert page.locator('[data-using="coffee"]').count() == 1
        queue = page.locator('[data-using="coffee-line"]')
        expect(queue.locator(".of-pantry-prop")).to_be_hidden()
        second = queue.get_attribute("data-id")
        page.clock.run_for(7800)
        assert page.locator('[data-using="coffee"]').get_attribute("data-id") == second
        assert cups.count() == 1
        page.clock.run_for(11000)
        assert seats.count() == cups.count() == 2
        assert page.locator("[data-speaking]").count() == 1
        expect(cups.first.locator(".of-pantry-prop")).to_have_css("animation-name", "none")
        page.emulate_media(reduced_motion="no-preference")
        expect(cups.first.locator(".of-pantry-prop")).to_have_css("animation-name", "of-pantry-sip")
        page.locator(".of-light").evaluate("el => el.classList.add('of-quiet')")
        expect(cups.first.locator(".of-pantry-prop")).to_have_css("animation-name", "none")
        page.locator(".of-light").evaluate("el => el.classList.remove('of-quiet')")
        page.emulate_media(reduced_motion="reduce")
        page.clock.run_for(21000)
        assert working.count() == cups.count() == 2
        assert seats.count() == page.locator("[data-speaking]").count() == 0

        page.clock.set_system_time("2026-12-07T12:12:00")
        page.clock.run_for(1800)
        assert page.locator('[data-using="lunch"]').count() == 1
        assert page.locator('[data-using="lunch-line"]').count() == 1
        assert cups.count() == 0
        page.clock.run_for(14000)
        assert meals.count() == seats.count() == 2
        assert page.locator("[data-speaking]").count() == 1
        page.emulate_media(reduced_motion="no-preference")
        assert meals.first.locator(".of-pantry-prop").evaluate(
            "el => getComputedStyle(el,'::after').animationName") == "of-pantry-bite"
        page.clock.run_for(7500)
        assert page.locator('[data-response="laugh"]').count() == 1
        page.emulate_media(reduced_motion="reduce")
        page.clock.run_for(29500)
        assert page.locator('[data-carrying="tray"]').count() == 1
        page.clock.run_for(11000)
        assert working.count() == 2
        assert page.locator("[data-carrying],[data-chat-facing],.of-bubble").count() == 0

        # A live claim displaces a seated companion without taking their cup.
        page.clock.set_system_time("2026-12-08T09:05:00")
        page.clock.run_for(21000)
        assert seats.count() == 2
        left = page.locator('[data-using="pantry-seat"]').get_attribute("data-id")
        right = page.locator('[data-using="pantry-seat-right"]').get_attribute("data-id")
        page.evaluate("""id => {
            receive({type:'move',id,spot:'pantry',point:{x:79,y:80},item:'lunch'});
            receive({type:'move',id,spot:'pantry',point:{x:72,y:92},item:'pantry-seat'});
        }""", int(right))
        assert meals.get_attribute("data-id") == right
        assert cups.get_attribute("data-id") == left
        assert seats.count() == 1
        assert page.locator("[data-speaking]").count() == 0
        page.evaluate("id => move(id,45,60)", int(right))
        page.clock.run_for(55000)
        assert meals.count() == 0
        assert working.count() == 1
        assert page.locator(f'.of-mate[data-id="{right}"]').evaluate(
            "el => el.style.getPropertyValue('--x')") == "45%"
        browser.close()


def test_pantry_lunch_reaches_counter_then_seat(office_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies, (_, ben) = office_server
    floor = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [p for p in floor(conn) if p["id"] == ben])
    start = 720 + ben * 17 % 41 - 20
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T08:00:00")
        page.clock.pause_at(f"2026-12-07T{start // 60:02}:{start % 60:02}:00")
        page.goto(origin + "/office")
        enter_home_scene(page)
        sprite = page.locator("#of-scene-office .of-mate.me")
        page.clock.run_for(4500)
        expect(sprite).to_have_attribute("data-using", "lunch")
        page.clock.run_for(6500)
        expect(sprite).to_have_attribute("data-using", re.compile("^pantry-seat"))
        expect(sprite).to_have_attribute("data-carrying", "meal")
        browser.close()


def test_garden_studio(office_server, monkeypatch):
    check_garden_studio(office_server, monkeypatch, "chromium")


def check_garden_studio(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, ids):
        page.set_viewport_size({"width": 320, "height": 568})
        room = page.locator("#of-room")
        studio = page.locator("#garden-studio")
        toolbar = page.locator(".of-controls")
        places = page.locator("#of-places-open")
        places.click()
        page.locator("#garden-hide").click()
        expect(toolbar).to_be_hidden()
        page.locator("#garden-restore").click()
        expect(toolbar).to_be_visible()
        places.click()
        page.locator("#garden-edit").click()
        for key in ("21", "bloom", "lamp"):
            studio.locator(f'input[value="{key}"]').check()
        expect(studio.locator('[type="submit"]')).to_be_in_viewport(ratio=1)
        studio.locator('[name="markers"]').uncheck()
        studio.locator('[name="rain"]').check()
        studio.locator('[type="submit"]').click()
        expect(room).to_have_attribute("data-time", "day")
        expect(room).to_have_attribute("data-garden-time", "night")
        expect(room.locator(".garden-drops")).to_have_css("animation-name", "none")
        expect(room.locator(".garden-rain")).to_be_visible()
        expect(room.locator(".garden-decor")).to_have_css("pointer-events", "none")
        expect(room.locator(".garden-bloom")).to_be_visible()
        page.evaluate("id => move(id,24.8,61,'computer-west')", ids[0])
        expect(room.locator(".garden-desk .garden-lamp")).to_be_visible()
        page.reload()
        enter_home_scene(page)
        expect(room.locator(".of-parol:visible")).to_have_count(0)
        expect(room).to_have_attribute("data-decor", "bloom")
        expect(room).to_have_attribute("data-garden-time", "night")
        expect(room).to_have_attribute("data-desk-art", "lamp")
        expect(room.locator(".garden-rain")).to_be_visible()
        places.click()
        page.locator("#garden-edit").click()
        studio.locator('[type="reset"]').click()
        studio.locator('[type="submit"]').click()
        expect(room).to_have_attribute("data-garden-time", "day")
        expect(room.locator(".of-parol").first).to_be_visible()
        expect(room.locator(".garden-decor")).to_be_hidden()
        expect(room.locator(".garden-rain")).to_be_hidden()
        expect(room).to_have_attribute("data-desk-art", "none")


def test_garden_targets_stay_separate(office_server, monkeypatch):
    """Check the painted controls in the compact map, including a walker below the sofa."""
    with office_furniture_page(office_server, monkeypatch, "chromium") as (page, ids):
        page.locator("#of-tools").click()
        page.evaluate("([a,b]) => { move(a,50,45); move(b,10,90); }", ids)
        for width in (320, 390, 430):
            page.set_viewport_size({"width": width, "height": 844})
            floor = page.locator("#of-scene-office .of-map")
            floor.scroll_into_view_if_needed()
            blocked = floor.evaluate("""map => {
                const controls = map.querySelectorAll('button.of-item, .of-parol:not([hidden]), .of-gym-door, .of-meeting-now, #garden-reception');
                return [...controls].filter(el => {
                    const r = el.getBoundingClientRect();
                    return !el.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
                }).map(el => el.dataset.item || el.dataset.parol || "gym");
            }""")
            assert blocked == [], (width, blocked)


def test_office_furniture_phone_taps(office_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies, _ = office_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page.goto(origin + "/office")
        page.locator('#of-destinations [data-scene="office"]').tap()
        panel = page.locator("#of-scene-office")
        sprite = panel.locator(".of-mate.me")
        for item in ("chair", "chair-window", "chair-west", "chair-east", "chair-near-left",
                     "chair-far-right", "desk-seat-west", "bookshelf", "feeder", "printer", "dispenser",
                     "jump-rope", "dumbbells", "sofa", "sofa-right",
                     "sofa-end", "sofa-corner", "lunch", "pantry-seat", "pantry-seat-right", "tv", "tv-right"):
            panel.locator(f'button.of-item[data-item="{item}"]').tap(timeout=4500)
            expect(sprite).to_have_attribute("data-using", item)
            if item == "feeder":
                page.set_viewport_size({"width": 320, "height": 568})
                page.locator('[data-scale="fit"]').tap()
                panel.locator('.of-item[data-item="feeder"]').tap(trial=True, timeout=4500)
                sprite.tap(trial=True, timeout=4500)
                page.locator('[data-scale="fit"]').tap()
                page.set_viewport_size({"width": 390, "height": 844})
            if item == "dumbbells":
                moves = []
                page.on("request", lambda req: moves.append(req) if req.url.endswith("/office/move") else None)
                panel.locator(".of-gym-door").tap(timeout=4500)
                expect(page.get_by_role("button", name="Request wellness break")).to_be_visible()
                page.get_by_role("button", name="Close panel").tap()
                expect(sprite).to_have_attribute("data-using", item)
                assert not moves
            time.sleep(.27)  # Independent taps must clear the movement throttle.
        expect(sprite).to_have_attribute("data-pose", "watch")
        expect(panel.locator(".of-tv-control")).to_be_visible()
        browser.close()


def test_bat_works_at_the_keyboard_and_drinks_at_the_machine(office_server, monkeypatch):
    from pathlib import Path
    from playwright.sync_api import sync_playwright, expect

    origin, cookies, (_, ben) = office_server
    floor = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [
        dict(person, kind="bat", stage=3) if person["id"] == ben else person for person in floor(conn)
    ])
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                      has_touch=True, reduced_motion="reduce")
        context.add_cookies([cookies[1]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.route("**/appearance/current", lambda route: route.abort())
        page.goto(origin + "/office")
        page.evaluate("Object.assign(document.documentElement.dataset,{season:'christmas',seasonArtwork:'1'})")
        sprite = page.locator(".of-mate.me")
        expect(sprite).to_have_attribute("data-state", "here")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        shot_dir = os.getenv("CSS_FLOOR_SCENE_SHOTS")

        def capture(name, target):
            if shot_dir:
                if name in ("leave", "field"):
                    target.screenshot(path=str(Path(shot_dir) / (name + ".png")))
                else:
                    # Pan the full-screen camera to the active station.
                    sprite.evaluate("el => el.scrollIntoView({block:'center',inline:'center'})")
                    bounds = sprite.bounding_box()
                    clip = {"x": 0, "y": max(55, min(484, bounds["y"] - 100)), "width": 390, "height": 360}
                    page.screenshot(path=str(Path(shot_dir) / (name + ".png")), clip=clip,
                                    style=".of-mate .of-name { visibility:hidden }")

        for scene in ("leave", "field"):
            page.locator(f'#of-destinations [data-scene="{scene}"]').click()
            panel = page.locator(f"#of-scene-{scene} .of-map")
            expect(panel.locator(".winter-decor")).to_be_visible()
            capture(scene, panel)
            page.locator("#of-exit").click()
        page.locator('#of-destinations [data-scene="office"]').click()
        for _ in range(3):
            page.locator('[data-scale="up"]').click()
        page.locator('#of-scene-office [data-item="computer"].of-item').click()
        expect(sprite).to_have_attribute("data-using", "computer")
        expect(sprite.locator(".av-face-front")).to_be_hidden()
        expect(sprite.locator(".av-bat-typing")).to_be_visible()
        capture("computer", page.locator("#of-scene-office .of-map"))
        time.sleep(.3)  # Separate the two independent taps beyond the server move throttle.
        page.emulate_media(reduced_motion="no-preference")
        page.locator('#of-scene-office [data-item="coffee"].of-item').click()
        expect(sprite).to_have_attribute("data-using", "coffee", timeout=10000)
        mug = sprite.locator(".of-mug")
        expect(mug).to_be_visible()
        def set_coffee_frame(milliseconds):
            sprite.evaluate("""(el, milliseconds) => {
                for (const animation of el.getAnimations({subtree:true})) {
                    animation.pause();
                    animation.currentTime = milliseconds;
                }
            }""", milliseconds)

        set_coffee_frame(1800)
        pouring = mug.bounding_box()
        capture("pour", page.locator("#of-scene-office .of-map"))
        set_coffee_frame(4800)
        sipping = mug.bounding_box()
        assert sipping["x"] < pouring["x"]
        capture("sip", page.locator("#of-scene-office .of-map"))
        page.emulate_media(reduced_motion="reduce")
        page.locator('#of-scene-office [data-item="computer"].of-item').click()
        expect(sprite).to_have_attribute("data-using", "computer")
        expect(mug).to_be_hidden()
        assert not errors
        browser.close()


@pytest.mark.parametrize("scene,kind,item,pose,art", [
    ("office", "cat", "computer", "type", ".of-type-paws"),
    ("office", "plant", "computer", "type", ".of-shoot"),
    ("cafe", "cat", "sofa", "sofa", ".of-book"),
    ("field", "dog", "computer", "survey", ".of-survey-sheet"),
    ("leave", "rabbit", "chair", "lookout", ".of-binoculars"),
])
def test_companion_uses_equipment_in_its_setting(office_server, monkeypatch, scene, kind, item, pose, art):
    from pathlib import Path
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (_, uid) = office_server
    floor = of.floor
    monkeypatch.setattr(of, "floor", lambda conn: [
        dict(p, kind=kind, stage=3) if p["id"] == uid else p for p in floor(conn)
    ])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {uid:"wfh" if scene == "cafe" else scene})
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width":390, "height":844}, has_touch=True,
                                      is_mobile=True, reduced_motion="reduce")
        context.add_cookies([cookies[1]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.route("**/appearance/current", lambda route: route.abort())
        page.goto(origin + "/office")
        enter_home_scene(page)
        sprite = page.locator(".of-mate.me")
        panel = page.locator(f"#of-scene-{scene} .of-map")
        expect(sprite).to_have_attribute("data-state", "here")
        shots = os.getenv("CSS_FLOOR_SCENE_SHOTS")
        for theme, layer in [("halloween", "autumn-decor"), ("newyear", "newyear-decor")]:
            page.evaluate("s => Object.assign(document.documentElement.dataset,{season:s,seasonArtwork:'1'})", theme)
            expect(panel.locator("." + layer)).to_be_visible()
            expect(panel.locator(".winter-decor")).to_be_hidden()
            if shots:
                panel.screenshot(path=str(Path(shots) / f"{scene}-{theme}.png"))
        if scene in ("field", "leave"):
            station = panel.locator('.of-item[data-item="coffee"]')
            page.evaluate("document.documentElement.dataset.season='christmas'")
            expect(station.locator(".of-christmas-drinks")).to_be_visible()
            expect(station.locator(".of-flask-table")).to_be_hidden()
            if shots:
                for _ in range(2):
                    page.locator('[data-scale="up"]').tap()
                station.evaluate("el => el.scrollIntoView({block:'center',inline:'center'})")
                page.screenshot(path=str(Path(shots) / f"{scene}-christmas-drinks.png"))
                page.locator('[data-scale="fit"]').tap()
        page.evaluate("document.documentElement.dataset.seasonArtwork='0'")
        expect(panel.locator(".of-decor")).to_be_hidden()
        if scene in ("field", "leave"):
            expect(station.locator(".of-flask-table")).to_be_visible()
            expect(station.locator(".of-christmas-drinks")).to_be_hidden()
        for _ in range(3):
            page.locator('[data-scale="up"]').tap()
        panel.locator(f'.of-item[data-item="{item}"]').tap()
        expect(sprite).to_have_attribute("data-pose", pose)
        if pose == "type":
            expect(panel.locator(f'.of-item[data-item="{item}"] .of-live-screen')).to_be_visible()
        expect(sprite.locator(art).first).to_be_visible()
        assert not sprite.locator(".of-equipment").evaluate("el => el.getAnimations({subtree:true}).length")
        if shots:
            sprite.evaluate("el => el.scrollIntoView({block:'center',inline:'center'})")
            bounds = sprite.bounding_box()
            page.screenshot(path=str(Path(shots) / f"{kind}-{pose}.png"),
                            clip={"x":0,"y":max(56,min(484,bounds["y"]-110)),"width":390,"height":360},
                            style=".of-mate .of-name { visibility:hidden }")
        time.sleep(.3)  # The server throttles consecutive taps on furniture.
        panel.locator('.of-item[data-item="coffee"]').tap()
        expect(sprite).to_have_attribute("data-pose", "coffee")
        expect(sprite.locator(art).first).to_be_hidden()
        # Other companions may use computers while this one gets coffee.
        if pose == "type":
            working = panel.locator(f'.of-mate[data-using="{item}"]').count()
            assert panel.locator(f'.of-item[data-item="{item}"] .of-live-screen').is_visible() == bool(working)
        expect(sprite.locator(".of-mug")).to_be_visible()
        if kind == "plant":
            page.emulate_media(reduced_motion="no-preference")
            expect(sprite.locator(".of-mug")).to_have_css("animation-name", "of-water-pot")
        browser.close()


def test_beach_routine_leaves_lookout_before_wandering(office_server):
    from playwright.sync_api import expect, sync_playwright

    origin, cookies, _ = office_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844})
        context.add_cookies([cookies[0]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.clock.install()
        page.goto(origin + "/office")
        open_room_tools(page)
        actor = page.locator("#of-scene-leave .me")
        expect(actor).to_have_attribute("data-state", "here")
        page.evaluate("Math.random = () => .1")
        actor.evaluate("""el => {
            window.beachPoses = [];
            new MutationObserver(() => window.beachPoses.push(el.dataset.pose || 'walking'))
              .observe(el, {attributes:true, attributeFilter:['data-pose']});
        }""")
        page.clock.run_for(100000)
        poses = page.evaluate("window.beachPoses")
        first_stop = poses.index("lookout")
        assert "walking" in poses[first_stop + 1:]
        browser.close()


def test_two_meeting_seats_and_a_handoff_at_the_pantry(office_server, monkeypatch):
    from pathlib import Path
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (ana, ben) = office_server
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    shots = os.getenv("CSS_FLOOR_SHARED_SHOTS")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages = []
        for cookie in cookies:
            context = browser.new_context(viewport={"width":390, "height":844}, has_touch=True,
                                          is_mobile=True, reduced_motion="reduce")
            context.add_cookies([cookie])
            context.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = context.new_page()
            page.goto(origin + "/office")
            enter_home_scene(page)
            expect(page.locator(".of-mate.me")).to_have_attribute("data-state", "here")
            pages.append(page)
        a, b = pages

        def capture(page, x, y, name):
            for _ in range(3):
                page.locator('[data-scale="up"]').tap()
            page.locator("#of-scene-office .of-camera").evaluate("""(camera, point) => {
                const map = camera.querySelector('.of-map');
                camera.scrollTo(map.clientWidth * point[0] - camera.clientWidth / 2,
                                map.clientHeight * point[1] - camera.clientHeight / 2);
            }""", [x, y])
            page.screenshot(path=str(Path(shots) / name))
            page.locator('[data-scale="fit"]').tap()

        a.get_by_role("button", name="Take the aisle-side meeting seat").tap()
        b.get_by_role("button", name="Take the window-side meeting seat").tap()
        for page in pages:
            near = page.locator(f'.of-mate[data-id="{ana}"]')
            far = page.locator(f'.of-mate[data-id="{ben}"]')
            expect(near).to_have_attribute("data-pose", "meeting-near")
            expect(far).to_have_attribute("data-pose", "meeting-window")
            expect(page.locator(".of-agenda:visible")).to_have_count(2)
            expect(near.locator(".av-face-front")).to_be_hidden()
        if shots:
            capture(a, .24, .23, "meeting.png")
        time.sleep(.3)  # Allow another intentional furniture tap.
        coffee = '#of-scene-office .of-item[data-item="coffee"]'
        a.locator(coffee).tap()
        expect(b.locator(f'.of-mate[data-id="{ana}"]')).to_have_attribute("data-using", "coffee")
        b.locator(coffee).tap()
        for page in pages:
            waiting = page.locator(f'.of-mate[data-id="{ben}"]')
            expect(waiting).to_have_attribute("data-using", "coffee-line")
            expect(waiting.locator(".of-mug")).to_be_hidden()
            expect(page.locator(f'.of-mate[data-id="{ana}"] .of-mug')).to_be_visible()
        if shots:
            capture(b, .82, .8, "pantry.png")
        # Let the actual pour finish. Both viewers see the same handoff and clear exit.
        for page in pages:
            expect(page.locator(f'.of-mate[data-id="{ben}"]')).to_have_attribute("data-using", "coffee", timeout=18000)
            former = page.locator(f'.of-mate[data-id="{ana}"]')
            expect(former.locator(".of-mug")).to_be_hidden()
            expect(former).to_have_attribute("data-carrying", "cup")
            expect(former.locator(".of-pantry-prop")).to_be_visible()
            assert former.evaluate("el => el.style.getPropertyValue('--x')") == "92%"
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
            open_room_tools(page)
            pages.append(page)
        coworker, player = pages
        coworker.locator("#of-open-map").click()
        coworker.locator('#of-destinations [data-scene="office"]').click()
        coworker.locator("#of-tools").click()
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
                player.locator("#of-tools").click()
            if count == 7:
                player.reload()
                open_room_tools(player)
                expect(player.locator("#parol-count")).to_have_text("7 of 12 collected")
                expect(player.locator(".of-parol:visible")).to_have_count(5)
        expect(player.locator("#parol-message")).to_contain_text("Christmas skin unlocked")
        expect(player.locator(".of-reward-preview .of-parol-cape")).to_be_visible()
        player.locator("#parol-equip").click()
        expect(player.locator("#of-room")).to_have_class(re.compile("christmas-office"))
        expect(coworker.locator(f'.of-mate[data-id="{ben}"] .of-scarf')).to_be_visible()
        expect(coworker.locator("#of-room")).not_to_have_class(re.compile("christmas-office"))
        cape = coworker.locator(f'.of-mate[data-id="{ben}"] .of-parol-cape')
        expect(cape).to_be_visible()
        halo = player.locator(".of-mate.me .avwrap")
        assert halo.evaluate("el => getComputedStyle(el, '::before').animationName") == "none"
        assert "radial-gradient" in halo.evaluate("el => getComputedStyle(el, '::before').backgroundImage")
        textiles = ".of-scene-office .of-hunt-garland"
        expect(player.locator(textiles)).to_have_css("background-image", re.compile("parol-keeper-office"))
        expect(coworker.locator(textiles)).to_have_css("background-image", "none")
        expect(coworker.locator("#parol-count")).to_have_text("0 of 12 collected")
        player.reload()
        open_room_tools(player)
        expect(player.locator("#office-skin")).to_have_text("Remove Christmas skin")
        expect(player.locator(".of-mate.me .of-parol-cape")).to_be_visible()
        player.locator("#office-skin").click()
        expect(coworker.locator(f'.of-mate[data-id="{ben}"] .of-scarf')).to_be_hidden()
        expect(cape).to_be_hidden()
        expect(player.locator(textiles)).to_have_css("background-image", "none")
        expect(player.locator("#of-room")).not_to_have_class(re.compile("christmas-office"))
        browser.close()


def test_cafe_participant_returns_to_an_office_meeting(office_server, monkeypatch):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (ana, _) = office_server
    status = {ana: "wfh"}
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: status.copy())
    meeting = dict(group=-42, spot="conference", label="Scheduled together · Planning", url="/calendar/rooms/42")
    update = dict(settings={}, room={"title": "Planning", "until": "10:00"}, reservation=42, assignments={ana: meeting})
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(reduced_motion="reduce", viewport={"width": 390, "height": 844})
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES)
        page = ctx.new_page()
        page.goto(origin + "/office")
        expect(page.locator("#of-scene-cafe .of-mate.me")).to_have_count(1)
        status.clear()
        page.route("**/office/context", lambda route: route.fulfill(json=update))
        with page.expect_navigation(timeout=10000):
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        enter_home_scene(page)
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(page.locator("#of-scene-office .of-mate.me")).to_have_attribute("data-at-table", "seated")
        browser.close()


def test_group_meeting(office_server, monkeypatch):
    check_group_meeting(office_server, monkeypatch, "chromium")


def check_group_meeting(office_server, monkeypatch, engine):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (ana, ben) = office_server
    people = [ana, ben, *range(101, 107)]
    roster = of.floor

    def group(conn):
        base = roster(conn)[0]
        return [dict(base, id=uid, name=f"M{uid}", stage=5, kind="cat") for uid in people]

    monkeypatch.setattr(of, "floor", group)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {})
    booking = dict(title="Planning", until="11:00")
    meeting = dict(spot="conference", group=-42, label="Scheduled together · Planning", url="/calendar/rooms/42")
    updates = dict(settings={}, assignments={}, room=booking, reservation=42)
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T08:00:00")
        page.clock.pause_at("2026-12-07T08:01:00")
        page.route("**/office/context", lambda route: route.fulfill(json=updates))
        page.goto(origin + "/office")
        enter_home_scene(page)
        slide = page.locator(".of-slides")
        speaker = page.locator('[data-meeting-role="present"]')
        seated = page.locator('[data-at-table="seated"]')
        standing = page.locator('[data-at-table="standing"]')
        expect(slide).to_be_hidden()

        def refresh():
            with page.expect_response("**/office/context"):
                page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")

        updates["assignments"] = {uid: meeting for uid in people[:-1]}
        updates["assignments"][ana] = dict(meeting, label="Joined · Planning")
        refresh()
        expect(seated).to_have_count(6)
        expect(standing).to_have_count(1)
        expect(slide).to_be_visible()
        expect(slide).to_have_css("pointer-events", "none")
        assert len(set(seated.evaluate_all("els => els.map(el => el.dataset.using)"))) == 6
        first = speaker.get_attribute("data-id")
        speaker.click()
        expect(page.locator("#of-activity-link")).to_have_attribute("href", "/calendar/rooms/42")
        page.locator(".of-card-close button").click()
        page.locator(".of-tv-control").click(trial=True)
        page.clock.run_for(6600)
        assert speaker.get_attribute("data-id") == first
        expect(slide).to_have_attribute("data-slide", "0")
        page.emulate_media(reduced_motion="no-preference")
        page.clock.run_for(650)
        assert speaker.get_attribute("data-id") != first
        expect(slide).to_have_attribute("data-slide", "1")
        expect(page.locator('[data-meeting-role="raise"] .of-hold-paw')).to_have_css("animation-name", "of-raise-paw")
        expect(speaker.locator(".of-hold-paw")).to_have_css("animation-name", "of-point")
        expect(page.locator('[data-meeting-role="write"]')).to_have_count(1)
        page.clock.run_for(6000)
        expect(slide).to_have_attribute("data-slide", "2")
        expect(page.locator('[data-meeting-role="nod"]')).to_have_count(1)
        assert page.locator(".of-bubble,[data-speaking]").count() == 0

        # A live seat claim wins. Other seated attendees keep their places.
        page.emulate_media(reduced_motion="reduce")
        before = seated.evaluate_all("els => els.map(e => [e.dataset.id, e.dataset.using])")
        page.evaluate("""id => receive({type:'move',id,spot:'conference',
            point:{x:20,y:13.5},item:'chair-window'})""", people[-1])
        expect(seated).to_have_count(5)
        expect(standing).to_have_count(2)
        assert seated.evaluate_all("els => els.map(e => [e.dataset.id, e.dataset.using])") == [
            pair for pair in before if pair[1] != "chair-window"]
        owner = page.locator(f'.of-mate[data-id="{people[-1]}"]')
        expect(owner).to_have_attribute("data-using", "chair-window")

        # A break overrides the meeting. An ending booking releases the others.
        updates["assignments"][ana] = dict(spot="gym", label="On a break")
        refresh()
        mine = page.locator(".of-mate.me")
        expect(mine).to_have_attribute("data-assigned", "On a break")
        assert mine.get_attribute("data-at-table") is None
        expect(seated).to_have_count(5)
        updates.update(assignments={}, room=None, reservation=None)
        page.emulate_media(reduced_motion="no-preference")
        refresh()
        expect(slide).to_be_hidden()
        assert page.locator("[data-at-table],[data-meeting-role],[data-meeting-seat]").count() == 0
        assert page.locator(".of-walking").count() > 0
        expect(owner).to_have_attribute("data-using", "chair-window")
        browser.close()


def test_scheduled_break_and_hybrid_meeting_update_both_floors(office_server, app_mod, monkeypatch):
    from datetime import datetime
    from playwright.sync_api import expect, sync_playwright
    import rooms
    import storage as st
    import tzutil as tz

    origin, cookies, (ana, ben) = office_server
    clock = [datetime(2026, 10, 20, 10, 0)]
    monkeypatch.setattr(tz, "now_local", lambda: clock[0])
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {ana: "onsite", ben: "wfh"})
    day = clock[0].date().isoformat()
    conn = st.connect(app_mod.DB)
    try:
        eid = st.cal_create(conn, "Hybrid planning", day, audience="people", people=[ana, ben],
                            modality="hybrid", start_time="10:00", end_time="12:00")
        rid = conn.execute("INSERT INTO room_reservation(ref_code,title,day,status,calendar_entry_id,"
                           "created_at,updated_at) VALUES ('GYM','Planning',?,'approved',?,'x','x')",
                           (day, eid)).lastrowid
        for slot in rooms.list_slots(conn):
            if slot["start_time"] in ("10:00", "11:00"):
                conn.execute("INSERT INTO room_reservation_slot(reservation_id,slot_id,day,is_approved)"
                             " VALUES (?,?,?,1)", (rid, slot["id"], day))
        claim = conn.execute("INSERT INTO wellness_claim(user_id,week_start,break_date,start_time,hours,"
                             "activity,status) VALUES (?,'2026-10-19',?,'10:00',1,'mental_health','pending')",
                             (ana, day)).lastrowid
        conn.commit()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            pages = []
            for cookie in cookies:
                ctx = browser.new_context(reduced_motion="reduce", viewport={"width": 390, "height": 844})
                ctx.add_cookies([cookie])
                ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
                page = ctx.new_page()
                page.goto(origin + "/office")
                open_room_tools(page)
                pages.append(page)
            for page in pages:
                expect(page.locator(f'[data-spot="conference"] [data-id="{ana}"]')).to_have_attribute("data-at-table", "seated")
                expect(page.locator(f'[data-spot="cafe"] [data-id="{ben}"]')).to_have_attribute(
                    "data-assigned", "Scheduled together · Hybrid planning")
            pages[0].locator(".of-gym-door").click()
            expect(pages[0].locator("#of-pending")).to_be_visible()
            expect(pages[0].get_by_role("button", name="Request wellness break")).to_be_visible()
            pages[0].get_by_role("button", name="Close panel").click()
            conn.execute("UPDATE wellness_claim SET status='approved' WHERE id=?", (claim,))
            conn.commit()
            for page in pages:
                expect(page.locator(f'[data-spot="gym"] [data-id="{ana}"]')).to_have_count(1, timeout=20000)
            pages[0].locator("#of-expand").click()
            avatar = pages[0].locator(f'[data-spot="gym"] [data-id="{ana}"]')
            avatar.scroll_into_view_if_needed()
            pages[0].wait_for_function("""() => {
                const avatar = document.querySelector('[data-spot="gym"] .of-mate');
                const gym = document.querySelector(".of-gym-door");
                return Number(getComputedStyle(avatar).zIndex) > Number(getComputedStyle(gym).zIndex);
            }""")
            avatar.click(trial=True)
            if shot := os.getenv("CSS_GYM_SHOT"):
                pages[0].locator("#of-viewer").screenshot(path=shot)
            clock[0] = datetime(2026, 10, 20, 11, 0)
            for page in pages:
                expect(page.locator(f'[data-spot="conference"] [data-id="{ana}"]')).to_have_count(1, timeout=20000)
            conn.execute("UPDATE calendar_entry SET status='cancelled' WHERE id=?", (eid,))
            conn.commit()
            for page in pages:
                expect(page.locator(f'[data-spot="desks"] [data-id="{ana}"]')).to_have_count(1, timeout=20000)
            browser.close()
    finally:
        conn.close()


def test_office_furniture_submissions_stay_on_floor(office_server):
    from datetime import timedelta
    from playwright.sync_api import sync_playwright, expect
    import tzutil as tz

    origin, cookies, _ = office_server
    day = tz.today_local() + timedelta(days=1)
    while day.weekday() > 4:
        day += timedelta(days=1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.goto(origin + "/office")
        page.locator('#of-destinations [data-scene="office"]').click()
        page.locator("#of-tools").click()
        panel = page.locator(".of-action-panel")
        status = panel.get_by_role("status")
        page.locator(".of-tv-control").click()
        expect(panel.locator("#of-week button")).to_have_count(7)
        panel.get_by_role("button", name="Next week").click()
        panel.locator("summary").click()
        panel.get_by_label("Activity title").fill("Office planning session")
        panel.get_by_label("Start time", exact=True).filter(visible=True).fill("10:00")
        panel.get_by_label("End time", exact=True).filter(visible=True).fill("11:00")
        panel.get_by_role("button", name="Save activity").click()
        expect(status).to_contain_text("Added to the calendar")
        expect(panel.locator("#of-agenda")).to_contain_text("Office planning session")
        panel.get_by_role("button", name="Close panel").click()
        page.locator(".of-meeting-now").click()
        booking = panel.locator('[data-panel="booking"]')
        booking.get_by_label("Date").fill(day.isoformat())
        booking.get_by_label("Meeting title").fill("Office planning")
        booking.get_by_role("button", name="Request conference room").click()
        expect(status).to_contain_text("sent for approval")
        panel.get_by_role("button", name="Close panel").click()
        page.locator(".of-gym-door").click()
        gym = panel.locator('[data-panel="wellness"]')
        expect(gym.locator('[name="break_date"] option').first).to_be_attached()
        gym.get_by_label("Date").select_option(index=1)
        gym.get_by_role("button", name="Request wellness break").click()
        expect(status).to_contain_text("Break requested")
        expect(page).to_have_url(origin + "/office")
        browser.close()


def test_beach_strolls(office_server, monkeypatch):
    check_beach_strolls(office_server, monkeypatch, "chromium")


def check_beach_strolls(office_server, monkeypatch, engine):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, ids = office_server
    floor = of.floor

    def roster(conn):
        base = floor(conn)[0]
        return [dict(base, id=uid, name=f"Guest {uid}", kind="rabbit", stage=7) for uid in ids]

    monkeypatch.setattr(of, "floor", roster)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: dict.fromkeys(ids, "leave"))
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 700}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Math.random = () => .5;
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.clock.install(time="2026-12-07T04:00:00Z")
        page.clock.pause_at("2026-12-07T04:01:00Z")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.locator('[data-scale="fit"]').tap()
        page.mouse.move(1, 1)
        scene = page.locator("#of-scene-leave")
        pair = scene.locator('.of-walking[data-activity="Walking together"]')
        page.evaluate("""ids => {
            window.park = (i,x,y) => receive({type:'move',id:ids[i],spot:'beach',point:{x,y}});
            window.positions = () => ids.map(id => {
                const el = document.querySelector('.of-mate[data-id="'+id+'"]');
                return ['--x','--y'].map(k => parseFloat(el.style.getPropertyValue(k)));
            });
        }""", ids)

        def start(points):
            page.emulate_media(reduced_motion="reduce")
            page.evaluate(points)
            page.emulate_media(reduced_motion="no-preference")
            page.clock.fast_forward(601200)  # Expire the manual walking hold.
            expect(pair).to_have_count(2)

        shore = "park(0,40,100/3); park(1,52.5,100/3)"
        start(shore)
        page.clock.fast_forward(640)
        (x, y), (u, v) = page.evaluate("positions()")
        assert 40 < x < 50 and 52.5 < u < 62.5 and u - x >= 6.4
        assert abs(y-100/3) < .1 and abs(v-y) < .1
        page.clock.fast_forward(2200)
        waves = scene.locator('[data-activity="Watching the waves"]')
        expect(waves).to_have_count(2)
        resting = page.evaluate("positions()")
        page.clock.fast_forward(3000)
        expect(waves).to_have_count(2)
        assert page.evaluate("positions()") == resting

        # Returning to the same starting points should lead away from the
        # previous destinations. Redirecting one walker leaves the other free.
        start(shore)
        page.clock.fast_forward(640)
        (x, _), (u, _) = page.evaluate("positions()")
        assert x < 40 and u < 52.5
        page.evaluate("park(0,40,90)")
        expect(pair).to_have_count(1)
        page.clock.fast_forward(3000)
        expect(waves).to_have_count(1)
        assert page.evaluate("positions()")[1][0] < u

        start("park(0,32.5,90); park(1,32.5,80)")
        page.clock.fast_forward(2600)
        expect(scene.locator('[data-activity="Taking in the view"]')).to_have_count(2)
        (x, y), (u, v) = page.evaluate("positions()")
        assert (y, v) == (90, 80) and x == u == 40

        # One guest stays put in the eastbound lane. A solo walker should
        # turn west even when there is a free destination beyond the guest.
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("park(0,42.5,100/3); park(1,50,100/3)")
        page.clock.fast_forward(590000)
        page.evaluate("park(1,50,100/3)")
        page.emulate_media(reduced_motion="no-preference")
        page.clock.fast_forward(12000)
        expect(scene.locator('.of-walking[data-activity="Walking along the shore"]')).to_have_count(1)
        page.clock.fast_forward(640)
        (x, y), (u, v) = page.evaluate("positions()")
        assert x < 42.5 and u == 50 and abs(v-y) < .1
        assert not errors
        browser.close()


def test_beach_stops_and_boarding(office_server, monkeypatch):
    check_beach_stops_and_boarding(office_server, monkeypatch, "chromium")


def check_beach_stops_and_boarding(office_server, monkeypatch, engine):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (ana, ben) = office_server
    floor = of.floor
    ids = (ana, ben, 100)

    def roster(conn):
        base = floor(conn)[0]
        return [dict(base, id=uid, name=f"Guest {uid}", kind="rabbit", stage=7) for uid in ids]

    monkeypatch.setattr(of, "floor", roster)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: dict.fromkeys(ids, "leave"))
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 700}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script(FLOOR_MOVES + """
            Object.defineProperty(navigator,'hardwareConcurrency',{value:8});
            Object.defineProperty(navigator,'deviceMemory',{value:8});
        """)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.clock.install(time="2026-12-07T04:00:00Z")
        page.clock.pause_at("2026-12-07T04:01:00Z")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.locator('[data-scale="fit"]').tap()
        page.mouse.move(1, 1)
        scene = page.locator("#of-scene-leave")
        me = scene.locator(".of-mate.me")
        guest = scene.locator(f'.of-mate[data-id="{ben}"]')
        page.evaluate("""ids => {
            Math.random = () => .5;
            window.visit = (i,x,y,item) => receive({type:'move', id:ids[i], spot:'beach', point:{x,y}, item});
            visit(0,25,73); visit(1,40,67); visit(2,52.5,67);
        }""", ids)
        page.emulate_media(reduced_motion="no-preference")
        page.clock.fast_forward(6600)
        expect(me).to_have_attribute("data-motion", "idle-palm")
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("visit(0,30,47,'bbq')")
        # Expire the manual walking hold. The other two can gather beside
        # the stall, without occupying the diner or covering the grill.
        page.clock.fast_forward(601200)
        expect(scene.locator('[data-activity="Chatting"]')).to_have_count(2)
        speech = scene.locator('[data-speaking] .of-small-talk')
        expect(speech).to_have_text("Smells good!")
        grill = scene.locator('.beach-landmark[data-item="bbq"]').bounding_box()
        label = speech.bounding_box()
        assert label["y"] >= grill["y"] + grill["height"]
        pot = scene.locator('.of-item[data-item="coffee"]').bounding_box()
        assert label["x"] + label["width"] < pot["x"] + pot["width"]/2 or label["x"] > pot["x"] + pot["width"]/2
        expect(me).to_have_attribute("data-using", "bbq")
        for button in (me, scene.locator('.beach-landmark[data-item="bbq"]')):
            assert button.evaluate("""el => {
                const r = el.getBoundingClientRect();
                return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            }""")

        # A real claim takes priority over a local rest in the shade.
        page.evaluate("visit(1,27.5,67); visit(2,64,54,'chair')")
        page.clock.fast_forward(601200)
        expect(guest).to_have_attribute("data-ambient", "umbrella-mat")
        expect(guest).to_have_attribute("data-using", "umbrella-mat")
        page.evaluate("visit(0,24,59,'umbrella-mat')")
        expect(me).to_have_attribute("data-using", "umbrella-mat")
        expect(guest).not_to_have_attribute("data-ambient", "umbrella-mat")
        assert guest.get_attribute("data-activity") is None

        # Walk to the painted boat, settle in the hull, then paddle out.
        page.evaluate("visit(0,27.5,33)")
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("visit(0,23,32,'kayak')")
        page.clock.fast_forward(480)
        expect(me).to_have_class(re.compile(r"\bof-walking\b"))
        assert me.get_attribute("data-afloat") is None
        cancel = scene.get_by_role("button", name="Cancel launch")
        expect(cancel).to_have_text("×")
        page.clock.fast_forward(3000)
        expect(me).to_have_attribute("data-boarding", "")
        expect(me.locator(".beach-boat").first).to_be_visible()
        expect(scene.get_by_role("button", name="Return to shore")).to_be_visible()
        assert me.get_attribute("data-paddling") is None
        assert me.evaluate("el => el.style.getPropertyValue('--x')") == "16%"
        page.clock.fast_forward(900)
        expect(me).to_have_attribute("data-paddling", "")
        assert me.get_attribute("data-boarding") is None
        position = me.evaluate("el => parseFloat(el.style.getPropertyValue('--y'))")
        assert position < 30
        page.evaluate("visit(0,23,32,'kayak')")  # The live stream replays its claim.
        page.clock.fast_forward(600)
        assert me.evaluate("el => parseFloat(el.style.getPropertyValue('--y'))") < position
        page.evaluate("visit(0,23,32)")
        page.clock.fast_forward(4000)
        assert me.get_attribute("data-afloat") is None
        assert me.evaluate("el => el.style.getPropertyValue('--x')") == "23%"
        # Return during the boarding pause. No late paddle may restart.
        page.evaluate("visit(0,23,32,'kayak')")
        page.clock.fast_forward(3000)
        expect(me).to_have_attribute("data-boarding", "")
        page.evaluate("visit(0,23,32)")
        page.clock.fast_forward(5000)
        expect(scene.locator("[data-afloat],[data-boarding],[data-paddling]")).to_have_count(0)
        assert me.evaluate("el => el.style.getPropertyValue('--x')") == "23%"
        assert not errors
        browser.close()


def test_beach_landmarks_in_mobile_fullscreen(office_server):
    check_beach_landmarks_in_mobile_fullscreen(office_server, "chromium")


def check_beach_landmarks_in_mobile_fullscreen(office_server, engine):
    from io import BytesIO
    from PIL import Image
    from playwright.sync_api import sync_playwright, expect
    origin, cookies, _ = office_server
    with sync_playwright() as p:
        browser = getattr(p, engine).launch()
        ctx = browser.new_context(**p.devices["iPhone 13"],
                                  reduced_motion="reduce", timezone_id="America/New_York")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.locator('[data-scale="fit"]').tap()
        beach = page.locator(".of-scene-leave")
        own = beach.locator(".of-mate.me")
        mat = beach.locator('.beach-landmark[data-item="mat"]')
        mat.tap()
        beach.get_by_role("button", name="Wear hat", exact=True).tap()
        expect(own).to_have_attribute("data-sunhat", "")
        mat.tap()
        beach.get_by_role("button", name="Lie down", exact=True).tap()
        expect(own).to_have_attribute("data-using", "mat")
        for item, leave in (("bbq", "Finish meal"), ("treehouse", "Climb down"), ("kayak", "Return to shore")):
            page.wait_for_timeout(300)  # Shared movement cooldown
            beach.locator(f'.beach-landmark[data-item="{item}"]').tap()
            expect(own).to_have_attribute("data-using", item)
            if item == "kayak":
                sea = beach.locator(".beach-sea")
                hull = own.locator(".beach-boat:not(.beach-rim)")
                rider = own.locator(".avwrap")
                rim = own.locator(".beach-rim")
                layers = [int(el.evaluate("e => getComputedStyle(e).zIndex")) for el in (hull, rider, rim)]
                assert layers[0] < layers[1] < layers[2]
                expect(own.locator(".beach-paddle")).to_be_visible()
                box = sea.bounding_box()
                assert box["height"] >= box["width"] * .45
                before = own.get_attribute("style")
                sea.tap(position={"x":box["width"]*.55, "y":box["height"]*.24})
                assert own.get_attribute("style") == before  # Sky taps leave the kayak in place.
                sea.tap(position={"x":box["width"]*.5, "y":box["height"]*.7})
                assert float(own.evaluate("el => el.style.getPropertyValue('--y').slice(0,-1)")) < 0
                sea.tap(position={"x":box["width"]*.62, "y":box["height"]*.56})
                expect(hull).to_be_visible()
                far_width = hull.bounding_box()["width"]
                assert far_width >= 14
                # Count painted hull pixels over open water. The presence dot alone
                # can survive a collapsed seat in WebKit.
                frame = Image.open(BytesIO(hull.screenshot(scale="css"))).convert("RGB")
                golden = sum(r > 150 and g > 80 and r > b * 1.6 and g > b * 1.3
                             for r, g, b in frame.getdata())
                assert golden > .06 * frame.width * frame.height
                floor = beach.locator(".of-map")
                land = floor.bounding_box()
                floor.tap(position={"x":land["width"]*.53, "y":land["height"]*.19})
                assert hull.bounding_box()["width"] > 3 * far_width
                expect(own).to_have_attribute("data-using", "kayak")
            page.wait_for_timeout(300)
            beach.get_by_role("button", name=leave, exact=True).tap()
            expect(own).not_to_have_attribute("data-item", item)
        expect(own).to_have_attribute("data-sunhat", "")
        # In landscape, fit the sand below one row of controls. The whole
        # bay is one zoom step away and opens automatically for kayaking.
        page.set_viewport_size({"width": 844, "height": 390})
        frame = beach.locator(".beach-frame")
        expect(floor).to_be_in_viewport(ratio=.99)
        expect(frame).not_to_be_in_viewport(ratio=.95)
        assert floor.bounding_box()["width"] > 440
        page.locator('[data-scale="down"]').tap()
        expect(frame).to_be_in_viewport(ratio=.99)
        page.locator('[data-scale="fit"]').tap()
        expect(frame).not_to_be_in_viewport(ratio=.95)
        page.wait_for_timeout(300)
        beach.locator('.beach-landmark[data-item="kayak"]').tap()
        expect(own).to_have_attribute("data-using", "kayak")
        expect(frame).to_be_in_viewport(ratio=.99)
        page.wait_for_timeout(300)
        beach.get_by_role("button", name="Return to shore", exact=True).tap()
        expect(own).not_to_have_attribute("data-item", "kayak")
        expect(frame).not_to_be_in_viewport(ratio=.95)
        expect(floor).to_be_in_viewport(ratio=.99)
        # Check daylight, dusk, night and the next dawn from a non-Philippine browser.
        for instant, phase in (("2026-12-08T04:00:00Z", "day"), ("2026-12-08T09:15:00Z", "gold"),
                               ("2026-12-08T14:00:00Z", "night"), ("2026-12-08T22:30:00Z", "gold")):
            page.clock.set_fixed_time(instant)
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            night, gold = beach.evaluate("""el => ['--night','--gold'].map(
                prop => Number(el.style.getPropertyValue(prop)))""")
            expect(beach.locator(".beach-sea")).to_have_attribute("data-sky-body", "moon" if phase == "night" else "sun")
            assert beach.locator(".beach-sky").evaluate("""c => {
                const pixels = c.getContext('2d').getImageData(0,0,c.width,c.height/2).data;
                return pixels.some((v,i) => i%4 === 3 && v > 200);
            }""")
            if phase == "day":
                assert night == gold == 0
            elif phase == "night":
                assert night > .5 and gold == 0
            else:
                assert gold > .1
        browser.close()


def test_beach_spacing(office_server, monkeypatch, tmp_path):
    check_beach_spacing(office_server, monkeypatch, tmp_path, "chromium")


def check_beach_spacing(office_server, monkeypatch, tmp_path, engine):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (ana, _) = office_server
    floor = of.floor
    ids = [ana, *range(100, 124)]

    def beach_roster(conn):
        base = next(p for p in floor(conn) if p["id"] == ana)
        guests = [dict(base, id=i, name="Ana" if i == ana else f"Guest {i}", stage=7,
                       kind=("rabbit", "cat", "owl", "bird", "dog")[j % 5])
                  for j, i in enumerate(ids[:count])]
        return guests[1:] + guests[:1]  # The viewer need not come first in the list.

    monkeypatch.setattr(of, "floor", beach_roster)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: dict.fromkeys(ids, "leave"))
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        # Start Fill well above the 40rem boundary, including WebKit rounding.
        ctx = browser.new_context(viewport={"width": 390, "height": 900}, reduced_motion="reduce",
                                  timezone_id="Asia/Manila")
        ctx.add_cookies([cookies[0]])
        for count in (8, 9, 12, 25):
            page = ctx.new_page()
            page.clock.install(time="2026-12-07T04:00:00Z")
            page.clock.pause_at("2026-12-07T04:01:00Z")
            page.goto(origin + "/office")
            enter_home_scene(page)
            page.mouse.move(1, 1)
            scene = page.locator("#of-scene-leave")
            expect(scene.locator(".of-mate.me .of-name")).to_be_visible()
            expect(scene.locator(".of-name:visible")).to_have_count(count if count <= 8 else 1)
            for mode in ("fill", "fit", "desktop"):
                if mode == "fit":
                    page.locator('[data-scale="fit"]').click()
                    # Wider system fonts can push the last control to a second row.
                    if count == 8:
                        page.add_style_tag(content=".of-controls button { letter-spacing:1px; }")
                    for width in (390, 320):
                        page.set_viewport_size({"width": width, "height": 844})
                        expect(scene.locator(".of-map")).to_have_css("width", f"{width}px")
                        expect(scene.locator(".of-name:visible")).to_have_count(1)
                        expect(scene.locator(".me .of-name")).to_be_visible()
                        blocked = scene.evaluate("""scene => [...scene.querySelectorAll('.of-item, .of-mate')].filter(el => {
                            const r = (el.querySelector('.of-seat') || el).getBoundingClientRect();
                            return !el.contains(document.elementFromPoint(r.left+r.width/2, r.top+r.height/2));
                        }).map(el => el.dataset.item || el.dataset.id)""")
                        assert not blocked, (count, width, blocked)
                        controls = page.locator(".of-controls button:visible").evaluate_all("""buttons =>
                            buttons.map(button => {
                                const {left, right, top} = button.getBoundingClientRect();
                                return [left, right, top];
                            })""")
                        assert len({top for _, _, top in controls}) == 1, (width, controls)
                        assert all(0 <= left < right <= width for left, right, _ in controls), (width, controls)
                    page.set_viewport_size({"width": 390, "height": 844})
                    expect(scene.locator(".of-map")).to_have_css("width", "390px")
                if mode == "desktop":
                    page.set_viewport_size({"width": 1280, "height": 844})
                    expect(scene.locator(".of-name:visible")).to_have_count(count if count <= 8 else 1)
                metrics = scene.evaluate("""scene => {
                    const rect = e => e.getBoundingClientRect();
                    const map = rect(scene.querySelector('.of-map'));
                    const target = scene.querySelectorAll('.of-mate').length > 12 ?
                        Math.max(32, Math.min(70.4, map.width*.075)) :
                        Math.max(43.2, Math.min(83.2, map.width*.1));
                    const mates = [...scene.querySelectorAll('.of-mate')];
                    const art = mates.map(el => rect(el.querySelector('.of-seat')));
                    const errors = mates.map((el,i) => {
                        const tap = rect(el), a = art[i];
                        return Math.max(Math.abs(tap.width-target), Math.abs(tap.height-target*7/6),
                            Math.abs(a.width-(mates.length >= 25 ? Math.max(26,target*.76) : Math.max(29,target*.8))),
                            Math.abs(a.top+.88*a.height-tap.top-.88*tap.height));
                    });
                    const pairs = art.reduce((sum,a,i) => sum + art.slice(i+1).filter(b =>
                        b.left < a.right && a.left < b.right && b.top < a.bottom && a.top < b.bottom).length,0);
                    return {error:Math.max(...errors), pairs, width:map.width, art:art[0].width};
                }""")
                page.screenshot(path=tmp_path / f"beach-{count}-{mode}.png")
                assert metrics["error"] < 1, metrics
                assert metrics["pairs"] <= (8 if count == 25 else 1), metrics
            if count == 8:
                page.clock.set_fixed_time("2026-12-07T13:00:00Z")
                page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
                page.clock.run_for(50)
                expect(page.locator("#of-room")).to_have_attribute("data-time", "night")
                assert scene.locator(".of-map").evaluate("el => getComputedStyle(el,'::before').opacity") == "1"
                expect(scene.locator(".beach-sea")).to_have_attribute("data-sky-body", "moon")
            if count > 8:
                guest = scene.locator(".of-mate:not(.me)").first
                guest.hover()
                expect(guest.locator(".of-name")).to_be_visible()
            page.close()
        browser.close()


def test_beach_bbq_diner_has_clear_space_in_a_crowd(office_server, monkeypatch, tmp_path):
    from playwright.sync_api import expect, sync_playwright
    import storage as st

    origin, cookies, (ana, _) = office_server
    floor = of.floor
    extras = range(100, 125)

    def beach_roster(conn):
        diner = dict(next(p for p in floor(conn) if p["id"] == ana), kind="rabbit", stage=4)
        return [diner, *(dict(diner, id=i, name=f"Guest {i}", stage=1) for i in extras)]

    monkeypatch.setattr(of, "floor", beach_roster)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: dict.fromkeys([ana, *extras], "leave"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(**pw.devices["iPhone 13"], reduced_motion="reduce")
        context.add_cookies([cookies[0]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.clock.set_fixed_time("2026-12-08T04:00:00Z")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.get_by_role("button", name="Fit floor", exact=True).tap()
        scene = page.locator(".of-scene-leave.crowded")
        grill = scene.locator('.beach-landmark[data-item="bbq"]')
        diner = scene.locator(".of-mate.me")
        grill.tap()
        expect(diner).to_have_attribute("data-using", "bbq")
        for view in ("fit", "zoom"):
            if view == "zoom":
                for _ in range(3):
                    page.locator('#of-viewer [data-scale="up"]').tap()
                diner.evaluate("""el => {
                    const camera = el.closest('.of-camera');
                    const stall = camera.querySelector('.beach-landmark[data-item="bbq"]').getBoundingClientRect();
                    const guest = el.getBoundingClientRect(), view = camera.getBoundingClientRect();
                    camera.scrollBy((guest.left + stall.right - view.left - view.right)/2,
                                    (guest.top + stall.bottom - view.top - view.bottom)/2);
                }""")
            expect(diner).to_be_in_viewport(ratio=1)
            expect(grill).to_be_in_viewport(ratio=1)
            assert diner.evaluate("""el => {
                const r = el.getBoundingClientRect();
                return el.contains(document.elementFromPoint(r.left+r.width/2, r.top+r.height/2));
            }""")
            grill_box = grill.bounding_box()
            for part in (".avwrap", ".beach-skewer"):
                box = diner.locator(part).bounding_box()
                assert box["width"] > 0 and box["x"] + box["width"] < grill_box["x"]
            name = diner.locator(".of-name").bounding_box()
            finish = grill.locator(".beach-exit").bounding_box()
            assert finish["y"] + finish["height"] < name["y"]
            page.screenshot(path=tmp_path / f"bbq-{view}.png", scale="css")
        scene.get_by_role("button", name="Finish meal").tap()
        expect(diner).not_to_have_attribute("data-item", "bbq")
        expect(diner.locator(".beach-skewer")).to_be_hidden()
        browser.close()


def test_beach_skin_light_and_dolphins_on_mobile(office_server, monkeypatch, tmp_path):
    from io import BytesIO
    from PIL import Image, ImageStat
    from playwright.sync_api import expect, sync_playwright

    origin, cookies, (ana, _) = office_server
    monkeypatch.setattr(of, "equipped_players", lambda conn: [ana])
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(**pw.devices["iPhone 13"], reduced_motion="reduce",
                                      timezone_id="America/New_York")
        context.add_cookies([cookies[0]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        brightness = {}
        for phase, utc in (("day", "04"), ("night", "14")):
            page.clock.set_fixed_time(f"2026-12-08T{utc}:00:00Z")
            page.goto(origin + "/office")
            enter_home_scene(page)
            page.get_by_role("button", name="Fit floor", exact=True).tap()
            scene = page.locator(".of-scene-leave")
            wearer = scene.locator(".christmas-outfit.me")
            expect(wearer).to_be_visible()
            assert wearer.evaluate("el => +getComputedStyle(el,'::after').opacity") == (phase == "night")
            canvas = scene.locator(".beach-dolphins")
            # A held frame shows two whole dolphins mid-leap, even with motion reduced:
            # solid outline, back and underside pixels on each half of the bay.
            tones = page.wait_for_function("""el => {
                const {data} = el.getContext('2d').getImageData(0,0,el.width,el.height);
                const count = [0,0], colours = [new Set(), new Set()];
                let light = 0, solid = 0;
                for (let i=0; i<data.length; i+=4) {
                    if (data[i+3] !== 255) continue;
                    const half = Number((i/4) % el.width >= el.width/2);
                    count[half]++;
                    colours[half].add(data.slice(i, i+3).join());
                    light += data[i] + data[i+1] + data[i+2]; solid++;
                }
                return count.every(n => n > 40) && colours.every(c => c.size >= 3) && light / solid / 3;
            }""", arg=canvas.element_handle()).json_value()
            brightness[phase] = tones
            page.screenshot(path=tmp_path / f"beach-{phase}.png", scale="css")
        assert brightness["night"] < brightness["day"] * .6  # moonlit silhouettes
        # Sample the map just outside the body before and after a live unequip.
        bounds = wearer.bounding_box()
        clip = {"x":bounds["x"]-7, "y":bounds["y"]+bounds["height"]*.55, "width":5, "height":5}

        def ground_light():
            pixels = Image.open(BytesIO(page.screenshot(clip=clip, scale="css"))).convert("L")
            return ImageStat.Stat(pixels).mean[0]

        lit = ground_light()
        page.locator(".of-mate.me").evaluate("""async () => {
            const response = await fetch('/office/skin', {method:'POST', headers:{'Content-Type':'application/json'},
                body:JSON.stringify({equipped:false})});
            if (!response.ok) throw Error('Could not remove skin');
        }""")
        expect(scene.locator(".of-mate.me")).not_to_have_class(re.compile("christmas-outfit"))
        assert lit > ground_light() + 12
        browser.close()


def test_santas_night_flight_at_phone_zoom(office_server, tmp_path):
    from playwright.sync_api import expect, sync_playwright

    origin, cookies, _ = office_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(**pw.devices["iPhone 13"], reduced_motion="reduce")
        context.add_cookies([cookies[0]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.clock.set_fixed_time("2026-12-08T14:00:00Z")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.get_by_role("button", name="Fit floor", exact=True).tap()
        sea = page.locator(".beach-sea")
        sled = sea.locator(".beach-sleigh")
        expect(sea).to_have_attribute("data-sky-body", "moon")
        expect(sled).to_be_visible()
        train = sea.locator(".beach-sleigh-train")
        counter = train.locator(".beach-countdown-days")
        expect(counter).to_have_text("17 days")
        expect(train).to_have_css("animation-name", "none")
        art_width = sled.evaluate("""async el => {
            const url = getComputedStyle(el).backgroundImage.slice(5,-2);
            const image = new Image();
            image.src = url;
            await image.decode();
            return image.naturalWidth;
        }""")
        for view in ("fit", "zoom"):
            if view == "zoom":
                for _ in range(2):
                    page.locator('#of-viewer [data-scale="up"]').tap()
                train.evaluate("el => el.scrollIntoView({block:'center', inline:'center'})")
            box, bay = sled.bounding_box(), sea.bounding_box()
            assert bay["y"] <= box["y"] < box["y"] + box["height"] < bay["y"] + bay["height"]*.40
            assert box["width"] < bay["width"] * .20
            cloth = train.locator(".beach-countdown").bounding_box()
            assert abs(cloth["x"] + cloth["width"] - box["x"]) < box["width"]*.04
            if view == "zoom":
                assert box["width"] > 150 and cloth["width"] > 120
            assert art_width >= box["width"] * page.evaluate("devicePixelRatio")
            page.screenshot(path=tmp_path / f"santa-{view}.png", scale="css")
        page.emulate_media(reduced_motion="no-preference")
        start = sled.evaluate("el => el.getBoundingClientRect().x")
        page.wait_for_function("([el,x]) => el.getBoundingClientRect().x > x + 12",
                               arg=[sled.element_handle(), start])
        for instant, expected in (("2026-12-24T15:59:00Z", "1 day"),
                                  ("2026-12-24T16:00:00Z", "Christmas"),
                                  ("2026-12-25T16:00:00Z", "364 days"),
                                  ("2027-12-25T16:00:00Z", "365 days")):
            page.clock.set_fixed_time(instant)
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            expect(counter).to_have_text(expected)
            expect(sea).to_have_attribute("aria-label", re.compile(expected))
        page.clock.set_fixed_time("2026-12-09T04:00:00Z")
        page.reload()
        expect(sea).to_have_attribute("data-sky-body", "sun")
        expect(sled).to_be_hidden()
        browser.close()


def test_fireworks_on_an_ordinary_night(office_server, tmp_path):
    from playwright.sync_api import expect, sync_playwright

    origin, cookies, _ = office_server
    sky_lit = """el => {
        const {data} = el.getContext('2d').getImageData(0,0,el.width,Math.round(el.height*.5));
        return data.some((v,i) => i%4 === 3 && v > 120);
    }"""
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(**pw.devices["iPhone 13"], reduced_motion="no-preference")
        context.add_cookies([cookies[0]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.clock.set_fixed_time("2026-12-09T04:00:00Z")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.get_by_role("button", name="Fit floor", exact=True).tap()
        sea = page.locator(".beach-sea")
        show = sea.locator(".beach-fireworks")
        expect(sea).to_have_attribute("data-sky-body", "sun")
        expect(show).to_be_hidden()
        page.clock.set_fixed_time("2026-12-08T14:00:00Z")
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(sea).to_have_attribute("data-sky-body", "moon")
        expect(show).to_be_visible()
        expect(show).to_have_attribute("data-show", "night")
        page.wait_for_function(sky_lit, arg=show.element_handle(), timeout=15000)
        # A tap on the sky sends up a shell where the person tapped.
        box = sea.bounding_box()
        sea.tap(position={"x": box["width"] * .8, "y": box["height"] * .2})
        page.wait_for_function("""el => {
            const {data, width} = el.getContext('2d').getImageData(0,0,el.width,el.height*.55);
            for (let i=3; i<data.length; i+=4) if (data[i] > 120 && (i>>2) % width > width*.62) return true;
            return false;
        }""", arg=show.element_handle())
        page.wait_for_timeout(1200)
        page.screenshot(path=tmp_path / "night-fireworks.png", scale="css")
        page.emulate_media(reduced_motion="reduce")
        expect(show).to_be_hidden()
        browser.close()


@pytest.mark.parametrize(("setting", "scene"), [
    ("office", "office"), ("wfh", "cafe"), ("field", "field"), ("leave", "leave"),
])
def test_offline_roster_mingles_without_live_messages(office_server, monkeypatch, setting, scene, tmp_path):
    from playwright.sync_api import sync_playwright
    import storage as st

    origin, cookies, _ = office_server
    floor = of.floor
    ids = range(100, 120)
    def roster(conn):
        base = floor(conn)[0]
        return [dict(base, id=i, kind=("cat", "rabbit", "dog", "bat")[i % 4]) for i in ids]

    monkeypatch.setattr(of, "floor", roster)
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: dict.fromkeys(ids, setting))
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_cookies([cookies[0]])
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T08:14:00")
        page.goto(origin + "/office")
        page.locator(f'#of-destinations [data-scene="{scene}"]').click()
        panel = page.locator(f"#of-scene-{scene}")
        if scene == "office":
            page.locator('[data-scale="fit"]').click()
        panel.evaluate("""el => {
            window.speakers = new Set();
            new MutationObserver(records => {
                for (const r of records) if (r.target.hasAttribute('data-speaking'))
                    speakers.add(r.target.dataset.id);
            }).observe(el, {subtree:true, attributes:true, attributeFilter:['data-speaking']});
        }""")
        for _ in range(12):
            page.clock.run_for(10000)
            if page.evaluate("speakers.size >= 2") and (
                scene != "office" or panel.locator('[data-chat-facing]').count() >= 3
            ):
                break
        assert page.evaluate("speakers.size >= 2")
        if scene == "office":
            assert panel.locator('[data-chat-facing]').count() >= 3
            assert panel.locator('[data-speaking] .of-small-talk').first.inner_text() != "•••"
            panel.locator(".of-map").screenshot(path=tmp_path / "office-conversation.png")
        assert panel.locator('.of-mate[data-state="offline"]').count() == len(ids)
        assert panel.locator(".of-bubble").count() == 0
        browser.close()


def test_someone_in_the_beach_chair_can_still_be_tapped(office_server):
    """The beach chair is drawn in front of its occupant, and stays tappable; their head stays clear."""
    from playwright.sync_api import sync_playwright
    origin, cookies, (ana, ben) = office_server
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}); ctx.add_cookies([cookies[1]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page(); page.goto(origin + "/office")
        page.click('#of-destinations [data-scene="leave"]')
        # Seat Ana in the chair, as the idle routine does at random.
        reaches = page.evaluate("""ana => {
          const chair = document.querySelector('.of-scene-leave .of-item[data-item="chair"]');
          const mate = document.querySelector(`.of-scene-leave .of-mate[data-id="${ana}"]`);
          mate.dataset.ambient = 'chair'; mate.dataset.using = 'chair'; mate.dataset.pose = 'lookout';
          mate.style.setProperty('--x', chair.dataset.x + '%'); mate.style.setProperty('--y', chair.dataset.y + '%');
          mate.style.setProperty('--depth', String(Math.round(Number(chair.dataset.y))));
          mate.scrollIntoView({block:'center', inline:'center'});
          const box = mate.getBoundingClientRect();
          const seat = chair.getBoundingClientRect();
          const head = mate.contains(document.elementFromPoint(box.left + box.width/2, box.top + box.height*0.2));
          const free = chair.contains(document.elementFromPoint(seat.left + seat.width/2, seat.top + seat.height/2));
          return head && free;
        }""", ana)
        assert reaches
        browser.close()


def test_a_person_and_a_parol_on_the_same_spot_both_stay_tappable(office_server):
    """The small lantern is drawn over a person on its spot; the person's head stays clear.

    Stacking people over lanterns hid whole lanterns (the parol hunt failed), and
    lanterns over people hid a person's middle (a centre tap failed). Small on top,
    with the head clear, keeps both reachable.
    """
    from playwright.sync_api import sync_playwright
    origin, cookies, (ana, ben) = office_server
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}); ctx.add_cookies([cookies[1]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page(); page.goto(origin + "/office")
        page.click('#of-destinations [data-scene="office"]')
        blocked = page.evaluate("""() => {
          const first = document.querySelector('.of-parol:not([hidden])');
          const scene = first.closest('.of-scene') || document;
          const mate = [...scene.querySelectorAll('.of-mate')].find(m => m.getBoundingClientRect().width > 0);
          const blocked = [];
          for (const parol of document.querySelectorAll('.of-parol:not([hidden])')) {
            mate.style.setProperty('--x', parol.dataset.x + '%'); mate.style.setProperty('--y', parol.dataset.y + '%');
            mate.style.setProperty('--depth', String(Math.round(Number(parol.dataset.y))));
            mate.scrollIntoView({block:'center', inline:'center'});
            const a = mate.getBoundingClientRect(), b = parol.getBoundingClientRect();
            if (!parol.contains(document.elementFromPoint(b.left + b.width/2, b.top + b.height/2))) blocked.push(parol.dataset.parol + ' lantern');
            if (!mate.contains(document.elementFromPoint(a.left + a.width/2, a.top + a.height*0.2))) blocked.push(parol.dataset.parol + ' head');
          }
          return blocked;
        }""")
        assert blocked == []
        browser.close()


def test_garden_scales_art_inside_the_original_tap_area(office_server, monkeypatch, tmp_path):
    check_garden_spacing(office_server, monkeypatch, tmp_path, "chromium")


def check_garden_spacing(office_server, monkeypatch, tmp_path, engine):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies, (_, ben) = office_server
    floor = of.floor

    def roster(conn):
        base = floor(conn)[0]
        return [dict(base, id=i, name="Ben" if i == ben else f"Guest {i}", stage=7,
                     kind=("cat", "rabbit", "bird", "owl", "dog")[i % 5])
                for i in [ben, *range(100, 124)]]

    monkeypatch.setattr(of, "floor", roster)
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(reduced_motion="reduce", viewport={"width": 390, "height": 844})
        ctx.add_cookies([cookies[1]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T08:14:00")
        page.clock.pause_at("2026-12-07T08:14:01")
        page.goto(origin + "/office")
        enter_home_scene(page)
        page.mouse.move(1, 1)  # Keep hover away from companions while checking default labels.
        panel = page.locator("#of-scene-office")
        me = panel.locator(".of-mate.me")
        expect(me.locator(".of-name")).to_be_visible()
        expect(panel.locator(".of-mate:not(.me) .of-name:visible")).to_have_count(0)
        expect(panel.locator('[data-spot="desks"] .of-mate')).to_have_count(11)
        for width in (390, 1280):
            page.set_viewport_size({"width": width, "height": 844})
            assert panel.locator(".of-mate").evaluate_all("""els => els.every(el => {
                const map = el.closest('.of-map').getBoundingClientRect();
                const tap = el.getBoundingClientRect(), art = el.querySelector('.of-seat').getBoundingClientRect();
                return Math.abs(tap.width / map.width - .086) < .001 &&
                    Math.abs(art.width / tap.width - .76) < .001 &&
                    Math.abs(art.top + .88 * art.height - tap.top - .88 * tap.height) < 1;
            })""")
            page.screenshot(path=tmp_path / f"garden-{width}.png")
        # Force a desk-time routine with more companions than computers.
        # Those who miss a seat should not all converge on the same aisle.
        page.evaluate("Math.random = () => .5")
        page.clock.run_for(16000)
        assert panel.locator('[data-using^="computer"]').count() == 4
        assert panel.locator('[data-spot="desks"] .of-mate').count() <= 15
        page.screenshot(path=tmp_path / "garden-working.png")
        browser.close()


def test_companions_keep_their_size_when_seated_and_zoomed(office_server):
    """A companion on the sofa or at the coffee bar is no larger than it is standing, also zoomed in
    (owner report, December 16, 2026: a reading companion covered the whole sofa)."""
    from playwright.sync_api import sync_playwright, expect

    origin, cookies, _ = office_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.goto(origin + "/office")
        page.locator('#of-destinations [data-scene="office"]').tap()
        panel = page.locator("#of-scene-office")
        me = panel.locator(".of-mate.me")
        share = "el => el.getBoundingClientRect().width / el.closest('.of-map').getBoundingClientRect().width"
        standing = me.evaluate(share)
        for item in ("sofa-right", "coffee"):
            panel.locator(f'button.of-item[data-item="{item}"]').tap(timeout=4500)
            expect(me).to_have_attribute("data-using", item)
            assert me.evaluate(share) <= standing + .005
            assert me.locator(".of-seat").bounding_box()["width"] == pytest.approx(me.bounding_box()["width"], abs=1)
            time.sleep(.27)  # Independent taps must clear the movement throttle.
        page.locator('[data-scale="up"]').click()
        page.locator('[data-scale="up"]').click()
        assert me.evaluate(share) <= standing + .005


def test_wellness_panel_fields_are_readable_in_dark_mode(office_server):
    """Spot feedback #240: in dark mode the gym panel's fields took the browser's dark grey and kept the cream
    card's dark green text, so what to fill in could not be seen. Each field must read at 4.5:1 or better."""
    from playwright.sync_api import sync_playwright
    origin, cookies, _ = office_server

    def luminance(rgb):
        def channel(c):
            c = c / 255
            return c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
        r, g, b = (channel(int(x)) for x in rgb)
        return .2126 * r + .7152 * g + .0722 * b

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark", reduced_motion="reduce")
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.goto(origin + "/office")
        page.evaluate("document.documentElement.dataset.theme = 'dark'")
        page.evaluate("document.dispatchEvent(new Event('office-wellness'))")
        fields = page.locator('#of-wellness section[data-panel="wellness"] select')
        assert fields.count() >= 3
        for i in range(fields.count()):
            fg, bg = fields.nth(i).evaluate("""el => { const s = getComputedStyle(el);
                return [s.color, s.backgroundColor].map(c => c.match(/\\d+/g).slice(0, 3)); }""")
            hi, lo = sorted((luminance(fg), luminance(bg)), reverse=True)
            assert (hi + .05) / (lo + .05) >= 4.5, (i, fg, bg)
        browser.close()


def test_tapping_beside_a_card_closes_it_but_its_own_padding_does_not(office_server):
    """UX telemetry (December 2026): 116 taps landed on the person card's dialog and 34
    beside the gym panel, which had no tap-outside close. A tap beyond a card's edges
    closes it; a tap on its own blank padding keeps it open."""
    from playwright.sync_api import sync_playwright, expect
    origin, cookies, (ana, ben) = office_server
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pages = []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.goto(origin + "/office")
            pages.append(page)
        a = pages[0]
        a.click('#of-destinations [data-scene="office"]')
        a.locator("#of-tools").click()
        tap(a.locator(f'.of-mate[data-id="{ben}"]'))
        card = a.locator("#of-card")
        expect(card).to_be_visible()
        box = card.bounding_box()
        a.mouse.click(box["x"] + 3, box["y"] + box["height"] - 3)          # the card's own corner padding
        expect(card).to_be_visible()
        a.mouse.click(5, 5)                                                  # beyond its edges
        expect(card).to_be_hidden()

        a.evaluate("document.dispatchEvent(new Event('office-wellness'))")
        panel = a.locator("#of-wellness")
        expect(panel).to_be_visible()
        a.mouse.click(5, 5)
        expect(panel).to_be_hidden()
        browser.close()


@pytest.mark.parametrize("visitor", [False, True])
def test_tapping_a_building_on_the_map_goes_there(office_server, visitor):
    """UX telemetry (December 2026): 96 taps on the neighborhood map's artwork did
    nothing; only the small labels went anywhere. A tap near a place now goes there."""
    from playwright.sync_api import sync_playwright, expect
    origin, cookies, _ = office_server
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        ctx.add_cookies([cookies[0 if visitor else 1]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.goto(origin + "/office")
        label = page.locator('#of-destinations [data-scene="office"]')
        expect(label).to_be_visible()
        # the nearest point to the label that is plain artwork, no button or link
        x, y = page.evaluate("""() => {
            const pins = [...document.querySelectorAll('#of-destinations [data-scene]')];
            const r = document.querySelector('#of-destinations [data-scene="office"]').getBoundingClientRect();
            const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
            for (let d = 20; d < 80; d += 4) for (let a = 0; a < 360; a += 15) {
                const x = cx + d * Math.cos(a * Math.PI / 180), y = cy + d * Math.sin(a * Math.PI / 180);
                const el = document.elementFromPoint(x, y);
                const nearest = pins.map(p => { const b = p.getBoundingClientRect();
                    return [Math.hypot(x - b.left - b.width / 2, y - b.top - b.height / 2), p.dataset.scene]; })
                    .sort((m, n) => m[0] - n[0])[0][1];
                if (el && el.closest('#of-destinations') && !el.closest('button, a') && nearest === 'office') return [x, y];
            }
            return null; }""")
        page.mouse.click(x, y)
        expect(page.locator("#of-destinations")).to_be_hidden()
        expect(page.locator("#of-room")).to_have_attribute("data-scene", "office")
        # Ana is on the beach. She can look around the Office without
        # gaining a second companion or a follow control here.
        page.locator("#of-places-open").click()
        expect(page.locator("#of-me")).to_be_visible(visible=not visitor)
        expect(page.locator("#of-pin")).to_be_visible(visible=not visitor)
        expect(page.locator("#of-places [data-follow]")).to_have_count(0 if visitor else 1)
        page.locator("#of-show-people").click()
        expect(page.locator(".of-person strong", has_text="Ana")).to_have_count(0)
        expect(page.locator(".of-person strong", has_text="Ben")).to_have_count(1)
        page.locator("#of-show-places").click()
        page.locator("#of-places").get_by_role("button", name="Window").click()
        expect(page.locator('button[data-item="feeder"]')).to_be_in_viewport()
        browser.close()


def test_garden_guide_looks_before_acting(office_server, monkeypatch):
    check_garden_guide(office_server, monkeypatch, "chromium")


def check_garden_guide(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, ids):
        floor = page.locator("#of-scene-office .of-map")
        requests = []
        page.on("request", lambda req: requests.append(req) if req.url.endswith("/office/move") else None)
        page.evaluate("id => move(id,24.8,61,'computer-west')", ids[0])
        page.locator('[data-scale="fit"]').click()
        page.locator('.garden-jumps [data-landmark="pantry"]').click()
        wide = floor.bounding_box()["width"]
        page.locator("#of-places-open").click()
        page.locator('#of-places [data-landmark="water"]').click()
        assert floor.bounding_box()["width"] > wide
        expect(floor.locator(".of-mate.me")).to_have_attribute("data-using", "computer-west")
        assert not requests
        with page.expect_request("**/office/move"):
            page.get_by_role("button", name="Get water", exact=True).click()


def test_garden_reception_uses_companion_scores_and_existing_panels(office_server, monkeypatch):
    check_garden_reception(office_server, monkeypatch, "chromium")


def check_garden_reception(office_server, monkeypatch, engine):
    from playwright.sync_api import expect

    with office_furniture_page(office_server, monkeypatch, engine) as (page, _):
        board = page.locator("#garden-board")
        requests = []
        page.on("request", lambda req: requests.append(req.url) if req.url.endswith("/office/gym/weekly") else None)
        page.route("**/office/gym/weekly", lambda route: route.fulfill(json={
            "leaders": [{"rank": 1, "pet": "Tala <b>Sun</b>", "score": 52}]
        }))
        page.locator('[data-scale="fit"]').click()
        assert not requests
        page.locator("#garden-reception").click()
        expect(board.locator(".garden-leaders")).to_contain_text("Tala <b>Sun</b>")
        expect(board.locator(".garden-leaders b")).to_have_text("1")
        assert len(requests) == 1
        board.locator("summary").first.click()
        expect(board.locator("details p").first).to_be_visible()
        board.locator('[data-open="calendar"]').click()
        expect(board).to_be_hidden()
        panel = page.locator(".of-action-panel")
        expect(panel).to_have_attribute("data-active", "calendar")
        panel.locator("header button").click()
        page.locator("#of-places-open").click()
        page.locator("#of-places [data-reception]").click()
        board.locator('[data-open="booking"]').click()
        expect(panel).to_have_attribute("data-active", "booking")
