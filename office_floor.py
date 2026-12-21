"""The virtual office (/office): companions in their reported settings, live presence,
reactions, short chat bubbles and shared furniture activities.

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
from collections import Counter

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
    _cafe_trays.pop(user_id, None)
    release_item(user_id)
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
    "coral": ("Coral", "conference", 37.5, 30, "#d35449", "❀"),
    "violet": ("Violet", "conference", 47.5, 16.67, "#824196", "◇"),
    "rose": ("Rose", "lounge", 30, 60, "#c04e82", "♥"),
    "pearl": ("Pearl", "lounge", 24, 86.67, "#bda888", "●"),
    "amber": ("Amber", "lounge", 45, 76.67, "#c77717", "✹"),
    "turquoise": ("Turquoise", "pantry", 82.5, 60, "#158f95", "❋"),
    "indigo": ("Indigo", "pantry", 60, 76.67, "#55488d", "✷"),
    "lime": ("Lime", "pantry", 66, 90, "#72962e", "✳"),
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
        "a.avatar_appearance_mode, a.avatar_equipment, a.rabbit_coat, a.bat_coat, a.dog_coat, a.owl_coat, a.bird_coat, a.fish_coat, a.dolphin_coat, a.mushroom_coat, a.cat_coat, a.succulent_coat, a.turtle_coat, a.bonsai_coat, a.cactus_coat, a.plant_coat, a.fern_coat, a.sunflower_coat, r.name AS person_name, "
        "COALESCE(NULLIF(ou.short_name, ''), ou.name) AS team "
        "FROM admin_user a LEFT JOIN resource_person r ON r.id = a.rp_id "
        "LEFT JOIN org_unit ou ON ou.id = r.org_unit_id "
        "WHERE a.active = 1 ORDER BY COALESCE(NULLIF(a.nickname, ''), r.name, a.avatar_name, '') COLLATE NOCASE"
    ).fetchall()
    out = []
    cols = ("id", "avatar_kind", "avatar_name", "avatar_last_care_at", "nickname",
            "avatar_appearance_mode", "avatar_equipment", "rabbit_coat", "bat_coat", "dog_coat", "owl_coat", "bird_coat", "fish_coat", "dolphin_coat", "mushroom_coat", "cat_coat", "succulent_coat", "turtle_coat", "bonsai_coat", "cactus_coat", "plant_coat", "fern_coat", "sunflower_coat", "person_name", "team")
    for row in rows:
        r = dict(zip(cols, row))
        kind = r["avatar_kind"] if st.valid_avatar_kind(r["avatar_kind"] or "") else st.AVATAR_DEFAULT
        try:
            stage = st.wellness_stats(conn, r["id"], kind)["stage"]
        except Exception:                 # noqa: BLE001 — one bad row must not empty the floor
            stage = 1
        name = (r["nickname"] or "").strip() or (r["person_name"] or "").strip() or "A colleague"
        out.append({"id": r["id"], "name": name, "team": (r["team"] or "").strip() or "Office", "kind": kind, "stage": stage,
                    "pet": (r["avatar_name"] or "").strip(),
                    "mood": st.avatar_mood(r["avatar_last_care_at"]),
                    "preferences": st.wardrobe.normalize(kind, r["avatar_appearance_mode"], r["avatar_equipment"], r.get(f"{kind}_coat"))})
    return out


# Today's work arrangement selects the setting and starting spot.
SCENES = (
    {"key": "office", "label": "Office"},
    {"key": "cafe", "label": "Café"},
    {"key": "field", "label": "Field", "note": "In the field today"},
    {"key": "leave", "label": "On leave", "note": "On leave or off today"},
)
SPOTS = {"office": ("conference", "desks", "lounge", "pantry", "gym"), "cafe": ("cafe",), "field": ("site",), "leave": ("beach",)}
SPOT_LABELS = {"gym": "Wellness gym", "desks": "Desks", "conference": "Conference room", "pantry": "Pantry", "lounge": "Lounge",
               "cafe": "Café", "site": "Field site", "beach": "Beach"}
MOVE_SPOTS = ("desks", "conference", "pantry", "lounge", "gym")     # where a person may walk their companion
MOVE_GAP_SECONDS = 3.0

# status -> (scene, spot, label)
_PLACES = {"field": ("field", "site", "In the field"), "leave": ("leave", "beach", "On leave"),
           "off": ("leave", "beach", "Off today"), "wfh": ("cafe", "cafe", "Working from home"),
           "onsite": ("office", "desks", "In the office")}

# Each item has a fixed approach point on its own map.
ITEMS = {
    "office": {"chair": ("conference", 26, 35), "chair-window": ("conference", 20, 13.5), "computer": ("desks", 35.2, 61),
               "computer-west": ("desks", 24.8, 61), "computer-east": ("desks", 62.5, 61),
               "computer-window": ("desks", 72.9, 61), "sofa": ("lounge", 20, 61), "coffee": ("pantry", 73, 80)},
    "field": {"jeep": ("site", 56, 21), "hut": ("site", 71, 23),
              "water-hut": ("site", 79, 28), "water-path": ("site", 66, 79),
              "chair": ("site", 44, 55), "computer": ("site", 62, 73), "coffee": ("site", 68, 36)},
    "leave": {"bbq": ("beach", 30, 47), "treehouse": ("beach", 77, 43), "kayak": ("beach", 23, 32),
              "mat": ("beach", 76, 62), "umbrella-mat": ("beach", 24, 59),
              "sofa": ("beach", 34, 62), "chair": ("beach", 64, 54), "coffee": ("beach", 49, 78)},
    "cafe": {"sofa": ("cafe", 12, 57), "chair": ("cafe", 81, 75),
             "computer": ("cafe", 38, 69), "computer-middle": ("cafe", 52, 69),
             "computer-right": ("cafe", 66, 69), "coffee": ("cafe", 47, 30), "pastry": ("cafe", 69, 30),
             "muffin": ("cafe", 72, 30), "booth": ("cafe", 16, 36), "booth-inner": ("cafe", 16, 39)},
}
ITEM_LABELS = {"booth": ("", "Sit at the shared booth"), "pastry": ("", "Take a pastry"),
               "chair": ("🪑", "Sit down"), "chair-window": ("🪑", "Take the window-side meeting seat"), "computer": ("💻", "Use computer"),
               "sofa": ("🛋️", "Relax on sofa"), "coffee": ("☕", "Get coffee")}
ITEM_LABELS.update({"bbq": ("", "Eat a grilled skewer at the beach bar"), "treehouse": ("", "Climb the tree house"), "kayak": ("", "Launch kayak"),
                    "mat": ("", "Beach mat and sun hat"), "umbrella-mat": ("", "Lie down under the umbrella")})
ITEM_LABELS.update({key: ("💻", f"Work at the {side} laptop")
                    for key, side in [("computer-middle", "middle"), ("computer-right", "right")]})
ITEM_LABELS.update({f"computer-{side}": ("💻", f"Use the {side} workstation")
                    for side in ("west", "east", "window")})
# Painted office stations: room, walkable approach, contact, tap center, pose and label.
OFFICE_FURNITURE = {
    "feeder": ("conference", (53, 25), (53, 22.5), (49.7, 6), "window", "Watch wildlife at the center window"),
    "jump-rope": ("gym", (32.5, 87), (32.5, 83), (32.5, 82), "skip", "Jump rope on the green mat"),
    "dumbbells": ("gym", (38.5, 87), (38.5, 83), (38.5, 82), "lift", "Lift dumbbells on the coral mat"),
    "printer": ("desks", (17, 52), (15.6, 51), (8.6, 44), "print", "Print and collect a sample page"),
    "dispenser": ("pantry", (86, 80), (86, 79.5), (86, 70), "drink", "Fill a glass of water"),
    "chair-west": ("conference", (12, 25), (14.7, 25), (14.7, 23), "chair", "Sit at the left end of the meeting table"),
    "chair-east": ("conference", (34, 25), (31, 25), (31, 23), "chair", "Sit at the right end of the meeting table"),
    "chair-near-left": ("conference", (20, 35), (20, 30), (20, 29), "meeting-near", "Take the left aisle seat"),
    "chair-far-right": ("conference", (26, 13.5), (26, 19.8), (26, 17), "meeting-window", "Take the right window seat"),
    "sofa-end": ("lounge", (8, 90), (10, 82), (10, 82), "sofa", "Read on the side sofa"),
    "sofa-corner": ("lounge", (10, 62), (11, 73), (11, 72), "sofa", "Sit at the sofa corner"),
    "sofa-right": ("lounge", (26, 61), (23, 71), (23, 68), "sofa", "Read on the right cushion"),
    "pantry-seat": ("pantry", (72, 92), (74, 89), (74, 88), "chair", "Sit at the left pantry chair"),
    "pantry-seat-right": ("pantry", (83, 92), (80, 89), (80, 88), "chair", "Sit at the right pantry chair"),
    "bookshelf": ("lounge", (7, 64), (8.5, 76), (6, 74), "browse", "Browse the bookshelf"),
    "lunch": ("pantry", (79, 80), (79, 80), (79, 69), "lunch", "Pick up lunch at the counter"),
    "tv": ("desks", (69, 34), (70, 33), (77, 17), "watch", "Watch TV"),
    "tv-right": ("desks", (92, 34), (90, 33), (83, 17), "watch", "Watch TV from the right"),
}
for side, x in (("west", 24.8), ("inner", 35.2), ("east", 62.5), ("window", 72.9)):
    OFFICE_FURNITURE[f"desk-seat-{side}"] = (
        "desks", (x, 36), (x, 39), (x, 38.5), "chair", f"Sit at the {side} window-facing desk row"
    )
for key, (room, approach, contact, center, pose, label) in OFFICE_FURNITURE.items():
    ITEMS["office"][key] = (room, *approach)
    ITEM_LABELS[key] = ("", label)

# The waiting place and the exit are separate from the dispenser and each other.
COFFEE_SPACES = {
    "office": ((69, 80), (92, 88)),
    "cafe": ((36, 35), (58, 35)),
    "field": ((58, 38), (73, 35)),
    "leave": ((59, 81), (41, 83)),
}
# Step clear of the machine or viewing spot so the next visitor can approach.
TIMED_EXITS = {"feeder": (56, 29), "printer": (16, 57), "dispenser": (91, 83),
               "jump-rope": (29, 91), "dumbbells": (44, 85)}
_items = {}
_cafe_trays: dict[int, dict] = {}


def assigned_scene(status):
    return _PLACES.get(status, _PLACES["onsite"])[0]


_spot: dict[int, str] = {}                   # user id -> office spot they walked to (memory only)
_points: dict[int, dict] = {}                # optional map destination for a manual room move
_last_move: dict[int, float] = {}


def _place(uid, spot, point, item=None, *, event_type="move"):
    _spot[uid] = spot
    event = {"type": event_type, "id": uid, "spot": spot}
    if spot == "cafe":
        event["tray"] = _cafe_trays.get(uid, {}).copy()
    if item:
        event["item"] = item
    if point is None:
        _points.pop(uid, None)
    else:
        _points[uid] = point
        event["point"] = point
    _publish(event)


def _serve_coffee(uid, scene):
    spot, x, y = ITEMS[scene]["coffee"]
    claim = (scene, "coffee", _now())
    _items[uid] = claim
    if scene == "cafe":
        _cafe_trays.setdefault(uid, {})["drink"] = "coffee"
    _place(uid, spot, {"x": x, "y": y}, "coffee")
    _release_later(uid, claim)


def _release_later(uid, claim):
    def finish():
        if _items.get(uid) is claim:
            release_item(uid)

    asyncio.get_running_loop().call_later(15, finish)


def _serve_next(scene):
    for uid, claim in _items.items():
        if claim[:2] == (scene, "coffee-line"):
            _serve_coffee(uid, scene)
            break


def release_item(uid):
    claim = _items.pop(uid, None)
    if not claim:
        return
    scene, item, _ = claim
    if item in ("coffee", "coffee-line"):
        spot = ITEMS[scene]["coffee"][0]
        x, y = COFFEE_SPACES[scene][1]
    elif item in TIMED_EXITS:
        spot = ITEMS[scene][item][0]
        x, y = TIMED_EXITS[item]
    else:
        spot, x, y = ITEMS[scene][item]
    _place(uid, spot, {"x": x, "y": y}, event_type="release")
    if item == "coffee":
        _serve_next(scene)


def move(user_id: int, spot: str, point: dict | None = None, *, scene="office", item=None) -> str | None:
    """Walk the person's companion to another office spot. Kept in memory while they are online."""
    room_move = item is None and point is None
    if room_move and scene == "office" and spot == "conference":
        taken = {claim[1] for uid, claim in _items.items() if uid != user_id and claim[0] == scene}
        item = next((key for key in ITEMS[scene] if key.startswith("chair") and key not in taken), None)
    if item is not None:
        if not isinstance(item, str) or item not in ITEMS.get(scene, {}):
            return "spot"
        if scene == "cafe" and item == "booth":
            occupied = {claim[1] for uid, claim in _items.items() if uid != user_id and claim[0] == scene}
            item = "booth-inner" if "booth" in occupied else "booth"
        spot, x, y = ITEMS[scene][item]
        existing = _items.get(user_id)
        if item in TIMED_EXITS and existing and existing[:2] == (scene, item):
            return None
        if item == "coffee" and existing and existing[:2] in ((scene, "coffee"), (scene, "coffee-line")):
            return None
        if item == "coffee" and any(claim[:2] == (scene, "coffee") for claim in _items.values()):
            item = "coffee-line"
            x, y = COFFEE_SPACES[scene][0]
        driving = scene == "field" and item == "jeep" and point is not None
        if driving and (not existing or existing[:2] != (scene, item)):
            return "spot"
        if not driving:
            point = {"x": x, "y": y}
        if any(owner != user_id and claim[:2] == (scene, item) for owner, claim in _items.items()):
            return "line_full" if item == "coffee-line" else "occupied"
    if spot not in SPOTS[scene] or (point is None and spot not in MOVE_SPOTS):
        return "spot"
    now = _now()
    if point is not None and not (isinstance(point, dict) and set(point) == {"x", "y"}
                                  and all(type(n) in (int, float) and 0 <= n <= 100 for n in point.values())):
        return "spot"
    if now - _last_move.get(user_id, -1e9) < (MOVE_GAP_SECONDS if room_move else 0.25):
        return "too_fast"
    _last_move[user_id] = now
    previous = _items.pop(user_id, None)
    if item == "coffee":
        _serve_coffee(user_id, scene)
    else:
        if item:
            _items[user_id] = (scene, item, now)
        if scene == "cafe" and item in ("pastry", "muffin"):
            _cafe_trays.setdefault(user_id, {})["pastry"] = "croissant" if item == "pastry" else "muffin"
        _place(user_id, spot, point, item)
        if item in TIMED_EXITS:
            _release_later(user_id, _items[user_id])
    if previous and previous[1] == "coffee":
        _serve_next(previous[0])
    return None


