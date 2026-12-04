"""The virtual office floor (/office): everyone's companion at a desk, who is online,
pokes and short chat bubbles.

Owner decisions (Dec 4, 2026): online status is always shown, with no way to turn it
off; chat is free text plus preset reactions and is NOT recorded. So everything here
lives in this process's memory only: nothing is written to the database, the audit log
or the application log, and a restart forgets it. A bubble reaches only the people
whose office page is open at that moment; there is no history to scroll back.

Only correct with one uvicorn worker, which is the project's required run mode
(see realtime.py).
"""
from __future__ import annotations

import asyncio
import time
import unicodedata

ONLINE_SECONDS = 5 * 60          # seen on any page within this window -> online
MAX_TEXT = 140
SAY_GAP_SECONDS = 2.0            # one bubble per person per this many seconds
POKE_GAP_SECONDS = 10.0          # one poke per pair per this many seconds
QUEUE_LIMIT = 100                # a stalled browser drops events instead of growing memory

PRESETS = ("👋 Hi!", "☕ Coffee?", "👍 Nice work", "🎉 Congrats!", "🙏 Thank you", "😂", "🍱 Lunch?", "💪 Kaya natin 'to")

_last_seen: dict[int, float] = {}            # user id -> monotonic time of last request
_in_room: dict[int, int] = {}                # user id -> open office streams
_subs: set[asyncio.Queue] = set()
_last_say: dict[int, float] = {}
_last_poke: dict[tuple[int, int], float] = {}


def _now() -> float:
    return time.monotonic()


def touch(user_id: int) -> None:
    """Called for every signed-in request: the person is online."""
    first = not is_online(user_id)
    _last_seen[user_id] = _now()
    if first:
        _publish({"type": "presence", "id": user_id, "online": True, "here": user_id in _in_room})


def is_online(user_id: int, now: float | None = None) -> bool:
    seen = _last_seen.get(user_id)
    return seen is not None and (now or _now()) - seen < ONLINE_SECONDS


def presence() -> dict[int, str]:
    """{user id: 'here' | 'online'} for everyone online; 'here' = office page open."""
    now = _now()
    out = {uid: "online" for uid in _last_seen if is_online(uid, now)}
    out.update({uid: "here" for uid in _in_room})
    return out


def clean_text(text: str) -> str:
    """One line, no control or invisible formatting characters, at most MAX_TEXT."""
    text = unicodedata.normalize("NFC", str(text or ""))
    kept = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch in "\r\n\t":
            kept.append(" ")
        elif cat in ("Cc", "Cs", "Co", "Cn") or (cat == "Cf" and ch != "‍"):
            continue                      # keep ZWJ so emoji sequences survive
        else:
            kept.append(ch)
    return " ".join("".join(kept).split())[:MAX_TEXT]


def _publish(event: dict) -> None:
    for q in list(_subs):
        if q.qsize() < QUEUE_LIMIT:
            q.put_nowait(event)


def join(user_id: int) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue()
    _subs.add(q)
    _in_room[user_id] = _in_room.get(user_id, 0) + 1
    _last_seen[user_id] = _now()
    if _in_room[user_id] == 1:
        _publish({"type": "presence", "id": user_id, "online": True, "here": True})
    return q


def leave(user_id: int, q: asyncio.Queue) -> None:
    _subs.discard(q)
    n = _in_room.get(user_id, 0) - 1
    if n > 0:
        _in_room[user_id] = n
        return
    _in_room.pop(user_id, None)
    _publish({"type": "presence", "id": user_id, "online": is_online(user_id), "here": False})


def say(user_id: int, text: str) -> str | None:
    """Show a bubble over the sender's companion. Returns an error, or None."""
    text = clean_text(text)
    if not text:
        return "empty"
    now = _now()
    if now - _last_say.get(user_id, -1e9) < SAY_GAP_SECONDS:
        return "too_fast"
    _last_say[user_id] = now
    _publish({"type": "say", "from": user_id, "text": text})
    return None


