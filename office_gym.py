"""The gym room on the Office floor (/office/gym): a tap-along workout and pickleball, two players live while the rest
of the room watches (docs/OFFICE_GYM_PLAN.md, spot feedback #239).

Like office_floor.py, everything here lives in this process's memory: nothing is written to the database, the audit
log or the application log, and a restart empties the room. No growth points come from the gym (owner decision).
Only correct with one uvicorn worker, which is the project's required run mode (see realtime.py)."""
from __future__ import annotations

import asyncio
import itertools
import time

QUEUE_LIMIT = 100                 # a stalled browser drops events instead of growing memory
WIN_POINTS = 5                    # first to 5 wins a match
WORKOUTS = ("stretch", "treadmill", "weights")
ACTIVITIES = ("rest", "court") + tuple(f"workout:{w}" for w in WORKOUTS)
INVITE_SECONDS = 60               # an unanswered challenge lapses
ACTION_GAP_SECONDS = 0.25         # one hit or miss per person per this long

_subs: set[asyncio.Queue] = set()
_people: dict[int, dict] = {}     # user id -> {"id", "pet", "kind", "stage", "activity", "streams"}
_invites: dict[int, tuple[int, float]] = {}   # challenger -> (challenged, when)
_match: dict | None = None
_best_rally = {"day": "", "rally": 0, "by": []}
_match_ids = itertools.count(1)
_last_action: dict[int, float] = {}


def _now() -> float:
    return time.monotonic()


def _publish(event: dict) -> None:
    for q in list(_subs):
        if q.qsize() < QUEUE_LIMIT:
            q.put_nowait(event)


def _public(person: dict) -> dict:
    return {k: person[k] for k in ("id", "pet", "kind", "stage", "activity")}


def snapshot() -> dict:
    return {"type": "snapshot", "people": [_public(p) for p in _people.values()], "match": match_state(),
            "best": dict(_best_rally)}


def match_state() -> dict | None:
    return dict(_match, score={str(k): v for k, v in _match["score"].items()}) if _match else None


def join(user_id: int, info: dict) -> asyncio.Queue:
    """Open a gym stream for `user_id`. `info` is {"pet", "kind", "stage"} (shown by companion, never by name)."""
    q: asyncio.Queue = asyncio.Queue()
    _subs.add(q)
    person = _people.get(user_id)
    if person:
        person["streams"] += 1
    else:
        _people[user_id] = {"id": user_id, "pet": info.get("pet") or "", "kind": info.get("kind") or "plant",
                            "stage": int(info.get("stage") or 1), "activity": "rest", "streams": 1}
        _publish({"type": "enter", "person": _public(_people[user_id])})
    return q


def leave(user_id: int, q: asyncio.Queue) -> None:
    _subs.discard(q)
    person = _people.get(user_id)
    if not person:
        return
    person["streams"] -= 1
    if person["streams"] > 0:
        return
    _people.pop(user_id, None)
    _invites.pop(user_id, None)
    for frm, (to, _when) in list(_invites.items()):
        if to == user_id:
            _invites.pop(frm, None)
    if _match and user_id in (_match["a"], _match["b"]):
        _end(winner=_match["b"] if user_id == _match["a"] else _match["a"], reason="left")
    _publish({"type": "exit", "id": user_id})


def here(user_id: int) -> bool:
    return user_id in _people


def set_activity(user_id: int, activity: str) -> str | None:
    if user_id not in _people:
        return "not_here"
    if activity not in ACTIVITIES:
        return "activity"
    if _match and user_id in (_match["a"], _match["b"]) and activity != "court":
        return "in_match"
    _people[user_id]["activity"] = activity
    _publish({"type": "activity", "id": user_id, "activity": activity})
    return None


def challenge(from_id: int, to_id: int) -> str | None:
    if from_id not in _people or to_id not in _people:
        return "not_here"
    if from_id == to_id:
        return "self"
    if _match:
        return "court_busy"
    _invites[from_id] = (to_id, _now())
    _publish({"type": "challenge", "from": from_id, "to": to_id})
    return None


