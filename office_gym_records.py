"""Opt-in, account-private live pickleball history and reciprocal play windows.

Only room finishes can update a record. Neither these totals nor play windows
are inputs to the room, public standings, awards or XP.
"""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timedelta

import tzutil as tz


def read(conn, uid):
    row = conn.execute("SELECT generation, records FROM office_gym_records WHERE user_id=?", (uid,)).fetchone()
    if row:
        return dict(generation=row[0], **json.loads(row[1]))
    return None


def configure(conn, uid, action, generation=None):
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        if action == "enable":
            conn.execute("INSERT OR IGNORE INTO office_gym_records VALUES (?,?,?)",
                         (uid, uuid.uuid4().hex, '{"singles":[],"partners":[]}'))
        elif action == "erase" and isinstance(generation, str):
            if not conn.execute("DELETE FROM office_gym_records WHERE user_id=? AND generation=?",
                                (uid, generation)).rowcount:
                raise ValueError("Records changed. Reopen Live Rivalries.")
        else:
            raise ValueError("Choose a record setting.")
        return read(conn, uid)


def _lines(m, uid, names):
    def score(player):
        if "series" in m:
            return sum(game[str(player)] == max(game.values()) for game in m["series"])
        return m["score"][str(player)]

    if "teams" not in m:
        other = m["b"] if m["a"] == uid else m["a"]
        mode = next((label for key, label in (("classic", "classic"), ("kitchen", "kitchen"),
                    ("clutch", "clutch"), ("series", "series"), ("king", "king"),
                    ("tournament", "cup")) if m.get(key)), "single")
        yield other, dict(mode=mode, mine=score(uid), theirs=score(other), best=m["longest"])
        return

    if "rotation" in m:
        mode, games = "round", m["rotation"]["games"]
    else:
        mode = "classic" if m.get("classic") else "series" if "series" in m else "single"
        games = [dict(teams=m["teams"], scores=[score(team[0]) for team in m["teams"]])]
    for game, stats in zip(games, m["partnerships"], strict=True):
        side = int(uid in game["teams"][1])
        partner = next(p for p in game["teams"][side] if p != uid)
        opponents = game["teams"][1-side]
        yield partner, dict(mode=mode, mine=game["scores"][side], theirs=game["scores"][1-side],
                            best=stats["best"], covers=stats["covers"][side], drives=stats["drives"][side],
                            pair="-".join(map(str, sorted(opponents))),
                            opponents=" + ".join(names.get(p) or "Companion" for p in opponents))


def participant(event, uid):
    if event.get("type") != "match_end" or event["reason"] != "points":
        return False
    m = event["match"]
    return not m["coop"] and any(uid in team for team in m.get("teams", [(m["a"], m["b"])]))


def record(conn, uid, generation, event, names, day):
    """Serialize duplicate streams. A closed or replaced archive cannot be reopened by a late finish."""
    if not participant(event, uid):
        return read(conn, uid)
    m, result = event["match"], event["result_id"]
    # Same Monday boundary as the browser's office clock.
    week = ((day - date(1970, 1, 1)).days + 3) // 7
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        archive = read(conn, uid)
        if not archive or archive["generation"] != generation:
            return archive
        kind = "partners" if "teams" in m else "singles"
        rows = {entry["id"]: entry for entry in archive[kind]}
        if any(game["result"] == result for row in rows.values() for game in row["recent"]):
            return archive
        for peer, line in _lines(m, uid, names):
            row = rows.get(peer) or dict(id=peer, wins=0, losses=0, best=0, recent=[])
            line["result"] = result
            row["pet"] = names.get(peer) or row.get("pet") or "Companion"
            won = line["mine"] > line["theirs"]
            row["wins" if won else "losses"] += 1
            row["best"] = max(row["best"], line["best"])
            if kind == "partners":
                previous = row["weekCovers"] if row.get("week") == week else 0
                row.update(week=week, weekCovers=min(3, previous + line["covers"]))
                for stat in ("covers", "drives"):
                    row[stat] = row.get(stat, 0) + line[stat]
            else:
                run = row.get("run", 0)
                line["revenge"] = won and run < 0
                row.update(last=result, run=max(run, 0)+1 if won else min(run, 0)-1)
                if row.get("race", {}).get("week") != week:
                    row["race"] = dict(week=week, mine=0, theirs=0)
                race = row["race"]
                if max(race["mine"], race["theirs"]) < 3:
                    side = "mine" if won else "theirs"
                    race[side] += 1
                    if race[side] == 3:
                        race["finish"] = result
            row["recent"] = [line, *row["recent"][:4]]
            rows.pop(peer, None)
            rows[peer] = row
        archive[kind] = list(rows.values())[-100:]
        payload = json.dumps({key: archive[key] for key in ("singles", "partners")}, separators=(",", ":"))
        conn.execute("UPDATE office_gym_records SET records=? WHERE user_id=?", (payload, uid))
        return archive


def window(conn, uid, data, present):
    """One 30-minute offer. Only reveal an overlap if both independently chose each other and the format."""
    now = tz.now_local().replace(second=0, microsecond=0)
    action = data.get("action")
    with conn:
        if action not in ("check", "set", "clear"):
            raise ValueError("Choose a play window.")
        if action != "check" or conn.execute("SELECT 1 FROM office_gym_window WHERE ends<=? LIMIT 1",
                                             (now.isoformat(),)).fetchone():
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM office_gym_window WHERE ends<=?", (now.isoformat(),))
        if action == "clear":
            conn.execute("DELETE FROM office_gym_window WHERE user_id=?", (uid,))
        if action == "set":
            peer, mode = data.get("peer"), data.get("mode")
            if mode not in ("singles", "partners") or type(peer) is not int or not 0 < peer < 2**63 or peer == uid:
                raise ValueError("Choose a rival or partner.")
            if peer not in present and not any(r["id"] == peer for r in (read(conn, uid) or {}).get(mode, ())):
                raise ValueError("Choose someone in the gym or in your synced history.")
            try:
                start = now if data.get("start") == "now" else datetime.fromisoformat(data["start"])
            except (TypeError, KeyError, ValueError):
                raise ValueError("Choose a time.") from None
            if (start.tzinfo or start.second or start.microsecond or
                    not now <= start <= now + timedelta(days=1)):
                raise ValueError("Pick a time in the next 24 hours.")
            if not conn.execute("SELECT 1 FROM admin_user WHERE id=? AND active=1", (peer,)).fetchone():
                raise ValueError("That player is unavailable.")
            conn.execute("""INSERT INTO office_gym_window (user_id, peer, mode, starts, ends)
                VALUES (?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET peer=excluded.peer,
                mode=excluded.mode, starts=excluded.starts, ends=excluded.ends""",
                         (uid, peer, mode, start.isoformat(), (start + timedelta(minutes=30)).isoformat()))
        row = conn.execute("""SELECT a.peer, a.mode, a.starts, a.ends,
                MAX(a.starts,b.starts), MIN(a.ends,b.ends)
            FROM office_gym_window a LEFT JOIN office_gym_window b
              ON b.user_id=a.peer AND b.peer=a.user_id AND b.mode=a.mode
            WHERE a.user_id=? AND a.ends>?""", (uid, now.isoformat())).fetchone()
        offer = None
        if row:
            offer = dict(peer=row[0], mode=row[1], start=row[2], end=row[3])
            if row[4] and row[4] < row[5] and row[5] > now.isoformat():
                offer["overlap"] = dict(start=row[4], end=row[5])
        return dict(now=now.isoformat(), offer=offer)
