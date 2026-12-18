"""Weekly pickleball standings. Only validated Daily Boss finishes count."""
from __future__ import annotations

from datetime import date, timedelta
import json

REWARDS = ((20, "Bronze", "Dusk"), (60, "Silver", "Polar"), (100, "Gold", "Sunburst"))


def _monday(day: date) -> str:
    return (day - timedelta(days=day.weekday())).isoformat()


def records(conn, uid):
    row = conn.execute("SELECT peak, daily_peak FROM office_gym_week WHERE user_id=?", (uid,)).fetchone()
    return (row[0], row[1]) if row else (0, 0)


def peak(conn, uid):
    return records(conn, uid)[0]


def record(conn, uid, day, score):
    """Replace one daily best atomically, including when two devices finish together."""
    if type(score) is not int or not 0 <= score <= 24:
        raise ValueError("Invalid Daily Boss score")
    week = _monday(day)
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT week_start, bests, peak FROM office_gym_week WHERE user_id=?", (uid,)).fetchone()
        # A delayed Sunday write must never replace the new week's scores.
        if row and row[0] > week:
            return None
        bests = json.loads(row[1]) if row and row[0] == week else [None] * 7
        old_peak = row[2] if row else 0
        index = day.weekday()
        previous = bests[index]
        gained = max(0, score - (previous or 0))
        bests[index] = max(score, previous or 0)
        total = sum(value or 0 for value in bests)
        new_peak = max(old_peak, total)
        if gained or previous is None:
            conn.execute("""
                INSERT INTO office_gym_week (user_id, week_start, bests, peak, daily_peak) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET week_start=excluded.week_start,
                    bests=excluded.bests, peak=excluded.peak, daily_peak=MAX(daily_peak, excluded.daily_peak)
            """, (uid, week, json.dumps(bests), new_peak, score))
    unlocked = next((court for points, _, court in REWARDS if old_peak < points <= new_peak), None)
    return dict(total=total, gained=gained, peak=new_peak, unlocked=unlocked)


def standings(conn, uid, day):
    week = _monday(day)
    result = dict(start=week, today=day.weekday(), bests=[None] * 7, total=0,
                  peak=peak(conn, uid), rank=None, leaders=[])
    # Read current companion names. No identity snapshots, account IDs or
    # other players' daily breakdowns are sent to the browser.
    rows = conn.execute("""
        SELECT w.user_id, w.bests, a.avatar_name
        FROM office_gym_week w JOIN admin_user a ON a.id=w.user_id
        WHERE a.active=1 AND w.week_start=? ORDER BY w.user_id
    """, (week,))
    scores = []
    for user, encoded, pet in rows:
        bests = json.loads(encoded)
        scores.append((sum(value or 0 for value in bests), user, pet))
        if user == uid:
            result["bests"] = bests
    scores.sort(key=lambda row: -row[0])
    previous = None
    for place, (total, user, pet) in enumerate(scores, 1):
        if total != previous:
            rank = place
            previous = total
        if place <= 5:
            result["leaders"].append(dict(rank=rank, score=total, pet=(pet or "").strip() or "Companion",
                                          me=user == uid))
        if user == uid:
            result.update(rank=rank, total=total)
    return result
