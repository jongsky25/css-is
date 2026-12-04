"""Virtual office floor (/office): presence always on; pokes and chat kept in memory only."""
from __future__ import annotations

import json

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


def test_today_status_sends_companions_outside():
    people = [{"id": i, "name": n} for i, n in enumerate(["A", "B", "C", "D", "E"], 1)]
    of.place(people, {1: "onsite", 2: "field", 3: "leave", 5: "unknown"}, {"breaks": {4, 2}, "birthdays": {5}})
    assert [p["where"] for p in people] == ["desk", "field", "leave", "pantry", "desk"]   # a break only moves a desk
    assert [p["status"] for p in people] == ["In the office", "In the field", "On leave", "On a break", ""]
    assert [p["birthday"] for p in people] == [False, False, False, False, True]
    zones = of.zones(people)
    assert [z["key"] for z in zones] == ["field", "leave"]                    # homes and park only when used
    assert [p["name"] for p in zones[1]["people"]] == ["C"]


def test_page_shows_the_beach_and_an_empty_desk(app_mod, viewer, monkeypatch):
    conn = st.connect(app_mod.DB)
    enc = conn.execute("SELECT id FROM admin_user WHERE username='encoder@test.local'").fetchone()[0]
    conn.close()
    monkeypatch.setattr(st, "colleague_status_for", lambda conn, user, day: {enc: "leave"})
    text = viewer.get("/office").text
    assert "Beach · 1" in text and "Field site · 0" in text and "away from the desk" in text
    beach = text.split('class="of-zone of-zone-leave"', 1)[1].split("</section>", 1)[0]
    assert f'data-id="{enc}"' in beach                                         # still pokable on the beach
    assert text.count(f'data-id="{enc}"') == 1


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


def test_own_team_comes_first():
    pods = [{"team": "A"}, {"team": "B"}, {"team": "C"}]
    assert [p["team"] for p in of.first_pods(pods, "C")] == ["C", "A", "B"]
    assert [p["team"] for p in of.first_pods(pods, None)] == ["A", "B", "C"]