def finish_refreshment(uid, action):
    claim = _items.get(uid)
    if not claim or claim[0] != "cafe":
        return False
    seat = claim[1]
    if seat not in ("chair", "sofa", "booth", "booth-inner") and not seat.startswith("computer"):
        return False
    tray = _cafe_trays.get(uid, {})
    if action == "eat" and tray.get("pastry") in ("muffin", "croissant"):
        served = tray["pastry"]
        tray["pastry"] = "plate"
    elif action == "sip" and tray.get("drink") == "coffee":
        served = tray["drink"]
        tray["drink"] = "empty-cup"
    else:
        return False
    _publish({"type": "refreshment", "id": uid, "served": served, "tray": tray.copy()})
    return True


def cafe_trays():
    return {uid: tray.copy() for uid, tray in _cafe_trays.items()}


def moved_items():
    return {uid: claim[1] for uid, claim in _items.items()}


def moved_points() -> dict[int, dict]:
    return {uid: _points[uid] for uid in moved() if uid in _points}


def moved() -> dict[int, str]:
    """Spots people walked to, for those still online; an offline companion goes back to its place."""
    now = _now()
    return {uid: spot for uid, spot in _spot.items() if uid in _in_room or is_online(uid, now)}


# Relative standing room in the Garden office, allowing for the furniture.
_OFFICE_SPACE = {"desks": 11, "lounge": 4, "conference": 3, "pantry": 4, "gym": 3}
OFFICE_CROWD = 8


