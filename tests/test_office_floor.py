"""Virtual office floor (/office): presence always on; pokes and chat kept in memory only."""
from __future__ import annotations

import json
import subprocess

import pytest

import office_floor as of
import storage as st

JSON = {"Content-Type": "application/json"}


@pytest.fixture(autouse=True)
def fresh():
    of.reset()
    yield
    of.reset()


def _drain(q):
    out = []
    while not q.empty():
        out.append(q.get_nowait())
    return out


def test_clean_text_keeps_one_short_line_and_emoji():
    assert of.clean_text("  hi\nthere\t you ") == "hi there you"
    assert of.clean_text("a‮b\x00c") == "abc"                          # bidi override and NUL removed
    assert of.clean_text("👨‍💻 ok") == "👨‍💻 ok"                    # emoji sequence kept
    assert len(of.clean_text("x" * 500)) == of.MAX_TEXT
    assert of.clean_text("<b>hi</b>") == "<b>hi</b>"                        # escaped by the page, not mangled here


def test_presence_join_leave_and_online_window(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(of, "_now", lambda: clock[0])
    watcher = of.join(1)
    of.touch(2)
    assert of.presence() == {1: "here", 2: "online"}
    assert {"type": "presence", "id": 2, "online": True, "here": False} in _drain(watcher)
    q = of.join(2)
    of.leave(2, q)
    assert of.presence()[2] == "online"
    clock[0] += of.ONLINE_SECONDS + 1
    assert of.presence() == {1: "here"}                                       # an open page stays here
    of.leave(1, watcher)
    assert of.presence() == {}


def test_say_and_poke_are_broadcast_and_throttled(monkeypatch):
    clock = [50.0]
    monkeypatch.setattr(of, "_now", lambda: clock[0])
    q = of.join(9)
    _drain(q)
    assert of.say(1, "  hello ") is None
    assert of.say(1, "again") == "too_fast"
    assert of.say(2, "   ") == "empty"
    assert of.poke(1, 1) == "self"
    assert of.poke(1, 2) is None and of.poke(1, 2) == "too_fast" and of.poke(1, 3) is None
    clock[0] += of.POKE_GAP_SECONDS
    assert of.say(1, "later") is None and of.poke(1, 2) is None
    assert of.poke(1, 4, "shove") == "kind"
    assert of.poke(1, 4, "high5") is None
    assert _drain(q) == [{"type": "say", "from": 1, "text": "hello"}, {"type": "poke", "from": 1, "to": 2, "kind": "poke"},
                         {"type": "poke", "from": 1, "to": 3, "kind": "poke"}, {"type": "say", "from": 1, "text": "later"},
                         {"type": "poke", "from": 1, "to": 2, "kind": "poke"}, {"type": "poke", "from": 1, "to": 4, "kind": "high5"}]


def _counts(app_mod):
    conn = st.connect(app_mod.DB)
    try:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
    finally:
        conn.close()


def test_page_lists_everyone_without_emails_and_shows_online(app_mod, viewer, encoder):
    encoder.get("/office")                                                    # any request marks the encoder online
    page = viewer.get("/office")
    assert page.status_code == 200 and "Office" in page.text and "Say something to the office" in page.text
    assert "not saved anywhere" in page.text
    assert "@test.local" not in page.text.split('id="of-room"', 1)[1]         # login emails never shown on the floor
    conn = st.connect(app_mod.DB)
    enc = conn.execute("SELECT id FROM admin_user WHERE username='encoder@test.local'").fetchone()[0]
    conn.close()
    assert f'data-id="{enc}"' in page.text and 'data-state="online"' in page.text


def test_anonymous_cannot_open_or_post(client):
    assert client.get("/office", follow_redirects=False).status_code == 303
    assert client.post("/office/say", content=json.dumps({"text": "hi"}), headers=JSON).status_code == 401


def test_say_and_poke_save_nothing(app_mod, viewer, encoder):
    conn = st.connect(app_mod.DB)
    enc = conn.execute("SELECT id FROM admin_user WHERE username='encoder@test.local'").fetchone()[0]
    conn.close()
    q = of.join(999)
    before = _counts(app_mod)
    r = viewer.post("/office/say", content=json.dumps({"text": "Kape tayo?"}), headers=JSON)
    assert r.status_code == 200 and r.json() == {"ok": True}
    assert viewer.post("/office/say", content=json.dumps({"text": "again"}), headers=JSON).status_code == 429
    assert viewer.post("/office/poke", content=json.dumps({"to": enc}), headers=JSON).status_code == 200
    assert viewer.post("/office/poke", content=json.dumps({"to": 987654}), headers=JSON).status_code == 400
    assert viewer.post("/office/say", content=b"not json", headers=JSON).status_code == 400
    events = [e for e in _drain(q) if e["type"] != "presence"]
    assert [e["type"] for e in events] == ["say", "poke"] and events[0]["text"] == "Kape tayo?"
    assert _counts(app_mod) == before                                          # no table gained or lost a row


def test_cross_site_post_is_refused(viewer):
    r = viewer.post("/office/say", content=json.dumps({"text": "hi"}),
                    headers={**JSON, "Origin": "https://evil.example"})
    assert r.status_code == 403


def test_garden_distribution_only_moves_uncommitted_desk_starts():
    from collections import Counter

    people = [{"id": i} for i in range(25)]
    of.place(people, {}, viewer_id=24)
    assert Counter(p["spot"] for p in people) == {
        "desks": 11, "lounge": 4, "conference": 3, "pantry": 4, "gym": 3}
    assert all(p["home"] == "desks" for p in people)
    assert people[24]["spot"] == "desks"

    extras = {"room": {"title": "Booked"}, "breaks": {2},
              "assignments": {0: {"spot": "conference", "label": "Meeting"},
                              1: {"spot": "desks", "label": "Scheduled"}}}
    of.place(people, {5: "wfh"}, extras, {3: "pantry", 4: "desks"})
    assert [p["spot"] for p in people[:6]] == ["conference", "desks", "gym", "pantry", "desks", "cafe"]
    assert all(p["spot"] != "conference" for p in people[6:])
    assert all(p["spot"] == "desks" for p in of.place(people[:8], {}))


def test_today_status_picks_the_scene_and_spot():
    people = [{"id": i, "name": n} for i, n in enumerate(["A", "B", "C", "D", "E", "F", "G"], 1)]
    of.place(people, {1: "onsite", 2: "field", 3: "leave", 5: "unknown", 6: "wfh", 7: "off"},
             {"breaks": {4, 2}, "birthdays": {5}}, {1: "lounge", 2: "pantry", 5: "beach", 6: "pantry"})
    assert [(p["scene"], p["spot"]) for p in people] == [
        ("office", "lounge"), ("field", "site"), ("leave", "beach"), ("office", "gym"),
        ("office", "desks"), ("cafe", "cafe"), ("leave", "beach")]     # a saved destination cannot change the assigned scene
    assert [p["home"] for p in people][:4] == ["desks", "site", "beach", "gym"]
    assert [p["status"] for p in people] == ["In the office", "On a break", "On leave", "On a break", "",
                                             "Working from home", "Off today"]
    assert [p["movable"] for p in people] == [True, False, False, True, True, False, False]
    assert [p["birthday"] for p in people] == [False, False, False, False, True, False, False]
    scenes = of.scenes(people)
    assert [(s["key"], s["count"]) for s in scenes] == [("office", 3), ("cafe", 1), ("field", 1), ("leave", 2)]
    assert [p["name"] for p in scenes[3]["spots"]["beach"]] == ["C", "G"]


def test_walking_to_a_spot_is_shared_and_forgotten_offline(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(of, "_now", lambda: clock[0])
    q = of.join(9)
    _drain(q)
    of.touch(1)
    assert of.move(1, "roof") == "spot" and of.move(1, "screen") == "spot"
    assert of.move(1, "pantry") is None and of.move(1, "lounge") == "too_fast"
    assert of.moved() == {1: "pantry"}
    assert [e for e in _drain(q) if e["type"] == "move"] == [{"type": "move", "id": 1, "spot": "pantry"}]
    clock[0] += of.ONLINE_SECONDS + 1
    assert of.moved() == {}                                                  # offline: back to their place


def test_page_shows_the_beach_and_the_cafe(app_mod, viewer, monkeypatch):
    conn = st.connect(app_mod.DB)
    ids = dict(conn.execute("SELECT username, id FROM admin_user"))
    conn.close()
    enc, adm = ids["encoder@test.local"], ids["admin@test.local"]
    monkeypatch.setattr(st, "colleague_status_for", lambda conn, user, day: {enc: "leave", adm: "wfh"})
    text = viewer.get("/office").text
    assert "On leave · 1" in text and "Field · 0" in text and "No one is in the field today." in text
    beach = text.split('id="of-scene-leave"', 1)[1].split("</section>", 1)[0]
    assert f'data-id="{enc}"' in beach                                         # still pokable on the beach
    cafe = text.split('data-spot="cafe"', 1)[1].split("</div>", 1)[0]
    assert f'data-id="{adm}"' in cafe and 'data-movable="0"' in cafe
    assert text.count(f'data-id="{enc}"') == 1


def test_move_endpoint(app_mod, viewer):
    q = of.join(999)
    before = _counts(app_mod)
    assert viewer.post("/office/move", content=json.dumps({"spot": "conference"}), headers=JSON).status_code == 200
    assert viewer.post("/office/move", content=json.dumps({"spot": "pantry"}), headers=JSON).status_code == 429
    assert viewer.post("/office/move", content=json.dumps({"spot": "beach"}), headers=JSON).status_code == 400
    assert [e["spot"] for e in _drain(q) if e["type"] == "move"] == ["conference"]
    page = viewer.get("/office").text                                           # a reload keeps the walk
    conf = page.split('data-spot="conference"', 1)[1].split('data-spot="desks"', 1)[0]
    assert 'data-name=' in conf
    assert _counts(app_mod) == before


def test_today_extras_reads_the_room_breaks_and_shared_birthdays(app_mod):
    from datetime import datetime
    import rooms
    conn = st.connect(app_mod.DB)
    try:
        ids = dict(conn.execute("SELECT username, id FROM admin_user"))
        viewer, encoder = ids["viewer@test.local"], ids["encoder@test.local"]
        slots = {s["start_time"]: s["id"] for s in rooms.list_slots(conn)}
        rid = conn.execute("INSERT INTO room_reservation(ref_code, title, day, status, requester_user_id, created_at, updated_at) "
                           "VALUES ('OF1', 'Team planning', '2026-10-20', 'approved', ?, 'x', 'x')", (encoder,)).lastrowid
        for t in ("10:00", "11:00"):
            conn.execute("INSERT INTO room_reservation_slot(reservation_id, slot_id, day, is_approved) VALUES (?,?, '2026-10-20', 1)",
                         (rid, slots[t]))
        conn.execute("INSERT INTO wellness_claim(user_id, week_start, break_date, start_time, hours, activity, status) "
                     "VALUES (?, '2026-10-19', '2026-10-20', '10:00', 1, 'mental_health', 'approved')", (encoder,))
        conn.execute("UPDATE admin_user SET birthday_month=10, birthday_day=20, birthday_share='bureau' WHERE id=?", (encoder,))
        conn.commit()
        at = of.today_extras(conn, viewer, datetime(2026, 10, 20, 10, 30))
        assert at["room"] == {"title": "Team planning", "until": "12:00"}
        assert at["breaks"] == {encoder} and encoder in at["birthdays"]
        later = of.today_extras(conn, viewer, datetime(2026, 10, 20, 12, 5))
        assert later["room"] is None and later["breaks"] == set()
        conn.execute("UPDATE admin_user SET birthday_share='none' WHERE id=?", (encoder,)); conn.commit()
        assert encoder not in of.today_extras(conn, viewer, datetime(2026, 10, 20, 10, 30))["birthdays"]   # not shared
    finally:
        conn.close()


def test_curved_walk_routes_stay_on_the_map():
    goals = {key: [x, y] for key, (_, x, y) in of.ITEMS["office"].items()}
    goals.update({key: [x, y] for key, (_, _, x, y, *_) in of.PAROLS.items()})
    goals.update({key + "-exit": point for key, point in of.TIMED_EXITS.items()})
    goals["queue"], goals["coffee-exit"] = of.COFFEE_SPACES["office"]
    subprocess.run(["node", "tests/js/office_walk_routes.js", json.dumps(goals)], check=True, timeout=30)


def test_office_daily_routines():
    subprocess.run(["node", "tests/js/office_routines.js"], check=True, timeout=30)


def test_coordinate_move_reaches_listeners_and_reconnecting_viewers():
    q = of.join(19)
    for point in ({"x": True, "y": 30}, {"x": 101, "y": 1}, {"x": 0}, [12, 45]):
        assert of.move(19, "desks", point) == "spot"
    point = {"x": 51.5, "y": 66}
    assert of.move(19, "desks", point) is None
    assert _drain(q)[-1] == {"type": "move", "id": 19, "spot": "desks", "point": point}
    assert of.moved_points() == {19: point}


def test_field_jeep_requires_a_driver_and_shares_the_destination(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(of, "_now", lambda: clock[0])
    of.join(1)
    point = {"x": 50, "y": 65}
    assert of.move(1, "site", point, scene="field", item="jeep") == "spot"
    assert of.move(1, "", scene="field", item="jeep") is None
    assert of.move(2, "", scene="field", item="jeep") == "occupied"
    clock[0] += 1
    assert of.move(1, "site", point, scene="field", item="jeep") is None
    assert of.moved_items()[1] == "jeep"
    assert of.moved_points()[1] == point


def test_cafe_tray_and_shared_booth_last_until_final_disconnect(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(of, "_now", lambda: clock[0])
    first, second = of.join(1), of.join(1)
    assert of.move(1, "", scene="cafe", item="muffin") is None
    assert not of.finish_refreshment(1, "eat")
    clock[0] += 1
    assert of.move(1, "", scene="cafe", item="booth") is None
    assert of.move(2, "", scene="cafe", item="booth") is None
    assert of.move(3, "", scene="cafe", item="booth") == "occupied"
    of.leave(1, first)
    assert of.cafe_trays()[1] == {"pastry": "muffin"}
    assert of.finish_refreshment(1, "eat")
    assert not of.finish_refreshment(1, "eat")
    assert not of.finish_refreshment(1, "sip")
    assert of.cafe_trays()[1] == {"pastry": "plate"}
    of.leave(1, second)
    assert 1 not in of.cafe_trays()
    assert of.move(3, "", scene="cafe", item="booth") is None


@pytest.mark.parametrize("item,spot,exit_x,exit_y", [
    ("printer", "desks", 16, 57), ("dispenser", "pantry", 91, 83),
    ("feeder", "conference", 56, 29),
    ("jump-rope", "gym", 29, 91), ("dumbbells", "gym", 44, 85),
])
def test_timed_station_releases_only_its_own_visit(monkeypatch, item, spot, exit_x, exit_y):
    callbacks = []

    class Clock:
        def call_later(self, delay, callback):
            assert delay == 15
            callbacks.append(callback)

    monkeypatch.setattr(of.asyncio, "get_running_loop", lambda: Clock())
    now = [100]
    monkeypatch.setattr(of, "_now", lambda: now[0])
    watcher = of.join(2)
    assert of.move(1, "", scene="cafe", item=item) == "spot"
    assert of.move(1, "", item=item) is None
    assert of.move(1, "", item=item) is None
    assert of.move(2, "", item=item) == "occupied"
    assert len(callbacks) == 1
    callbacks.pop()()
    assert _drain(watcher)[-1] == {"id": 1, "type": "release", "spot": spot,
                                   "point": {"x": exit_x, "y": exit_y}}
    assert of.move(2, "", item=item) is None
    now[0] += 1
    assert of.move(2, "", item="computer-west") is None
    callbacks.pop()()
    assert of.moved_items() == {2: "computer-west"}
    of.leave(2, watcher)


def test_coffee_finishes_without_releasing_a_newer_seat(monkeypatch):
    callbacks = []

    class Clock:
        def call_later(self, delay, callback):
            assert delay == 15
            callbacks.append(callback)

    monkeypatch.setattr(of.asyncio, "get_running_loop", lambda: Clock())
    now = [100]
    monkeypatch.setattr(of, "_now", lambda: now[0])
    assert of.move(1, "", scene="cafe", item="coffee") is None
    assert of.moved_items() == {1: "coffee"}
    callbacks.pop()()
    assert of.moved_items() == {}
    now[0] += 1
    assert of.move(1, "", scene="cafe", item="coffee") is None
    now[0] += 1
    assert of.move(1, "", scene="cafe", item="sofa") is None
    callbacks.pop()()
    assert of.moved_items() == {1: "sofa"}


@pytest.mark.parametrize("scene", of.COFFEE_SPACES)
def test_coffee_wait_is_shared_and_only_advances_in_its_scene(monkeypatch, scene):
    callbacks = []
    class Timers:
        def call_later(self, delay, callback):
            callbacks.append(callback)

    monkeypatch.setattr(of.asyncio, "get_running_loop", Timers)
    tabs = [of.join(uid) for uid in (1, 1, 2, 3)]
    other = "cafe" if scene == "office" else "office"
    assert of.move(4, "", scene=other, item="coffee") is None
    assert of.move(1, "", scene=scene, item="coffee") is None
    assert of.move(2, "", scene=scene, item="coffee") is None
    assert of.move(2, "", scene=scene, item="coffee") is None
    assert of.move(3, "", scene=scene, item="coffee-line") == "spot"
    assert of.move(3, "", scene=scene, item="coffee") == "line_full"
    wait, exit_point = of.COFFEE_SPACES[scene]
    assert tuple(of.moved_points()[2].values()) == wait
    assert len(callbacks) == 2
    of.leave(1, tabs[0])
    assert of.moved_items()[2] == "coffee-line"
    of.leave(1, tabs[1])
    assert of.moved_items() == {2:"coffee", 4:"coffee"}
    assert tuple(of.moved_points()[1].values()) == exit_point
    callbacks[1]()  # The disconnected visitor's timer cannot clear the next visitor.
    assert of.moved_items()[2] == "coffee"
    callbacks[2]()
    assert of.moved_items() == {4:"coffee"}


def test_waiter_can_leave_without_losing_another_seat(monkeypatch):
    now = [100.]
    monkeypatch.setattr(of, "_now", lambda: now[0])
    async def visit():
        assert of.move(1, "", item="coffee") is None
        assert of.move(2, "", item="coffee") is None
        third = of.join(3)
        assert of.move(3, "conference") is None
        assert of.move(4, "conference") is None
        now[0] += 1
        assert of.move(4, "", item="coffee") == "line_full"
        assert of.move(2, "", item="sofa") is None
        assert of.move(1, "desks", {"x":50,"y":62}) is None
        assert of.moved_items() == {2:"sofa", 3:"chair", 4:"chair-window"}
        of.leave(3, third)
        assert of.move(5, "conference") is None
        assert of.moved_items()[5] == "chair"
    of.asyncio.run(visit())


def test_pickup_requires_office_destination_and_each_lantern_counts_once(viewer, monkeypatch):
    assert viewer.post("/office/skin", json={"equipped": True}).status_code == 409
    assert viewer.post("/office/parol", json={"parol": "gold"}).status_code == 409
    assert viewer.post("/office/parol", json={"parol": "absent"}).status_code == 400
    _, spot, x, y, _, _ = of.PAROLS["gold"]
    assert viewer.post("/office/move", json={"spot": spot, "point": {"x": x, "y": y}}).is_success
    for _ in range(2):
        assert viewer.post("/office/parol", json={"parol": "gold"}).json()["collected"] == ["gold"]
    assert viewer.post("/office/parol", json={"parol": "jade"}).status_code == 409
    uid = next(iter(of.moved()))
    monkeypatch.setattr(st, "colleague_status_for", lambda *args: {uid: "field"})
    assert viewer.post("/office/parol", json={"parol": "gold"}).status_code == 409


def test_calendar_groups_respect_audience_setting_and_time(app_mod):
    from datetime import datetime

    conn = st.connect(app_mod.DB)
    try:
        staff = st.get_admin_user(conn, "admin@test.local")
        guest = st.get_admin_user(conn, "viewer@test.local")
        colleague = st.get_admin_user(conn, "encoder@test.local")
        people = [staff["id"], colleague["id"]]
        statuses = dict.fromkeys(people, "field")
        day = "2026-10-20"
        st.cal_create(conn, "Site visit", day, audience="people", people=people,
                      start_time="09:30", end_time="10:00")
        st.cal_create(conn, "All day", day, audience="bureau", people=people)
        def assignments(user, minute):
            state, _ = of.floor_context(conn, user, statuses, datetime(2026, 10, 20, 9, minute))
            return state["assignments"]
        assert assignments(staff, 29) == {}
        assert assignments(guest, 30) == {}
        group = assignments(staff, 30)
        assert group[people[0]] == group[people[1]]
        assert group[people[0]]["spot"] == "site"
        statuses[people[1]] = "leave"
        assert set(assignments(staff, 30)) == {people[0]}
    finally:
        conn.close()


def test_unlisted_user_can_join_and_leave_current_booking(viewer, app_mod, monkeypatch):
    from datetime import datetime
    import office_floor_routes
    import rooms

    now = datetime(2026, 10, 20, 10, 15)
    monkeypatch.setattr(office_floor_routes.tz, "now_local", lambda: now)
    conn = st.connect(app_mod.DB)
    try:
        user = st.get_admin_user(conn, "viewer@test.local")
        uid = user["id"]
        monkeypatch.setattr(st, "colleague_status_for", lambda *args: {uid: "onsite"})
        rid = conn.execute("INSERT INTO room_reservation(ref_code,title,day,status,attendees,created_at,"
                           "updated_at) VALUES ('F11','Staff meeting','2026-10-20','approved',5,'x','x')").lastrowid
        slot = next(s for s in rooms.list_slots(conn) if s["start_time"] == "10:00")
        conn.execute("INSERT INTO room_reservation_slot(reservation_id,slot_id,day,is_approved) "
                     "VALUES (?,?,'2026-10-20',1)", (rid, slot["id"]))
        conn.commit()
        def context():
            return viewer.get("/office/context").json()
        assert context()["assignments"] == {}
        assert viewer.post("/office/join", json={"reservation": rid+1, "joined": True}).status_code == 409
        assert viewer.post("/office/join", json={"reservation": rid, "joined": True}).status_code == 200
        assert context()["assignments"][str(uid)]["label"] == "Joined · Staff meeting"
        assert viewer.post("/office/join", json={"reservation": rid, "joined": False}).status_code == 200
        assert context()["assignments"] == {}
    finally:
        conn.close()
