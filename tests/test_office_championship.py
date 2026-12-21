"""Weekly pickleball bests, score limits and the account boundary."""
from datetime import date, timedelta

import pytest

import office_championship as championship
import storage as st


MONDAY = date(2026, 12, 28)


@pytest.fixture
def db(tmp_path):
    conn = st.connect(tmp_path / "championship.db")
    st.init_db(conn)
    with conn:
        for uid in range(1, 9):
            conn.execute("INSERT INTO admin_user (id,username,pw_hash,salt,role,avatar_name) VALUES (?,?, '', '', 'viewer', ?)",
                         (uid, f"test{uid}@example.invalid", f"Pet {uid}"))
    yield conn
    conn.close()


def test_weekly_retries_medals_and_monday_reset(db):
    assert championship.peak(db, 1) == 0
    assert championship.record(db, 1, MONDAY, 15) == dict(total=15, gained=15, peak=15, unlocked=None)
    assert championship.record(db, 1, MONDAY, 20) == dict(total=20, gained=5, peak=20, unlocked="Dusk")
    assert championship.record(db, 1, MONDAY, 20)["unlocked"] is None
    assert championship.record(db, 1, MONDAY, 0)["gained"] == 0
    for i, prize in enumerate([None, "Polar", None, "Sunburst"], 1):
        assert championship.record(db, 1, MONDAY + timedelta(days=i), 20)["unlocked"] == prize
    sunday = MONDAY + timedelta(days=6)
    assert championship.record(db, 1, sunday, 0)["total"] == 100
    st.init_db(db)
    board = championship.standings(db, 1, sunday)
    assert board["start"] == "2026-12-28" and board["today"] == 6
    assert board["bests"] == [20, 20, 20, 20, 20, None, 0]
    assert board["total"] == board["peak"] == 100
    next_week = sunday + timedelta(days=1)
    fresh = championship.standings(db, 1, next_week)
    assert fresh["peak"] == 100 and fresh["total"] == 0 and fresh["rank"] is None
    assert fresh["bests"] == [None] * 7 and fresh["leaders"] == []
    assert championship.record(db, 1, next_week, 24) == dict(total=24, gained=24, peak=100, unlocked=None)
    assert championship.record(db, 1, sunday, 24) is None
    assert championship.standings(db, 1, next_week)["bests"] == [24] + [None] * 6


def test_weekly_rank_includes_people_outside_top_five_and_hides_account_data(db):
    for uid, score in enumerate([24, 24, 5, 19, 20, 9, 1, 23], 1):
        championship.record(db, uid, MONDAY, score)
    with db:
        db.execute("UPDATE admin_user SET active=0 WHERE id=8")
        db.execute("UPDATE admin_user SET avatar_name=NULL WHERE id=1")
    board = championship.standings(db, 7, MONDAY)
    assert board["rank"] == 7 and board["total"] == 1
    assert [row["rank"] for row in board["leaders"]] == [1, 1, 3, 4, 5]
    assert [row["score"] for row in board["leaders"]] == [24, 24, 20, 19, 9]
    assert board["leaders"][0]["pet"] == "Companion"
    assert all(set(row) == {"rank", "score", "pet", "me"} and not row["me"] for row in board["leaders"])
    assert championship.standings(db, 2, MONDAY)["leaders"][1]["me"]
    with db:
        db.execute("DELETE FROM admin_user WHERE id=2")
    assert championship.peak(db, 2) == 0


def test_weekly_maximum_and_invalid_scores(db):
    for value in (-1, 25, True, 3.5, "24", None):
        with pytest.raises(ValueError):
            championship.record(db, 1, MONDAY, value)
    assert championship.standings(db, 1, MONDAY)["leaders"] == []
    for i in range(7):
        day = MONDAY + timedelta(days=i)
        championship.record(db, 1, day, 24)
        assert championship.record(db, 1, day, 22)["gained"] == 0
    assert championship.peak(db, 1) == 168
    assert db.execute("SELECT count(*) FROM office_gym_week").fetchone()[0] == 1


def test_weekly_concurrent_retries_keep_best(db):
    from concurrent.futures import ThreadPoolExecutor
    path = db.execute("PRAGMA database_list").fetchone()[2]

    def submit(score):
        conn = st.connect(path)
        try:
            return championship.record(conn, 1, MONDAY, score)["gained"]
        finally:
            conn.close()

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(submit, [13, 16, 24, 21, 17, 22])) == 24
    assert championship.standings(db, 1, MONDAY)["total"] == 24


def test_trophy_room_daily_peak_migrates_and_survives_new_weeks(db):
    with db:
        db.execute("ALTER TABLE office_gym_week DROP COLUMN daily_peak")
        db.executemany("INSERT INTO office_gym_week (user_id,week_start,bests,peak) VALUES (?,?,?,?)", [
            (1, MONDAY.isoformat(), "[8,20,14,null,null,null,null]", 105),
            (2, MONDAY.isoformat(), "[0,null,null,null,null,null,null]", 0),
        ])
    st.init_db(db)
    assert championship.records(db, 1) == (105, 20)
    assert championship.records(db, 2) == championship.records(db, 3) == (0, 0)
    championship.record(db, 1, MONDAY + timedelta(days=7), 8)
    st.init_db(db)
    assert championship.records(db, 1) == (105, 20)
    championship.record(db, 1, MONDAY + timedelta(days=7), 24)
    assert championship.records(db, 1) == (105, 24)
    with db:
        db.execute("DELETE FROM admin_user WHERE id=1")
    assert championship.records(db, 1) == (0, 0)