def place(people: list[dict], statuses: dict[int, str], extras: dict | None = None,
          walked: dict[int, str] | None = None, *, viewer_id: int | None = None) -> list[dict]:
    """Stamp each person with their scene, spot ('home' is where they return to), status label
    and birthday. `statuses` is storage.colleague_status_for, so the admin's colleague-status
    scope still applies; `extras` is today_extras(); `walked` is moved()."""
    extras, walked = extras or {}, walked or {}
    breaks, birthdays = extras.get("breaks", set()), extras.get("birthdays", set())
    free = []
    occupied = Counter()
    for p in people:
        scene, spot, label = _PLACES.get(statuses.get(p["id"], "unknown"), ("office", "desks", ""))
        p["base_home"], p["base_status"] = spot, label
        assignment = extras.get("assignments", {}).get(p["id"])
        if assignment:
            spot, label = assignment["spot"], assignment["label"]
        elif scene != "leave" and p["id"] in breaks:
            spot, label = ("gym" if scene == "office" else spot), "On a break"
        p["scene"], p["home"], p["status"] = scene, spot, label
        p["movable"] = scene == "office"
        destination = walked.get(p["id"])
        p["spot"] = destination if not assignment and p["id"] not in breaks and p["movable"] and destination in MOVE_SPOTS else spot
        p["birthday"] = p["id"] in birthdays
        p["rest_area"] = None
        if scene == "office":
            if spot == "desks" and not assignment and not destination and p["id"] != viewer_id:
                free.append(p)
            else:
                occupied[p["spot"]] += 1

    # Set a starting spot and a fallback for full desks. Manual moves, scheduled activities,
    # home rooms and work statuses are independent of the visual routine.
    if occupied["desks"] + len(free) > OFFICE_CROWD:
        areas = [key for key in _OFFICE_SPACE if key != "conference" or not extras.get("room")]
        for p in free:
            area = min(areas, key=lambda key: (occupied[key] + 1) / _OFFICE_SPACE[key])
            p["spot"] = p["rest_area"] = area
            occupied[area] += 1
    return people