NUDGES = ("poke", "wave", "high5")


def poke(from_id: int, to_id: int, kind: str = "poke") -> str | None:
    if kind not in NUDGES:
        return "kind"
    if from_id == to_id:
        return "self"
    now = _now()
    key = (from_id, to_id)
    if now - _last_poke.get(key, -1e9) < POKE_GAP_SECONDS:
        return "too_fast"
    _last_poke[key] = now
    if len(_last_poke) > 5000:            # keep the throttle table bounded
        cutoff = now - POKE_GAP_SECONDS
        for k in [k for k, t in _last_poke.items() if t < cutoff]:
            _last_poke.pop(k, None)
    _publish({"type": "poke", "from": from_id, "to": to_id, "kind": kind})
    return None


def floor(conn) -> list[dict]:
    """Every active account with its companion, for the page's desks. No emails."""
    import storage as st
    rows = conn.execute(
        "SELECT a.id, a.avatar_kind, a.avatar_name, a.avatar_last_care_at, a.nickname, "
        "a.avatar_appearance_mode, a.avatar_equipment, r.name AS person_name, "
        "COALESCE(NULLIF(ou.short_name, ''), ou.name) AS team "
        "FROM admin_user a LEFT JOIN resource_person r ON r.id = a.rp_id "
        "LEFT JOIN org_unit ou ON ou.id = r.org_unit_id "
        "WHERE a.active = 1 ORDER BY COALESCE(NULLIF(a.nickname, ''), r.name, a.avatar_name, '') COLLATE NOCASE"
    ).fetchall()
    out = []
    cols = ("id", "avatar_kind", "avatar_name", "avatar_last_care_at", "nickname",
            "avatar_appearance_mode", "avatar_equipment", "person_name", "team")
    for row in rows:
        r = dict(zip(cols, row))
        kind = r["avatar_kind"] if st.valid_avatar_kind(r["avatar_kind"] or "") else st.AVATAR_DEFAULT
        try:
            stage = st.wellness_stats(conn, r["id"])["stage"]
        except Exception:                 # noqa: BLE001 — one bad row must not empty the floor
            stage = 1
        name = (r["nickname"] or "").strip() or (r["person_name"] or "").strip() or "A colleague"
        out.append({"id": r["id"], "name": name, "team": (r["team"] or "").strip() or "Office", "kind": kind, "stage": stage,
                    "pet": (r["avatar_name"] or "").strip(),
                    "mood": st.avatar_mood(r["avatar_last_care_at"]),
                    "preferences": st.wardrobe.normalize(kind, r["avatar_appearance_mode"], r["avatar_equipment"])})
    return out


# Where today's basic colleague status puts a companion. "onsite" and "unknown" stay at
# the desk; the rest go outside and leave an empty chair behind.
ZONES = (
    {"key": "field", "label": "Field site", "note": "In the field today"},
    {"key": "leave", "label": "Beach", "note": "On leave"},
    {"key": "wfh", "label": "Homes", "note": "Working from home"},
    {"key": "off", "label": "Park", "note": "Off today"},
)
ZONE_KEYS = {z["key"] for z in ZONES}
AWAY_SIGN = {"field": "📋", "leave": "🏖️", "wfh": "🏠", "off": "🌳"}


WHERE_LABELS = {"desk": "", "pantry": "On a break", "field": "In the field", "leave": "On leave",
                "wfh": "Working from home", "off": "Off today"}
AWAY_SIGN["pantry"] = "☕"


def place(people: list[dict], statuses: dict[int, str], extras: dict | None = None) -> list[dict]:
    """Stamp each person with where they are now ('desk', 'pantry' or a zone key) and whether
    it is their birthday. `statuses` is storage.colleague_status_for, so the admin's
    colleague-status scope still applies; `extras` is today_extras()."""
    extras = extras or {}
    breaks, birthdays = extras.get("breaks", set()), extras.get("birthdays", set())
    for p in people:
        state = statuses.get(p["id"], "unknown")
        p["where"] = state if state in ZONE_KEYS else "desk"
        if p["where"] == "desk" and p["id"] in breaks:
            p["where"] = "pantry"
        if state == "onsite":
            p["status"] = "In the office"
        else:
            p["status"] = WHERE_LABELS.get(p["where"], "")
        if p["where"] == "pantry":
            p["status"] = "On a break"
        p["birthday"] = p["id"] in birthdays
    return people


