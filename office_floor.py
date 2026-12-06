"""The virtual office (/office): everyone's companion in one of three scenes (office, field,
leave), who is online, pokes, short chat bubbles and walking to another office spot.

Owner decisions (Dec 4, 2026): online status is always shown, with no way to turn it
off; chat is free text plus preset reactions and is NOT recorded. Chat, pokes and movement
live in this process's memory only: nothing is written to the database, the audit log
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


# Coordinates are percentages of the painted office, on walkable ground.
PAROLS = {
    "gold": ("Gold", "desks", 15, 43.33, "#f2ad27", "✧"),
    "jade": ("Jade", "desks", 50, 56.67, "#278458", "❖"),
    "ruby": ("Ruby", "desks", 90, 53.33, "#b32a42", "✿"),
    "sapphire": ("Sapphire", "conference", 10, 26.67, "#295ebc", "✦"),
    "coral": ("Coral", "conference", 35, 26.67, "#d35449", "❀"),
    "violet": ("Violet", "conference", 47.5, 16.67, "#824196", "◇"),
    "rose": ("Rose", "lounge", 35, 70, "#c04e82", "♥"),
    "pearl": ("Pearl", "lounge", 35, 83.33, "#bda888", "●"),
    "amber": ("Amber", "lounge", 45, 76.67, "#c77717", "✹"),
    "turquoise": ("Turquoise", "pantry", 75, 66.67, "#158f95", "❋"),
    "indigo": ("Indigo", "pantry", 65, 76.67, "#55488d", "✷"),
    "lime": ("Lime", "pantry", 70, 90, "#72962e", "✳"),
}


def collected_parols(conn, uid):
    return [row[0] for row in conn.execute(
        "SELECT parol FROM office_parol WHERE user_id=? ORDER BY parol", (uid,)) if row[0] in PAROLS]


def equipped_players(conn):
    return [row[0] for row in conn.execute("SELECT user_id FROM office_christmas_skin")]


def publish_skin(uid, equipped):
    _publish({"type": "skin", "id": uid, "equipped": equipped})


def at_parol(uid, key):
    _, spot, x, y, _, _ = PAROLS[key]
    point = _points.get(uid)
    return (point is not None and moved().get(uid) == spot
            and (point["x"] - x) ** 2 + (.75 * (point["y"] - y)) ** 2 <= 3 ** 2)


def floor(conn) -> list[dict]:
    """Every active account with its companion, for the scenes. No emails."""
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


# Scenes (Dec 4, 2026 owner decision): one shared office instead of a desk per person,
# plus a field scene and a leave scene. Today's basic colleague status picks the scene
# and the starting spot; an online person can walk their companion to another office spot.
SCENES = (
    {"key": "office", "label": "Office"},
    {"key": "field", "label": "Field", "note": "In the field today"},
    {"key": "leave", "label": "On leave", "note": "On leave or off today"},
)
SPOTS = {"office": ("conference", "desks", "screen", "lounge", "pantry"), "field": ("site",), "leave": ("beach",)}
SPOT_LABELS = {"desks": "Desks", "conference": "Conference room", "pantry": "Pantry", "lounge": "Lounge",
               "screen": "Video call", "site": "Field site", "beach": "Beach"}
MOVE_SPOTS = ("desks", "conference", "pantry", "lounge")     # where a person may walk their companion
MOVE_GAP_SECONDS = 3.0

# status -> (scene, spot, label)
_PLACES = {"field": ("field", "site", "In the field"), "leave": ("leave", "beach", "On leave"),
           "off": ("leave", "beach", "Off today"), "wfh": ("office", "screen", "Working from home"),
           "onsite": ("office", "desks", "In the office")}

_spot: dict[int, str] = {}                   # user id -> office spot they walked to (memory only)
_points: dict[int, dict] = {}                # optional map destination for a manual room move
_last_move: dict[int, float] = {}


def move(user_id: int, spot: str, point: dict | None = None) -> str | None:
    """Walk the person's companion to another office spot. Kept in memory while they are online."""
    if spot not in MOVE_SPOTS and not (point is not None and spot in ("site", "beach")):
        return "spot"
    now = _now()
    if point is not None and not (isinstance(point, dict) and set(point) == {"x", "y"}
                                  and all(type(n) in (int, float) and 0 <= n <= 100 for n in point.values())):
        return "spot"
    if now - _last_move.get(user_id, -1e9) < (0.25 if point else MOVE_GAP_SECONDS):
        return "too_fast"
    _last_move[user_id] = now
    _spot[user_id] = spot
    event = {"type": "move", "id": user_id, "spot": spot}
    if point is None:
        _points.pop(user_id, None)
    else:
        _points[user_id] = point
        event["point"] = point
    _publish(event)
    return None


def moved_points() -> dict[int, dict]:
    return {uid: _points[uid] for uid in moved() if uid in _points}


def moved() -> dict[int, str]:
    """Spots people walked to, for those still online; an offline companion goes back to its place."""
    now = _now()
    return {uid: spot for uid, spot in _spot.items() if uid in _in_room or is_online(uid, now)}


def place(people: list[dict], statuses: dict[int, str], extras: dict | None = None,
          walked: dict[int, str] | None = None) -> list[dict]:
    """Stamp each person with their scene, spot ('home' is where they return to), status label
    and birthday. `statuses` is storage.colleague_status_for, so the admin's colleague-status
    scope still applies; `extras` is today_extras(); `walked` is moved()."""
    extras, walked = extras or {}, walked or {}
    breaks, birthdays = extras.get("breaks", set()), extras.get("birthdays", set())
    for p in people:
        scene, spot, label = _PLACES.get(statuses.get(p["id"], "unknown"), ("office", "desks", ""))
        if spot == "desks" and p["id"] in breaks:
            spot, label = "pantry", "On a break"
        p["scene"], p["home"], p["status"] = scene, spot, label
        p["movable"] = scene == "office" and spot != "screen"
        destination = walked.get(p["id"])
        p["spot"] = destination if p["movable"] and destination in MOVE_SPOTS else spot
        p["birthday"] = p["id"] in birthdays
    return people


def scenes(people: list[dict]) -> list[dict]:
    """The three scenes with the people at each spot."""
    out = []
    for sc in SCENES:
        here = [p for p in people if p.get("scene") == sc["key"]]
        out.append({**sc, "count": len(here),
                    "spots": {s: [p for p in here if p["spot"] == s] for s in SPOTS[sc["key"]]}})
    return out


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


def reset() -> None:
    """Tests only."""
    _last_seen.clear(); _in_room.clear(); _subs.clear(); _last_say.clear(); _last_poke.clear()
    _spot.clear(); _points.clear(); _last_move.clear()
