"""Synthetic account boundaries, duplicate room streams and private schedules."""
from datetime import datetime, timedelta

import pytest

import office_gym_records as records
import storage as st


@pytest.fixture
def db(tmp_path):
    conn = st.connect(tmp_path / "private.db")
    st.init_db(conn)
    with conn:
        for uid in range(1, 6):
            conn.execute("INSERT INTO admin_user (id,username,pw_hash,salt,role) VALUES (?,?,'','','viewer')",
                         (uid, f"pet{uid}@example.invalid"))
    yield conn
    conn.close()


SUNDAY = datetime(2026, 12, 27, 23, 40)
NAMES = {1: "Clover", 2: "Mint", 3: "Sky", 4: "Ray"}


def finish(n, **extra):
    return dict(type="match_end", reason="points", result_id=str(n),
                match=dict(a=1, b=2, coop=False, score={"1": 5, "2": 3}, longest=6, **extra))


def test_opt_in_private_erase_stale_and_reenable(db):
    assert records.read(db, 1) is None
    assert records.record(db, 1, None, finish(1), NAMES, SUNDAY.date()) is None
    gen = records.configure(db, 1, "enable")["generation"]
    assert records.configure(db, 1, "enable")["generation"] == gen
    for event in (finish(1, teams=[[1, 2], [3, 4]]) | {"reason": "left"},
                  finish(2) | {"reason": "forfeit"}, finish(3, king=True) | {"type": "point"}):
        assert not records.record(db, 1, gen, event, NAMES, SUNDAY.date())["singles"]
    event = finish(1)
    event["match"]["coop"] = True
    assert not records.participant(event, 1)
    assert not records.participant(finish(1), 5)
    for n in (1, 2, 1, 3, 4, 5, 6):
        row = records.record(db, 1, gen, finish(n), NAMES, SUNDAY.date())["singles"][0]
    assert row["wins"] == 6 and row["race"]["mine"] == 3 and len(row["recent"]) == 5
    assert records.read(db, 2) is None
    event = finish(7, series=[{"1": 5, "2": 4}, {"1": 3, "2": 5}, {"1": 1, "2": 5}])
    row = records.record(db, 1, gen, event, NAMES, SUNDAY.date()+timedelta(days=1))["singles"][0]
    assert row["race"]["theirs"] == 1 and row["race"]["mine"] == 0
    assert row["recent"][0]["mine"] == 1 and row["recent"][0]["mode"] == "series"
    assert records.configure(db, 1, "erase", gen) is None
    assert records.record(db, 1, gen, finish(8), NAMES, SUNDAY.date()) is None
    assert records.configure(db, 1, "enable")["generation"] != gen
    assert not records.record(db, 1, gen, finish(8), NAMES, SUNDAY.date())["singles"]
    with pytest.raises(ValueError):
        records.configure(db, 1, "erase", gen)


def test_rotation_credits_each_partner_once(db):
    gen = records.configure(db, 1, "enable")["generation"]
    teams = [[[1, 2], [3, 4]], [[2, 4], [1, 3]], [[4, 1], [3, 2]]]
    event = finish(12, teams=teams[-1], rotation=dict(games=[dict(teams=t, scores=[5, 2]) for t in teams]),
                   partnerships=[dict(best=i, covers=[i, 2], drives=[2, 0]) for i in (1, 2, 4)])
    for _ in range(2):
        archive = records.record(db, 1, gen, event, NAMES, SUNDAY.date())
    assert not archive["singles"]
    assert [(r["id"], r["wins"], r["weekCovers"], r["drives"]) for r in archive["partners"]] == [
        (2, 1, 1, 2), (3, 0, 2, 0), (4, 1, 3, 2)]
    assert archive["partners"][1]["recent"][0]["opponents"] == "Mint + Ray"
    assert records.read(db, 4) is None
    db.execute("DELETE FROM admin_user WHERE id=1")
    assert records.read(db, 1) is None


@pytest.mark.parametrize("mode", ["singles", "partners"])
def test_only_shared_window_in_same_mode_is_visible(db, monkeypatch, mode):
    now = SUNDAY
    monkeypatch.setattr(records.tz, "now_local", lambda: now)
    def check(uid, action="check", **details):
        return records.window(db, uid, dict(action=action, **details), NAMES)["offer"]

    mine = check(1, "set", peer=2, mode=mode, start="now")
    assert mine["end"] == "2026-12-28T00:10:00"
    assert check(2) is None and check(3) is None
    assert "overlap" not in check(2, "set", peer=1, mode="singles" if mode == "partners" else "partners", start="now")
    assert "overlap" not in check(2, "set", peer=1, mode=mode, start=mine["end"])
    assert check(1) == mine
    other = check(2, "set", peer=1, mode=mode, start="2026-12-28T00:00:00")
    assert other["overlap"] == check(1)["overlap"] == dict(start=other["start"], end=mine["end"])
    assert "overlap" not in check(3, "set", peer=2, mode=mode, start="now")
    assert check(2, "clear") is None
    assert check(1) == mine
    now += timedelta(minutes=30)
    assert check(1) is None
    assert not db.execute("SELECT * FROM office_gym_window").fetchall()


@pytest.mark.parametrize("override", [dict(peer=1), dict(peer=True), dict(peer=42), dict(mode="public"),
    dict(start="2026-12-27T23:00:00"), dict(start="2026-12-29T11:00"), dict(start="2026-12-28T00:00Z"),
    dict(start=[]), dict(start=""), dict(action="invite")])
def test_window_rejects_bad_values(db, monkeypatch, override):
    monkeypatch.setattr(records.tz, "now_local", lambda: SUNDAY)
    with pytest.raises(ValueError):
        records.window(db, 1, dict(action="set", peer=2, mode="partners", start="now") | override, NAMES)


def test_private_routes_bind_owner_and_reject_uploaded_scores(app_mod):
    from tests.conftest import _auth_client
    client = _auth_client(app_mod, "viewer")
    conn = st.connect(app_mod.DB)
    uid = st.get_admin_user(conn, "viewer@test.local")["id"]
    other = st.get_admin_user(conn, "encoder@test.local")["id"]
    url = "/office/gym/records"
    assert client.post(url, json={"action": "save", "score": 5}).status_code == 400
    assert client.post(url, json={"action": "enable", "user_id": other}).json() == {"ok": True}
    assert records.read(conn, other) is None
    assert records.read(conn, uid)["singles"] == []
    assert client.post(url, json={"action": "erase"}).status_code == 400
    r = client.post("/office/gym/window", json={"action": "check", "user_id": other})
    assert r.json()["offer"] is None and r.headers["Cache-Control"] == "no-store"
    conn.close()


def test_offline_window_needs_an_existing_record_in_that_mode(db, monkeypatch):
    monkeypatch.setattr(records.tz, "now_local", lambda: SUNDAY)
    gen = records.configure(db, 1, "enable")["generation"]
    records.record(db, 1, gen, finish(9), NAMES, SUNDAY.date())
    request = dict(action="set", peer=2, mode="singles", start="now")
    with pytest.raises(ValueError):
        records.window(db, 1, request | dict(mode="partners"), {})
    assert records.window(db, 1, request, {})["offer"]["peer"] == 2
    records.configure(db, 1, "erase", gen)
    assert records.window(db, 1, dict(action="check"), {})["offer"]["peer"] == 2
    with pytest.raises(ValueError):
        records.window(db, 1, request, {})
    db.execute("DELETE FROM admin_user WHERE id=2")
    assert not db.execute("SELECT * FROM office_gym_window").fetchall()