def scenes(people: list[dict]) -> list[dict]:
    """Group companions by setting and spot."""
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
            "SELECT r.title, MAX(s.end_time), r.id, r.calendar_entry_id, r.event_id FROM room_reservation r "
            "JOIN room_reservation_slot rs ON rs.reservation_id = r.id JOIN room_slot s ON s.id = rs.slot_id "
            "WHERE rs.day = ? AND r.status = 'approved' AND rs.is_approved = 1 AND r.id IN ("
            "  SELECT rs2.reservation_id FROM room_reservation_slot rs2 JOIN room_slot s2 ON s2.id = rs2.slot_id "
            "  WHERE rs2.day = ? AND rs2.is_approved = 1 AND s2.start_time <= ? AND ? < s2.end_time) "
            "GROUP BY r.id ORDER BY r.id LIMIT 1", (day, day, hhmm, hhmm)).fetchone()
        if row:
            out["reservation_id"], out["entry_id"], out["event_id"] = row[2:5]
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


# Joining a room is a transient floor interaction scoped to one booking.
_joined_room = {}


def floor_context(conn, user, statuses, now):
    import office_calendar as oc
    import storage as st

    extras = today_extras(conn, user["id"], now)
    assignments = {}
    extras["assignments"] = assignments
    day, clock = now.date().isoformat(), now.strftime("%H:%M")
    viewer = oc.viewer_context(conn, user)
    rid = extras.get("reservation_id")

    def schedule(people, title, modality, url, group, booked):
        for person in people:
            uid = person["user_id"]
            scene = assigned_scene(statuses.get(uid))
            if scene == "leave" or (scene == "cafe" and modality not in ("online", "hybrid")):
                continue
            spot = {"office": "conference" if booked else "desks", "cafe": "cafe", "field": "site"}[scene]
            assignments.setdefault(uid, {"spot": spot, "group": group,
                                        "label": "Scheduled together · " + title, "url": url})

    # Room requests can link directly to a CSS activity or to its calendar entry.
    if extras.get("event_id"):
        for activity in oc._activities_layer(conn, viewer, day, day, "bureau"):
            if activity["key"] == f"event:{extras['event_id']}":
                schedule(activity["people"], activity["title"], activity["modality"],
                         activity["url"], -rid, True)
                break
    occurrences = st.cal_occurrences_between(conn, day, day)
    for entry, start, _ in sorted(occurrences, key=lambda o: (
            o[0]["id"] != extras.get("entry_id"), o[0]["id"])):
        booked = entry["id"] == extras.get("entry_id")
        timed = entry["start_time"] and entry["end_time"] and entry["start_time"] <= clock < entry["end_time"]
        if (entry["status"] != "confirmed" or not (timed or booked)
                or not oc.entry_visible(viewer, entry, oc.entry_owner_paths(conn, entry))):
            continue
        schedule(entry["people"], entry["title"], entry["modality"],
                 f"/calendar/entries/{entry['id']}?date={start}", -rid if booked else entry["id"], booked)
    if rid:
        for uid, booking in _joined_room.copy().items():
            if booking == (rid, day) and assigned_scene(statuses.get(uid)) == "office":
                assignments[uid] = {"spot": "conference", "group": -rid,
                    "label": "Joined · " + extras["room"]["title"], "url": f"/calendar/rooms/{rid}"}
    for uid in extras["breaks"]:
        scene = assigned_scene(statuses.get(uid))
        if scene != "leave":
            assignments[uid] = {"spot": {"office": "gym", "cafe": "cafe", "field": "site"}[scene],
                                "label": "On a break"}
    pending = conn.execute("SELECT 1 FROM wellness_claim WHERE user_id=? AND status='pending' "
                           "AND break_date>=? LIMIT 1", (user["id"], day)).fetchone()
    return {"settings": {uid: assigned_scene(status) for uid, status in statuses.items()},
            "assignments": assignments, "room": extras["room"], "reservation": rid,
            "joined": bool(rid and _joined_room.get(user["id"]) == (rid, day)), "pending": bool(pending)}, extras


def set_booking_joined(uid, rid, day, joined):
    if joined:
        _joined_room[uid] = (rid, day)
    else:
        _joined_room.pop(uid, None)


def reset() -> None:
    """Tests only."""
    _last_seen.clear(); _in_room.clear(); _subs.clear(); _last_say.clear(); _last_poke.clear()
    _joined_room.clear()
    _items.clear(); _cafe_trays.clear()
    _spot.clear(); _points.clear(); _last_move.clear()
