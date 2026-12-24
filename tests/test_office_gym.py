"""The gym room (office_gym.py, docs/OFFICE_GYM_PLAN.md, spot feedback #239): match rules, the routes, and a live
match in real browsers with someone watching."""
from __future__ import annotations

import socket
import threading
import time

import pytest

import office_floor as of
import office_gym as gym


@pytest.fixture(autouse=True)
def _empty_room():
    gym.reset()
    yield
    gym.reset()


def enter(uid, pet="Pet"):
    return gym.join(uid, {"pet": pet, "kind": "cat", "stage": 3})


# ---------------------------------------------------------------- match rules ---

def test_a_challenge_must_be_accepted_by_the_person_challenged():
    enter(1); enter(2); enter(3)
    assert gym.challenge(1, 2) is None
    assert gym.accept(3, 1) == "no_invite"                      # not theirs to accept
    assert gym.accept(2, 1) is None
    m = gym.match_state()
    assert (m["a"], m["b"], m["turn"], m["rally"]) == (1, 2, 2, 0)
    assert gym.challenge(3, 1) == "court_busy"                  # one match at a time; the rest watch


def test_only_the_player_whose_turn_it_is_can_hit_or_miss():
    enter(1); enter(2); gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    assert gym.hit(1, mid, 0, shot=1) == "not_your_turn"
    assert gym.hit(2, mid, 5, shot=1) == "stale"                         # an old rally number is refused
    assert gym.hit(2, mid, 0, shot=1) is None
    assert gym.match_state()["turn"] == 1 and gym.match_state()["rally"] == 1


def test_a_miss_scores_for_the_other_player_and_five_wins():
    enter(1); enter(2); gym.challenge(1, 2); gym.accept(2, 1)
    q = enter(3)                                                 # a spectator hears everything
    mid = gym.match_state()["id"]
    for i in range(gym.WIN_POINTS):
        gym._last_action.clear()
        assert gym.miss(2, mid, 0, shot=i + 1) is None
        if i < gym.WIN_POINTS - 1:
            assert gym.match_state()["score"] == {"1": i + 1, "2": 0}
    assert gym.match_state() is None
    events = [q.get_nowait()["type"] for _ in range(q.qsize())]
    assert events.count("point") == gym.WIN_POINTS - 1 and events[-1] == "match_end"


def test_victory_keeps_largest_deficit_through_a_live_comeback(monkeypatch):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    enter(1)
    enter(2)
    queue = enter(3)
    gym.challenge(1, 2)
    gym.accept(2, 1)
    mid = gym.match_state()["id"]
    # Player 2 goes down 0–3, then takes the serve and wins five in a row.
    for shot in range(1, 4):
        assert gym.miss(2, mid, 0, shot=shot) is None
    snapshot = gym.snapshot()["match"]
    assert snapshot["deficit"] == {"1": 0, "2": 3}
    assert gym.hit(2, mid, 0, shot=4) is None
    assert gym.miss(1, mid, 1, shot=5) is None
    for shot in range(6, 10):
        assert gym.miss(1, mid, 0, shot=shot) is None
    result = [queue.get_nowait() for _ in range(queue.qsize())][-1]
    assert result["type"] == "match_end" and result["winner"] == 2
    assert result["match"]["deficit"] == {"1": 2, "2": 3}
    assert snapshot["deficit"] == {"1": 0, "2": 3}
    gym.challenge(1, 2)
    gym.accept(2, 1)
    assert gym.match_state()["deficit"] == {"1": 0, "2": 0}


def test_leaving_the_room_ends_your_match_and_lapses_your_challenges():
    q1, q2 = enter(1), enter(2)
    enter(3)
    gym.challenge(3, 2)
    gym.challenge(1, 2); gym.accept(2, 1)
    gym.leave(1, q1)
    assert gym.match_state() is None and not gym.here(1)
    assert 3 in gym._invites                                     # 3's challenge to 2 still stands while 2 is here
    gym.leave(2, q2)
    assert 3 not in gym._invites                                 # and lapses when 2 leaves


def test_the_longest_rally_of_the_day_is_kept():
    enter(1); enter(2); gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    for rally, who in enumerate((2, 1, 2)):
        gym._last_action.clear()
        assert gym.hit(who, mid, rally, shot=rally + 1, day="2027-01-05") is None
    assert gym.snapshot()["best"] == {"day": "2027-01-05", "rally": 3, "by": [1, 2]}


def test_activities_are_from_the_list_and_players_stay_on_court():
    enter(1); enter(2)
    assert gym.set_activity(1, "workout:weights") is None
    assert gym.set_activity(1, "dance") == "activity"
    gym.challenge(1, 2); gym.accept(2, 1)
    assert gym.set_activity(2, "workout:stretch") == "in_match"


def test_the_room_shows_companions_never_names():
    enter(1, pet="Mingming")
    person = gym.snapshot()["people"][0]
    assert set(person) == {"id", "pet", "kind", "stage", "activity"}


# --------------------------------------------------------------------- routes ---

def test_routes_need_you_in_the_room(app_mod):
    from tests.conftest import _auth_client
    c = _auth_client(app_mod, "viewer")
    assert c.get("/office/gym").status_code == 200
    r = c.post("/office/gym/activity", json={"activity": "court"})
    assert r.status_code == 409 and "not in the gym" in r.json()["error"]


def test_the_floor_links_to_the_gym_and_invites_during_a_break(app_mod, monkeypatch):
    from tests.conftest import _auth_client
    c = _auth_client(app_mod, "viewer")
    html = c.get("/office").text
    assert 'href="/office/gym"' in html and "of-gym-invite" not in html
    assert 'href="/office/gym">Enter gym' in html
    real = of.today_extras
    import storage as st
    conn = st.connect(app_mod.DB)
    uid = st.get_admin_user(conn, "viewer@test.local")["id"]
    conn.close()

    def on_break(conn, viewer_id, now):
        out = real(conn, viewer_id, now)
        out["breaks"] = set(out["breaks"]) | {uid}
        return out
    monkeypatch.setattr(of, "today_extras", on_break)
    assert "Go to the gym room" in c.get("/office").text


# ------------------------------------------------------------- real browsers ---

@pytest.fixture()
def gym_server(app_mod):
    import auth
    import storage as st
    import uvicorn
    conn = st.connect(app_mod.DB)
    users = [st.get_admin_user(conn, n) for n in ("admin@test.local", "viewer@test.local", "encoder@test.local")]
    for u, (kind, pet) in zip(users, (("cat", "Mingming"), ("rabbit", "Clover"), ("plant", "Sprig"))):
        st.set_user_avatar(conn, u["id"], kind, pet)
    conn.commit(); conn.close()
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
    yield origin, cookies
    server.should_exit = True; thread.join(timeout=10); sock.close()


def _return_when_ready(page):
    page.wait_for_function("""() => { const z = document.getElementById('gy-window');
        if (!z || z.hidden) return false;
        const b = document.getElementById('gy-ball').getBoundingClientRect(), w = z.getBoundingClientRect();
        return b.top < w.bottom && b.bottom > w.top; }""", timeout=8000)
    page.click("#gy-hit")


def test_a_live_match_with_someone_watching(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844})
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        ana, ben, watcher = pages
        for page in pages:
            expect(page.locator("#gy-people li")).to_have_count(3, timeout=10000)
        expect(watcher.locator("#gy-people")).to_contain_text("Clover")
        expect(ana.locator("#gy-bleachers button")).to_have_count(2)
        ana.get_by_role("button", name="Challenge Clover").click()
        expect(ben.locator("#gy-invite")).to_contain_text("Mingming challenges you")
        ben.click("#gy-accept")
        expect(watcher.locator("#gy-status")).to_contain_text("are playing", timeout=5000)
        expect(watcher.locator("#gy-invite")).to_be_hidden()          # a challenge shows only to the one challenged
        expect(watcher.locator("#gy-people")).to_contain_text("On the court")
        expect(ben.locator("#gy-watchers")).to_have_text("1 watching")
        expect(watcher.locator("#gy-shots")).to_be_hidden()
        expect(watcher.locator("#gy-tactics")).to_be_hidden()
        ana.click('[data-choice="lob"]')
        expect(ana.locator("#gy-sideline")).to_be_hidden()
        watcher.click("#gy-cheer")
        expect(watcher.locator("#gy-cheer")).to_be_disabled()
        expect(ben.locator("#gy-cheers")).to_have_text("1")
        expect(ana.locator("#gy-applause")).to_contain_text("Sprig")
        ben.wait_for_function("() => document.querySelector('.gy-ready') !== null", timeout=4500)
        assert sum(gym.snapshot()["match"]["score"].values()) == 0
        ben.click("#gy-left")
        expect(ana.locator("#gy-window")).to_be_visible()
        assert ana.locator("#gy-window").evaluate("el => parseFloat(el.style.left)") > 50
        assert gym.snapshot()["match"]["lane"] == -1
        _return_when_ready(ana)
        expect(watcher.locator("#gy-rally")).to_have_text("2", timeout=5000)
        expect(ben.locator("#gy-hit")).to_have_text("Smash")
        expect(watcher.locator("#gy-flight-label")).to_have_text("Lob")
        assert gym.snapshot()["match"]["target"] == "high"
        quality = gym.snapshot()["match"]["quality"]
        for viewer in (ana, ben, watcher):
            expect(viewer.locator("#gy-court-panel")).to_have_attribute("data-quality", quality)
        # Ben lets the next one go: the point is Ana's, on every screen.
        expect(watcher.locator("#gy-top-score, #gy-bottom-score").filter(has_text="1")).to_have_count(1, timeout=8000)
        expect(ana.locator("#gy-status")).to_contain_text("Point to You", timeout=5000)
        ana.click("#gy-forfeit")
        expect(watcher.locator("#gy-winner")).to_contain_text("Clover wins", timeout=5000)
        expect(watcher.locator("#gy-rematch")).to_be_hidden()
        expect(watcher.locator("#gy-summary")).to_contain_text("Forfeit · Best rally 2 · 1 cheer")
        for player in pages:
            expect(player.locator("#gy-victory")).to_be_hidden()
        expect(watcher.locator("#gy-playback")).to_be_hidden()
        expect(watcher.locator("#gy-highlights")).to_be_hidden()
        for player in (ana, ben):
            expect(player.locator("#gy-rematch")).to_be_visible()
            expect(player.locator("#gy-award")).to_be_hidden()
            expect(player.locator("#gy-coach-open")).to_be_hidden()
        ana.evaluate("""() => localStorage.setItem('office.gym.card.v1.' + document.querySelector('#gym').dataset.me,
            JSON.stringify({name:'rookie', theme:'Lagoon', share:true}))""")
        ana.click("#gy-rematch")
        expect(ben.locator("#gy-invite")).to_contain_text("wants a rematch")
        expect(ben.locator("#gy-invite-card")).to_contain_text("Rookie")
        expect(ben.locator("#gy-result")).to_be_hidden()
        ben.click("#gy-decline")
        expect(ana.locator("#gy-rematch")).to_be_enabled()
        assert gym.match_state() is None
        ana.click("#gy-rematch")
        ben.click("#gy-accept")
        for page in pages:
            expect(page.locator("#gy-live")).to_be_visible()
            expect(page.locator("#gy-cheers")).to_have_text("0")
            expect(page.locator("#gy-top-score")).to_have_text("0")
            expect(page.locator("#gy-bottom-score")).to_have_text("0")
        ben.close()
        expect(ana.locator("#gy-on-air")).to_have_text("PAUSED", timeout=3000)
        expect(watcher.locator("#gy-on-air")).to_have_text("PAUSED")
        expect(ana.locator("#gy-summary")).to_contain_text("disconnected", timeout=7500)
        expect(ana.locator("#gy-rematch")).to_be_hidden()
        expect(watcher.locator("#gy-rematch")).to_be_hidden()
        assert not errors
        browser.close()


def test_solo_against_your_companion_and_a_workout(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_cookies([cookies[0]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(origin + "/office/gym")
        page.click("#gy-solo")
        _return_when_ready(page)
        expect(page.locator("#gy-rally")).not_to_have_text("0", timeout=5000)
        page.click("#gy-solo")                                     # stop
        page.click("#gy-tab-workout")
        page.click("#gy-start")
        expect(page.locator("#gy-tap")).to_be_enabled()
        page.click("#gy-tap")
        expect(page.locator("#gy-call")).to_have_text("Too soon")
        assert not errors
        browser.close()


def test_lanes_are_validated_and_survive_late_join():
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    for invalid in (-2, 2, 0.5, False, None, "left"):
        assert gym.hit(2, mid, 0, shot=1, lane=invalid) == "lane"
    assert gym.hit(2, mid, 0, shot=1, lane=-1) is None
    assert gym.hit(1, mid, 1, shot=2, lane=0) is None
    state = gym.snapshot()["match"]
    assert (state["origin"], state["lane"], state["turn"]) == (1, 0, 2)
    gym._last_action.clear()
    assert gym.miss(2, mid, 2, shot=3) is None
    serve = gym.match_state()
    assert (serve["origin"], serve["lane"]) == (-1, 1)  # Odd score, serve from the left.


def test_phone_map_shots_and_activity_changes(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 360, "height": 740}, is_mobile=True, has_touch=True,
                                  reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        for element in ("#gy-solo", "#gy-challenge", "#gy-pickle", ".gy-treadmill", ".gy-weights", ".gy-stretch"):
            expect(page.locator(element)).to_be_in_viewport(ratio=1)
        for kind in ("treadmill", "weights", "stretch"):
            page.tap(".gy-" + kind)
            expect(page.locator("#gy-stage")).to_have_attribute("data-workout", kind)
            expect(page.locator('input[value="' + kind + '"]')).to_be_checked()
            page.tap("#gy-start")
            page.tap("#gy-back")
        page.tap("#gy-pickle")
        for element in (".gy-score", "#gy-left", "#gy-hit", "#gy-right", "#gy-player-top", "#gy-player-bottom"):
            expect(page.locator(element)).to_be_in_viewport(ratio=1)
        expect(page.locator("#gy-player-top")).to_have_attribute("data-art", "rabbit")
        expect(page.locator("#gy-audio")).to_have_attribute("aria-pressed", "true")
        expect(page.locator("#gy-hit")).to_be_enabled()
        page.keyboard.press("ArrowRight")
        expect(page.locator("#gy-status")).to_contain_text("Early")
        page.wait_for_function("() => document.querySelector('.gy-ready') !== null", timeout=3000)
        page.keyboard.press("ArrowLeft")
        expect(page.locator("#gy-rally")).to_have_text("1")
        page.tap("#gy-solo")
        page.tap(".gy-treadmill")
        expect(page.locator("#gy-status")).to_have_text("")
        page.tap("#gy-back")
        page.tap("#gy-solo")
        expect(page.locator("#gy-rally")).to_have_text("0")
        expect(page.locator("#gy-window")).to_be_visible()
        expect(page.locator("#gy-rally")).to_have_text("0")
        assert not errors
        browser.close()


def test_solo_final_score_replay_and_stopping_the_serve(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_cookies([cookies[2]])
        page = ctx.new_page()
        page.clock.install()
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.click("#gy-solo")
        expect(page.locator("#gy-player-top svg")).to_be_visible()
        # Skip through the five unreturned serves with real DOM timers.
        page.clock.run_for(21000)
        expect(page.locator("#gy-result")).to_be_visible()
        expect(page.locator("#gy-summary")).to_contain_text("0–5")
        page.click("#gy-coach-open")
        expect(page.locator("#gy-coach-sample")).to_have_text("0 returns · 5 misses")
        expect(page.locator("#gy-training-first")).to_have_text("Serve · Miss")
        # Even without a playable highlight, the coach kept the incoming serves.
        page.click("#gy-training-start")
        expect(page.locator("#gy-window")).to_be_visible()
        page.clock.run_for(2400)
        expect(page.locator("#gy-shot-new")).to_have_text("Miss")
        page.click("#gy-shot-back")
        expect(page.locator("#gy-training-start")).to_be_focused()
        expect(page.locator("#gy-coach-sample")).to_have_text("0 returns · 5 misses")
        expect(page.locator("#gy-coach-timing")).to_be_hidden()
        page.click("#gy-coach-practice")
        expect(page.locator("[name=drill][value=timing]")).to_be_checked()
        page.click("#gy-setup header button")
        expect(page.locator("#gy-award")).to_be_hidden()
        # There is no clip to watch, but the last missed serve is playable.
        expect(page.locator("#gy-replay-last")).to_be_hidden()
        expect(page.locator("#gy-replay-best")).to_be_hidden()
        expect(page.locator("#gy-retry-play")).to_be_visible()
        expect(page.locator("#gy-top-score")).to_have_text("5")
        page.click("#gy-again")
        expect(page.locator("#gy-top-score")).to_have_text("0")
        page.click("#gy-solo")
        page.clock.run_for(4000)
        expect(page.locator("#gy-map")).to_be_visible()
        expect(page.locator("#gy-status")).to_have_text("")
        expect(page.locator("#gy-ball")).to_be_hidden()
        browser.close()


def test_open_spin_choices_never_stop_the_rally_or_next_serve(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.clock.install()
        page.goto(origin + "/office/gym")
        page.click("#gy-solo")
        spin = page.locator("#gy-spin")
        # Open before the serve: the ball still has to leave the companion.
        spin.click()
        page.clock.run_for(1500)
        expect(page.locator("#gy-ball")).to_be_visible()
        expect(spin).to_have_attribute("aria-expanded", "true")
        for _ in range(100):
            if page.locator(".gy-ready").count():
                break
            page.clock.run_for(20)
        page.click("#gy-hit")
        page.clock.run_for(300)
        expect(page.locator("#gy-rally")).to_have_text("1")
        # Open while the return is in the air: the companion answers or loses the point.
        spin.click()
        expect(spin).to_have_attribute("aria-expanded", "true")
        page.clock.run_for(2500)
        expect(page.locator("#gy-rally")).not_to_have_text("1")
        # Open between points: the next serve still arrives.
        page.click("#gy-solo")
        page.click("#gy-solo")
        for _ in range(100):
            if page.locator("#gy-top-score").text_content() == "1":
                break
            page.clock.run_for(50)
        spin.click()
        expect(page.locator("#gy-ball")).to_be_hidden()
        page.clock.run_for(2300)
        expect(page.locator("#gy-ball")).to_be_visible()
        browser.close()


def test_snapshot_timing_and_delayed_shots_cannot_cross_points(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    m = gym.match_state()
    assert m["shot"] == 1 and m["elapsed"] == -1800
    now[0] += 2.55
    assert gym.snapshot()["match"]["elapsed"] == 750
    assert gym.miss(2, m["id"], 0, shot=1) is None
    now[0] += 2
    # The turn and rally are identical, but the new serve is a different shot.
    assert gym.miss(2, m["id"], 0, shot=1) == "stale"
    assert gym.hit(2, m["id"], 0, shot=1) == "stale"
    gym._expire_shot(m["id"], 1)
    assert gym.match_state()["score"] == {"1": 1, "2": 0}
    assert gym.hit(2, m["id"], 0, shot=2, lane=1) is None
    now[0] += .45
    late = gym.snapshot()["match"]
    assert (late["elapsed"], late["shot"], late["lane"], late["longest"]) == (450, 3, 1, 1)
    gym._expire_shot(m["id"], 3)
    assert gym.match_state()["score"] == {"1": 1, "2": 1}
    assert gym.forfeit(1, m["id"]) is None
    gym.challenge(2, 1); gym.accept(1, 2)
    gym._expire_shot(m["id"], 1)
    assert gym.forfeit(1, m["id"]) == "no_match"
    assert gym.match_state()["score"] == {"1": 0, "2": 0}


def test_cheers_only_from_current_spectators_and_never_change_score(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(1); enter(2); enter(3)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    assert gym.cheer(1, mid) == gym.cheer(3, mid) == "not_watching"
    assert gym.set_activity(1, "watching", mid) == "in_match"
    assert gym.set_activity(3, "watching", mid + 1) == "no_match"
    assert gym.set_activity(3, "watching", mid) is None
    assert gym.cheer(3, mid) is None
    assert gym.cheer(3, mid) == "too_fast"
    now[0] += gym.CHEER_SECONDS
    assert gym.cheer(3, mid) is None
    assert gym.match_state()["cheers"] == 2
    assert gym.match_state()["score"] == {"1": 0, "2": 0}
    assert gym.forfeit(3, mid) == "no_match"
    assert gym.forfeit(2, mid) is None
    assert all(p["activity"] == "rest" for p in gym.snapshot()["people"])
    assert gym.cheer(3, mid) == "no_match"


def test_spectator_joins_mid_flight_and_returns_from_the_map(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    now = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(101, "Mint"); enter(102, "Pip")
    gym.challenge(101, 102)
    gym.accept(102, 101)
    mid = gym.match_state()["id"]
    gym.hit(102, mid, 0, shot=1, lane=1)
    now[0] += .95
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 360, "height": 740})
        ctx.add_cookies([cookies[2]])
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-rally")).to_have_text("1")
        expect(page.locator("#gy-cheer")).to_be_enabled()
        page.wait_for_function("() => !!document.getElementById('gy-ball').style.left")
        # The target is at 74%, the shot is already over halfway across the court.
        assert page.locator("#gy-ball").evaluate("el => parseFloat(el.style.left)") > 62
        page.click("#gy-forfeit")
        expect(page.locator("#gy-pickle")).to_have_text("Watch live")
        page.click("#gy-pickle")
        expect(page.locator("#gy-cheer")).to_be_enabled()
        expect(page.locator("#gy-rally")).to_have_text("1")
        assert gym.match_state()["id"] == mid
        browser.close()


def test_workout_clock_scoring_pause_and_replay(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[0]])
        page = ctx.new_page()
        now = datetime(2026, 10, 20, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        advance = page.clock.run_for
        score = page.locator("#gy-count-good")
        page.tap(".gy-treadmill")
        page.tap("#gy-start")
        advance(570)
        page.tap("#gy-tap")
        page.tap("#gy-tap")
        expect(score).to_have_text("1 / 40")
        expect(page.locator("#gy-call")).to_have_text("Perfect!")
        page.tap("#gy-pause")
        page.clock.fast_forward(33000)
        expect(page.locator("#gy-clock")).to_have_text("0:30")
        page.tap("#gy-pause")
        advance(750)
        page.keyboard.press("Space")
        expect(score).to_have_text("2 / 40")
        page.clock.fast_forward(29000)
        expect(page.locator("#gy-total")).to_contain_text("2 of 40 steps")
        expect(page.locator("#gy-best-run")).to_contain_text("Best streak 2")
        page.tap("#gy-start")
        expect(score).to_have_text("0 / 40")
        page.tap("#gy-back")

        page.tap(".gy-weights")
        page.tap("#gy-start")
        advance(760)
        page.tap("#gy-tap")
        expect(page.locator("#gy-tap")).to_have_text("Lower")
        expect(score).to_have_text("0 / 15")
        advance(1000)
        page.tap("#gy-tap")
        expect(score).to_have_text("1 / 15")
        advance(2000)
        page.tap("#gy-tap")  # lowering without lifting cannot score
        expect(score).to_have_text("1 / 15")
        page.clock.fast_forward(27000)
        expect(page.locator("#gy-total")).to_contain_text("1 of 15 reps")
        page.tap("#gy-change")
        page.locator('[value="stretch"]').check()
        page.tap("#gy-start")
        page.keyboard.down("Space")
        advance(1700)
        expect(page.locator("#gy-call")).to_have_text("Release now!")
        page.keyboard.up("Space")
        expect(score).to_have_text("1 / 6")
        advance(3500)
        page.keyboard.down("Space")
        advance(2100)
        page.keyboard.up("Space")
        expect(score).to_have_text("1 / 6")
        page.clock.fast_forward(23000)
        expect(page.locator("#gy-total")).to_contain_text("1 of 6 holds")
        expect(page.locator("#gy-people")).to_contain_text("Resting")
        assert not errors
        browser.close()


def check_gym_phone(gym_server, engine):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch()
        ctx = browser.new_context(viewport={"width": 360, "height": 740}, has_touch=True,
                                  is_mobile=engine != "firefox", reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.tap("#gy-mix-open")
        expect(page.locator("#gy-effects-switch")).to_be_checked()
        page.tap("#gy-workout-switch")
        expect(page.locator("#gy-workout-switch")).to_be_checked()
        page.tap("#gy-mixer .gy-gold")
        page.tap(".gy-stretch")
        expect(page.locator("#gy-music")).to_have_attribute("aria-pressed", "true")
        page.check("#gy-two-taps")
        page.tap("#gy-start")
        page.tap("#gy-tap")
        page.wait_for_function("() => document.getElementById('gy-running').dataset.cue === 'now'")
        page.tap("#gy-tap")
        expect(page.locator("#gy-count-good")).to_have_text("1 / 6")
        page.tap("#gy-back")
        for kind in ("treadmill", "weights", "stretch"):
            page.tap(".gy-" + kind)
            for width, height in ((320, 568), (390, 844), (844, 390)):
                page.set_viewport_size({"width": width, "height": height})
                expect(page.locator("#gy-start")).to_be_in_viewport(ratio=.99)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert page.locator("#gy-athlete").evaluate("""async el => {
                  const image = new Image();
                  image.src = getComputedStyle(el).backgroundImage.split('"')[1];
                  await image.decode();
                  return image.naturalWidth > 0;
                }""")
            page.set_viewport_size({"width": 360, "height": 740})
            page.tap("#gy-start")
            expect(page.locator("#gy-tap")).to_be_in_viewport(ratio=1)
            page.tap("#gy-back")
        for width, height in ((320, 568), (740, 320), (844, 390)):
            page.set_viewport_size({"width": width, "height": height})
            page.tap("#gy-level")
            expect(page.locator("#gy-begin")).to_be_in_viewport(ratio=.99)
            page.tap("#gy-setup header button")
            page.tap("#gy-practice")
            page.tap('[name=drill][value=smash]')
            expect(page.locator("#gy-begin")).to_be_in_viewport(ratio=.99)
            page.tap("#gy-begin")
            expect(page.locator("#gy-goal")).to_have_text("Smash")
            page.tap("#gy-solo")
        page.tap("#gy-solo")
        for width, height in ((320, 568), (844, 390)):
            page.set_viewport_size({"width": width, "height": height})
            expect(page.locator("#gy-shots")).to_be_in_viewport(ratio=.99)
            for button in page.locator("#gy-tactics button, #gy-audio, #gy-solo").all():
                expect(button).to_be_in_viewport(ratio=.99)
                assert button.evaluate("""el => {
                    const r = el.getBoundingClientRect();
                    return r.height >= 39 && el.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
                }""")
        page.tap("#gy-solo")
        assert not errors
        browser.close()


def test_workout_phone_layout_and_two_tap_stretch(gym_server):
    check_gym_phone(gym_server, "chromium")


def test_live_speed_is_boolean_and_resets_on_serve():
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    assert gym.match_state()["fast"] is False
    for invalid in (1, None, "false", 0.3):
        assert gym.hit(2, mid, 0, shot=1, fast=invalid) == "fast"
    assert gym.hit(2, mid, 0, shot=1, lane=1, fast=True) is None
    assert gym.snapshot()["match"]["fast"] is True
    assert gym.snapshot()["match"]["perfect"] == {"1": 0, "2": 1}
    assert gym.miss(1, mid, 1, shot=2) is None
    assert gym.match_state()["fast"] is False


def test_court_audio_default_mute_and_legacy_settings(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        page.add_init_script("""
            window.hits = [];
            const start = AudioBufferSourceNode.prototype.start;
            AudioBufferSourceNode.prototype.start = function(...args) {
                hits.push([this.loop, this.buffer.getChannelData(0).some(v => v !== 0), this.buffer.duration]);
                return start.apply(this, args);
            };
        """)
        page.goto(origin + "/office/gym")
        sound = page.locator("#gy-audio")
        expect(page.locator("#gy-effects-switch")).to_be_checked()
        for option in ("music", "workout", "vibration"):
            expect(page.locator(f"#gy-{option}-switch")).not_to_be_checked()
        assert page.evaluate("hits") == []
        page.tap("#gy-solo")
        expect(sound).to_have_text("Sound on")
        page.wait_for_function("hits.some(([loop]) => loop)")
        # Court ambience follows effects even with music disabled.
        assert page.evaluate("hits.every(([loop, signal, duration]) => signal && (!loop || duration === 6))")
        sound.tap()
        page.reload()
        page.tap("#gy-solo")
        expect(sound).to_have_text("Sound off")
        expect(page.locator("#gy-window")).to_be_visible()
        assert page.evaluate("hits") == []
        # Old shared preferences apply to both activities, even after reload.
        for saved in (True, False):
            page.evaluate("""effects => localStorage.setItem('office.gym.audio.v1',
                JSON.stringify({effects, music:false, vibration:true}))""", saved)
            page.reload()
            for name in ("effects", "workout"):
                expect(page.locator(f"#gy-{name}-switch")).to_be_checked(checked=saved)
            expect(page.locator("#gy-vibration-switch")).to_be_checked()
        browser.close()


def test_sound_mixer_presets_and_custom_levels_on_phone(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        _track_match_sounds(page)
        page.goto(origin + "/office/gym")
        page.tap("#gy-mix-open")
        mixer = page.locator("#gy-mixer")
        expect(mixer.locator("[data-preset=immersive]")).to_have_attribute("aria-pressed", "true")
        expect(mixer.locator("output")).to_have_text(["100%", "100%", "100%"])
        page.tap("#gy-mix-test")
        page.wait_for_function("courtSounds.filter(s => !s.loop).length >= 3")
        # A second emulated tap can take longer than the short paddle sound.
        # Restart twice in one browser task so all three cues are still active.
        assert page.locator("#gy-mix-test").evaluate("""button => {
            const first = courtSounds.length;
            button.click();
            button.click();
            return courtSounds.length === first + 6 &&
                courtSounds.slice(first, first + 3).every(s => s.stopped);
        }""")
        for width, height in [(320, 568), (568, 320), (844, 390), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            assert mixer.evaluate("el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight")
        page.tap("[data-preset=competitive]")
        expect(mixer.locator("output")).to_have_text(["100%", "15%", "20%"])
        for option in ("music", "workout", "vibration"):
            expect(page.locator(f"#gy-{option}-switch")).not_to_be_checked()
        page.tap("#gy-music-switch")
        page.tap("#gy-workout-switch")
        page.focus("#gy-crowd-volume")
        page.keyboard.press("ArrowLeft")
        expect(page.locator("#gy-mix-summary")).to_contain_text("Custom mix")
        expect(mixer.locator("[data-preset][aria-pressed=true]")).to_have_count(0)
        page.tap("#gy-mixer .gy-gold")
        expect(mixer).not_to_be_visible()
        page.reload()
        page.tap("#gy-mix-open")
        expect(mixer.locator("output")).to_have_text(["100%", "14%", "20%"])
        page.tap("#gy-effects-switch")
        page.tap("[data-preset=casual]")
        expect(mixer.locator("output")).to_have_text(["65%", "45%", "55%"])
        expect(page.locator("#gy-effects-switch")).not_to_be_checked()
        expect(page.locator("#gy-mix-test")).to_be_disabled()
        expect(page.locator("#gy-music-switch")).to_be_checked()
        expect(page.locator("#gy-workout-switch")).to_be_checked()
        page.evaluate("""localStorage.setItem('office.gym.audio.v1',
            JSON.stringify({volume:{effects:-1, crowd:0, music:"50"}}))""")
        page.reload()
        expect(mixer.locator("output")).to_have_text(["100%", "0%", "100%"])
        browser.close()


def test_sound_preview_waits_for_audio_and_recovers_a_frozen_clock(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        _track_match_sounds(page)
        page.add_init_script("""
            window.blocked = true;
            window.contexts = [];
            window.AudioContext = class extends AudioContext {
                constructor(options) {
                    super(options);
                    contexts.push(this);
                    this.meter = this.createAnalyser();
                    this.meter.fftSize = 16384;
                }
                get state() { return blocked ? "interrupted" : super.state; }
                get currentTime() { return this.frozen ? 0 : super.currentTime; }
                resume() { return blocked ? new Promise(() => {}) : super.resume(); }
            };
            // Measure the mixed signal after volume controls, before the device.
            const connect = AudioNode.prototype.connect;
            AudioNode.prototype.connect = function(dest, ...args) {
                if (dest === this.context.destination) connect.call(this, this.context.meter);
                return connect.call(this, dest, ...args);
            };
            window.signal = () => {
                const data = new Float32Array(16384);
                contexts.at(-1).meter.getFloatTimeDomainData(data);
                return data.some(value => Math.abs(value) > .01);
            };
            window.recover = () => {
                blocked = false;
                contexts.at(-1).dispatchEvent(new Event("statechange"));
            };
        """)
        page.goto(origin + "/office/gym")
        page.tap("#gy-mix-open")
        page.tap("#gy-mix-test")
        expect(page.locator("#gy-retry")).to_be_visible()
        assert page.evaluate("courtSounds.length") == 0
        page.evaluate("recover()")
        page.wait_for_function("signal()")
        assert page.evaluate("courtSounds.map(s => s.ms)") == [320, 320, 1050]

        page.evaluate("contexts[0].frozen = true")
        expect(page.locator("#gy-retry")).to_be_visible()
        page.tap("#gy-retry")
        expect(page.locator("#gy-retry")).to_be_hidden()
        page.wait_for_function("contexts.length === 2 && signal()")
        assert page.evaluate("contexts[0].state") == "closed"

        # Closing settings while waiting must discard the pending preview.
        page.evaluate("blocked = true")
        page.tap("#gy-mix-test")
        page.tap("#gy-mixer .gy-gold")
        page.evaluate("recover()")
        assert page.evaluate("courtSounds.length") == 6
        browser.close()


def test_sound_mixer_restores_background_after_repeated_hits():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        # Track automation on the shared background output and its inputs.
        page.add_init_script("""
            window.inputs = new Map();
            const connect = AudioNode.prototype.connect;
            AudioNode.prototype.connect = function(dest, ...args) {
                if (dest instanceof GainNode && this instanceof GainNode) {
                    if (!inputs.has(dest)) inputs.set(dest, []);
                    inputs.get(dest).push(this);
                }
                if (dest instanceof AudioDestinationNode && inputs.has(this)) window.background = this;
                return connect.call(this, dest, ...args);
            };
            window.dips = [];
            const target = AudioParam.prototype.setTargetAtTime;
            AudioParam.prototype.setTargetAtTime = function(value, time, tau) {
                if (this === window.background?.gain) {
                    dips.push(value);
                    window.recoverAt = time + .4;
                }
                return target.call(this, value, time, tau);
            };
        """)
        _open_court_audio(page)
        page.wait_for_function("window.background?.context.state === 'running'")
        assert page.evaluate("inputs.get(background).length") == 2
        page.evaluate("""audio.impact('drive', true, false, 1, 'great');
                         audio.impact('smash', false, true, -1, 'perfect')""")
        assert page.evaluate("dips") == [.38, 1, .23, 1]
        page.wait_for_function("background.context.currentTime > recoverAt")
        assert page.evaluate("background.gain.value") > .99
        page.click("#gy-audio")
        page.evaluate("audio.impact('smash', false, true, 1, 'great')")
        assert page.evaluate("dips.length") == 4
        browser.close()


def test_iphone_silent_switch_session_is_set_in_the_tap_and_released(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        page.add_init_script("""
            window.sessionLog = []; let current = 'auto';
            Object.defineProperty(navigator, 'audioSession', {configurable: true, value: {
                get type() { return current; },
                set type(value) { current = value; sessionLog.push(value); }
            }});
        """)
        page.goto(origin + "/office/gym")
        assert page.evaluate("sessionLog") == []
        # Set synchronously within the tap, as iOS requires.
        assert page.evaluate("""() => { document.querySelector('#gy-solo').click();
            return sessionLog.slice(); }""") == ["playback"]
        expect(page.locator("#gy-audio")).to_have_text("Sound on")
        page.tap("#gy-audio")
        expect(page.locator("#gy-audio")).to_have_text("Sound off")
        assert page.evaluate("sessionLog") == ["playback", "auto"]
        page.tap("#gy-audio")
        expect(page.locator("#gy-audio")).to_have_text("Sound on")
        assert page.evaluate("sessionLog") == ["playback", "auto", "playback"]
        # A refused session never blocks the sound itself.
        page.add_init_script("""
            Object.defineProperty(navigator, 'audioSession', {configurable: true, value: {
                set type(value) { throw new DOMException('Not allowed', 'NotAllowedError'); }
            }});
        """)
        page.reload()
        page.tap("#gy-solo")
        expect(page.locator("#gy-audio")).to_have_text("Sound on")
        browser.close()


def test_court_audio_retries_blocked_and_interrupted_playback(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 568}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        page.add_init_script("""
            window.block = true;
            window.audio = null;
            window.AudioContext = class extends AudioContext {
                constructor(options) {
                    super(options);
                    window.audio = this;
                }
                get state() { return block ? "suspended" : super.state; }
                resume() { return block ? new Promise(() => {}) : super.resume(); }
            };
        """)
        page.goto(origin + "/office/gym")
        assert page.evaluate("audio === null")
        page.tap("#gy-solo")
        sound = page.locator("#gy-audio")
        expect(sound).to_have_text("Retry sound")
        expect(sound).to_have_attribute("aria-pressed", "false")
        expect(page.locator("#gy-window")).to_be_visible()
        page.evaluate("block = false")
        sound.tap()
        expect(sound).to_have_text("Sound on")
        # A real interruption can also recover on an ordinary game gesture.
        page.evaluate("audio.suspend()")
        expect(sound).to_have_text("Retry sound")
        page.keyboard.press("ArrowLeft")
        expect(sound).to_have_text("Sound on")
        # Returning to the foreground can resume without another tap.
        page.evaluate("audio.suspend()")
        expect(sound).to_have_text("Retry sound")
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        expect(sound).to_have_text("Sound on")
        page.evaluate("audio.close()")
        expect(sound).to_have_text("Retry sound")
        sound.tap()
        expect(sound).to_have_text("Sound on")
        browser.close()


def test_pickleball_press_timing_recovery_and_sound(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 10, 20, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.add_init_script("""
            window.pulses = [];
            window.sounds = [];
            navigator.vibrate = ms => pulses.push(ms);
            const start = AudioBufferSourceNode.prototype.start;
            AudioBufferSourceNode.prototype.start = function(...args) {
                sounds.push([this.loop, this.buffer.duration, this.buffer.getChannelData(0).some(v => v !== 0)]);
                return start.call(this, ...args);
            };
        """)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.tap("#gy-mix-open")
        page.tap("#gy-music-switch")
        page.tap("#gy-vibration-switch")
        expect(page.locator("#gy-audio")).to_have_attribute("aria-pressed", "true")
        assert page.evaluate("sounds.some(s => s[0] && s[2]) && pulses.length === 1")
        page.reload()
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.tap("#gy-mix-open")
        for name in ("music", "effects", "vibration"):
            expect(page.locator(f"#gy-{name}-switch")).to_be_checked()
        page.tap("#gy-music-switch")
        page.tap("#gy-mixer .gy-gold")
        page.clock.pause_at(now + timedelta(minutes=1))
        advance = page.clock.run_for
        page.tap("#gy-solo")
        advance(1400 + 1540)
        # Hold across contact. The initial press is perfect. Waiting for click
        # would judge this 120 ms late and award only an ordinary return.
        box = page.locator("#gy-hit").bounding_box()
        cdp = ctx.new_cdp_session(page)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [
            {"x": box["x"] + 24, "y": box["y"] + 20}]})
        advance(160)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        expect(page.locator("#gy-status")).to_have_text("Perfect!")
        expect(page.locator("#gy-rally")).to_have_text("1")
        assert page.evaluate("pulses") == [32]
        # Serve, floor contact and return. No extra impact from launching the return.
        assert page.evaluate("sounds.filter(s => s[1] === .32 && s[2]).length") == 3

        page.tap("#gy-audio")
        count = page.evaluate("sounds.length")
        page.tap("#gy-solo")
        page.tap("#gy-solo")
        advance(1400 + 1350)
        page.tap("#gy-right")  # just before the ring opens
        advance(260)
        expect(page.locator("#gy-status")).to_have_text("Early")
        expect(page.locator("#gy-court-panel")).to_have_attribute("data-quality", "weak")
        assert page.evaluate("pulses") == [32, 12]
        assert page.evaluate("sounds.length") == count

        page.tap("#gy-solo")
        page.tap("#gy-solo")
        advance(1400 + 1290)
        page.tap("#gy-left")
        expect(page.locator("#gy-status")).to_contain_text("Early")
        advance(110)
        page.tap("#gy-left")  # still recovering
        advance(160)
        page.keyboard.press("ArrowRight")
        advance(60)
        expect(page.locator("#gy-status")).to_have_text("Perfect!")
        assert page.evaluate("pulses") == [32, 12, 32]
        assert not errors
        browser.close()


def test_tactics_are_derived_from_the_previous_shot_and_reset_on_serve(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: clock[0])
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    for invalid in ("smash", "drive", None, [], {"lob": True}):
        assert gym.hit(2, mid, 0, shot=1, choice=invalid) == "tactic"
    assert gym.hit(2, mid, 0, shot=1, net=1) == "tactic"

    def play(choice="auto", net=False, fast=False):
        clock[0] += 2
        m = gym.match_state()
        assert gym.hit(m["turn"], mid, m["rally"], shot=m["shot"], choice=choice, net=net, fast=fast) is None
        after = gym.snapshot()["match"]
        assert after["source"] == m["target"]
        assert after["receiver_net"] == m["net"]
        assert after["fast"] == (after["style"] in ("smash", "drive"))
        return after["style"], after["target"]

    assert play("lob") == ("lob", "deep")  # the first return must bounce
    assert play("lob", net=True) == ("lob", "high")
    assert play(net=True) == ("smash", "volley")
    assert play("lob") == ("lob", "deep")  # catches a net player
    assert play(fast=True) == ("normal", "deep")  # stretched, no drive
    assert play("dink") == ("dink", "short")
    assert play(net=True, fast=True) == ("normal", "deep")
    assert play("dink", net=True) == ("dink", "short")
    assert play(fast=True) == ("drive", "volley")  # in position this time
    m = gym.match_state()
    assert gym.miss(m["turn"], mid, m["rally"], shot=m["shot"]) is None
    serve = gym.match_state()
    assert serve["style"] == "serve" and serve["source"] == serve["target"] == "deep"
    assert not serve["net"] and not serve["receiver_net"]


@pytest.mark.parametrize("serve", ["left", "right"])
def test_tactical_shots_and_swipes_on_phone(gym_server, serve):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        now = datetime(2026, 10, 20, tzinfo=timezone.utc)
        page.clock.install(time=now)
        _track_match_sounds(page)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        # Fix only the opponent's choices so the second ball is a high lob.
        page.evaluate("""first => {
            const rolls = [first, .99, .77, .1, .99, .1, .47, .99, .9, .67, .99, .2, .7, .01];
            Math.random = () => rolls.shift() ?? .01;
        }""", .2 if serve == "left" else .8)
        panel = page.locator("#gy-court-panel")
        advance = page.clock.run_for
        touch = ctx.new_cdp_session(page)

        def swipe(dy):
            for kind, points in (("touchStart", [{"x": 170, "y": 410}]),
                                 ("touchMove", [{"x": 170, "y": 410 + dy}]), ("touchEnd", [])):
                touch.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

        def wait_for_style(style):
            for _ in range(55):
                if panel.get_attribute("data-flight") == style:
                    return
                advance(50)
            pytest.fail(f"Expected {style}, got {panel.get_attribute('data-flight')}")

        def aim(button):
            for _ in range(55):
                if page.locator(".gy-ready").count():
                    break
                advance(40)
            assert page.locator(".gy-ready").count()
            page.tap("#gy-" + button)

        page.tap("#gy-solo")
        advance(1400 + 1580)
        # The receiver starts left of center. Only the right serve
        # forces a run. Both flights should end before paddle contact.
        assert page.evaluate("courtSounds.some(s => s.ms === 120)") == (serve == "right")
        assert page.evaluate("courtSounds.filter(s => s.ms === 3600 && s.stopped).length") == 1
        page.tap("#gy-left")
        wait_for_style("drive")
        expect(page.locator("#gy-spark[data-local][data-quality=perfect] .gy-glints")).to_be_visible()
        expect(page.locator("#gy-spark .gy-shards")).to_be_hidden()
        wait_for_style("lob")
        expect(page.locator("#gy-hit")).to_have_text("Smash")
        page.keyboard.press("KeyW")
        expect(page.locator('[data-position="net"]')).to_have_attribute("aria-pressed", "true")
        aim("right")
        wait_for_style("smash")
        expect(page.locator("#gy-spark[data-smash] .gy-shards")).to_be_visible()
        assert page.locator("#gy-court").evaluate("el => getComputedStyle(el).animationName") == "gy-kick"
        # A same-lane smash leaves the companion only 24 ms to spare. The
        # cross-court smash gives it another 64 ms to set up a tactical dink.
        if serve == "right":
            wait_for_style("normal")
            expect(page.locator("#gy-flight-label")).to_have_text("Pop-up")
            expect(page.locator("#gy-hit")).to_have_text("Smash")
            expect(panel).to_have_attribute("data-quality", "weak")
            advance(580)
            aim("left")
            wait_for_style("smash")
            browser.close()
            return
        wait_for_style("dink")
        assert page.locator("#gy-player-bottom").evaluate("el => parseFloat(el.style.top)") < 65
        swipe(-90)
        expect(page.locator('[data-choice="lob"]')).to_have_attribute("aria-pressed", "true")
        page.tap('[data-position="back"]')
        aim("left")
        wait_for_style("lob")
        expect(page.locator('[data-choice="lob"]')).to_have_attribute("aria-pressed", "false")
        wait_for_style("normal")
        swipe(90)
        expect(page.locator('[data-choice="dink"]')).to_have_attribute("aria-pressed", "true")
        aim("hit")
        wait_for_style("dink")
        page.tap("#gy-solo")
        expect(page.locator("#gy-tactics")).to_be_hidden()
        page.tap("#gy-solo")
        expect(page.locator('[data-position="back"]')).to_have_attribute("aria-pressed", "true")
        expect(page.locator('[data-choice="dink"]')).to_have_attribute("aria-pressed", "false")
        browser.close()


def test_solo_opponent_reads_and_practice_goals(gym_server):
    from playwright.sync_api import sync_playwright
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[0]])
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        # Give each companion identical reaction jitter, position and shot history.
        levels = page.evaluate("""() => ["beginner","intermediate","advanced","champion"].map(level => {
          const ai = pickleOpponent(level, () => .1);
          const shot = {origin:1, lane:-1, rally:1, style:"drive", target:"deep", net:false, receiver_net:false};
          const serve = ai.serve();
          const first = ai.chase(shot);
          const result = ai.reply();
          ai.chase({...shot, net:true});
          const counter = ai.reply();
          const same = ai.chase(shot).required;
          const switched = ai.chase({...shot, lane:1}).required;
          return {serve, first:first.required, result, counter, same, switched};
        })""")
        beginner, intermediate, advanced, champion = levels
        assert beginner["serve"]["lane"] == 0
        assert beginner["result"]["style"] == "normal"
        assert intermediate["result"]["lane"] == -1
        assert intermediate["counter"]["cover"] == 0
        for easier, harder in zip(levels, levels[1:]):
            assert easier["serve"]["pace"] > harder["serve"]["pace"]
            assert easier["first"] > harder["first"]
        for ai in (advanced, champion):
            assert ai["result"]["style"] == "dink"
            assert ai["counter"]["style"] == "lob"
            assert ai["counter"]["cover"] < 0
            assert ai["same"] < ai["switched"]
        assert champion["counter"]["cover"] < advanced["counter"]["cover"]
        assert page.evaluate("""() => {
          const timing = pickleDrill("timing"), touch = pickleDrill("touch"), smash = pickleDrill("smash");
          return [timing.judge(null).ok, timing.judge({perfect:true}).ok,
            touch.judge({play:{style:"lob"}}).ok, touch.judge({play:{style:"dink"}}).ok,
            smash.judge({play:{style:"lob"}}).ok, smash.judge({play:{style:"smash"}}).ok];
        }""") == [False, True, True, True, False, True]
        browser.close()


def test_solo_difficulty_and_corner_drill_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    import tzutil as tz
    monkeypatch.setattr(tz, "now_local", lambda: datetime(2026, 10, 19, 10))
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-level")).to_contain_text("Intermediate")
        for level in ("advanced", "champion", "beginner"):
            page.tap("#gy-level")
            page.tap(f'[name=level][value={level}]')
            page.tap("#gy-begin")
            expect(page.locator("#gy-status")).to_contain_text(level.title())
            page.tap("#gy-solo")
        page.reload()
        expect(page.locator("#gy-people li")).to_have_count(1)
        expect(page.locator("#gy-level")).to_contain_text("Beginner")
        page.clock.pause_at(now + timedelta(minutes=1))
        advance = page.clock.run_for
        page.tap("#gy-solo")
        advance(1400 + 1959 + 220)  # Beyond the usual late window, still playable on Beginner.
        page.tap("#gy-left")
        expect(page.locator("#gy-rally")).to_have_text("1")
        page.tap("#gy-solo")
        page.tap("#gy-daily-open")
        expect(page.locator("#gy-daily-drill")).to_contain_text("Corner targets")
        page.tap("#gy-daily-drill")
        expect(page.locator("[name=drill][value=aim]")).to_be_checked()
        page.tap("#gy-begin")
        expect(page.locator(".gy-score")).to_be_hidden()
        advance(1200)
        for i in range(8):
            lane = "right" if i % 2 else "left"
            expect(page.locator("#gy-ball-count")).to_have_text(f"Ball {i+1}/8")
            expect(page.locator("#gy-goal")).to_have_text("Aim " + lane)
            expect(page.locator("#gy-target")).to_be_visible()
            offset = [0, -78, -150, 0, 142, 55, -185, 14][i]
            advance(1722 + offset)
            page.tap("#gy-" + ("hit" if i == 2 else lane))
            advance(1100 + max(0, -offset))
            expect(page.locator("#gy-status")).to_have_text("Target was left" if i == 2 else "On target!")
            page.clock.fast_forward(1050)  # Fire feedback once, without accumulating flight-time drift.
            advance(420)
        expect(page.locator("#gy-summary")).to_contain_text("7 of 8 on target · Best streak 5")
        expect(page.locator(".gy-combo-best")).to_have_text("New combo record ×2")
        expect(page.locator("#gy-earned")).to_have_text("+31 XP")
        expect(page.locator("#gy-earned-bonus")).to_have_text("Includes +10 daily XP")
        page.tap("#gy-coach-open")
        expect(page.locator("#gy-coach-sample")).to_have_text("8 returns · 0 misses")
        expect(page.locator(".gy-coach-counts b")).to_have_text(["2", "5", "1", "0"])
        expect(page.locator(".gy-coach-court b")).to_have_text(["3", "1", "4"])
        expect(page.locator("#gy-coach-shots button")).to_have_text(["3", "4", "5", "6", "7", "8"])
        page.tap("#gy-coach-shots button:first-child")
        expect(page.locator("#gy-coach-detail")).to_contain_text("Center · Great · 150 ms before contact")
        page.tap("#gy-coach-shots button:nth-child(3)")
        expect(page.locator("#gy-coach-detail")).to_contain_text("142 ms after contact")
        for width, height in [(320, 568), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            assert page.locator("#gy-coach").evaluate("el => el.scrollWidth <= el.clientWidth")
            expect(page.locator("#gy-coach-practice")).to_be_in_viewport(ratio=.99)
        page.tap("#gy-coach-practice")
        expect(page.locator("[name=drill][value=aim]")).to_be_checked()
        page.tap("#gy-setup header button")
        page.tap("#gy-award")
        expect(page.locator("[data-record=drillBest]")).to_have_text("7")
        expect(page.locator("[data-record=matches]")).to_have_text("0")
        page.tap("#gy-record-close")
        page.tap("#gy-again")
        expect(page.locator("#gy-hits")).to_have_text("0 hits")
        advance(3600)  # Miss the feed and stop during feedback.
        expect(page.locator("#gy-status")).to_contain_text("Tap when")
        page.tap("#gy-solo")
        advance(4000)
        expect(page.locator("#gy-target")).to_be_hidden()
        expect(page.locator("#gy-map")).to_be_visible()
        expect(page.locator("#gy-level")).to_contain_text("Beginner")
        expect(page.locator("#gy-daily-count")).to_have_text("1/3")
        page.tap("#gy-daily-open")
        expect(page.locator("#gy-streak")).to_have_text("1-day streak")
        assert not errors
        browser.close()


def test_interrupted_rally_resumes_once_and_keeps_stats():
    import asyncio

    async def play():
        a, b, tab = enter(1), enter(2), enter(2)
        gym.challenge(1, 2)
        gym.accept(2, 1)
        start = gym.match_state()
        mid = start["id"]
        gym.leave(2, tab, reconnect=True)
        assert gym.match_state()["away"] == []
        assert gym.hit(2, mid, 0, shot=1, choice="lob", net=True) is None
        assert start["stats"]["2"]["lob"] == 0  # Published snapshots are independent.
        gym.leave(1, a, reconnect=True)
        assert gym.match_state()["away"] == [1]
        gym._expire_shot(mid, 2)
        assert gym.miss(1, mid, 1, shot=2) == "paused"
        assert gym.hit(1, mid, 1, shot=2) == "paused"
        gym.leave(2, b, reconnect=True)
        a = enter(1)
        assert gym.match_state()["away"] == [2]
        b = enter(2)
        gym._disconnect_timeout(2, mid)
        resumed = gym.match_state()
        assert resumed["away"] == [] and resumed["shot"] == 3 and resumed["elapsed"] < 0
        assert resumed["rally"] == 1 and resumed["style"] == "lob" and resumed["net"]
        assert resumed["score"] == {"1": 0, "2": 0}
        assert resumed["stats"]["2"]["lob"] == 1
        assert gym.hit(1, mid, 1, shot=2) == "stale"
        gym.leave(1, a, reconnect=True)
        assert gym.forfeit(2, mid) is None
        assert not gym.here(1) and not gym._away
        enter(1)
        gym.challenge(1, 2)
        gym.accept(2, 1)
        gym._disconnect_timeout(1, mid)
        assert gym.match_state()["stats"]["2"]["lob"] == 0
        gym.leave(2, b)

    asyncio.run(play())


def test_live_delayed_hit_and_reconnect(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages = []
        errors = []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookie])
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        # Hold the first hit in the browser. The hitter should see an uninterrupted flight.
        b.evaluate("""() => {
          const send = window.fetch;
          window.fetch = async (url, options) => {
            if (url === '/office/gym/hit') await new Promise(resolve => window.sendHit = resolve);
            return send(url, options);
          };
        }""")
        a.get_by_role("button", name="Challenge Clover").tap()
        b.tap("#gy-accept")
        expect(a.locator("#gy-serve")).to_have_text("You serve")
        expect(watcher.locator("#gy-serve")).to_have_text("Mingming serves")
        b.tap('[data-choice="lob"]')
        b.wait_for_function("() => !!document.querySelector('.gy-ready')", timeout=5500)
        b.tap("#gy-left")
        b.wait_for_function("() => window.sendHit && parseFloat(document.querySelector('#gy-ball').style.top) < 56", timeout=2400)
        assert gym.match_state()["rally"] == 0
        expect(b.locator("#gy-flight-label")).to_have_text("Lob")
        b.evaluate("window.sendHit()")
        expect(watcher.locator("#gy-rally")).to_have_text("1")
        b.wait_for_timeout(120)
        assert b.locator("#gy-ball").evaluate("el => !el.hidden && parseFloat(el.style.top) < 56", timeout=2400)
        first = gym.match_state()
        a.goto("about:blank")
        expect(b.locator("#gy-on-air")).to_have_text("PAUSED")
        expect(watcher.locator("#gy-status")).to_contain_text("Mingming to reconnect")
        expect(watcher.locator("#gy-rally")).to_have_text("1")
        expect(b.locator("#gy-ball")).to_be_hidden()
        a.goto(origin + "/office/gym")
        for page in pages:
            expect(page.locator("#gy-serve")).to_have_text("Resume rally")
            expect(page.locator("#gy-on-air")).to_have_text("LIVE")
        resumed = gym.match_state()
        assert resumed["id"] == first["id"] and resumed["shot"] == first["shot"] + 1
        assert resumed["stats"] == first["stats"] and resumed["score"] == first["score"]
        a.evaluate("""() => {
          const send = window.fetch;
          window.hitAttempts = 0;
          window.fetch = async (url, options) => {
            if (url === '/office/gym/hit' && ++hitAttempts === 1) throw new TypeError("Dropped request");
            return send(url, options);
          };
        }""")
        a.wait_for_function("() => !!document.querySelector('.gy-ready')", timeout=5500)
        a.tap("#gy-right")
        expect(watcher.locator("#gy-rally")).to_have_text("2")
        assert a.evaluate("hitAttempts") == 2
        b.tap("#gy-forfeit")
        for page in pages:
            expect(page.locator('[data-stat="total"] b')).to_have_text(["1", "1"])
        expect(b.locator('[data-stat="lob"] b')).to_have_text(["0", "1"])
        expect(a.locator('[data-stat="lob"] b')).to_have_text(["1", "0"])
        assert not errors
        browser.close()


def test_disconnect_during_stream_send_starts_reconnect_window():
    import asyncio
    from office_floor_routes import _GymStream

    async def play():
        enter(1)
        q = enter(2)
        gym.challenge(1, 2)
        gym.accept(2, 1)

        async def events():
            try:
                yield "data: match\n\n"
            finally:
                gym.leave(2, q, reconnect=True)

        async def send(message):
            if message["type"] == "http.response.body":
                raise asyncio.CancelledError

        stream = _GymStream(events())
        with pytest.raises(asyncio.CancelledError):
            await stream.stream_response(send)
        assert gym.match_state()["away"] == [2]
        gym._disconnect_timeout(2, gym.match_state()["id"])
        assert gym.match_state() is None and not gym.here(2)

    asyncio.run(play())


def test_practice_pause_timing_and_stereo(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        p = ctx.new_page()
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        p.clock.install(time=now)
        p.add_init_script("""window.pans = [];
            const connect = StereoPannerNode.prototype.connect;
            StereoPannerNode.prototype.connect = function(...args) {
                pans.push(this.pan.value);
                return connect.apply(this, args);
            };""")
        p.goto(origin + "/office/gym")
        expect(p.locator("#gy-people li")).to_have_count(1)
        p.clock.pause_at(now + timedelta(minutes=1))
        p.tap("#gy-practice")
        p.tap("#gy-begin")
        expect(p.locator("#gy-audio")).to_have_text("Sound on")
        advance = p.clock.run_for
        advance(500)
        p.tap("#gy-hold")
        p.clock.fast_forward(30000)
        expect(p.locator("#gy-resume")).to_be_visible()
        expect(p.locator("#gy-ball")).to_be_hidden()
        p.tap("#gy-continue")
        advance(700 + 1550)
        expect(p.locator(".gy-ready")).to_be_visible()
        assert 0 < p.locator("#gy-window").evaluate("el => +el.style.getPropertyValue('--approach')") < 1
        p.evaluate("""() => {
            Object.defineProperty(document,'hidden',{value:true,configurable:true});
            document.dispatchEvent(new Event('visibilitychange'));
        }""")
        p.clock.fast_forward(30000)
        expect(p.locator("#gy-paused-note")).to_contain_text("Ball 1/8")
        p.evaluate("delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))")
        p.tap("#gy-continue")
        advance(390)  # The returning player gets 550 ms to find the incoming ball.
        p.tap("#gy-left")
        expect(p.locator("#gy-left")).to_have_class("gy-gold gy-aim")
        advance(1300)
        expect(p.locator("#gy-status")).to_have_text("160 ms early")
        expect(p.locator("#gy-progress .gy-missed")).to_have_count(1)
        p.clock.fast_forward(1050)
        advance(420 + 1722)
        p.tap("#gy-right")
        advance(1100)
        expect(p.locator("#gy-status")).to_have_text("Perfect")
        expect(p.locator("#gy-progress .gy-good")).to_have_count(1)
        assert p.evaluate("pans.some(x => x < 0) && pans.some(x => x > 0)")
        p.keyboard.press("KeyP")
        p.tap("#gy-end-solo")
        p.clock.fast_forward(8000)
        expect(p.locator("#gy-map")).to_be_visible()
        expect(p.locator("#gy-ball")).to_be_hidden()
        browser.close()


def test_live_weak_contact_sets_up_a_smash_after_the_first_return(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: clock[0])
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    for invalid in ("smash", "perfect", [], False):
        assert gym.hit(2, mid, 0, shot=1, quality=invalid) == "quality"
    assert gym.hit(2, mid, 0, shot=1, quality="weak", fast=True) == "quality"
    assert gym.hit(2, mid, 0, shot=1, quality="weak") is None
    assert gym.match_state()["target"] == "deep"
    assert gym.hit(1, mid, 1, shot=2, quality="weak") is None
    pop = gym.snapshot()["match"]
    assert (pop["style"], pop["target"], pop["quality"]) == ("normal", "high", "weak")
    clock[0] += 2
    assert gym.hit(2, mid, 2, shot=3, quality="great") is None
    smash = gym.snapshot()["match"]
    assert (smash["style"], smash["source"], smash["quality"]) == ("smash", "high", "great")
    assert gym.miss(1, mid, 3, shot=4) is None
    assert gym.match_state()["quality"] == "good"


def test_pickleball_rally_glow_and_timing_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        # Track real sources, including any duplicate loops started between tiers.
        page.add_init_script("""
            window.layers = new Set();
            window.started = 0;
            const proto = AudioBufferSourceNode.prototype;
            const start = proto.start, stop = proto.stop;
            proto.start = function(...args) {
                if (this.loop) { layers.add(this); started++; }
                return start.apply(this, args);
            };
            proto.stop = function(...args) {
                layers.delete(this);
                return stop.apply(this, args);
            };
        """)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        page.evaluate("Math.random = () => .99")
        assert page.evaluate("""[-222,-221,-129,-128,-88,0,88,89,128,129,150,151].map(
            d => pickleQuality(d, 88, 221, 180))""") == [
            "weak", "good", "good", "great", "perfect", "perfect",
            "perfect", "great", "great", "good", "good", "weak"]
        panel = page.locator("#gy-court-panel")
        ball = page.locator("#gy-ball")
        page.tap("#gy-solo")
        advance = page.clock.run_for
        advance(1400 + 1470)
        page.tap("#gy-hit")
        advance(150)
        expect(page.locator("#gy-status")).to_have_text("Great!")
        assert panel.get_attribute("data-quality") == "great"
        # Hold the middle against a predictable opponent. Keep dinks short
        # once it advances, so even at the speed cap it can reach the ball.
        colors = set()
        lengths = []
        lighting = page.locator("#gy-light")
        for count, heat in [(4, None), (5, "gold"), (10, "orange"), (15, "fire"),
                            (20, "blue"), (30, "electric")]:
            for _ in range(180):
                current, perfect = page.evaluate("""() => [
                    +document.querySelector('#gy-rally').textContent, !!document.querySelector('.gy-perfect')]""")
                if current == count:
                    break
                if perfect:
                    page.keyboard.press("ArrowDown")
                    page.keyboard.press("Space")
                advance(90)
            assert current == count
            assert panel.get_attribute("data-heat") == heat
            expected = 1 + int(count >= 5) + int(count >= 10)  # Court, crowd, heartbeat.
            assert page.evaluate("[layers.size, started]") == [expected, expected]
            assert page.evaluate("[...layers].every(s => s.buffer.getChannelData(0).some(v => v !== 0))")
            colors.add(ball.evaluate("el => getComputedStyle(el).boxShadow"))
            assert (lighting.evaluate("el => getComputedStyle(el).boxShadow") != "none") == bool(heat)
            advance(340)
            lengths.append(page.locator("#gy-trail").evaluate("el => parseFloat(el.style.width)"))
        assert len(colors) == 6
        assert all(a < b for a, b in zip(lengths, lengths[1:]))
        page.tap("#gy-hold")
        assert page.evaluate("layers.size") == 0
        page.tap("#gy-continue")
        assert page.evaluate("layers.size") == 3
        page.tap("#gy-audio")
        assert page.evaluate("layers.size") == 0
        page.tap("#gy-audio")
        assert page.evaluate("layers.size") == 3
        page.emulate_media(reduced_motion="reduce")
        expect(page.locator("#gy-trail")).to_be_hidden()
        assert panel.get_attribute("data-heat") == "electric"
        advance(2100)
        assert page.evaluate("layers.size") == 0
        assert panel.get_attribute("data-heat") is None
        expect(lighting).to_have_css("box-shadow", "none")
        browser.close()


def test_save_needs_pressure_and_floats_high(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: clock[0])
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    assert gym.hit(2, mid, 0, shot=1, quality="save") == "quality"
    assert gym.hit(2, mid, 0, shot=1, choice="dink") is None
    for choice in ("lob", "dink"):
        assert gym.hit(1, mid, 1, shot=2, quality="save", choice=choice) == "quality"
    assert gym.hit(1, mid, 1, shot=2, quality="save") is None
    assert gym.match_state()["target"] == "high"
    clock[0] += 2
    assert gym.hit(2, mid, 2, shot=3) is None
    assert gym.match_state()["style"] == "smash"
    assert gym.hit(1, mid, 3, shot=4, quality="save") is None
    state = gym.match_state()
    assert (state["style"], state["target"], state["quality"]) == ("normal", "high", "save")
    assert state["stats"]["1"]["normal"] == 2


def test_solo_save_and_match_replays(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        advance = page.clock.run_for
        # Force a dink to the baseline player. Save after the ordinary late window.
        page.evaluate("Math.random = () => .4")
        page.tap("#gy-solo")
        advance(1400 + 1580)
        page.tap("#gy-hit")
        advance(1380)
        expect(page.locator("#gy-flight-label")).to_have_text("Dink")
        page.tap('[data-choice="lob"]')
        for _ in range(40):
            if page.locator(".gy-rescue").count():
                break
            advance(50)
        expect(page.locator("#gy-status")).to_have_text("Save!")
        page.tap("#gy-right")
        expect(page.locator("#gy-court-panel")).to_have_attribute("data-quality", "save")
        expect(page.locator("#gy-status")).to_have_text("Clutch save!")
        expect(page.locator("#gy-flight-label")).to_have_text("Pop-up")
        advance(1730)
        expect(page.locator("#gy-flight-label")).to_have_text("Smash")
        # Start a fresh match and win five quick points on Beginner.
        page.tap("#gy-solo")
        page.tap("#gy-level")
        page.tap("[name=level][value=beginner]")
        page.evaluate("Math.random = () => .01")
        page.tap("#gy-begin")
        for point in range(5):
            advance((1400 if point == 0 else 1950) + 1959)
            page.tap('[data-choice="dink"]')
            page.tap("#gy-right")
            advance(1555)
            expect(page.locator("#gy-bottom-score")).to_have_text(str(point + 1))
        expect(page.locator("#gy-replay-title")).to_have_text("Winning shot")
        expect(page.locator("#gy-shots")).to_be_hidden()
        expect(page.locator("#gy-result")).to_be_hidden()
        expect(page.locator("#gy-replay-grade")).to_have_text("Perfect")
        expect(page.locator("#gy-replay-next")).to_be_hidden()
        page.keyboard.press("ArrowLeft")
        advance(450)
        page.tap("#gy-replay-toggle")
        expect(page.locator("#gy-replay-toggle")).to_have_text("Play")
        frozen = page.locator("#gy-ball").get_attribute("style")
        advance(3200)
        assert page.locator("#gy-ball").get_attribute("style") == frozen
        expect(page.locator("#gy-result")).to_be_hidden()
        # A one-shot clip still has the original serve. Rehearsing it cannot
        # change the score or skip the pending celebration.
        page.tap("#gy-practice-shot")
        advance(900 + 1959)
        page.tap("#gy-left")
        advance(40)
        expect(page.locator("#gy-shot-original")).to_have_text("Perfect · Right")
        expect(page.locator("#gy-shot-new")).to_have_text("Perfect · Left")
        page.tap("#gy-shot-back")
        expect(page.locator("#gy-replay-toggle")).to_be_focused()
        assert page.locator("#gy-ball").get_attribute("style") == frozen
        page.keyboard.press("Space")
        advance(1400)
        expect(page.locator("#gy-ball")).to_be_visible()
        expect(page.locator("#gy-court[data-slow]")).to_have_count(1)
        assert .8 < page.locator("#gy-replay-progress").evaluate("el => el.position") < 1
        advance(520)
        expect(page.locator("#gy-finish")).to_have_text("Game!")
        advance(650)
        expect(page.locator("#gy-court[data-slow]")).to_have_count(0)
        expect(page.locator("#gy-summary")).to_contain_text("5–0")
        expect(page.locator("#gy-retry-play")).to_be_hidden()
        expect(page.locator("#gy-earned")).to_have_text("+45 XP")
        expect(page.locator("#gy-earned-note")).to_have_text("Lagoon court unlocked")
        page.set_viewport_size({"width": 844, "height": 390})
        change = page.locator("#gy-reselect").bounding_box()
        done = page.locator("#gy-done").bounding_box()
        assert change["y"] == done["y"] and done["x"] > change["x"]
        page.set_viewport_size({"width": 390, "height": 844})
        page.tap("#gy-replay-best")
        expect(page.locator("#gy-replay-title")).to_have_text("Best rally")
        expect(page.locator("#gy-replay-grade")).to_have_text("Serve")
        expect(page.locator("#gy-replay-prev")).to_be_disabled()
        expect(page.locator("#gy-rally")).to_have_text("0")
        advance(1500)
        expect(page.locator("#gy-rally")).to_have_text("1")
        page.tap("#gy-skip")
        expect(page.locator("#gy-ball")).to_be_hidden()
        page.tap("#gy-replay-last")
        page.keyboard.press("Escape")
        expect(page.locator("#gy-replay-last")).to_be_focused()
        advance(4000)
        expect(page.locator("#gy-summary")).to_contain_text("Perfect hits 5/5")
        expect(page.locator(".gy-combo-best")).to_have_text("New combo record ×5")
        expect(page.locator("#gy-combo-records b")).to_have_text(["×5", "—", "—", "—"])
        page.tap("#gy-coach-open")
        expect(page.locator("#gy-coach-focus")).to_have_text("Switch corners")
        expect(page.locator("#gy-coach-sample")).to_have_text("5 returns · 0 misses")
        expect(page.locator("#gy-training-note")).to_contain_text("All recorded returns were Perfect")
        expect(page.locator("#gy-coach-shots button")).to_have_count(5)
        expect(page.locator("#gy-coach-detail")).to_contain_text("Dink · Right · Perfect")
        page.tap("#gy-coach-close")
        page.tap("#gy-award")
        expect(page.locator("#gy-rank-total")).to_have_text("45 XP")
        expect(page.locator("#gy-rank-title")).to_contain_text("Level 2")
        expect(page.locator("[data-record=wins]")).to_have_text("1")
        expect(page.locator("[data-record=perfect]")).to_have_text("5")
        expect(page.locator("#gy-tour-count")).to_have_text("0/6")
        page.tap("#gy-courts [data-court=lagoon]")
        page.tap("#gy-record-close")
        page.tap("#gy-again")
        expect(page.locator("#gy-bottom-score")).to_have_text("0")
        expect(page.locator("#gy-playback")).to_be_hidden()
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "lagoon")
        assert not errors
        browser.close()


def test_live_finish_replay_is_local_and_optional(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, actions = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844})
            ctx.add_cookies([cookie])
            page = ctx.new_page()
            page.on("request", lambda req: actions.append(req.url) if req.method == "POST" else None)
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        watcher.emulate_media(reduced_motion="reduce")
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.get_by_role("button", name="Challenge Clover").click()
        b.click("#gy-accept")
        b.wait_for_function("() => !!document.querySelector('.gy-ready')", timeout=5500)
        b.click("#gy-right")
        expect(a.locator("#gy-replay-title")).to_have_text("Winning shot")
        expect(watcher.locator("#gy-winner")).to_contain_text("Clover wins")
        expect(watcher.locator("#gy-playback")).to_be_hidden()
        expect(b.locator("#gy-skip")).to_be_visible()
        assert gym.match_state() is None
        a.click("#gy-skip")
        b.keyboard.press("Escape")
        watcher.click("#gy-replay-best")
        expect(watcher.locator("#gy-rally")).to_have_text("0")
        watcher.click("#gy-skip")
        for page in pages:
            expect(page.locator("#gy-summary")).to_contain_text("Best rally 1")
        expect(a.locator("#gy-award")).to_be_hidden()
        expect(watcher.locator("#gy-award")).to_be_hidden()
        expect(watcher.locator("#gy-coach-open")).to_be_hidden()
        a.click("#gy-coach-open")
        expect(a.locator("#gy-coach-sample")).to_have_text("0 returns · 1 miss")
        a.keyboard.press("Escape")
        b.click("#gy-coach-open")
        expect(b.locator("#gy-coach-sample")).to_have_text("1 return · 0 misses")
        expect(b.locator("#gy-coach-detail")).to_contain_text("Right")
        b.click("#gy-coach-close")
        expect(b.locator("#gy-award")).to_be_visible()
        b.click("#gy-award")
        expect(b.locator("[data-record=wins]")).to_have_text("1")
        expect(b.locator("[data-record=best]")).to_have_text("1")
        b.click("#gy-record-close")
        b.click("#gy-replay-last")
        b.click("#gy-replay-toggle")
        b.click("#gy-practice-shot")
        expect(b.locator("#gy-window")).to_be_visible()
        a.click("#gy-rematch")
        expect(b.locator("#gy-invite")).to_be_visible()
        expect(b.locator("#gy-playback")).to_be_hidden()
        expect(b.locator("#gy-window")).to_be_hidden()
        expect(b.locator("#gy-shots")).to_be_hidden()
        b.click("#gy-decline")
        assert len([url for url in actions if url.endswith(("/hit", "/miss"))]) == 2
        browser.close()


def test_opponent_styles_respond_to_shot_history(gym_server):
    from playwright.sync_api import sync_playwright
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        styles = page.evaluate("""() => {
            const ball = {origin:1, lane:-1, rally:1, style:"normal", target:"deep",
                          net:false, receiver_net:false};
            const results = {};
            for (const option of document.querySelectorAll("#gy-style option")) {
              const ai = pickleOpponent("intermediate", () => .5, option.value);
              const serve = ai.serve();
              const first = ai.chase(ball);
              const opener = ai.reply();
              ai.chase({...ball, rally:3});
              const repeat = ai.reply();
              const switchSide = ai.chase({...ball, lane:1, rally:5});
              const scramble = ai.reply(true);
              ai.chase({...ball, target:"high", style:"lob", rally:7});
              const overhead = ai.reply();
              results[option.value] = {serve, first, opener, repeat, switchSide, scramble, overhead};
            }
            return results;
        }""")
        assert len(styles) == 8
        baseline = styles["balanced"]
        for item in styles.values():
            assert item["serve"] == baseline["serve"]
            assert item["scramble"]["quality"] == "weak"
            assert item["scramble"]["target"] == "high"
            assert item["overhead"]["style"] == "smash"
        assert styles["spin"]["opener"]["spin"] == "back"
        assert styles["spin"]["repeat"]["spin"] == "side"
        assert styles["spin"]["repeat"]["cover"] < 0
        assert styles["spin"]["switchSide"]["required"] > baseline["switchSide"]["required"]
        assert "spin" not in styles["spin"]["scramble"]
        assert "spin" not in styles["spin"]["overhead"]
        assert styles["banger"]["opener"]["style"] == "drive"
        assert styles["wall"]["first"]["required"] < baseline["first"]["required"]
        assert styles["wall"]["opener"]["lane"] == 0
        assert styles["trickster"]["opener"]["style"] == "dink"
        assert styles["trickster"]["repeat"]["style"] == "lob"
        assert styles["dinker"]["repeat"]["style"] == "dink"
        assert styles["dinker"]["repeat"]["net"] is True
        assert styles["sniper"]["opener"]["lane"] == -1
        assert styles["counter"]["opener"]["style"] == "normal"
        assert styles["counter"]["repeat"]["style"] == "drive"
        assert styles["counter"]["switchSide"]["required"] > baseline["switchSide"]["required"]
        reads = page.evaluate("""() => {
            const ball = {origin:-1, lane:1, rally:1, spin:"back", style:"drive", target:"deep",
                          net:false, receiver_net:false};
            function second(spin, net) {
              const ai = pickleOpponent("intermediate", () => .8, "spin");
              ai.chase(ball);
              ai.reply();
              ai.chase({...ball, lane:-1, rally:3, spin, net});
              const shot = ai.reply();
              const tip = ai.tip;
              ai.chase({...ball, rally:5});
              return [shot.spin, shot.style, tip, ai.tip];
            }
            return [second("back", false), second("flat", false), second("flat", true)];
        }""")
        assert reads == [["top", "drive", "Vary your backspin returns", ""],
                         ["back", "dink", "", ""], ["back", "lob", "", ""]]
        for level in ("beginner", "intermediate", "advanced", "champion"):
            spins = page.evaluate("""level => {
                const ai = pickleOpponent(level, () => .2, "spin");
                return Array.from({length:16}, (_, i) => {
                  if (!(i % 3)) ai.serve();
                  ai.chase({origin:1, lane:-1, rally:1 + 2 * (i % 3), spin:"top",
                            style:"drive", target:"deep", net:false, receiver_net:false});
                  return ai.reply().spin;
                });
            }""", level)
            assert spins[:2] == ["top", "back"]
            assert all(a != b for a, b in zip(spins, spins[1:]))
            assert all(set(spins[i:i+4]) == {"top", "side", "back"} for i in range(len(spins) - 3))
        browser.close()


def test_spin_master_solo_and_coaching_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.evaluate("Math.random = () => .2")
        page.tap("#gy-level")
        page.select_option("#gy-style", "spin")
        for width, height in [(320, 568), (568, 320), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            expect(page.locator("#gy-begin")).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-style").evaluate("""e => {
                const ctx = document.createElement("canvas").getContext("2d"), s = getComputedStyle(e);
                ctx.font = s.font;
                return ctx.measureText("Spin Master").width + parseFloat(s.paddingRight) <= e.clientWidth;
            }""")
        page.tap("#gy-begin")
        skip(1400)
        panel = page.locator("#gy-court-panel")
        assert not panel.get_attribute("data-spin")
        for i, (spin, label) in enumerate([("top", "Drive Topspin"), ("back", "Dink Backspin"),
                                           ("side", "Drive Sidespin")]):
            if i < 2:
                page.tap("#gy-spin")
                page.tap("#gy-tactics [role=group] [data-spin=top]")
            for _ in range(35):
                if page.locator(".gy-perfect").count():
                    break
                skip(80)
            assert page.locator(".gy-perfect").count()
            page.tap("#gy-left")
            for _ in range(40):
                if page.locator("#gy-window").is_visible() and page.locator("#gy-rally").text_content() == str(i * 2 + 2):
                    break
                skip(60)
            expect(panel).to_have_attribute("data-spin", spin)
            expect(page.locator("#gy-flight-label")).to_have_text(label)
            skip(535)
            if i == 0:
                page.tap("#gy-hold")
                skip(30000)
                expect(page.locator("#gy-paused-note")).to_contain_text("Spin Master · Intermediate")
                page.tap("#gy-continue")
        skip(2400)
        expect(page.locator("#gy-rival-result b")).to_have_text("0–1")
        expect(page.locator("#gy-earned")).to_be_visible()
        page.tap("#gy-coach-open")
        expect(page.locator("#gy-coach-focus")).to_have_text("Read the bounce")
        page.tap("#gy-coach-practice")
        expect(page.locator("[name=drill][value=lab]")).to_be_checked()
        page.tap("#gy-setup header button")
        page.reload()
        expect(page.locator("#gy-level")).to_contain_text("Spin Master")
        page.tap("#gy-rank-open")
        page.tap("#gy-show-rivals")
        expect(page.locator("#gy-rival-name")).to_have_text("Spin Master")
        expect(page.locator("#gy-rival-roster [data-style=spin] small")).to_have_text("0W · 1L")
        expect(page.locator("#gy-rival-play")).to_contain_text("revenge match")
        page.select_option("#gy-rival-level", "beginner")
        page.tap("#gy-rival-play")
        page.evaluate("Math.random = () => .01")
        page.tap("#gy-begin")
        page.clock.run_for(1400 + 1959)
        page.tap('[data-choice="dink"]')
        page.tap("#gy-right")
        page.clock.run_for(5000)
        expect(page.locator("#gy-rival-result b")).to_have_text("1–0")
        page.tap("#gy-award")
        expect(page.locator("#gy-tour-count")).to_have_text("0/6")
        assert not errors
        browser.close()


def test_opponent_picker_and_solo_style_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.tap("#gy-level")
        picker = page.locator("#gy-style")
        expect(picker).to_have_value("balanced")
        page.tap("#gy-style-prev")
        expect(picker).to_have_value("spin")
        page.tap("#gy-style-prev")
        expect(picker).to_have_value("counter")
        for width, height in [(320, 568), (360, 640), (740, 320), (844, 390), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            expect(page.locator("#gy-begin")).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-setup").evaluate("e => e.scrollWidth <= e.clientWidth")
        page.tap("#gy-begin")
        page.tap("#gy-solo")
        page.tap("#gy-level")
        page.tap("#gy-style-next")
        expect(picker).to_have_value("spin")
        page.tap("#gy-style-next")
        expect(picker).to_have_value("balanced")
        picker.select_option("dinker")
        expect(page.locator("#gy-style-hint")).to_contain_text("soft shots")
        page.tap('[name=level][value=advanced]')
        page.tap("#gy-begin")
        expect(page.locator("#gy-status")).to_contain_text("Dink Master · Advanced")
        page.tap("#gy-solo")
        page.reload()
        expect(page.locator("#gy-level")).to_contain_text("Dink Master")
        page.tap("#gy-level")
        expect(picker).to_have_value("dinker")
        expect(page.locator('[name=level][value=advanced]')).to_be_checked()
        picker.select_option("wall")
        page.tap("#gy-setup header button")
        page.tap("#gy-practice")
        expect(page.locator("#gy-opponent")).to_be_hidden()
        page.tap("#gy-setup header button")
        page.clock.pause_at(now + timedelta(minutes=1))
        page.evaluate("Math.random = () => .6")
        page.tap("#gy-solo")
        expect(page.locator("#gy-status")).to_contain_text("Dink Master · Advanced")
        page.clock.run_for(1400 + 1485)
        page.tap("#gy-hit")
        page.clock.run_for(1380)
        expect(page.locator("#gy-flight-label")).to_have_text("Dink")
        page.tap("#gy-hold")
        expect(page.locator("#gy-paused-note")).to_contain_text("Dink Master · Advanced")
        page.tap("#gy-end-solo")
        assert not errors
        browser.close()


def test_pickleball_progress_tour_and_storage(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        key = "office.gym.progress.v1." + page.locator("#gym").get_attribute("data-me")
        page.evaluate("""key => localStorage.setItem(key, JSON.stringify({
          xp:1560, beaten:['wall','dinker','sniper','trickster','counter','wall','unknown'],
          court:'gold', matches:44, wins:21, perfect:180, best:22, drills:8, drillBest:7
        }))""", key)
        page.reload()
        page.clock.pause_at(now + timedelta(minutes=1))
        expect(page.locator("#gy-rank")).to_have_text("Level 10")
        for width, height in [(320, 568), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            rank = page.locator("#gy-rank-open").bounding_box()
            assert rank["y"] + rank["height"] <= page.locator("#gy-court-label").bounding_box()["y"]
            assert page.locator("#gy-solo").bounding_box()["y"] > height / 2
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-tour-count")).to_have_text("5/6")
        expect(page.locator("#gy-courts [data-court=gold]")).to_be_disabled()
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "classic")
        for width, height in [(320, 568), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            assert page.locator("#gy-records").evaluate("e => e.scrollWidth <= e.clientWidth")
            expect(page.locator("#gy-record-close")).to_be_in_viewport(ratio=.99)
        page.tap("#gy-tour [data-style=banger]")
        expect(page.locator("#gy-style")).to_have_value("banger")
        page.tap("[name=level][value=beginner]")
        page.evaluate("Math.random = () => .01")
        page.tap("#gy-begin")
        page.clock.run_for(1400 + 1959)
        page.tap('[data-choice="dink"]')
        page.tap("#gy-right")
        page.clock.run_for(5000)
        expect(page.locator("#gy-earned-note")).to_have_text("Gold court unlocked")
        page.tap("#gy-award")
        expect(page.locator("#gy-tour-count")).to_have_text("6/6")
        page.tap("#gy-courts [data-court=gold]")
        page.reload()
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "gold")
        ctx.add_cookies([cookies[0]])
        page.reload()
        expect(page.locator("#gy-rank")).to_have_text("Level 1")
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "classic")
        ctx.add_cookies([cookies[1]])
        page.evaluate("key => localStorage.setItem(key, 'broken')", key)
        page.reload()
        expect(page.locator("#gy-rank")).to_have_text("Level 1")
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
        page.reload()
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-record-storage")).to_contain_text("resets when you reload")
        assert not errors
        browser.close()


def test_pickleball_progress_caps_and_duplicate_live_results(gym_server, monkeypatch):
    from datetime import datetime
    from playwright.sync_api import sync_playwright, expect
    import tzutil as tz
    # Two wins are needed for this day's match bonus.
    monkeypatch.setattr(tz, "now_local", lambda: datetime(2026, 10, 20, 9))
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[1]])
        # Drive the scoring module directly in two tabs with the same finished match.
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        first, other = ctx.new_page(), ctx.new_page()
        for page in (first, other):
            page.goto(origin + "/office/gym")
            page.evaluate("window.records = pickleProgress(document.querySelector('#gym').dataset.me, {})")
        for page in (first, other):
            page.evaluate("records.finish({liveId:'same', won:false, returns:40, perfect:15, best:32})")
        expect(first.locator("#gy-earned")).to_have_text("+55 XP")
        other.click("#gy-rank-open")
        expect(other.locator("#gy-rank-total")).to_have_text("55 XP")
        expect(other.locator("[data-record=matches]")).to_have_text("1")
        expect(other.locator("[data-record=perfect]")).to_have_text("15")
        expect(other.locator("[data-record=wins]")).to_have_text("0")
        first.evaluate("records.finish({liveId:'next', won:true, returns:1, perfect:0, best:1})")
        expect(other.locator("#gy-rank-total")).to_have_text("86 XP")
        expect(other.locator("[data-record=best]")).to_have_text("32")
        for page in (first, other):
            page.evaluate("records.finish({liveId:'covered', won:true, returns:0, perfect:0, best:50, noOpportunity:true})")
        expect(first.locator("#gy-earned")).to_have_text("+15 XP")
        expect(first.locator("#gy-earned-bonus")).to_be_hidden()
        expect(other.locator("#gy-rank-total")).to_have_text("101 XP")
        expect(other.locator("[data-record=best]")).to_have_text("32")
        expect(other.locator("[data-record=matches]")).to_have_text("3")
        first.evaluate("records.finish({liveId:'missed', won:true, returns:0, perfect:0, best:50})")
        expect(first.locator("#gy-rank-total")).to_have_text("101 XP")
        browser.close()


def test_daily_goal_picker_and_phone_layout(gym_server, monkeypatch):
    from datetime import datetime
    from playwright.sync_api import sync_playwright, expect
    import tzutil as tz
    monkeypatch.setattr(tz, "now_local", lambda: datetime(2026, 10, 20, 9))
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        for width, height in [(320, 568), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            button = page.locator("#gy-daily-open").bounding_box()
            rank = page.locator("#gy-rank-open").bounding_box()
            assert button["height"] >= 44
            assert (rank["x"] + rank["width"] < button["x"] or
                    rank["y"] + rank["height"] < button["y"])
            assert button["y"] + button["height"] < page.locator("#gy-court-label").bounding_box()["y"]
            page.tap("#gy-daily-open")
            expect(page.locator("#gy-daily")).to_be_visible()
            assert page.locator("#gy-records").evaluate("el => el.scrollWidth <= el.clientWidth")
            page.locator("#gy-daily-rival").scroll_into_view_if_needed()
            expect(page.locator("#gy-record-close")).to_be_in_viewport(ratio=.99)
            page.tap("#gy-daily-rival")
            expect(page.locator("#gy-style")).to_have_value("sniper")
            page.tap("#gy-setup header button")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-lifetime")).to_be_visible()
        page.tap("#gy-show-daily")
        expect(page.locator("#gy-daily-match")).to_contain_text("Win 2 matches")
        page.tap("#gy-daily-match")
        expect(page.locator("#gy-style")).to_have_value("balanced")
        page.tap("#gy-setup header button")
        browser.close()


def test_daily_goals_reward_once_and_reset_at_office_midnight(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    import tzutil as tz
    monkeypatch.setattr(tz, "now_local", lambda: datetime(2026, 10, 20, 23, 55))
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(timezone_id="America/New_York")
        ctx.add_cookies([cookies[1]])
        # Supply completed matches directly while advancing the phone clock by days.
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        now = datetime(2026, 10, 20, 12, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        page.clock.pause_at(now + timedelta(seconds=30))
        page.evaluate("window.records = pickleProgress(document.querySelector('#gym').dataset.me, {})")
        page.click("#gy-daily-open")

        def finish(**result):
            page.evaluate("result => records.finish(result)", result)

        expect(page.locator("#gy-daily-reset")).to_contain_text("Oct 20")
        finish(hits=7, exercise="aim")
        finish(hits=3, exercise="touch")
        expect(page.locator("#gy-daily-drill")).to_contain_text("3/5")
        finish(hits=2, exercise="touch")
        expect(page.locator("#gy-earned")).to_have_text("+16 XP")
        finish(hits=5, exercise="touch")
        expect(page.locator("#gy-earned")).to_have_text("+15 XP")
        finish(returns=3, perfect=1, best=4, won=True, liveId="match-1")
        finish(returns=3, perfect=1, best=4, won=True, liveId="match-1")
        expect(page.locator("#gy-daily-match")).to_contain_text("1/2")
        page.reload()
        page.evaluate("window.records = pickleProgress(document.querySelector('#gym').dataset.me, {})")
        page.click("#gy-daily-open")
        finish(returns=1, perfect=0, best=1, won=True, style="sniper")
        expect(page.locator("#gy-earned")).to_have_text("+66 XP")
        expect(page.locator("#gy-earned-bonus")).to_have_text("Includes +35 daily XP")
        expect(page.locator("#gy-daily-score")).to_have_text("3/3")
        expect(page.locator("#gy-streak")).to_have_text("1-day streak")
        page.clock.fast_forward(301000)
        expect(page.locator("#gy-daily-reset")).to_contain_text("Oct 21")
        expect(page.locator("#gy-daily-score")).to_have_text("0/3")
        for i in range(2):
            finish(returns=3, perfect=0, best=5, won=False)
        expect(page.locator("#gy-daily-match")).to_contain_text("5/8")
        finish(returns=5, perfect=1, best=9, won=False)
        expect(page.locator("#gy-streak")).to_have_text("2-day streak")
        page.clock.fast_forward(2 * 86400000)
        expect(page.locator("#gy-streak")).to_have_text("Start a streak")
        expect(page.locator("#gy-best-streak")).to_have_text("Best 2")
        finish(returns=4, perfect=2, best=4, won=False)
        expect(page.locator("#gy-daily-match")).to_contain_text("1/3")
        browser.close()


def test_victory_moves_titles_and_motion_preferences(gym_server):
    from playwright.sync_api import sync_playwright, expect
    import storage as st

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 568}, reduced_motion="no-preference")
        ctx.add_cookies([cookies[0]])
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        moves = page.evaluate("""kinds => {
            document.querySelector('#gy-court-panel').hidden = document.querySelector('#gy-result').hidden = false;
            window.podium = pickleVictory();
            return kinds.map(kind => {
                document.querySelector('#gym').dataset.kind = kind;
                podium.show(1);
                const [animation] = document.querySelector('#gy-victory-pet').getAnimations();
                return animation.effect.getKeyframes().map(k => k.transform).join(' ');
            });
        }""", sorted(st.AVATAR_KEYS))
        assert len(set(moves)) == len(st.AVATAR_KEYS)
        expect(page.locator("#gy-comeback")).to_be_hidden()
        assert page.evaluate("""() => {
            podium.show(2);
            return document.querySelector('#gy-podium').getAnimations().length === 1 &&
                document.querySelectorAll('#gy-streamers i').length === 16;
        }""")
        assert page.evaluate("""() => {
            podium.show(2, true);
            return document.querySelectorAll('#gy-streamers i').length > 0 &&
                document.querySelector('#gy-victory-cup').getAnimations().length === 1;
        }""")
        expect(page.locator("#gy-comeback")).to_have_text("2-point comeback")
        page.emulate_media(reduced_motion="reduce")
        expect(page.locator("#gy-streamers i")).to_have_count(0)
        page.evaluate("podium.show(3, true)")
        expect(page.locator("#gy-victory-cup")).to_be_visible()
        expect(page.locator("#gy-comeback")).to_have_text("3-point comeback")
        assert not page.locator("#gy-victory").evaluate("el => el.getAnimations({subtree:true}).length")
        page.evaluate("podium.reset()")
        expect(page.locator("#gy-victory")).to_be_hidden()
        browser.close()


def _track_match_sounds(page):
    page.add_init_script("""
        window.courtSounds = [];
        const proto = AudioBufferSourceNode.prototype;
        const start = proto.start, stop = proto.stop;
        proto.start = function(when) {
            courtSounds.push({source:this, ms:Math.round(this.buffer.duration*1000),
                loop:this.loop, start:when, offset:arguments[1] ?? 0, delay:when-this.context.currentTime});
            return start.apply(this, arguments);
        };
        proto.stop = function() {
            const entry = courtSounds.find(s => s.source === this);
            if (entry) entry.stopped = true;
            return stop.apply(this, arguments);
        };
    """)


def _open_court_audio(page):
    from pathlib import Path
    controls = ("mixer audio music retry court mix-open effects-switch music-switch "
                "vibration-switch workout-switch").split()
    page.goto("data:text/html," + "".join(f"<button id='gy-{name}'>test</button>" for name in controls))
    page.add_script_tag(path=Path(__file__).resolve().parents[1] / "static/js/office_gym_audio.js")
    page.evaluate("window.audio = officeGymAudio(); audio.view('court')")
    page.keyboard.press("ArrowLeft")


def test_adaptive_music_stays_in_time_and_follows_match_state():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        _track_match_sounds(page)
        page.add_init_script("""
            const connect = AudioBufferSourceNode.prototype.connect;
            AudioBufferSourceNode.prototype.connect = function(output) {
                this.level = output.gain;
                return connect.apply(this, arguments);
            };
            window.playing = () => courtSounds.filter(s => s.loop && !s.stopped);
            window.levels = () => playing().map(s => s.source.level.value);
            window.musicSwitch = value => {
                const toggle = document.getElementById("gy-music-switch");
                toggle.checked = value;
                toggle.dispatchEvent(new Event("change"));
            };
        """)
        _open_court_audio(page)
        page.click("#gy-audio")  # Music must work even with the other sounds muted.
        page.evaluate("audio.rally('electric', 'drive')")
        assert page.evaluate("playing().length") == 0
        page.evaluate("audio.view('map'); musicSwitch(true)")
        page.wait_for_function("levels().length === 1 && levels()[0] > .95")
        page.evaluate("audio.view('court'); audio.rally('', 'serve')")
        assert page.evaluate("playing().map(s => s.ms)") == [8000, 2000, 8000]
        assert page.evaluate("levels().slice(1)") == [0, 0]
        # Each part joins at the same beat even when entering mid-phrase.
        assert page.evaluate("""playing().every(({source, start, offset}) =>
            source.buffer.getChannelData(0).some(v => v !== 0) &&
            Math.abs(offset - (start-playing()[0].start) % source.buffer.duration) < .001)""")
        page.evaluate("audio.rally('gold', 'dink')")
        page.wait_for_function("levels()[1] > .9 && levels()[2] === 0")
        page.evaluate("audio.rally('orange', 'drive')")
        page.wait_for_function("levels()[2] > .35")
        page.evaluate("audio.rally('electric', 'smash')")
        page.wait_for_function("levels()[1] > 1.9 && levels()[2] > 1")
        page.evaluate("audio.pause(true)")
        page.wait_for_function("levels().every(v => v < .01)")
        page.evaluate("audio.pause(false)")
        page.wait_for_function("levels()[2] > 1")
        page.evaluate("audio.point(true)")
        page.wait_for_function("levels()[0] > .95 && levels().slice(1).every(v => v < .01)")
        page.evaluate("audio.pressure(true)")
        page.wait_for_function("levels()[1] > 1 && levels()[2] > .35")
        assert page.evaluate("courtSounds.filter(s => s.loop).length") == 3
        page.evaluate("audio.view('map')")
        assert page.evaluate("playing().map(s => s.ms)") == [8000]
        page.evaluate("audio.view('workout')")
        assert page.evaluate("playing().length") == 0
        page.evaluate("audio.view('court'); musicSwitch(false)")
        assert page.evaluate("playing().length") == 0
        browser.close()


def test_paddle_pop_has_a_stereo_gym_tail_but_bounces_stay_short():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.add_init_script("""
            window.AudioContext = function() {
                const ctx = new OfflineAudioContext(2, 48000 * 2, 48000);
                // Let the gesture unlock the mixer before offline rendering.
                Object.defineProperty(ctx, 'state', {value:'running'});
                window.renderCourt = () => ctx.startRendering();
                return ctx;
            };
        """)
        for action in ("hit", "bounce", "pause", "leave", "mute"):
            _open_court_audio(page)
            result = page.evaluate("""async action => {
                if (action === 'bounce') audio.bounce(false, 0, 'drive');
                else audio.impact('normal', false, true, 0);
                if (action === 'pause') audio.pause(true);
                if (action === 'leave') audio.view('map');
                if (action === 'mute') document.getElementById('gy-audio').click();
                const buffer = await renderCourt();
                const left = buffer.getChannelData(0), right = buffer.getChannelData(1);
                const peak = start => left.subarray(start, start+4800)
                    .reduce((m,v) => Math.max(m, Math.abs(v)), 0);
                return {attack:peak(0), tail:peak(19200), late:peak(72000),
                    stereo:left.subarray(19200,24000).some((v,i) => Math.abs(v-right[i+19200]) > .001)};
            }""", action)
            if action == "hit":
                assert result["stereo"] and .005 < result["tail"] < result["attack"] < 1
                assert result["late"] < result["tail"] / 10
            else:
                assert result["tail"] < .0001, action
                if action == "bounce":
                    assert result["attack"] > .01
        browser.close()


def test_spatial_court_sound_and_mono_fallback():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        _track_match_sounds(page)
        page.add_init_script("""
            window.pulses = [];
            navigator.vibrate = ms => pulses.push(ms);
            window.panners = [];
            const create = AudioContext.prototype.createStereoPanner;
            AudioContext.prototype.createStereoPanner = function() {
                const node = create.call(this);
                panners.push(node);
                return node;
            };
        """)
        _open_court_audio(page)
        page.wait_for_function("document.getElementById('gy-audio').ariaPressed === 'true'")
        page.evaluate("""audio.rally('', 'drive'); audio.track(.15, 20, .2, 'drive', false)""")
        page.wait_for_function("panners[0].pan.value < -.55")
        page.evaluate("audio.track(.7, 80, .8, 'drive', false)")
        page.wait_for_function("panners[0].pan.value > .55")
        assert page.evaluate("courtSounds.length === 2 && courtSounds[0].loop && !courtSounds[1].loop")
        page.evaluate("audio.pause(true)")
        assert page.evaluate("courtSounds.every(s => s.stopped)")
        page.evaluate("""audio.pause(false);
            document.getElementById('gy-court').dataset.court = 'lagoon';
            audio.rally('', 'serve')""")
        assert page.evaluate("""courtSounds[2].stopped &&
            courtSounds[2].source.buffer !== courtSounds[3].source.buffer""")
        page.evaluate("""AudioContext.prototype.createStereoPanner = undefined;
            const vib = document.getElementById('gy-vibration-switch');
            vib.checked = true; vib.onchange(); pulses.length = 0;
            audio.impact('smash',true,false,1,'perfect');
            audio.impact('smash',false,true,-1,'perfect');
            audio.track(.35, 70, .4, 'smash', false);
            audio.footstep(false, .6, true);
            audio.view('map')""")
        assert page.evaluate("panners.length") == 1
        assert page.evaluate("pulses") == [[40, 24, 12]]
        assert page.evaluate("courtSounds.some(s => s.ms === 120)")
        assert page.evaluate("courtSounds.filter(s => s.ms === 3600 || s.loop).every(s => s.stopped)")
        browser.close()


def test_crowd_follows_the_actual_scoring_side_and_resets():
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        _track_match_sounds(page)
        _open_court_audio(page)
        expect(page.locator("#gy-audio")).to_have_attribute("aria-pressed", "true")
        # Spectators hear a positive score cue for either side. Alternate sides
        # and check that a tie and a narrow lead don't count as a streak.
        page.evaluate("""window.score = (scorer,a,b) => {
            courtSounds.length = 0;
            audio.point(true, false, {scorer,a,b});
            return courtSounds.map(s => s.ms);
        }""")
        assert 960 not in page.evaluate("score(1,1,0); score(2,1,1); score(1,2,1)")
        assert 880 in page.evaluate("score(2,2,2)")
        assert 760 in page.evaluate("score(1,3,2)")  # Applause even on a short point.
        assert 880 in page.evaluate("score(2,3,3)")
        # Missing scores on reconnect and starting a new game both break runs.
        assert 960 not in page.evaluate("audio.view('court'); score(1,1,0); score(1,2,0); score(1,4,0)")
        assert 960 not in page.evaluate("score(1,1,0); score(1,2,0); audio.view('court'); score(1,3,0)")
        # A different scoreboard (3-0 to 1-3) cannot continue a run just
        # because its total is one higher. The new run starts at 1-3.
        # When a third straight point also ties the score on a winning smash,
        # preserve the short silence and play just one crowd response.
        calls = page.evaluate("""score(1,1,3); score(1,2,3); audio.rally('', 'smash'); score(1,3,3)""")
        assert calls.count(960) == 1 and 880 not in calls and 1450 not in calls
        assert page.evaluate("courtSounds.every(s => s.delay > .15)")
        page.evaluate("audio.pause(true)")
        assert page.evaluate("courtSounds.every(s => s.stopped)")
        page.evaluate("audio.pause(false)")
        assert 960 not in page.evaluate("score(1,4,3)")
        page.click("#gy-audio")
        assert page.evaluate("score(2,4,4)") == []
        browser.close()


def test_clutch_save_has_its_own_crowd_response_after_a_smash():
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        _track_match_sounds(page)
        _open_court_audio(page)
        expect(page.locator("#gy-audio")).to_have_attribute("aria-pressed", "true")
        page.evaluate("""audio.impact('smash', true, false, 1, 'great');
            window.saveShot = () => audio.impact('normal', false, true, -1, 'save');
            saveShot(); saveShot()""")
        assert page.evaluate("courtSounds.filter(s => s.ms === 640).length") == 1
        assert page.evaluate("courtSounds.find(s => s.ms === 640).source.buffer.getChannelData(0).some(v => v)")
        page.evaluate("audio.view('map')")
        assert page.evaluate("courtSounds.find(s => s.ms === 640).stopped")
        browser.close()


def test_muting_the_crowd_keeps_paddle_contact_on_a_save():
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.add_init_script("""Object.defineProperty(window, "localStorage", {
            value: {getItem: () => JSON.stringify({volume: {crowd: 0}})}
        })""")
        _track_match_sounds(page)
        _open_court_audio(page)
        expect(page.locator("#gy-audio")).to_have_attribute("aria-pressed", "true")
        calls = page.evaluate("""audio.impact('normal', false, true, 0, 'save');
            for (const a of [2, 3, 4]) audio.point(true, false, {scorer:1, a, b:2});
            courtSounds.map(s => s.ms)""")
        assert 320 in calls
        assert not {640, 760, 880, 960}.intersection(calls)
        browser.close()


def test_smash_celebration_waits_and_can_be_cancelled():
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        _track_match_sounds(page)
        _open_court_audio(page)
        expect(page.locator("#gy-audio")).to_have_attribute("aria-pressed", "true")
        # The audio clock schedules the gap without blocking a new serve.
        page.evaluate("""audio.rally('fire', 'smash'); courtSounds.length = 0;
            audio.quiet(); audio.point(true)""")
        assert page.evaluate("courtSounds.length === 2 && courtSounds.every(s => s.delay > .15)")
        page.evaluate("audio.view('map')")
        assert page.evaluate("courtSounds.every(s => s.stopped)")
        page.evaluate("""audio.view('court'); courtSounds.length = 0;
            audio.result(true, {title:true, deficit:2, smash:true})""")
        assert page.evaluate("courtSounds.length === 4 && courtSounds.every(s => s.delay > .15)")
        page.evaluate("document.getElementById('gy-audio').click()")
        assert page.evaluate("courtSounds.every(s => s.stopped)")
        page.evaluate("""courtSounds.length = 0; audio.opening(); audio.countdown(1,true);
            audio.arm('comet'); audio.release('comet',1); audio.result(true,{title:true})""")
        assert page.evaluate("courtSounds.length") == 0
        browser.close()


def test_solo_cup_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        _track_match_sounds(page)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        # Pick a deterministic draw for three short, winnable rounds.
        page.evaluate("Math.random = () => .78")
        page.tap("#gy-cup-open")
        expect(page.locator("#gy-cup-rounds strong")).to_have_text(["The Sniper", "Dink Master", "Counterpuncher"])
        for width, height in [(320, 568), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            assert page.locator("#gy-cup").evaluate("el => el.scrollWidth <= el.clientWidth")
            expect(page.locator("#gy-cup-play")).to_be_in_viewport(ratio=.99)
        # Stop before the first return, then play the same round again.
        page.tap("#gy-cup-play")
        page.tap("#gy-solo")
        page.tap("#gy-cup-open")
        expect(page.locator("#gy-cup-play")).to_have_text("Play quarterfinal")
        for i, stage in enumerate(["Quarterfinal", "Semifinal", "Final"]):
            page.evaluate("Math.random = () => .01")
            page.tap("#gy-cup-play")
            expect(page.locator("#gy-status")).to_contain_text(stage)
            page.clock.run_for(1400 + 1959)
            page.tap('[data-choice="dink"]')
            page.tap("#gy-right")
            page.clock.run_for(5000)
            expect(page.locator("#gy-winner")).to_have_text(stage + " won!" if i < 2 else "Bronze Cup champion!")
            expect(page.locator("#gy-result")).to_have_attribute("data-victory", "title" if i == 2 else "win")
            # The extended ovation belongs only to the final. Manually replaying
            # the last shot must not trigger a second celebration.
            assert page.evaluate("courtSounds.filter(s => s.ms === 2350).length") == int(i == 2)
            expect(page.locator("#gy-victory-pet svg")).to_have_attribute("data-avatar-kind", "rabbit")
            if i < 2:
                expect(page.locator("#gy-victory-cup")).to_be_hidden()
                expect(page.locator("#gy-streamers i")).to_have_count(0)
            if i == 2:
                expect(page.locator("#gy-victory-cup")).to_be_visible()
                page.tap("#gy-coach-open")
                expect(page.locator("#gy-coach-sample")).to_have_text("1 return · 0 misses")
                page.tap("#gy-coach-close")
                page.tap("#gy-replay-last")
                page.tap("#gy-skip")
                assert page.evaluate("courtSounds.filter(s => s.ms === 2350).length") == 1
                expect(page.locator("#gy-victory-cup")).to_be_visible()
                expect(page.locator("#gy-streamers i")).to_have_count(0)
            page.tap("#gy-again")
            expect(page.locator('#gy-cup-rounds [data-state=won]')).to_have_count(i + 1)
            if i == 0:
                page.tap("[data-division=champion]")
                expect(page.locator("#gy-cup-play")).to_have_text("Play quarterfinal")
                page.tap("[data-division=beginner]")
                page.reload()
                page.tap("#gy-cup-open")
                expect(page.locator("#gy-cup-play")).to_have_text("Play semifinal")
        expect(page.locator("#gy-cup-record")).to_have_text("1 title · 1/4 trophies")
        page.tap("#gy-cup-play")
        expect(page.locator("#gy-cup-play")).to_have_text("Play quarterfinal")
        expect(page.locator("#gy-cup-rounds strong").first).not_to_have_text("The Sniper")
        page.tap("#gy-cup-play")
        page.clock.run_for(6000)  # Lose without returning the serve.
        expect(page.locator("#gy-winner")).to_have_text("Out in the quarterfinal")
        expect(page.locator("#gy-victory")).to_be_hidden()
        expect(page.locator("#gy-retry-play")).to_be_hidden()
        page.tap("#gy-again")
        expect(page.locator("#gy-cup-record")).to_have_text("1 title · 1/4 trophies")
        expect(page.locator("#gy-cup-play")).to_have_text("New draw")
        page.tap("#gy-cup-close")
        page.tap("#gy-done")
        expect(page.locator("#gy-level")).to_contain_text("Intermediate")
        page.tap("#gy-rank-open")
        expect(page.locator("[data-record=wins]")).to_have_text("3")
        expect(page.locator("#gy-tour-count")).to_have_text("3/6")
        page.tap("#gy-show-rivals")
        expect(page.locator("#gy-rival-level")).to_have_value("beginner")
        expect(page.locator("#gy-rival-run")).to_have_text("Lost last time")
        expect(page.locator("#gy-rival-roster [data-style=sniper] small")).to_have_text("1W · 0L")
        assert not errors
        browser.close()


def test_cup_trophies_and_stale_rounds(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[1]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        first, other = ctx.new_page(), ctx.new_page()

        def enter_cup(page):
            page.goto(origin + "/office/gym")
            page.evaluate("""window.cup = pickleCup(document.querySelector('#gym').dataset.me,
                            (practice, round) => window.round = round)""")
            page.click("#gy-cup-open")

        enter_cup(first)
        enter_cup(other)
        other.click("#gy-cup-play")
        for level in ["beginner", "intermediate", "advanced", "champion"]:
            first.click(f"[data-division={level}]")
            opponents = first.locator("#gy-cup-rounds strong").all_text_contents()
            assert len(set(opponents)) == 3 and "Balanced" not in opponents
            for index in range(3):
                first.click("#gy-cup-play")
                assert first.evaluate("round.index") == index
                assert first.evaluate("round.level") == level
                first.evaluate("cup.finish(round, 5, 3)")
                first.click("#gy-cup-open")
            expect(first.locator("#gy-cup-state")).to_have_text("Cup champion!")
        expect(first.locator("#gy-cup-record")).to_have_text("1 title · 4/4 trophies")
        assert other.evaluate("cup.finish(round, 0, 5)") == "Cup already updated"
        other.click("#gy-cup-open")
        other.click("[data-division=beginner]")
        expect(other.locator("#gy-cup-state")).to_have_text("Cup champion!")
        ctx.add_cookies([cookies[0]])
        enter_cup(other)
        expect(other.locator("#gy-cup-record")).to_have_text("0 titles · 0/4 trophies")
        other.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
        enter_cup(other)
        expect(other.locator("#gy-cup-save")).to_contain_text("Storage blocked")
        other.click("#gy-cup-play")
        other.evaluate("cup.finish(round, 5, 1)")
        other.click("#gy-cup-open")
        expect(other.locator("#gy-cup-play")).to_have_text("Play semifinal")
        browser.close()


def test_coach_recommendations_and_partial_live_sample(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[1]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        page.evaluate("""() => {
          window.coach = pickleCoach({});
          window.contact = (delta, quality) => coach.record({
            delta, lane:0, play:{quality, style:"normal", target:"deep"}
          });
        }""")
        focus = page.locator("#gy-coach-focus")
        page.evaluate("contact(-180, 'good'); coach.report({attempts:1})")
        expect(focus).to_have_text("Wait a little longer")
        page.evaluate("contact(134, 'good'); contact(137, 'good'); coach.report({attempts:3})")
        expect(focus).to_have_text("Swing a little sooner")
        page.evaluate("coach.reset(); contact(205, 'save'); contact(226, 'save'); coach.report({attempts:2})")
        expect(focus).to_have_text("Recover sooner")
        expect(page.locator(".gy-coach-counts b")).to_have_text(["0", "0", "0", "2"])
        expect(page.locator("#gy-coach-detail")).to_contain_text("Clutch save")
        page.evaluate("coach.reset(); coach.report({attempts:10, returns:6})")
        expect(focus).to_have_text("No timing recorded")
        expect(page.locator("#gy-coach-shots button")).to_have_count(0)
        page.evaluate("contact(14, 'perfect'); coach.report({attempts:10, returns:6})")
        expect(page.locator("#gy-coach-sample")).to_have_text("6 returns · 4 misses · 1 return recorded in this tab")
        expect(page.locator("#gy-training")).to_be_hidden()
        # Look beyond the recent six returns. Keep misses, then the poorest
        # grades, then the largest absolute timing offset within a grade.
        assert page.evaluate("""() => {
          const plan = pickleTrainingPlan();
          const input = (quality, delta) => ({play:{quality}, lane:1, delta});
          plan.capture({from:"top", id:1}, null);
          plan.capture({from:"top", id:2}, input("weak", 170));
          plan.capture({from:"top", id:3}, input("save", 201));
          plan.capture({from:"top", id:4}, input("good", -147));
          plan.capture({from:"top", id:5}, input("good", 131));
          plan.capture({from:"top", id:6}, input("good", 143));
          for (let i = 7; i < 80; i++) plan.capture({from:"top", id:i}, input("perfect", 0));
          plan.capture({from:"bottom", id:80}, null);
          plan.capture({from:"top", receiver:"partner", id:81}, null);
          return plan.session().map(item => item.incoming.id);
        }""") == [1, 3, 2, 4, 6]
        expect(page.locator(".gy-coach-counts b")).to_have_text(["0", "1", "0", "0"])
        browser.close()


def test_rival_revenge_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        page.clock.pause_at(now + timedelta(minutes=1))
        page.tap("#gy-rank-open")
        page.tap("#gy-show-rivals")
        expect(page.locator("#gy-rival-run")).to_have_text("First meeting")
        page.select_option("#gy-rival-level", "beginner")
        page.tap('#gy-rival-roster [data-style="banger"]')
        page.tap("#gy-rival-play")
        expect(page.locator("#gy-style")).to_have_value("banger")
        expect(page.locator('[name=level][value=beginner]')).to_be_checked()
        page.tap("#gy-begin")
        page.clock.run_for(6000)
        expect(page.locator("#gy-again")).to_have_text("Revenge match")
        expect(page.locator("#gy-award")).to_be_hidden()
        expect(page.locator("#gy-rival-result b")).to_have_text("0–1")
        page.tap("#gy-retry-play")
        expect(page.locator("#gy-retry-mark")).to_have_text("Missed serve")
        page.tap("#gy-solo")
        page.clock.fast_forward(5000)
        expect(page.locator("#gy-result")).to_be_visible()
        expect(page.locator("#gy-ball")).to_be_hidden()
        page.reload()
        page.tap("#gy-rank-open")
        page.tap("#gy-show-rivals")
        expect(page.locator("#gy-rival-name")).to_have_text("The Banger")
        expect(page.locator("#gy-rival-run")).to_have_text("Lost last time")
        expect(page.locator("#gy-rival-play")).to_contain_text("revenge match")
        page.select_option("#gy-rival-level", "champion")
        expect(page.locator("#gy-rival-run")).to_have_text("First meeting")
        page.select_option("#gy-rival-level", "beginner")
        page.tap("#gy-rival-play")
        page.evaluate("Math.random = () => .01")
        page.tap("#gy-begin")
        expect(page.locator("#gy-status")).to_contain_text("Revenge match")
        page.clock.run_for(1400 + 1959)
        page.tap('[data-choice="dink"]')
        page.tap("#gy-right")
        page.clock.run_for(5000)
        expect(page.locator("#gy-winner")).to_have_text("Revenge win!")
        expect(page.locator("#gy-rival-result b")).to_have_text("1–1")
        page.tap("#gy-rival-result")
        expect(page.locator("#gy-rival-history span")).to_have_text(["L 0–1", "W 1–0"])
        expect(page.locator("#gy-rival-run")).to_have_text("Revenge win!")
        for w, h in [(320, 568), (568, 320), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": w, "height": h})
            assert page.locator("#gy-records").evaluate("e => e.scrollWidth <= e.clientWidth")
            expect(page.locator("#gy-rival-play")).to_be_in_viewport(ratio=.99)
        page.tap("#gy-record-close")
        page.tap("#gy-again")
        page.tap("#gy-solo")
        page.tap("#gy-rank-open")
        page.tap("#gy-show-rivals")
        expect(page.locator("#gy-rival-history span")).to_have_count(2)
        assert not errors
        browser.close()


def test_rival_series_history_and_storage(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()

        def load():
            page.goto(origin + "/office/gym")
            page.evaluate("""() => {
              window.progress = pickleProgress(document.querySelector('#gym').dataset.me, {});
              window.finish = (style, me, other) => progress.finish({
                style, level:"intermediate", score:[me,other], won:me > other, returns:9, perfect:3, best:4
              });
            }""")

        load()
        page.evaluate("""() => {
          finish("balanced",5,2);
          finish("banger",2,5);
          finish("dinker",5,4);
          for (const [me,other] of [[5,2],[5,3],[4,5],[5,0],[3,5],[4,5]]) finish("wall",me,other);
          progress.finish({liveId:"live",won:true,returns:3,perfect:2,best:2});
          progress.finish({exercise:"aim",hits:6});
        }""")
        load()
        page.tap("#gy-rank-open")
        page.tap("#gy-show-rivals")
        expect(page.locator("#gy-rival-name")).to_have_text("The Wall")
        expect(page.locator("#gy-rival-run")).to_have_text("Lost 2 straight")
        expect(page.locator("#gy-rival-wins")).to_have_text("3")
        expect(page.locator("#gy-rival-losses")).to_have_text("3")
        expect(page.locator("#gy-rival-history span")).to_have_text(["W 5–3", "L 4–5", "W 5–0", "L 3–5", "L 4–5"])
        for w, h in [(390, 844), (320, 568), (568, 320), (740, 320), (915, 412)]:
            page.set_viewport_size({"width": w, "height": h})
            assert page.locator("#gy-records").evaluate("e => e.scrollWidth <= e.clientWidth")
            expect(page.locator("#gy-rival-play")).to_be_in_viewport(ratio=.99)
        ctx.add_cookies([cookies[0]])
        load()
        page.tap("#gy-rank-open")
        page.tap("#gy-show-rivals")
        expect(page.locator("#gy-rival-roster small")).to_have_text(["Unplayed"] * 8)
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
        load()
        page.evaluate("finish('wall', 3, 5)")
        assert page.evaluate("finish('wall', 5, 4)")
        page.tap("#gy-rank-open")
        page.tap("#gy-show-rivals")
        expect(page.locator("#gy-rival-history span")).to_have_text(["L 3–5", "W 5–4"])
        expect(page.locator("#gy-record-storage")).to_contain_text("resets when you reload")
        browser.close()


def test_clutch_comeback_and_retry_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        _track_match_sounds(page)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        advance = page.clock.run_for
        page.evaluate("Math.random = () => .01")
        for w, h in [(320, 568), (568, 320), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": w, "height": h})
            for button in page.locator("#gy-modes button").all():
                assert button.evaluate("""el => {
                  const r = el.getBoundingClientRect();
                  return el.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2)) &&
                    el.scrollWidth <= el.clientWidth;
                }""")
            page.tap("#gy-clutch-open")
            expect(page.locator("#gy-clutch-play")).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-clutch").evaluate("e => e.scrollWidth <= e.clientWidth")
            page.tap("#gy-clutch-close")
        page.tap("#gy-clutch-open")
        expect(page.locator("#gy-clutch-rounds b")).to_have_text(["4–4", "3–4", "0–4"])
        page.tap("#gy-clutch-play")
        expect(page.locator("#gy-top-score")).to_have_text("4")
        expect(page.locator("#gy-bottom-score")).to_have_text("4")
        expect(page.locator("#gy-status")).to_have_text("Deciding point!")
        active = "courtSounds.filter(s => s.loop && !s.stopped).length"
        assert page.evaluate(active) == 1  # Heartbeat before the first serve.
        glow = page.locator("#gy-pressure")
        expect(glow).to_be_visible()
        expect(glow.locator("i")).to_have_css("animation-name", "gy-beat")
        page.tap("#gy-audio")
        assert page.evaluate(active) == 0
        expect(glow).to_be_visible()
        page.tap("#gy-audio")
        assert page.evaluate("courtSounds.some(s => s.ms === 889)")  # Entrance.
        page.tap("#gy-hold")
        assert page.evaluate(active) == 0
        expect(glow).to_be_hidden()
        advance(6000)
        page.tap("#gy-continue")
        expect(glow).to_be_visible()
        assert page.evaluate(active) == 1
        advance(5000)
        expect(page.locator("#gy-winner")).to_have_text("Try again")
        expect(glow).to_be_hidden()
        expect(page.locator("#gy-retry-play")).to_be_hidden()
        page.tap("#gy-coach-open")
        expect(page.locator("#gy-coach-sample")).to_have_text("0 returns · 1 miss")
        page.tap("#gy-coach-close")
        page.tap("#gy-reselect")
        page.select_option("#gy-clutch-level", "champion")
        page.tap("#gy-clutch-close")
        page.tap("#gy-again")
        for points in [1, 2, 5]:
            for i in range(points):
                expect(page.locator("#gy-bottom-score")).to_have_text(str(5 - points + i))
                if i:
                    advance(1100)
                deciding = i == points - 1
                expect(page.locator("#gy-court-panel")).to_have_attribute("data-clutch", "decider" if deciding else "chase")
                expect(page.locator("#gy-clutch-run .gy-saved")).to_have_count(i)
                advance((1400 if not i else 850) + 1959)
                page.tap('[data-choice="dink"]')
                page.tap("#gy-right")
                advance(1555)
                expect(page.locator("#gy-bottom-score")).to_have_text(str(6 - points + i))
            page.tap("#gy-skip")
            expect(page.locator("#gy-winner")).to_have_text("Comeback complete!" if points == 5 else "Clutch win!")
            expect(page.locator("#gy-result")).to_have_attribute("data-victory", "comeback" if points == 5 else "win")
            assert page.evaluate(active) == 0
            assert page.evaluate("courtSounds.some(s => s.ms === 754)") == (points == 5)
            assert page.evaluate("courtSounds.filter(s => s.ms === 960).length") == int(points == 5)
            assert page.evaluate("courtSounds.filter(s => s.ms === 880).length") == [1, 2, 5].index(points)
            if points == 5:
                expect(page.locator("#gy-comeback")).to_have_text("4-point comeback")
            expect(page.locator("#gy-summary")).to_contain_text("Star earned!")
            expect(page.locator("#gy-award")).to_be_hidden()
            expect(page.locator("#gy-rival-result")).to_be_hidden()
            if points == 5:
                expect(page.locator("#gy-clutch-medal")).to_be_visible()
                expect(page.locator("#gy-combo-records b")).to_have_text(["—", "—", "—", "×5"])
                page.tap("#gy-coach-open")
                expect(page.locator("#gy-coach-sample")).to_have_text("5 returns · 0 misses")
                page.tap("#gy-coach-close")
                page.tap("#gy-replay-last")
                page.tap("#gy-skip")
                page.tap("#gy-reselect")
            else:
                page.tap("#gy-again")
        expect(page.locator("#gy-clutch-stars")).to_have_text("★ 3 / 12 stars")
        page.select_option("#gy-clutch-level", "champion")
        expect(page.locator("#gy-clutch-rounds .gy-cleared")).to_have_count(0)
        page.reload()
        page.tap("#gy-clutch-open")
        expect(page.locator("#gy-clutch-rounds .gy-cleared")).to_have_count(3)
        page.tap("#gy-clutch-play")
        page.tap("#gy-solo")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        expect(page.locator("[data-record=matches]")).to_have_text("0")
        page.tap("#gy-record-close")
        page.tap("#gy-solo")
        expect(page.locator("#gy-top-score")).to_have_text("0")
        expect(page.locator("#gy-clutch-run")).to_be_hidden()
        advance(22000)
        page.tap("#gy-reselect")
        expect(page.locator("#gy-setup")).to_be_visible()
        assert not errors
        browser.close()


def test_clutch_stars_and_reduced_motion(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        page.clock.pause_at(now + timedelta(minutes=1))
        key = "office.gym.clutch.v1." + page.locator("#gym").get_attribute("data-me")
        page.evaluate("key => localStorage.setItem(key, 'broken')", key)

        def win_decider():
            page.evaluate("Math.random = () => .01")
            page.click("#gy-clutch-play")
            page.clock.run_for(1400 + 1959)
            page.click('[data-choice="dink"]')
            page.click("#gy-right")
            page.clock.run_for(1555)
            expect(page.locator("#gy-playback")).to_be_hidden()
            expect(page.locator("#gy-clutch-medal")).to_be_visible()
            assert page.locator("#gy-clutch-sparks i").first.evaluate("el => !el.getAnimations().length")
            expect(page.locator("#gy-victory-pet")).to_be_visible()
            assert not page.locator("#gy-victory").evaluate("el => el.getAnimations({subtree:true}).length")
            page.click("#gy-reselect")

        page.click("#gy-clutch-open")
        win_decider()
        win_decider()
        expect(page.locator("#gy-clutch-stars")).to_have_text("★ 1 / 12 stars")
        assert page.evaluate("key => JSON.parse(localStorage.getItem(key))", key) == ["beginner/balanced"]
        ctx.add_cookies([cookies[0]])
        page.reload()
        page.click("#gy-clutch-open")
        expect(page.locator("#gy-clutch-stars")).to_have_text("★ 0 / 12 stars")
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
        page.reload()
        page.click("#gy-clutch-open")
        expect(page.locator("#gy-clutch-save")).to_contain_text("reset on reload")
        win_decider()
        expect(page.locator("#gy-clutch-stars")).to_have_text("★ 1 / 12 stars")
        browser.close()


def test_perfect_combo_tiers_sound_and_records(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.add_init_script("""window.pitches = [];
          const start = AudioBufferSourceNode.prototype.start;
          AudioBufferSourceNode.prototype.start = function(...args) {
            if (this.buffer.duration === .55) pitches.push(Math.round(this.playbackRate.value * 660));
            return start.call(this, ...args);
          };""")
        now = datetime(2026, 12, 17, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        advance = page.clock.run_for
        page.tap("#gy-practice")
        page.tap("#gy-begin")
        advance(1200)
        badge = page.locator("#gy-combo")
        panel = page.locator("#gy-court-panel")
        tones = [[], [784], [880, 1109], [880, 1109], [988, 1245, 1480],
                 [988, 1245, 1480], [988, 1245, 1480], [1175, 1480, 1760, 2349]]
        for count, tier in enumerate([0, 1, 2, 2, 3, 3, 3, 4], 1):
            advance(1722)
            page.evaluate("pitches.length = 0")
            page.tap("#gy-hit")
            advance(110)
            assert page.evaluate("pitches") == tones[count-1]
            if tier:
                expect(page.locator("#gy-combo-count")).to_have_text(f"×{count}")
                expect(panel).to_have_attribute("data-combo", str(tier))
            else:
                expect(badge).to_be_hidden()
            if count == 3:
                page.keyboard.press("KeyP")
                page.clock.fast_forward(5000)
                page.tap("#gy-continue")
                expect(badge).to_be_visible()
            if count == 8:
                for w, h in [(320, 568), (568, 320), (740, 320), (390, 844)]:
                    page.set_viewport_size({"width": w, "height": h})
                    expect(badge).to_be_in_viewport(ratio=.99)
                    assert badge.evaluate("""el => {
                      const r = el.getBoundingClientRect();
                      return ['gy-audio','gy-hold','gy-drill-bar'].every(id => {
                        const b = document.getElementById(id).getBoundingClientRect();
                        return r.left >= b.right || r.right <= b.left || r.top >= b.bottom || r.bottom <= b.top;
                      });
                    }""")
            advance(1000)
            page.clock.fast_forward(1050)
            advance(420)
        expect(badge).to_be_hidden()
        expect(page.locator(".gy-combo-best")).to_have_text("New combo record ×8")
        page.tap("#gy-award")
        expect(page.locator("#gy-combo-records b")).to_have_text(["—", "—", "×8", "—"])
        page.tap("#gy-record-close")
        page.tap("#gy-again")
        page.tap("#gy-audio")
        page.emulate_media(reduced_motion="reduce")
        advance(1200)
        for i in range(2):
            advance(1722)
            page.evaluate("pitches.length = 0")
            page.tap("#gy-hit")
            advance(1100)
            assert page.evaluate("pitches") == []
            page.clock.fast_forward(1050)
            advance(420)
        expect(page.locator("#gy-combo-count")).to_have_text("×2")
        assert badge.evaluate("el => !el.getAnimations().length")
        advance(2200)
        expect(badge).to_be_hidden()
        page.tap("#gy-solo")
        page.reload()
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-combo-records b")).to_have_text(["—", "—", "×8", "—"])
        ctx.add_cookies([cookies[0]])
        page.reload()
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-combo-records b")).to_have_text(["—"] * 4)
        assert not errors
        browser.close()


def test_live_combo_only_credits_confirmed_local_returns(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages = []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            page = ctx.new_page()
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.get_by_role("button", name="Challenge Clover").click()
        b.click("#gy-accept")
        for player in (b, a, b):
            player.wait_for_function("""() => {
              if (!document.querySelector(".gy-perfect")) return false;
              document.querySelector("#gy-hit").click();
              return true;
            }""", timeout=6000)
        expect(b.locator("#gy-combo-count")).to_have_text("×2")
        expect(a.locator("#gy-combo")).to_be_hidden()
        expect(watcher.locator("#gy-combo")).to_be_hidden()
        expect(b.locator(".gy-combo-best")).to_have_text("New combo record ×2")
        expect(b.locator("#gy-combo")).to_be_hidden()
        expect(b.locator("#gy-combo-records b")).to_have_text(["—", "×2", "—", "—"])
        for other in (a, watcher):
            expect(other.locator(".gy-combo-best")).to_have_count(0)
            expect(other.locator("#gy-combo-records b")).to_have_text(["—"] * 4)
        browser.close()


def test_target_rush_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.tap("#gy-practice")
        for w, h in [(320, 568), (568, 320), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("#gy-rush-play")).to_be_in_viewport(ratio=.99)
            expect(page.locator("#gy-begin")).to_be_in_viewport(ratio=.99)
        page.evaluate("Math.random = () => .1")
        page.tap("#gy-rush-play")
        timer = page.locator("#gy-rush-time")
        expect(timer).to_have_text("1:00")
        skip(1000)
        page.tap("#gy-hold")
        skip(62000)
        expect(timer).to_have_text("0:59")
        expect(page.locator("#gy-paused-note")).to_contain_text("Target Rush")
        page.tap("#gy-continue")
        # Resume gives the first incoming ball at least 550 ms to reach the paddle.
        skip(560)
        for i, points in enumerate([100, 300, 600, 1000, 2000, 2500, 2500, 2600]):
            if i:
                skip(420)
                skip(1450)
            lane = ["right", "left", "hit"][i % 3]
            expect(page.locator("#gy-rush-aim")).to_contain_text(lane.title())
            expect(page.locator("#gy-rush-boost")).to_have_text("×" + str(min(5, i + 1) if i < 7 else 1))
            if i == 4:
                expect(page.locator("#gy-court-panel")).to_have_attribute("data-rush", "gold")
                expect(page.locator("#gy-target")).to_have_attribute("data-value", "+1000")
                for w, h in [(320, 568), (568, 320), (740, 320), (390, 844)]:
                    page.set_viewport_size({"width": w, "height": h})
                    expect(page.locator("#gy-target")).to_be_in_viewport(ratio=.99)
                    assert page.locator("#gy-rush-bar").evaluate("el => el.scrollWidth <= el.clientWidth")
            page.tap("#gy-" + ("hit" if i == 6 else lane))
            expect(page.locator("#gy-rush-score")).to_have_text(f"{points} pts")
            skip(800)
            if i == 4:
                expect(page.locator("#gy-status")).to_have_text("Gold! +1000")
        skip(420)
        skip(1800)  # No return.
        expect(page.locator("#gy-status")).to_have_text("Miss")
        skip(420)
        expect(page.locator("#gy-rush-boost")).to_have_text("×1")
        skip(35000)
        expect(timer).to_have_class("gy-urgent")
        skip(6000)
        expect(page.locator("#gy-winner")).to_have_text("2600 pts")
        expect(page.locator(".gy-rush-best")).to_have_text("New best!")
        expect(page.locator("#gy-summary")).to_contain_text("7/10 on target · Best streak 6")
        expect(page.locator("#gy-award")).to_be_hidden()
        expect(page.locator("#gy-ball")).to_be_hidden()
        page.set_viewport_size({"width":568,"height":320})
        expect(page.locator("#gy-done")).to_be_in_viewport(ratio=.99)
        page.set_viewport_size({"width":390,"height":844})
        page.tap("#gy-coach-open")
        expect(page.locator("#gy-coach-sample")).to_have_text("8 returns · 2 misses")
        page.tap("#gy-coach-close")
        page.tap("#gy-again")
        expect(timer).to_have_text("1:00")
        expect(page.locator("#gy-rush-score")).to_have_text("0 pts")
        page.tap("#gy-solo")
        skip(61000)
        expect(page.locator("#gy-result")).to_be_hidden()
        page.reload()
        page.tap("#gy-practice")
        expect(page.locator("#gy-rush-record")).to_have_text("Best 2600")
        page.tap("#gy-begin")
        expect(page.locator("#gy-ball-count")).to_have_text("Ball 1/8")
        expect(page.locator("#gy-rush-bar")).to_be_hidden()
        page.tap("#gy-solo")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        expect(page.locator("[data-record=drills]")).to_have_text("0")
        ctx.add_cookies([cookies[0]])
        page.reload()
        page.tap("#gy-practice")
        expect(page.locator("#gy-rush-record")).to_have_text("Best 0")
        assert not errors
        browser.close()


def test_rush_buzzer_and_blocked_storage(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.add_init_script("""Object.defineProperty(window, 'localStorage', {
            get() { throw new Error('Storage blocked'); }
        })""")
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.evaluate("Math.random = () => .1")
        page.click("#gy-practice")
        page.click("#gy-rush-play")
        # Jump to the final seconds and miss the first feed. The next ball is faster.
        skip(58100)
        skip(420)
        skip(1210)
        expect(page.locator("#gy-rush-time")).to_have_text("0:01")
        assert page.locator("#gy-target").evaluate("el => !el.getAnimations().length")
        page.keyboard.press("ArrowLeft")
        expect(page.locator("#gy-rush-score")).to_have_text("100 pts")
        skip(269)
        expect(page.locator("#gy-result")).to_be_hidden()
        skip(1)  # The shot counts at contact even though it is still travelling.
        expect(page.locator("#gy-winner")).to_have_text("100 pts")
        expect(page.locator(".gy-rush-best")).to_have_text("New best! · This tab only")
        page.click("#gy-again")
        skip(60000)
        page.keyboard.press("ArrowRight")
        expect(page.locator("#gy-winner")).to_have_text("0 pts")
        expect(page.locator(".gy-rush-best")).to_have_text("Best 100 pts · This tab only")
        page.click("#gy-reselect")
        expect(page.locator("#gy-rush-record")).to_have_text("Best 100 · tab only")
        browser.close()


def test_survival_rally_hearts_and_record_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.tap("#gy-practice")
        sizes = [(320, 568), (568, 320), (740, 320), (390, 844)]
        for w, h in sizes:
            page.set_viewport_size({"width": w, "height": h})
            for button in ("#gy-survival-play", "#gy-rush-play", "#gy-begin"):
                expect(page.locator(button)).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-setup").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.tap("#gy-survival-play")
        hearts = page.locator("#gy-survival-hearts .gy-full")
        meter = page.locator("#gy-survival-charge .gy-full")
        speed = page.locator("#gy-survival-pace")
        expect(hearts).to_have_count(3)
        expect(speed).to_have_text("1.00×")
        skip(1150)
        page.tap("#gy-hold")
        skip(30000)
        expect(page.locator("#gy-paused-note")).to_have_text("Survival · 0 returns · 3 lives")
        page.tap("#gy-continue")
        for i in range(10):
            skip(round(660 + 990 * .93 ** i) + 10)
            if i == 3:
                for w, h in sizes:
                    page.set_viewport_size({"width": w, "height": h})
                    assert page.locator("#gy-survival-bar").evaluate("el => el.scrollWidth <= el.clientWidth")
            page.tap("#gy-right")
            expect(page.locator("#gy-survival-score")).to_have_text(f"{i+1} return" + ("s" if i else ""))
            expect(hearts).to_have_count(3 if i < 4 else 4)
            expect(meter).to_have_count(min(i + 1, 5))
            if i == 4:
                expect(page.locator("#gy-status")).to_have_text("+1 life!")
            skip(1100)
        expect(page.locator("#gy-combo-count")).to_have_text("×10")
        pace = speed.inner_text()
        assert pace == "1.45×"
        for left in [3, 2, 1, 0]:
            skip(2000)
            expect(hearts).to_have_count(left)
            expect(meter).to_have_count(0)
            expect(page.locator("#gy-combo")).to_be_hidden()
            if left:
                expect(speed).to_have_text(pace)
                if left == 1:
                    expect(page.locator("#gy-status")).to_have_text("Last life")
                skip(1150)
        expect(page.locator("#gy-winner")).to_have_text("10 returns")
        expect(page.locator("#gy-summary")).to_contain_text("4 lives used · 1 earned")
        expect(page.locator(".gy-survival-best")).to_have_text("New best!")
        expect(page.locator("#gy-award")).to_be_hidden()
        page.tap("#gy-coach-open")
        expect(page.locator("#gy-coach-sample")).to_have_text("10 returns · 4 misses")
        page.tap("#gy-coach-close")
        page.tap("#gy-again")
        expect(hearts).to_have_count(3)
        expect(speed).to_have_text("1.00×")
        page.tap("#gy-solo")
        skip(5000)
        expect(page.locator("#gy-map")).to_be_visible()
        page.reload()
        page.tap("#gy-practice")
        expect(page.locator("#gy-survival-record")).to_have_text("Best 10")
        expect(page.locator("#gy-rush-record")).to_have_text("Best 0")
        page.tap("#gy-rush-play")
        expect(page.locator("#gy-survival-bar")).to_be_hidden()
        expect(page.locator("#gy-rush-time")).to_have_text("1:00")
        page.tap("#gy-solo")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        expect(page.locator("[data-record=drills]")).to_have_text("0")
        ctx.add_cookies([cookies[0]])
        page.reload()
        page.tap("#gy-practice")
        expect(page.locator("#gy-survival-record")).to_have_text("Best 0")
        assert not errors
        browser.close()


def test_survival_combo_reset_and_blocked_storage(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.add_init_script("""Object.defineProperty(window, 'localStorage', {
            get() { throw new Error('Storage blocked'); }
        })""")
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.click("#gy-practice")
        page.click("#gy-survival-play")
        skip(1150)
        for i in range(6):
            # A late, playable contact resets the heart meter without costing a life.
            skip(round(660 + 990 * .93 ** i) + (120 if i == 2 else 10))
            page.keyboard.press("ArrowLeft")
            skip(1150)
        expect(page.locator("#gy-combo-count")).to_have_text("×3")
        expect(page.locator("#gy-survival-charge .gy-full")).to_have_count(3)
        expect(page.locator("#gy-survival-hearts .gy-full")).to_have_count(3)
        for _ in range(3):
            skip(2000)
            skip(1150)
        expect(page.locator("#gy-winner")).to_have_text("6 returns")
        expect(page.locator(".gy-survival-best")).to_have_text("New best! · This tab only")
        page.click("#gy-again")
        for _ in range(3):
            skip(1150)
            skip(2000)
        expect(page.locator("#gy-winner")).to_have_text("0 returns")
        expect(page.locator(".gy-survival-best")).to_have_text("Best 6 · This tab only")
        page.click("#gy-reselect")
        expect(page.locator("#gy-survival-record")).to_have_text("Best 6 · tab only")
        browser.close()


def test_boss_battles_and_court_rewards_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.tap("#gy-cup-open")
        page.tap("#gy-boss-open")
        for w, h in [(320, 568), (568, 320), (740, 320), (390, 844)]:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("#gy-boss-play")).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-bosses").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.tap("#gy-boss-play")
        for point in range(5):
            if point:
                skip(1100)
            expect(page.locator("#gy-boss-phase")).to_have_text(f"Phase {point // 2 + 1}")
            skip(850 if point else 2100)
            skip(2400)
        expect(page.locator("#gy-winner")).to_have_text("Ember wins!")
        expect(page.locator("#gy-boss-equip")).to_be_hidden()
        expect(page.locator("#gy-courts [data-boss-name]:enabled")).to_have_count(0)
        page.tap("#gy-again")
        expect(page.locator("#gy-boss-intro")).to_be_visible()
        expect(page.locator("#gy-boss-phase")).to_have_text("Phase 1")
        page.tap("#gy-solo")
        expect(page.locator("#gy-boss-intro")).to_be_hidden()
        page.tap("#gy-rank-open")
        page.tap("#gy-boss-link")
        page.evaluate("Math.random = () => .1")
        for kind, name, shot, reward in [("fox", "Ember", "Flare Drive", "volcano"),
                                         ("frog", "Pip", "Ripple Dink", "reef"),
                                         ("owl", "Astra", "Moon Lob", "cosmos")]:
            page.tap(f'#gy-boss-options [data-boss="{kind}"]')
            lock = page.locator(f'#gy-courts [data-court="{reward}"]')
            expect(lock).to_be_disabled()
            page.tap("#gy-boss-play")
            expect(page.locator("#gy-top-name")).to_have_text(name)
            expect(page.locator("#gy-boss-intro")).to_contain_text(shot)
            assert page.locator("#gy-boss-intro").evaluate("el => !el.getAnimations().length")
            for point in range(5):
                if point:
                    skip(1100)
                phase = point // 2
                expect(page.locator("#gy-boss-phase")).to_have_text(f"Phase {phase + 1}")
                skip(850 if point else 2100)
                skip([1710, 1550, 1425][phase])
                if kind == "frog":
                    page.tap('[data-position="net"]')
                page.tap("#gy-right")
                skip(1600)
                expect(page.locator("#gy-flight-label")).to_have_text(shot)
                # Wait for the return window on the boss's signature, then change corners.
                for _ in range(35):
                    skip(70)
                    if page.locator(".gy-perfect").count():
                        break
                assert page.locator(".gy-perfect").count()
                page.tap("#gy-left")
                skip(110)
                skip(1700)
                expect(page.locator("#gy-bottom-score")).to_have_text(str(point + 1))
            expect(page.locator("#gy-winner")).to_have_text(name + " defeated!")
            expect(page.locator("#gy-summary")).to_contain_text(reward.title() + " unlocked!")
            expect(lock).to_be_enabled()
            page.tap("#gy-replay-last")
            page.tap("#gy-skip")
            if kind == "fox":
                page.set_viewport_size({"width": 568, "height": 320})
                expect(page.locator(".gy-score")).to_be_hidden()
                for button in ("#gy-boss-equip", "#gy-again", "#gy-reselect", "#gy-done"):
                    expect(page.locator(button)).to_be_in_viewport(ratio=.99)
                page.set_viewport_size({"width": 390, "height": 844})
            page.tap("#gy-boss-equip")
            expect(page.locator("#gy-court")).to_have_attribute("data-court", reward)
            page.tap("#gy-reselect")
            expect(page.locator("#gy-boss-prize")).to_contain_text("Unlocked")
        page.reload()
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "cosmos")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        expect(page.locator("#gy-tour-count")).to_have_text("0/6")
        expect(page.locator("#gy-courts [data-court=gold]")).to_be_disabled()
        expect(page.locator("#gy-courts [data-boss-name]:enabled")).to_have_count(3)
        page.tap("#gy-shop-open")
        page.tap("button[data-paddle=royal]")
        expect(page.locator("#gy-equip")).to_have_text("Equip Royal")
        page.tap("#gy-equip")
        expect(page.locator("#gy-court-panel")).to_have_attribute("data-paddle", "royal")
        ctx.add_cookies([cookies[0]])
        page.reload()
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "classic")
        expect(page.locator("#gy-courts [data-boss-name]:enabled")).to_have_count(0)
        assert not errors
        browser.close()


def test_paddle_workshop_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        panel = page.locator("#gy-court-panel")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-shop-count")).to_have_text("4 / 12")
        page.tap("#gy-shop-open")
        page.tap("button[data-paddle=royal]")
        expect(page.locator("#gy-sample")).to_have_attribute("data-paddle", "royal")
        expect(panel).to_have_attribute("data-paddle", "classic")
        expect(page.locator("#gy-equip")).to_be_disabled()
        for w, h in [(320, 568), (568, 320), (740, 360), (390, 844)]:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("#gy-equip")).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-workshop").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.tap("button[data-paddle=volt]")
        page.tap("#gy-equip")
        page.tap("#gy-shop-close")
        page.tap("#gy-record-close")
        page.tap("#gy-practice")
        page.tap("#gy-begin")
        expect(panel).to_have_attribute("data-paddle", "volt")
        for i in range(8):
            skip(420 if i else 1200)
            skip(1730)
            page.tap("#gy-right")
            skip(1150)
            skip(1050)
        expect(page.locator("#gy-winner")).to_have_text("Clean sweep!")
        page.tap("#gy-done")
        expect(page.locator("#gy-rank-open.gy-new-gear")).to_have_count(1)
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-shop-count")).to_have_text("4 new")
        page.tap("#gy-shop-open")
        for part, item in [("trail", "tide"), ("burst", "nova")]:
            page.tap(f"[data-part={part}]")
            page.tap(f"button[data-{part}={item}]")
            page.tap("#gy-equip")
            expect(panel).to_have_attribute("data-" + part, item)
        page.reload()
        page.tap("#gy-solo")
        expect(panel).to_have_attribute("data-paddle", "volt")
        expect(panel).to_have_attribute("data-trail", "tide")
        expect(panel).to_have_attribute("data-burst", "nova")
        assert "volt.svg" in page.locator("#gy-player-bottom").evaluate(
            'el => getComputedStyle(el, "::before").backgroundImage')
        skip(1400)
        expect(page.locator("#gy-trail[data-bottom], #gy-spark[data-bottom]")).to_have_count(0)
        skip(1590)
        page.tap("#gy-right")
        expect(page.locator("#gy-trail[data-bottom], #gy-spark[data-bottom]")).to_have_count(2)
        assert "nova.svg" in page.locator("#gy-spark").evaluate(
            'el => getComputedStyle(el, "::after").backgroundImage')
        page.tap("#gy-solo")
        ctx.add_cookies([cookies[0]])
        page.reload()
        expect(page.locator("#gy-shop-count")).to_have_text("4 / 12")
        for part in ("paddle", "trail", "burst"):
            expect(panel).to_have_attribute("data-" + part, "classic")
        assert not errors
        browser.close()


def test_workshop_uses_existing_records_and_validates_saved_gear(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        account = page.locator("#gym").get_attribute("data-me")
        key = "office.gym.workshop.v1." + account
        page.evaluate("""([account, key]) => {
          localStorage.setItem(key, JSON.stringify({paddle:"royal", trail:"pulse", burst:"fake"}));
          localStorage.setItem("office.gym.progress.v1." + account, JSON.stringify({
            wins:1, best:10, perfect:10, bosses:["volcano","reef","reef","fake"]
          }));
          localStorage.setItem("office.gym.combo.v1." + account + ".solo", 4);
        }""", [account, key])
        page.reload()
        panel = page.locator("#gy-court-panel")
        for part in ("paddle", "trail", "burst"):
            expect(panel).to_have_attribute("data-" + part, "classic")
        page.click("#gy-rank-open")
        page.click("#gy-shop-open")
        expect(page.locator("#gy-shop-count")).to_have_text("8 / 12")
        expect(page.locator("#gy-sample")).to_be_disabled()
        page.click("button[data-paddle=royal]")
        expect(page.locator("#gy-item-count")).to_have_text("2 / 3")
        expect(page.locator("#gy-equip")).to_be_disabled()
        page.click("button[data-paddle=blaze]")
        page.click("#gy-equip")
        for part, item in [("trail", "prism"), ("burst", "frost")]:
            page.click(f"[data-part={part}]")
            page.click(f"button[data-{part}={item}]")
            page.click("#gy-equip")
        assert page.evaluate("key => JSON.parse(localStorage.getItem(key))", key) == {
            "paddle": "blaze", "trail": "prism", "burst": "frost"}
        page.evaluate("key => localStorage.setItem(key, 'broken')", key)
        page.reload()
        expect(panel).to_have_attribute("data-paddle", "classic")
        page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error('blocked')}})")
        page.reload()
        page.click("#gy-rank-open")
        page.click("#gy-shop-open")
        page.click("button[data-paddle=volt]")
        page.click("#gy-equip")
        expect(page.locator("#gy-shop-storage")).to_contain_text("until reload")
        expect(panel).to_have_attribute("data-paddle", "volt")
        page.reload()
        expect(panel).to_have_attribute("data-paddle", "classic")
        browser.close()


@pytest.mark.parametrize("right", [False, True])
def test_pickleball_doubles_on_phone(gym_server, right):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.tap("#gy-level")
        page.tap("#gy-doubles-open")
        if right:
            page.tap('#gy-halves [value="1"]')
            page.select_option("#gy-pair-level", "champion")
            expect(page.locator("#gy-pair-plan")).to_contain_text("Cover the right and middle")
        else:
            for w, h in [(320, 568), (568, 320), (740, 360), (390, 844)]:
                page.set_viewport_size({"width": w, "height": h})
                expect(page.locator("#gy-doubles-play")).to_be_in_viewport(ratio=.99)
                assert page.locator("#gy-doubles").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.evaluate("Math.random = () => .2")
        page.tap("#gy-doubles-play")
        expect(page.locator("#gy-player-wing")).to_be_visible()
        expect(page.locator("#gy-player-partner")).to_be_visible()
        left = page.locator("#gy-player-bottom").evaluate("el => parseFloat(el.style.left)")
        assert left == (75 if right else 25)
        if right:
            # Miss every serve. Two are down the middle, with a fresh save each point.
            for _ in range(26):
                if page.locator("#gy-result").is_visible():
                    break
                skip(2400)
            expect(page.locator("#gy-winner")).to_have_text("Crowns win!")
            expect(page.locator("#gy-summary")).to_contain_text("0–5")
            expect(page.locator("#gy-summary")).to_contain_text("2 saves")
            page.tap("#gy-reselect")
            expect(page.locator("#gy-pair-level")).to_have_value("champion")
            expect(page.locator('#gy-halves [value="1"]')).to_have_attribute("aria-pressed", "true")
            page.tap("#gy-doubles-play")
        else:
            skip(1400)
            skip(1540)
            page.tap("#gy-left")
            skip(100)
            skip(1500)
            skip(670)
            expect(page.locator("#gy-pair-call")).to_have_text("Clover’s ball")
            expect(page.locator("#gy-hit")).to_be_disabled()
            page.tap("#gy-hold")
            skip(20000)
            page.tap("#gy-continue")
            skip(1500)
            skip(500)
            expect(page.locator("#gy-pair-call")).to_have_text("Ember’s ball")
            expect(page.locator("#gy-pair-chain")).to_have_text("Team ×2")
            expect(page.locator("#gy-combo")).to_be_hidden()
            skip(1600)
            skip(680)
            expect(page.locator("#gy-pair-call")).to_have_text("Your ball")
            skip(1800)
            skip(240)
            expect(page.locator("#gy-flight-label")).to_have_text("Partner save!")
            expect(page.locator("#gy-cover")).to_have_text("Save used")
            expect(page.locator("#gy-hit")).to_be_disabled()
            expect(page.locator("#gy-pair-chain")).to_be_hidden()
            skip(1900)
            skip(330)
            for _ in range(45):
                if page.locator("#gy-result").is_visible():
                    break
                if page.locator("#gy-right").is_enabled():
                    for _ in range(40):
                        if page.locator(".gy-perfect").count():
                            break
                        skip(55)
                    page.tap("#gy-right")
                    skip(105)
                skip(1950)
            expect(page.locator("#gy-winner")).to_have_text("Team win!")
            expect(page.locator("#gy-summary")).to_contain_text("10 partner hits · 1 save · Team ×4")
            expect(page.locator("#gy-coach-sample")).to_have_text("10 returns · 1 miss")
            page.tap("#gy-replay-last")
            expect(page.locator("#gy-pair-hud")).to_be_hidden()
            page.tap("#gy-skip")
            page.tap("#gy-again")
        expect(page.locator("#gy-bottom-score")).to_have_text("0")
        expect(page.locator("#gy-top-score")).to_have_text("0")
        skip(1400)
        expect(page.locator("#gy-cover")).to_have_text("1 save")
        page.tap("#gy-solo")
        page.tap("#gy-level")
        page.tap("#gy-begin")
        expect(page.locator("#gy-player-partner")).to_be_hidden()
        expect(page.locator("#gy-player-wing")).to_be_hidden()
        expect(page.locator("#gy-top-name")).to_have_text("Clover")
        page.tap("#gy-solo")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        assert not errors
        browser.close()


@pytest.mark.parametrize("perfect_run", [True, False])
def test_rally_frenzy_on_phone(gym_server, perfect_run):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                  reduced_motion="no-preference" if perfect_run else "reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        if not perfect_run:
            page.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw Error('blocked')}})")
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        sizes = [(320, 568), (568, 320), (740, 320), (390, 844)]
        page.tap("#gy-practice")
        page.tap("#gy-frenzy-open")
        for w, h in sizes:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("#gy-frenzy-play")).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-frenzy").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.tap("#gy-frenzy header button")
        expect(page.locator("#gy-setup")).to_be_visible()
        page.tap("#gy-frenzy-open")
        page.evaluate("Math.random = () => .1")
        page.tap("#gy-frenzy-play")
        page.tap("#gy-hold")
        skip(20000)
        expect(page.locator("#gy-paused-note")).to_have_text("Rally Frenzy · Wave 1 · 0 pts")
        page.tap("#gy-continue")
        score = 0
        widths = []
        for i, duration in enumerate([1650, 1050, 1550, 1000, 1500, 950, 1400, 900, 1400, 850, 1300, 800]):
            lane = ["right", "left", "hit"][i % 3]
            expect(page.locator("#gy-frenzy-count")).to_have_text(f"{i+1} / 12")
            expect(page.locator("#gy-frenzy-aim")).to_contain_text(lane.title())
            expect(page.locator("#gy-frenzy-rule")).to_have_text(["Any hit", "Great or better", "Perfect only"][i // 4])
            if i % 4 == 0:
                widths.append(page.locator("#gy-target").bounding_box()["width"])
            if i % 4 == 3:
                expect(page.locator("#gy-frenzy-speed")).to_have_text("Fast · 2×")
            assert page.locator("#gy-frenzy-speed").is_visible() == bool(i % 2)
            if i == 7:
                for w, h in sizes:
                    page.set_viewport_size({"width": w, "height": h})
                    expect(page.locator("#gy-frenzy-call")).to_be_in_viewport(ratio=.99)
                    assert page.locator("#gy-frenzy-bar").evaluate("el => el.scrollWidth <= el.clientWidth")
            if i == 11 and perfect_run:
                expect(page.locator("#gy-court-panel")).to_have_attribute("data-heat", "blue")
            points = (i // 4 + 1) * (200 if i % 4 == 3 else 100)
            expect(page.locator("#gy-target")).to_have_attribute("data-points", f"+{points}")
            if not perfect_run and i == 2:
                skip(duration + 200)
                expect(page.locator("#gy-frenzy-rule")).to_have_text("Miss")
                skip(750)
                expect(page.locator("#gy-rally")).to_have_text("0")
                continue
            # Good scores only in wave one. Great scores in wave two, then falls short.
            delta = 5 if perfect_run else {0: 140, 4: 140, 5: 110, 8: 110}.get(i, 5)
            skip(duration + delta)
            page.tap("#gy-" + ("hit" if not perfect_run and i == 1 else lane))
            failures = {1: "Aim Left", 4: "Need Great or better", 8: "Need Perfect"}
            if not perfect_run and i in failures:
                expect(page.locator("#gy-frenzy-rule")).to_have_text(failures[i])
            else:
                score += points
            expect(page.locator("#gy-frenzy-score")).to_have_text(f"{score} pts")
            skip(1350)
        assert widths[0] > widths[1] > widths[2]
        skip(550)
        assert score == (3000 if perfect_run else 2300)
        expect(page.locator("#gy-winner")).to_have_text(f"{score} pts")
        expect(page.locator("#gy-summary")).to_contain_text("12/12 scored" if perfect_run else "8/12 scored")
        expect(page.locator("#gy-coach-sample")).to_have_text("12 returns · 0 misses" if perfect_run else "11 returns · 1 miss")
        expect(page.locator(".gy-frenzy-best")).to_have_text("New best!" if perfect_run else "New best! · This tab only")
        page.set_viewport_size({"width": 568, "height": 320})
        for button in ("#gy-again", "#gy-reselect", "#gy-done"):
            expect(page.locator(button)).to_be_in_viewport(ratio=.99)
        page.tap("#gy-again")
        expect(page.locator("#gy-frenzy-score")).to_have_text("0 pts")
        page.tap("#gy-solo")
        page.tap("#gy-practice")
        expect(page.locator("#gy-frenzy-record")).to_contain_text(f"Best {score}")
        page.tap("#gy-rush-play")
        expect(page.locator("#gy-frenzy-call")).to_be_hidden()
        expect(page.locator("#gy-target")).to_have_attribute("data-value", "+100")
        page.tap("#gy-solo")
        page.reload()
        expect(page.locator("#gy-frenzy-record")).to_have_text("Best 3000" if perfect_run else "Best 0")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        ctx.add_cookies([cookies[0]])
        page.reload()
        expect(page.locator("#gy-frenzy-record")).to_have_text("Best 0")
        assert not errors
        browser.close()


def test_live_spin_validation_snapshot_and_resets(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: clock[0])
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    for spin in ("slice", 1, [], {}, None):
        assert gym.hit(2, mid, 0, shot=1, spin=spin) == "tactic"
    assert gym.hit(2, mid, 0, shot=1, choice="dink", spin="back") is None
    assert gym.snapshot()["match"]["spin"] == "back"
    assert gym.hit(1, mid, 1, shot=2, quality="save", spin="top") is None
    assert gym.match_state()["spin"] == "flat"
    clock[0] += 2
    assert gym.hit(2, mid, 2, shot=3, spin="top") is None
    assert gym.match_state()["spin"] == "top"
    assert gym.hit(1, mid, 3, shot=4) is None  # older client
    assert gym.match_state()["spin"] == "flat"
    clock[0] += 2
    assert gym.hit(2, mid, 4, shot=5, spin="side") is None
    assert gym.miss(1, mid, 5, shot=6) is None
    assert gym.match_state()["spin"] == "flat"


def test_spin_controls_and_ball_paths_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.evaluate("Math.random = () => .7")
        panel = page.locator("#gy-court-panel")
        picker = page.locator("#gy-spin")
        ball = page.locator("#gy-ball")
        midflight = {}
        for spin in ("flat", "top", "back", "side"):
            page.tap("#gy-solo")
            skip(1400)
            picker.tap()
            if spin == "flat":
                for w, h in [(320, 568), (568, 320), (740, 320), (390, 844)]:
                    page.set_viewport_size({"width": w, "height": h})
                    assert page.locator("#gy-tactics button:visible, [data-shot]").evaluate_all("""buttons =>
                      buttons.length === 8 && buttons.every(b => {
                        const {x, y, width, height} = b.getBoundingClientRect();
                        return height >= 39 && b.contains(document.elementFromPoint(x+width/2, y+height/2));
                      })""")
            page.tap(f"#gy-tactics [role=group] [data-spin={spin}]")
            expect(picker).to_have_attribute("aria-expanded", "false")
            expect(picker).to_have_attribute("data-spin", spin)
            skip(1585)
            page.tap("#gy-right")
            expect(picker).to_have_attribute("data-spin", "flat")
            assert panel.get_attribute("data-spin") == (None if spin == "flat" else spin)
            expect(page.locator("#gy-rally")).to_have_text("1")
            skip(540)
            midflight[spin] = ball.evaluate("el => [parseFloat(el.style.left), parseFloat(el.style.top)]")
            # Same perfect drive and lane. Check when each bounce reaches the court.
            splash = page.locator("#gy-bounce")
            splash.evaluate("el => el.style.top = ''")
            for step, bounced in [(285, spin == "top"), (165, spin != "back"), (165, True)]:
                skip(step)
                assert splash.evaluate("el => !!el.style.top") == bounced
            page.tap("#gy-solo")

        assert midflight["top"][1] > midflight["flat"][1] > midflight["back"][1]
        assert midflight["side"][0] < midflight["flat"][0] - 8
        # Test the exact same center return viewed from opposite ends of the court.
        paths = page.evaluate("""() => {
          function center(quality, from) {
            const spin = pickleSpin("side", quality, 0, from, false, false);
            const flight = {spin, from, bounce:.735, x0:50, x1:50, ground0:35, ground1:85};
            return [0, .5, 1].map(t => picklePath(flight, t).x);
          }
          return ["weak", "good", "great", "perfect"].map(q => [center(q, "top"), center(q, "bottom")]);
        }""")
        previous = 0
        for far, near in paths:
            assert far[0] == near[0] == far[2] == near[2] == 50
            assert far[1] + near[1] == pytest.approx(100)
            assert 50 - near[1] > previous
            previous = 50 - near[1]
        page.tap("#gy-solo")
        skip(1400)
        picker.focus()
        page.keyboard.press("Enter")
        for key, name in [("t", "Topspin"), ("c", "Sidespin"), ("f", "Spin"), ("b", "Backspin")]:
            page.keyboard.press(key)
            expect(picker).to_have_text(name)
            expect(page.locator("#gy-frame")).to_be_focused()
        page.tap("[data-choice=dink]")
        skip(1585)
        page.keyboard.press("Space")
        expect(page.locator("#gy-flight-label")).to_have_text("Dink Backspin")
        browser.close()


def _arm_live_shots(page, button, count, cue="gy-ready"):
    # Read the ring on the same Playwright clock as the court. A real-time
    # poll can skip the whole window when several courts share a renderer.
    page.evaluate("""([button, count, cue]) => {
        const panel = document.querySelector('#gy-court-panel');
        const hit = document.getElementById(button);
        window.taps = [];
        function frame() {
            if (!hit.disabled && panel.classList.contains(cue)) {
                const rally = Number(document.querySelector('#gy-rally').textContent);
                if (window.taps.at(-1)?.rally !== rally) {
                    window.taps.push({rally, cue:document.querySelector('#gy-on-air').textContent});
                    hit.click();
                }
            }
            if (window.taps.length < count) requestAnimationFrame(frame);
        }
        requestAnimationFrame(frame);
    }""", [button, count, cue])


def test_live_spin_reaches_both_players_spectators_coach_and_replay(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages = []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            page = ctx.new_page()
            page.clock.install()  # Schedule contact frames even with several active courts.
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.get_by_role("button", name="Challenge Clover").click()
        b.click("#gy-accept")
        expect(b.locator("#gy-spin")).to_be_visible()
        b.set_viewport_size({"width": 568, "height": 320})
        assert b.locator("#gy-spin").evaluate("""button =>
          button.getBoundingClientRect().top >= document.querySelector("#gy-live").getBoundingClientRect().bottom
        """)
        b.keyboard.press("c")
        b.wait_for_function("""() => {
          if (!document.querySelector(".gy-perfect")) return false;
          document.querySelector("#gy-right").click();
          return true;
        }""", timeout=6000)
        for page in pages:
            expect(page.locator("#gy-flight-label")).to_have_text("Drive Sidespin")
        expect(watcher.locator("#gy-spin")).to_be_hidden()
        expect(b.locator("#gy-winner")).to_be_visible()
        b.click("#gy-coach-open")
        expect(b.locator("#gy-coach-detail")).to_contain_text("Drive · Sidespin · Right · Perfect")
        b.click("#gy-coach-close")
        b.click("#gy-replay-last")
        expect(b.locator("#gy-flight-label")).to_have_text("Drive Sidespin")
        expect(b.locator("#gy-spin")).to_be_hidden()

        # Practice the deciding miss at full speed, including the recorded spin.
        a.click("#gy-replay-last")
        a.click("#gy-replay-toggle")
        a.click("#gy-practice-shot")
        expect(a.locator("#gy-window")).to_be_visible()
        expect(a.locator("#gy-court-panel")).to_have_attribute("data-spin", "side")
        expect(a.locator("#gy-shot-original")).to_have_text("Miss")
        a.click("#gy-shot-back")
        expect(a.locator("#gy-window")).to_be_hidden()
        expect(a.locator("#gy-replay-toggle")).to_have_text("Play")
        a.click("#gy-skip")
        expect(a.locator("#gy-replay-last")).to_be_focused()
        a.click("#gy-coach-open")
        expect(a.locator("#gy-training-first")).to_have_text("Drive · Sidespin · Miss")
        a.click("#gy-training-start")
        expect(a.locator("#gy-window")).to_be_visible()
        expect(a.locator("#gy-court-panel")).to_have_attribute("data-spin", "side")
        a.click("#gy-shot-back")
        a.click("#gy-coach-close")
        browser.close()


@pytest.mark.parametrize("clean", [True, False])
def test_spin_lab_lessons_mixed_feeds_and_xp_on_phone(gym_server, clean):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                  reduced_motion="no-preference" if clean else "reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.evaluate("Math.random = () => .1")
        page.tap("#gy-practice")
        page.tap("[name=drill][value=lab]")
        sizes = [(320, 568), (568, 320), (667, 375), (390, 844)]
        for w, h in sizes:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("#gy-begin")).to_be_in_viewport(ratio=.99)
            expect(page.locator("[name=drill][value=lab]")).to_be_in_viewport(ratio=.99)
        page.tap("#gy-begin")
        for w, h in sizes:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("#gy-lab-feed")).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-lab-card").evaluate("""card => {
                const r = card.getBoundingClientRect();
                const button = document.querySelector('#gy-spin').getBoundingClientRect();
                return r.bottom <= button.top || r.right <= button.left;
            }""")
        page.tap("#gy-hold")
        skip(30000)
        expect(page.locator("#gy-paused-note")).to_have_text("Spin Lab · Ball 1/8")
        page.tap("#gy-continue")
        expect(page.locator("#gy-ball")).to_be_hidden()
        expect(page.locator("#gy-lab-feed")).to_be_focused()

        hits = 0
        for i, spin in enumerate(["top", "back", "side", "top", "back", "top", "back", "side"]):
            lane = "left" if i in (1, 4) else "right"
            reply = {"top": "back", "back": "top", "side": "flat"}[spin]
            if i < 4:
                title = ["Topspin", "Backspin", "Sidespin", "Mix it up"][i]
                expect(page.locator("#gy-lab-title")).to_have_text(title)
                if not clean and i == 0:
                    page.keyboard.press("t")
                    expect(page.locator("#gy-lab-feed")).to_be_focused()
                    page.keyboard.press("Enter")
                else:
                    page.tap("#gy-lab-feed")
            else:
                skip(800)
            expect(page.locator("#gy-lab-card")).to_be_hidden()
            expect(page.locator("#gy-court-panel")).to_have_attribute("data-spin", spin)
            expect(page.locator("#gy-target")).to_have_attribute("data-lane", "-1" if lane == "left" else "1")
            expect(page.locator("#gy-ball-count")).to_have_text(f"Ball {i+1}/8")
            if i < 5:
                expect(page.locator("#gy-goal")).to_contain_text(lane.title())
            else:
                expect(page.locator("#gy-goal")).to_have_text("Aim " + lane)
            if not clean and i == 3:
                skip(3500)  # No return.
                message = "Missed"
            else:
                if not clean and i == 1:
                    lane = "right"
                if clean:
                    page.tap("#gy-spin")
                    page.tap(f"#gy-tactics [role=group] [data-spin={reply}]")
                elif i:
                    page.keyboard.press(reply[0])
                if i == 4:
                    page.keyboard.press("p")
                    skip(30000)
                    page.keyboard.press("p")
                    expect(page.locator("#gy-spin")).to_have_attribute("data-spin", reply)
                duration = {"top": 1390, "back": 1635, "side": 1495}[spin]
                pace = 1.4 if i < 3 else 1.25 if i < 5 else 1.1
                late = 5 if clean else {2: 220, 4: 170, 5: 140}.get(i, 5)
                skip(round(duration * pace) + late)
                page.tap("#gy-" + lane)
                skip(1500)
                if clean or i >= 4:
                    message = "On target!" if late > 118 else "Perfect counter!"
                    hits += 1
                else:
                    message = ["Try Backspin · Right", "Try Topspin · Left", "Tap sooner"][i]
            expect(page.locator("#gy-status")).to_contain_text(message)
            expect(page.locator("#gy-progress .gy-good")).to_have_count(hits)
            skip(1500)

        assert hits == (8 if clean else 4)
        expect(page.locator("#gy-summary")).to_contain_text(f"Spin Lab · {hits} of 8 on target")
        expect(page.locator("#gy-earned")).to_have_text(f"+{hits * 3} XP")
        if not clean:
            page.tap("#gy-coach-open")
            expect(page.locator("#gy-coach-focus")).to_have_text("Read the spin")
            page.tap("#gy-coach-practice")
            expect(page.locator("[name=drill][value=lab]")).to_be_checked()
            page.tap("#gy-setup header button")
        page.tap("#gy-again")
        expect(page.locator("#gy-lab-step")).to_contain_text("Lesson 1")
        page.tap("#gy-solo")
        page.tap("#gy-solo")
        expect(page.locator("#gy-lab-card")).to_be_hidden()
        page.tap("#gy-solo")
        page.tap("#gy-rank-open")
        expect(page.locator("[data-record=drills]")).to_have_text("1")
        expect(page.locator("[data-record=matches]")).to_have_text("0")
        assert not errors
        browser.close()


def test_kitchen_battles_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.tap("#gy-practice")
        sizes = [(320, 568), (360, 780), (320, 780), (568, 320), (740, 320), (390, 844)]
        for menu in ("setup", "kitchen"):
            if menu == "kitchen":
                page.tap("#gy-kitchen-open")
            for width, height in sizes:
                page.set_viewport_size({"width": width, "height": height})
                assert page.locator("#gy-" + menu).evaluate("""e =>
                    e.scrollHeight <= e.clientHeight && e.scrollWidth <= e.clientWidth""")
                button = "#gy-begin" if menu == "setup" else "#gy-kitchen-play"
                expect(page.locator(button)).to_be_in_viewport(ratio=.99)
        page.tap("#gy-kitchen header button")
        page.tap("#gy-kitchen-open")
        page.tap("#gy-kitchen-play")
        expect(page.locator("#gy-tactics")).to_be_hidden()
        guide = page.locator("#gy-kitchen-guide")
        call = page.locator("#gy-kitchen-call")
        flight = page.locator("#gy-flight-label")
        skip(1400)

        def hit(lane, delay, outgoing, duration):
            skip(delay)
            page.tap("#gy-" + lane)
            expect(flight).to_have_text(outgoing)
            skip(duration)

        for point in range(3):
            if point:
                skip(1100)
                skip(850)
            first, second = ("left", "right") if point != 1 else ("right", "left")
            expect(call).to_have_text("Dink")
            expect(guide).to_have_attribute("data-charge", "0")
            page.keyboard.press("ArrowUp")
            page.keyboard.press("t")
            hit(first, 1300, "Dink", 640)
            expect(guide).to_have_attribute("data-charge", "1")
            expect(page.locator("#gy-kitchen-aim")).to_contain_text(second.title())
            hit(second, 1176 - 55 * point, "Dink", 640)
            expect(guide).to_have_attribute("data-charge", "2")
            expect(flight).to_have_text("Pop-up")
            expect(call).to_have_text("Smash")
            expect(page.locator("#gy-kitchen-aim")).to_contain_text(first.title())
            if not point:
                for width, height in sizes:
                    page.set_viewport_size({"width": width, "height": height})
                    expect(guide).to_be_in_viewport(ratio=.99)
                    assert guide.evaluate("""e => {
                        const a = e.getBoundingClientRect(), b = document.querySelector('#gy-shots').getBoundingClientRect();
                        return a.bottom <= b.top || a.right <= b.left;
                    }""")
                page.tap("#gy-hold")
                skip(45000)
                expect(page.locator("#gy-paused-note")).to_contain_text("Kitchen Battles")
                page.tap("#gy-continue")
            hit(first, 1040, "Smash", 480)
            expect(page.locator("#gy-bottom-score")).to_have_text(str(point + 1))
        expect(page.locator("#gy-winner")).to_have_text("Kitchen victory!")
        expect(page.locator("#gy-summary")).to_contain_text("3–0 · New best rally 5")
        expect(page.locator("#gy-award")).to_be_hidden()
        expect(page.locator("#gy-rival-result")).to_be_hidden()
        expect(guide).to_be_hidden()
        page.tap("#gy-replay-last")
        expect(flight).to_have_text("Smash")
        page.tap("#gy-skip")
        page.tap("#gy-again")

        # Predictable dinks invite a drive. A soft block restores a neutral rally.
        skip(1400)
        hit("left", 1300, "Dink", 640)
        hit("left", 1176, "Dink", 640)
        expect(call).to_have_text("Block the drive")
        skip(760)
        page.keyboard.press("Space")
        expect(flight).to_have_text("Block")
        skip(640)
        expect(call).to_have_text("Dink")
        hit("left", 1080, "Dink", 640)
        hit("right", 1032, "Dink", 640)
        hit("right", 1040, "Smash", 480)
        expect(flight).to_have_text("Blocked")
        expect(page.locator("#gy-bottom-score")).to_have_text("0")
        # A mistimed dink gives the opponent the overhead instead.
        hit("hit", 936 + 160, "Pop-up", 780)
        expect(call).to_have_text("Block the smash")
        expect(flight).to_have_text("Smash")
        for point in range(3):
            skip(2000)
            if point < 2:
                skip(1100)
                skip(850)
        expect(page.locator("#gy-summary")).to_contain_text("0–3")
        expect(page.locator("#gy-retry-play")).to_be_hidden()
        page.tap("#gy-reselect")
        expect(page.locator("#gy-kitchen-record")).to_have_text("Best 14")
        page.reload()
        page.tap("#gy-practice")
        expect(page.locator("#gy-kitchen-record")).to_have_text("Best 14")
        page.tap("#gy-setup header button")
        page.tap("#gy-solo")
        expect(guide).to_be_hidden()
        expect(page.locator("#gy-tactics")).to_be_visible()
        skip(1400)
        expect(page.locator("#gy-hit")).to_have_text("Hit")
        assert not errors
        browser.close()


def test_rally_retry_after_a_solo_loss(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward

        # Compare the whole decision sequence including chase times, recent spins,
        # prior-point reads and Beginner's running feed index, twice per opponent.
        checked = page.evaluate("""() => {
          const verified = [];
          function point(ai, count) {
            const shots = [ai.serve()];
            for (let i = 0; i < count; i++) {
              shots.push(ai.chase({origin:-1, lane:i % 2 ? 1 : -1, rally:i*2+1,
                style:"drive", spin:"top", target:"deep", net:i % 2 === 0, receiver_net:false}));
              shots.push(ai.reply(), ai.tip);
            }
            return JSON.stringify(shots);
          }
          for (const style of document.querySelectorAll("#gy-style option")) {
            for (const level of document.querySelectorAll("[name=level]")) {
              let seed = 23;
              const ai = pickleOpponent(level.value, () => (seed = seed*16807 % 2147483647)/2147483647, style.value);
              point(ai, 3);
              const restart = ai.checkpoint();
              const expected = point(ai, 10), end = seed;
              if (point(restart(), 10) === expected && point(restart(), 10) === expected && end === seed)
                verified.push(style.value + level.value);
            }
          }
          return verified;
        }""")
        assert len(set(checked)) == 32
        page.tap("#gy-level")
        page.tap("[name=level][value=beginner]")
        page.select_option("#gy-style", "spin")
        page.evaluate("Math.random = () => .01")
        page.tap("#gy-begin")
        for i in range(4):
            if i:
                skip(1100)
            skip(850 if i else 1400)
            skip(2400)
        skip(1100)
        skip(850)
        panel = page.locator("#gy-court-panel")
        play = page.locator("#gy-retry-play")
        bar = page.locator("#gy-retry-bar")
        sheet = page.locator("#gy-retry-result")

        def hit():
            for _ in range(40):
                if page.locator(".gy-perfect").count():
                    break
                skip(65)
            assert page.locator(".gy-perfect").count()
            page.tap("#gy-hit")
            for _ in range(40):
                skip(65)
                if page.locator("#gy-window").is_visible() and not page.locator(".gy-aim").count():
                    return
            pytest.fail("No reply to the center shot")

        def repeat_shots():
            hit()
            expect(panel).to_have_attribute("data-spin", "top")
            hit()
            expect(panel).to_have_attribute("data-spin", "side")

        def check_sizes(element):
            for w, h in [(320, 568), (568, 320), (740, 320), (390, 844)]:
                page.set_viewport_size({"width": w, "height": h})
                expect(element).to_be_in_viewport(ratio=.99)
                assert element.evaluate("e => e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight")

        repeat_shots()
        skip(2600)
        check_sizes(page.locator("#gy-result"))
        expect(page.locator("#gy-summary")).to_contain_text("0–5")
        expect(page.locator("#gy-rival-result b")).to_have_text("0–1")
        recap = page.locator("#gy-result").inner_text()
        records = page.evaluate("JSON.stringify(localStorage)")
        page.evaluate("Math.random = () => .95")
        play.tap()
        skip(1150)
        repeat_shots()
        check_sizes(bar)
        expect(bar).to_have_attribute("data-stage", "match")
        page.keyboard.press("p")
        skip(30000)
        expect(page.locator("#gy-paused-note")).to_contain_text("Rally Retry")
        page.tap("#gy-continue")
        skip(2600)
        check_sizes(sheet)
        expect(page.locator("#gy-retry-title")).to_have_text("Same spot")
        expect(page.locator("#gy-retry-tip")).to_contain_text("curve")
        page.tap("#gy-retry-again")
        skip(1150)
        repeat_shots()
        hit()
        expect(bar).to_have_attribute("data-stage", "past")
        expect(page.locator("#gy-star")).to_have_text("Ready")
        skip(2600)
        expect(page.locator("#gy-retry-returns")).to_have_text("3")
        expect(page.locator("#gy-retry-perfect")).to_have_text("3")

        # Change the first shot and win the point without awarding a match win.
        page.tap("#gy-retry-again")
        expect(page.locator("#gy-star")).to_have_text("0/6")
        skip(1150)
        skip(1959)
        page.tap("[data-choice=dink]")
        page.tap("#gy-right")
        skip(1800)
        expect(page.locator("#gy-retry-title")).to_have_text("Point won!")
        expect(page.locator("#gy-retry-original")).to_have_text("2")
        expect(page.locator("#gy-retry-returns")).to_have_text("1")
        check_sizes(sheet)
        page.tap("#gy-retry-back")
        expect(play).to_be_focused()
        expect(page.locator("#gy-rally")).to_have_text("4")
        assert page.locator("#gy-result").inner_text() == recap
        assert page.evaluate("JSON.stringify(localStorage)") == records
        page.tap("#gy-replay-last")
        expect(panel).to_have_attribute("data-spin", "side")
        page.tap("#gy-skip")
        page.tap("#gy-coach-open")
        expect(page.locator("#gy-coach-sample")).to_have_text("2 returns · 5 misses")
        page.tap("#gy-coach-close")
        play.tap()
        page.tap("#gy-hold")
        page.tap("#gy-end-solo")
        skip(30000)
        expect(page.locator("#gy-ball")).to_be_hidden()
        expect(play).to_be_visible()
        page.tap("#gy-again")
        expect(page.locator("#gy-status")).to_contain_text("Revenge match")
        expect(bar).to_be_hidden()
        assert not errors
        browser.close()


def test_pickleball_league_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.tap("#gy-cup-open")
        draw = page.locator("#gy-cup-rounds strong").all_text_contents()
        page.tap("#gy-league-open")
        games = page.locator("#gy-league-games tr")
        schedule = games.evaluate_all("rows => rows.map(row => row.dataset.style)")
        assert len(set(schedule)) == len(schedule) == 8 and {"balanced", "spin"} <= set(schedule)
        for width, height in [(320, 568), (568, 320), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            for view in ["schedule", "prizes", "table"]:
                page.tap(f"[aria-controls=gy-league-{view}]")
                assert page.locator("#gy-league").evaluate("el => el.scrollWidth <= el.clientWidth")
                expect(page.locator("#gy-league-play")).to_be_in_viewport(ratio=.99)
        page.tap("#gy-league-play")
        page.tap("#gy-solo")
        page.tap("#gy-cup-open")
        expect(page.locator("#gy-cup-rounds strong")).to_have_text(draw)
        page.tap("#gy-league-open")
        expect(page.locator("#gy-league-count")).to_have_text("0 / 8 played")
        for i, style in enumerate(schedule):
            expect(page.locator("#gy-league-games [data-state=Next]")).to_have_attribute("data-style", style)
            assert len(page.locator("#gy-league-note").inner_text()) > 1
            page.evaluate("Math.random = () => .01")
            page.tap("#gy-league-play")
            expect(page.locator("#gy-status")).to_contain_text(f"League {i + 1}/8")
            skip(1400)
            skip(1959)
            page.tap("[data-choice=dink]")
            page.keyboard.press("b")
            page.tap("#gy-right")
            skip(1850)
            expect(page.locator("#gy-again")).to_have_text("View league")
            expect(page.locator("#gy-result")).to_have_attribute("data-victory", "title" if i == 7 else "win")
            page.tap("#gy-again")
            if not i:
                progress = page.evaluate("""JSON.parse(localStorage.getItem('office.gym.progress.v1.' +
                                         document.querySelector('#gym').dataset.me))""")
                assert progress["xp"] > 0 and progress["rivals"]["beginner/" + style]["wins"] == 1
                page.reload()
                page.tap("#gy-cup-open")
                page.tap("#gy-league-open")
            expect(page.locator("#gy-league-games [data-state=Won]")).to_have_count(i + 1)
        expect(page.locator("#gy-league-goal")).to_have_text("Promoted to Silver")
        expect(page.locator('#gy-courts [data-court=gold]')).to_be_enabled()
        page.tap("[aria-controls=gy-league-prizes]")
        previews = page.locator("#gy-courts [data-league] i")
        assert previews.evaluate_all("""tiles => tiles.length === 4 && tiles.every(tile =>
            getComputedStyle(tile).backgroundImage !== 'none')""")
        page.tap("#gy-league-rewards [data-reward=Blaze]")
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "blaze")
        page.tap("#gy-league-play")
        expect(page.locator("#gy-league-name")).to_have_text("Silver division")
        for _ in range(8):
            page.tap("#gy-league-play")
            skip(1400)
            skip(2500)
            expect(page.locator("#gy-retry-play")).to_be_hidden()
            page.tap("#gy-again")
        expect(page.locator("#gy-league-goal")).to_have_text("Relegated to Bronze")
        page.tap("#gy-league-play")
        page.reload()
        page.tap("#gy-cup-open")
        page.tap("#gy-league-open")
        expect(page.locator("#gy-league-season")).to_have_text("Season 3")
        expect(page.locator("#gy-league-name")).to_have_text("Bronze division")
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "blaze")
        expect(page.locator("#gy-league-rewards [data-reward=Blaze] b")).to_have_text("Equipped")
        expect(page.locator("#gy-league-rewards [data-reward=Glacier]")).to_be_disabled()
        assert not errors
        browser.close()


def test_league_seasons_and_stale_fixtures(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[1]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))

        def enter_league(page):
            page.goto(origin + "/office/gym")
            page.evaluate("""() => {
                window.league = pickleLeague(document.querySelector('#gym').dataset.me,
                    (practice, round) => window.fixture = round);
                league.open();
            }""")

        first, other = ctx.new_page(), ctx.new_page()
        enter_league(first)
        enter_league(other)
        other.click("#gy-league-play")
        assert other.evaluate("league.finish(fixture, 4, 4)") is None
        for index, level in enumerate(["beginner", "intermediate", "advanced", "champion"]):
            if index:
                first.click("#gy-league-play")
            assert first.evaluate("""() => {
                for (let i = 0; i < 8; i++) {
                    document.querySelector('#gy-league-play').click();
                    if (fixture.index !== i || !league.finish(fixture, 5, 0)) return false;
                    league.open();
                }
                return fixture.level;
            }""") == level
            assert first.evaluate("league.hasTitle(0)") and first.evaluate(f"league.hasTitle({index})")
            assert first.evaluate("league.finish(fixture, 5, 0)") is None
            expect(first.locator("#gy-league-rank")).to_have_text("#1 of 9")
            rows = first.locator("#gy-league-rows tr").evaluate_all(
                "rows => rows.map(row => [...row.cells].slice(2).map(cell => Number(cell.textContent)))")
            assert len(rows) == 9 and all(w + loss == 8 for w, loss, diff in rows)
            assert sum(row[0] for row in rows) == 36 and sum(row[2] for row in rows) == 0
        expect(first.locator("#gy-league-goal")).to_have_text("Stay in Diamond")
        assert other.evaluate("league.finish(fixture, 0, 5)") is None
        assert first.evaluate("JSON.parse(localStorage.getItem(league.key)).titles") == [1, 1, 1, 1]
        # Check both cutoffs using the same opponents and point margins each time.
        assert first.evaluate("""() => {
            const styles = [...document.querySelector('#gy-style').options].map(opt => opt.value);
            return [[5,'LLWWWWWL'], [23,'WWWWWLLL'], [3,'LLLLWWWL'], [2,'LLLLLWWL']].map(([seed, line]) => {
                const scores = [...line].map(c => c === 'W' ? [5,1] : [2,5]);
                const {rank, next} = pickleLeagueTable({seed, scores, division:1}, styles, 5);
                return [rank, next];
            });
        }""") == [[2, 2], [3, 1], [7, 1], [8, 0]]
        ctx.add_cookies([cookies[0]])
        enter_league(other)
        expect(other.locator("#gy-league-name")).to_have_text("Bronze division")
        assert not other.evaluate("league.hasTitle(0)")
        other.evaluate("localStorage.setItem(league.key, '{bad')")
        enter_league(other)
        expect(other.locator("#gy-league-count")).to_have_text("0 / 8 played")
        other.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw new Error('blocked')}})")
        enter_league(other)
        expect(other.locator("#gy-league-save")).to_contain_text("Storage blocked")
        other.click("#gy-league-play")
        other.evaluate("league.finish(fixture, 2, 5); league.open()")
        expect(other.locator("#gy-league-count")).to_have_text("1 / 8 played")
        browser.close()


def test_doubles_cup_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward

        def open_cup():
            page.tap("#gy-level")
            page.tap("#gy-doubles-open")
            page.tap("#gy-duo-toggle")
            page.evaluate("Math.random = () => .2")

        open_cup()
        for w, h in [(320, 568), (568, 320), (390, 844)]:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("#gy-doubles-play")).to_be_in_viewport(ratio=.99)
            assert page.locator("#gy-doubles").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.tap('#gy-halves [value="1"]')
        page.tap("#gy-doubles-play")
        assert page.locator("#gy-player-bottom").evaluate("el => parseFloat(el.style.left)") == 75
        page.tap("#gy-hold")
        expect(page.locator("#gy-paused-note")).to_contain_text("Quarterfinal · Us 0 – 0 Ripples")
        page.tap("#gy-continue")
        page.tap("#gy-solo")
        open_cup()
        expect(page.locator("#gy-doubles-play")).to_have_text("Play quarterfinal")
        page.tap('#gy-halves [value="-1"]')
        drive = False
        for i, (team, left, right) in enumerate([("Ripples", "frog", "owl"), ("Sparks", "fox", "frog"),
                                                  ("Crowns", "fox", "owl")]):
            page.tap("#gy-doubles-play")
            expect(page.locator("#gy-top-name")).to_have_text(team)
            expect(page.locator("#gy-player-top")).to_have_attribute("data-boss", left)
            expect(page.locator("#gy-player-wing")).to_have_attribute("data-boss", right)
            for _ in range(22):
                if page.locator("#gy-result").is_visible():
                    break
                if page.locator("#gy-right").is_enabled():
                    for _ in range(44):
                        if page.locator(".gy-perfect").count():
                            break
                        skip(55)
                    page.tap("#gy-right")
                    skip(105)
                if page.locator("#gy-duo-meter[data-firing]").is_visible():
                    expect(page.locator("#gy-flight-label")).to_contain_text("Team drive!")
                    expect(page.locator("#gy-court-panel")).to_have_attribute("data-spin", "top")
                    drive = True
                skip(2050)
            expect(page.locator("#gy-again")).to_have_text("View doubles cup")
            expect(page.locator("#gy-retry-play")).to_be_hidden()
            if i == 2:
                expect(page.locator("#gy-winner")).to_have_text("Cup champions!")
                expect(page.locator("#gy-victory-cup")).to_be_visible()
                page.tap("#gy-replay-last")
                expect(page.locator("#gy-pair-hud")).to_be_hidden()
                page.tap("#gy-skip")
            page.tap("#gy-again")
            if not i:
                charge = page.locator("#gy-duo-charge").text_content()
                assert charge != "Chemistry 0/3"
                page.reload()
                open_cup()
                expect(page.locator("#gy-duo-charge")).to_have_text(charge)
            expect(page.locator("#gy-duo-bracket [data-state=Won]")).to_have_count(i + 1)
        assert drive
        expect(page.locator("#gy-duo-titles")).to_have_text("1 title")
        page.tap("#gy-doubles-play")
        expect(page.locator("#gy-duo-charge")).to_have_text("Chemistry 0/3")
        page.tap("#gy-doubles-play")
        skip(1400)
        skip(2500)
        page.tap("#gy-again")
        expect(page.locator("#gy-duo-state")).to_have_text("Knocked out")
        expect(page.locator("#gy-duo-titles")).to_have_text("1 title")
        expect(page.locator("#gy-doubles-play")).to_have_text("New cup")
        page.tap("#gy-duo-toggle")
        page.tap("#gy-doubles-play")
        skip(1400)
        expect(page.locator("#gy-top-name")).to_have_text("Crowns")
        expect(page.locator("#gy-duo-meter")).to_be_hidden()
        # Browsing the finished cup must not redirect a single-match rematch.
        skip(2500)
        page.tap("#gy-reselect")
        page.tap("#gy-duo-toggle")
        page.tap("#gy-doubles-close")
        page.tap("#gy-again")
        skip(1400)
        expect(page.locator("#gy-top-name")).to_have_text("Crowns")
        expect(page.locator("#gy-duo-meter")).to_be_hidden()
        page.tap("#gy-solo")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        assert not errors
        browser.close()


def test_doubles_cup_chemistry_and_storage(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[1]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))

        def enter_cup(page):
            page.goto(origin + "/office/gym")
            page.evaluate("""() => {
                window.cup = pickleDoublesCup(document.querySelector('#gym').dataset.me);
                cup.display();
                window.round = cup.next();
            }""")

        first, other = ctx.new_page(), ctx.new_page()
        enter_cup(first)
        enter_cup(other)
        # A rescue off a middle serve leaves a full two assists ready to use.
        for side in [-1, 1]:
            assert first.evaluate("""half => {
                const pair = picklePair(half, round.difficulty, {...round, charge:2});
                pair.serve(1);
                const save = pair.miss();
                const remaining = pair.charge;
                const serve = pair.serve(0);
                pair.hit({...pickleReturn(serve, "auto", "good", false), origin:half, lane:half, rally:1});
                const reply = pair.next(false);
                const drive = pair.next(false);
                return [save.signature, remaining, reply.style, drive.lane, drive.style, drive.spin,
                        pair.charge, pair.totals.drives];
            }""", side) == ["Partner save!", 2, "dink" if side < 0 else "lob", -side, "drive", "top", 0, 1]
        assert first.evaluate("cup.finish({pairCup:round, me:4, pet:4, team:{charge:2}})") == "Invalid cup result"
        assert first.evaluate("cup.finish({pairCup:round, me:5, pet:3, team:{charge:2}})") == "Quarterfinal won!"
        assert other.evaluate("cup.finish({pairCup:round, me:1, pet:5, team:{charge:0}})") == "Cup already updated"
        enter_cup(other)
        assert other.evaluate("[round.index, round.charge]") == [1, 2]
        ctx.add_cookies([cookies[0]])
        enter_cup(other)
        assert other.evaluate("[round.index, round.charge]") == [0, 0]
        other.evaluate("""localStorage.setItem('office.gym.doubles.cup.v1.' + document.querySelector('#gym').dataset.me,
                          JSON.stringify({id:3, titles:2, charge:0, scores:[[1,5],[5,0]]}))""")
        enter_cup(other)
        expect(other.locator("#gy-duo-titles")).to_have_text("0 titles")
        other.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw new Error('blocked')}})")
        enter_cup(other)
        expect(other.locator("#gy-duo-save")).to_contain_text("Storage blocked")
        other.evaluate("cup.finish({pairCup:round, me:5, pet:1, team:{charge:1}}); cup.display()")
        expect(other.locator("#gy-duo-state")).to_have_text("Semifinal next")
        browser.close()


@pytest.mark.parametrize("choice,signature,style,spin,target", [
    ("auto", "comet", "drive", "top", "deep"),
    ("dink", "frost", "dink", "back", "short"),
    ("lob", "orbit", "lob", "side", "high"),
])
def test_live_signature_energy_and_validation(monkeypatch, choice, signature, style, spin, target):
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]

    def hit(**kwargs):
        now[0] += 2
        m = gym.match_state()
        return gym.hit(m["turn"], mid, m["rally"], shot=m["shot"], **kwargs)

    for invalid in [True, "true", 1, [], None]:
        assert hit(powered=invalid) == "tactic"
    for _ in range(3):
        assert hit(fast=True) is None
        assert hit() is None
    before = gym.match_state()
    assert before["energy"] == {"1": 1, "2": 6}
    assert gym.hit(2, mid, 6, shot=1, powered=True) == "stale"
    assert gym.hit(1, mid, 6, shot=7, powered=True) == "tactic"
    assert hit(powered=True, choice=choice, spin="flat", quality="great") is None
    m = gym.snapshot()["match"]
    assert m["energy"] == {"1": 1, "2": 0} and before["energy"]["2"] == 6
    assert (m["special"], m["style"], m["spin"], m["target"]) == (signature, style, spin, target)
    assert m["quality"] == "great" and m["perfect"]["2"] == 3
    assert gym.hit(2, mid, 6, shot=7, choice=choice, powered=True) is not None
    assert gym.match_state()["shot"] == 8 and gym.match_state()["energy"] == m["energy"]
    assert gym.miss(1, mid, 7, shot=8) is None
    assert gym.match_state()["special"] is None
    assert gym.match_state()["energy"] == {"1": 1, "2": 0}
    assert gym.forfeit(2, mid) is None
    gym.challenge(1, 2); gym.accept(2, 1)
    assert gym.match_state()["energy"] == {"1": 0, "2": 0}


def test_signature_shots_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        _track_match_sounds(page)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.evaluate("Math.random = () => .7")
        star = page.locator("#gy-star")
        panel = page.locator("#gy-court-panel")
        # Check how much time each stance gives a live receiver, and the
        # extra movement time a solo opponent needs for the same shot.
        for name in ("comet", "frost", "orbit"):
            back, net = page.evaluate("""name => [false, true].map(atNet => {
                const spin = pickleSpin(pickleSpecials[name].spin, "perfect", 1, "bottom",
                                        name === "orbit" && !atNet, name === "frost");
                pickleSpecialFlight(name, spin, atNet, "perfect");
                return [spin.time, spin.adjustment];
            })""", name)
            if name == "orbit":
                assert back[0] > net[0] and back[1] < net[1]
            else:
                assert net[0] > back[0] and net[1] < back[1]

        def perfect(aim):
            for _ in range(45):
                if page.locator(".gy-perfect").count():
                    break
                skip(55)
            assert page.locator(".gy-perfect").count()
            page.tap("#gy-" + aim)
            skip(110)

        for choice, name, spin in [(None, "Comet", "Topspin"), ("dink", "Frost", "Backspin"),
                                   ("lob", "Orbit", "Sidespin")]:
            page.tap("#gy-solo")
            skip(1400)
            expect(star).to_have_text("0/6")
            expect(star).to_be_disabled()
            for value in ("2/6", "4/6", "Ready"):
                perfect("hit")
                expect(star).to_have_text(value)
                skip(1950)
            if not choice:
                for w, h in [(320, 568), (568, 320), (390, 844)]:
                    page.set_viewport_size({"width": w, "height": h})
                    assert page.locator("#gy-tactics button:visible").evaluate_all("""buttons =>
                      buttons.length === 6 && buttons.every(b => {
                        const {x,y,width,height} = b.getBoundingClientRect();
                        return Math.round(width) >= 44 && height >= 44 &&
                          b.contains(document.elementFromPoint(x + width/2, y + height/2));
                      })""")
            page.evaluate("courtSounds.length = 0")
            page.keyboard.press("e")
            expect(star).to_have_text("Comet")
            assert page.evaluate("courtSounds.some(s => s.ms === 706)")  # Charge.
            star.tap()
            expect(star).to_have_text("Ready")
            star.tap()
            if choice:
                page.tap(f"[data-choice={choice}]")
            expect(star).to_have_text(name)
            expect(page.locator("#gy-spin")).to_have_text(spin)
            page.tap("#gy-hold")
            skip(5000)
            page.tap("#gy-continue")
            page.evaluate("courtSounds.length = 0")
            perfect("right")
            expect(page.locator("#gy-flight-label")).to_have_text(name + " " + spin)
            release = 793 if choice == "lob" else 667
            assert page.evaluate("ms => courtSounds.filter(s => s.ms === ms).length", release) == 1
            expect(panel).to_have_attribute("data-special", name.lower())
            expect(page.locator("#gy-trail")).to_be_hidden()
            expect(star).to_have_text("0/6")
            expect(page.locator("#gy-spin")).to_be_enabled()
            page.tap("#gy-solo")
        page.tap("#gy-practice")
        page.tap("#gy-begin")
        expect(star).to_be_hidden()
        assert not errors
        browser.close()


def test_live_signature_reaches_spectator_coach_and_replay(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages = []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            page = ctx.new_page()
            page.clock.install()  # Schedule contact frames even with several active courts.
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, spectator = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.get_by_role("button", name="Challenge Clover").click()
        for page in (a, b):
            _arm_live_shots(page, "gy-right", 3, "gy-perfect")
        b.click("#gy-accept")
        expect(b.locator("#gy-rally")).to_have_text("6", timeout=16000)
        expect(b.locator("#gy-star")).to_have_text("Ready")
        b.keyboard.press("e")
        b.keyboard.press("ArrowUp")
        _arm_live_shots(b, "gy-right", 1, "gy-perfect")
        for page in pages:
            expect(page.locator("#gy-flight-label")).to_have_text("Orbit Sidespin")
        expect(b.locator("#gy-star")).to_have_text("0/6")
        expect(a.locator("#gy-star")).to_have_text("Ready")
        expect(spectator.locator("#gy-star")).to_be_hidden()
        expect(b.locator("#gy-winner")).to_be_visible()
        b.click("#gy-coach-open")
        expect(b.locator("#gy-coach-detail")).to_contain_text("Orbit · Sidespin · Right · Perfect")
        b.click("#gy-coach-close")
        b.click("#gy-replay-last")
        expect(b.locator("#gy-court-panel")).to_have_attribute("data-special", "orbit")
        expect(b.locator("#gy-star")).to_be_hidden()
        browser.close()


def test_signature_save_keeps_charge_and_skips_bonus(monkeypatch):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    mid = gym.match_state()["id"]
    for i in range(3):
        assert gym.hit(2, mid, 2*i, shot=2*i+1, fast=True) is None
        assert gym.hit(1, mid, 2*i+1, shot=2*i+2, choice="dink") is None
    assert gym.hit(2, mid, 6, shot=7, quality="save", powered=True) == "tactic"
    assert gym.hit(2, mid, 6, shot=7, quality="save") is None
    assert gym.match_state()["energy"]["2"] == 6
    assert gym.hit(1, mid, 7, shot=8, choice="dink") is None
    assert gym.hit(2, mid, 8, shot=9, powered=True) is None
    assert gym.hit(1, mid, 9, shot=10, choice="dink") is None
    assert gym.hit(2, mid, 10, shot=11, quality="save") is None
    assert gym.match_state()["energy"]["2"] == 0


def test_signature_lab_attacks_defenses_and_medals(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        prefix = "office.gym.signature.lab.v1." + page.locator("#gym").get_attribute("data-me") + "."
        page.evaluate("key => localStorage.setItem(key, '99')", prefix + "orbit")
        page.tap("#gy-practice")
        page.tap("#gy-signature-open")
        expect(page.locator("#gy-signature-lab b")).to_have_text(["Unranked"] * 3)
        sizes = [(320, 568), (568, 320), (390, 844)]
        for w, h in sizes:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("button[data-lesson=orbit]")).to_be_in_viewport(ratio=.99)

        def hit(aim):
            for _ in range(55):
                if page.locator(".gy-perfect").count():
                    break
                skip(55)
            assert page.locator(".gy-perfect").count()
            page.tap("#gy-" + aim)
            skip(110)

        def feedback(message):
            skip(1750)
            expect(page.locator("#gy-status")).to_have_text(message)
            skip(1500)

        for name, move, stance, medal in [("orbit", "lob", "back", "Gold"),
                                          ("frost", "dink", "net", "Bronze"),
                                          ("comet", None, "net", "Silver")]:
            if name == "comet":
                page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('blocked'); } }")
            page.tap(f"button[data-lesson={name}]")
            for i in range(2):
                star = page.locator("#gy-star")
                expect(star).to_have_text("Ready")
                expect(page.locator("#gy-status")).to_be_empty()
                if name == "orbit" and not i:
                    for w, h in sizes:
                        page.set_viewport_size({"width": w, "height": h})
                        expect(page.locator("#gy-lab-feed")).to_be_in_viewport(ratio=.99)
                    page.tap("#gy-hold")
                    skip(30000)
                    page.tap("#gy-continue")
                    expect(page.locator("#gy-lab-feed")).to_be_focused()

                page.keyboard.press("e")
                if move and not (name == "frost" and i):
                    page.tap(f"[data-choice={move}]")
                page.tap("#gy-lab-feed")
                if name == "comet" and i:
                    skip(3000)
                    expect(page.locator("#gy-status")).to_contain_text("Missed")
                    skip(1500)
                else:
                    hit("right" if i else "left")
                    wrong = name == "frost" and i
                    expect(page.locator("#gy-court-panel")).to_have_attribute("data-special", "comet" if wrong else name)
                    feedback("Try ★ + Dink" if wrong else "Perfect!")

                expect(star).to_be_hidden()
                expect(page.locator("#gy-lab-title")).to_have_text("Defend " + name.title())
                late = name == "frost" and i
                if not late:
                    page.tap(f"[data-position={stance}]")
                page.tap("#gy-lab-feed")
                hit("hit")
                skip(1400)
                expect(page.locator("#gy-court-panel")).to_have_attribute("data-special", name)
                if late:
                    page.tap("[data-position=net]")  # Too late to defend this flight.
                if name == "orbit":
                    expect(page.locator("#gy-hit")).to_have_text("Smash")
                    page.keyboard.press("p")
                    skip(30000)
                    page.keyboard.press("p")
                hit("hit")
                feedback("Net before first hit" if late else "Perfect!")

            expect(page.locator("#gy-winner")).to_have_text(name.title() + " · " + medal)
            expect(page.locator("#gy-signature-medal")).to_be_visible()
            expect(page.locator("#gy-award")).to_be_hidden()
            page.tap("#gy-reselect")
            expect(page.locator(f"button[data-lesson={name}] b")).to_have_text(medal)

        expect(page.locator("#gy-signature-save")).to_contain_text("until reload")
        page.tap("button[data-lesson=orbit]")
        # Two correct attacks alone can't win Bronze or replace a saved Gold.
        for side in ("left", "right"):
            page.tap("#gy-star")
            page.keyboard.press("ArrowUp")
            page.tap("#gy-lab-feed")
            hit(side)
            feedback("Perfect!")
            page.tap("#gy-lab-feed")
            skip(3000)
            skip(1500)
        expect(page.locator("#gy-summary")).to_contain_text("Attack 2/2 · Defense 0/2")
        expect(page.locator("#gy-signature-medal")).to_be_hidden()
        page.tap("#gy-again")
        expect(page.locator("#gy-lab-title")).to_have_text("Fire Orbit")
        page.tap("#gy-solo")
        page.tap("#gy-rank-open")
        expect(page.locator("[data-record=drills]")).to_have_text("0")
        expect(page.locator("[data-record=matches]")).to_have_text("0")
        page.reload()
        page.tap("#gy-practice")
        page.tap("#gy-signature-open")
        expect(page.locator("#gy-signature-lab b")).to_have_text(["Unranked", "Bronze", "Gold"])
        assert not errors
        browser.close()


def test_signature_lab_gold_counts_finishes_only(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 568, "height": 320}, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.click("#gy-practice")
        page.click("#gy-signature-open")
        page.click("button[data-lesson=comet]")
        for perfects, medal in [(1, "Silver"), (2, "Gold")]:
            for i in range(4):
                defending = i % 2
                page.keyboard.press("w" if defending else "e")
                page.click("#gy-lab-feed")
                # Perfect on both setup contacts, Good on the remaining finishes.
                delay = 5 if i < perfects else 140
                feed = 1975 if i < 2 else 1580
                if defending:
                    skip(feed + 5)
                    page.keyboard.press("Space")
                    skip(1500)
                    skip((1404 if i == 1 else 1170) + delay)
                    page.keyboard.press("Space")
                else:
                    skip(feed + delay)
                    page.keyboard.press("ArrowLeft" if not i else "ArrowRight")
                skip(1600)
                skip(1500)
            expect(page.locator("#gy-winner")).to_have_text("Comet · " + medal)
            expect(page.locator("#gy-summary")).to_contain_text(f"Defense 2/2 · {perfects} Perfect")
            assert page.locator("#gy-result").evaluate("r => r.scrollHeight <= r.clientHeight")
            page.click("#gy-again")
        browser.close()


def test_boss_rush_shared_lives_replays_and_exclusive_court(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                  has_touch=True, reduced_motion="reduce")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        skip = page.clock.fast_forward
        page.evaluate("Math.random = () => .1")
        reward = page.locator("#gy-courts [data-boss-rush]")
        hearts = page.locator("#gy-boss-lives")
        panel = page.locator("#gy-court-panel")
        star = page.locator("#gy-star")
        page.tap("#gy-cup-open")
        state = page.locator("#gy-cup-state").text_content()
        page.tap("#gy-boss-open")
        page.tap("#gy-boss-options [data-boss=owl]")
        page.tap("#gy-boss-toggle")
        expect(page.locator("#gy-boss-options button:disabled")).to_have_count(3)
        page.tap("#gy-boss-toggle")
        expect(page.locator("#gy-boss-play")).to_have_text("Face Astra")
        page.tap("#gy-boss-toggle")
        sizes = [(320, 568), (568, 320), (390, 844)]
        for w, h in sizes:
            page.set_viewport_size({"width": w, "height": h})
            expect(page.locator("#gy-boss-play")).to_be_in_viewport(ratio=.99)
            expect(page.locator("#gy-boss-toggle")).to_be_in_viewport(ratio=.99)
        page.tap("#gy-boss-play")
        expect(reward).to_be_disabled()
        for stage, (name, shot) in enumerate([("Ember", "Flare Drive"), ("Pip", "Ripple Dink"), ("Astra", "Moon Lob")]):
            if stage:
                skip(1100)
                expect(star).to_have_text("Ready")
            expect(page.locator("#gy-boss-intro")).to_contain_text(name)
            expect(page.locator("#gy-boss-phase")).to_have_text(f"Boss {stage+1}/3")
            expect(hearts).to_have_attribute("aria-label", f"{3-stage} lives" if stage < 2 else "1 life")
            skip(2100)
            if stage < 2:
                skip(2400)  # Miss one serve each against Ember and Pip.
                expect(hearts.locator(".gy-lost")).to_have_count(1 + stage)
                skip(1100)
                skip(850)
            for point in range(3):
                if point:
                    skip(1100)
                    skip(850)
                expect(page.locator("#gy-boss-points")).to_have_text(f"{point}/3 points")
                # Three different serve speeds. Move up for Pip and stay back for Astra.
                skip([1710, 1550, 1425][stage])
                if stage == 1:
                    page.tap("[data-position=net]")
                page.tap("#gy-right")
                skip(1600)
                expect(page.locator("#gy-flight-label")).to_have_text(shot)
                if stage == 1 and not point:
                    page.keyboard.press("e")
                    page.tap("#gy-hold")
                    expect(page.locator("#gy-paused-note")).to_contain_text("Pip · 3/9 points · 1 life")
                    skip(30000)
                    page.tap("#gy-continue")
                    expect(star).to_have_text("Comet")
                for _ in range(35):
                    skip(70)
                    if page.locator(".gy-perfect").count():
                        break
                assert page.locator(".gy-perfect").count()
                page.tap("#gy-left")
                skip(110)
                if stage == 1 and not point:
                    expect(panel).to_have_attribute("data-special", "comet")
                    expect(star).to_have_text("0/6")
                skip(1700)
            if stage < 2:
                expect(reward).to_be_disabled()

        expect(page.locator("#gy-winner")).to_have_text("Boss Rush cleared!")
        expect(page.locator("#gy-summary")).to_contain_text("9/9 points · 1 life · Eclipse unlocked!")
        expect(page.locator("#gy-coach-sample")).to_have_text("18 returns · 2 misses")
        expect(page.locator("#gy-award")).to_be_hidden()
        page.tap("#gy-replay-best")
        expect(panel).to_have_attribute("data-boss", "fox")
        page.tap("#gy-skip")
        expect(panel).to_have_attribute("data-boss", "owl")
        for w, h in sizes:
            page.set_viewport_size({"width": w, "height": h})
            for button in ("#gy-boss-equip", "#gy-again", "#gy-done"):
                expect(page.locator(button)).to_be_in_viewport(ratio=.99)
        page.tap("#gy-boss-equip")
        page.tap("#gy-again")
        expect(hearts).to_have_attribute("aria-label", "3 lives")
        expect(star).to_have_text("0/6")
        for i in range(3):
            if i:
                skip(1100)
            skip(850 if i else 2100)
            skip(2400)
        expect(page.locator("#gy-winner")).to_have_text("Out of lives!")
        expect(page.locator("#gy-boss-equip")).to_be_hidden()
        page.tap("#gy-reselect")
        expect(page.locator("#gy-boss-rush-best")).to_contain_text("Best 9/9")
        page.tap("#gy-boss-play")
        page.tap("#gy-solo")
        page.tap("#gy-cup-open")
        expect(page.locator("#gy-cup-state")).to_have_text(state)
        page.tap("#gy-boss-open")
        page.tap("#gy-boss-play")
        expect(page.locator("#gy-boss-bar")).to_be_hidden()
        expect(star).to_be_hidden()
        page.tap("#gy-solo")
        page.reload()
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "eclipse")
        page.tap("#gy-rank-open")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        expect(page.locator("#gy-courts [data-boss-name]:enabled")).to_have_count(0)
        expect(page.locator("[data-record=matches]")).to_have_text("0")
        ctx.add_cookies([cookies[0]])
        page.reload()
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "classic")
        expect(reward).to_be_disabled()
        assert not errors
        browser.close()


def test_king_queue_ready_order_streak_and_walkovers(monkeypatch):
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    streams = {i: enter(i, "Pet" + str(i)) for i in range(1, 6)}
    assert gym.king_action(6, "join") == "not_here"
    assert gym.king_action(1, "play") == "kind"
    for i in (1, 1, 2, 3, 4):
        assert gym.king_action(i, "join") is None
    first = gym.snapshot()["king"]
    assert first["line"] == [1, 2, 3, 4]
    assert gym.challenge(4, 5) == "king_busy"
    assert gym.king_action(3, "ready", first["call"]) == "king_stale"
    assert gym.king_action(1, "ready", first["call"]) is None
    assert gym.king_action(1, "ready", first["call"]) is None
    assert gym.match_state() is None
    assert gym.king_action(2, "leave") is None
    assert gym.king_action(1, "ready", first["call"]) == "king_stale"
    assert not gym.snapshot()["king"]["ready"]

    def pair(a, b):
        call = gym.snapshot()["king"]["call"]
        assert gym.king_action(b, "ready", call) is None
        assert gym.king_action(a, "ready", call) is None
        match = gym.match_state()
        assert match["king"] and (match["a"], match["b"]) == (a, b)
        assert gym.king_action(a, "join") == "in_match"
        return match["id"]

    mid = pair(1, 3)
    assert gym.king_action(2, "join") is None
    assert gym.miss(3, mid, 0, shot=1) is None
    assert gym.snapshot()["king"]["line"] == [1, 4, 2]
    assert gym.snapshot()["king"]["streak"] == 1
    mid = pair(1, 4)
    assert gym.miss(4, mid, 0, shot=1) is None
    assert gym.snapshot()["king"]["best"] == {"pet": "Pet1", "wins": 2}
    mid = pair(1, 2)
    assert gym.hit(2, mid, 0, shot=1) is None
    assert gym.miss(1, mid, 1, shot=2) is None
    assert gym.snapshot()["king"]["holder"] == 2
    assert gym.snapshot()["king"]["streak"] == 1
    gym.king_action(5, "join")
    mid = pair(2, 5)
    assert gym.forfeit(5, mid) is None
    assert gym.snapshot()["king"]["streak"] == 1
    assert gym.king_action(2, "leave") is None
    assert gym.snapshot()["king"]["holder"] is None
    assert gym.snapshot()["king"]["streak"] == 0
    assert gym.snapshot()["king"]["best"]["wins"] == 2
    for i, stream in streams.items():
        gym.leave(i, stream)
    assert gym.snapshot()["king"]["best"]["wins"] == 0


def test_king_queue_timeout_tabs_and_direct_matches(monkeypatch):
    now = [30]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    a = enter(1)
    a2 = enter(1)
    for i in (2, 3, 4):
        enter(i)
    gym.challenge(3, 4)
    gym.accept(4, 3)
    assert not gym.match_state()["king"]
    gym.king_action(1, "join")
    gym.king_action(2, "join")
    assert gym.snapshot()["king"]["call"] is None
    gym.leave(1, a)
    gym.forfeit(4, gym.match_state()["id"])
    first = gym.snapshot()["king"]
    assert first["call"] and first["line"] == [1, 2]
    gym.king_action(3, "join")
    gym.king_action(1, "ready", first["call"])
    now[0] += gym.KING_READY_SECONDS
    assert gym.king_action(2, "ready", first["call"]) == "king_stale"
    second = gym.snapshot()["king"]
    assert second["line"] == [1, 3] and second["call"] != first["call"]
    gym._king.expire(first["call"])
    assert gym.snapshot()["king"] == second
    gym.leave(1, a2)
    assert gym.snapshot()["king"]["line"] == [3]
    assert gym.snapshot()["king"]["call"] is None
    gym.set_activity(3, "court")
    assert gym.snapshot()["king"]["line"] == []
    assert gym.king_action(3, "join") == "king_busy"
    assert gym.challenge(2, 4) is None
    assert gym.king_action(4, "join") is None
    assert gym.accept(4, 2) == "no_invite"
    assert gym.challenge(2, 4) == "king_busy"


def test_king_queue_clock_skips_an_absent_challenger(monkeypatch):
    import asyncio
    monkeypatch.setattr(gym, "KING_READY_SECONDS", .05)

    async def wait_for_call():
        events = enter(1)
        for uid in (2, 3, 4, 5):
            enter(uid)
        assert gym.challenge(4, 5) is None
        for uid in (1, 2, 3):
            gym.king_action(uid, "join")
        assert gym.accept(5, 4) == "no_invite"
        gym.king_action(1, "ready", gym.snapshot()["king"]["call"])
        while True:
            event = await events.get()
            if event.get("expired"):
                assert event["king"]["line"] == [1, 3]
                assert not event["king"]["ready"]
                return

    asyncio.run(asyncio.wait_for(wait_for_call(), timeout=2))


def test_king_queue_spectator_plays_next_on_phone(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        watcher, first, second = pages
        for player in (first, second):
            expect(player.locator("#gy-people li")).to_have_count(3)
            player.tap("#gy-challenge")
            player.tap("#gy-king-open")
            player.tap("#gy-king-join")
            expect(player.locator("#gy-king-leave")).to_be_visible()
        first.tap("#gy-king-ready")
        expect(second.locator("#gy-king-list li").first).to_contain_text("Ready")
        expect(watcher.locator("#gy-king-ready")).to_be_hidden()
        second.tap("#gy-king-ready")
        watcher.tap("#gy-king-watch")
        watcher.tap("#gy-king-join")
        expect(watcher.locator("#gy-king-watch")).to_have_text("#1")
        watcher.tap("#gy-king-close")

        # The first challenger misses the serve. The spectator takes the next game.
        expect(first.locator("#gy-king-ready")).to_be_visible(timeout=10000)
        expect(first.locator("#gy-king-holder")).to_have_text("You · 1 win")
        expect(watcher.locator("#gy-king-note")).to_have_text("Play against Clover")
        expect(second.locator("#gy-rematch")).to_be_hidden()
        expect(second.locator("#gy-king-next")).to_have_text("Join queue")
        watcher.set_viewport_size({"width": 568, "height": 320})
        watcher.tap("#gy-king-ready")
        first.tap("#gy-king-ready")
        expect(second.locator("#gy-king-watch")).to_be_visible()
        watcher.wait_for_function("""() => {
            if (!document.querySelector('.gy-perfect')) return false;
            document.querySelector('#gy-hit').click();
            return true;
        }""", timeout=8000)
        expect(watcher.locator("#gy-king-next")).to_be_visible(timeout=10000)
        expect(watcher.locator("#gy-winner")).to_have_text("You won!")
        expect(watcher.locator("#gy-victory")).to_be_visible()
        for player in (first, second):
            expect(player.locator("#gy-victory")).to_be_hidden()
        expect(watcher.locator("#gy-replay-best")).to_be_visible()
        assert watcher.locator("#gy-result").evaluate("el => el.scrollHeight <= el.clientHeight + 1")
        watcher.tap("#gy-king-next")
        expect(watcher.locator("#gy-king-holder")).to_have_text("You · 1 win")
        expect(watcher.locator("#gy-king-record")).to_have_text("Room best · Clover · 1 win")
        watcher.tap("#gy-king-leave")
        expect(watcher.locator("#gy-king-next")).to_have_text("Join queue")
        assert not errors
        browser.close()


def test_coop_invitation_matches_mode_and_respects_queue():
    enter(1)
    partner = enter(2)
    enter(3)
    assert gym.challenge(1, 2, coop="true") == "kind"
    assert gym.challenge(1, 2, coop=True) is None
    events = [partner.get_nowait() for _ in range(partner.qsize())]
    assert events[-1] == {"type": "challenge", "from": 1, "to": 2, "coop": True}
    assert gym.accept(3, 1, coop=True) == "no_invite"
    assert gym.accept(2, 1) == "no_invite"
    assert gym.challenge(1, 2) is None
    assert gym.accept(2, 1, coop=True) == "no_invite"
    assert gym.king_action(2, "join") is None
    assert gym.challenge(1, 2, coop=True) == "king_busy"
    assert gym.accept(2, 1) == "no_invite"
    assert gym.match_state() is None


def test_coop_shared_lives_record_and_return_to_king_queue(monkeypatch):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    streams = {i: enter(i, "Pet" + str(i)) for i in range(1, 5)}
    assert gym.challenge(1, 2, coop=True) is None
    assert gym.accept(2, 1, coop=True) is None
    m = gym.match_state()
    mid = m["id"]
    assert m["coop"] and not m["king"] and m["lives"] == 3
    assert gym.challenge(3, 4) == "court_busy"
    assert gym.king_action(3, "join") is None
    assert gym.king_action(4, "join") is None
    assert gym.snapshot()["king"]["call"] is None
    for rally in range(20):
        assert gym.hit(2 - rally % 2, mid, rally, shot=rally + 1, day="2026-12-18") is None
    snapshot = gym.snapshot()
    assert snapshot["coop_best"] == {"rally": 20, "pair": "Pet1 & Pet2"}
    assert snapshot["best"]["rally"] == 0
    assert gym.miss(3, mid, 20, shot=21) == "not_your_turn"
    assert gym.miss(2, mid, 20, shot=21) is None
    m = gym.match_state()
    assert (m["server"], m["turn"], m["rally"], m["lives"], m["longest"]) == (2, 1, 0, 2, 20)
    assert gym.miss(1, mid, 0, shot=21) == "stale"
    gym._expire_shot(mid, 22)
    m = gym.match_state()
    assert (m["server"], m["turn"], m["lives"]) == (1, 2, 1)
    assert gym.miss(2, mid, 0, shot=23) is None
    assert gym.match_state() is None
    events = [streams[3].get_nowait() for _ in range(streams[3].qsize())]
    end = next(e for e in events if e["type"] == "match_end")
    assert end["reason"] == "rallies" and end["winner"] is None
    assert end["match"]["score"] == {"1": 0, "2": 0}
    assert gym.snapshot()["king"]["call"] and gym.snapshot()["king"]["holder"] is None
    for uid, stream in streams.items():
        gym.leave(uid, stream)
    assert gym.snapshot()["coop_best"] == {"rally": 0, "pair": ""}


def test_coop_reconnect_preserves_lives_and_ties_keep_original_pair():
    import asyncio

    async def play():
        a = enter(1, "Clover")
        enter(2, "Sprig")
        observer = enter(3, "Mingming")
        gym.challenge(1, 2, coop=True)
        gym.accept(2, 1, coop=True)
        mid = gym.match_state()["id"]
        assert gym.hit(2, mid, 0, shot=1) is None
        gym.leave(1, a, reconnect=True)
        assert gym.miss(1, mid, 1, shot=2) == "paused"
        enter(1, "Clover")
        assert gym.match_state()["lives"] == 3
        assert gym.miss(1, mid, 1, shot=2) == "stale"
        assert gym.forfeit(1, mid) is None
        gym.challenge(2, 3, coop=True)
        gym.accept(3, 2, coop=True)
        m = gym.match_state()
        assert m["previous_best"] == 1
        assert gym.hit(3, m["id"], 0, shot=1) is None
        assert gym.snapshot()["coop_best"]["pair"] == "Clover & Sprig"
        gym.leave(3, observer)
        assert gym.match_state() is None
        events = [observer.get_nowait() for _ in range(observer.qsize())]
        assert [e["winner"] for e in events if e["type"] == "match_end"] == [None]

    asyncio.run(play())


def test_coop_live_on_phone_with_spectator_and_rematch(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors, pages = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, spectator = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.evaluate("""() => localStorage.setItem('office.gym.card.v1.' + document.querySelector('#gym').dataset.me,
            JSON.stringify({name:'ace', theme:'Sunset', share:true, stats:true}))""")
        a.tap("#gy-challenge")
        a.tap("#gy-coop-open")
        a.get_by_role("button", name="Invite Clover to co-op").tap()
        expect(b.locator("#gy-invite-text")).to_contain_text("Co-op Rally Challenge")
        expect(b.locator("#gy-invite-card")).to_contain_text("Rookie")  # locked nickname
        expect(b.locator("#gy-invite-card .gy-card-stats b")).to_have_text(["0", "0", "0"])
        expect(spectator.locator("#gy-invite")).to_be_hidden()
        b.tap("#gy-accept")
        expect(spectator.locator("#gy-on-air")).to_have_text("CO-OP")
        spectator.tap("#gy-cheer")
        expect(spectator.locator("#gy-shots")).to_be_hidden()
        for i, player in enumerate((b, a, b, a, b), 1):
            player.wait_for_function("""() => {
                const hit = document.querySelector("#gy-hit");
                if (hit.disabled || !document.querySelector(".gy-perfect")) return false;
                hit.click();
                return true;
            }""", timeout=8000)
            expect(spectator.locator("#gy-sync")).to_have_attribute("aria-valuenow", str(min(4, i)))
        expect(spectator.locator("#gy-sync")).to_have_attribute("data-state", "ready")
        expect(spectator.locator("#gy-coop-target")).to_have_text("Record · 5")
        expect(spectator.locator("#gy-court-panel")).to_have_attribute("data-heat", "gold")
        expect(b.locator("#gy-flight-label")).to_have_text("Team save!")
        for player in pages:
            expect(player.locator("#gy-sync")).to_have_attribute("data-state", "saved")
            expect(player.locator("#gy-coop-lives")).to_have_attribute("aria-label", "3 lives left")
            expect(player.locator("#gy-rally")).to_have_text("5")
        expect(a.locator("#gy-coop-lives")).to_have_attribute("aria-label", "2 lives left")
        expect(b.locator("#gy-coop-lives")).to_have_attribute("aria-label", "1 life left", timeout=8000)
        expect(a.locator("#gy-coop-result")).to_be_visible(timeout=8000)
        for player in pages:
            expect(player.locator("#gy-winner")).to_have_text("New room record!")
            expect(player.locator("#gy-coop-total")).to_have_text("5 returns")
            expect(player.locator("#gy-sync-total")).to_have_text("1 team save")
            expect(player.locator("#gy-summary")).to_contain_text("1 cheer")
            expect(player.locator("#gy-award")).to_be_hidden()
            expect(player.locator("#gy-replay-last")).to_be_hidden()
        expect(spectator.locator("#gy-rematch")).to_be_hidden()
        a.set_viewport_size({"width": 568, "height": 320})
        assert a.locator("#gy-result").evaluate("el => el.scrollHeight <= el.clientHeight + 1")
        a.tap("#gy-replay-best")
        expect(a.locator("#gy-playback")).to_be_visible()
        # The save and prior contact share a count but are distinct replay flights.
        expect(a.locator("#gy-replay-progress")).to_have_attribute("max", "7")
        expect(a.locator("#gy-flight-label")).to_have_text("Team save!", timeout=10000)
        expect(a.locator("#gy-replay-grade")).to_have_text("Save")
        a.tap("#gy-replay-prev")
        expect(a.locator("#gy-replay-count")).to_have_text("Shot 6 of 7")
        expect(a.locator("#gy-rally")).to_have_text("5")
        a.tap("#gy-replay-next")
        expect(a.locator("#gy-replay-grade")).to_have_text("Save")
        expect(a.locator("#gy-replay-next")).to_be_disabled()
        a.tap("#gy-skip")
        a.tap("#gy-rematch")
        expect(b.locator("#gy-accept")).to_have_text("Team up")
        b.tap("#gy-accept")
        expect(a.locator("#gy-coop-target")).to_have_text("Beat 5")
        expect(b.locator("#gy-coop-lives .spent")).to_have_count(0)
        expect(b.locator("#gy-sync")).to_have_attribute("aria-valuenow", "0")
        a.tap("#gy-forfeit")
        expect(b.locator("#gy-winner")).to_have_text("Team rally ended")
        b.tap("#gy-done")
        b.tap("#gy-coop-open")
        expect(b.locator("#gy-coop-pair")).to_have_text("Mingming & Clover")
        b.tap("#gy-coop-close")
        b.get_by_role("button", name="Challenge Mingming").tap()
        expect(a.locator("#gy-accept")).to_have_text("Play")
        a.tap("#gy-accept")
        expect(a.locator("#gy-on-air")).to_have_text("LIVE")
        expect(a.locator("#gy-coop-bar")).to_be_hidden()
        expect(a.locator("#gy-sync")).to_be_hidden()
        expect(a.locator(".gy-score")).to_be_visible()
        assert not errors
        browser.close()


def test_team_sync_charges_only_on_consecutive_perfect_returns(monkeypatch):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    enter(1)
    enter(2)
    enter(3)
    gym.challenge(1, 2, coop=True)
    gym.accept(2, 1, coop=True)
    mid = gym.match_state()["id"]

    def send(quality, charge):
        m = gym.match_state()
        assert gym.hit(m["turn"], mid, m["rally"], shot=m["shot"], lane=-1, spin="top",
                       fast=quality == "perfect", quality=quality) is None
        assert gym.snapshot()["match"]["sync"] == charge

    send("perfect", 1)
    send("perfect", 2)
    send("great", 0)
    send("perfect", 1)
    assert gym.miss(2, mid, 4, shot=5) is None
    assert gym.match_state()["sync"] == 0
    for charge in (1, 2, 3, 4):
        send("perfect", charge)
    send("good", 4)
    send("perfect", 4)
    armed = gym.match_state()
    assert armed["lives"] == 2 and not armed["team_save"]
    assert gym.miss(3, mid, 6, shot=armed["shot"]) == "not_your_turn"
    assert gym.miss(armed["turn"], mid, 6, shot=armed["shot"] - 1) == "stale"
    assert gym.match_state()["sync"] == 4

    assert gym.miss(armed["turn"], mid, 6, shot=armed["shot"]) is None
    saved = gym.match_state()
    assert saved["team_save"] and saved["team_saves"] == 1 and saved["sync"] == 0
    assert saved["turn"] != armed["turn"] and saved["shot"] == armed["shot"] + 1
    assert (saved["origin"], saved["lane"], saved["target"]) == (1, 0, "high")
    assert saved["quality"] == "save" and saved["spin"] == "flat" and not saved["special"]
    for key in ("lives", "rally", "longest", "stats", "energy", "perfect", "score", "server"):
        assert saved[key] == armed[key]
    assert gym.snapshot()["coop_best"]["rally"] == 6
    gym._expire_shot(mid, armed["shot"])
    assert gym.match_state()["shot"] == saved["shot"]
    for charge in (1, 2, 3, 4):
        send("perfect", charge)
        assert not gym.match_state()["team_save"]
    gym._expire_shot(mid, gym.match_state()["shot"])
    assert gym.match_state()["team_saves"] == 2
    gym._expire_shot(mid, gym.match_state()["shot"])
    m = gym.match_state()
    assert (m["lives"], m["sync"], m["team_save"], m["team_saves"]) == (1, 0, False, 2)
    assert gym.snapshot()["coop_best"]["rally"] == 10


def test_team_sync_preserves_armed_shield_on_reconnect_and_stays_in_coop(monkeypatch):
    import asyncio
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)

    async def play():
        enter(1)
        stream = enter(2)
        for coop in (True, False):
            gym.challenge(1, 2, coop=coop)
            gym.accept(2, 1, coop=coop)
            mid = gym.match_state()["id"]
            for i in range(4):
                assert gym.hit(2 - i % 2, mid, i, shot=i + 1, fast=True) is None
            if coop:
                gym.leave(2, stream, reconnect=True)
                assert gym.miss(2, mid, 4, shot=5) == "paused"
                enter(2)
                assert gym.snapshot()["match"]["sync"] == 4
                assert gym.miss(2, mid, 4, shot=5) == "stale"
                assert gym.miss(2, mid, 4, shot=6) is None
                assert gym.match_state()["team_saves"] == 1
            else:
                assert "sync" not in gym.match_state()
                assert gym.miss(2, mid, 4, shot=5) is None
                assert gym.match_state()["score"] == {"1": 1, "2": 0}
            gym.forfeit(1, mid)
        gym.challenge(1, 2, coop=True)
        gym.accept(2, 1, coop=True)
        m = gym.match_state()
        assert m["sync"] == m["team_saves"] == 0 and not m["team_save"]

    asyncio.run(play())


def test_coop_rush_scoring_and_completed_pair_records(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    a, b, watcher = enter(1), enter(2), enter(3)
    assert gym.challenge(1, 2, rush=True) == "kind"
    assert gym.challenge(1, 2, coop=True, rush="true") == "kind"
    assert gym.challenge(1, 2, coop=True, rush=True) is None
    assert gym.accept(2, 1, coop=True) == "no_invite"
    assert gym.accept(2, 1, coop=True, rush=1) == "no_invite"
    assert gym.accept(2, 1, coop=True, rush=True) is None
    initial = gym.match_state()
    mid = initial["id"]
    assert initial["rush"]["remaining"] == 60000 and initial["rush"]["wait"] == 1800
    assert "sync" not in initial and "lives" not in initial
    assert gym.hit(2, mid, 0, shot=1) == "too_fast"
    now[0] += gym.READY_SECONDS
    start = now[0]

    for i, points in enumerate([100, 300, 600, 1000, 2000, 2500]):
        now[0] += 1
        m = gym.match_state()
        uid, r = m["turn"], m["rush"]
        assert r["gold"] == (i == 4)
        assert r["multiplier"] == min(5, i + 1)
        assert gym.hit(3, mid, i, shot=i + 1) == "not_your_turn"
        assert gym.hit(uid, mid, i, shot=i, lane=r["lane"]) == "stale"
        assert gym.hit(uid, mid, i, shot=i + 1, lane=r["lane"], fast=True) is None
        updated = gym.match_state()["rush"]
        assert updated["score"] == points and updated["earned"] == r["value"]
        assert updated["lane"] != r["lane"] and updated["attempts"] == i + 1
    assert initial["rush"]["hits"] == {"1": 0, "2": 0}
    assert updated["hits"] == {"1": 3, "2": 3}
    now[0] += 1
    assert gym.hit(2, mid, 6, shot=7, lane=0 if updated["lane"] else 1) is None
    assert gym.match_state()["rush"]["multiplier"] == 1
    now[0] += 1
    assert gym.miss(1, mid, 7, shot=8) is None
    m = gym.match_state()
    assert m["rally"] == 0 and m["rush"]["attempts"] == 8
    assert m["rush"]["remaining"] == 52000 and m["rush"]["best"] == 6
    assert not gym.snapshot()["coop_best"]["rally"] and not gym.snapshot()["best"]["rally"]
    now[0] = start + 60
    assert gym.hit(m["turn"], mid, 0, shot=9, lane=m["rush"]["lane"]) == "no_match"
    gym._finish_rush(mid, 9)
    ends = [e for e in (watcher.get_nowait() for _ in range(watcher.qsize())) if e["type"] == "match_end"]
    assert len(ends) == 1 and ends[0]["winner"] is None and ends[0]["reason"] == "time"
    assert ends[0]["match"]["rush"]["score"] == 2500

    def start_rush(first, second, previous):
        assert gym.challenge(first, second, coop=True, rush=True) is None
        assert gym.accept(second, first, coop=True, rush=True) is None
        m = gym.match_state()
        assert m["previous_best"] == previous and m["rush"]["score"] == 0
        now[0] += 4
        assert gym.hit(second, m["id"], 0, shot=1, lane=m["rush"]["lane"]) is None
        gym.forfeit(first, m["id"])

    start_rush(2, 1, 2500)
    start_rush(1, 3, 0)
    start_rush(3, 1, 0)
    gym.leave(1, a)
    gym.leave(2, b)
    gym.leave(3, watcher)
    enter(1)
    enter(2)
    start_rush(1, 2, 0)


def test_coop_rush_clock_freezes_across_two_disconnects(monkeypatch):
    import asyncio
    now = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])

    async def play():
        a, b = enter(1), enter(2)
        gym.challenge(1, 2, coop=True, rush=True)
        gym.accept(2, 1, coop=True, rush=True)
        mid = gym.match_state()["id"]
        now[0] += gym.READY_SECONDS + 1
        gym.hit(2, mid, 0, shot=1, lane=gym.match_state()["rush"]["lane"])
        now[0] += 3
        gym.leave(2, b, reconnect=True)
        paused = gym.match_state()["rush"]
        assert paused["remaining"] == 56000 and paused["score"] == 100
        now[0] += 1
        gym.leave(1, a, reconnect=True)
        enter(2)
        assert gym.match_state()["rush"] == paused
        now[0] += 1
        enter(1)
        gym._finish_rush(mid, 2)
        m = gym.match_state()
        assert m["rush"] == dict(paused, wait=1800) and m["shot"] == 3
        assert gym.miss(1, mid, 1, shot=2) == "stale"
        now[0] += gym.READY_SECONDS + 2
        assert gym.match_state()["rush"]["remaining"] == 54000
        gym.forfeit(2, mid)

    asyncio.run(play())


def test_coop_rush_on_phone_with_spectator_and_rematch(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    monkeypatch.setattr(gym, "RUSH_SECONDS", 12)
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors, pages = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, spectator = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.tap("#gy-challenge")
        a.tap("#gy-team-rush-open")
        expect(a.locator("#gy-team-rush-guide")).to_be_visible()
        expect(a.locator("#gy-coop-board")).to_be_hidden()
        a.get_by_role("button", name="Invite Clover to co-op").tap()
        expect(b.locator("#gy-invite-text")).to_contain_text("Co-op Target Rush")
        b.tap("#gy-accept")
        expect(spectator.locator("#gy-on-air")).to_have_text("RUSH")
        expect(spectator.locator("#gy-shots")).to_be_hidden()
        expect(b.locator("#gy-rush-time")).to_have_text("0:12")
        expect(b.locator("#gy-sync")).to_be_hidden()
        expect(b.locator("#gy-coop-bar")).to_be_hidden()
        for index, player in enumerate((b, a, b, a, b)):
            player.wait_for_function("""() => {
                if (document.querySelector('#gy-hit').disabled || !document.querySelector('.gy-perfect')) return false;
                const lane = document.querySelector('#gy-target').dataset.lane;
                document.querySelector('[data-shot="' + lane + '"]').click();
                return true;
            }""", timeout=7000)
            if index == 3:
                expect(b.locator("#gy-court-panel")).to_have_attribute("data-rush", "gold")
                expect(b.locator("#gy-target")).to_have_attribute("data-value", "+1000")
                expect(b.locator("#gy-rush-boost")).to_have_text("×5")
        for p in pages:
            expect(p.locator("#gy-rush-score")).to_have_text("2000 pts")
        expect(a.locator("#gy-rush-boost")).to_have_text("×1", timeout=5000)
        expect(spectator.locator("#gy-coop-result")).to_be_visible(timeout=12000)
        for p in pages:
            expect(p.locator("#gy-winner")).to_have_text("New team best!")
            expect(p.locator("#gy-coop-total")).to_have_text("2000 pts")
            expect(p.locator("#gy-coop-caption")).to_contain_text("Best streak 5")
            expect(p.locator("#gy-rush-bar")).to_be_hidden()
            expect(p.locator("#gy-target")).to_be_hidden()
            expect(p.locator("#gy-award")).to_be_hidden()
        b.tap("#gy-rematch")
        expect(a.locator("#gy-invite-text")).to_contain_text("Co-op Target Rush")
        a.tap("#gy-accept")
        expect(spectator.locator("#gy-high")).to_contain_text("2000 pts")
        expect(a.locator("#gy-rush-score")).to_have_text("0 pts")
        a.tap("#gy-forfeit")
        expect(b.locator("#gy-winner")).to_have_text("Rush ended")
        b.tap("#gy-done")
        b.tap("#gy-coop-open")
        expect(b.locator("#gy-team-rush-guide")).to_be_hidden()
        expect(b.locator("#gy-coop-record")).to_have_text("0 returns")
        assert not errors
        browser.close()


def test_coop_boss_invitation_and_server_turns(monkeypatch):
    now = [20.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(1)
    enter(2)
    spectator = enter(3)
    assert gym.challenge(1, 2, boss=True) == "kind"
    assert gym.challenge(1, 2, coop=True, boss=True, rush=True) == "kind"
    assert gym.challenge(1, 2, coop=True, boss=1) == "kind"
    assert gym.challenge(1, 2, coop=True, boss=True) is None
    assert gym.accept(2, 1, coop=True) == "no_invite"
    assert gym.accept(2, 1, coop=True, rush=True) == "no_invite"
    assert gym.accept(2, 1, coop=True, boss=True) is None
    first = gym.match_state()
    mid = first["id"]
    assert first["turn"] == 2 and first["lives"] == 3 and first["boss"]["hp"] == 18
    assert gym.hit(2, mid, 0, shot=1) == "too_fast"
    attacks = set()
    for i in range(9):
        m = gym.match_state()
        uid = m["turn"]
        assert uid == 2 - i % 2
        assert m["boss"]["phase"] == 1 + i // 3
        now[0] += 4
        assert gym.hit(3, mid, i, shot=m["shot"]) == "not_your_turn"
        assert gym.hit(uid, mid, i, shot=m["shot"], lane=-1, fast=True, net=i == 2) is None
        out = gym.match_state()
        assert out["turn"] is None and out["origin"] == m["lane"]
        assert out["boss"]["hp"] == 16 - 2 * i
        assert gym.miss(uid, mid, i+1, shot=out["shot"]) == "not_your_turn"
        assert gym.hit(3-uid, mid, i+1, shot=out["shot"]) == "not_your_turn"
        gym._boss_reply(mid, m["shot"])
        assert gym.match_state() == out
        now[0] += 1
        gym._boss_reply(mid, out["shot"])
        gym._boss_reply(mid, out["shot"])
        if i < 8:
            response = gym.match_state()
            attacks.add(response["boss"]["attack"])
            assert response["shot"] == out["shot"] + 1
            assert response["origin"] == -1
            assert response["rally"] == i + 1
    assert {"Flare Drive", "Spark Drop", "Sun Lob", "Solar Curve"} <= attacks
    assert gym.match_state() is None
    assert first["boss"]["damage"] == {"1": 0, "2": 0}
    ends = [e for e in (spectator.get_nowait() for _ in range(spectator.qsize())) if e["type"] == "match_end"]
    assert len(ends) == 1 and ends[0]["reason"] == "defeated" and ends[0]["winner"] is None
    assert ends[0]["match"]["boss"]["damage"] == {"1": 8, "2": 10}
    assert not gym.snapshot()["coop_best"]["rally"] and not gym.snapshot()["best"]["rally"]


def test_coop_boss_corner_setup_smash_and_star_damage(monkeypatch):
    now = [10.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(1)
    enter(2)
    gym.challenge(1, 2, coop=True, boss=True)
    gym.accept(2, 1, coop=True, boss=True)

    def hit(lane, hp, powered=False):
        now[0] += 4
        m = gym.match_state()
        assert gym.hit(m["turn"], m["id"], m["rally"], shot=m["shot"], lane=lane,
                       fast=True, powered=powered) is None
        out = gym.match_state()
        assert out["boss"]["hp"] == hp
        gym._boss_reply(m["id"], out["shot"])
        return gym.match_state()

    hit(-1, 16)
    setup = hit(1, 14)
    assert setup["boss"]["attack"] == "Smash chance" and setup["target"] == "high"
    after = hit(-1, 11)
    assert after["stats"]["2"]["smash"] == 1 and after["target"] != "high"
    hit(0, 9)
    hit(0, 7)
    ready = hit(0, 5)
    assert ready["energy"]["2"] == 6
    fired = hit(0, 2, powered=True)
    assert fired["energy"]["2"] == 0 and fired["boss"]["damage"]["2"] == 10


def test_coop_boss_reconnect_during_return_and_three_misses(monkeypatch):
    import asyncio
    now = [100.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])

    async def play():
        enter(1)
        stream = enter(2)
        observer = enter(3)
        gym.challenge(1, 2, coop=True, boss=True)
        gym.accept(2, 1, coop=True, boss=True)
        mid = gym.match_state()["id"]
        now[0] += 4
        assert gym.hit(2, mid, 0, shot=1) is None
        gym.leave(2, stream, reconnect=True)
        gym._boss_reply(mid, 2)
        assert gym.match_state()["away"] == [2]
        enter(2)
        gym._boss_reply(mid, 2)
        assert gym.match_state()["shot"] == 3
        gym._boss_reply(mid, 3)
        assert gym.match_state()["boss"]["hp"] == 17
        assert gym.match_state()["turn"] == 1
        now[0] += 2
        assert gym.hit(1, mid, 1, shot=4, quality="weak") is None
        gym._boss_reply(mid, 5)
        assert gym.match_state()["boss"]["attack"] == "Meteor Smash"
        for i in range(3):
            now[0] += 5
            m = gym.match_state()
            assert m["lives"] == 3-i and m["turn"] == 2-i%2 and m["boss"]["hp"] == 16
            gym._expire_shot(mid, m["shot"])
        assert gym.match_state() is None
        events = [observer.get_nowait() for _ in range(observer.qsize())]
        assert events[-1]["reason"] == "out_of_lives" and events[-1]["winner"] is None

    asyncio.run(play())


def test_coop_boss_live_on_phone_with_spectator_and_rematch(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors, pages = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.tap("#gy-challenge")
        a.tap("#gy-team-boss-open")
        expect(a.locator("#gy-team-boss-guide")).to_be_visible()
        expect(a.locator("#gy-team-rush-guide")).to_be_hidden()
        a.get_by_role("button", name="Invite Clover to co-op").tap()
        expect(b.locator("#gy-invite-text")).to_contain_text("Co-op Boss Battle")
        b.tap("#gy-accept")
        expect(watcher.locator("#gy-boss-name")).to_have_text("Ember")
        expect(watcher.locator("#gy-player-partner")).to_be_visible()
        expect(watcher.locator("#gy-player-wing")).to_be_hidden()
        expect(watcher.locator("#gy-shots")).to_be_hidden()
        expect(a.locator("#gy-hit")).to_be_disabled()
        expect(a.locator("#gy-sync")).to_be_hidden()
        for i in range(9):
            player = a if i % 2 else b
            expect(player.locator("#gy-on-air")).to_have_text("Your shot")
            expect(player.locator("#gy-boss-phase")).to_have_text(f"Phase {1 + i // 3}")
            player.wait_for_function("""() => {
                const hit = document.querySelector("#gy-hit");
                if (hit.disabled || !document.querySelector(".gy-perfect")) return false;
                hit.click();
                return true;
            }""", timeout=6000)
            expect(watcher.locator("#gy-boss-points")).to_have_text(f"{16 - 2*i} / 18 HP")
        for page in pages:
            expect(page.locator("#gy-winner")).to_have_text("Ember defeated!")
            expect(page.locator("#gy-coop-total")).to_have_text("9 returns")
            expect(page.locator("#gy-coop-contributions")).to_contain_text("· 10")
            expect(page.locator("#gy-summary")).to_contain_text("3 lives left")
            expect(page.locator("#gy-award")).to_be_hidden()
        a.tap("#gy-replay-best")
        expect(a.locator("#gy-replay-progress")).to_have_attribute("max", "18")
        a.tap("#gy-skip")
        a.tap("#gy-rematch")
        expect(b.locator("#gy-invite-text")).to_contain_text("Co-op Boss Battle")
        b.tap("#gy-accept")
        expect(a.locator("#gy-boss-points")).to_have_text("18 / 18 HP")
        expect(watcher.locator("#gy-boss-lives")).to_have_attribute("aria-label", "3 lives left")
        b.tap("#gy-forfeit")
        expect(a.locator("#gy-winner")).to_have_text("Battle ended")
        a.tap("#gy-done")
        a.tap("#gy-coop-open")
        expect(a.locator("#gy-team-boss-guide")).to_be_hidden()
        a.get_by_role("button", name="Invite Clover to co-op").tap()
        b.tap("#gy-accept")
        expect(a.locator("#gy-coop-bar")).to_be_visible()
        expect(a.locator("#gy-boss-bar")).to_be_hidden()
        expect(a.locator("#gy-player-partner")).to_be_hidden()
        expect(a.locator("#gy-player-top")).to_have_attribute("data-art", "rabbit")
        assert not errors
        browser.close()


def test_coop_boss_rush_invite_stages_attacks_and_shared_lives(monkeypatch):
    now = [10.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(1)
    enter(2)
    watcher = enter(3)
    assert gym.challenge(1, 2, boss_rush=True) == "kind"
    assert gym.challenge(1, 2, coop=True, boss_rush=1) == "kind"
    assert gym.challenge(1, 2, coop=True, boss_rush=True, boss=True) == "kind"
    assert gym.challenge(1, 2, coop=True, boss_rush=True, rush=True) == "kind"
    assert gym.challenge(1, 2, coop=True, boss_rush=True) is None
    assert gym.accept(2, 1, coop=True, boss=True) == "no_invite"
    assert gym.accept(2, 1, coop=True, rush=True) == "no_invite"
    assert gym.accept(2, 1, coop=True, boss_rush=True) is None
    mid = gym.match_state()["id"]
    assert gym.BOSS_RUSH_HP == (10, 12, 14)
    for stage, maximum in enumerate(gym.BOSS_RUSH_HP, 1):
        start = gym.match_state()
        assert start["boss"]["stage"] == stage and start["boss"]["hp"] == maximum
        assert start["rally"] == 0 and start["style"] == "serve"
        assert start["lives"] == 4 - stage
        if stage < 3:
            now[0] += 5
            assert gym.miss(start["turn"], mid, 0, shot=start["shot"]) is None
        attacks = set()
        while (m := gym.match_state()) and m["boss"]["stage"] == stage:
            now[0] += 4
            attacks.add(m["boss"]["attack"])
            assert gym.hit(m["turn"], mid, m["rally"], shot=m["shot"], fast=True,
                           net=stage == 2 and m["rally"] == 1) is None
            out = gym.match_state()
            now[0] += 1
            gym._boss_reply(mid, out["shot"])
            gym._boss_reply(mid, out["shot"])
            if out["boss"]["hp"] == 0 and stage < 3:
                after = gym.match_state()
                assert after["turn"] != m["turn"] and after["shot"] == out["shot"] + 1
                assert after["lives"] == out["lives"] and after["energy"] == out["energy"]
                assert after["boss"]["damage"] == out["boss"]["damage"]
        assert {1: {"Flare Drive"}, 2: {"Ripple Dink", "Skipping Stone", "Tide Lob"},
                3: {"Moon Lob", "Orbit Drive"}}[stage] <= attacks
    assert gym.match_state() is None
    ends = [ev for ev in (watcher.get_nowait() for _ in range(watcher.qsize())) if ev["type"] == "match_end"]
    assert len(ends) == 1 and ends[0]["reason"] == "defeated" and ends[0]["winner"] is None
    done = ends[0]["match"]
    assert done["lives"] == 1 and done["boss"]["stage"] == 3
    assert sum(done["boss"]["damage"].values()) == 36
    assert not gym.snapshot()["coop_best"]["rally"] and not gym.snapshot()["best"]["rally"]


def test_coop_boss_rush_reconnect_at_checkpoint_and_restart(monkeypatch):
    import asyncio
    now = [20.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    monkeypatch.setattr(gym, "BOSS_RUSH_HP", (2, 4, 6))

    async def play():
        enter(1)
        stream = enter(2)
        watcher = enter(3)
        gym.challenge(1, 2, coop=True, boss_rush=True)
        gym.accept(2, 1, coop=True, boss_rush=True)
        mid = gym.match_state()["id"]
        now[0] += 4
        assert gym.hit(2, mid, 0, shot=1, fast=True) is None
        gym.leave(2, stream, reconnect=True)
        gym._boss_reply(mid, 2)
        assert gym.match_state()["boss"]["stage"] == 1
        enter(2)
        gym._boss_reply(mid, 2)
        gym._boss_reply(mid, 3)
        m = gym.match_state()
        assert m["boss"]["stage"] == 2 and m["boss"]["damage"]["2"] == 2
        assert m["turn"] == 1 and m["lives"] == 3
        for i in range(3):
            now[0] += 4
            gym._expire_shot(mid, m["shot"] + i)
        assert gym.match_state() is None
        events = [watcher.get_nowait() for _ in range(watcher.qsize())]
        assert events[-1]["reason"] == "out_of_lives"
        gym.challenge(2, 1, coop=True, boss_rush=True)
        gym.accept(1, 2, coop=True, boss_rush=True)
        m = gym.match_state()
        assert m["boss"]["stage"] == 1 and m["lives"] == 3
        assert sum(m["boss"]["damage"].values()) == 0
        gym.forfeit(2, m["id"])

    asyncio.run(play())


def test_coop_boss_rush_live_reward_replay_and_rematch(gym_server, monkeypatch):
    # Short fights keep the browser run fast and make Pip the longest rally.
    monkeypatch.setattr(gym, "BOSS_RUSH_HP", (4, 6, 4))
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors, pages = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        court = "#gy-courts [data-court=trinity]"
        for page in pages:
            expect(page.locator(court)).to_be_disabled()
        b.evaluate("""() => {
            const save = Storage.prototype.setItem;
            Storage.prototype.setItem = function(k,v) {
                if (k.startsWith("office.gym.progress.")) throw Error("blocked");
                return save.call(this,k,v);
            };
        }""")
        a.tap("#gy-challenge")
        a.tap("#gy-team-series-open")
        expect(a.locator("#gy-team-series-guide")).to_be_visible()
        a.get_by_role("button", name="Invite Clover to co-op").tap()
        expect(b.locator("#gy-invite-text")).to_contain_text("Co-op Boss Rush")
        b.tap("#gy-accept")
        for i, name in enumerate(("Ember", "Ember", "Pip", "Pip", "Pip", "Astra", "Astra")):
            player = a if i % 2 else b
            expect(watcher.locator("#gy-boss-name")).to_have_text(name)
            expect(player.locator(court)).to_be_disabled()
            player.wait_for_function("""() => {
                const hit = document.querySelector("#gy-hit");
                if (hit.disabled || !document.querySelector(".gy-perfect")) return false;
                hit.click();
                return true;
            }""", timeout=8000)
        for page in pages:
            expect(page.locator("#gy-winner")).to_have_text("Boss Rush cleared!")
            expect(page.locator("#gy-summary")).to_contain_text("3 lives left")
            expect(page.locator("#gy-courts [data-boss-rush]")).to_be_disabled()
            expect(page.locator("#gy-award")).to_be_hidden()
        expect(watcher.locator(court)).to_be_disabled()
        expect(watcher.locator("#gy-boss-equip")).to_be_hidden()
        expect(b.locator("#gy-summary")).to_contain_text("Tab only")
        for page in (a, b):
            expect(page.locator(court)).to_be_enabled()
            expect(page.locator("#gy-boss-equip")).to_be_visible()
        a.tap("#gy-replay-best")
        expect(a.locator("#gy-court-panel")).to_have_attribute("data-boss", "frog")
        a.tap("#gy-skip")
        expect(a.locator("#gy-court-panel")).to_have_attribute("data-boss", "owl")
        a.tap("#gy-boss-equip")
        expect(a.locator("#gy-court")).to_have_attribute("data-court", "trinity")
        b.tap("#gy-rematch")
        expect(a.locator("#gy-invite-text")).to_contain_text("Co-op Boss Rush")
        a.tap("#gy-accept")
        expect(watcher.locator("#gy-boss-name")).to_have_text("Ember")
        expect(watcher.locator("#gy-boss-lives")).to_have_attribute("aria-label", "3 lives left")
        a.tap("#gy-forfeit")
        expect(b.locator("#gy-winner")).to_have_text("Battle ended")
        expect(b.locator("#gy-boss-equip")).to_be_hidden()
        a.reload()
        b.reload()
        expect(a.locator("#gy-court")).to_have_attribute("data-court", "trinity")
        expect(b.locator(court)).to_be_disabled()
        assert not errors
        browser.close()


def test_daily_boss_rotation_and_next_office_day(monkeypatch):
    import datetime
    today = datetime.date(2026, 12, 18)
    board = gym.daily_boss
    enter(1)
    pairs = set()
    for i in range(12):
        day = today + datetime.timedelta(days=i)
        spec = board.challenge(day)
        assert spec == gym.DailyBoss().challenge(day)
        assert spec["day"] == day.isoformat()
        assert sorted(spec["targets"]) == sorted(spec["lanes"]) == [-1] * 4 + [1] * 4
        pairs.add((spec["boss"], spec["rule"]))
        times = spec["times"]
        assert len(times) == 8 and min(times) >= 900
        if spec["rule"] == "accelerate":
            assert times[-1] == times[0] - 420
        if spec["rule"] == "cross":
            assert spec["targets"] == [-x for x in spec["lanes"]]
        if spec["rule"] == "turbo":
            assert times == [{"fox": 1090, "frog": 1290, "owl": 1490}[spec["boss"]]] * 8
    assert len(pairs) == 12
    issued = board.start(1, day, spec["day"])
    tomorrow = day + datetime.timedelta(days=1)
    monkeypatch.setattr(gym, "_now", lambda: 10**9)
    assert board.start(1, tomorrow, issued["day"]) is None
    assert board.finish(1, tomorrow, issued["token"], [None] * 8) is None
    assert board.board(1, tomorrow)["leaders"] == []


def test_daily_boss_validates_run_and_derives_score(monkeypatch):
    import datetime
    day = datetime.date(2026, 12, 18)
    now = [1.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    board = gym.daily_boss
    assert board.start(1, day, day.isoformat()) is None
    enter(1, "Player")
    enter(2)
    first = board.start(1, day, day.isoformat())
    run = board.start(1, day, day.isoformat())
    token = run["token"]
    shots = [dict(lane=target, offset=88) for target in run["targets"]]
    assert board.finish(1, day, token, shots) is None
    now[0] += 30
    assert board.finish(2, day, token, shots) is None
    assert board.finish(1, day, first["token"], shots) is None
    for bad in (shots[:-1], shots * 2, 24, {}, [True] * 8,
                [dict(lane=True, offset=0)] * 8, [dict(lane=2, offset=0)] * 8,
                [dict(lane=0, offset=False)] * 8, [dict(lane=0, offset=-1)] * 8,
                [dict(lane=0, offset=301)] * 8):
        assert board.finish(1, day, token, bad) is None
    assert board.board(1, day)["mine"] is None
    shots[:3] = [None, dict(lane=0, offset=89), dict(lane=0, offset=0)]
    assert board.finish(1, day, token, shots)["score"] == 18
    assert board.finish(1, day, token, shots) is None
    assert board.board(2, day)["leaders"] == [dict(pet="Player", score=18, rank=1, me=False)]
    assert gym.match_state() is None


def test_daily_boss_best_ties_and_private_rank(monkeypatch):
    import datetime
    day = datetime.date(2026, 12, 19)
    now = [0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    board = gym.daily_boss

    def play(uid, count):
        run = board.start(uid, day, day.isoformat())
        now[0] += 20
        shots = [dict(lane=target, offset=0) if i < count else None
                 for i, target in enumerate(run["targets"])]
        return board.finish(uid, day, run["token"], shots)

    for uid, count in enumerate((1, 8, 6, 8, 5, 4), 1):
        enter(uid, f"Pet {uid}")
        play(uid, count)
    data = board.board(1, day)
    assert [row["rank"] for row in data["leaders"]] == [1, 1, 3, 4, 5]
    assert data["mine"] == dict(pet="Pet 1", rank=6, score=3, me=True)
    assert play(1, 7)["mine"]["rank"] == 3
    assert play(1, 0)["mine"]["score"] == 21
    assert len(board.scores) == 6
    assert not board.board(1, day + datetime.timedelta(days=1))["leaders"]


def test_daily_boss_routes_use_session_and_office_day(app_mod, monkeypatch):
    from tests.conftest import _auth_client
    import storage as st
    import tzutil as tz
    now = [0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    viewer = _auth_client(app_mod, "viewer")
    other = _auth_client(app_mod, "encoder")
    conn = st.connect(app_mod.DB)
    uid = st.get_admin_user(conn, "viewer@test.local")["id"]
    conn.close()
    url = "/office/gym/daily-boss"
    response = viewer.get(url)
    assert response.headers["Cache-Control"] == "no-store"
    spec = response.json()
    assert spec["day"] == tz.today_local().isoformat()
    assert "token" not in spec
    start = dict(action="start", day=spec["day"])
    assert viewer.post(url, json=start).status_code == 409
    enter(uid, "Clover")
    run = viewer.post(url, json=start).json()
    now[0] += 30
    finish = dict(action="finish", token=run["token"], shots=[None] * 8, score=24, pet="Fake")
    assert other.post(url, json=finish).status_code == 409
    assert viewer.post(url, json=finish).json()["score"] == 0
    assert viewer.post(url, json=finish).status_code == 409
    assert other.get(url).json()["leaders"] == [dict(pet="Clover", score=0, rank=1, me=False)]


def test_daily_boss_live_phone_medal_leaderboard_and_rollover(gym_server, monkeypatch):
    from datetime import datetime
    from playwright.sync_api import sync_playwright, expect
    import tzutil as tz
    now = [datetime(2026, 12, 18, 9)]
    monkeypatch.setattr(tz, "now_local", lambda: now[0])
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors, pages = [], []
        for cookie in cookies[:2]:
            ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b = pages
        expect(a.locator("#gy-people li")).to_have_count(2)
        a.tap("#gy-daily-open")
        a.tap("#gy-dboss-open")
        expect(a.locator("#gy-dboss-name")).to_have_text("Ember")
        expect(a.locator("#gy-dboss-rule")).to_contain_text("Turbo")
        a.tap("#gy-dboss-play")
        expect(a.locator("#gy-court-panel")).to_have_attribute("data-boss", "fox")
        a.tap("#gy-hold")
        expect(a.locator("#gy-paused-note")).to_contain_text("0/24")
        a.tap("#gy-continue")
        for i in range(8):
            expect(a.locator("#gy-ball-count")).to_have_text(f"Ball {i+1}/8")
            a.wait_for_function("""() => {
                const target = document.querySelector("#gy-target");
                const button = document.querySelector(target.dataset.lane === "-1" ? "#gy-left" : "#gy-right");
                if (button.disabled || !document.querySelector(".gy-perfect")) return false;
                button.click();
                return true;
            }""", timeout=6500)
        expect(a.locator("#gy-summary")).to_contain_text("Rank #1", timeout=8000)
        expect(a.locator("#gy-winner")).to_have_text("Gold")
        expect(a.locator("#gy-dboss-detail")).to_contain_text("on target")
        assert a.locator("#gy-progress .gy-bullseye").count() >= 4
        expect(a.locator("#gy-signature-medal")).to_have_attribute("data-rank", "3")
        expect(a.locator("#gy-award")).to_be_hidden()
        expect(a.locator("#gy-daily-score")).to_have_text("0/3")
        a.tap("#gy-again")
        expect(a.locator("#gy-dboss-best")).to_contain_text("You · #1")
        b.tap("#gy-daily-open")
        b.tap("#gy-dboss-open")
        expect(b.locator("#gy-dboss-board")).to_contain_text("Mingming")
        expect(b.locator("#gy-dboss-best")).to_have_text("Play to set your score")
        # An open page cannot carry yesterday's challenge into a new board.
        now[0] = datetime(2026, 12, 19, 23, 59, 59)
        b.tap("#gy-dboss-play")
        expect(b.locator("#gy-dboss-reload")).to_be_visible()
        b.tap("#gy-dboss-reload")
        expect(b.locator("#gy-dboss-name")).to_have_text("Pip")
        expect(b.locator("#gy-dboss-board li")).to_have_count(0)
        now[0] = datetime(2026, 12, 20, 0, 0)
        expect(b.locator("#gy-dboss-name")).to_have_text("Astra")
        b.tap("#gy-dboss-play")
        expect(b.locator("#gy-court-panel")).to_have_attribute("data-boss", "owl")
        b.tap("#gy-solo")
        expect(b.locator("#gy-map")).to_be_visible()
        assert not errors
        browser.close()


def test_weekly_only_counts_validated_daily_finishes(app_mod, monkeypatch):
    from datetime import datetime
    from tests.conftest import _auth_client
    import storage as st
    import tzutil as tz
    now = [0.0]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    monkeypatch.setattr(tz, "now_local", lambda: datetime(2026, 12, 18, 9))
    viewer = _auth_client(app_mod, "viewer")
    other = _auth_client(app_mod, "encoder")
    conn = st.connect(app_mod.DB)
    uid = st.get_admin_user(conn, "viewer@test.local")["id"]
    st.set_user_avatar(conn, uid, "rabbit", "Clover")
    conn.commit()
    conn.close()
    enter(uid, "Clover")
    url = "/office/gym/daily-boss"
    weekly = "/office/gym/weekly"
    assert viewer.get(weekly).headers["Cache-Control"] == "no-store"
    assert viewer.post(weekly, json={"score": 168}).status_code == 405
    for hits, gained in [(4, 12), (8, 12), (1, 0)]:
        start = viewer.post(url, json=dict(action="start", day="2026-12-18")).json()
        now[0] += 20
        shots = [dict(lane=x, offset=0) if i < hits else None for i, x in enumerate(start["targets"])]
        data = dict(action="finish", shots=shots, token=start["token"], weekly=168, score=24)
        assert other.post(url, json=data).status_code == 409
        response = viewer.post(url, json=data).json()
        assert response["weekly"]["gained"] == gained
        assert viewer.post(url, json=data).status_code == 409
    gym.reset()
    board = viewer.get(weekly).json()
    assert board["bests"] == [None] * 4 + [24, None, None]
    assert board["total"] == board["peak"] == 24
    assert board["today"] == 4
    assert viewer.get(url).json()["leaders"] == []
    board = other.get(weekly).json()
    assert board["peak"] == 0 and board["total"] == 0
    assert board["leaders"] == [dict(pet="Clover", score=24, rank=1, me=False)]


def test_weekly_phone_championship_rewards_across_devices(gym_server, app_mod, monkeypatch):
    from datetime import datetime, timedelta
    from playwright.sync_api import sync_playwright, expect
    import office_championship as championship
    import storage as st
    import tzutil as tz
    now = [datetime(2026, 12, 18, 12)]
    monkeypatch.setattr(tz, "now_local", lambda: now[0])
    origin, cookies = gym_server
    conn = st.connect(app_mod.DB)
    uid = st.get_admin_user(conn, "admin@test.local")["id"]
    for days in range(1, 5):
        championship.record(conn, uid, now[0].date() - timedelta(days=days), 20)
    conn.close()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []

        def device():
            ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookies[0]])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            expect(page.locator("#gy-people li")).to_have_count(1)
            page.tap("#gy-daily-open")
            page.tap("#gy-week-open")
            expect(page.locator("#gy-week-play")).to_be_visible()
            return page

        page = device()
        expect(page.locator("#gy-week-total")).to_have_text("80 / 168 pts")
        expect(page.locator("#gy-week [data-court=sunburst]")).to_be_disabled()
        expect(page.locator("#gy-week [data-court=polar]")).to_be_enabled()
        page.tap("#gy-week-play")
        page.tap("#gy-dboss-play")
        page.evaluate("""() => {
            function play() {
                if (!document.querySelector('#gy-result').hidden) return;
                const lane = document.querySelector('#gy-target').dataset.lane;
                const hit = document.querySelector(lane === "-1" ? "#gy-left" : "#gy-right");
                if (!hit.disabled && document.querySelector('.gy-perfect')) hit.click();
                requestAnimationFrame(play);
            }
            play();
        }""")
        expect(page.locator("#gy-reselect")).to_have_text("Sunburst unlocked!", timeout=40000)
        page.tap("#gy-reselect")
        expect(page.locator("#gy-week-next")).to_have_text("Gold this week!")
        page.tap("#gy-week [data-court=sunburst]")
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "sunburst")
        page.reload()
        expect(page.locator("#gy-court")).to_have_attribute("data-court", "sunburst")
        now[0] += timedelta(days=3)
        fresh = device()
        expect(fresh.locator("#gy-week-total")).to_have_text("0 / 168 pts")
        expect(fresh.locator("#gy-week-rank")).to_have_text("Unranked")
        expect(fresh.locator("#gy-week [data-court=sunburst]")).to_be_enabled()
        expect(fresh.locator("#gy-court")).to_have_attribute("data-court", "classic")
        fresh.set_viewport_size({"width": 568, "height": 320})
        assert fresh.locator("#gy-week").evaluate("el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight + 1")
        fresh.tap("#gy-week [data-court=sunburst]")
        expect(fresh.locator("#gy-court")).to_have_attribute("data-court", "sunburst")
        fresh.tap("#gy-week-close")
        fresh.tap("#gy-rank-open")
        fresh.tap("#gy-trophy-open")
        expect(fresh.locator("#gy-trophy-total")).to_have_text("6/28")
        fresh.locator("#gy-trophy-tabs button").nth(1).tap()
        for prize in ("Weekly2", "Daily2"):
            fresh.tap(f"[data-prize={prize}]")
            expect(fresh.locator("#gy-trophy-name")).to_contain_text("Gold · Earned")
            expect(fresh.locator("#gy-trophy-note")).to_have_text("Saved on your account")
        assert not errors
        browser.close()


def test_trophy_room_collection_pins_and_shortcuts(gym_server, app_mod):
    from datetime import date, timedelta
    from playwright.sync_api import sync_playwright, expect
    import office_championship as championship
    import storage as st

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page, errors = ctx.new_page(), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(origin + "/office/gym")

        def cabinet():
            page.tap("#gy-rank-open")
            page.tap("#gy-trophy-open")
            expect(page.locator("#gy-trophies")).to_be_visible()

        cabinet()
        uid = int(page.locator("#gym").get_attribute("data-me"))
        expect(page.locator("#gy-trophy-total")).to_have_text("0/28")
        expect(page.locator("#gy-trophy-pin")).to_be_hidden()
        expect(page.locator("#gy-trophy-hint")).to_contain_text("Win three")
        conn = st.connect(app_mod.DB)
        for day in range(5):
            championship.record(conn, uid, date(2026, 12, 14) + timedelta(days=day), 24)
        conn.close()
        page.evaluate("""uid=>{
            const save=(k,v)=>localStorage.setItem('office.gym.'+k+'.v1.'+uid,JSON.stringify(v));
            save('progress',{liveCups:1,xp:2010,matches:70,drills:16,wins:52,best:22,perfect:170,drillBest:8,
                beaten:['wall','dinker','sniper','trickster','counter','banger'],
                bosses:['volcano','reef','cosmos'],bossRush:9,teamRush:true});
            save('cup',Object.fromEntries(['beginner','intermediate','advanced','champion'].map((n,i)=>
                [n,{id:'a',titles:i+1,draw:['wall','dinker','sniper'],scores:[]}])));
            save('league',{seed:1,number:8,division:2,scores:[],titles:[1,2,3,1]});
            save('doubles.cup',{id:1,titles:2,charge:0,scores:[]});
            save('clutch',[...document.querySelectorAll('#gy-levels input')].flatMap(b=>
                ['balanced','banger','counter'].map(style=>b.value+'/'+style)));
            localStorage.setItem('office.gym.combo.v1.'+uid+'.solo','11');
            ['comet','frost','orbit'].forEach((n,i)=>localStorage.setItem('office.gym.signature.lab.v1.'+uid+'.'+n,i+1));
        }""", uid)
        page.reload()
        cabinet()
        expect(page.locator("#gy-trophy-total")).to_have_text("28/28")
        expect(page.locator("#gy-trophy-records strong")).to_have_text(["52", "20", "22", "×11"])
        tabs = page.locator("#gy-trophy-tabs button")
        for w, h in [(320, 568), (568, 320)]:
            page.set_viewport_size({"width": w, "height": h})
            for i in range(3):
                tabs.nth(i).tap()
                expect(page.locator("#gy-cabinet button:not([data-locked])")).to_have_count(10 if i == 0 else 9)
                assert page.locator("#gy-trophies").evaluate(
                    "el => el.scrollWidth <= el.clientWidth && el.scrollHeight <= el.clientHeight + 1")
        page.tap("[data-prize=team]")
        page.tap("#gy-trophy-pin")
        page.tap("#gy-trophy-close")
        expect(page.locator("#gy-trophy-feature")).to_contain_text("Trinity")
        page.reload()
        cabinet()
        expect(page.locator("#gy-trophy-pin")).to_have_text("Unpin")
        expect(page.locator("#gy-trophy-name")).to_contain_text("Trinity")
        page.tap("#gy-trophy-pin")
        page.tap("#gy-trophy-close")
        page.tap("#gy-record-close")

        for shelf, prize, target in [
            (0, "cup-champion", "cup"), (0, "duo", "doubles"), (0, "league-Gold", "league"), (0, "live-cup", "tournament"),
            (1, "Weekly2", "week"), (1, "Daily2", "dboss"), (1, "Orbit", "signature-lab"),
            (2, "rally", "setup"), (2, "drill", "setup"), (2, "clutch", "clutch"),
            (2, "rush", "bosses"), (2, "team", "coop"),
        ]:
            cabinet()
            tabs.nth(shelf).tap()
            page.tap(f"[data-prize={prize}]")
            page.tap("#gy-trophy-play")
            expect(page.locator("dialog[open]")).to_have_count(1)
            expect(page.locator("#gy-" + target)).to_be_visible()
            page.keyboard.press("Escape")

        # A failed pin write still works in this tab. Changing accounts must clear the collection.
        page.evaluate("""() => { Storage.prototype.setItem = () => { throw new Error('quota'); }; }""")
        cabinet()
        page.tap("#gy-trophy-pin")
        expect(page.locator("#gy-trophy-note")).to_contain_text("until reload")
        page.tap("#gy-trophy-close")
        page.tap("#gy-trophy-open")
        expect(page.locator("#gy-trophy-pin")).to_have_text("Unpin")
        ctx.add_cookies([cookies[1]])
        page.reload()
        cabinet()
        expect(page.locator("#gy-trophy-total")).to_have_text("0/28")
        expect(page.locator("#gy-trophy-pin")).to_be_hidden()
        assert not errors
        browser.close()


def test_player_card_only_reaches_recipient_streams_and_filters_untrusted_fields():
    sender, first, second, spectator = enter(1), enter(2), enter(2), enter(3)
    for q in (sender, first, second, spectator):
        while not q.empty():
            q.get_nowait()
    scores = {"wins": 8, "best": 20, "perfect": 21}
    card = {"name": "rally", "theme": "Sunset", "pin": "rally", "stats": scores}
    assert gym.challenge(1, 2, coop=True, card={**card, "pet": "Fake", "stats": {**scores, "xp": 1}}) is None
    assert first.get_nowait()["card"] == second.get_nowait()["card"] == card
    assert sender.empty() and spectator.empty() and "card" not in str(gym.snapshot())
    decorated = {**card, "medals": ["perfect", "defender"]}
    assert gym.challenge(1, 2, card={**decorated, "counts": {"perfect": 45}, "mvp": 80}) is None
    assert first.get_nowait()["card"] == second.get_nowait()["card"] == decorated
    for invalid in ([], "combo", ["combo", "combo"], ["mvp", "combo", "defender"], ["unknown"], [{}]):
        assert gym.challenge(1, 2, card={**card, "medals": invalid}) is None
        assert first.get_nowait()["card"] == second.get_nowait()["card"] == card
    assert gym.challenge(1, 2, card={**card, "pin": [], "stats": {**scores, "wins": True}}) is None
    assert first.get_nowait()["card"] == {"name": "rally", "theme": "Sunset"}
    for malformed in ([], {"name": {}, "theme": "Lagoon"}, {**card, "theme": "<b>Fake</b>"}):
        assert gym.challenge(1, 2, card=malformed) is None
        assert "card" not in first.get_nowait()
    assert sender.empty() and spectator.empty()
    assert gym.accept(2, 1) is None
    assert "card" not in str(gym.snapshot())


def test_player_card_private_by_default_and_optional_invite_stats(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors, sent = [], [], []
        for cookie in cookies[:2]:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b = pages
        a.on("request", lambda r: sent.append(r.post_data_json) if r.url.endswith("/gym/challenge") else None)

        def edit():
            a.tap("#gy-rank-open")
            a.tap("#gy-card-open")
            expect(a.locator("#gy-card")).to_be_visible()

        def invite():
            a.tap("#gy-card-close")
            a.tap("#gy-record-close")
            a.get_by_role("button", name="Challenge Clover").tap()
            expect(b.locator("#gy-invite")).to_be_visible()

        edit()
        expect(a.locator("#gy-card-name option:disabled")).to_have_count(5)
        expect(a.locator("#gy-card-stats")).to_be_disabled()
        invite()
        assert "card" not in sent[-1]
        expect(b.locator("#gy-invite-card")).to_be_hidden()
        b.tap("#gy-decline")
        a.evaluate("""() => localStorage.setItem('office.gym.progress.v1.' + document.querySelector('#gym').dataset.me,
            JSON.stringify({wins:12, best:22, perfect:140}))""")
        a.reload()
        edit()
        a.select_option("#gy-card-name", "sharp")
        a.tap("#gy-card-themes [data-theme=Cosmos]")
        a.tap("#gy-card-pin")
        a.locator("#gy-trophy-tabs button").nth(2).tap()
        a.tap("[data-prize=rally]")
        a.tap("#gy-trophy-pin")
        a.tap("#gy-trophy-close")
        expect(a.locator("#gy-card-preview")).to_contain_text("Rally legend")
        a.tap("#gy-card-share")
        invite()
        assert sent[-1]["card"] == {"name": "sharp", "theme": "Cosmos", "pin": "rally"}
        expect(b.locator("#gy-invite-card")).to_contain_text("Sharpshooter")
        expect(b.locator("#gy-invite-card .gy-card-stats")).to_be_hidden()
        b.tap("#gy-decline")
        expect(b.locator("#gy-invite-card")).to_be_empty()
        a.reload()
        edit()
        expect(a.locator("#gy-card-name")).to_have_value("sharp")
        a.tap("#gy-card-stats")
        invite()
        expect(b.locator("#gy-invite-card .gy-card-stats b")).to_have_text(["12", "22", "140"])
        expect(b.locator("#gy-invite-card .gy-card-art svg").first).to_be_visible()
        expect(b.locator("#gy-invite-card")).to_contain_text("Rally legend")
        b.tap("#gy-decline")
        edit()
        a.tap("#gy-card-share")
        expect(a.locator("#gy-card-stats")).not_to_be_checked()
        invite()
        assert "card" not in sent[-1]
        expect(b.locator("#gy-invite-card")).to_be_hidden()
        b.tap("#gy-accept")
        expect(a.locator("#gy-people")).to_contain_text("On the court")
        assert not errors
        browser.close()


def test_player_card_storage_failure_and_account_switch(gym_server):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()

        def open_card():
            page.goto(origin + "/office/gym")
            page.tap("#gy-rank-open")
            page.tap("#gy-card-open")

        open_card()
        page.tap("#gy-card-themes [data-theme=Sunset]")
        page.tap("#gy-card-share")
        page.tap("#gy-card-stats")
        ctx.add_cookies([cookies[1]])
        open_card()
        expect(page.locator("#gy-card-share")).not_to_be_checked()
        expect(page.locator("#gy-card-preview .gy-player-card")).to_have_attribute("data-theme", "Lagoon")
        page.evaluate("""() => {
            const uid = document.querySelector('#gym').dataset.me;
            localStorage.setItem('office.gym.card.v1.' + uid, '{');
            localStorage.setItem('office.gym.trophy.v1.' + uid, 'rally');
        }""")
        open_card()
        expect(page.locator("#gy-card-preview .gy-card-prize")).to_be_hidden()
        expect(page.locator("#gy-card-share")).not_to_be_checked()
        page.evaluate("""() => { Storage.prototype.setItem = () => { throw new Error('quota'); }; }""")
        page.tap("#gy-card-share")
        expect(page.locator("#gy-card-note")).to_contain_text("until reload")
        page.tap("#gy-card-close")
        page.tap("#gy-card-open")
        expect(page.locator("#gy-card-share")).to_be_checked()
        open_card()
        expect(page.locator("#gy-card-share")).not_to_be_checked()
        ctx.add_cookies([cookies[0]])
        open_card()
        expect(page.locator("#gy-card-share")).to_be_checked()
        expect(page.locator("#gy-card-stats")).to_be_checked()
        expect(page.locator("#gy-card-preview .gy-player-card")).to_have_attribute("data-theme", "Sunset")
        browser.close()


def test_showdown_requires_matching_singles_invitation():
    enter(1)
    partner = enter(2)
    spectator = enter(3)
    for flags in ({"coop": True}, {"rush": True}, {"boss": True}, {"boss_rush": True}):
        assert gym.challenge(1, 2, showdown=True, **flags) == "kind"
    assert gym.challenge(1, 2, showdown=1) == "kind"
    assert gym.challenge(1, 2) is None
    assert gym.accept(2, 1, showdown=True) == "no_invite"
    assert gym.challenge(1, 2, showdown=True, card={"name": "rookie", "theme": "Lagoon"}) is None
    invitation = [partner.get_nowait() for _ in range(partner.qsize())][-1]
    assert invitation["showdown"] and invitation["card"]["name"] == "rookie" and spectator.empty()
    assert gym.accept(2, 1) == gym.accept(2, 1, coop=True, showdown=True) == "no_invite"
    assert gym.accept(2, 1, showdown=True) is None
    assert gym.match_state()["series"] == [] and not gym.match_state()["coop"]


@pytest.mark.parametrize("winners", [(1, 1), (2, 2), (1, 2, 1), (2, 1, 2)])
def test_showdown_score_service_and_one_result(monkeypatch, winners):
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(1)
    enter(2)
    observer = enter(3)
    gym.challenge(1, 2, showdown=True)
    gym.accept(2, 1, showdown=True)
    initial = gym.match_state()
    mid = initial["id"]
    last_shot = 0
    for i, winner in enumerate(winners):
        m = gym.match_state()
        assert len(m["series"]) == i and m["server"] == 1 + i % 2
        assert m["id"] == mid and m["shot"] > last_shot
        assert m["score"] == m["deficit"] == m["energy"] == {"1": 0, "2": 0}
        assert gym.challenge(3, 1) == "court_busy"
        assert gym.miss(m["turn"], mid, 0, shot=m["shot"]) == "too_fast"
        assert gym.hit(m["turn"], mid, 0, shot=m["shot"] - 1) == "stale"
        for _ in range(5):
            now[0] += 5
            m = gym.match_state()
            if m["turn"] == winner:
                assert gym.hit(winner, mid, 0, fast=True, shot=m["shot"]) is None
                m = gym.match_state()
            last_shot = m["shot"]
            assert gym.miss(m["turn"], mid, m["rally"], shot=m["shot"]) is None
    assert gym.match_state() is None and initial["series"] == []
    events = [observer.get_nowait() for _ in range(observer.qsize())]
    assert sum(e["type"] == "match_end" for e in events) == 1
    end = events[-1]
    assert end["winner"] == winners[-1] and end["reason"] == "points"
    assert end["match"]["series"] == [{str(w): 5, str(3-w): 0} for w in winners]
    assert len([e for e in events if e["type"] == "point"][4]["match"]["series"]) == 1
    assert sum(end["match"]["perfect"].values()) == sum(w != 1 + i % 2 for i, w in enumerate(winners))


def test_showdown_reconnect_and_abandonment(monkeypatch):
    import asyncio

    async def play():
        now = [200.]
        monkeypatch.setattr(gym, "_now", lambda: now[0])
        first = enter(1)
        enter(2)
        spectator = enter(3)
        gym.challenge(1, 2, showdown=True)
        gym.accept(2, 1, showdown=True)
        mid = gym.match_state()["id"]
        for shot in range(1, 6):
            now[0] += 5
            assert gym.miss(2, mid, 0, shot=shot) is None
        gym.leave(1, first, reconnect=True)
        assert gym.miss(1, mid, 0, shot=6) == "paused"
        enter(1)
        m = gym.snapshot()["match"]
        assert m["shot"] == 7 and m["series"] == [{"1": 5, "2": 0}] and m["server"] == 2
        assert gym.miss(1, mid, 0, shot=6) == "stale"
        assert gym.forfeit(1, mid) is None
        end = [spectator.get_nowait() for _ in range(spectator.qsize())][-1]
        assert end["reason"] == "forfeit" and end["match"]["series"] == m["series"]
        assert gym.challenge(1, 2) is None and gym.accept(2, 1) is None
        assert "series" not in gym.match_state()

    asyncio.run(play())


def test_showdown_live_decider_rematch_and_spectator(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                      has_touch=True, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.clock.install()
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.tap("#gy-challenge")
        a.tap("#gy-showdown")
        a.get_by_role("button", name="Best of 3 Clover").tap()
        expect(b.locator("#gy-invite-text")).to_contain_text("Showdown")
        b.tap("#gy-accept")
        expect(a.locator("#gy-games")).to_have_text("Games 0–0")
        expect(a.locator("#gy-games")).to_have_text("Games 0–1", timeout=8000)
        expect(b.locator("#gy-games")).to_have_text("Games 1–0")
        expect(watcher.locator("#gy-games")).to_have_text("Games 1–0")
        expect(b.locator("#gy-court-panel")).to_have_attribute("data-showdown", "deciding", timeout=9000)
        expect(a.locator("#gy-games")).to_have_text("Games 1–1")
        expect(watcher.locator("#gy-on-air")).to_have_text("SERIES POINT")
        # Register both receivers before the deciding serve. A round trip to
        # the test runner can miss contact when three courts share one host.
        for player in (b, a):
            _arm_live_shots(player, "gy-hit", 1)
        expect(a.locator("#gy-winner")).to_have_text("Showdown champion!", timeout=12000)
        for rally, player in enumerate((b, a)):
            assert player.evaluate("window.taps.map(t => t.rally)") == [rally]
        expect(a.locator("#gy-result")).to_have_attribute("data-victory", "title")
        expect(a.locator("#gy-lines b")).to_have_text(["G1 · 0–1", "G2 · 1–0", "G3 · 0–1"])
        for other in (b, watcher):
            expect(other.locator("#gy-finals strong")).to_have_text("2 – 1")
            expect(other.locator("#gy-victory")).to_be_hidden()
        expect(watcher.locator("#gy-rematch")).to_be_hidden()
        expect(a.locator("[data-record=matches]")).to_have_text("1")
        expect(a.locator("#gy-rematch")).to_have_text("New series")
        expect(watcher.locator("#gy-live-rival-result")).to_be_hidden()
        a.tap("#gy-live-rival-result")
        expect(a.locator("#gy-live-wins")).to_have_text("1")
        expect(a.locator("#gy-live-history li")).to_have_count(1)
        expect(a.locator("#gy-live-history strong")).to_have_text("2–1")
        expect(a.locator("#gy-live-challenge")).to_have_text("New series")
        a.tap("#gy-live-challenge")
        expect(b.locator("#gy-invite-text")).to_contain_text("Showdown")
        b.tap("#gy-accept")
        expect(a.locator("#gy-games")).to_have_text("Games 0–0")
        a.tap("#gy-forfeit")
        expect(b.locator("#gy-winner")).to_have_text("Showdown ended")
        expect(b.locator("#gy-victory")).to_be_hidden()
        expect(a.locator("[data-record=matches]")).to_have_text("1")
        expect(a.locator("#gy-live-rival-result")).to_be_hidden()
        b.tap("#gy-done")
        b.tap("#gy-rank-open")
        b.tap("#gy-show-rivals")
        b.tap("#gy-live-rivals-open")
        expect(b.locator("#gy-live-history strong")).to_have_text(["1–2"])
        expect(b.locator("#gy-live-losses")).to_have_text("1")
        assert not errors
        browser.close()


def _draw():
    return gym.snapshot()["tournament"]


def _entry(uid, action="join"):
    state = _draw()
    return gym.tournament_action(uid, action, state["draw"], state["call"])


def test_live_tournament_bracket_and_court_exclusion(monkeypatch):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    for uid in range(1, 7):
        enter(uid)
    assert _entry(1) is None and _entry(1) is None
    assert _entry(2) is None and _entry(2, "leave") is None
    assert _draw()["seeds"] == [1]
    assert gym.king_action(1, "join") == gym.challenge(5, 1) == "draw_busy"
    for uid in range(2, 5):
        assert _entry(uid) is None
    original = _draw()
    assert original["pair"] == [1, 2]
    assert _entry(5) == "court_busy" and _entry(5, "ready") == "draw_stale"
    assert gym.challenge(5, 6, showdown=True) == gym.king_action(5, "join") == "draw_busy"
    observer = enter(7)
    for stage, (a, b) in enumerate([(1, 2), (3, 4), (2, 4)], 1):
        assert _draw()["pair"] == [a, b]
        assert _entry(b, "ready") is None and _entry(b, "ready") is None
        assert gym.match_state() is None
        assert _entry(a, "ready") is None
        match = gym.match_state()
        assert match["tournament"] == stage and match["a"] == a and match["b"] == b
        assert _entry(a, "leave") == "in_match"
        assert gym.hit(b, match["id"], 0, shot=1) is None
        for i in range(5):
            assert gym.miss(a, match["id"], int(i == 0), shot=2 + i) is None
        assert gym.match_state() is None
        assert gym.tournament_action(a, "ready", original["draw"], original["call"]) == "draw_stale"
    assert original["games"] == []
    assert _draw()["status"] == "finished"
    assert [g["winner"] for g in _draw()["games"]] == [2, 4, 4]
    assert _draw()["games"][-1]["right"] == 5
    assert sum(observer.get_nowait()["type"] == "match_end" for _ in range(observer.qsize())) == 3
    assert _entry(5) is None and _draw()["seeds"] == [5]
    assert gym.tournament_action(5, "leave", original["draw"]) == "draw_stale"
    assert gym.challenge(2, 4) is None


def test_live_tournament_ready_timeouts_and_walkovers(monkeypatch):
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    streams = {}
    for uid in range(1, 5):
        streams[uid] = enter(uid)
        assert _entry(uid) is None
    assert _entry(1, "ready") is None
    now[0] += 31
    assert _entry(2, "ready") == "draw_stale"
    assert _draw()["games"][0]["reason"] == "timeout"
    assert _entry(3, "ready") is None
    gym.leave(3, streams[3])
    assert not _draw()["ready"]
    enter(3)
    assert _entry(3, "ready") is None and _entry(4, "ready") is None
    assert gym.forfeit(3, gym.match_state()["id"]) is None
    assert _draw()["pair"] == [1, 4]
    assert _entry(1, "ready") is None and _entry(4, "ready") is None
    assert gym.forfeit(4, gym.match_state()["id"]) is None
    assert _draw()["status"] == "cancelled" and len(_draw()["games"]) == 2
    assert gym.king_action(4, "join") is None
    assert _entry(4) == "king_busy"
    gym.king_action(4, "leave")
    for uid in range(1, 5):
        assert _entry(uid) is None
    gym._tournament.expire(_draw()["call"])
    assert _draw()["status"] == "cancelled"
    assert gym.challenge(1, 2) is None


def test_live_tournament_reconnect_and_waiting_withdrawal():
    import asyncio

    async def play():
        streams = {uid: enter(uid) for uid in range(1, 5)}
        for uid in streams:
            assert _entry(uid) is None
        assert _entry(1, "ready") is None and _entry(2, "ready") is None
        mid = gym.match_state()["id"]
        assert _entry(4, "leave") is None
        gym.leave(2, streams[2], reconnect=True)
        assert gym.miss(2, mid, 0, shot=1) == "paused"
        enter(2)
        assert gym.match_state()["tournament"] == 1 and _draw()["pair"] == [1, 2]
        assert gym.miss(2, mid, 0, shot=1) == "stale"
        assert gym.forfeit(2, mid) is None
        assert _entry(4, "ready") == "draw_stale"
        assert _entry(3, "ready") is None
        assert _draw()["games"][1]["reason"] == "withdrawn"
        assert _draw()["pair"] == [1, 3]
        assert _entry(1, "ready") is None and _entry(3, "leave") is None
        assert _draw()["status"] == "cancelled" and gym.match_state() is None

    asyncio.run(play())


def test_live_tournament_on_phones(gym_server, app_mod, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    import auth
    import storage as st
    origin, cookies = gym_server
    conn = st.connect(app_mod.DB)
    fourth = st.get_admin_user(conn, "manager@test.local")
    st.set_user_avatar(conn, fourth["id"], "owl", "Pip")
    conn.commit()
    conn.close()
    cookies = [*cookies, {"name": auth.COOKIE_NAME, "value": app_mod._issue_session(dict(fourth)), "url": origin}]
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                      has_touch=True, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            page.tap("#gy-challenge")
            page.tap("#gy-tournament-open")
            page.tap("#gy-draw-join")
            expect(page.locator("#gy-draw-leave")).to_be_visible()
            pages.append(page)
        a, b, c, d = pages
        for i, (first, second) in enumerate(((a, b), (c, d), (a, c))):
            for page in (first, second):
                expect(page.locator("#gy-draw-ready")).to_be_enabled(timeout=9000)
                page.tap("#gy-draw-ready")
            expect(first.locator("#gy-live")).to_be_visible()
            spectator = d if i != 1 else b
            expect(spectator.locator("#gy-bracket-watch")).to_be_visible()
            expect(spectator.locator("#gy-shots")).to_be_hidden()
            expect(first.locator("#gy-result")).to_be_visible(timeout=8500)
            expect(first.locator("#gy-rematch")).to_be_hidden()
        expect(a.locator("#gy-winner")).to_have_text("Court Crown champion!")
        expect(a.locator("#gy-victory-cup use")).to_have_attribute("href", "#gy-prize-live")
        expect(a.locator("#gy-result")).to_have_attribute("data-victory", "title")
        b.tap("#gy-bracket-next")
        expect(b.locator("#gy-draw-status")).to_contain_text("Mingming · Champion")
        expect(b.locator("#gy-draw section:last-child .gy-draw-won")).to_contain_text("Mingming")
        for page, status in [(a, "earned"), (c, "locked")]:
            page.reload()
            page.tap("#gy-rank-open")
            page.tap("#gy-trophy-open")
            trophy = page.locator("[data-prize=live-cup]")
            expect(trophy).to_have_attribute("aria-label", "Court Crown, " + status)
            if page == a:
                trophy.tap()
                page.tap("#gy-trophy-pin")
                page.tap("#gy-trophy-close")
                page.tap("#gy-card-open")
                expect(page.locator("#gy-card-preview")).to_contain_text("Court Crown")
        assert not errors
        browser.close()


def _pairs():
    return gym.snapshot()["pairs"]


def _join_pairs(*, showdown=False, round_robin=False, classic=False):
    streams = {uid: enter(uid) for uid in range(1, 6)}
    for uid in range(1, 5):
        assert gym.pairs_action(uid, "join", (uid-1)//2, showdown=showdown, round_robin=round_robin, classic=classic) is None
    return streams


def _play_pairs(*, showdown=False, round_robin=False, classic=False):
    streams = _join_pairs(showdown=showdown, round_robin=round_robin, classic=classic)
    call = _pairs()["call"]
    for uid in range(1, 5):
        assert gym.pairs_action(uid, "ready", call=call, showdown=showdown, round_robin=round_robin, classic=classic) is None
    return streams


def test_live_doubles_confirmation_switch_timeout_and_exclusion(monkeypatch):
    now = [200.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    streams = _join_pairs()
    call = _pairs()["call"]
    assert call and _pairs()["teams"] == [[1, 2], [3, 4]]
    assert gym.pairs_action(5, "join", 0) == gym.pairs_action(5, "ready", call=call) == "pairs_stale"
    assert gym.pairs_action(1, "ready", call=call) is None
    assert gym.pairs_action(1, "ready", call=call) is None
    assert _pairs()["ready"] == [1] and gym.match_state() is None
    enter(6)
    assert gym.challenge(5, 6) == gym.king_action(5, "join") == _entry(5) == "pairs_busy"
    gym.leave(2, streams[2])
    assert not _pairs()["ready"] and not _pairs()["call"]
    assert gym.challenge(3, 5, coop=True) == "pairs_busy"
    assert gym.pairs_action(4, "join", 0) is None
    assert _pairs()["teams"] == [[1, 4], [3]]
    assert gym.pairs_action(5, "join", 1) is None
    assert gym.pairs_action(1, "ready", call=call) == "pairs_stale"
    call = _pairs()["call"]
    assert gym.pairs_action(4, "ready", call=call) is None
    now[0] += 31
    assert gym.pairs_action(1, "ready", call=call) == "pairs_stale"
    assert _pairs()["teams"] == [[4], []] and not _pairs()["ready"]
    assert gym.pairs_action(4, "leave") is None
    assert _entry(4) is None and gym.pairs_action(4, "join", 0) == "draw_busy"
    assert gym.king_action(5, "join") is None and gym.pairs_action(5, "join", 1) == "king_busy"
    assert gym.pairs_action(1, "join", True) == "kind"
    assert gym.challenge(1, 6) is None


def test_live_doubles_lanes_positions_rotation_and_team_win(monkeypatch):
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    streams = _play_pairs()
    m = gym.match_state()
    mid = m["id"]
    assert (m["server"], m["turn"], m["lane"]) == (1, 3, 1)
    assert gym.hit(3, mid, 0, shot=1) == "too_fast"
    now[0] += gym.READY_SECONDS
    assert all(gym.playing(uid) for uid in range(1, 5))
    assert not gym.playing(5)
    assert gym.pairs_action(2, "leave") == "in_match"
    assert gym.hit(4, mid, 0, shot=1) == gym.miss(5, mid, 0, shot=1) == "not_your_turn"
    assert gym.hit(3, mid, 0, shot=1, lane=-1, net=True, fast=True) is None
    assert gym.match_state()["turn"] == 2
    assert gym.hit(2, mid, 1, shot=2, lane=0) is None
    assert gym.match_state()["turn"] == 4 and not gym.match_state()["receiver_net"]
    assert gym.hit(4, mid, 2, shot=3, lane=1) is None
    assert gym.match_state()["turn"] == 1
    assert gym.hit(1, mid, 3, shot=4, lane=1) is None
    rally = gym.match_state()
    assert rally["turn"] == 3 and rally["target"] == "volley" and rally["receiver_net"]
    assert rally["energy"] == {"1": 0, "2": 0, "3": 2, "4": 0}
    assert gym.miss(3, mid, 4, shot=5) is None
    point = gym.match_state()
    assert (point["server"], point["turn"], point["lane"]) == (2, 4, -1)
    assert not any(point["forward"].values()) and rally["forward"]["3"]
    for i in range(4):
        now[0] += gym.READY_SECONDS
        assert gym.miss(4 if i % 2 == 0 else 3, mid, 0, shot=6 + i) is None
    assert gym.match_state() is None
    events = [streams[5].get_nowait() for _ in range(streams[5].qsize())]
    result, = [ev for ev in events if ev["type"] == "match_end"]
    assert result["winner"] == 1 and result["match"]["score"] == {"1": 5, "3": 0}
    assert result["match"]["misses"] == {"1": 0, "2": 0, "3": 3, "4": 2}
    assert all(p["activity"] == "rest" for p in gym.snapshot()["people"])
    assert gym.challenge(4, 2) is None and gym.accept(2, 4) is None
    assert "teams" not in gym.match_state()


@pytest.mark.parametrize("lane", [-1, 0, 1])
def test_live_doubles_participation_over_five_points(monkeypatch, lane):
    observer = _chemistry_match(monkeypatch)[5]
    turns = []
    for _ in range(5):
        for _ in range(4):
            before = gym.match_state()
            turns.append(before["turn"])
            after = _link_hit(before["turn"], lane=lane, grade="good")
            assert after["turn"] == before["receivers"][lane + 1]
            assert after["lane"] == lane
        assert after["turn"] in (3, 4)
        _award_miss()
    result = _award_events(observer)
    assert result["match"]["score"] == {"1": 5, "3": 0}
    assert all(turns.count(uid) >= 3 for uid in range(1, 5))


def test_live_doubles_cover_respects_position_and_rejected_input(monkeypatch):
    _chemistry_match(monkeypatch)
    _link_hit(3, lane=1)
    _link_hit(1, lane=1)
    m = _link_hit(3, lane=1, net=True)
    assert m["receivers"] == [4, 4, 4]
    assert gym.hit(2, m["id"], 3, shot=m["shot"]) == "not_your_turn"
    assert gym.snapshot()["match"]["receivers"] == m["receivers"]
    cross = _link_hit(1, lane=1)
    assert cross["turn"] == 4 and not cross["receiver_net"]
    assert cross["receivers"] == [2, 2, 2]
    assert _link_hit(4, lane=1)["turn"] == 2


def test_live_doubles_partner_reconnect_and_forfeit():
    import asyncio

    async def play():
        streams = _play_pairs()
        mid = gym.match_state()["id"]
        gym.leave(2, streams[2], reconnect=True)
        assert gym.match_state()["away"] == [2]
        assert gym.miss(3, mid, 0, shot=1) == "paused"
        enter(2)
        assert gym.miss(3, mid, 0, shot=1) == "stale"
        assert gym.forfeit(5, mid) == "no_match"
        assert gym.forfeit(2, mid) is None
        events = [streams[5].get_nowait() for _ in range(streams[5].qsize())]
        assert events[-1]["winner"] == 3 and events[-1]["reason"] == "forfeit"
        assert gym.match_state() is None and not _pairs()["call"]

    asyncio.run(play())


def _pairs_cookies(gym_server, app_mod):
    import auth
    import storage as st
    origin, cookies = gym_server
    conn = st.connect(app_mod.DB)
    uid = st.create_admin_user(conn, "watcher@test.local", "", "", "viewer", created_by="test", active=True)
    st.mark_onboarded(conn, uid)
    extra = []
    for login, kind, pet in [("manager@test.local", "owl", "Pip"), ("watcher@test.local", "dog", "Scout")]:
        user = st.get_admin_user(conn, login)
        st.set_user_avatar(conn, user["id"], kind, pet)
        extra.append({"name": auth.COOKIE_NAME, "value": app_mod._issue_session(dict(user)), "url": origin})
    conn.commit()
    conn.close()
    return origin, cookies + extra


def _doubles_phone(browser, cookie, origin, errors):
    ctx = browser.new_context(viewport={"width": 390, "height": 844},
                              is_mobile=True, has_touch=True, reduced_motion="reduce")
    ctx.add_cookies([cookie])
    ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    # Playwright's clock schedules frames independently of GPU throughput
    # when all four players and a spectator are rendering on one host.
    page.clock.install()
    page.goto(origin + "/office/gym")
    return page


@pytest.mark.parametrize("showdown", [False, True])
def test_live_doubles_on_phones(gym_server, app_mod, monkeypatch, showdown):
    from datetime import datetime, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = _pairs_cookies(gym_server, app_mod)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    # Step the three single-game rounds one receiver at a time. Keep Showdown
    # in real time to exercise the countdown and between-game breaks.
    if not showdown:
        monkeypatch.setattr(gym, "READY_SECONDS", 0)
        monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)

    def play_flight(player):
        expect(player.locator("#gy-hit")).to_be_enabled()
        player.clock.run_for(2000)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for i, cookie in enumerate(cookies):
            page = _doubles_phone(browser, cookie, origin, errors)
            pages.append(page)
            if i < 4:
                page.tap("#gy-challenge")
                page.tap("#gy-pairs-open")
                if showdown and i == 0:
                    page.tap("#gy-pairs-showdown")
                option = page.locator("#gy-pairs-showdown")
                expect(option).to_have_attribute("aria-pressed", str(showdown).lower())
                if i:
                    expect(option).to_be_disabled()
                page.tap(f"[data-pair-side='{i//2}']")
                expect(page.locator("#gy-pairs-leave")).to_be_visible()
        a, b, c, d, watcher = pages
        for page in pages[:4]:
            if not showdown:
                pause = page.evaluate("Date.now() + 1000")
                page.clock.pause_at(datetime.fromtimestamp(pause / 1000, timezone.utc))
            _arm_live_shots(page, "gy-hit", 1)
            expect(page.locator("#gy-pairs-ready")).to_be_enabled()
            page.tap("#gy-pairs-ready")
        expect(watcher.locator("#gy-sideline")).to_be_visible()
        expect(watcher.locator("#gy-shots")).to_be_hidden()
        expect(a.locator("#gy-bottom-name")).to_have_text("Tide")
        expect(d.locator("#gy-bottom-name")).to_have_text("Flare")
        expect(d.locator("#gy-on-air")).to_have_text("Partner")
        expect(b.locator("#gy-player-wing")).to_be_visible()
        watcher.tap("#gy-cheer")
        for rally, player in enumerate([c, b, d, a]):
            if not showdown:
                play_flight(player)
            player.wait_for_function("() => window.taps.length === 1 || !document.querySelector('#gy-result').hidden", timeout=7000)
            assert player.evaluate("window.taps") == [{"rally": rally, "cue": "Your shot"}]
        if not showdown:
            play_flight(c)  # No fifth return.
        if showdown:
            expect(b.locator("#gy-games")).to_have_text("Games 0–1", timeout=7000)
            expect(b.locator("#gy-serve")).to_have_text("Tide won Game 1")
            expect(d.locator("#gy-games")).to_have_text("Games 1–0")
            expect(watcher.locator("#gy-on-air")).to_have_text("SERIES POINT")
            expect(a.locator("[data-record=matches]")).to_have_text("0")
            expect(a.locator("#gy-court-panel")).to_have_attribute("data-showdown", "deciding", timeout=9000)
            expect(b.locator("#gy-games")).to_have_text("Games 1–1")
            expect(watcher.locator("#gy-on-air")).to_have_text("SERIES POINT")
            expect(d.locator("#gy-on-air")).to_have_text("Partner")
            expect(c.locator("#gy-on-air")).to_have_text("Your shot")
        for page in pages:
            title = "Tide wins the series!" if showdown else "Tide wins!"
            expect(page.locator("#gy-winner")).to_have_text(title, timeout=9000)
            expect(page.locator("#gy-rematch")).to_be_hidden()
            expect(page.locator("#gy-replay-best")).to_be_visible()
        if showdown:
            expect(b.locator("#gy-lines b")).to_have_text(["G1 · 0–1", "G2 · 1–0", "G3 · 0–1"])
            expect(b.locator(".gy-game-won")).to_have_count(2)
            expect(d.locator(".gy-game-won")).to_have_count(1)
            expect(watcher.locator(".gy-game-won")).to_have_count(0)
            expect(watcher.locator("#gy-finals strong")).to_have_text("2 – 1")
        for page in [a, b]:
            expect(page.locator("#gy-result")).to_have_attribute("data-victory", "title" if showdown else "win")
            expect(page.locator("#gy-summary")).to_contain_text("You returned 1")
        expect(c.locator("#gy-victory")).to_be_hidden()
        expect(watcher.locator("#gy-award")).to_be_hidden()
        for page in pages:
            expect(page.locator("[data-record=matches]")).to_have_text("0" if page == watcher else "1")
            expect(page.locator("[data-record=wins]")).to_have_text("1" if page in [a, b] else "0")
        expect(b.locator("[data-stat=total] b")).to_have_text(["2", "2"])
        expect(watcher.locator("#gy-pairs-next")).to_have_text("Teams")
        for page in pages[:4]:
            expect(page.locator("#gy-pairs-next")).to_have_text("Rematch")
            page.tap("#gy-pairs-next")
            expect(page.locator("#gy-vote-format")).to_have_text("Best of 3" if showdown else "One game")
            expect(page.locator("[data-lineup=keep] .gy-vote-player")).to_have_count(4)
        if showdown:
            a.tap("[data-lineup=keep]")
            expect(b.locator("[data-lineup=keep] strong")).to_have_text("1/4")
            b.tap("#gy-vote-new")
            expect(a.locator("#gy-vote")).to_be_hidden()
            expect(a.locator("#gy-pairs-next")).to_have_text("Rejoin Tide")
            assert _pairs()["teams"] == [[], []]
            a.tap("#gy-pairs-next")
            expect(a.locator("#gy-pairs-leave")).to_be_visible()
            assert _pairs()["showdown"] and len(_pairs()["teams"][0]) == 1
            a.tap("#gy-pairs-leave")
            expect(a.locator("#gy-pairs-status")).to_have_text("0/4 joined")
        else:
            proposed = _pairs()["rematch"]["shuffle"]
            a.tap("[data-lineup=keep]")
            b.tap("[data-lineup=shuffle]")
            expect(a.locator("#gy-vote-tip")).to_contain_text("Split vote")
            b.tap("#gy-vote-back")
            expect(a.locator("[data-lineup=shuffle] strong")).to_have_text("0/4")
            b.tap("#gy-pairs-next")
            for page in (b, c, d):
                page.tap("[data-lineup=shuffle]")
            expect(a.locator("[data-lineup=shuffle] strong")).to_have_text("3/4")
            assert gym.match_state() is None
            a.tap("[data-lineup=either]")
            expect(a.locator("#gy-live")).to_be_visible()
            expect(watcher.locator("#gy-sideline")).to_be_visible()
            assert gym.match_state()["teams"] == proposed
            expect(a.locator("#gy-vote")).to_be_hidden()
            # No one returns the automatic serve. Only the assigned receiver missed.
            missed = gym.match_state()["turn"]
            (left, right), (far_left, far_right) = proposed
            by_id = {int(p.locator("#gym").get_attribute("data-me")): p for p in pages[:4]}
            play_flight(by_id[missed])
            for page in pages[:4]:
                expect(page.locator("#gy-result")).to_be_visible(timeout=8000)
                if int(page.locator("#gym").get_attribute("data-me")) == missed:
                    expect(page.locator("#gy-award")).to_be_hidden()
                else:
                    expect(page.locator("#gy-summary")).to_contain_text("No balls came your way")
                    expect(page.locator("#gy-earned")).to_have_text("+15 XP")
                # Play the cover sequence to five so a single miss cannot end
                # the next match while we check the spectator view and forfeit.
                if page == a:
                    monkeypatch.setattr(gym, "WIN_POINTS", 5)
                if page != by_id[right]:
                    _arm_live_shots(page, "gy-right", 1 if page == by_id[far_right] else 2, "gy-perfect")
                page.tap("#gy-pairs-next")
                page.tap("[data-lineup=either]")
            expect(a.locator("#gy-live")).to_be_visible()
            assert gym.match_state()["teams"] == proposed
            # Repeated right shots bring both partners across, including on the
            # hitting client's predicted flight. The spectator sees the same receiver.
            for rally, uid in enumerate((far_left, left, far_left, left, far_right)):
                player = by_id[uid]
                if rally == 4:
                    expect(player.locator("#gy-reach")).to_be_visible()
                    expect(watcher.locator("#gy-reach")).to_be_visible()
                play_flight(player)
                assert player.evaluate("window.taps.at(-1).rally") == rally
                assert player.evaluate("window.taps.at(-1).cue") == "Your shot"
            expect(by_id[right].locator("#gy-flight-label")).to_have_text("Soft reset")
            expect(by_id[right].locator("#gy-on-air")).to_have_text("Your shot")
            expect(watcher.locator("#gy-court-panel")).to_have_attribute("data-pairs", "top")
            a.tap("#gy-forfeit")
            expect(b.locator("#gy-summary")).to_contain_text("Forfeit")
            expect(b.locator("#gy-award")).to_be_hidden()
            expect(b.locator("#gy-pairs-next")).to_have_text("Teams")
            b.tap("#gy-pairs-next")
        expect(b.locator("#gy-pairs-showdown")).to_be_enabled()
        expect(b.locator("#gy-pairs-showdown")).to_have_attribute("aria-pressed", "false")
        expect(b.locator("#gy-pairs-status")).to_have_text("0/4 joined")
        b.tap("[data-pair-side='1']")
        expect(b.locator("#gy-pairs-status")).to_have_text("1/4 joined")
        b.tap("#gy-pairs-leave")
        expect(b.locator("#gy-pairs-status")).to_have_text("0/4 joined")
        assert not errors
        browser.close()


def _chemistry_match(monkeypatch):
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    return _play_pairs()


def _link_hit(uid, *, grade="perfect", **options):
    m = gym.match_state()
    assert gym.hit(uid, m["id"], m["rally"], shot=m["shot"], quality=grade,
                   fast=grade == "perfect", **options) is None
    return gym.match_state()


def test_partner_history_team_up_checks_seats_and_consent():
    streams = {uid: enter(uid) for uid in (1, 2, 3, 4)}
    for invalid in (None, True, 1, 42):
        assert gym.pairs_action(1, "team_up", 0, partner=invalid) == "not_here"
    assert gym.pairs_action(1, "team_up", 0, partner=2) is None
    assert _pairs()["teams"] == [[1], []] and not _pairs()["ready"]
    for uid, stream in streams.items():
        events = [stream.get_nowait() for _ in range(stream.qsize())]
        assert [e for e in events if e["type"] == "partner"] == (
            [{"type": "partner", "from": 1, "side": 0}] if uid == 2 else [])
    assert gym.pairs_action(1, "team_up", 0, partner=3) == "pairs_stale"
    assert gym.pairs_action(2, "join_partner", 1, partner=1) == "pairs_stale"
    assert gym.pairs_action(1, "leave") is None
    assert gym.pairs_action(3, "join", 0) is None
    assert gym.pairs_action(2, "join_partner", 0, partner=1) == "pairs_stale"
    assert gym.pairs_action(2, "join_partner", 0, partner=3) is None
    assert _pairs()["teams"] == [[3, 2], []] and gym.match_state() is None


def test_partner_history_only_completed_covers(monkeypatch):
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    streams = _chemistry_match(monkeypatch)
    for uid in (3, 1, 3, 1):
        m = _link_hit(uid, lane=1)
    assert "partnerships" not in m and m["turn"] == 4
    assert gym.hit(4, m["id"], 4, shot=4) == "stale"
    _link_hit(4, lane=1, grade="save")
    _award_miss()  # Other side misses their cover.
    end = _award_events(streams[1])
    assert end["match"]["partnerships"] == [dict(best=5, drives=[0, 0], covers=[0, 1])]
    assert gym.pairs_action(1, "team_up", 0, partner=2) == "pairs_stale"
    assert _pairs()["rematch"]


@pytest.mark.parametrize("mode", ["showdown", "round_robin", "forfeit"])
def test_partner_history_belongs_to_each_lineup(monkeypatch, mode):
    for field in ("ACTION_GAP_SECONDS", "READY_SECONDS", "GAME_BREAK_SECONDS"):
        monkeypatch.setattr(gym, field, 0)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    streams = _play_pairs(round_robin=mode == "round_robin", showdown=mode == "showdown")
    for uid in (3, 2, 4, 1, 3):
        _link_hit(uid)
    if mode == "forfeit":
        assert gym.forfeit(3, gym.match_state()["id"]) is None
        assert "partnerships" not in _award_events(streams[1])["match"]
        return
    _award_miss()
    if mode == "round_robin":
        _link_hit(gym.match_state()["turn"])
        _award_miss()
    _award_miss()
    match = _award_events(streams[1])["match"]
    assert match["partnerships"][0] == dict(best=5, drives=[0, 1], covers=[0, 0])
    if mode == "round_robin":
        assert [line["best"] for line in match["partnerships"]] == [5, 1, 0]
        assert match["partnerships"][1]["drives"] == [0, 0]
    else:
        assert len(match["partnerships"]) == 1 and len(match["series"]) == 2


def test_live_footwork_diagonal_serve_and_tempo(monkeypatch):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    opening = gym.match_state()
    assert (opening["origin"], opening["lane"], opening["tempo"]) == (1, -1, 0)
    assert _link_hit(2, net=True)["target"] == "deep"
    for _ in range(9):
        state = _link_hit(gym.match_state()["turn"], grade="good")
    assert state["tempo"] == state["rally"] == 10
    drop = _link_hit(state["turn"], choice="dink", lane=1)
    assert drop["tempo"] == 5 and drop["rally"] == 11 and not drop["exposed"]
    slow = _link_hit(drop["turn"], choice="lob", lane=-1)
    assert slow["tempo"] == 2 and slow["rally"] == 12 and not slow["exposed"]
    _award_miss()
    odd = gym.match_state()
    assert (odd["origin"], odd["lane"], odd["tempo"], odd["rally"]) == (-1, 1, 0, 0)
    _award_miss()
    even = gym.match_state()
    assert even["server"] == 1 and (even["origin"], even["lane"]) == (1, -1)


@pytest.mark.parametrize("lane,stretched", [(1, True), (0, False), (-1, False)])
def test_live_footwork_same_timing_different_recovery(monkeypatch, lane, stretched):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    enter(1); enter(2)
    gym.challenge(1, 2); gym.accept(2, 1)
    opening = _link_hit(2, lane=0)
    assert opening["exposed"] == (1,)
    drive = _link_hit(1, lane=lane)
    assert drive["running"] is stretched
    assert gym.snapshot()["match"]["running"] is stretched
    reply = _link_hit(2)
    assert reply["soft_reset"] is stretched
    assert reply["style"] == ("normal" if stretched else "drive")
    assert reply["tempo"] == (0 if stretched else 3)
    assert reply["perfect"]["2"] == 2 and reply["energy"]["2"] == 4
    assert reply["rally"] == 3


def test_live_footwork_cover_and_save(monkeypatch):
    _chemistry_match(monkeypatch)
    for uid in (3, 1, 3):
        m = _link_hit(uid, lane=1)
    assert m["exposed"] == (1,) and m["receivers"] == [4, 4, 4]
    running = _link_hit(1, lane=1)
    assert running["running"] and running["turn"] == 4
    saved = _link_hit(4, grade="save", spin="top")
    assert saved["spin"] == "flat" and saved["target"] == "high"
    assert not saved["running"] and not saved["soft_reset"]
    _award_miss()
    assert not gym.match_state()["exposed"]


@pytest.mark.parametrize("mode", ["kitchen", "coop", "boss"])
def test_live_footwork_preserves_special_rules(mode):
    enter(1); enter(2)
    flags = {"coop": True, "boss": True} if mode == "boss" else {mode: True}
    assert gym.challenge(1, 2, **flags) is None
    assert gym.accept(2, 1, **flags) is None
    assert "tempo" not in gym.match_state() and "running" not in gym.match_state()


def test_live_footwork_flight_and_prediction(monkeypatch):
    import json
    from pathlib import Path
    import subprocess

    # Run the actual browser math against room snapshots, including the partner
    # switch, off-balance resets and back-to-back changes of pace.
    samples = []
    for doubles in (False, True):
        gym.reset()
        if doubles:
            _chemistry_match(monkeypatch)
        else:
            monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
            enter(1); enter(2)
            gym.challenge(1, 2); gym.accept(2, 1)
        for i in range(40):
            before = gym.match_state()
            m = _link_hit(before["turn"], lane=1 if i % 9 < 6 else -1,
                          choice={12: "dink", 25: "lob"}.get(i, "auto"), net=i % 4 == 2)
            samples.append([before, m])
    scripts = Path(__file__).resolve().parents[1] / "static" / "js"
    source = "\n".join((scripts / name).read_text() for name in ("office_court.js", "office_pickleball_spin.js"))
    subprocess.run(["node", "-e", source + """
        const assert = require("node:assert/strict");
        for (const [before, shot] of JSON.parse(require("node:fs").readFileSync(0, "utf8"))) {
          const {tempo, running, soft_reset} = shot;
          assert.deepEqual(pickleExchange(before, shot), {tempo, running, soft_reset});
          if (!shot.special && !["lob", "dink"].includes(shot.style))
            assert.equal(pickleReturn(before, "auto", shot.quality, shot.net).style, shot.style);
        }
        for (const from of ["bottom", "top"]) for (const style of ["drive", "lob", "dink"]) {
          for (const rotation of ["top", "back", "side", "flat"]) {
            const spin = pickleSpin(rotation, "perfect", 1, from, false, style === "dink");
            const f = {style, tempo:4, bounce:.74-spin.drop, from, spin, x0:19, x1:74, ground0:35, ground1:85};
            assert.equal(picklePath(f, 0).x, 19);
            assert.equal(picklePath(f, 1).x, 74);
            const ground = t => picklePath(f, t).ground;
            const b = f.bounce, dt = .0001;
            assert.ok(Math.abs((ground(b+dt)-ground(b))/(ground(b)-ground(b-dt))-spin.retention) < .001);
            assert.equal(pickleRebound(f, 0, 9), 0);
            assert.equal(pickleRebound(f, 1, 9), 9);
            for (let i=1; i<=100; i++) {
              assert.ok(ground(i/100) > ground((i-1)/100));
              assert.ok(pickleRebound(f, i/100, 9) > 0);
            }
          }
        }
    """], input=json.dumps(samples), text=True, check=True)


@pytest.mark.parametrize("aim,offset", [("wide", 1.1), ("body", .72), ("tee", .34)])
@pytest.mark.parametrize("doubles", [False, True])
def test_tactical_serve_only_before_launch(monkeypatch, aim, offset, doubles):
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    if doubles:
        _play_pairs()
    else:
        for uid in (1, 2, 5):
            enter(uid)
        gym.challenge(1, 2)
        gym.accept(2, 1)
    m = gym.match_state()
    mid = m["id"]
    assert gym.plan(5, mid, 1, aim) == "not_your_turn"
    assert gym.plan(m["turn"], mid, 1, aim) == "not_your_turn"
    assert gym.plan(1, mid, 2, aim) == "stale"
    assert gym.plan(1, mid, 1, "invalid") == "tactic"
    assert gym.plan(1, mid, 1, aim) is None
    assert gym.plan(1, mid, 1, aim) == "stale"
    chosen = gym.snapshot()["match"]
    assert chosen["lane"] == -m["origin"] * offset and chosen["serve_aim"] == aim
    assert all(m[k] == chosen[k] for k in ("server", "turn", "shot", "score", "elapsed", "stats", "energy"))
    now[0] += 2
    first = _link_hit(m["turn"], grade="good")
    assert first["origin"] == -chosen["lane"] and first["serve_aim"] is None
    if not doubles:
        assert first["exposed"] == (() if aim == "tee" else (1,))
    _award_miss()
    fresh = gym.match_state()
    assert fresh["serve_aim"] is None and fresh["lane"] == -fresh["origin"]
    now[0] += gym.READY_SECONDS - .1
    assert gym.plan(fresh["server"], mid, fresh["shot"], aim) == "stale"


@pytest.mark.parametrize("option,receivers", [("middle", [4, 4, 3]), ("line", [4, 3, 3]), ("switch", [3, 4, 4])])
@pytest.mark.parametrize("lane", [-1, 0, 1])
def test_tactical_partner_call_lasts_one_ball(monkeypatch, option, receivers, lane):
    _chemistry_match(monkeypatch)
    m = gym.match_state()
    mid = m["id"]
    for wrong in (1, 2, 3, 5):
        assert gym.plan(wrong, mid, m["shot"], option) == "not_your_turn"
    assert gym.plan(4, mid, m["shot"], option) is None
    assert gym.plan(4, mid, m["shot"], "line") == "stale"
    assert gym.match_state()["turn"] == 3 and gym.match_state()["receivers"] == m["receivers"]
    after = _link_hit(3, lane=1)
    assert after["receivers"] == receivers and after["signal"] is None
    assert after["forward"]["4"] == (option == "middle")
    assert after["guard"] == option
    assert gym.plan(4, mid, m["shot"], "line") == "stale"
    result = _link_hit(1, lane=lane)
    assert result["turn"] == receivers[lane + 1]
    assert result["guard"] is None and not result["forward"]["4"]
    assert result["receiver_net"] == (option == "middle" and lane != 1)
    if option == "middle":
        assert result["running"] == (lane == -1)
    if result["turn"] == 3:
        assert result["cover_locked"]
        assert gym.plan(4, mid, result["shot"], "line") == "stale"
        assert _link_hit(3)["receivers"] == [4, 4, 4]


@pytest.mark.parametrize("quality", ["perfect", "great", "good", "weak"])
def test_tactical_third_shot_drop(monkeypatch, quality):
    _chemistry_match(monkeypatch)
    start = gym.match_state()
    assert gym.hit(3, start["id"], 0, shot=1, choice="drop") == "tactic"
    m = _link_hit(3, lane=1)
    assert gym.hit(1, m["id"], 1, shot=2, choice="drop", powered=True) == "tactic"
    dropped = _link_hit(1, grade=quality, choice="drop", net=True)
    assert dropped["drop"] and dropped["net"] and dropped["rally"] == 2
    assert gym.hit(dropped["turn"], m["id"], 2, shot=3, choice="drop") == "tactic"
    reply = _link_hit(dropped["turn"])
    assert not reply["drop"]
    if quality in ("great", "perfect"):
        assert (dropped["style"], dropped["target"], dropped["tempo"]) == ("dink", "short", 0)
        assert reply["soft_reset"]
    else:
        assert dropped["target"] == "high" and reply["style"] == "smash"


def test_tactical_calls_exclude_coop_and_clear_on_miss(monkeypatch):
    _chemistry_match(monkeypatch)
    m = gym.match_state()
    assert gym.plan(4, m["id"], 1, "middle") is None
    _award_miss()
    assert gym.match_state()["signal"] is None and gym.match_state()["guard"] is None
    gym.reset()
    enter(1)
    enter(2)
    gym.challenge(1, 2, coop=True)
    gym.accept(2, 1, coop=True)
    m = gym.match_state()
    assert gym.plan(1, m["id"], 1, "body") == "stale"
    _link_hit(2)
    assert gym.hit(1, m["id"], 1, shot=2, choice="drop") == "tactic"


def test_tactical_calls_survive_reissued_serve():
    import asyncio

    async def play():
        streams = _play_pairs()
        mid = gym.match_state()["id"]
        assert gym.plan(1, mid, 1, "body") is None
        assert gym.plan(4, mid, 1, "switch") is None
        gym.leave(2, streams[2], reconnect=True)
        assert gym.plan(4, mid, 1, "middle") == "paused"
        enter(2)
        restored = gym.snapshot()["match"]
        assert restored["shot"] == 2 and restored["turn"] == 3
        assert (restored["serve_aim"], restored["lane"], restored["signal"]) == ("body", .72, "switch")
        assert gym.plan(1, mid, 1, "wide") == gym.plan(1, mid, 2, "wide") == "stale"
        assert gym.forfeit(2, mid) is None

    asyncio.run(play())


def test_opening_play_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    enter(101, "Mint")
    enter(102, "Pip")
    enter(103, "Sky")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        start = datetime(2026, 10, 20, tzinfo=timezone.utc)
        page.clock.install(time=start)
        page.clock.pause_at(start + timedelta(seconds=1))
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(4)
        me = int(page.locator("#gym").get_attribute("data-me"))
        assert gym.challenge(me, 101) is None and gym.accept(101, me) is None
        choices = page.locator("#gy-plan")
        expect(choices).to_be_visible()
        expect(page.locator("[data-plan=middle]")).to_be_hidden()
        expect(page.locator("#gy-hit")).to_be_hidden()
        with page.expect_response("**/office/gym/plan") as response:
            page.tap("[data-plan=tee]")
        assert response.value.ok
        expect(page.locator("[data-plan=tee]")).to_have_attribute("aria-pressed", "true")
        assert gym.match_state()["serve_aim"] == "tee"
        now[0] += 2
        page.clock.fast_forward(1800)
        expect(choices).to_be_hidden()
        expect(page.locator("#gy-flight-label")).to_have_text("Down the T")
        _link_hit(101, grade="good")
        expect(page.locator("#gy-touch-name")).to_have_text("Drop")
        page.tap('[data-choice="dink"]')
        page.tap('[data-position="net"]')
        page.clock.fast_forward(1560)  # 1540 ms including the distance from the T.
        with page.expect_response("**/office/gym/hit") as response:
            page.keyboard.press("Space")
        assert response.value.ok
        expect(page.locator("#gy-flight-label")).to_have_text("Third-shot drop")
        m = gym.match_state()
        assert m["drop"] and m["target"] == "short" and m["net"]
        assert gym.forfeit(me, m["id"]) is None
        expect(page.locator("#gy-result")).to_be_visible()
        page.locator("#gy-done").evaluate("el => el.click()")
        for side, team in enumerate(((101, 102), (103, me))):
            for uid in team:
                assert gym.pairs_action(uid, "join", side) is None
        call = _pairs()["call"]
        for uid in (101, 102, 103, me):
            assert gym.pairs_action(uid, "ready", call=call) is None
        expect(page.locator("[data-plan=middle]")).to_be_visible()
        expect(page.locator("[data-plan=tee]")).to_be_hidden()
        for width, height in ((320, 568), (844, 390), (390, 844)):
            page.set_viewport_size({"width": width, "height": height})
            assert choices.evaluate("""el => Array.from(el.children).filter(b => !b.hidden).every(b => {
                const r = b.getBoundingClientRect();
                return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight &&
                  r.height >= 44 && b.scrollWidth <= b.clientWidth;
            })""")
        with page.expect_response("**/office/gym/plan") as response:
            page.tap("[data-plan=middle]")
        assert response.value.ok
        expect(page.locator("[data-plan=middle]")).to_have_attribute("aria-pressed", "true")
        now[0] += 2
        page.clock.fast_forward(1800)
        assert _link_hit(103, lane=1)["guard"] == "middle"
        expect(choices).to_be_hidden()
        assert _link_hit(101, lane=0)["turn"] == me
        expect(page.locator("#gy-hit")).to_be_enabled()
        expect(page.locator("#gy-hit")).to_be_visible()
        expect(page.locator("#gy-on-air")).to_have_text("Your shot")
        assert not errors
        browser.close()


def test_live_footwork_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    enter(101, "Mint")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 10, 20, 4, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.clock.pause_at(now + timedelta(seconds=1))
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(2)
        me = int(page.locator("#gym").get_attribute("data-me"))
        assert gym.challenge(101, me) is None and gym.accept(me, 101) is None
        panel = page.locator("#gy-court-panel")
        expect(panel).to_have_attribute("data-flight", "serve")
        player = page.locator("#gy-player-bottom")
        assert player.evaluate("el => parseFloat(el.style.left)") > 50
        page.clock.fast_forward(80)
        assert player.evaluate("el => parseFloat(el.style.top)") < 77
        page.clock.fast_forward(1500)
        with page.expect_response("**/office/gym/hit") as reply:
            page.keyboard.press("Space")
        assert reply.value.ok
        expect(page.locator("#gy-rally")).to_have_text("1")
        page.clock.fast_forward(1300)
        assert _link_hit(101, lane=1)["running"]
        expect(panel).to_have_attribute("data-reach", "left")
        expect(page.locator("#gy-reach")).to_be_visible()
        page.clock.fast_forward(1020)
        assert player.evaluate("el => parseFloat(el.style.rotate)") < -3
        page.locator("#gy-audio").evaluate("el => el.click()")
        expect(page.locator("#gy-audio")).to_have_attribute("aria-pressed", "false")
        page.clock.fast_forward(240)
        with page.expect_response("**/office/gym/hit") as reply:
            page.keyboard.press("Space")
        assert reply.value.ok
        expect(page.locator("#gy-flight-label")).to_have_text("Soft reset")
        expect(page.locator("#gy-rally")).to_have_text("3")
        assert gym.match_state()["soft_reset"]
        _award_miss()
        expect(page.locator("#gy-skip")).to_be_visible()
        page.locator("#gy-skip").evaluate("el => el.click()")
        expect(page.locator("#gy-result")).to_be_visible()
        expect(page.locator("#gy-coach-detail")).to_contain_text("Soft reset · Center · Perfect")
        page.emulate_media(reduced_motion="reduce")
        page.locator("#gy-replay-best").evaluate("el => el.click()")
        page.locator("#gy-replay-toggle").evaluate("el => el.click()")
        for _ in range(2):
            page.locator("#gy-replay-next").evaluate("el => el.click()")
        expect(page.locator("#gy-reach")).to_be_visible()
        assert player.evaluate("el => !el.style.rotate")
        page.locator("#gy-replay-next").evaluate("el => el.click()")
        expect(page.locator("#gy-flight-label")).to_have_text("Soft reset")
        expect(page.locator("#gy-reach")).to_be_hidden()
        # A pattern of recorded misses earns a tip. A new match clears it.
        page.evaluate("""() => {
          const coach = pickleCoach({}, () => {});
          const feed = {from:"top", rally:2, style:"drive", running:true};
          coach.record(null, feed);
          coach.record(null, feed);
          coach.report({attempts:2});
          window.testCoach = coach;
        }""")
        expect(page.locator("#gy-coach-focus")).to_have_text("Buy time to recover")
        page.evaluate("() => { testCoach.reset(); testCoach.report({attempts:0}); }")
        expect(page.locator("#gy-coach-focus")).to_have_text("Find the gold window")
        assert not errors
        browser.close()


def test_live_doubles_chemistry_needs_both_partners_and_resets_partial(monkeypatch):
    _chemistry_match(monkeypatch)
    first = _link_hit(3, lane=1)
    assert first["chemistry"]["3"]["links"] == (3,)
    _link_hit(1, lane=1)
    repeated = _link_hit(3, lane=1)
    assert repeated["chemistry"]["3"]["links"] == (3,)
    _link_hit(1)
    broken = _link_hit(4, grade="great")
    assert broken["chemistry"]["3"]["links"] == ()
    assert broken["chemistry"]["1"]["links"] == (1,)
    assert gym.miss(2, broken["id"], 5, shot=6) is None
    assert gym.match_state()["chemistry"]["1"]["links"] == ()
    assert first["chemistry"]["1"]["links"] == ()  # published snapshots stay unchanged


def test_live_doubles_chemistry_banked_drive_and_independent_meters(monkeypatch):
    _chemistry_match(monkeypatch)
    for uid in (3, 2, 4, 1):
        full = _link_hit(uid)
    meters = full["chemistry"]
    assert meters["3"]["links"] == (3, 4) and meters["1"]["links"] == (2, 1)
    mid = full["id"]
    assert gym.hit(5, mid, 4, shot=5) == "not_your_turn"
    assert gym.hit(3, mid, 4, shot=4) == "stale"
    assert gym.hit(3, mid, 4, shot=5, powered=True) == "tactic"
    assert gym.match_state()["chemistry"] == meters
    drive = _link_hit(3, grade="good", spin="side")
    assert (drive["style"], drive["special"], drive["spin"]) == ("drive", "sync", "side")
    assert drive["energy"]["3"] == 3 and drive["stats"]["3"]["drive"] == 2
    assert drive["chemistry"]["3"] == {"links": (), "drives": 1}
    assert gym.hit(3, mid, 4, shot=5) == "not_your_turn"
    assert gym.miss(2, mid, 5, shot=6) is None
    serve = gym.match_state()
    assert serve["special"] is None and serve["chemistry"]["1"] == meters["1"]
    assert _link_hit(2)["special"] == "sync"
    assert meters["3"]["drives"] == 0
    assert gym.forfeit(1, mid) is None
    assert gym.challenge(1, 2) is None and gym.accept(2, 1) is None
    assert "chemistry" not in gym.match_state()


def test_live_doubles_chemistry_preserves_specials_smashes_and_soft_shots(monkeypatch):
    _chemistry_match(monkeypatch)
    for uid in (3, 2, 4, 1):
        full = _link_hit(uid)
    assert _link_hit(3, choice="dink")["style"] == "dink"
    assert _link_hit(2, choice="lob")["target"] == "high"
    assert _link_hit(4)["style"] == "smash"
    assert _link_hit(1, grade="save")["special"] is None
    assert _link_hit(3)["style"] == "smash"
    assert _link_hit(2, choice="dink")["style"] == "dink"
    assert _link_hit(4, grade="weak")["chemistry"] == full["chemistry"]
    assert _link_hit(1)["style"] == "smash"
    assert _link_hit(3, choice="dink")["energy"]["3"] == 6
    assert _link_hit(2, choice="dink")["style"] == "dink"
    assert _link_hit(4, powered=True)["special"] == "comet"
    assert _link_hit(1)["special"] == "sync"
    assert _link_hit(3)["special"] == "sync"


def test_live_doubles_chemistry_survives_reconnect(monkeypatch):
    import asyncio

    async def play():
        streams = _chemistry_match(monkeypatch)
        for uid in (3, 2, 4, 1):
            m = _link_hit(uid)
        gym.leave(3, streams[3], reconnect=True)
        assert gym.hit(3, m["id"], 4, shot=5) == "paused"
        enter(3)
        assert gym.snapshot()["match"]["chemistry"] == m["chemistry"]
        assert gym.hit(3, m["id"], 4, shot=5) == "stale"
        drive = _link_hit(3)
        assert drive["special"] == "sync"
        gym.leave(2, streams[2], reconnect=True)
        enter(2)
        resumed = gym.match_state()
        assert resumed["special"] == "sync" and resumed["chemistry"] == drive["chemistry"]
        assert gym.forfeit(2, m["id"]) is None

    asyncio.run(play())


def test_live_doubles_chemistry_on_phone_and_spectator_replay(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = gym_server
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for cookie in cookies[:2]:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                      has_touch=True, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.clock.install()  # Schedule contact frames even with several active courts.
            page.goto(origin + "/office/gym")
            pages.append(page)
        player, watcher = pages
        expect(player.locator("#gy-people li")).to_have_count(2)
        me = int(player.locator("#gym").get_attribute("data-me"))
        for uid in (501, 502, 503):
            enter(uid)
        lineup = [501, 502, me, 503]
        for i, uid in enumerate(lineup):
            assert gym.pairs_action(uid, "join", i // 2) is None
        for uid in lineup:
            assert gym.pairs_action(uid, "ready", call=_pairs()["call"]) is None
        expect(player.locator("#gy-live")).to_be_visible()
        for uid in (me, 502, 503, 501):
            _link_hit(uid)
        expect(player.locator("#gy-chem-bottom")).to_have_attribute("aria-valuenow", "2")
        expect(player.locator("#gy-hit")).to_have_text("Sync")
        player.wait_for_function("""() => {
            if (!document.querySelector('.gy-ready.gy-sync-ready')) return false;
            document.querySelector('#gy-hit').click();
            return true;
        }""", timeout=5000)
        for page in pages:
            expect(page.locator("#gy-flight-label")).to_have_text("Sync Drive")
            expect(page.locator("#gy-chem-bottom")).to_have_attribute("aria-valuenow", "0")
            expect(page.locator("#gy-chem-top")).to_have_attribute("aria-valuenow", "2")
            expect(page.locator("#gy-trail")).to_be_hidden()
        m = gym.match_state()
        assert m["special"] == "sync" and gym.miss(502, m["id"], 5, shot=6) is None
        expect(player.locator("[data-stat=sync] b")).to_have_text(["0", "1"])
        expect(player.locator("[data-stat=total] b")).to_have_text(["2", "3"])
        expect(watcher.locator("#gy-chem-top")).to_be_hidden()
        watcher.tap("#gy-replay-last")
        expect(watcher.locator("#gy-court-panel")).to_have_attribute("data-special", "sync")
        watcher.tap("#gy-skip")
        watcher.tap("#gy-replay-best")
        watcher.tap("#gy-replay-toggle")
        for _ in range(5):
            watcher.tap("#gy-replay-next")
        expect(watcher.locator("#gy-court-panel")).to_have_attribute("data-special", "sync")
        seats = watcher.locator("#gy-court .gy-player")
        positions = "els => els.map(el => [el.style.left, el.style.top, el.style.transform])"
        at_contact = seats.evaluate_all(positions)
        assert len(at_contact) == 4
        watcher.tap("#gy-replay-prev")
        assert seats.evaluate_all(positions) != at_contact
        watcher.tap("#gy-replay-next")
        assert seats.evaluate_all(positions) == at_contact
        watcher.tap("#gy-practice-shot")
        expect(watcher.locator("#gy-window")).to_be_visible()
        watcher.wait_for_function("""() => {
            if (!document.querySelector(".gy-perfect")) return false;
            document.querySelector("#gy-right").click();
            return true;
        }""")
        expect(watcher.locator("#gy-shot-new")).to_have_text("Perfect · Right")
        watcher.tap("#gy-shot-back")
        assert seats.evaluate_all(positions) == at_contact
        watcher.keyboard.press("Escape")
        expect(watcher.locator("#gy-replay-best")).to_be_focused()
        player.tap("#gy-coach-open")
        expect(player.locator("#gy-coach-detail")).to_contain_text("Sync Drive")
        assert not errors
        browser.close()


def test_doubles_showdown_locks_format_until_lineup_empties(monkeypatch):
    now = [10.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    for uid in range(1, 5):
        enter(uid)
    assert gym.pairs_action(1, "join", 0, showdown=1) == "kind"
    assert gym.pairs_action(1, "join", 0, showdown=True) is None
    assert gym.pairs_action(2, "join", 0) == "pairs_stale"
    assert gym.pairs_action(1, "join", 1) == "pairs_stale"
    for uid in (2, 3, 4):
        assert gym.pairs_action(uid, "join", (uid-1)//2, showdown=True) is None
    call = _pairs()["call"]
    assert gym.pairs_action(2, "ready", call=call) == "pairs_stale"
    assert _pairs()["showdown"] and not _pairs()["ready"]
    assert gym.pairs_action(2, "ready", call=call, showdown=True) is None
    now[0] += 31
    assert gym.pairs_action(4, "ready", call=call, showdown=True) == "pairs_stale"
    assert _pairs()["showdown"] and _pairs()["teams"] == [[2], []]
    assert gym.pairs_action(2, "leave") is None
    assert not _pairs()["showdown"]
    assert gym.pairs_action(1, "join", 0) is None
    assert gym.pairs_action(2, "join", 0, showdown=True) == "pairs_stale"


@pytest.mark.parametrize("winners", [(1, 1), (3, 3), (1, 3, 1), (3, 1, 3)])
def test_doubles_showdown_opening_serve_and_single_result(monkeypatch, winners):
    now = [1.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    observer = _play_pairs(showdown=True)[5]
    initial = gym.match_state()
    assert not _pairs()["showdown"]
    mid = initial["id"]
    for i, winner in enumerate(winners):
        m = gym.match_state()
        assert m["id"] == mid and m["teams"] == ((1, 2), (3, 4)) and len(m["series"]) == i
        assert (m["server"], m["turn"]) == ((3, 1) if i == 1 else (1, 3))
        assert m["score"] == m["deficit"] == {"1": 0, "3": 0}
        assert m["energy"] == dict.fromkeys("1234", 0)
        assert all(not meter["links"] for meter in m["chemistry"].values())
        assert gym.miss(m["turn"], mid, 0, shot=m["shot"]) == "too_fast"
        assert gym.hit(m["turn"], mid, 0, shot=m["shot"] - 1) == "stale"
        assert gym.pairs_action(5, "join", 0) == "court_busy"
        for _ in range(5):
            now[0] += 5
            m = gym.match_state()
            if m["turn"] in (winner, winner + 1):
                m = _link_hit(m["turn"])
            assert gym.miss(m["turn"], mid, m["rally"], shot=m["shot"]) is None
    assert not gym.match_state() and initial["series"] == []
    events = [observer.get_nowait() for _ in range(observer.qsize())]
    end, = [e for e in events if e["type"] == "match_end"]
    assert end["winner"] == winners[-1] and end["reason"] == "points"
    assert end["match"]["series"] == [{str(w): 5, str(4-w): 0} for w in winners]
    assert sum(end["match"]["misses"].values()) == 5 * len(winners)


def test_doubles_showdown_resets_charges_and_keeps_stats_on_reconnect(monkeypatch):
    import asyncio

    async def play():
        monkeypatch.setattr(gym, "WIN_POINTS", 1)
        monkeypatch.setattr(gym, "READY_SECONDS", 0)
        monkeypatch.setattr(gym, "GAME_BREAK_SECONDS", 0)
        monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
        streams = _play_pairs(showdown=True)
        for uid in (3, 2, 4, 1, 3):
            shot = _link_hit(uid)
        assert shot["special"] == "sync" and shot["chemistry"]["1"]["links"] == (2, 1)
        mid = shot["id"]
        assert gym.miss(2, mid, 5, shot=shot["shot"]) is None
        next_game = gym.match_state()
        gym.leave(4, streams[4], reconnect=True)
        assert gym.miss(1, mid, 0, shot=next_game["shot"]) == "paused"
        enter(4)
        m = gym.snapshot()["match"]
        assert m["series"] == [{"1": 0, "3": 1}]
        assert m["chemistry"] == {"1": dict(links=(), drives=0), "3": dict(links=(), drives=1)}
        assert m["stats"] == shot["stats"] and m["longest"] == 5 and m["misses"]["2"] == 1
        assert m["energy"] == dict.fromkeys("1234", 0)
        assert gym.miss(1, mid, 0, shot=next_game["shot"]) == "stale"
        assert gym.forfeit(4, mid) is None
        observer = streams[5]
        end = [observer.get_nowait() for _ in range(observer.qsize())][-1]
        assert end["winner"] == 1 and end["reason"] == "forfeit" and end["match"]["series"] == m["series"]
        assert gym.match_state() is None

    asyncio.run(play())


def _finish_pairs_for_vote(monkeypatch, showdown=False):
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "GAME_BREAK_SECONDS", 0)
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    streams = _play_pairs(showdown=showdown)
    for _ in range(3 if showdown else 1):
        m = gym.match_state()
        assert gym.miss(m["turn"], m["id"], 0, shot=m["shot"]) is None
    assert gym.match_state() is None
    return streams, m, _pairs()["rematch"]


@pytest.mark.parametrize("choice", ["either", "keep", "shuffle"])
def test_doubles_rematch_flexible_votes(monkeypatch, choice):
    _, _, ballot = _finish_pairs_for_vote(monkeypatch, showdown=True)
    call = ballot["call"]
    assert gym.pairs_action(5, "either", call=call) == "pairs_stale"
    for uid in (1, 2, 3):
        assert gym.pairs_action(uid, "either", call=call) is None
    assert gym.match_state() is None
    assert gym.pairs_action(4, choice, call=call) is None
    fresh = gym.match_state()
    assert fresh["teams"] == ballot["shuffle" if choice == "shuffle" else "keep"]
    assert fresh["series"] == [] and fresh["receivers"][2] == fresh["server"]


def test_doubles_rematch_split_requires_consent(monkeypatch):
    _, _, ballot = _finish_pairs_for_vote(monkeypatch)
    call = ballot["call"]
    for uid, vote in enumerate(("keep", "shuffle", "either", "either"), 1):
        assert gym.pairs_action(uid, vote, call=call) is None
    assert gym.match_state() is None
    assert gym.pairs_action(3, "undo", call=call) is None
    assert gym.pairs_action(1, "either", call=call) is None
    assert gym.match_state() is None
    assert gym.pairs_action(3, "either", call=call) is None
    assert gym.match_state()["teams"] == ballot["shuffle"]


@pytest.mark.parametrize("choice,showdown", [("keep", False), ("shuffle", False), ("keep", True), ("shuffle", True)])
def test_doubles_rematch_needs_four_matching_votes(monkeypatch, choice, showdown):
    streams, old, ballot = _finish_pairs_for_vote(monkeypatch, showdown)
    call = ballot["call"]
    assert ballot["keep"] == old["teams"] and ballot["showdown"] is showdown
    assert sorted(sum(ballot["shuffle"], ())) == [1, 2, 3, 4]
    assert all(len(set(team) & {1, 2}) == 1 for team in ballot["shuffle"])
    assert gym.pairs_action(5, choice, call=call) == "pairs_stale"
    assert gym.pairs_action(2, choice, call="wrong") == "pairs_stale"
    other = "keep" if choice == "shuffle" else "shuffle"
    for uid in (1, 1, 2, 3):
        assert gym.pairs_action(uid, choice, call=call) is None
    assert gym.pairs_action(4, other, call=call) is None
    assert gym.match_state() is None and not ballot["votes"]
    assert _pairs()["rematch"]["votes"]["4"] == other
    assert gym.pairs_action(4, "undo", call=call) is None
    assert len(_pairs()["rematch"]["votes"]) == 3
    assert gym.pairs_action(4, choice, call=call) is None
    new = gym.match_state()
    assert new["teams"] == ballot[choice] and new["id"] != old["id"]
    assert ("series" in new) == showdown and not new.get("series")
    assert new["shot"] == 1 and not any(new["score"].values()) and not _pairs()["rematch"]
    assert gym.pairs_action(4, choice, call=call) == "in_match"
    assert gym.miss(new["turn"], new["id"], 0, shot=1) is None
    if showdown:
        assert gym.forfeit(2, new["id"]) is None and not _pairs()["rematch"]
    else:
        fresh = _pairs()["rematch"]
        assert fresh["call"] != call and fresh["votes"] == {}
        assert gym.pairs_action(2, "pass", call=call) == "pairs_stale"
        gym._pairs.expire_vote(call)
        assert _pairs()["rematch"]["call"] == fresh["call"]
    observer = streams[5]
    events = [observer.get_nowait() for _ in range(observer.qsize())]
    assert sum(e["type"] == "match" for e in events) == 2


@pytest.mark.parametrize("exit_action", ["pass", "timeout", "leave", "activity", "king", "draw", "join", "singles"])
def test_doubles_rematch_does_not_reserve_the_court(monkeypatch, exit_action):
    now = [20.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    streams, _, ballot = _finish_pairs_for_vote(monkeypatch)
    call = ballot["call"]
    for uid in (1, 2, 3):
        assert gym.pairs_action(uid, "keep", call=call) is None
    if exit_action == "pass":
        assert gym.pairs_action(4, "pass", call=call) is None
    elif exit_action == "timeout":
        now[0] += gym.REMATCH_SECONDS
        assert gym.pairs_action(4, "keep", call=call) == "pairs_stale"
    elif exit_action == "leave":
        gym.leave(2, streams[2])
    elif exit_action == "activity":
        assert gym.set_activity(3, "court") is None
    elif exit_action == "king":
        assert gym.king_action(2, "join") is None
    elif exit_action == "draw":
        assert _entry(2) is None
    elif exit_action == "join":
        assert gym.pairs_action(5, "join", 1) is None
        assert _pairs()["teams"] == [[], [5]]
    else:
        enter(6)
        assert gym.challenge(5, 6) is None and gym.accept(6, 5) is None
        assert "teams" not in gym.match_state()
    assert not _pairs()["rematch"]
    assert gym.pairs_action(4, "keep", call=call) is not None
    assert gym.match_state() is None or exit_action == "singles"


@pytest.mark.parametrize("departed", [1, 2, 3, 4])
def test_find_fourth_preserves_positions_and_requires_fresh_consent(monkeypatch, departed):
    streams, _, vote = _finish_pairs_for_vote(monkeypatch, showdown=True)
    trio = [uid for uid in range(1, 5) if uid != departed]
    for uid in trio:
        assert gym.pairs_action(uid, "keep", call=vote["call"]) is None
    gym.leave(departed, streams[departed])
    offer = _pairs()["refill"]
    assert offer["showdown"] and not offer["joined"] and not _pairs()["ready"]
    assert not _pairs()["rematch"] and _pairs()["teams"] == [[], []]
    call = offer["call"]
    assert gym.pairs_action(5, "refill", call=call) == "pairs_stale"
    assert gym.pairs_action(trio[0], "refill", call=vote["call"]) == "pairs_stale"
    assert gym.pairs_action(trio[0], "refill", call=call) is None
    assert gym.pairs_action(5, "refill", call=call) is None
    enter(6)
    assert gym.pairs_action(6, "refill", call=call) == "pairs_stale"
    assert gym.pairs_action(5, "unjoin", call=call) is None
    assert _pairs()["refill"]["joined"] == [trio[0]]
    for uid in (trio[1], 6, trio[2]):
        assert gym.pairs_action(uid, "refill", call=call) is None
    ready = _pairs()["call"]
    slots = [6 if uid == departed else uid for uid in range(1, 5)]
    assert _pairs()["teams"] == [slots[:2], slots[2:]]
    assert not _pairs()["refill"] and ready != call and not _pairs()["ready"]
    assert gym.pairs_action(6, "ready", call=call, showdown=True) == "pairs_stale"
    assert gym.pairs_action(6, "ready", call=ready) == "pairs_stale"
    for uid in slots:
        assert gym.match_state() is None
        assert gym.pairs_action(uid, "ready", call=ready, showdown=True) is None
    assert gym.match_state()["teams"] == (tuple(slots[:2]), tuple(slots[2:]))
    assert gym.match_state()["series"] == []


@pytest.mark.parametrize("change", ["time", "leave", "singles", "lineup", "workout"])
def test_find_fourth_never_reserves_court_or_reuses_offer(monkeypatch, change):
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    streams = _play_pairs(classic=True)
    assert gym.forfeit(2, gym.match_state()["id"]) is None
    offer = _pairs()["refill"]
    assert offer["classic"] and offer["original"] == (1, None, 3, 4)
    call = offer["call"]
    for uid in (1, 3):
        assert gym.pairs_action(uid, "refill", call=call) is None
    if change == "time":
        now[0] += gym.REMATCH_SECONDS
    elif change == "leave":
        gym.leave(4, streams[4])
    elif change == "singles":
        enter(6)
        assert gym.challenge(5, 6) is None and gym.accept(6, 5) is None
    elif change == "lineup":
        assert gym.pairs_action(5, "join", 0) is None
        assert _pairs()["teams"] == [[5], []] and not _pairs()["classic"]
    else:
        assert gym.set_activity(4, "court") is None
    expected = "in_match" if change == "singles" else "pairs_stale"
    assert gym.pairs_action(5, "refill", call=call) == expected
    assert not _pairs()["refill"] and not _pairs()["call"]


def test_find_fourth_reopens_vacancy_then_expires(monkeypatch):
    import asyncio

    async def play():
        streams, _, ballot = _finish_pairs_for_vote(monkeypatch)
        monkeypatch.setattr(gym, "REMATCH_SECONDS", .1)
        assert gym.pairs_action(1, "pass", call=ballot["call"]) is None
        call = _pairs()["refill"]["call"]
        for uid in (2, 3, 5):
            assert gym.pairs_action(uid, "refill", call=call) is None
        gym.leave(5, streams[5])
        assert _pairs()["refill"]["fourth"] is None
        assert _pairs()["refill"]["joined"] == [2, 3]
        observer = streams[2]
        while not observer.empty():
            observer.get_nowait()
        expired = await asyncio.wait_for(observer.get(), timeout=2)
        assert expired["type"] == "pairs" and expired["pairs"]["refill"] is None
        assert gym.pairs_action(4, "refill", call=call) == "pairs_stale"
        assert not any(_pairs()["teams"])

    asyncio.run(play())


def test_doubles_rematch_expires_without_another_request(monkeypatch):
    import asyncio

    async def play():
        monkeypatch.setattr(gym, "REMATCH_SECONDS", .05)
        streams, _, ballot = _finish_pairs_for_vote(monkeypatch)
        # Closing a duplicate tab keeps the original player's seat.
        extra = enter(2)
        gym.leave(2, extra)
        assert _pairs()["rematch"]["call"] == ballot["call"]
        observer = streams[5]
        while observer.get_nowait()["type"] != "match_end":
            pass
        expired = await asyncio.wait_for(observer.get(), timeout=2)
        assert expired["type"] == "pairs" and not expired["pairs"]["rematch"]
        assert gym.match_state() is None
        assert gym.pairs_action(1, "join", 0) is None

    asyncio.run(play())


def test_round_robin_requires_matching_format():
    _join_pairs(round_robin=True)
    ballot = _pairs()
    assert ballot["round_robin"] and not ballot["showdown"]
    for flags in (dict(round_robin=1), dict(round_robin=True, showdown=True)):
        assert gym.pairs_action(1, "ready", call=ballot["call"], **flags) == "kind"
    assert gym.pairs_action(1, "ready", call=ballot["call"]) == "pairs_stale"
    assert gym.pairs_action(1, "ready", call=ballot["call"], showdown=True) == "pairs_stale"
    assert not _pairs()["ready"]


def _rotation_point(side):
    m = gym.match_state()
    if m["turn"] in m["teams"][side]:
        m = _link_hit(m["turn"])
    assert gym.miss(m["turn"], m["id"], m["rally"], shot=m["shot"]) is None


@pytest.mark.parametrize("scores,leaders", [
    ([(5, 2), (5, 4), (5, 1)], [2]),  # three players on two wins
    ([(5, 1), (5, 4), (5, 4)], [1, 2]),
    ([(5, 0), (5, 0), (5, 0)], [1, 2, 3]),
    ([(5, 4), (5, 4), (4, 5)], [1]),
])
def test_round_robin_rotations_standings_and_rematch(monkeypatch, scores, leaders):
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "GAME_BREAK_SECONDS", 0)
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    observer = _play_pairs(round_robin=True)[5]
    first = gym.match_state()
    partners = set()
    for game, (left, right) in enumerate(scores):
        m = gym.match_state()
        assert m["id"] == first["id"] and m["server"] == (1, 4, 3)[game]
        assert m["shot"] > sum(sum(s) for s in scores[:game]) and m["rally"] == 0
        assert len(m["rotation"]["games"]) == game
        assert not any(m["energy"].values()) and not any(m["forward"].values())
        assert all(not meter["links"] for meter in m["chemistry"].values())
        assert gym.miss(m["turn"], m["id"], 0, shot=m["shot"] - 1) == "stale"
        assert gym.challenge(5, 1) == "court_busy"
        partners.update(frozenset(team) for team in m["teams"])
        for _ in range(min(left, right)):
            _rotation_point(int(left > right))
        for _ in range(5):
            _rotation_point(int(right > left))
    assert len(partners) == 6 and gym.match_state() is None and not first["rotation"]["games"]
    events = [observer.get_nowait() for _ in range(observer.qsize())]
    end, = [e for e in events if e["type"] == "match_end"]
    rotation = end["match"]["rotation"]
    assert [game["scores"] for game in rotation["games"]] == scores
    rows = rotation["standings"]
    assert [r["id"] for r in rows if r["rank"] == 1] == leaders
    assert sum(r["wins"] for r in rows) == 6 and sum(r["diff"] for r in rows) == 0
    assert end["winner"] == (leaders[0] if len(leaders) == 1 else None)
    if leaders == [2]:
        assert [(r["id"], r["wins"], r["diff"]) for r in rows] == [(2, 2, 6), (3, 2, 2), (1, 2, 0), (4, 0, -8)]
    offer = _pairs()["rematch"]
    assert offer["round_robin"] and not offer["showdown"]
    for uid in range(1, 5):
        assert gym.pairs_action(uid, "shuffle", call=offer["call"]) is None
    fresh = gym.match_state()
    assert fresh["teams"] == offer["shuffle"] and not fresh["rotation"]["games"] and fresh["id"] != first["id"]


def test_round_robin_reconnect_between_games_and_forfeit(monkeypatch):
    import asyncio

    async def play():
        now = [10.]
        monkeypatch.setattr(gym, "_now", lambda: now[0])
        streams = _play_pairs(round_robin=True)
        for _ in range(5):
            now[0] += 5
            _rotation_point(0)
        m = gym.match_state()
        mid = m["id"]
        assert gym.miss(m["turn"], mid, 0, shot=m["shot"]) == "too_fast"
        gym.leave(2, streams[2], reconnect=True)
        assert gym.miss(m["turn"], mid, 0, shot=m["shot"]) == "paused"
        enter(2)
        after = gym.snapshot()["match"]
        assert after["teams"] == ((1, 3), (4, 2)) and after["rotation"] == m["rotation"]
        assert gym.miss(m["turn"], mid, 0, shot=m["shot"]) == "stale"
        assert gym.forfeit(2, mid) is None and not _pairs()["rematch"]
        end = [streams[5].get_nowait() for _ in range(streams[5].qsize())][-1]
        assert end["reason"] == "forfeit" and end["winner"] is None
        assert len(end["match"]["rotation"]["games"]) == 1

    asyncio.run(play())


def test_round_robin_on_phones(gym_server, app_mod, monkeypatch):
    from playwright.sync_api import sync_playwright, expect
    origin, cookies = _pairs_cookies(gym_server, app_mod)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for i, cookie in enumerate(cookies):
            page = _doubles_phone(browser, cookie, origin, errors)
            pages.append(page)
            if i < 4:
                page.tap("#gy-challenge")
                page.tap("#gy-pairs-open")
                if not i:
                    page.tap("#gy-round-robin")
                expect(page.locator("#gy-round-robin")).to_have_attribute("aria-pressed", "true")
                page.tap(f"[data-pair-side='{i//2}']")
                expect(page.locator("#gy-pairs-leave")).to_be_visible()
        a, b, c, d, watcher = pages
        for player in (c, b):
            _arm_live_shots(player, "gy-hit", 1)
        for page in pages[:4]:
            page.tap("#gy-pairs-ready")
        expect(watcher.locator("#gy-games")).to_have_text("Game 1/3")
        expect(a.locator("#gy-player-partner")).to_have_attribute("data-art", "rabbit")
        for rally, player in enumerate((c, b)):
            player.wait_for_function("() => window.taps.length === 1 || !document.querySelector('#gy-result').hidden", timeout=7000)
            assert player.evaluate("window.taps") == [{"rally": rally, "cue": "Your shot"}]
        expect(a.locator("#gy-games")).to_have_text("Game 2/3", timeout=8000)
        expect(a.locator("#gy-status")).to_contain_text("Sprig")
        expect(a.locator("#gy-player-partner")).to_have_attribute("data-art", "other")
        expect(b.locator("#gy-on-air")).to_have_text("GAME POINT")
        expect(b.locator("#gy-games")).to_have_text("Game 3/3", timeout=9000)
        expect(watcher.locator("#gy-games")).to_have_text("Game 3/3")
        expect(b.locator("#gy-standings")).to_be_visible(timeout=9000)
        expect(b.locator("#gy-result")).to_have_attribute("data-victory", "title")
        expect(b.locator("#gy-standings .gy-leader td")).to_have_text(["1", "You", "1–0", "1–0", "1–0", "3", "+3"])
        for page in (a, c, d, watcher):
            expect(page.locator("#gy-winner")).to_have_text("Clover wins!")
            expect(page.locator("#gy-victory")).to_be_hidden()
        expect(b.locator("[data-record=wins]")).to_have_text("1")
        expect(c.locator("[data-record=wins]")).to_have_text("0")
        expect(watcher.locator("#gy-award")).to_be_hidden()
        a.tap("#gy-replay-best")
        expect(a.locator("#gy-player-partner")).to_have_attribute("data-art", "rabbit")
        a.tap("#gy-skip")
        expect(a.locator("#gy-player-partner")).to_have_attribute("data-art", "other")
        b.tap("#gy-pairs-next")
        expect(b.locator("#gy-vote-format")).to_have_text("Round Robin")
        assert not errors
        browser.close()


def _award_events(stream):
    events = [stream.get_nowait() for _ in range(stream.qsize())]
    assert all("awards" not in ev.get("match", {}) for ev in events if ev["type"] != "match_end")
    end, = [ev for ev in events if ev["type"] == "match_end"]
    return end


def _award_miss():
    m = gym.match_state()
    assert gym.miss(m["turn"], m["id"], m["rally"], shot=m["shot"]) is None


def _award_match(monkeypatch, goal=1, **flags):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "GAME_BREAK_SECONDS", 0)
    monkeypatch.setattr(gym, "WIN_POINTS", goal)
    streams = [enter(uid) for uid in (1, 2, 3)]
    assert gym.challenge(1, 2, **flags) is None
    assert gym.accept(2, 1, **flags) is None
    return streams


def test_classic_requires_matching_consent_and_launch():
    enter(1)
    enter(2)
    assert gym.challenge(1, 2, classic=1) == "kind"
    assert gym.challenge(1, 2, classic=True, clutch=True) == "kind"
    assert gym.challenge(1, 2, classic=True) is None
    assert gym.accept(2, 1) == "no_invite"
    assert gym.pairs_action(1, "join", 0, showdown=True, classic=True) == "kind"
    assert gym.accept(2, 1, classic=True) is None
    m = gym.match_state()
    assert gym.miss(2, m["id"], 0, shot=m["shot"]) == "too_fast"


def test_classic_singles_side_out_deuce_and_faults(monkeypatch):
    stream, *_ = _award_match(monkeypatch, classic=True)
    m = _link_hit(2, grade="weak", lane=1)
    assert m["score"] == {"1": 1, "2": 0} and m["origin"] == -1
    assert m["last"] == dict(reason="out", lane=1, loser=2, shot=1, scored=True, change=None)
    assert gym.hit(2, m["id"], 0, shot=1) == "stale"
    assert not any(m["stats"]["2"].values())
    _link_hit(2, lane=1)
    m = _link_hit(1, grade="weak", choice="drop")
    assert m["last"]["reason"] == "net" and not m["last"]["scored"]
    assert m["server"] == 2 and m["origin"] == 1 and m["score"]["2"] == 0
    for _ in range(10):
        _award_miss()
    _link_hit(1, grade="weak")  # safe down the middle
    _award_miss()
    for _ in range(10):
        _award_miss()
    assert gym.match_state()["score"] == {"1": 11, "2": 10}
    assert _link_hit(2, grade="weak", choice="dink") is None
    done = _award_events(stream)["match"]
    assert done["score"] == {"1": 12, "2": 10}
    assert done["tactics"]["1"]["left"] == done["tactics"]["1"]["net"] == 1
    assert done["tactics"]["2"]["out"] == 1 and done["last"]["reason"] == "net"


def test_quick_play_keeps_weak_shots_in_play(monkeypatch):
    _award_match(monkeypatch)
    m = _link_hit(2, grade="weak", lane=-1)
    assert m["rally"] == 1 and m["turn"] == 1
    m = _link_hit(1, grade="weak", choice="drop")
    assert m["target"] == "high" and m["rally"] == 2 and not m["cord"]


def test_classic_doubles_reconnect_on_second_serve(monkeypatch):
    import asyncio

    async def play():
        monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
        monkeypatch.setattr(gym, "READY_SECONDS", 0)
        streams = _play_pairs(classic=True)
        for server in (2, 4):
            assert gym.match_state()["server"] == server
            _link_hit(gym.match_state()["turn"])
            _award_miss()
        m = gym.match_state()
        assert m["service"] == 2 and m["server"] == 3 and not any(m["score"].values())
        gym.leave(3, streams[3], reconnect=True)
        assert gym.hit(m["turn"], m["id"], 0, shot=m["shot"], quality="weak", lane=1) == "paused"
        enter(3)
        restored = gym.match_state()
        for key in ("server", "turn", "service", "formation", "score", "misses"):
            assert restored[key] == m[key]
        assert gym.hit(m["turn"], m["id"], 0, shot=m["shot"], quality="weak", lane=1) == "stale"
        assert gym.forfeit(3, m["id"]) is None
        assert not _pairs()["rematch"]

    asyncio.run(play())


def test_classic_doubles_service_rotation_and_rematch(monkeypatch):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    streams = _play_pairs(classic=True)

    def check(server, receiver, number, origin):
        m = gym.match_state()
        assert (m["server"], m["turn"], m["service"], m["origin"]) == (server, receiver, number, origin)
        assert m["lane"] == -origin
        assert m["teams"] == ((1, 2), (3, 4))

    check(2, 4, 2, 1)
    _award_miss()
    check(2, 3, 2, -1)
    _link_hit(3)
    _award_miss()
    check(4, 1, 1, 1)
    assert gym.match_state()["score"] == {"1": 1, "3": 0}
    _award_miss()
    check(4, 2, 1, -1)
    _link_hit(2)
    m = _link_hit(gym.match_state()["turn"], grade="weak", lane=-1)
    check(3, 1, 2, 1)
    assert m["last"]["reason"] == "out" and m["last"]["change"] == "second"
    _link_hit(1)
    _award_miss()
    check(1, 3, 1, 1)
    for _ in range(10):
        _award_miss()
    done = _award_events(streams[1])
    assert done["winner"] == 1 and done["match"]["score"] == {"1": 11, "3": 1}
    ballot = _pairs()["rematch"]
    assert ballot["classic"]
    for uid in range(1, 5):
        assert gym.pairs_action(uid, "keep", call=ballot["call"]) is None
    check(2, 4, 2, 1)


@pytest.mark.parametrize("doubles", [False, True])
def test_classic_net_cord_stays_playable(monkeypatch, doubles):
    if doubles:
        monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
        monkeypatch.setattr(gym, "READY_SECONDS", 0)
        _play_pairs(classic=True)
    else:
        _award_match(monkeypatch, classic=True)
    m = _link_hit(gym.match_state()["turn"], lane=-1)
    m = _link_hit(m["turn"], grade="good", choice="dink")
    assert m["cord"] and m["target"] == "short" and m["rally"] == 2
    m = _link_hit(m["turn"], grade="save")
    assert not m["cord"] and m["rally"] == 3 and not any(m["score"].values())


def test_match_awards_pressure_and_losing_mvp(monkeypatch):
    streams = _award_match(monkeypatch)
    _link_hit(2, grade="good", choice="dink")
    _link_hit(1, grade="save")  # stretched
    _link_hit(2, grade="good")  # smashes the high ball
    m = _link_hit(1)  # a perfectly timed defense also counts
    assert gym.hit(1, m["id"], m["rally"], shot=m["shot"]) == "not_your_turn"
    assert gym.hit(2, m["id"], m["rally"], shot=m["shot"] - 1, fast=True) == "stale"
    _link_hit(2, grade="great")
    _award_miss()
    for stream in streams:
        end = _award_events(stream)
        assert end["winner"] == 2
        assert end["match"]["awards"] == {
            "mvp": {"players": [1], "value": 5},
            "perfect": {"players": [1], "value": 1},
            "defender": {"players": [1], "value": 2},
        }


def test_match_awards_share_titles_and_break_combos(monkeypatch):
    watcher = _award_match(monkeypatch, goal=2)[2]
    _link_hit(2)
    _link_hit(1)
    _award_miss()  # 1 keeps the combo
    _link_hit(2)
    _link_hit(1)
    _link_hit(2, grade="great")
    _link_hit(1, grade="good")
    _award_miss()
    assert _award_events(watcher)["match"]["awards"] == {
        "mvp": {"players": [1, 2], "value": 5},
        "perfect": {"players": [1, 2], "value": 2},
        "combo": {"players": [1], "value": 2},
    }


@pytest.mark.parametrize("mode", ["showdown", "round_robin"])
def test_match_awards_across_doubles_games(monkeypatch, mode):
    for key in ("READY_SECONDS", "GAME_BREAK_SECONDS", "ACTION_GAP_SECONDS"):
        monkeypatch.setattr(gym, key, 0)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    watcher = _play_pairs(**{mode: True})[5]
    while m := gym.match_state():
        _link_hit(m["turn"])
        _award_miss()
    end = _award_events(watcher)
    awards = end["match"]["awards"]
    assert "combo" not in awards
    assert awards["perfect"]["value"] >= 2
    assert awards["mvp"]["value"] == 2 * awards["perfect"]["value"]


@pytest.mark.parametrize("finish", ["empty", "forfeit", "coop"])
def test_match_awards_require_play_and_a_competitive_finish(monkeypatch, finish):
    watcher = _award_match(monkeypatch, coop=finish == "coop")[2]
    if finish == "empty":
        _award_miss()
    elif finish == "forfeit":
        m = _link_hit(2)
        assert gym.forfeit(1, m["id"]) is None
    else:
        _link_hit(2)
        for _ in range(gym.COOP_LIVES):
            _award_miss()
    assert not _award_events(watcher)["match"].get("awards")


def test_match_awards_on_phones(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    for key in ("ACTION_GAP_SECONDS", "READY_SECONDS"):
        monkeypatch.setattr(gym, key, 0)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                      has_touch=True, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.get_by_role("button", name="Challenge Clover").tap()
        b.tap("#gy-accept")
        expect(watcher.locator("#gy-sideline")).to_be_visible()
        m = gym.match_state()
        one, two = m["a"], m["b"]
        _link_hit(two, grade="good", choice="dink")
        _link_hit(one, grade="save")
        _link_hit(two, grade="good")
        _link_hit(one)
        _link_hit(two, grade="good")
        _link_hit(one)
        _link_hit(two)
        _award_miss()
        expect(a.locator("#gy-winner")).to_have_text("Clover wins!")
        a.set_viewport_size({"width": 568, "height": 320})
        expect(a.locator("#gy-rematch")).to_be_in_viewport(ratio=1)
        expect(a.locator("#gy-done")).to_be_in_viewport(ratio=1)
        for page in pages:
            page.tap("#gy-awards-open")
            expect(page.locator("#gy-awards-list strong")).to_have_text(["7 pts", "2 hits", "2 defenses", "×2"])
            expect(page.locator(".gy-award-players span")).to_have_text(["You" if page == a else "Mingming"] * 4)
        expect(a.locator("#gy-awards-summary")).to_have_text("You earned 4 awards")
        expect(watcher.locator("#gy-award")).to_be_hidden()
        for page in (watcher, b):
            expect(page.locator("#gy-medals-total")).to_have_text("0")
        a.tap("#gy-awards-medals")
        expect(a.locator("#gy-medals-total")).to_have_text("4")
        expect(a.locator("#gy-medals-best")).to_have_text("7 pts")
        a.tap("#gy-medal-grid [data-medal=mvp]")
        a.tap("#gy-medal-grid [data-medal=combo]")
        expect(a.locator("#gy-medal-grid [data-medal=perfect]")).to_be_disabled()
        a.tap("#gy-medals-close")
        a.keyboard.press("Escape")
        expect(a.locator("#gy-awards-open")).to_be_focused()
        a.tap("#gy-replay-best")
        a.tap("#gy-skip")
        a.tap("#gy-awards-open")
        expect(a.locator("#gy-awards-summary")).to_have_text("You earned 4 awards")
        a.tap("#gy-awards-close")
        b.tap("#gy-awards-close")
        a.tap("#gy-live-rival-result")
        expect(a.locator("#gy-live-history strong")).to_have_text(["0–1"])
        expect(a.locator("#gy-live-challenge")).to_have_text("Revenge match")
        a.tap("#gy-live-challenge")
        b.tap("#gy-accept")
        expect(watcher.locator("#gy-awards")).to_be_hidden()
        expect(b.locator("#gy-invite-card")).to_be_hidden()
        _award_miss()
        for page in pages:
            expect(page.locator("#gy-result")).to_be_visible()
            expect(page.locator("#gy-awards-open")).to_be_hidden()
        expect(a.locator("#gy-live-rival-result")).to_contain_text("Revenge win!")
        expect(a.locator("#gy-rematch")).to_be_in_viewport(ratio=1)
        expect(b.locator("#gy-live-rival-result")).to_contain_text("1–1")
        expect(watcher.locator("#gy-live-rival-result")).to_be_hidden()
        a.reload()
        a.tap("#gy-rank-open")
        a.tap("#gy-card-open")
        expect(a.locator("#gy-card-preview .gy-card-medals span")).to_have_text(["MVP", "Longest Combo"])
        a.tap("#gy-card-medals")
        expect(a.locator("#gy-medals-total")).to_have_text("4")
        expect(a.locator("#gy-medal-grid button[aria-pressed=true]")).to_have_count(2)
        assert not errors
        browser.close()


def test_match_awards_reconnect_preserves_totals_but_breaks_streaks(monkeypatch):
    import asyncio

    async def play():
        a, b, watcher = _award_match(monkeypatch)
        _link_hit(2)
        before = _link_hit(1)
        gym.leave(2, b, reconnect=True)
        enter(2)
        assert gym.hit(2, before["id"], 2, shot=before["shot"], fast=True) == "stale"
        _link_hit(2)
        _link_hit(1)
        _award_miss()
        awards = _award_events(watcher)["match"]["awards"]
        assert awards == _award_events(a)["match"]["awards"]
        assert awards["perfect"] == {"players": [1, 2], "value": 2}
        assert "combo" not in awards

    asyncio.run(play())


def test_medal_collection_shared_awards_tabs_and_card(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, sent = [], []
        for cookie in cookies[:2]:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                      has_touch=True, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            for _ in range(2 if not pages else 1):
                page = ctx.new_page()
                page.goto(origin + "/office/gym")
                pages.append(page)
        a, other_tab, b = pages
        a.on("request", lambda r: sent.append(r.post_data_json) if r.url.endswith("/gym/challenge") else None)
        a.get_by_role("button", name="Challenge Clover").tap()
        b.tap("#gy-accept")
        expect(other_tab.locator("#gy-live")).to_be_visible()
        # Both players earn the same three medals, with a lower MVP score in the rematch.
        for n in (3, 2):
            m = gym.match_state()
            for _ in range(n):
                _link_hit(m["b"])
                _link_hit(m["a"])
            _award_miss()
            for page in pages:
                expect(page.locator("#gy-result")).to_be_visible()
                expect(page.locator("#gy-medals-total")).to_have_text("3" if n == 3 else "6")
                expect(page.locator("#gy-medals-best")).to_have_text("6 pts")
                record = ("0–1" if n == 3 else "0–2") if page == b else ("1–0" if n == 3 else "2–0")
                expect(page.locator("#gy-live-rival-result")).to_contain_text(record)
            if n == 3:
                a.tap("#gy-rematch")
                b.tap("#gy-accept")
                expect(other_tab.locator("#gy-live")).to_be_visible()

        a.tap("#gy-done")
        b.tap("#gy-done")
        a.tap("#gy-rank-open")
        a.tap("#gy-medals-open")
        expect(a.locator(".gy-medal-count")).to_have_text(["2 earned", "2 earned", "Most defenses", "2 earned"])
        expect(a.locator("button[data-medal=defender]")).to_be_disabled()
        a.tap("button[data-medal=mvp]")
        a.tap("button[data-medal=combo]")
        expect(other_tab.locator("button[data-medal=combo]")).to_have_attribute("aria-pressed", "true")
        a.tap("button[data-medal=mvp]")
        a.tap("button[data-medal=perfect]")
        a.tap("#gy-medals-close")
        a.tap("#gy-card-open")
        expect(a.locator("#gy-card-preview .gy-card-medals span")).to_have_text(["Longest Combo", "Perfect Shot Master"])
        a.tap("#gy-card-share")
        a.tap("#gy-card-close")
        a.tap("#gy-record-close")
        a.get_by_role("button", name="Challenge Clover").tap()
        expect(b.locator("#gy-invite-card .gy-card-medals span")).to_have_text(["Longest Combo", "Perfect Shot Master"])
        assert sent[-1]["card"] == {"name": "rookie", "theme": "Lagoon", "medals": ["combo", "perfect"]}
        b.tap("#gy-decline")
        expect(b.locator("#gy-invite-card")).to_be_empty()
        browser.close()


def test_medal_collection_storage_and_account_isolation(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        ctx.add_cookies([cookies[0]])
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        page.evaluate("""() => localStorage.setItem('office.gym.medals.v1.' + document.querySelector('#gym').dataset.me,
            JSON.stringify({counts:{mvp:2, combo:-1, perfect:true, defender:1.5}, best:8,
              featured:['bad','perfect','combo','mvp','mvp']}))""")
        page.reload()
        page.tap("#gy-rank-open")
        page.tap("#gy-card-open")
        expect(page.locator("#gy-card-preview .gy-card-medals span")).to_have_text(["MVP"])
        page.tap("#gy-card-medals")
        expect(page.locator("#gy-medals-total")).to_have_text("2")
        page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('quota'); }; }")
        page.tap("button[data-medal=mvp]")
        expect(page.locator("#gy-medals-note")).to_contain_text("until reload")
        page.tap("#gy-medals-close")
        expect(page.locator("#gy-card-preview .gy-card-medals")).to_be_hidden()
        ctx.add_cookies([cookies[1]])
        page.reload()
        page.tap("#gy-rank-open")
        page.tap("#gy-medals-open")
        expect(page.locator("#gy-medals-total")).to_have_text("0")
        expect(page.locator("#gy-medals-best")).to_have_text("—")
        expect(page.locator("#gy-medal-grid button:disabled")).to_have_count(4)
        browser.close()


def test_partner_history_on_phones(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "REMATCH_SECONDS", 120)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for cookie in cookies[:2]:
            pages.append(_doubles_phone(browser, cookie, origin, errors))
        a, b = pages
        first, second = [int(page.locator("#gym").get_attribute("data-me")) for page in pages]
        enter(501, "Mint")
        enter(502, "Pip")
        lineup = (first, second, 501, 502)
        expect(a.locator("#gy-people li")).to_have_count(4)
        for i, uid in enumerate(lineup):
            assert gym.pairs_action(uid, "join", i // 2) is None
        for uid in lineup:
            assert gym.pairs_action(uid, "ready", call=_pairs()["call"]) is None
        for _ in range(10):
            _link_hit(gym.match_state()["turn"], lane=1)
        _award_miss()
        for side in (1, 1, 1, 0, 0, 0, 0):
            _rotation_point(side)
        for page in pages:
            expect(page.locator("#gy-live-rival-result")).to_have_text("Together 1–0 ›", timeout=12000)
            page.tap("#gy-live-rival-result")
            expect(page.locator("#gy-partner-best b")).to_have_text("10")
            expect(page.locator("#gy-partner-covers b")).to_have_text("1")
            expect(page.locator("#gy-partner-history strong")).to_have_text("5–3")
            expect(page.locator("#gy-partner-play")).to_have_text("Review same teams")
        a.tap("#gy-partner-play")
        expect(a.locator("[data-lineup=keep]")).to_be_focused()
        assert not _pairs()["rematch"]["votes"]
        a.tap("#gy-vote-back")
        assert gym.pairs_action(501, "pass", call=_pairs()["rematch"]["call"]) is None
        b.tap("#gy-live-rivals-close")
        a.tap("#gy-live-rival-result")
        expect(a.locator("#gy-partner-play")).to_have_text("Invite to play together")
        a.tap("#gy-partner-play")
        expect(b.locator("#gy-pairs-tip")).to_contain_text("Mingming wants to play with you")
        assert _pairs()["teams"] == [[first], []]
        b.tap("[data-pair-side='0']")
        expect(a.locator("#gy-pairs-status")).to_have_text("2/4 joined")
        assert _pairs()["teams"] == [[first, second], []] and not _pairs()["ready"]
        a.tap("#gy-partner-open")
        expect(a.locator("#gy-partner-name")).to_have_text("You + Clover")
        expect(a.locator("#gy-partner-play")).to_be_disabled()
        assert not errors
        browser.close()


def test_partner_history_storage_and_formats(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()

        def load(account=1):
            page.goto(origin + "/office/gym")
            page.evaluate("""me => {
              window.people = new Map(["Sky","Clover","Mint","Pip"].map((pet,i) => [i+1,{pet}]));
              const tracker = pickleLiveRivals(me, 5, people, async () => "", () => null);
              const teams = [[1,2],[3,4]], stats = {best:12, covers:[1,0], drives:[2,1]};
              window.play = (result_id, opts={}, reason="points") => tracker.record({
                match:{teams, score:{1:5,3:3}, partnerships:[stats], ...opts}, result_id, reason
              });
              window.round = () => play("round", {rotation:{games:[
                {teams,scores:[2,5]}, {teams:[[1,3],[4,2]],scores:[4,5]}, {teams:[[3,2],[1,4]],scores:[3,5]}
              ]}, partnerships:[stats, stats, {...stats,best:8}]});
              window.show = () => document.getElementById("gy-partner-open").click();
            }""", account)

        load()
        page.evaluate("""() => {
          play("watched", {teams:[[2,3],[4,5]]}); play("left", {}, "forfeit");
          play("invalid", {score:{1:4,3:2}}); show();
        }""")
        expect(page.locator("#gy-partner-empty")).to_be_visible()
        page.tap("#gy-live-rivals-close")
        page.evaluate("""() => {
          round(); round();
          play("series",{series:[{1:5,3:2},{1:2,3:5},{1:5,3:4}]});
          play("one"); play("two"); play("one"); play("three"); play("four"); show();
        }""")
        expect(page.locator("#gy-partner-select option")).to_have_count(3)
        expect(page.locator("#gy-partner-record")).to_have_text("5W · 1L")
        expect(page.locator("#gy-partner-history strong")).to_have_text(["5–3"]*4 + ["2–1"])
        expect(page.locator("#gy-partner-stars")).to_have_text("★ All 3 earned")
        expect(page.locator("#gy-partner-covers b")).to_have_text("6")
        expect(page.locator("#gy-partner-versus")).to_contain_text("Mint + Pip · 5–0")
        page.select_option("#gy-partner-select", "4")
        expect(page.locator("#gy-partner-history strong")).to_have_text("5–3")
        expect(page.locator("#gy-partner-best b")).to_have_text("8")
        expect(page.locator("#gy-partner-covers b")).to_have_text("0")
        page.tap("#gy-rival-singles")
        expect(page.locator("#gy-live-rivals-empty")).to_be_visible()
        load(5)
        page.evaluate("show()")
        expect(page.locator("#gy-partner-empty")).to_be_visible()
        load()
        page.evaluate("people.delete(2); show()")
        expect(page.locator("#gy-partner-name")).to_have_text("You + Clover")
        expect(page.locator("#gy-partner-play")).to_have_text("Out of the gym")
        for width, height in [(320,568),(740,360)]:
            page.set_viewport_size({"width":width, "height":height})
            assert page.locator("#gy-live-rivals").evaluate("el => el.scrollWidth <= el.clientWidth")
        page.tap("#gy-live-rivals-close")
        page.evaluate("""() => {
          Storage.prototype.setItem = () => { throw new Error("quota"); };
          play("quota"); show();
        }""")
        expect(page.locator("#gy-partner-record")).to_have_text("6W · 1L")
        expect(page.locator("#gy-live-rivals-note")).to_contain_text("until reload")
        browser.close()


def test_live_rival_history_and_storage(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()

        def load(account=1):
            page.goto(origin + "/office/gym")
            page.evaluate("""me => {
              window.people = new Map([[1,{pet:"Me"}],[2,{pet:"Clover"}],[3,{pet:"Sprig"}]]);
              window.tracker = pickleLiveRivals(me,5,people,async () => "",() => null);
              window.play = (n,a,b,opts={},id=2) => tracker.record({
                match:{a:1,b:id,score:{1:a,[id]:b},...opts},result_id:String(n),
                reason:"points",winner:a>b?1:id
              });
              window.showRivals = () => document.getElementById("gy-live-rivals-open").click();
            }""", account)

        load()
        page.evaluate("""() => {
          play(1,5,4,{longest:14});
          play(2,5,1,{king:true});
          play(3,5,2,{tournament:3});
          play(4,3,5);
          play(5,4,5);
          play(6,5,0,{},3);
          play(5,4,5);
          play(7,5,0,{teams:[[1,2],[3,4]]});
          play(8,5,0,{coop:true});
          play(9,5,0,{a:3});
          play(10,4,3);
          showRivals();
        }""")
        expect(page.locator("#gy-live-name")).to_have_text("Sprig")
        expect(page.locator("#gy-live-history strong")).to_have_text("5–0")
        page.select_option("#gy-live-opponent", "2")
        expect(page.locator("#gy-live-streak")).to_have_text("You lost 2 straight")
        expect(page.locator("#gy-live-best")).to_have_text("Best rally 14 · Next star at 20")
        expect(page.locator("#gy-live-best")).to_have_attribute("data-stars", "★★")
        expect(page.locator("#gy-live-losses")).to_have_text("2")
        page.tap("#gy-live-rivals-close")
        page.evaluate("play(11,5,3)")
        load(4)
        page.evaluate("showRivals()")
        expect(page.locator("#gy-live-rivals-empty")).to_be_visible()
        load()
        page.evaluate("people.delete(2); showRivals()")
        expect(page.locator("#gy-live-name")).to_have_text("Clover")
        expect(page.locator("#gy-live-challenge")).to_be_disabled()
        expect(page.locator("#gy-live-wins")).to_have_text("4")
        expect(page.locator("#gy-live-streak")).to_have_text("Revenge win!")
        expect(page.locator("#gy-live-history strong")).to_have_text(["5–3", "4–5", "3–5", "5–2", "5–1"])
        expect(page.locator("#gy-live-history li")).to_contain_text(["Revenge", "Tournament", "King of the Court"])
        page.tap("#gy-live-rivals-close")
        page.evaluate("""() => {
          Storage.prototype.setItem = () => { throw new Error("quota"); };
          play(12,5,2,{longest:20});
          showRivals();
        }""")
        expect(page.locator("#gy-live-wins")).to_have_text("5")
        expect(page.locator("#gy-live-streak")).to_have_text("You won 2 straight")
        expect(page.locator("#gy-live-best")).to_have_text("Best rally 20 · All 3 stars earned")
        expect(page.locator("#gy-live-rivals-note")).to_contain_text("until reload")
        browser.close()


def test_live_clutch_requires_matching_invitation():
    enter(1)
    receiver = enter(2)
    spectator = enter(3)
    for flag in ("coop", "boss", "boss_rush", "rush", "showdown"):
        assert gym.challenge(1, 2, clutch=True, **{flag: True}) == "kind"
    assert gym.challenge(1, 2, clutch=1) == "kind"
    assert gym.challenge(1, 2) is None
    assert gym.accept(2, 1, clutch=True) == "no_invite"
    assert gym.challenge(1, 2, clutch=True) is None
    invite = [receiver.get_nowait() for _ in range(receiver.qsize())][-1]
    assert invite["clutch"] and not invite["coop"] and spectator.empty()
    assert gym.accept(2, 1) == gym.accept(2, 1, clutch=True, showdown=True) == "no_invite"
    assert gym.accept(3, 1, clutch=True) == "no_invite"
    assert gym.accept(2, 1, clutch=True) is None
    assert gym.challenge(3, 1) == "court_busy"


@pytest.mark.parametrize("returns", [0, 1, 8])
def test_live_clutch_deciding_point(monkeypatch, returns):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    enter(1)
    enter(2)
    spectator = enter(3)
    assert gym.challenge(1, 2, clutch=True) is None
    assert gym.accept(2, 1, clutch=True) is None
    m = gym.match_state()
    assert m["clutch"] and m["score"] == {"1": 4, "2": 4}
    assert m["rally"] == 0 and m["deficit"] == m["energy"] == {"1": 0, "2": 0}
    assert m["server"] == 1 and m["turn"] == 2
    for _ in range(returns):
        m = _link_hit(m["turn"])
        assert m["score"] == {"1": 4, "2": 4}
    _award_miss()
    assert gym.match_state() is None
    events = [spectator.get_nowait() for _ in range(spectator.qsize())]
    assert [e["type"] for e in events if e["type"] in ("point", "match_end")] == ["match_end"]
    end = events[-1]
    winner = 3 - m["turn"]
    assert end["winner"] == winner and end["reason"] == "points"
    assert end["match"]["score"] == {str(winner): 5, str(m["turn"]): 4}
    assert end["match"]["longest"] == returns and end["match"]["clutch"]
    assert gym.challenge(1, 2) is None and gym.accept(2, 1) is None
    assert "clutch" not in gym.match_state() and gym.match_state()["score"] == {"1": 0, "2": 0}


def test_live_clutch_resume_and_forfeit(monkeypatch):
    import asyncio

    async def play():
        monkeypatch.setattr(gym, "READY_SECONDS", 0)
        challenger = enter(1)
        enter(2)
        spectator = enter(3)
        gym.challenge(1, 2, clutch=True)
        gym.accept(2, 1, clutch=True)
        before = _link_hit(2)
        gym.leave(1, challenger, reconnect=True)
        assert gym.miss(1, before["id"], 1, shot=before["shot"]) == "paused"
        enter(1)
        after = gym.snapshot()["match"]
        assert after["clutch"] and after["rally"] == 1 and after["score"] == {"1": 4, "2": 4}
        assert gym.miss(1, before["id"], 1, shot=before["shot"]) == "stale"
        assert gym.forfeit(1, after["id"]) is None
        end = [spectator.get_nowait() for _ in range(spectator.qsize())][-1]
        assert end["reason"] == "forfeit" and "awards" not in end["match"]

    asyncio.run(play())


def test_live_clutch_on_phones(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                      has_touch=True, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(origin + "/office/gym")
            pages.append(page)
        a, b, watcher = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.tap("#gy-challenge")
        a.tap("#gy-live-clutch")
        expect(a.locator("#gy-format")).to_contain_text("4–4")
        a.get_by_role("button", name="Clutch Clover").tap()
        expect(b.locator("#gy-invite-text")).to_contain_text("Live Clutch at 4–4")
        b.tap("#gy-accept")
        expect(watcher.locator("#gy-on-air")).to_have_text("LIVE CLUTCH")
        m = gym.match_state()
        _link_hit(m["b"])
        _link_hit(m["a"])
        _award_miss()
        expect(a.locator("#gy-winner")).to_have_text("Clutch win!")
        expect(a.locator("#gy-clutch-medal")).to_be_visible()
        expect(a.locator("#gy-finals strong")).to_have_text("4 – 5")
        for page in pages:
            expect(page.locator("#gy-award")).to_be_hidden()
            expect(page.locator("[data-record=matches]")).to_have_text("0")
            if page != a:
                expect(page.locator("#gy-clutch-medal")).to_be_hidden()
        expect(watcher.locator("#gy-live-rival-result")).to_be_hidden()
        expect(a.locator("#gy-coach-sample")).to_contain_text("1 return · 0 misses")
        expect(b.locator("#gy-coach-sample")).to_contain_text("1 return · 1 miss")
        a.tap("#gy-live-rival-result")
        expect(a.locator("#gy-live-history li")).to_contain_text("Live Clutch")
        expect(a.locator("#gy-live-history strong")).to_have_text("5–4")
        expect(a.locator("#gy-live-challenge")).to_have_text("Clutch rematch")
        a.tap("#gy-live-challenge")
        expect(b.locator("#gy-accept")).to_have_text("Play Clutch")
        b.tap("#gy-accept")
        expect(a.locator("#gy-live")).to_be_visible()
        assert gym.match_state()["score"] == m["score"]
        a.tap("#gy-forfeit")
        expect(b.locator("#gy-winner")).to_have_text("Live Clutch ended")
        expect(b.locator("#gy-victory")).to_be_hidden()
        expect(b.locator("#gy-live-rival-result")).to_be_hidden()
        b.tap("#gy-done")
        expect(b.locator("[data-live-clutch]")).to_have_count(0)
        assert not errors
        browser.close()


def test_live_kitchen_needs_two_players_and_matching_format():
    enter(1)
    receiver = enter(2)
    spectator = enter(3)
    for flag in ("coop", "boss", "boss_rush", "rush", "showdown", "clutch"):
        assert gym.challenge(1, 2, kitchen=True, **{flag: True}) == "kind"
    assert gym.challenge(1, 2, kitchen="yes") == "kind"
    assert gym.challenge(1, 2) is None
    assert gym.accept(2, 1, kitchen=True) == "no_invite"
    assert gym.challenge(1, 2, kitchen=True) is None
    event = [receiver.get_nowait() for _ in range(receiver.qsize())][-1]
    assert event["kitchen"] and not event["coop"] and spectator.empty()
    assert gym.accept(2, 1) == gym.accept(3, 1, kitchen=True) == "no_invite"
    assert gym.accept(2, 1, kitchen=True) is None
    m = gym.match_state()
    assert m["net"] and m["receiver_net"] and m["target"] == "short"
    assert m["turn"] == 2 and m["kitchen"]["action"] == "dink"
    assert gym.challenge(3, 1) == "court_busy"
    for extra in ({"choice": "lob"}, {"spin": "side"}, {"powered": True}):
        assert gym.hit(2, m["id"], 0, shot=m["shot"], **extra) == "tactic"
    assert gym.miss(2, m["id"], 0, shot=m["shot"]) == "too_fast"


@pytest.mark.parametrize("corner", [-1, 1])
def test_live_kitchen_switch_smash_block_and_counter(monkeypatch, corner):
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    enter(1)
    enter(2)
    spectator = enter(3)
    gym.challenge(1, 2, kitchen=True)
    gym.accept(2, 1, kitchen=True)
    first = _link_hit(2, lane=corner)
    assert first["style"] == "dink" and first["kitchen"]["corner"] == 0
    assert _link_hit(1, lane=corner)["kitchen"]["corner"] == corner
    reach = _link_hit(2, lane=-corner)
    assert reach["kitchen"]["action"] == "reach"
    pop = _link_hit(1, lane=0, grade="good")
    assert pop["target"] == "pop" and pop["kitchen"]["open"] == corner
    smash = _link_hit(2, lane=corner)
    assert smash["style"] == "smash" and smash["kitchen"]["angled"]
    assert smash["kitchen"]["action"] == "block"
    block = _link_hit(1, lane=corner, grade="good")
    assert block["style"] == "normal" and block["target"] == "short"
    assert block["kitchen"] == {"action": "dink", "corner": 0, "other": 0}
    assert _link_hit(2, lane=0)["kitchen"]["action"] == "drive"
    assert _link_hit(1, lane=corner)["style"] == "drive"
    assert _link_hit(2, lane=0, grade="weak")["target"] == "pop"
    assert not _link_hit(1, lane=corner)["kitchen"]["angled"]
    assert _link_hit(2, grade="save")["target"] == "pop"
    _award_miss()
    m = gym.match_state()
    assert m["rally"] == 0 and m["turn"] == 1 and m["kitchen"] == block["kitchen"]
    assert m["energy"] == {"1": 0, "2": 0} and first["kitchen"]["other"] == corner
    _award_miss()
    _award_miss()
    assert gym.match_state() is None
    end = [spectator.get_nowait() for _ in range(spectator.qsize())][-1]
    assert end["winner"] == 2 and end["match"]["score"] == {"1": 0, "2": 3}
    assert end["match"]["stats"]["2"]["smash"] == 1
    assert end["match"]["awards"]["defender"]["value"] == 2


def test_live_kitchen_reconnect_and_dig(monkeypatch):
    import asyncio

    async def play():
        monkeypatch.setattr(gym, "READY_SECONDS", 0)
        monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
        stream = enter(1)
        enter(2)
        gym.challenge(1, 2, kitchen=True)
        gym.accept(2, 1, kitchen=True)
        _link_hit(2, lane=1)
        _link_hit(1, lane=1)
        m = _link_hit(2, lane=-1)
        gym.leave(1, stream, reconnect=True)
        assert gym.miss(1, m["id"], 3, shot=m["shot"]) == "paused"
        enter(1)
        assert gym.snapshot()["match"]["kitchen"] == m["kitchen"]
        assert gym.miss(1, m["id"], 3, shot=m["shot"]) == "stale"
        dig = _link_hit(1, lane=-1, grade="great")
        assert dig["style"] == "dink" and dig["kitchen"]["action"] == "reach"
        assert _link_hit(2, lane=1)["target"] == "short"
        _link_hit(1, lane=-1)
        assert _link_hit(2, lane=1)["kitchen"]["action"] == "drive"
        assert gym.forfeit(1, m["id"]) is None
        assert gym.challenge(1, 2) is None and gym.accept(2, 1) is None
        assert "kitchen" not in gym.match_state() and not gym.match_state()["net"]

    asyncio.run(play())


def test_live_kitchen_on_phones(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "TURN_TIMEOUT", 60)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        pages, errors = [], []
        now = datetime(2026, 12, 20, tzinfo=timezone.utc)
        for cookie in cookies:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                                      has_touch=True, reduced_motion="reduce")
            ctx.add_cookies([cookie])
            ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.clock.install(time=now)
            page.goto(origin + "/office/gym")
            expect(page.locator("#gy-people li").first).to_be_visible()
            page.clock.pause_at(now + timedelta(minutes=1))
            pages.append(page)
        a, b, watcher = pages
        expect(a.locator("#gy-people li")).to_have_count(3)
        a.tap("#gy-challenge")
        a.tap("#gy-live-kitchen")
        a.get_by_role("button", name="Kitchen Clover").tap()
        expect(b.locator("#gy-invite-text")).to_contain_text("Kitchen Battle")
        b.tap("#gy-accept")
        expect(watcher.locator("#gy-on-air")).to_have_text("KITCHEN")
        expect(watcher.locator("#gy-kitchen-guide")).to_be_hidden()
        expect(b.locator("#gy-tactics")).to_be_hidden()

        def hit(page, cue, lane, delay):
            expect(page.locator("#gy-kitchen-call")).to_have_text(cue)
            expect(page.locator("#gy-window")).to_be_visible()
            page.clock.fast_forward(delay)
            page.tap("#gy-" + lane)

        hit(b, "Dink", "left", 1300)
        hit(a, "Dink", "right", 1068)
        expect(b.locator("#gy-kitchen-aim")).to_contain_text("Right")
        hit(b, "Switch", "right", 1046)
        # Good but outside Great on a stretch. Only this return floats up.
        hit(a, "Reach!", "hit", 1024 + 140)
        expect(b.locator("#gy-kitchen-aim")).to_contain_text("Left")
        hit(b, "Smash!", "left", 1050)
        hit(a, "Block!", "hit", 640)
        hit(b, "Dink", "hit", 958)
        hit(a, "Drive!", "left", 936)
        expect(b.locator("#gy-kitchen-call")).to_have_text("Block!")
        b.clock.fast_forward(1500)
        for point in (1, 2):
            expect(b.locator("#gy-top-score")).to_have_text(str(point))
            expect(b.locator("#gy-kitchen-call")).to_have_text("Dink")
            expect(b.locator("#gy-window")).to_be_visible()
            b.clock.fast_forward(1800)
        expect(a.locator("#gy-winner")).to_have_text("Kitchen victory!")
        expect(a.locator("#gy-finals strong")).to_have_text("0 – 3")
        expect(b.locator("#gy-coach-sample")).to_have_text("4 returns · 3 misses")
        expect(a.locator("#gy-coach-sample")).to_have_text("4 returns · 0 misses")
        expect(a.locator("#gy-kitchen-guide")).to_be_hidden()
        expect(a.locator("#gy-award")).to_be_hidden()
        expect(watcher.locator("#gy-live-rival-result")).to_be_hidden()

        # A spectator can inspect the pop-up and smash without affecting either player.
        watcher.tap("#gy-replay-best")
        expect(watcher.locator("#gy-replay-grade")).to_have_text("Feed")
        for _ in range(4):
            watcher.tap("#gy-replay-next")
        expect(watcher.locator("#gy-replay-count")).to_have_text("Shot 5 of 9")
        expect(watcher.locator("#gy-flight-label")).to_have_text("Pop-up")
        expect(watcher.locator("#gy-replay-grade")).to_have_text("Good")
        watcher.keyboard.press("ArrowRight")
        expect(watcher.locator("#gy-replay-grade")).to_have_text("Perfect")
        expect(watcher.locator("#gy-flight-label")).to_have_text("Smash")
        watcher.clock.fast_forward(2500)
        assert watcher.locator("#gy-replay-progress").evaluate("el => el.value") == 5
        requests = []
        watcher.on("request", lambda req: requests.append(req.url) if req.method == "POST" else None)
        watcher.tap("#gy-practice-shot")
        expect(watcher.locator("#gy-shot-try")).to_have_text("Practice · Try 1")
        watcher.clock.fast_forward(900)
        # The spectator sees the smasher on the near side, so they get the pop-up.
        expect(watcher.locator("#gy-flight-label")).to_have_text("Pop-up")
        expect(watcher.locator("#gy-window")).to_be_visible()
        watcher.clock.fast_forward(1050 + 140)
        watcher.tap("#gy-left")
        expect(watcher.locator("#gy-shot-original")).to_have_text("Perfect · Left")
        expect(watcher.locator("#gy-shot-new")).to_have_text("Good · Left")
        expect(watcher.locator("#gy-shot-offset")).to_have_text("140 ms late")
        watcher.tap("#gy-shot-again")
        watcher.clock.fast_forward(900)
        watcher.clock.fast_forward(1300)
        expect(watcher.locator("#gy-shot-new")).to_have_text("Miss")
        watcher.tap("#gy-shot-again")
        watcher.clock.fast_forward(900)
        watcher.clock.fast_forward(1050)
        # Releasing the right aim button over Try again must not start try 4.
        watcher.tap("#gy-right")
        expect(watcher.locator("#gy-shot-feedback")).to_be_visible()
        expect(watcher.locator("#gy-shot-new")).to_have_text("Perfect · Right")
        expect(watcher.locator("#gy-shot-perfect")).to_have_text("1 / 3 Perfect")
        watcher.tap("#gy-shot-again")
        watcher.keyboard.press("Escape")
        watcher.clock.fast_forward(2500)
        expect(watcher.locator("#gy-replay-count")).to_have_text("Shot 6 of 9")
        expect(watcher.locator("#gy-shots")).to_be_hidden()
        expect(watcher.locator("#gy-window")).to_be_hidden()
        assert not requests

        # On the other side, the same shot is a 640 ms smash to block.
        a.tap("#gy-replay-best")
        for _ in range(5):
            a.tap("#gy-replay-next")
        a.tap("#gy-practice-shot")
        a.clock.fast_forward(900)
        expect(a.locator("#gy-flight-label")).to_have_text("Smash")
        a.clock.fast_forward(640)
        a.keyboard.press("Space")
        expect(a.locator("#gy-shot-new")).to_have_text("Perfect · Center")
        a.tap("#gy-shot-back")
        a.tap("#gy-skip")
        watcher.keyboard.press("ArrowLeft")
        expect(watcher.locator("#gy-replay-toggle")).to_have_text("Play")
        watcher.tap("#gy-replay-toggle")
        watcher.clock.fast_forward(1100)
        expect(watcher.locator("#gy-flight-label")).to_have_text("Smash")
        watcher.tap("#gy-replay-prev")
        watcher.tap("#gy-skip")
        expect(watcher.locator("#gy-replay-best")).to_be_focused()
        expect(watcher.locator("#gy-replay-controls")).to_be_hidden()
        expect(a.locator("#gy-coach-sample")).to_have_text("4 returns · 0 misses")
        # The winner's only non-Perfect return was 140 ms late on a 1024 ms dink.
        # The other player missed two opening feeds and a drive. Each player's
        # session must stay local, even while both have the result open.
        posts = []
        a.on("request", lambda req: posts.append(req.url) if req.method == "POST" else None)
        a.tap("#gy-coach-open")
        b.tap("#gy-coach-open")
        expect(a.locator("#gy-training-first")).to_have_text("Dink · Good")
        expect(a.locator("#gy-training-note")).to_contain_text("140 ms late")
        expect(b.locator("#gy-training-first")).to_have_text("Feed · Miss")
        b.tap("#gy-training-start")
        b.clock.fast_forward(900)
        b.clock.fast_forward(1300)
        b.tap("#gy-hit")
        expect(b.locator("#gy-shot-original")).to_have_text("Miss")
        expect(b.locator("#gy-shot-new")).to_have_text("Perfect · Center")
        b.tap("#gy-shot-again")
        b.keyboard.press("Escape")
        b.clock.fast_forward(3000)
        expect(b.locator("#gy-shots")).to_be_hidden()
        expect(b.locator("#gy-coach-sample")).to_have_text("4 returns · 3 misses")
        b.tap("#gy-coach-log")
        expect(b.locator("#gy-log-empty")).to_be_visible()
        b.tap("#gy-log-close")
        b.tap("#gy-coach-close")
        a.tap("#gy-training-start")
        for i, delay in enumerate([1024, 1164, 1400, 1164, 1024], 1):
            expect(a.locator("#gy-shot-try")).to_have_text(f"Shot {i} of 5")
            a.clock.fast_forward(900)
            expect(a.locator("#gy-window")).to_be_visible()
            a.clock.fast_forward(delay)
            if delay < 1400:
                a.tap("#gy-right")
            expect(a.locator("#gy-shot-feedback")).to_be_visible()
            expect(a.locator("#gy-shot-original")).to_have_text("Good · Center")
            if i < 5:
                expect(a.locator("#gy-shot-again")).to_have_text("Next shot")
                a.tap("#gy-shot-again")
        expect(a.locator("#gy-shot-try")).to_have_text("Set complete")
        expect(a.locator("#gy-training-summary")).to_have_text("4 returned · 2 improved")
        expect(a.locator("#gy-shot-perfect")).to_have_text("2 / 5 Perfect")
        expect(a.locator("#gy-shot-again")).to_have_text("Train again")
        a.tap("#gy-set-history")
        expect(a.locator("#gy-log-rate")).to_have_text("40%")
        expect(a.locator("#gy-log-selection")).to_contain_text("4 returned · 2 improved")
        expect(a.locator("#gy-log-shots li")).to_have_text("Dink 2 / 5")
        a.keyboard.press("Escape")
        expect(a.locator("#gy-training-log")).to_be_hidden()
        expect(a.locator("#gy-set-history")).to_be_focused()
        a.tap("#gy-shot-again")
        expect(a.locator("#gy-shot-try")).to_have_text("Shot 1 of 5")
        a.tap("#gy-shot-back")
        expect(a.locator("#gy-training-start")).to_be_focused()
        a.tap("#gy-coach-log")
        expect(a.locator("#gy-log-count")).to_have_text("1")
        a.tap("#gy-log-close")
        a.tap("#gy-coach-close")
        expect(a.locator("#gy-coach-sample")).to_have_text("4 returns · 0 misses")
        expect(a.locator("#gy-finals strong")).to_have_text("0 – 3")
        assert not posts
        a.tap("#gy-live-rival-result")
        expect(a.locator("#gy-live-history li")).to_contain_text("Kitchen")
        expect(a.locator("#gy-live-history strong")).to_have_text("3–0")
        a.tap("#gy-live-challenge")
        expect(b.locator("#gy-accept")).to_have_text("Play Kitchen")
        b.tap("#gy-accept")
        expect(a.locator("#gy-live")).to_be_visible()
        a.tap("#gy-forfeit")
        expect(b.locator("#gy-winner")).to_have_text("Kitchen Battle ended")
        expect(b.locator("#gy-live-rival-result")).to_be_hidden()
        assert not errors
        browser.close()


def test_training_history_records_and_account_isolation(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True)
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        ctx.add_cookies([cookies[0]])
        page = ctx.new_page()
        page.goto(origin + "/office/gym")

        def records():
            page.tap("#gy-rank-open")
            page.tap("#gy-training-open")
            expect(page.locator("#gy-training-log")).to_be_visible()

        records()
        expect(page.locator("#gy-log-empty")).to_be_visible()
        page.tap("#gy-log-close")
        expect(page.locator("#gy-training-open")).to_be_focused()
        # The first set holds both records even after it rolls off the chart.
        page.evaluate("""() => {
          const log = pickleTrainingHistory(document.getElementById("gym").dataset.me);
          const play = n => log.record(["drive","lob","dink","smash","normal"].map((style,i) => ({
            incoming:{style, rally:1}, grade:i<n ? "perfect" : i===4 ? undefined : "good", improved:i<n
          })));
          [5, 1, 3, 2, 0, 4].forEach(play);
        }""")
        page.reload()
        records()
        expect(page.locator("#gy-training-status")).to_have_text("6 sets · 50% Perfect")
        expect(page.locator("#gy-log-best")).to_have_text("5 Perfect · 5 improved")
        expect(page.locator("#gy-log-improved")).to_have_text("15")
        expect(page.locator("#gy-log-bars button")).to_have_count(5)
        expect(page.locator("#gy-log-bars button[aria-pressed=true]")).to_have_text("80%Latest")
        expect(page.locator("#gy-log-selection")).to_contain_text("4 returned · 4 improved")
        page.get_by_role("button", name="Set 2, 20% Perfect").tap()
        expect(page.locator("#gy-log-selection")).to_contain_text("4 returned · 1 improved")
        expect(page.locator("#gy-log-shots li").first).to_have_text("Return 1 / 6")
        expect(page.locator("#gy-log-tip")).to_contain_text("Focus on returns")
        assert page.locator("#gy-training-log").evaluate("d => d.scrollWidth <= d.clientWidth")
        # An existing record goes straight to the weakest type without a check.
        page.tap("#gy-adaptive-start")
        expect(page.locator("#gy-goal")).to_have_text("Return · Easy")
        page.tap("#gy-solo")
        ctx.add_cookies([cookies[1]])
        page.reload()
        records()
        expect(page.locator("#gy-log-empty")).to_be_visible()
        expect(page.locator("#gy-log-data")).to_be_hidden()
        browser.close()


def test_training_history_storage_errors_and_invalid_data(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        page.evaluate("""() => {
          const key = "office.gym.training.v1.1";
          localStorage.setItem(key, JSON.stringify({sets:1, improved:2, best:5, most:2,
            recent:[{at:1, perfect:5, returned:2, improved:2}], shots:{drive:{perfect:5,total:5}}}));
          const log = pickleTrainingHistory(1);
          window.finish = n => log.record(Array(n).fill({incoming:{rally:0, kitchen:true}, grade:"perfect", improved:false}));
          finish(4);
          document.getElementById("gy-records").showModal();
        }""")
        page.click("#gy-training-open")
        expect(page.locator("#gy-log-empty")).to_be_visible()
        page.click("#gy-log-close")
        page.evaluate("""() => {
          Storage.prototype.setItem = () => { throw new Error("quota"); };
          finish(5);
          finish(5);
        }""")
        page.click("#gy-training-open")
        expect(page.locator("#gy-log-note")).to_contain_text("until reload")
        expect(page.locator("#gy-log-count")).to_have_text("2")
        expect(page.locator("#gy-log-rate")).to_have_text("100%")
        expect(page.locator("#gy-log-shots li")).to_have_text("Feed 10 / 10")
        expect(page.locator("#gy-log-tip")).to_contain_text("Every shot was Perfect")
        browser.close()


def test_adaptive_training_check_pace_and_exit_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        now = datetime(2026, 12, 20, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        advance = page.clock.fast_forward

        def play_set(balls, perfect):
            for i, (style, ms) in enumerate(balls):
                expect(page.locator("#gy-ball-count")).to_have_text(f"Ball {i+1}/5")
                advance(420 if i else 1200)
                expect(page.locator("#gy-court-panel")).to_have_attribute("data-flight", style)
                if i < perfect:
                    advance(ms)
                    page.tap("#gy-hit")
                    advance(1450)
                    expect(page.locator("#gy-status")).to_have_text("Perfect!")
                else:
                    advance(ms + 550)
                    expect(page.locator("#gy-status")).to_have_text("Watch the ring")
                advance(1050)
            expect(page.locator("#gy-summary")).to_have_text(f"{perfect} returned · {perfect}/5 Perfect")
            expect(page.locator("#gy-award")).to_be_hidden()

        page.tap("#gy-rank-open")
        page.tap("#gy-training-open")
        page.tap("#gy-adaptive-check")
        play_set([("serve", 1520), ("drive", 1200), ("dink", 1480), ("lob", 1740), ("smash", 980)], 4)
        expect(page.locator("#gy-again")).to_have_text("Train smashes · Easy")
        expect(page.locator("#gy-mastery-award")).to_be_hidden()
        page.tap("#gy-reselect")
        expect(page.locator("#gy-adaptive-start")).to_have_text("Train smashes ›")
        expect(page.locator("#gy-adaptive-pace")).to_have_text("Easy")
        page.tap("#gy-adaptive-start")
        play_set([("smash", 1240)] * 5, 4)
        expect(page.locator("#gy-mastery-award b")).to_have_text("Smash · Bronze")
        expect(page.locator("#gy-winner")).to_have_text("Pace up!")
        expect(page.locator("#gy-again")).to_have_text("Train smashes · Match")
        page.tap("#gy-again")
        play_set([("smash", 980)] * 5, 5)
        expect(page.locator("#gy-mastery-award b")).to_have_text("Smash · Silver")
        expect(page.locator("#gy-again")).to_have_text("Train smashes · Fast")
        page.tap("#gy-again")
        play_set([("smash", 800)] * 5, 1)
        expect(page.locator("#gy-mastery-award")).to_be_hidden()
        expect(page.locator("#gy-winner")).to_have_text("Slower pace")
        expect(page.locator("#gy-again")).to_have_text("Train smashes · Match")
        page.tap("#gy-again")
        advance(1500)
        page.tap("#gy-hold")
        advance(5000)
        page.tap("#gy-continue")
        page.tap("#gy-solo")
        advance(5000)
        expect(page.locator("#gy-map")).to_be_visible()
        page.reload()
        page.tap("#gy-rank-open")
        page.tap("#gy-training-open")
        expect(page.locator("#gy-log-count")).to_have_text("4")
        expect(page.locator("#gy-log-improved")).to_have_text("0")
        expect(page.locator("#gy-log-rate")).to_have_text("70%")
        expect(page.locator("#gy-log-selection")).to_contain_text("Smash · 1/5 Perfect")
        expect(page.locator("#gy-adaptive-pace")).to_have_text("Match")
        expect(page.locator("#gy-log-shots li").first).to_have_text("Smash 10 / 16")
        page.tap("#gy-mastery-open")
        expect(page.locator("#gy-mastery-grid [data-kind=smash] small")).to_have_text("Silver")
        expect(page.locator("#gy-crest-count")).to_have_text("0 / 7")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        expect(page.locator("#gy-combo-records b")).to_have_text(["—"] * 4)
        assert not errors
        browser.close()


def test_adaptive_training_weakest_type_and_independent_paces(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        page.evaluate("""() => {
          const log = pickleTrainingHistory(1, drill => window.drill = drill);
          const sample = (style, perfect) => log.record(Array.from({length:5}, (_,i) =>
            ({incoming:{style, rally:1}, grade:i<perfect ? "perfect" : "good"})));
          sample("drive", 1);
          sample("lob", 2);
          window.train = hits => {
            for (let i=0; i<5; i++) {
              const perfect = i<hits;
              drill.judge({perfect, delta:perfect ? 0 : 120, play:{quality:perfect ? "perfect" : "good"}});
            }
            log.finish(drill);
          };
          window.start = () => {
            document.getElementById("gy-training-open").click();
            document.getElementById("gy-adaptive-start").click();
            return [drill.kind, drill.level, drill.feed().ball.flightMs];
          };
        }""")
        assert page.evaluate("start()") == ["drive", 0, 1460]
        page.evaluate("train(0)")
        # At the floor a missed set stays Easy. Then two good sets move
        # drives above lobs and the next recommendation switches to lobs.
        assert page.evaluate("start()") == ["drive", 0, 1460]
        page.evaluate("train(5)")
        assert page.evaluate("start()") == ["drive", 1, 1200]
        page.evaluate("train(5)")
        assert page.evaluate("start()") == ["lob", 1, 1740]
        for hits in (2, 3):
            page.evaluate("train(" + str(hits) + ")")
            expect(page.locator("#gy-again")).to_have_text("Train lobs · Match")
            page.evaluate("document.getElementById('gy-again').click()")
        page.evaluate("train(5)")
        page.evaluate("document.getElementById('gy-again').click()")
        page.evaluate("train(5)")
        expect(page.locator("#gy-again")).to_have_text("Train lobs · Fast")
        assert page.evaluate("start()") == ["drive", 2, 1020]
        browser.close()


def test_shot_mastery_fast_unlock_equip_and_account_switch(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 20, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        advance = page.clock.fast_forward

        def collection():
            page.tap("#gy-rank-open")
            page.tap("#gy-training-open")
            page.tap("#gy-mastery-open")
            expect(page.locator("#gy-mastery-grid button[data-kind]")).to_have_count(7)
            page.tap("#gy-mastery-grid [data-kind=drive]")

        def drive(ms, hits):
            for i in range(5):
                advance(420 if i else 1200)
                expect(page.locator("#gy-court-panel")).to_have_attribute("data-flight", "drive")
                if i < hits:
                    advance(ms)
                    page.tap("#gy-hit")
                    advance(1450)
                else:
                    advance(ms + 500)
                advance(1050)
            expect(page.locator("#gy-result")).to_be_visible()

        collection()
        expect(page.locator("#gy-mastery-play")).to_have_text("Train drives · Easy")
        page.tap("#gy-mastery-play")
        drive(1460, 3)
        expect(page.locator("#gy-mastery-award")).to_be_hidden()
        for ms, rank in [(1460, "Bronze"), (1200, "Silver"), (1020, "Gold")]:
            page.tap("#gy-again")
            drive(ms, 4)
            expect(page.locator("#gy-mastery-award b")).to_have_text("Drive · " + rank)
        page.tap("#gy-mastery-award")
        expect(page.locator("#gy-mastery-goal")).to_contain_text("5/5 Perfect")
        expect(page.locator("#gy-crest-equip")).to_be_hidden()
        page.keyboard.press("Escape")
        expect(page.locator("#gy-mastery-award")).to_be_focused()
        page.tap("#gy-again")
        drive(1020, 5)
        expect(page.locator("#gy-mastery-award small")).to_have_text("Court crest unlocked")
        page.tap("#gy-mastery-award")
        expect(page.locator("#gy-crest-count")).to_have_text("1 / 7")
        page.tap("#gy-crest-equip")
        expect(page.locator("#gy-crest-equip")).to_have_text("Remove crest")
        page.tap("#gy-mastery-play")
        expect(page.locator("#gy-court-crest")).to_be_visible()
        expect(page.locator("#gy-court-crest .gy-crest-mark")).to_have_attribute("href", "#gy-mark-drive")
        drive(1020, 5)
        expect(page.locator("#gy-mastery-award")).to_be_hidden()
        page.reload()
        collection()
        expect(page.locator("#gy-crest-equip")).to_have_text("Remove crest")
        page.tap("#gy-crest-equip")
        expect(page.locator("#gy-crest-equip")).to_have_text("Equip crest")
        page.tap("#gy-mastery-play")
        expect(page.locator("#gy-court-crest")).to_be_hidden()
        page.tap("#gy-solo")
        ctx.add_cookies([cookies[1]])
        page.reload()
        collection()
        expect(page.locator("#gy-mastery-name")).to_have_text("Drive · Unranked")
        expect(page.locator("#gy-crest-count")).to_have_text("0 / 7")
        assert not errors
        browser.close()


def test_shot_mastery_all_kinds_legacy_records_and_storage_failure(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        page.evaluate("""() => {
          const key = "office.gym.training.v1.1";
          localStorage.setItem(key, JSON.stringify({sets:1, best:5, most:2, improved:2, crest:"drive",
            recent:[{at:1, perfect:5, returned:5, improved:2}],
            shots:{serve:{perfect:4,total:4}, drive:{perfect:1,total:1,mastery:4}}}));
          const log = pickleTrainingHistory(1, drill => window.drill = drill);
          window.show = () => {
            document.getElementById("gy-training-open").click();
            document.getElementById("gy-mastery-open").click();
          };
          window.play = hits => {
            for (let i=0; i<5; i++) drill.judge(i<hits ? {perfect:true, play:{quality:"perfect"}} : null);
            log.finish(drill);
          };
          show();
        }""")
        expect(page.locator("#gy-log-count")).to_have_text("1")
        expect(page.locator("#gy-crest-count")).to_have_text("0 / 7")
        expect(page.locator("#gy-mastery-play")).to_have_text("Train serves · Fast")
        page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('quota'); }; }")
        # First-try Fast starts from the saved pace. Unseen types start at Easy.
        for kind in ("serve", "drive", "dink", "lob", "smash", "normal", "feed"):
            page.tap(f"#gy-mastery-grid [data-kind={kind}]")
            for level in ([2] if kind in ("serve", "drive") else [0, 1, 2]):
                page.tap("#gy-mastery-play")
                assert page.evaluate("[drill.kind, drill.level]") == [kind, level]
                page.evaluate("play(5); show()")
            expect(page.locator("#gy-mastery-name")).to_contain_text("Gold")
            page.tap("#gy-crest-equip")
            expect(page.locator("#gy-court-crest .gy-crest-mark")).to_have_attribute("href", "#gy-mark-" + kind)
        expect(page.locator("#gy-mastery-note")).to_contain_text("until reload")
        expect(page.locator("#gy-crest-count")).to_have_text("7 / 7")
        expect(page.locator("#gy-mastery-grid [data-rank='4']")).to_have_count(7)
        expect(page.locator("#gy-mastery-grid small", has_text="Equipped")).to_have_count(1)
        browser.close()


def test_mastery_gauntlet_incomplete_run_and_storage_failure(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        page.goto(origin + "/office/gym")
        page.evaluate("""() => {
          const key = "office.gym.training.v1.1";
          localStorage.setItem(key, JSON.stringify({sets:1, best:5, most:0, improved:0,
            recent:[{at:1, perfect:5, returned:5, improved:0}],
            shots:{drive:{perfect:5,total:5,mastery:4,level:2}}, gauntletBest:8, crest:"gauntlet"}));
          const log = pickleTrainingHistory(1, drill => window.drill = drill);
          window.show = () => {
            document.getElementById("gy-training-open").click();
            document.getElementById("gy-mastery-open").click();
          };
          window.finish = hits => {
            for (let i=0; i<hits; i++) drill.judge({perfect:true, play:{quality:"perfect"}});
            log.finish(drill);
          };
          show();
        }""")
        page.click("#gy-gauntlet")
        expect(page.locator("#gy-gauntlet small")).to_have_text("7 shots")
        expect(page.locator("#gy-crest-equip")).to_be_hidden()
        expect(page.locator("#gy-court-crest .gy-crest-mark")).not_to_have_attribute("href", "#gy-mark-gauntlet")
        page.click("#gy-mastery-play")
        page.evaluate("finish(6)")
        expect(page.locator("#gy-gauntlet small")).to_have_text("7 shots")
        page.evaluate("""() => {
          Storage.prototype.setItem = () => { throw new Error("quota"); };
          finish(1);
          show();
        }""")
        expect(page.locator("#gy-mastery-note")).to_contain_text("until reload")
        expect(page.locator("#gy-gauntlet small")).to_have_text("Best 7/7")
        expect(page.locator("#gy-crest-equip")).to_be_visible()
        expect(page.locator("#gy-log-count")).to_have_text("1")
        expect(page.locator("#gy-crest-count")).to_have_text("1 / 7")
        page.click("#gy-mastery-grid [data-kind=drive]")
        expect(page.locator("#gy-mastery-play")).to_have_text("Train drives · Fast")
        browser.close()


def _play_gauntlet(page, perfect):
    from playwright.sync_api import expect

    advance = page.clock.fast_forward
    times = {"Serve": 1520, "Drive": 1200, "Dink": 1480, "Lob": 1740, "Smash": 980,
             "Return": 1420, "Feed": 1300}
    order = []
    for i in range(7):
        expect(page.locator("#gy-ball-count")).to_have_text(f"Ball {i + 1}/7")
        name, pace = page.locator("#gy-goal").inner_text().split(" · ")
        assert pace == "Match"
        order.append(name)
        advance(420 if i else 1200)
        ms = times[name]
        if i <= perfect:
            advance(ms if i < perfect else ms + 115)
            page.tap("#gy-hit")
            advance(1450)
        else:
            advance(ms + 550)
        advance(1050)
    assert sorted(order) == sorted(times)
    expect(page.locator("#gy-gauntlet-recap span")).to_have_count(7)
    expect(page.locator("#gy-gauntlet-recap [data-grade=perfect]")).to_have_count(perfect)
    expect(page.locator("#gy-award")).to_be_hidden()
    return order


def test_mastery_gauntlet_shuffles_scores_and_unlocks_on_phone(gym_server):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 20, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))
        advance = page.clock.fast_forward

        def choose():
            page.tap("#gy-rank-open")
            page.tap("#gy-training-open")
            page.tap("#gy-mastery-open")
            page.tap("#gy-gauntlet")
            expect(page.locator("#gy-mastery-name")).to_have_text("Mastery Gauntlet")

        choose()
        expect(page.locator("#gy-crest-equip")).to_be_hidden()
        # Pin opposite ends of the shuffle so this never relies on chance.
        page.evaluate("() => { Math.random = () => 0.99; }")
        page.tap("#gy-mastery-play")
        first = _play_gauntlet(page, 5)
        expect(page.locator("#gy-summary")).to_have_text("5/7 Perfect · Best 5/7")
        expect(page.locator("#gy-gauntlet-recap [data-grade=miss]")).to_have_count(1)
        expect(page.locator("#gy-mastery-award")).to_be_hidden()
        page.evaluate("() => { Math.random = () => 0; }")
        page.tap("#gy-again")
        assert _play_gauntlet(page, 7) != first
        expect(page.locator("#gy-winner")).to_have_text("Perfect run!")
        expect(page.locator("#gy-mastery-award b")).to_have_text("All-Rounder")
        page.tap("#gy-mastery-award")
        expect(page.locator("#gy-crest-count")).to_have_text("0 / 7")
        page.tap("#gy-crest-equip")
        page.tap("#gy-mastery-play")
        expect(page.locator("#gy-court-crest")).to_be_visible()
        expect(page.locator("#gy-court-crest .gy-crest-mark")).to_have_attribute("href", "#gy-mark-gauntlet")
        _play_gauntlet(page, 7)
        expect(page.locator("#gy-mastery-award")).to_be_hidden()
        page.tap("#gy-again")
        _play_gauntlet(page, 2)
        expect(page.locator("#gy-summary")).to_have_text("2/7 Perfect · Best 7/7")
        page.tap("#gy-again")
        advance(1500)
        page.tap("#gy-hold")
        advance(5000)
        page.tap("#gy-continue")
        page.tap("#gy-solo")
        advance(5000)
        expect(page.locator("#gy-map")).to_be_visible()
        page.reload()
        choose()
        expect(page.locator("#gy-crest-equip")).to_have_text("Remove crest")
        page.tap("#gy-crest-equip")
        expect(page.locator("#gy-gauntlet small")).to_have_text("Best 7/7")
        expect(page.locator("#gy-log-empty")).to_be_visible()
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        ctx.add_cookies([cookies[1]])
        page.reload()
        choose()
        expect(page.locator("#gy-gauntlet small")).to_have_text("7 shots")
        expect(page.locator("#gy-crest-equip")).to_be_hidden()
        assert not errors
        browser.close()


def test_daily_gauntlet_same_shots_retries_and_account_switch_on_phone(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    import tzutil as tz
    monkeypatch.setattr(tz, "now_local", lambda: datetime(2026, 12, 20, 9))

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 20, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(1)
        page.clock.pause_at(now + timedelta(minutes=1))

        def choose():
            page.tap("#gy-rank-open")
            page.tap("#gy-training-open")
            page.tap("#gy-mastery-open")
            page.tap("#gy-daily-gauntlet")
            expect(page.locator("#gy-mastery-name")).to_have_text("Daily Gauntlet")

        choose()
        expect(page.locator("#gy-gauntlet-date")).to_have_text("Dec 20 · 7 shots")
        expect(page.locator("#gy-gauntlet-streak")).to_have_text("Start a streak")
        page.tap("#gy-mastery-play")
        order = _play_gauntlet(page, 4)
        expect(page.locator("#gy-gauntlet-day")).to_have_text("Dec 20 · 1-day streak")
        expect(page.locator("#gy-summary")).to_have_text("4/7 Perfect · Daily best 4/7")
        page.tap("#gy-again")
        assert _play_gauntlet(page, 6) == order
        expect(page.locator("#gy-winner")).to_have_text("New daily best!")
        page.tap("#gy-again")
        assert _play_gauntlet(page, 2) == order
        expect(page.locator("#gy-summary")).to_have_text("2/7 Perfect · Daily best 6/7")
        page.tap("#gy-reselect")
        expect(page.locator("#gy-gauntlet-date")).to_have_text("Dec 20 · Best 6/7")
        expect(page.locator("#gy-mastery-play")).to_have_text("Retry today’s run")
        page.reload()
        choose()
        expect(page.locator("#gy-gauntlet-streak")).to_have_text("1-day streak")
        expect(page.locator("#gy-gauntlet-date")).to_have_text("Dec 20 · Best 6/7")
        expect(page.locator("#gy-gauntlet small")).to_have_text("7 shots")
        expect(page.locator("#gy-rank-total")).to_have_text("0 XP")
        expect(page.locator("#gy-log-empty")).to_be_visible()
        ctx.add_cookies([cookies[1]])
        page.reload()
        choose()
        expect(page.locator("#gy-gauntlet-streak")).to_have_text("Start a streak")
        expect(page.locator("#gy-gauntlet-date")).to_have_text("Dec 20 · 7 shots")
        page.tap("#gy-mastery-play")
        assert _play_gauntlet(page, 7) == order
        expect(page.locator("#gy-winner")).to_have_text("Perfect run!")
        expect(page.locator("#gy-mastery-award")).to_be_hidden()
        page.tap("#gy-reselect")
        page.tap("#gy-gauntlet")
        expect(page.locator("#gy-crest-equip")).to_be_hidden()
        page.tap("#gy-mastery-play")
        expect(page.locator("#gy-gauntlet-day")).to_be_hidden()
        assert not errors
        browser.close()


def test_daily_gauntlet_midnight_streak_and_storage_failure(gym_server, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect
    import tzutil as tz

    monkeypatch.setattr(tz, "now_local", lambda: datetime(2026, 12, 31, 23, 55))
    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(timezone_id="America/New_York")
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        now = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.goto(origin + "/office/gym")
        page.clock.pause_at(now + timedelta(seconds=30))
        page.evaluate("""() => {
          const key = "office.gym.training.v1.1";
          localStorage.setItem(key, JSON.stringify({sets:0, best:0, most:0, improved:0, recent:[], shots:{},
            gauntletBest:5, dailyGauntlet:{day:999999, best:8, streak:-1}}));
          const log = pickleTrainingHistory(1, drill => window.drill = drill);
          window.show = () => {
            document.getElementById("gy-training-open").click();
            document.getElementById("gy-mastery-open").click();
            document.getElementById("gy-daily-gauntlet").click();
          };
          window.hit = count => {
            for (let i=0; i<count; i++) drill.judge({perfect:true, play:{quality:"perfect"}});
            log.finish(drill);
            return drill.results.map(r => [r.type, r.incoming.lane, r.incoming.flightMs]);
          };
          show();
        }""")
        date = page.locator("#gy-gauntlet-date")
        streak = page.locator("#gy-gauntlet-streak")
        play = page.locator("#gy-mastery-play")
        expect(date).to_have_text("Dec 31 · 7 shots")
        expect(streak).to_have_text("Start a streak")
        play.click()
        page.evaluate("hit(6)")
        expect(streak).to_have_text("Start a streak")
        page.clock.fast_forward(301000)
        yesterday = page.evaluate("hit(1)")
        expect(page.locator("#gy-gauntlet-day")).to_have_text("Dec 31 · 1-day streak")
        expect(page.locator("#gy-again")).to_have_text("Play today’s run")
        page.evaluate("show()")
        expect(date).to_have_text("Jan 1 · 7 shots")
        expect(streak).to_have_text("1-day streak")
        play.click()
        today = page.evaluate("hit(7)")
        assert len({r[0] for r in today}) == 7
        assert [r[0] for r in today] != [r[0] for r in yesterday]
        expect(streak).to_have_text("2-day streak")
        page.evaluate("show()")
        play.click()
        assert page.evaluate("hit(7)") == today
        page.evaluate("show()")
        expect(streak).to_have_text("2-day streak")
        expect(date).to_have_text("Jan 1 · Best 7/7")
        expect(page.locator("#gy-gauntlet small")).to_have_text("Best 5/7")
        page.clock.fast_forward(86400000)
        expect(date).to_have_text("Jan 2 · 7 shots")
        expect(play).to_have_text("Play today’s run")
        expect(streak).to_have_text("2-day streak")
        page.clock.fast_forward(86400000)
        expect(streak).to_have_text("Start a streak")
        play.click()
        page.evaluate("""() => {
          Storage.prototype.setItem = () => { throw new Error("quota"); };
          hit(7);
          show();
        }""")
        expect(streak).to_have_text("1-day streak")
        expect(date).to_have_text("Jan 3 · Best 7/7")
        expect(page.locator("#gy-mastery-note")).to_contain_text("until reload")
        play.click()
        page.clock.fast_forward(2 * 86400000)
        page.evaluate("hit(7)")
        expect(page.locator("#gy-gauntlet-day")).to_contain_text("Run expired")
        expect(streak).to_have_text("Start a streak")
        browser.close()


@pytest.mark.parametrize("doubles", [False, True])
def test_classic_on_phone(gym_server, monkeypatch, doubles):
    import re
    from datetime import datetime, timedelta, timezone
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    enter(101, "Mint")
    if doubles:
        enter(102, "Pip")
        enter(103, "Sky")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  reduced_motion="reduce" if doubles else "no-preference")
        ctx.add_cookies([cookies[1]])
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        start = datetime(2026, 10, 20, tzinfo=timezone.utc)
        page.clock.install(time=start)
        page.clock.pause_at(start + timedelta(seconds=1))
        page.goto(origin + "/office/gym")
        expect(page.locator("#gy-people li")).to_have_count(4 if doubles else 2)
        me = int(page.locator("#gym").get_attribute("data-me"))
        page.tap("#gy-challenge")
        if doubles:
            page.tap("#gy-pairs-open")
            page.tap("[data-format=classic]")
            expect(page.locator("#gy-pairs-rule")).to_contain_text("Win by two")
            for width, height in ((320, 568), (844, 390), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                assert page.locator("[data-format=classic]").evaluate("""el => {
                  const r = el.getBoundingClientRect();
                  return r.width >= 44 && r.height >= 44 && r.left >= 0 && r.right <= innerWidth &&
                    el.scrollWidth <= el.clientWidth;
                }""")
            with page.expect_response("**/office/gym/pairs"):
                page.tap("[data-pair-side='0']")
            assert _pairs()["classic"]
            assert gym.pairs_action(101, "join", 0) == "pairs_stale"
            for uid in (101, 102, 103):
                assert gym.pairs_action(uid, "join", int(uid > 101), classic=True) is None
            for uid in (101, 102, 103):
                assert gym.pairs_action(uid, "ready", call=_pairs()["call"], classic=True) is None
            page.tap("#gy-pairs-ready")
        else:
            page.tap("[data-mode=classic]")
            with page.expect_response("**/office/gym/challenge"):
                page.tap("#gy-people button")
            assert gym.accept(101, me, classic=True) is None
        expect(page.locator("#gy-games")).to_have_text("0–0–2" if doubles else "0–0")
        panel = page.locator("#gy-court-panel")
        now[0] += 2
        page.clock.fast_forward(1900)
        expect(panel).to_have_attribute("data-flight", "serve")
        m = _link_hit(gym.match_state()["turn"], lane=1)
        expect(panel).to_have_attribute("data-flight", "drive")
        assert m["turn"] == me
        page.clock.run_for(1050)
        expect(page.locator("#gy-mark")).to_have_text("IN")
        # Take the third shot down the middle. Dink is available again
        # after the deep third-shot drop window has closed.
        page.clock.run_for(220)
        with page.expect_response("**/office/gym/hit") as response:
            page.keyboard.press("Space")
            page.clock.run_for(100)
        assert response.value.ok
        expect(page.locator("#gy-rally")).to_have_text("2")
        m = _link_hit(gym.match_state()["turn"], lane=1)
        assert m["turn"] == me
        expect(page.locator("#gy-rally")).to_have_text("3")
        page.clock.run_for(1050)
        page.locator("[data-choice=dink]").evaluate("el => el.click()")
        with page.expect_response("**/office/gym/hit") as response:
            page.keyboard.press("Space")
            page.clock.run_for(240)
        assert response.value.ok
        m = gym.match_state()
        assert m["cord"] and m["quality"] == "good"
        expect(panel).to_have_attribute("data-flight", "dink")
        page.clock.run_for(1300)
        expect(page.locator("#gy-flight-label")).to_have_text("Net cord · Play on")
        _link_hit(m["turn"], grade="weak", lane=-1)
        expect(page.locator("#gy-mark")).to_have_text("OUT")
        expect(page.locator("#gy-status")).to_contain_text("Out")
        for _ in range(9):
            now[0] += 2
            _award_miss()
        expect(page.locator("#gy-games")).to_have_text("10–0–2" if doubles else "10–0")
        expect(page.locator("#gy-live")).to_have_class(re.compile(".*gy-decider.*"))
        now[0] += 2
        page.clock.fast_forward(1900)
        expect(panel).to_have_attribute("data-flight", "serve")
        _link_hit(gym.match_state()["turn"], grade="weak", choice="dink")
        if not doubles:
            expect(page.locator("#gy-playback")).to_be_visible()
            page.clock.run_for(2800)
            expect(page.locator("#gy-mark")).to_have_text("NET")
            page.clock.run_for(1200)
        expect(page.locator("#gy-result")).to_be_visible()
        expect(page.locator("#gy-summary")).to_contain_text("Net")
        if doubles:
            expect(page.locator("#gy-victory-partner svg").first).to_be_visible()
        page.tap("#gy-coach-open")
        expect(page.locator("#gy-defense")).to_contain_text("2 of 2 returned")
        page.tap("#gy-coach-close")
        if doubles:
            page.tap("#gy-pairs-next")
            expect(page.locator("#gy-vote-format")).to_have_text("Classic 11")
        else:
            with page.expect_response("**/office/gym/challenge"):
                page.tap("#gy-rematch")
            assert gym.accept(101, me) == "no_invite"
            assert gym.accept(101, me, classic=True) is None
            expect(page.locator("#gy-games")).to_have_text("0–0")
            for _ in range(10):
                now[0] += 2
                _award_miss()
            expect(page.locator("#gy-games")).to_have_text("10–0")
            now[0] += 2
            page.clock.fast_forward(1900)
            expect(panel).to_have_attribute("data-flight", "serve")
            _link_hit(101, lane=1)
            expect(page.locator("#gy-rally")).to_have_text("1")
            page.clock.fast_forward(1280)
            _link_hit(me, lane=1)
            expect(page.locator("#gy-rally")).to_have_text("2")
            _award_miss()
            expect(page.locator("#gy-replay-title")).to_have_text("Winning shot")
            page.clock.run_for(1200)
            expect(page.locator("#gy-gap")).to_be_visible()
            page.keyboard.press("Escape")
            expect(page.locator("#gy-gap")).to_be_hidden()
        assert not errors
        browser.close()


def test_find_fourth_on_phones(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []
        first, fourth = [_doubles_phone(browser, cookie, origin, errors) for cookie in cookies[:2]]
        me, replacement = [int(page.locator("#gym").get_attribute("data-me")) for page in (first, fourth)]
        streams = [enter(uid, pet) for uid, pet in ((101, "Mint"), (102, "Sky"), (103, "Pip"))]
        old = [101, me, 102, 103]
        for i, uid in enumerate(old):
            assert gym.pairs_action(uid, "join", i // 2, classic=True) is None
        for uid in old:
            assert gym.pairs_action(uid, "ready", call=_pairs()["call"], classic=True) is None
        expect(first.locator("#gy-live")).to_be_visible()
        gym.leave(101, streams[0])
        expect(first.locator("#gy-result")).to_be_visible()
        expect(fourth.locator("#gy-refill-open")).to_be_hidden()
        first.tap("#gy-refill-open")
        expect(first.locator("#gy-refill-format")).to_have_text("Classic 11")
        expect(first.locator("#gy-refill-teams b")).to_have_text(["Open", "You", "Sky", "Pip"])
        first.tap("#gy-refill-join")
        expect(first.locator("#gy-refill-join")).to_have_text("Withdraw")
        assert not any(_pairs()["teams"]) and gym.match_state() is None
        fourth.tap("#gy-done")
        fourth.tap("#gy-challenge")
        expect(fourth.locator("#gy-pairs-preview")).to_contain_text("Open seat")
        fourth.tap("#gy-pairs-open")
        expect(fourth.locator("#gy-refill-join")).to_have_text("Join open seat")
        call = _pairs()["refill"]["call"]
        assert gym.pairs_action(102, "refill", call=call) is None
        expect(fourth.locator("#gy-refill-note")).to_contain_text("2/4")
        fourth.tap("#gy-refill-join")
        expect(first.locator("#gy-refill-note")).to_contain_text("3/4")
        assert gym.pairs_action(103, "refill", call=call) is None
        for page in (first, fourth):
            expect(page.locator("#gy-refill")).to_be_hidden()
            expect(page.locator("#gy-pairs-ready")).to_be_enabled()
            page.tap("#gy-pairs-ready")
        expect(first.locator("#gy-pairs-status")).to_have_text("2/4 ready")
        assert _pairs()["teams"] == [[replacement, me], [102, 103]]
        assert gym.match_state() is None
        for uid in (102, 103):
            assert gym.pairs_action(uid, "ready", call=_pairs()["call"], classic=True) is None
        expect(fourth.locator("#gy-games")).to_have_text("0–0–2")
        assert not errors
        browser.close()


def test_weekly_pvp_on_phone(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                  timezone_id="America/Los_Angeles")
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        page.clock.install()
        page.goto(origin + "/office/gym")
        page.evaluate("""() => {
          document.querySelector("#gym").dataset.officeNow = "2026-12-27T23:58:00";
          const people = new Map([[1,{pet:"Sky"}],[2,{pet:"Clover"}],[3,{pet:"Pip"}]]);
          window.invites = [];
          window.tracker = pickleLiveRivals(1, 5, people, async () => "", id => ({play:() => invites.push(id)}));
          window.play = (n,won) => {
            const ev = {match:{a:1,b:2,score:{1:won?5:3,2:won?3:5}}, reason:"points",
              winner:won?1:2, result_id:String(n)};
            tracker.record(ev);
            tracker.result(ev);
          };
          window.cover = (n,covers) => {
            const ev = {match:{teams:[[1,2],[3,4]], score:{1:5,3:2},
              partnerships:[{best:8, covers:[covers,0], drives:[0,0]}]}, reason:"points",result_id:String(n)};
            tracker.record(ev);
            tracker.result(ev);
          };
          play(1,true); play(2,false); play(1,true); play(3,true); play(4,false);
          document.getElementById("gy-live-rivals-open").click();
        }""")
        expect(page.locator("#gy-week-race strong")).to_have_text("2–2")
        expect(page.locator("#gy-live-challenge")).to_have_text("Play the decider")
        expect(page.locator("#gy-live-rival-result")).to_contain_text("Week tied")
        page.tap("#gy-live-challenge")
        assert page.evaluate("invites") == [2]
        page.evaluate("""() => {
          play(5,true); play(6,false);
          document.getElementById("gy-live-rivals-open").click();
        }""")
        expect(page.locator("#gy-week-race strong")).to_have_text("3–2")
        expect(page.locator("#gy-live-losses")).to_have_text("3")
        page.evaluate("cover(7,2); cover(7,2)")
        page.tap("#gy-rival-partners")
        expect(page.locator("#gy-week-covers strong")).to_have_text("2/3")
        expect(page.locator("#gy-live-rival-result")).to_contain_text("One more")
        page.evaluate("cover(8,2); tracker.refresh()")
        expect(page.locator("#gy-week-covers strong")).to_have_text("3/3")
        page.clock.fast_forward(125000)
        expect(page.locator("#gy-week-covers strong")).to_have_text("0/3")
        expect(page.locator("#gy-partner-covers b")).to_have_text("4")
        expect(page.locator("#gy-live-rival-result")).to_have_text("Together 2–0 ›")
        page.tap("#gy-rival-singles")
        expect(page.locator("#gy-week-race strong")).to_have_text("0–0")
        expect(page.locator("#gy-live-wins")).to_have_text("3")
        browser.close()


def test_weekly_decider_rematch_on_phone(gym_server, monkeypatch):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []
        page = _doubles_phone(browser, cookies[0], origin, errors)
        me = int(page.locator("#gym").get_attribute("data-me"))
        enter(101, "Mint")
        expect(page.locator("#gy-people li")).to_have_count(2)
        for server, receiver in [(me, 101), (101, me)] * 2:
            assert gym.challenge(server, receiver, clutch=True) is None
            assert gym.accept(receiver, server, clutch=True) is None
            expect(page.locator("#gy-live")).to_be_visible()
            _award_miss()
            expect(page.locator("#gy-result")).to_be_visible()
        expect(page.locator("#gy-live-rival-result")).to_have_text("Week tied 2–2 ›")
        page.tap("#gy-live-rival-result")
        expect(page.locator("#gy-week-race strong")).to_have_text("2–2")
        page.tap("#gy-live-rivals-close")
        expect(page.locator("#gy-rematch")).to_have_text("Play the decider")
        with page.expect_response("**/office/gym/challenge"):
            page.tap("#gy-rematch")
        assert gym.accept(101, me) == "no_invite"
        assert gym.accept(101, me, clutch=True) is None
        expect(page.locator("#gy-live")).to_be_visible()
        _award_miss()
        expect(page.locator("#gy-live-rival-result")).to_have_text("Week won! ›")
        expect(page.locator("#gy-rematch")).to_have_text("Clutch rematch")
        assert not errors
        browser.close()


@pytest.mark.parametrize("doubles", [False, True])
def test_private_play_on_phones(gym_server, monkeypatch, doubles):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)

    def open_history(page):
        page.tap("#gy-rank-open")
        page.tap("#gy-show-rivals")
        page.tap("#gy-live-rivals-open")
        if doubles:
            page.tap("#gy-rival-partners")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []
        a, b = [_doubles_phone(browser, cookie, origin, errors) for cookie in cookies[:2]]
        expect(a.locator("#gy-people li")).to_have_count(2)
        me, peer = [int(p.locator("#gym").get_attribute("data-me")) for p in (a, b)]
        open_history(a)
        a.tap("#gy-private-open")
        expect(a.locator("#gy-window-empty")).to_be_visible()
        a.tap("#gy-sync-toggle")
        expect(a.locator("#gy-sync-state")).to_have_text("Sync on")
        a.tap("#gy-private-close")
        a.tap("#gy-live-rivals-close")
        a.keyboard.press("Escape")
        if doubles:
            enter(101, "Mint")
            enter(102, "Sky")
            lineup = (me, peer, 101, 102)
            for i, uid in enumerate(lineup):
                assert gym.pairs_action(uid, "join", i // 2) is None
            for uid in lineup:
                assert gym.pairs_action(uid, "ready", call=_pairs()["call"]) is None
        else:
            assert gym.challenge(me, peer, clutch=True) is None
            assert gym.accept(peer, me, clutch=True) is None
        expect(a.locator("#gy-live")).to_be_visible()
        if doubles:
            for _ in range(gym.WIN_POINTS):
                _rotation_point(0)
        else:
            _award_miss()
        for page, source in ((a, "Account"), (b, "This browser")):
            page.tap("#gy-live-rival-result", timeout=12000)
            expect(page.locator("#gy-private-source")).to_have_text(source)
            page.tap("#gy-private-open")
            expect(page.locator("#gy-window-label")).to_contain_text("2v2" if doubles else "1v1")
            page.tap("#gy-window-save")
            expect(page.locator("#gy-window-offer")).to_contain_text("Both free" if page == b else "No shared time")
        a.tap("#gy-private-close")
        a.tap("#gy-private-open")
        expect(a.locator("#gy-window-offer")).to_contain_text("Both free")
        a.set_viewport_size({"width": 320, "height": 568})
        assert a.locator("#gy-private").evaluate("el => el.scrollWidth <= el.clientWidth")
        a.set_viewport_size({"width": 568, "height": 320})
        assert a.locator("#gy-private").evaluate("el => el.scrollWidth <= el.clientWidth")
        a.tap("#gy-window-clear")
        expect(a.locator("#gy-window-message")).to_have_text("Play time removed.")
        other = _doubles_phone(browser, cookies[0], origin, errors)
        open_history(other)
        expect(other.locator("#gy-private-source")).to_have_text("Account")
        expect(other.locator("#gy-partner-record" if doubles else "#gy-live-wins")).to_have_text("1W · 0L" if doubles else "1")
        other.tap("#gy-private-open")
        other.tap("#gy-sync-view")
        expect(other.locator("#gy-private-source")).to_have_text("This browser")
        expect(other.locator("#gy-partner-empty" if doubles else "#gy-live-rivals-empty")).to_be_visible()
        other.tap("#gy-private-open")
        other.tap("#gy-sync-view")
        expect(other.locator("#gy-private-source")).to_have_text("Account")
        other.tap("#gy-private-open")
        expect(other.locator("#gy-window-offer")).to_be_hidden()
        other.tap("#gy-sync-toggle")
        other.tap("#gy-erase-no")
        expect(other.locator("#gy-sync-state")).to_have_text("Sync on")
        other.tap("#gy-sync-toggle")
        other.tap("#gy-erase-yes")
        for page in (a, other):
            expect(page.locator("#gy-sync-state")).to_have_text("Sync off")
            page.tap("#gy-private-close")
            expect(page.locator("#gy-partner-empty" if doubles else "#gy-live-rivals-empty")).to_be_visible()
        b.tap("#gy-device-erase")
        b.tap("#gy-erase-yes")
        expect(b.locator("#gy-sync-message")).to_have_text("Browser records cleared.")
        b.tap("#gy-private-close")
        expect(b.locator("#gy-partner-empty" if doubles else "#gy-live-rivals-empty")).to_be_visible()
        assert not errors
        browser.close()


def test_rally_review_classic_side_out_fault_and_privacy(monkeypatch):
    now = [100.]
    monkeypatch.setattr(gym, "_now", lambda: now[0])
    stream, second, watcher = _award_match(monkeypatch, classic=True)
    m = gym.match_state()
    assert "review" not in m
    assert gym.miss(1, m["id"], 0, shot=m["shot"]) == "not_your_turn"
    now[0] += .5
    _link_hit(2, lane=1)
    now[0] += .5
    _link_hit(1, grade="weak", choice="drop")
    _link_hit(1, grade="weak", lane=-1)
    for _ in range(10):
        _award_miss()
    review = _award_events(stream)["review"]
    assert review == _award_events(second)["review"]
    assert "review" not in _award_events(watcher)
    assert review["active_ms"] == 1000 and review["total"] == 12
    first, out = review["recent"][:2]
    assert first["change"] == "side_out" and first["fault"] == "net"
    assert first["score"] == [0, 0] and first["returns"] == 1 and first["receiver"] == 1
    assert out["fault"] == "out" and out["aim"] == -1 and out["score"] == [0, 1]
    rows = review["games"][0]["players"]
    assert rows[1]["turns"] == 12 and rows[1]["missed_openings"] == 11
    assert rows[2]["turns"] == rows[2]["made"] == 1


@pytest.mark.parametrize("mode", ["single", "showdown", "round_robin"])
def test_rally_review_doubles_opportunities(monkeypatch, mode):
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    monkeypatch.setattr(gym, "GAME_BREAK_SECONDS", 0)
    monkeypatch.setattr(gym, "WIN_POINTS", 1)
    streams = _play_pairs(round_robin=mode == "round_robin", showdown=mode == "showdown")
    for uid in (3, 2, 4, 1, 3):
        _link_hit(uid)
    _award_miss()
    while gym.match_state():
        _rotation_point(0)
    review = _award_events(streams[1])["review"]
    assert len(review["games"]) == (1 if mode == "single" else 3)
    first = review["games"][0]["players"]
    assert first[3]["turns"] == first[3]["made"] == 2
    assert first[2]["turns"] == 2 and first[2]["made"] == 1
    assert first[4]["gap"] == 1
    assert review["recent"][0]["returns"] == 5
    for i, (game, line) in enumerate(zip(review["games"], review["recent"], strict=True)):
        assert line["game"] == i and line["score"] == ([0, 1] if i == 0 else [1, 0])
        assert sum(p["turns"] for p in game["players"].values()) == line["returns"] + 1
    if mode == "round_robin":
        assert len({tuple(next(t for t in g["teams"] if 1 in t)) for g in review["games"]}) == 3


def test_rally_review_classic_limit_and_full_counts(monkeypatch):
    stream, *_ = _award_match(monkeypatch, classic=True)
    for _ in range(24):
        _link_hit(gym.match_state()["turn"])
        _award_miss()
    for _ in range(11):
        _award_miss()
    review = _award_events(stream)["review"]
    assert review["total"] == 35 and len(review["recent"]) == 32
    assert review["recent"][0]["number"] == 4
    assert sum(row["turns"] for row in review["games"][0]["players"].values()) == 59


@pytest.mark.parametrize("doubles", [False, True])
def test_rally_review_on_phone(gym_server, monkeypatch, doubles):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
    monkeypatch.setattr(gym, "READY_SECONDS", 0)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        errors = []
        page = _doubles_phone(browser, cookies[0], origin, errors)
        me = int(page.locator("#gym").get_attribute("data-me"))
        enter(101, "Mint")
        expect(page.locator("#gy-people li")).to_have_count(2)
        if doubles:
            enter(102, "Pip")
            enter(103, "Clover")
            lineup = [me, 101, 102, 103]
            for i, uid in enumerate(lineup):
                assert gym.pairs_action(uid, "join", i // 2) is None
            for uid in lineup:
                assert gym.pairs_action(uid, "ready", call=_pairs()["call"]) is None
        else:
            assert gym.challenge(101, me, classic=True) is None
            assert gym.accept(me, 101, classic=True) is None
        expect(page.locator("#gy-live")).to_be_visible()
        if doubles:
            for _ in range(7):
                _link_hit(gym.match_state()["turn"], lane=1)
            _award_miss()
            for side in (0, 0, 1, 1, 0, 0, 0):
                _rotation_point(side)
        else:
            _link_hit(me, lane=1)
            _link_hit(101, grade="weak", choice="drop")
            _link_hit(101, grade="weak", lane=1)
            for _ in range(10):
                _award_miss()
        expect(page.locator("#gy-result")).to_be_visible()
        page.tap("#gy-coach-open")
        page.tap("#gy-review-open")
        expect(page.locator("#gy-review-score")).to_have_text("5 – 3" if doubles else "11 – 0")
        expect(page.locator("#gy-review-next")).to_be_disabled()
        expect(page.locator("#gy-review-turns progress")).to_have_count(2 if doubles else 1)
        page.tap("#gy-review-prev")
        page.locator("#gy-review-strip button").first.tap()
        expect(page.locator("#gy-review-game")).to_have_text("7 returns" if doubles else "1 return")
        expect(page.locator("#gy-review-prev")).to_be_disabled()
        if doubles:
            expect(page.locator("#gy-review-turns")).to_contain_text("Mint")
        else:
            expect(page.locator("#gy-review-verdict")).to_have_text("Side out")
            expect(page.locator("#gy-review-reason")).to_have_text("Mint hit the net on a soft shot.")
            page.keyboard.press("ArrowRight")
            expect(page.locator("#gy-review-reason")).to_have_text("Mint sent a sideline shot wide.")
        for size in [(320, 568), (568, 320)]:
            page.set_viewport_size({"width": size[0], "height": size[1]})
            assert page.locator("#gy-review").evaluate("el => el.scrollWidth <= el.clientWidth")
            page.tap("#gy-review-next")
        page.set_viewport_size({"width": 390, "height": 844})
        page.tap("#gy-review-test")
        assert page.evaluate("Object.keys(localStorage).every(key => !key.includes('gym.playtest'))")
        page.tap("#gy-playtest-start")
        expect(page.locator("#gy-playtest-note")).to_contain_text("Counting live play")
        page.tap("#gy-review-back")
        page.tap("#gy-review-close")
        page.tap("#gy-coach-close")
        if doubles:
            page.tap("#gy-pairs-next")
            expect(page.locator("#gy-vote")).to_be_visible()
            assert not _pairs()["rematch"]["votes"]
        else:
            with page.expect_response("**/office/gym/challenge"):
                page.tap("#gy-rematch")
            assert gym.accept(101, me, classic=True) is None
            expect(page.locator("#gy-review-open")).to_be_hidden()
            for _ in range(11):
                _award_miss()
            expect(page.locator("#gy-review-open small")).to_have_text("11 rallies")
            assert page.evaluate("JSON.parse(localStorage.getItem('office.gym.playtest.v1.' + document.querySelector('#gym').dataset.me)).singles") == 1
        assert not errors
        browser.close()


def test_local_playtest_time_limits_and_lineups(gym_server):
    from playwright.sync_api import sync_playwright, expect

    origin, cookies = gym_server
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        ctx.add_cookies([cookies[0]])
        ctx.route("**/office_gym.js?*", lambda route: route.fulfill(body="", content_type="application/javascript"))
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(origin + "/office/gym")
        page.evaluate("""() => {
          window.startTime = Date.now();
          window.tick = 0;
          Date.now = () => startTime + tick;
          window.readTest = () => JSON.parse(localStorage.getItem("office.gym.playtest.v1.1"));
          window.playtest = pickleRallyReview(1, () => "Clover");
          window.singles = {a:1,b:2};
          window.same = {teams:[[1,2],[3,4]]};
          window.shuffle = {teams:[[1,3],[4,2]]};
          window.fourth = {teams:[[1,3],[4,5]]};
          window.game = (match, id, reason="points") => playtest.finish({match, reason,result_id:id,
            review:reason !== "points" ? null : {active_ms:7200, recent:[], games:[{players:{
              1:{turns:id==="c"?0:3, made:id==="c"?0:2, gap:match.teams?2:0,
                 openings:id==="c"?0:1, missed_openings:id==="h"?1:0}
            }}]}});
          game(singles, "off");
        }""")
        assert page.evaluate("readTest()") is None
        page.evaluate("document.getElementById('gy-playtest-open').click()")
        page.tap("#gy-playtest-start")
        page.evaluate("""() => {
          game(singles, "a");
          tick = 90000;
          playtest.start(singles);
          tick = 600000;
          game(singles, "b"); game(singles, "b");
          tick += 600001;
          game({...same, rotation:{games:[shuffle,fourth,same]}}, "c");
          playtest.start(same); game(same, "d");
          playtest.start(shuffle); game(shuffle, "e");
          playtest.start(fourth); game(fourth, "f");
          tick += 90001;
          playtest.start(fourth); game(fourth, "g", "left");
          tick += 86400000;
          game(singles, "h"); playtest.start({...singles,king:true});
        }""")
        saved = page.evaluate("readTest()")
        assert saved["singles"] == 3 and saved["doubles"] == 4 and saved["zero"] == 1
        assert saved["same"] == saved["shuffle"] == saved["replacement"] == saved["quick"] == 1
        assert saved["follow"] == 4 and saved["exits"] == 1
        assert saved["gap"] == 2 and saved["turns"] == 18 and saved["made"] == 12
        assert len(saved["days"]) == 2 and saved["misses"] == 1 and saved["openings"] == 6
        assert "teams" not in saved and "players" not in saved and "Clover" not in str(saved)
        page.evaluate("document.getElementById('gy-playtest-open').click()")
        page.evaluate("tick=7*86400000; game(singles, 'expired'); document.getElementById('gy-playtest-open').click()")
        assert page.evaluate("readTest()") == saved
        expect(page.locator("#gy-playtest-note")).to_contain_text("Counting has stopped")
        page.tap("#gy-playtest-stop")
        page.tap("#gy-playtest-cancel")
        assert page.evaluate("readTest()") == saved
        page.tap("#gy-playtest-stop")
        page.tap("#gy-playtest-erase")
        assert page.evaluate("readTest()") is None
        page.evaluate("() => { Storage.prototype.setItem=()=>{throw new Error('blocked')}; }")
        page.tap("#gy-playtest-start")
        expect(page.locator("#gy-playtest-error")).to_contain_text("Unable to save")
        assert not errors
        browser.close()


def test_rally_review_reconnect_and_second_server(monkeypatch):
    import asyncio

    async def play():
        now = [100.]
        monkeypatch.setattr(gym, "_now", lambda: now[0])
        monkeypatch.setattr(gym, "ACTION_GAP_SECONDS", 0)
        monkeypatch.setattr(gym, "READY_SECONDS", 0)
        streams = _play_pairs(classic=True)
        for _ in range(2):
            _link_hit(gym.match_state()["turn"])
            _award_miss()
        m = gym.match_state()
        gym.leave(3, streams[3], reconnect=True)
        now[0] += 8
        restored = enter(3)
        assert gym.miss(m["turn"], m["id"], 0, shot=m["shot"]) == "stale"
        for _ in range(11):
            now[0] += .5
            _award_miss()
        review = _award_events(restored)["review"]
        assert review["active_ms"] == 5500
        assert [line["change"] for line in review["recent"][:3]] == ["side_out", "second", None]
        assert sum(row["turns"] for row in review["games"][0]["players"].values()) == 15

    asyncio.run(play())


def test_rally_review_zero_turns_and_forfeit(monkeypatch):
    streams, _, _ = _finish_pairs_for_vote(monkeypatch)
    review = _award_events(streams[1])["review"]
    rows = review["games"][0]["players"]
    assert rows[1]["turns"] == rows[2]["turns"] == rows[4]["turns"] == 0
    assert rows[3]["turns"] == 1 and rows[3]["made"] == 0
    assert rows[4]["gap"] == 1
    assert gym.challenge(1, 2) is None and gym.accept(2, 1) is None
    assert gym.forfeit(1, gym.match_state()["id"]) is None
    assert "review" not in _award_events(streams[1])