def today_extras(conn, viewer_id: int, now) -> dict:
    """What is happening right now that the floor can show, read from data the viewer can
    already see elsewhere:
      room      the conference room's approved booking for this hour (the Rooms board shows
                these titles to every signed-in account), or None;
      breaks    accounts on an approved break this hour (shown only as "On a break";
                the activity is never read);
      birthdays accounts whose birthday is today and shared with the viewer."""
    out = {"room": None, "breaks": set(), "birthdays": set()}
    day, hhmm = now.date().isoformat(), now.strftime("%H:%M")
    try:
        row = conn.execute(
            "SELECT r.title, MAX(s.end_time) FROM room_reservation r "
            "JOIN room_reservation_slot rs ON rs.reservation_id = r.id JOIN room_slot s ON s.id = rs.slot_id "
            "WHERE rs.day = ? AND r.status = 'approved' AND rs.is_approved = 1 AND r.id IN ("
            "  SELECT rs2.reservation_id FROM room_reservation_slot rs2 JOIN room_slot s2 ON s2.id = rs2.slot_id "
            "  WHERE rs2.day = ? AND rs2.is_approved = 1 AND s2.start_time <= ? AND ? < s2.end_time) "
            "GROUP BY r.id ORDER BY r.id LIMIT 1", (day, day, hhmm, hhmm)).fetchone()
        if row:
            out["room"] = {"title": row[0] or "Meeting", "until": row[1]}
    except Exception:                     # noqa: BLE001 — a missing table must not empty the floor
        pass
    try:
        for uid, start, hours in conn.execute(
                "SELECT user_id, start_time, hours FROM wellness_claim WHERE break_date = ? "
                "AND status IN ('approved', 'completed')", (day,)):
            h, m = (int(x) for x in str(start).split(":")[:2])
            end = f"{h + int(hours or 1):02d}:{m:02d}"
            if str(start) <= hhmm < end:
                out["breaks"].add(uid)
    except Exception:                     # noqa: BLE001
        pass
    try:
        import office_calendar as oc
        viewer = oc.viewer_paths(conn, viewer_id)
        out["birthdays"] = {c["user_id"] for c in
                            oc.celebrants_between(conn, viewer, now.date(), now.date(), exclude_self=False)}
    except Exception:                     # noqa: BLE001
        pass
    return out


def first_pods(pods_list: list[dict], viewer_team: str | None) -> list[dict]:
    """The viewer's own team pod first; the rest keep their order."""
    mine = [p for p in pods_list if p["team"] == viewer_team]
    return mine + [p for p in pods_list if p["team"] != viewer_team]


def zones(people: list[dict]) -> list[dict]:
    """The outside areas with the people in each. Field site and beach always show; homes
    and the park only when someone is there."""
    out = []
    for z in ZONES:
        here = [p for p in people if p.get("where") == z["key"]]
        if here or z["key"] in ("field", "leave"):
            out.append({**z, "people": here})
    return out


def pods(people: list[dict]) -> list[dict]:
    """Group desks into team pods, biggest team first; the general 'Office' pod last."""
    groups: dict[str, list[dict]] = {}
    for p in people:
        groups.setdefault(p["team"], []).append(p)
    order = sorted(groups, key=lambda t: (t == "Office", -len(groups[t]), t.lower()))
    return [{"team": t, "people": groups[t]} for t in order]


def reset() -> None:
    """Tests only."""
    _last_seen.clear(); _in_room.clear(); _subs.clear(); _last_say.clear(); _last_poke.clear()