def accept(user_id: int, from_id: int) -> str | None:
    global _match
    invite = _invites.get(from_id)
    if invite and _now() - invite[1] > INVITE_SECONDS:
        _invites.pop(from_id, None)                       # lapsed
        return "no_invite"
    if not invite or invite[0] != user_id:                # not theirs to accept; the real one still stands
        return "no_invite"
    if from_id not in _people or user_id not in _people:
        return "not_here"
    if _match:
        return "court_busy"
    _invites.pop(from_id, None)
    _match = {"id": next(_match_ids), "a": from_id, "b": user_id, "score": {from_id: 0, user_id: 0},
              "turn": user_id, "rally": 0, "server": from_id, "lane": 0, "origin": 0}
    for uid in (from_id, user_id):
        _people[uid]["activity"] = "court"
    _publish({"type": "match", "match": match_state()})
    return None


def decline(user_id: int, from_id: int) -> str | None:
    invite = _invites.get(from_id)
    if not invite or invite[0] != user_id:
        return "no_invite"
    _invites.pop(from_id, None)
    _publish({"type": "declined", "from": from_id, "to": user_id})
    return None


def _check_turn(user_id, match_id, rally):
    if not _match or _match["id"] != match_id:
        return "no_match"
    if _match["turn"] != user_id:
        return "not_your_turn"
    if _match["rally"] != rally:
        return "stale"
    now = _now()
    if now - _last_action.get(user_id, -1e9) < ACTION_GAP_SECONDS:
        return "too_fast"
    _last_action[user_id] = now
    return None


def hit(user_id: int, match_id: int, rally: int, day: str = "", lane: int = 0) -> str | None:
    """The player whose turn it is returned the ball (judged on their own device)."""
    if type(lane) is not int or lane not in (-1, 0, 1):
        return "lane"
    err = _check_turn(user_id, match_id, rally)
    if err:
        return err
    other = _match["b"] if user_id == _match["a"] else _match["a"]
    # Lanes are relative to the hitter. Reverse the preceding target for the new hitter.
    _match.update(origin=-_match["lane"], lane=lane)
    _match["rally"] += 1
    _match["turn"] = other
    if day and (_best_rally["day"] != day or _match["rally"] > _best_rally["rally"]):   # the day's longest rally
        _best_rally.update(day=day, rally=_match["rally"], by=sorted((_match["a"], _match["b"])))
    _publish({"type": "hit", "match": _match["id"], "by": user_id, "rally": _match["rally"], "turn": other,
              "origin": _match["origin"], "lane": lane, "best": dict(_best_rally)})
    return None


def miss(user_id: int, match_id: int, rally: int) -> str | None:
    """The player whose turn it is missed: the point goes to the other player, who serves next."""
    err = _check_turn(user_id, match_id, rally)
    if err:
        return err
    other = _match["b"] if user_id == _match["a"] else _match["a"]
    _match["score"][other] += 1
    if _match["score"][other] >= WIN_POINTS:
        _end(winner=other, reason="points")
        return None
    _match.update(rally=0, server=other, turn=user_id, origin=0, lane=0)      # the scorer serves to the one who missed
    _publish({"type": "point", "match": match_state(), "to": other})
    return None


def forfeit(user_id: int) -> str | None:
    if not _match or user_id not in (_match["a"], _match["b"]):
        return "no_match"
    _end(winner=_match["b"] if user_id == _match["a"] else _match["a"], reason="forfeit")
    return None


def _end(winner: int, reason: str) -> None:
    global _match
    done = match_state()
    for uid in (_match["a"], _match["b"]):
        if uid in _people:
            _people[uid]["activity"] = "rest"
    _match = None
    _publish({"type": "match_end", "match": done, "winner": winner, "reason": reason})


def reset() -> None:
    """Tests only."""
    global _match
    _subs.clear(); _people.clear(); _invites.clear(); _last_action.clear()
    _match = None
    _best_rally.update(day="", rally=0, by=[])
