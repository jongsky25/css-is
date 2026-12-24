"""The gym room on the Office floor (/office/gym): a tap-along workout and pickleball, two or four players live while the rest
of the room watches (docs/OFFICE_GYM_PLAN.md, spot feedback #239).

The live room and daily leaderboard are in memory. The routes save weekly championship bests separately
(office_championship.py) and optional private records (office_gym_records.py). No growth points come from the gym (owner decision).
Only correct with one uvicorn worker, which is the project's required run mode (see realtime.py)."""
from __future__ import annotations

import asyncio
import datetime
import itertools
import random
import time
import uuid

QUEUE_LIMIT = 100                 # a stalled browser drops events instead of growing memory
KITCHEN_POINTS = 3
CLASSIC_POINTS = 11               # only the serving side scores, win by two
WIN_POINTS = 5                    # first to 5 wins a game
# Contact depth belongs to the shot, so a reconnect can draw the same flight.
_SERVE = dict(origin=0, lane=0, spin="flat", fast=False, quality="good", style="serve", source="deep", target="deep",
              net=False, receiver_net=False, special=None)
_SPECIALS = {"auto": ("comet", "drive", "top"), "dink": ("frost", "dink", "back"), "lob": ("orbit", "lob", "side")}
_FULL_ENERGY = 6
WORKOUTS = ("stretch", "treadmill", "weights")
ACTIVITIES = ("rest", "court", "watching") + tuple(f"workout:{w}" for w in WORKOUTS)
COOP_LIVES = 3
BOSS_HP = 18
BOSS_RUSH_HP = (10, 12, 14)  # Ember, Pip, Astra
RUSH_SECONDS = 60
TEAM_SYNC = 4  # consecutive Perfect returns, two per partner
CHEER_SECONDS = 3
READY_SECONDS = 1.8
GAME_BREAK_SECONDS = 1.8          # show the game result before the next countdown
KING_READY_SECONDS = 20
TOURNAMENT_READY_SECONDS = 30
PAIR_READY_SECONDS = 30
REMATCH_SECONDS = 60
RECONNECT_SECONDS = 6
TURN_TIMEOUT = 8  # safety limit for a suspended browser, well beyond the local timing window
INVITE_SECONDS = 60               # an unanswered challenge lapses
ACTION_GAP_SECONDS = 0.25         # one hit or miss per person per this long

# Card choices are cosmetic browser records, never inputs to scoring or awards.
CARD_NAMES = {
    "rookie": ("Rookie", "wins", 0),
    "spark": ("First Spark", "wins", 1),
    "rally": ("Rally Rider", "best", 10),
    "sharp": ("Sharpshooter", "perfect", 25),
    "ace": ("Court Ace", "wins", 10),
    "legend": ("Marathon Star", "best", 30),
}
CARD_THEMES = ("Lagoon", "Sunset", "Cosmos")
_CARD_PINS = {
    "cup-beginner", "cup-intermediate", "cup-advanced", "cup-champion", "duo", "live-cup",
    "league-Bronze", "league-Silver", "league-Gold", "league-Diamond",
    "Weekly0", "Weekly1", "Weekly2", "Daily0", "Daily1", "Daily2", "Comet", "Frost", "Orbit",
    "rally", "combo", "perfect", "tour", "drill", "clutch", "boss", "rush", "team",
}

_subs: dict[asyncio.Queue, int] = {}
_people: dict[int, dict] = {}     # user id -> {"id", "pet", "kind", "stage", "activity", "streams"}
_invites: dict[int, tuple[int, float, str]] = {}  # challenger -> (challenged, when, mode)
_match: dict | None = None
_rush_bests: dict[tuple[int, int], int] = {}  # completed runs by pair, for this room only
_coop_best = {"rally": 0, "pair": ""}
_best_rally = {"day": "", "rally": 0, "by": []}
_match_ids = itertools.count(1)
_last_action: dict[int, float] = {}
_last_cheer: dict[int, float] = {}
_deadline: asyncio.TimerHandle | None = None
_away: dict[int, asyncio.TimerHandle] = {}  # last stream closed, still holding a place on court


def _now() -> float:
    return time.monotonic()


def _publish(event: dict, *, recipient: int | None = None, review=None) -> None:
    # Keep the review out of snapshots, shared histories and spectator streams.
    personal = dict(event, review=review.results()) if review else None
    for q, uid in _subs.items():
        if (recipient is None or uid == recipient) and q.qsize() < QUEUE_LIMIT:
            q.put_nowait(personal if review and uid in review.players else event)


def companions():
    return {uid: p["pet"] for uid, p in _people.items()}


def records_changed(uid):
    # Never broadcast account data, including whether someone opted in.
    _publish({"type": "records_changed"}, recipient=uid)


def _public(person: dict) -> dict:
    return {k: person[k] for k in ("id", "pet", "kind", "stage", "activity")}


class DailyBoss:
    """One in-memory board for the office day. Single worker, like the court."""

    def __init__(self):
        self.day = None
        self.runs = {}
        self.scores = {}

    def challenge(self, day: datetime.date) -> dict:
        if day != self.day:
            self.day = day
            self.runs.clear()
            self.scores.clear()
        # Coprime rotations let every boss play every modifier over 12 days.
        n = day.toordinal()
        boss = ("fox", "frog", "owl")[n % 3]
        rule = ("turbo", "curve", "accelerate", "cross")[n % 4]
        rng = random.Random(n)
        lanes = [-1, 1] * 4
        rng.shuffle(lanes)
        targets = [-lane for lane in lanes] if rule == "cross" else [-1, 1] * 4
        if rule != "cross":
            rng.shuffle(targets)
        base = {"fox": 1350, "frog": 1550, "owl": 1750}[boss]
        times = [base - (260 if rule == "turbo" else 60 * i if rule == "accelerate" else 0)
                 for i in range(8)]
        return dict(day=day.isoformat(), boss=boss, rule=rule, lanes=lanes, targets=targets, times=times)

    def board(self, uid, day):
        spec = self.challenge(day)
        leaders, mine = [], None
        previous = None
        ranked = sorted(self.scores, key=lambda user: -self.scores[user][0])
        for place, user in enumerate(ranked, 1):
            score, pet = self.scores[user]
            if score != previous:
                rank = place
                previous = score
            row = dict(rank=rank, pet=pet, score=score, me=user == uid)
            if place <= 5:
                leaders.append(row)
            if user == uid:
                mine = row
        return dict(**spec, leaders=leaders, mine=mine)

    def start(self, uid, day, expected):
        spec = self.challenge(day)
        if uid not in _people or expected != spec["day"]:
            return None
        token = uuid.uuid4().hex
        self.runs[uid] = (token, _now(), _people[uid]["pet"] or "Companion")
        return dict(**spec, token=token)

    def finish(self, uid, day, token, shots):
        spec = self.challenge(day)
        run = self.runs.get(uid)
        if not run or run[0] != token or not isinstance(shots, list) or len(shots) != len(spec["targets"]):
            return None
        # Input timing is measured locally, as in live play. Never accept a
        # client total or medal. Even eight misses must wait for the flights.
        if _now() - run[1] < sum(spec["times"]) / 1000:
            return None
        score = 0
        for shot, target in zip(shots, spec["targets"]):
            if shot is None:
                continue
            if not isinstance(shot, dict):
                return None
            lane, offset = shot.get("lane"), shot.get("offset")
            if type(lane) is not int or lane not in (-1, 0, 1) or type(offset) is not int or not 0 <= offset <= 300:
                return None
            score += 1 + (lane == target) + (offset <= 88)
        del self.runs[uid]
        if uid not in self.scores or score > self.scores[uid][0]:
            self.scores[uid] = (score, run[2])
        return dict(score=score, mine=self.board(uid, day)["mine"])


daily_boss = DailyBoss()


class _KingCourt:
    """One place per account. Only a confirmed pair can take the shared court."""

    def __init__(self):
        self.line: list[int] = []
        self.holder: int | None = None
        self.streak = 0
        self.best = {"pet": "", "wins": 0}
        self.call: str | None = None
        self.ready: set[int] = set()
        self.until = 0.0
        self.timer: asyncio.TimerHandle | None = None

    def state(self):
        return {"line": self.line.copy(), "holder": self.holder, "streak": self.streak,
                "best": self.best.copy(), "call": self.call, "ready": sorted(self.ready),
                "remaining": max(0, round((self.until - _now()) * 1000)) if self.call else 0}

    def cancel(self):
        if self.timer:
            self.timer.cancel()
        self.timer = None
        self.call = None
        self.ready.clear()

    def refresh(self, expired=False):
        if not _match and not self.call and len(self.line) >= 2:
            _pairs.close_vote()
            _invites.clear()  # the pair now has exclusive use of the court
            self.call = uuid.uuid4().hex
            self.until = _now() + KING_READY_SECONDS
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:  # synchronous rules tests advance time explicitly
                pass
            else:
                self.timer = loop.call_later(KING_READY_SECONDS, self.expire, self.call)
        _publish({"type": "king", "king": self.state(), "expired": expired})

    def remove(self, uid):
        if uid == self.holder:
            self.holder = None
            self.streak = 0
        self.line.remove(uid)

    def withdraw(self, uid):
        if uid in self.line:
            if uid in self.line[:2]:
                self.cancel()
            self.remove(uid)
            self.refresh()

    def expire(self, call):
        if call != self.call or not call:
            return
        for uid in self.line[:2]:
            if uid not in self.ready:
                self.remove(uid)
        self.cancel()
        self.refresh(expired=True)

    def action(self, uid, action, call):
        if uid not in _people:
            return "not_here"
        if playing(uid):
            return "in_match"
        if action == "leave":
            self.withdraw(uid)
        elif action == "join":
            if _pairs.blocked(uid):
                return "pairs_busy"
            if _tournament.active or _tournament.entered(uid):
                return "draw_busy"
            if _people[uid]["activity"] not in ("rest", "watching"):
                return "king_busy"
            if uid not in self.line:
                for frm, (to, *_) in list(_invites.items()):
                    if uid in (frm, to):
                        del _invites[frm]
                _pairs.close_vote(uid)
                self.line.append(uid)
                self.refresh()
        elif action == "ready":
            if not self.call or call != self.call or uid not in self.line[:2]:
                return "king_stale"
            if _now() >= self.until:
                self.expire(call)
                return "king_stale"
            if uid in self.ready:
                return None
            self.ready.add(uid)
            if len(self.ready) == 2:
                a, b = self.line[:2]
                del self.line[:2]
                self.cancel()
                _start(a, b, king=True)
            self.refresh()
        else:
            return "kind"
        return None

    def finish(self, winner, reason):
        # A walkover keeps the court but never adds a win to the record.
        if winner != self.holder:
            self.streak = 0
        self.holder = None
        if winner in _away:
            self.streak = 0
            return
        self.holder = winner
        self.line.insert(0, winner)
        if reason == "points":
            self.streak += 1
            if self.streak > self.best["wins"]:
                self.best = {"pet": _people[winner]["pet"], "wins": self.streak}


_king = _KingCourt()


def king_action(user_id: int, action: str, call: str = "") -> str | None:
    return _king.action(user_id, action, call)


class _LiveTournament:
    """One four-player draw for the room. Only a played final awards the cup."""

    def __init__(self):
        self.new_draw()

    def new_draw(self):
        self.seeds: list[int] = []
        self.names: dict[str, str] = {}
        self.games: list[dict] = []
        self.status = "lobby"
        self.draw = uuid.uuid4().hex
        self.withdrawn: set[int] = set()
        self.ready: set[int] = set()
        self.call = None
        self.until = 0.0
        self.timer: asyncio.TimerHandle | None = None

    @property
    def active(self):
        return self.status in ("ready", "playing")

    @property
    def pair(self):
        if not self.active:
            return []
        if len(self.games) == 2:
            return [game["winner"] for game in self.games]
        start = 2 * len(self.games)
        return self.seeds[start:start + 2]

    def entered(self, uid):
        return (self.status == "lobby" or self.active) and uid in self.seeds and uid not in self.withdrawn and all(
            uid != game["loser"] for game in self.games)

    def state(self):
        return dict(draw=self.draw, status=self.status, seeds=self.seeds.copy(), names=self.names.copy(),
                    games=[game.copy() for game in self.games], pair=self.pair, ready=sorted(self.ready),
                    withdrawn=sorted(self.withdrawn), call=self.call,
                    remaining=max(0, round((self.until - _now()) * 1000)) if self.call else 0)

    def publish(self):
        _publish({"type": "tournament", "tournament": self.state()})

    def cancel_timer(self):
        if self.timer:
            self.timer.cancel()
        self.timer = self.call = None
        self.ready.clear()

    def summon(self):
        self.status = "ready"
        self.call = uuid.uuid4().hex
        self.until = _now() + TOURNAMENT_READY_SECONDS
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:  # rules tests advance the clock explicitly
            return
        self.timer = loop.call_later(TOURNAMENT_READY_SECONDS, self.expire, self.call)

    def expire(self, call):
        if call and call == self.call:
            self.finish(next(iter(self.ready), None), "timeout")

    def finish(self, winner, reason, score=None):
        a, b = self.pair
        self.cancel_timer()
        if winner is None or (len(self.games) == 2 and reason != "points"):
            self.status = "cancelled"
        else:
            self.games.append(dict(a=a, b=b, winner=winner, loser=b if winner == a else a,
                                   left=score[str(a)] if score else None, right=score[str(b)] if score else None,
                                   reason=reason))
            if len(self.games) == 3:
                self.status = "finished"
            else:
                self.summon()
        self.publish()

    def leave(self, uid, *, disconnected=False):
        if not self.entered(uid):
            return
        if self.status == "lobby":
            self.seeds.remove(uid)
            self.names.pop(str(uid))
        else:
            # An absent waiting player may rejoin until their ready clock expires.
            self.ready.discard(uid)
            if not disconnected:
                self.withdrawn.add(uid)
            if self.call and uid in self.pair and self.ready and not disconnected:
                self.finish(next(iter(self.ready)), "withdrawn")
                return
        self.publish()

    def action(self, uid, action, draw, call):
        if uid not in _people:
            return "not_here"
        if _pairs.blocked(uid) and action != "leave":
            return "pairs_busy"
        if draw != self.draw:
            return "draw_stale"
        if playing(uid):
            return "in_match"
        if action == "leave":
            self.leave(uid)
            return None
        if _people[uid]["activity"] not in ("rest", "watching") or uid in _king.line or _king.call:
            return "king_busy"
        if action == "join":
            if self.entered(uid):
                return None
            if self.active or _match:
                return "court_busy"
            if self.status != "lobby":
                self.new_draw()
            _pairs.close_vote(uid)
            self.seeds.append(uid)
            self.names[str(uid)] = _people[uid]["pet"] or "Companion"
            for frm, (to, *_) in list(_invites.items()):
                if uid in (frm, to):
                    del _invites[frm]
            if len(self.seeds) == 4:
                _pairs.close_vote()
                _invites.clear()
                self.summon()
        elif action == "ready":
            if not call or call != self.call or uid not in self.pair or uid in self.withdrawn:
                return "draw_stale"
            if _now() >= self.until:
                self.expire(call)
                return "draw_stale"
            if self.withdrawn.intersection(self.pair):
                self.finish(uid, "withdrawn")
                return None
            self.ready.add(uid)
            if len(self.ready) == 2:
                self.cancel_timer()
                self.status = "playing"
                _start(*self.pair, tournament=len(self.games) + 1)
        else:
            return "kind"
        self.publish()
        return None


_tournament = _LiveTournament()


def tournament_action(user_id: int, action: str, draw: str, call: str = "") -> str | None:
    return _tournament.action(user_id, action, draw, call)


class _LiveDoubles:
    """Choose a team, then confirm the exact lineup before the serve."""

    def __init__(self):
        self.rematch = None
        self.refill = None
        self.teams = [[], []]
        self.mode = "singles"
        self.ready = set()
        self.call = None
        self.until = 0.0
        self.timer = None

    def entered(self, uid):
        return any(uid in team for team in self.teams)

    def blocked(self, uid):
        return bool(self.call) or self.entered(uid)

    def offer(self, match):
        # Pick one of the two other partitions once, before anyone votes.
        (a, b), (c, d) = match["teams"]
        if random.choice((True, False)):
            c, d = d, c
        call = uuid.uuid4().hex
        self.rematch = dict(call=call, keep=match["teams"], shuffle=((a, c), (b, d)),
                            classic=match.get("classic", False), showdown="series" in match, round_robin="rotation" in match,
                            votes={}, until=_now() + REMATCH_SECONDS)
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:  # synchronous tests advance the clock
            pass
        else:
            self.timer = loop.call_later(REMATCH_SECONDS, self.expire_vote, call)
        self.publish()

    def expire_vote(self, call):
        if self.rematch and self.rematch["call"] == call:
            self.close_vote()

    def eligible(self, uid):
        return self.rematch and any(uid in team for team in self.rematch["keep"])

    def close_vote(self, uid=None):
        # A proposal never blocks other court activities or a normal signup.
        if self.refill and uid is not None and uid == self.refill["fourth"]:
            self.refill["joined"].discard(uid)
            self.refill["fourth"] = None
            self.publish()
        elif self.refill and (uid is None or uid in self.refill["original"]):
            self.refill = None
            self.cancel()
            self.publish()
        if self.rematch and (uid is None or self.eligible(uid)):
            old, self.rematch = self.rematch, None
            self.cancel()
            if uid is not None and _now() < old["until"]:
                self.propose(old["keep"], uid, old)
            self.publish(departed=uid)

    def propose(self, teams, departed, flags):
        """Preserve three positions without signing anyone up or carrying votes over."""
        original = tuple(None if uid == departed else uid for team in teams for uid in team)
        if any(self.teams) or original.count(None) != 1 or any(
                uid not in _people or uid in _away for uid in original if uid is not None):
            return
        call = uuid.uuid4().hex
        self.refill = dict(call=call, original=original, fourth=None, joined=set(),
                           until=_now() + REMATCH_SECONDS, classic=flags.get("classic", False),
                           showdown=flags["showdown"], round_robin=flags["round_robin"])
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:  # Synchronous rules tests advance time explicitly.
            return
        self.timer = loop.call_later(REMATCH_SECONDS, self.expire_refill, call)

    def expire_refill(self, call):
        if self.refill and self.refill["call"] == call:
            self.close_vote()

    def refill_action(self, uid, action, call):
        offer = self.refill
        if not offer or not call or call != offer["call"]:
            return "pairs_stale"
        if _now() >= offer["until"]:
            self.expire_refill(call)
            return "pairs_stale"
        joined = offer["joined"]
        if action == "unjoin":
            if uid not in joined:
                return "pairs_stale"
            joined.remove(uid)
            if uid == offer["fourth"]:
                offer["fourth"] = None
            if not joined or joined == {offer["fourth"]}:
                self.close_vote()
                return None
        else:
            if uid not in offer["original"]:
                if not joined or offer["fourth"] not in (None, uid):
                    return "pairs_stale"
                offer["fourth"] = uid
            joined.add(uid)
        if len(joined) == 4:
            slots = [uid if uid is not None else offer["fourth"] for uid in offer["original"]]
            self.refill = None
            self.cancel()
            self.mode = _doubles_mode(offer["showdown"], offer["round_robin"], offer["classic"])
            self.teams = [slots[:2], slots[2:]]
            self.confirm_lineup()
        self.publish()
        return None

    def confirm_lineup(self):
        _invites.clear()
        self.call = uuid.uuid4().hex
        self.until = _now() + PAIR_READY_SECONDS
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:  # Synchronous rules tests drive expiry.
            return
        self.timer = loop.call_later(PAIR_READY_SECONDS, self.expire, self.call)

    def vote(self, uid, action, call):
        ballot = self.rematch
        if not self.eligible(uid) or call != ballot["call"]:
            return "pairs_stale"
        if _now() >= ballot["until"]:
            self.close_vote()
            return "pairs_stale"
        if action == "pass":
            self.close_vote(uid)
            return None
        votes = ballot["votes"]
        if action == "undo":
            votes.pop(uid, None)
        else:
            votes[uid] = action
        preferences = set(votes.values()) - {"either"}
        if len(votes) == 4 and len(preferences) <= 1:
            # Flexible votes accept both previews. Keep partners if nobody has a preference.
            teams = ballot[next(iter(preferences), "keep")]
            _invites.clear()
            mode = _doubles_mode(ballot["showdown"], ballot["round_robin"], ballot["classic"])
            _start(teams[0][0], teams[1][0], teams=teams, mode=mode)
        else:
            self.publish()
        return None

    def state(self):
        rematch = None
        if self.rematch:
            rematch = dict(self.rematch, votes={str(uid): choice for uid, choice in self.rematch["votes"].items()})
            rematch["remaining"] = max(0, round((rematch.pop("until") - _now()) * 1000))
        refill = None
        if self.refill:
            refill = dict(self.refill, joined=sorted(self.refill["joined"]))
            refill["remaining"] = max(0, round((refill.pop("until") - _now()) * 1000))
        return dict(rematch=rematch, refill=refill, teams=[team.copy() for team in self.teams], ready=sorted(self.ready),
                    classic=self.mode == "classic", showdown=self.mode == "showdown", round_robin=self.mode == "round_robin",
                    call=self.call, remaining=max(0, round((self.until - _now()) * 1000)) if self.call else 0)

    def publish(self, *, departed=None):
        _publish({"type": "pairs", "pairs": self.state(), "departed": departed})

    def cancel(self):
        if self.timer:
            self.timer.cancel()
        self.timer = self.call = None
        self.ready.clear()
        if not any(self.teams):
            self.mode = "singles"

    def expire(self, call):
        if call and call == self.call:
            self.teams = [[uid for uid in team if uid in self.ready] for team in self.teams]
            self.cancel()
            self.publish()

    def withdraw(self, uid):
        self.close_vote(uid)
        for team in self.teams:
            if uid in team:
                team.remove(uid)
                self.cancel()
                self.publish()
                return

    def action(self, uid, action, side, call, mode, partner):
        if uid not in _people:
            return "not_here"
        if playing(uid):
            return "in_match"
        if action == "leave":
            if self.entered(uid):
                self.withdraw(uid)
            return None
        if _match:
            return "court_busy"
        if _tournament.active or _tournament.entered(uid):
            return "draw_busy"
        if _people[uid]["activity"] not in ("rest", "watching") or uid in _king.line or _king.call:
            return "king_busy"
        if action in ("refill", "unjoin"):
            return self.refill_action(uid, action, call)
        if action in ("keep", "shuffle", "either", "undo", "pass"):
            return self.vote(uid, action, call)
        # The first seat sets the format. A stale screen cannot sign up
        # for a different commitment, even if the requested seat is free.
        if mode is None:
            return "kind"
        if any(self.teams) and mode != self.mode:
            return "pairs_stale"
        if action == "ready":
            if not call or call != self.call or not self.entered(uid):
                return "pairs_stale"
            if _now() >= self.until:
                self.expire(call)
                return "pairs_stale"
            self.ready.add(uid)
            if len(self.ready) == 4:
                teams = tuple(tuple(team) for team in self.teams)
                self.teams = [[], []]
                self.cancel()
                _start(teams[0][0], teams[1][0], teams=teams, mode=mode)
        elif action in ("join", "team_up", "join_partner"):
            if type(side) is not int or side not in (0, 1):
                return "kind"
            if action in ("team_up", "join_partner"):
                # Never move another player, replace a partner or cancel a live vote.
                if type(partner) is not int or partner == uid or partner not in _people:
                    return "not_here"
                expected = [partner] if action == "join_partner" else []
                if self.entered(uid) or self.rematch or self.teams[side] != expected:
                    return "pairs_stale"
                if self.entered(partner) and partner not in self.teams[side]:
                    return "pairs_stale"
                if (_people[partner]["activity"] not in ("rest", "watching") or
                        partner in _king.line or _tournament.entered(partner)):
                    return "pairs_busy"
            if uid in self.teams[side]:
                return None
            if len(self.teams[side]) == 2:
                return "pairs_stale"
            if uid in self.teams[1 - side]:
                self.teams[1 - side].remove(uid)
            self.close_vote()
            self.mode = mode
            self.teams[side].append(uid)
            for frm, (to, *_) in list(_invites.items()):
                if uid in (frm, to):
                    del _invites[frm]
            if all(len(team) == 2 for team in self.teams):
                self.confirm_lineup()
        else:
            return "kind"
        self.publish()
        if action == "team_up" and not self.entered(partner):
            _publish({"type": "partner", "from": uid, "side": side}, recipient=partner)
        return None


_pairs = _LiveDoubles()


def _doubles_mode(showdown, round_robin, classic=False):
    flags = (showdown, round_robin, classic)
    if not all(type(flag) is bool for flag in flags) or sum(flags) > 1:
        return None
    if classic:
        return "classic"
    return "round_robin" if round_robin else "showdown" if showdown else "singles"


def pairs_action(user_id: int, action: str, side: int | None = None, call: str = "",
                 showdown: bool = False, round_robin: bool = False, partner: int | None = None,
                 classic: bool = False) -> str | None:
    return _pairs.action(user_id, action, side, call, _doubles_mode(showdown, round_robin, classic), partner)


def _side(uid):
    """Score and winner keys are the first player on each team."""
    if "teams" in _match:
        return _match["a"] if uid in _match["teams"][0] else _match["b"]
    return uid


def _opponent(uid):
    return _match["b"] if _side(uid) == _match["a"] else _match["a"]


class _RallyReview:
    """Only resolved turns count. Keep full game totals but bound long Classic games."""

    def __init__(self, players):
        self.players = players
        self.games = []
        self.recent = []
        self.total = self.active_ms = 0

    def turn(self, m, uid, fault=None, aim=0):
        game = len(m.get("series", m.get("rotation", ())))
        if game == len(self.games):
            teams = m.get("teams") or ((m["a"],), (m["b"],))
            self.games.append(dict(teams=teams, players={
                p: dict(turns=0, made=0, gap=0, openings=0, missed_openings=0) for p in self.players}))
            self.wait = dict.fromkeys(self.players, 0)
        current = self.games[game]
        side = int(uid in current["teams"][1])
        for p in current["teams"][side]:
            row = current["players"][p]
            self.wait[p] = 0 if p == uid else self.wait[p] + 1
            row["gap"] = max(row["gap"], self.wait[p])
        own = current["players"][uid]
        own["turns"] += 1
        own["made"] += int(not fault)
        if not m["rally"]:
            own["openings"] += 1
            own["missed_openings"] += int(bool(fault))
        # Exclude countdowns, intermissions and reconnect pauses.
        self.active_ms += round(1000 * max(0, min(TURN_TIMEOUT, _now() - m["launch_at"])))
        if not fault:
            return
        self.total += 1
        self.recent.append(dict(number=self.total, game=game, server=m["server"], receiver=uid,
                                score=[m["score"][m["a"]], m["score"][m["b"]]],
                                change=m["last"]["change"] if m.get("classic") else None,
                                fault=fault, aim=aim, returns=m["rally"], origin=m["origin"], lane=m["lane"],
                                style=m["style"], target=m["target"], source=m["source"], cord=m.get("cord", False),
                                drop=m.get("drop", False), serve_aim=m.get("serve_aim")))
        if len(self.recent) > 32:
            self.recent.pop(0)

    def results(self):
        return dict(games=self.games, recent=self.recent, total=self.total, active_ms=self.active_ms)


class _MatchAwards:
    """Keep only counters during play. Publish tied leaders once, at the finish."""

    def __init__(self, players):
        self.run = dict.fromkeys(players, 0)
        self.longest = self.run.copy()
        self.defenses = self.run.copy()

    def contact(self, uid, perfect, pressure):
        self.defenses[uid] += int(pressure)
        self.run[uid] = self.run[uid] + 1 if perfect else 0
        self.longest[uid] = max(self.longest[uid], self.run[uid])

    def reset_runs(self, keep=()):
        # A won point preserves both partners' streaks until the game ends.
        for uid in self.run:
            if uid not in keep:
                self.run[uid] = 0

    def results(self, stats, perfect):
        impact = {uid: sum(shots.values()) + perfect[uid] + self.defenses[uid]
                  for uid, shots in stats.items()}
        awards = {}
        for key, counts in (("mvp", impact), ("perfect", perfect),
                            ("defender", self.defenses), ("combo", self.longest)):
            best = max(counts.values())
            if best >= (2 if key == "combo" else 1):
                awards[key] = dict(value=best, players=[uid for uid, n in counts.items() if n == best])
        return awards


def _standings():
    """Rank completed games only. Equal wins and point difference share a place."""
    rows = {uid: dict(id=uid, wins=0, diff=0) for uid in _match["stats"]}
    for teams, scores in _match["rotation"]:
        for side, team in enumerate(teams):
            margin = scores[side] - scores[1 - side]
            for uid in team:
                rows[uid]["wins"] += int(margin > 0)
                rows[uid]["diff"] += margin

    def key(row):
        return row["wins"], row["diff"]

    ordered = sorted(rows.values(), key=key, reverse=True)
    for i, row in enumerate(ordered):
        row["rank"] = ordered[i-1]["rank"] if i and key(row) == key(ordered[i-1]) else i + 1
    return ordered


def _start_partnerships():
    # A fixed pair keeps its totals through a series. Round Robin starts a
    # separate line for each lineup, including after a reconnect.
    _match["partnerships"].append(dict(best=0, covers=[0, 0], drives=[0, 0]))


def _rotate_teams(scorer):
    games = _match["rotation"]
    teams = _match["teams"]
    games.append((teams, tuple(_match["score"][team[0]] for team in teams)))
    if len(games) == 3:
        leaders = [row["id"] for row in _standings() if row["rank"] == 1]
        _end(winner=leaders[0] if len(leaders) == 1 else None, reason="points")
        return

    # AB vs CD, AC vs DB, CB vs AD. Three different opening servers.
    (a, b), (c, d) = games[0][0]
    teams = ((a, c), (d, b)) if len(games) == 1 else ((c, b), (a, d))
    sides = tuple(team[0] for team in teams)
    _match.update(teams=teams, a=sides[0], b=sides[1], score=dict.fromkeys(sides, 0),
                  deficit=dict.fromkeys(sides, 0), energy=dict.fromkeys(_match["stats"], 0),
                  chemistry={uid: dict(links=(), drives=0) for uid in sides})
    _start_partnerships()
    _doubles_serve(d if len(games) == 1 else c)
    _arm_shot(READY_SECONDS + GAME_BREAK_SECONDS)
    _publish({"type": "point", "match": match_state(), "to": scorer})


def _live_serve():
    """Reset movement at each point. Singles serves cross from the score side."""
    _match.update(tempo=0, running=False, soft_reset=False, serve_aim=None, drop=False, cord=False)
    if "teams" in _match:
        _match.update(signal=None, guard=None)
    if "teams" not in _match:
        side = 1 if _match["score"][_match["server"]] % 2 == 0 else -1
        _match.update(origin=side, lane=-side)


def _cover_locked():
    # After the current player returns, the next ball is owed to the other partner.
    uid = _match["turn"]
    return _match["recent_receivers"][_side(uid)][-1:] == (uid,)


def plan(user_id: int, match_id: int, shot: int, option: str) -> str | None:
    """One optional call per role per flight. Never consume a hit or restart the clock."""
    m = _match
    if not m or m["id"] != match_id or m["shot"] != shot or "tempo" not in m:
        return "stale"
    if _away:
        return "paused"
    if not playing(user_id):
        return "not_your_turn"
    if option in ("wide", "body", "tee"):
        if user_id != m["server"] or m["rally"] or m["style"] != "serve":
            return "not_your_turn"
        # Leave time for delivery before launch. All three targets stay diagonal.
        if m["serve_aim"] or _now() >= m["launch_at"] - .25:
            return "stale"
        m["serve_aim"] = option
        m["lane"] *= {"wide": 1.1, "body": .72, "tee": .34}[option]
    elif option in ("middle", "line", "switch"):
        if "teams" not in m or user_id == m["turn"] or _side(user_id) != _side(m["turn"]):
            return "not_your_turn"
        if m["signal"] or _cover_locked():
            return "stale"
        m["signal"] = option
    else:
        return "tactic"
    _publish(dict(type="plan", match=match_id, shot=shot, option=option, lane=m["lane"]))
    return None


def _formation(index):
    """Left to right from each pair's perspective. Keep team and history keys stable."""
    team = _match["teams"][index]
    if _match.get("classic") and _match["score"][team[0]] % 2:
        return team[::-1]
    return team


def _exposed_lanes():
    # Lanes are relative to the next hitter. In singles the other player hit
    # from 'origin' facing the opposite way, so that same sign is open now.
    if not _match["rally"]:
        return ()
    if "teams" not in _match:
        if _match["style"] in ("lob", "dink") or _match["soft_reset"]:
            return ()
        origin = _match["origin"]
        # A serve down the T leaves the returner close to the center.
        return ((1 if origin > 0 else -1),) if abs(origin) >= .5 else ()
    defenders = _formation(int(_side(_match["turn"]) == _match["a"]))
    # A poach leaves the caller's original sideline exposed to a fast drive.
    poach = _match["guard"] == "middle"
    return tuple(lane for lane in (-1, 1)
                 if _doubles_receiver(_match["turn"], lane) != defenders[int(lane < 0)]
                 or (poach and defenders[int(lane < 0)] != _match["hitter"]))


def _live_exchange(lane, style, quality, target):
    # Count pace separately from rally length so a soft shot buys recovery
    # time without changing awards, energy or the scoreboard.
    reset = style == "normal" and quality == "perfect" and _stretched()
    tempo = _match["tempo"]
    relief = 5 if style == "dink" else 3 if style == "lob" or reset else 0
    tempo = max(0, tempo - relief) if relief else min(16, tempo + 1)
    quick = style in ("drive", "smash") or (style == "normal" and (target == "volley" or tempo >= 8))
    running = quick and not reset and target != "high" and lane in _exposed_lanes()
    _match.update(tempo=tempo, running=running, soft_reset=reset)


def _doubles_serve(serving):
    _live_serve()
    # Start each game with fresh coverage, including after a partner rotation.
    if "recent_receivers" not in _match or ("classic" not in _match and not any(_match["score"].values())):
        _match["recent_receivers"] = {team[0]: () for team in _match["teams"]}
    for meter in _match["chemistry"].values():
        # A completed pair banks its drive. A half-finished link ends with the rally.
        if len(meter["links"]) < 2:
            meter["links"] = ()
    # Quick games alternate slots. Classic keeps the same person serving
    # after a point and locates their new half by team score parity.
    team = int(_side(serving) == _match["b"])
    slot = _formation(team).index(serving) if _match.get("classic") else sum(_match["score"].values()) % 2
    server = _formation(team)[slot]
    receiver = _formation(1 - team)[slot]
    _match.update(_SERVE, rally=0, server=server, hitter=server, turn=receiver,
                  origin=2 * slot - 1, lane=1 - 2 * slot, forward=dict.fromkeys(_match["stats"], False))


def _record_receiver(uid):
    # Only completed turns count. Reconnects and stale inputs cannot advance coverage.
    recent = _match["recent_receivers"]
    side = _side(uid)
    recent[side] = recent[side][-1:] + (uid,)


def _doubles_receiver(uid, lane):
    opposing = _formation(int(_side(uid) == _match["a"]))
    recent = _match["recent_receivers"][_opponent(uid)]
    if len(recent) == 2 and recent[0] == recent[1]:
        # Keep the shot's actual lane and spin. The partner covers this return.
        return opposing[1 - opposing.index(recent[0])]
    # Normally wide shots target their lane and middle shots switch defenders.
    if lane:
        slot = 0 if lane > 0 else 1
        return opposing[1 - slot if _match["guard"] == "switch" else slot]
    if _match["guard"] == "line":
        return _match["hitter"]
    return opposing[1 - opposing.index(_match["hitter"])]


def _at_net(uid):
    """A partner call sets depth for one opposing return, never the player's saved stance."""
    if _match["guard"] in ("middle", "line") and uid != _match["hitter"] and _side(uid) == _side(_match["hitter"]):
        return _match["guard"] == "middle"
    return _match["forward"][uid]


def _sync_drive(uid, quality, style, special):
    """Only an accepted return can charge or spend this team's meter."""
    meter = _match["chemistry"][_side(uid)]
    links = meter["links"]
    if len(links) == 2:
        if special or style not in ("normal", "drive") or quality in ("weak", "save"):
            return False
        meter["links"] = ()
        meter["drives"] += 1
        return True
    if quality != "perfect":
        meter["links"] = ()
    elif uid not in links:
        meter["links"] = links + (uid,)
    return False


def snapshot() -> dict:
    return {"type": "snapshot", "people": [_public(p) for p in _people.values()], "match": match_state(),
            "king": _king.state(), "pairs": _pairs.state(),
            "tournament": _tournament.state(),
            "best": dict(_best_rally), "coop_best": dict(_coop_best)}


def match_state() -> dict | None:
    if not _match:
        return None
    state = dict(_match, score={str(k): v for k, v in _match["score"].items()})
    state.pop("awards", None)
    state.pop("review", None)
    state.pop("tactics", None)
    if "tempo" in state:
        state["exposed"] = _exposed_lanes()
    if "teams" in state:
        if state.get("classic"):
            state["formation"] = [_formation(0), _formation(1)]
        state.pop("recent_receivers")
        state.pop("partnerships")
        state["cover_locked"] = _cover_locked()
        # The next hitter can animate immediately using the same decision as the room.
        state["receivers"] = [_doubles_receiver(state["turn"], lane) for lane in (-1, 0, 1)]
        state["chemistry"] = {str(side): dict(meter) for side, meter in _match["chemistry"].items()}
        state["misses"] = {str(uid): val for uid, val in _match["misses"].items()}
        state["forward"] = {str(uid): _at_net(uid) for uid in _match["forward"]}
    if "rotation" in state:
        state["rotation"] = dict(games=[dict(teams=t, scores=s) for t, s in _match["rotation"]],
                                 standings=_standings())
    if "series" in state:
        state["series"] = [{str(uid): score for uid, score in game.items()} for game in _match["series"]]
    state["deficit"] = {str(uid): n for uid, n in _match["deficit"].items()}
    state["energy"] = {str(uid): n for uid, n in _match["energy"].items()}
    state["perfect"] = {str(uid): n for uid, n in _match["perfect"].items()}
    state["away"] = list(_away)
    state["stats"] = {str(uid): dict(counts) for uid, counts in _match["stats"].items()}
    now = _now()
    state["elapsed"] = round((now - state.pop("launch_at")) * 1000)
    if "boss" in state:
        boss = state["boss"]
        state["boss"] = dict(boss, damage=dict(boss["damage"]), forward=dict(boss["forward"]))
    if "rush" in state:
        wait = max(0, state.pop("rush_start", now) - now)
        remaining = state.pop("rush_end") - now - wait if not _away else state.pop("rush_left")
        rush = state["rush"]
        state["rush"] = dict(rush, wait=round(wait * 1000), remaining=max(0, round(remaining * 1000)),
                             **_rush_reward(rush))
    return state


def _cancel_deadline():
    global _deadline
    if _deadline:
        _deadline.cancel()
        _deadline = None


def _arm_shot(delay: float = 0):
    """A negative elapsed time in the snapshot means the serve is still pending."""
    global _deadline
    _cancel_deadline()
    _match["shot"] += 1
    _match["launch_at"] = _now() + delay
    if "rush_left" in _match:  # first serve or reconnect countdown is free
        _match["rush_start"] = _match["launch_at"]
        _match["rush_end"] = _match["launch_at"] + _match.pop("rush_left")
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:  # synchronous rules tests advance the match explicitly
        return
    timeout = delay + TURN_TIMEOUT
    if "boss" in _match and _match["turn"] is None:
        _deadline = loop.call_later(delay + _match["boss"]["return_ms"] / 1000,
                                    _boss_reply, _match["id"], _match["shot"])
    elif "rush" in _match and _match["rush_end"] - _now() <= timeout:
        _deadline = loop.call_later(_match["rush_end"] - _now(), _finish_rush, _match["id"], _match["shot"])
    else:
        _deadline = loop.call_later(timeout, _expire_shot, _match["id"], _match["shot"])


def _finish_rush(match_id, shot):
    if _match and "rush" in _match and not _away and _match["id"] == match_id and _match["shot"] == shot:
        _end(winner=None, reason="time")


def _expire_shot(match_id, shot):
    if _match and not _away and _match["id"] == match_id and _match["shot"] == shot:
        if _match["turn"] is not None:
            miss(_match["turn"], match_id, _match["rally"], shot=shot)


def join(user_id: int, info: dict) -> asyncio.Queue:
    """Open a gym stream for `user_id`. `info` is {"pet", "kind", "stage"} (shown by companion, never by name)."""
    q: asyncio.Queue = asyncio.Queue()
    person = _people.get(user_id)
    if person:
        person["streams"] += 1
        if user_id in _away:
            _away.pop(user_id).cancel()
            if not _away:
                # Reissue the interrupted flight. Prior requests have an obsolete shot number.
                _arm_shot(READY_SECONDS)
            _publish({"type": "connection", "match": match_state()})
    else:
        _people[user_id] = {"id": user_id, "pet": info.get("pet") or "", "kind": info.get("kind") or "plant",
                            "stage": int(info.get("stage") or 1), "activity": "rest", "streams": 1}
        _publish({"type": "enter", "person": _public(_people[user_id])})
    # The new stream receives its own snapshot before any updates.
    _subs[q] = user_id
    return q


def _disconnect_timeout(user_id: int, match_id: int) -> None:
    if _match and _match["id"] == match_id and user_id in _away:
        other = _opponent(user_id)
        _end(winner=other, reason="left", departed=user_id)


def leave(user_id: int, q: asyncio.Queue, *, reconnect: bool = False) -> None:
    if q not in _subs:
        return
    del _subs[q]
    person = _people.get(user_id)
    if not person:
        return
    person["streams"] -= 1
    if person["streams"] > 0:
        return
    if playing(user_id):
        if reconnect:
            _cancel_deadline()
            if not _match["coop"]:
                _match["awards"].reset_runs()
            if not _away and "rush" in _match:
                left = _match.pop("rush_end") - max(_now(), _match.pop("rush_start"))
                _match["rush_left"] = max(0, left)
            _away[user_id] = asyncio.get_running_loop().call_later(
                RECONNECT_SECONDS, _disconnect_timeout, user_id, _match["id"])
            _publish({"type": "connection", "match": match_state()})
            return
        _end(winner=_opponent(user_id), reason="left", departed=user_id)
    _depart(user_id)


def _depart(user_id: int) -> None:
    global _tournament
    _people.pop(user_id, None)
    _pairs.withdraw(user_id)
    _tournament.leave(user_id, disconnected=True)
    if not _people:
        _tournament.cancel_timer()
        _tournament = _LiveTournament()
        _king.best = {"pet": "", "wins": 0}
        _coop_best.update(rally=0, pair="")
        _rush_bests.clear()
    _king.withdraw(user_id)
    _last_cheer.pop(user_id, None)
    _last_action.pop(user_id, None)
    _invites.pop(user_id, None)
    for frm, (to, *_) in list(_invites.items()):
        if to == user_id:
            _invites.pop(frm, None)
    _publish({"type": "exit", "id": user_id})


def playing(user_id: int) -> bool:
    return _match is not None and user_id in _match["stats"]


def here(user_id: int) -> bool:
    return user_id in _people


def set_activity(user_id: int, activity: str, match_id: int | None = None) -> str | None:
    if user_id not in _people:
        return "not_here"
    if activity not in ACTIVITIES:
        return "activity"
    if playing(user_id) and activity != "court":
        return "in_match"
    if activity == "watching" and (not _match or match_id != _match["id"]):
        return "no_match"
    if activity not in ("rest", "watching"):
        _king.withdraw(user_id)
        if not playing(user_id):
            _pairs.withdraw(user_id)
            _tournament.leave(user_id)
    if _people[user_id]["activity"] == activity:
        return None
    _people[user_id]["activity"] = activity
    _publish({"type": "activity", "id": user_id, "activity": activity})
    return None


def cheer(user_id: int, match_id: int) -> str | None:
    if not _match or match_id != _match["id"]:
        return "no_match"
    if _people.get(user_id, {}).get("activity") != "watching":
        return "not_watching"
    now = _now()
    if now - _last_cheer.get(user_id, -1e9) < CHEER_SECONDS:
        return "too_fast"
    _last_cheer[user_id] = now
    _match["cheers"] += 1
    _publish({"type": "cheer", "match": match_id, "by": user_id, "cheers": _match["cheers"]})
    return None


def _mode(coop, rush, boss, boss_rush, showdown, clutch, kitchen, classic=False):
    if not all(type(flag) is bool for flag in (coop, rush, boss, boss_rush, showdown, clutch, kitchen, classic)):
        return None
    if sum((rush, boss, boss_rush)) > int(coop) or sum((coop, showdown, clutch, kitchen, classic)) > 1:
        return None
    if classic:
        return "classic"
    if kitchen:
        return "kitchen"
    if clutch:
        return "clutch"
    if showdown:
        return "showdown"
    if boss_rush:
        return "boss_rush"
    return "boss" if boss else "rush" if rush else "rally" if coop else "singles"


def _player_card(data) -> dict | None:
    """Only forward known design choices and an optional set of three bounded counts."""
    if not isinstance(data, dict):
        return None
    name, theme, pin = data.get("name"), data.get("theme"), data.get("pin")
    if not isinstance(name, str) or name not in CARD_NAMES or theme not in CARD_THEMES:
        return None
    card = {"name": name, "theme": theme}
    if isinstance(pin, str) and pin in _CARD_PINS:
        card["pin"] = pin
    medals = data.get("medals")
    if (isinstance(medals, list) and 1 <= len(medals) <= 2
            and all(key in ("mvp", "perfect", "defender", "combo") for key in medals)
            and len(set(medals)) == len(medals)):
        card["medals"] = medals.copy()
    stats = data.get("stats")
    keys = ("wins", "best", "perfect")
    if isinstance(stats, dict) and all(type(stats.get(k)) is int and 0 <= stats[k] <= 999999 for k in keys):
        card["stats"] = {k: stats[k] for k in keys}
    return card


def challenge(from_id: int, to_id: int, *, coop: bool = False, rush: bool = False,
              boss: bool = False, boss_rush: bool = False, showdown: bool = False,
              clutch: bool = False, kitchen: bool = False, classic: bool = False, card=None) -> str | None:
    mode = _mode(coop, rush, boss, boss_rush, showdown, clutch, kitchen, classic)
    if not mode:
        return "kind"
    if from_id not in _people or to_id not in _people:
        return "not_here"
    if from_id == to_id:
        return "self"
    if _match:
        return "court_busy"
    if _pairs.blocked(from_id) or _pairs.entered(to_id):
        return "pairs_busy"
    if _tournament.active or _tournament.entered(from_id) or _tournament.entered(to_id):
        return "draw_busy"
    if _king.call or from_id in _king.line or to_id in _king.line:
        return "king_busy"
    _pairs.close_vote(from_id)
    _invites[from_id] = (to_id, _now(), mode)
    event = {"type": "challenge", "from": from_id, "to": to_id, "coop": coop}
    if mode not in ("rally", "singles"):
        event[mode] = True
    if clean := _player_card(card):
        event["card"] = clean
    _publish(event, recipient=to_id)
    return None


def accept(user_id: int, from_id: int, *, coop: bool = False, rush: bool = False,
           boss: bool = False, boss_rush: bool = False, showdown: bool = False,
           clutch: bool = False, kitchen: bool = False, classic: bool = False) -> str | None:
    invite = _invites.get(from_id)
    if invite and _now() - invite[1] > INVITE_SECONDS:
        _invites.pop(from_id, None)                       # lapsed
        return "no_invite"
    # Accept only the mode displayed in the invitation.
    mode = _mode(coop, rush, boss, boss_rush, showdown, clutch, kitchen, classic)
    if not invite or invite[0] != user_id or invite[2] != mode:
        return "no_invite"
    if from_id not in _people or user_id not in _people:
        return "not_here"
    if _match:
        return "court_busy"
    if _pairs.blocked(from_id) or _pairs.entered(user_id):
        return "pairs_busy"
    if _tournament.active or _tournament.entered(from_id) or _tournament.entered(user_id):
        return "draw_busy"
    if _king.call or user_id in _king.line or from_id in _king.line:
        return "king_busy"
    _start(from_id, user_id, mode=invite[2])
    return None


def _start(from_id: int, user_id: int, *, king: bool = False, mode: str = "singles",
           tournament: int = 0, teams: tuple[tuple[int, ...], ...] = ()) -> None:
    global _match
    _pairs.close_vote()
    _invites.pop(from_id, None)
    _invites.pop(user_id, None)  # simultaneous rematch invitations
    players = teams[0] + teams[1] if teams else (from_id, user_id)
    coop = mode not in ("singles", "showdown", "clutch", "kitchen", "round_robin", "classic")
    start = WIN_POINTS - 1 if mode == "clutch" else 0
    _match = {"id": next(_match_ids), "king": king, "coop": coop, "a": from_id, "b": user_id,
              "score": {from_id: start, user_id: start},
              "turn": user_id, "rally": 0, "server": from_id, **_SERVE,
              "deficit": {from_id: 0, user_id: 0},
              "perfect": dict.fromkeys(players, 0), "energy": dict.fromkeys(players, 0),
              "stats": {uid: dict(normal=0, drive=0, smash=0, dink=0, lob=0) for uid in players},
              "shot": 0, "longest": 0, "cheers": 0}
    if not coop:
        _match["awards"] = _MatchAwards(players)
        _match["review"] = _RallyReview(players)
    if mode == "classic":
        _match["classic"] = True
        if teams:
            _match["service"] = 2  # Opening side gets only one server, starting on the right.
    if not coop and mode != "kitchen":
        _match["tactics"] = {uid: dict(wide=0, recovered=0, left=0, right=0, net=0, out=0, misses=0)
                             for uid in players}
    if not coop and not teams and mode != "kitchen":
        _live_serve()
    if mode == "kitchen":
        _kitchen_feed()
    elif mode == "clutch":
        _match["clutch"] = True
    elif mode == "showdown":
        _match["series"] = []
    if teams:
        if mode == "round_robin":
            _match["rotation"] = []
        _match.update(teams=teams, misses=dict.fromkeys(players, 0), partnerships=[],
                      chemistry={team[0]: dict(links=(), drives=0) for team in teams})
        _start_partnerships()
        _doubles_serve(teams[0][1] if mode == "classic" else from_id)
    elif tournament:
        _match["tournament"] = tournament
    elif mode in ("boss", "boss_rush"):
        stage = 1 if mode == "boss_rush" else 0
        hp = BOSS_RUSH_HP[0] if stage else BOSS_HP
        _match.update(lives=COOP_LIVES, server=None,
                      boss=dict(stage=stage, hp=hp, maximum=hp, phase=1, return_ms=850,
                                damage={str(from_id): 0, str(user_id): 0},
                                forward={str(from_id): False, str(user_id): False}))
        _boss_serve(user_id)
    elif mode == "rush":
        _match.update(previous_best=_rush_bests.get(_pair(_match), 0),
                      rush=dict(score=0, attempts=0, streak=0, best=0, lane=random.choice((-1, 1)),
                                hits={str(from_id): 0, str(user_id): 0}, earned=0),
                      rush_left=RUSH_SECONDS)
    elif coop:
        _match.update(lives=COOP_LIVES, previous_best=_coop_best["rally"],
                      sync=0, team_save=False, team_saves=0)
    _arm_shot(READY_SECONDS)
    for uid in players:
        _last_action.pop(uid, None)
        _people[uid]["activity"] = "court"
    _publish({"type": "match", "match": match_state()})


def decline(user_id: int, from_id: int) -> str | None:
    invite = _invites.get(from_id)
    if not invite or invite[0] != user_id:
        return "no_invite"
    _invites.pop(from_id, None)
    _publish({"type": "declined", "from": from_id, "to": user_id})
    return None


def _pair(match: dict) -> tuple[int, int]:
    a, b = match["a"], match["b"]
    return (a, b) if a < b else (b, a)


def _rush_reward(rush: dict) -> dict:
    multiplier = min(5, rush["streak"] + 1)
    gold = (rush["attempts"] + 1) % 5 == 0
    return dict(multiplier=multiplier, gold=gold, value=multiplier * (200 if gold else 100))


def _rush_attempt(uid: int, lane: int | None) -> None:
    """Advance once per confirmed turn, including misses. Leave published snapshots intact."""
    rush = _match["rush"]
    on_target = lane == rush["lane"]
    streak = rush["streak"] + 1 if on_target else 0
    hits = dict(rush["hits"])
    hits[str(uid)] += int(on_target)
    earned = _rush_reward(rush)["value"] if on_target else 0
    _match["rush"] = dict(score=rush["score"] + earned, attempts=rush["attempts"] + 1,
                          streak=streak, best=max(streak, rush["best"]), hits=hits, earned=earned,
                          lane=random.choice([n for n in (-1, 0, 1) if n != rush["lane"]]))


def _boss_serve(uid: int) -> None:
    boss = _match["boss"]
    boss.update(player=uid, attack="", stretched=False, flight_ms=1550 - (boss["phase"] - 1) * 170,
                forward={key: False for key in boss["forward"]})
    _match.update(_SERVE, rally=0, turn=uid, lane=-1 if uid == _match["a"] else 1)


def _boss_contact(uid: int) -> None:
    """Credit the numbered return only once, before the ball travels back to the boss."""
    boss = _match["boss"]
    bonus = int(_match["quality"] == "perfect") + int(_match["style"] == "smash" or bool(_match["special"]))
    damage = min(boss["hp"], 1 + bonus)
    boss["damage"][str(uid)] += damage
    boss["forward"][str(uid)] = _match["net"]
    boss["hp"] -= damage
    boss["phase"] = min(3, 1 + 3 * (boss["maximum"] - boss["hp"]) // boss["maximum"])
    _match["turn"] = None


def _boss_reply(match_id: int, shot: int) -> None:
    """The server controls the boss. Never let a delayed callback play a later ball."""
    if (not _match or _away or _match["id"] != match_id or _match["shot"] != shot
            or _match["turn"] is not None):
        return
    boss = _match["boss"]
    uid = _match["b"] if boss["player"] == _match["a"] else _match["a"]
    if not boss["hp"]:
        stage = boss["stage"]
        if 0 < stage < len(BOSS_RUSH_HP):
            # Only the defeated opponent and the rally reset. Lives, energy,
            # damage and turn order belong to the team for the whole run.
            hp = BOSS_RUSH_HP[stage]
            boss.update(stage=stage + 1, phase=1, hp=hp, maximum=hp)
            _boss_serve(uid)
            _arm_shot(READY_SECONDS)
            _publish({"type": "point", "match": match_state(), "to": None})
        else:
            _end(winner=None, reason="defeated")
        return
    phase = boss["phase"]
    forward = boss["forward"][str(uid)]
    # Every boss punishes pop-ups and can be stretched by a corner switch.
    attack, style, target, spin = "Flare Drive", "drive", "volley" if forward else "deep", "top"
    lane = -1 if uid == _match["a"] else 1
    if _match["target"] == "high":
        attack, style, target = "Meteor Smash", "smash", "deep"
    elif boss["stretched"]:
        attack, style, target, spin = "Smash chance", "normal", "high", "flat"
    elif boss["stage"] == 2:
        # Pip draws players in with backspin, then sends the ball behind them.
        if forward:
            attack, style, target, spin = "Tide Lob", "lob", "deep", "side"
        else:
            attack, style, target, spin = "Ripple Dink", "dink", "short", "back"
            if phase >= 2 and _match["rally"] % 2 == 0:
                attack, spin, lane = "Skipping Stone", "side", 0
    elif boss["stage"] == 3:
        # Staying back against Astra opens a smash. Every other ball curves.
        if _match["rally"] % 2:
            attack, style, target, spin = "Moon Lob", "lob", "deep" if forward else "high", "back"
        else:
            attack, spin = "Orbit Drive", "side"
            if phase >= 2:
                lane = 0
    elif phase == 3 and _match["rally"] % 2:
        attack, spin, lane = "Solar Curve", "side", 0
    elif phase >= 2 and (_match["rally"] % 3 or phase == 3):
        if forward:
            attack, style, target, spin = "Sun Lob", "lob", "deep", "side"
        else:
            attack, style, target, spin = "Spark Drop", "dink", "short", "back"
    duration = {1:1450, 2:1200, 3:980}[phase] + {"smash": -120, "lob": 220, "normal": 180}.get(style, 0)
    boss.update(player=uid, attack=attack, flight_ms=duration)
    fast = style in ("drive", "smash")
    _match.update(turn=uid, origin=_match["lane"], lane=lane, style=style, source=_match["target"],
                  target=target, spin=spin, receiver_net=forward, net=style == "dink", special=None,
                  fast=fast, quality="perfect" if fast else "weak" if style == "normal" else "good")
    _arm_shot()
    _publish_hit()


def _check_turn(user_id, match_id, rally, shot):
    if not _match or _match["id"] != match_id:
        return "no_match"
    if _away:
        return "paused"
    if _match["turn"] is None or _match["turn"] != user_id:
        return "not_your_turn"
    if _match["rally"] != rally or _match["shot"] != shot:
        return "stale"
    now = _now()
    if now < _match["launch_at"] and any(key in _match for key in ("series", "teams", "kitchen", "classic")):
        return "too_fast"
    if "boss" in _match and now < _match["launch_at"] + _match["boss"]["flight_ms"] / 1000 - .35:
        return "too_fast"
    if "rush" in _match:
        if now >= _match["rush_end"]:
            _end(winner=None, reason="time")
            return "no_match"
        if now < _match["launch_at"] + ACTION_GAP_SECONDS:
            return "too_fast"
    if now - _last_action.get(user_id, -1e9) < ACTION_GAP_SECONDS:
        return "too_fast"
    _last_action[user_id] = now
    return None


def _kitchen_feed():
    _match.update(style="dink", source="volley", target="short", net=True, receiver_net=True,
                  kitchen=dict(action="dink", corner=0, other=0))


def _kitchen_return(state, lane, quality):
    """Each corner is in its hitter's coordinates. Swap roles after every return."""
    action, corner = state["action"], state["corner"]
    if quality in ("weak", "save") or (action == "reach" and quality == "good"):
        return "normal", "pop", dict(action="smash", corner=0, other=0)
    if action in ("drive", "smash"):
        return action, "volley", dict(action="block", corner=0, other=0)
    if action == "block":
        return "normal", "short", dict(action="dink", corner=0, other=0)
    if not lane or lane == corner:
        return "dink", "short", dict(action="drive", corner=0, other=0)
    # A corner switch puts the receiver under pressure. A clean dig starts a new setup.
    next_action = "reach" if corner else "dink"
    return "dink", "short", dict(action=next_action, corner=state["other"], other=0 if corner else lane)


def _stretched() -> bool:
    return _match.get("running", False) or (_match["style"] == "dink" and not _match["receiver_net"]) or (
        _match["style"] == "lob" and _match["receiver_net"])


def hit(user_id: int, match_id: int, rally: int, *, shot: int, day: str = "",
        lane: int = 0, fast: bool = False, choice: str = "auto", net: bool = False,
        quality: str | None = None, spin: str = "flat", powered: bool = False) -> str | None:
    """The player whose turn it is returned the ball (judged on their own device)."""
    if choice not in ("auto", "lob", "dink", "drop") or type(net) is not bool:
        return "tactic"
    drop = choice == "drop"
    if drop and (powered or not _match or "tempo" not in _match or
                 _match["rally"] != 1 or _match["target"] != "deep"):
        return "tactic"
    if type(powered) is not bool or spin not in ("flat", "top", "back", "side"):
        return "tactic"
    if type(fast) is not bool:
        return "fast"
    # Older clients report only the perfect-contact flag.
    if quality is None:
        quality = "perfect" if fast else "good"
    if quality not in ("perfect", "great", "good", "weak", "save") or (quality == "perfect") != fast:
        return "quality"
    if type(lane) is not int or lane not in (-1, 0, 1):
        return "lane"
    kitchen = _match.get("kitchen") if _match else None
    if kitchen and (choice != "auto" or spin != "flat" or powered):
        return "tactic"
    pressure = _match is not None and (_match["style"] == "smash" or _stretched())
    if quality == "save" and (choice != "auto" or not pressure):
        return "quality"
    if powered and (quality == "save" or not _match or _match["energy"].get(user_id) != _FULL_ENERGY):
        return "tactic"
    err = _check_turn(user_id, match_id, rally, shot)
    if err:
        return err
    if _match.get("classic") and quality == "weak" and not powered:
        # Only a mistimed soft shot or an ambitious sideline drive can fault.
        if choice in ("drop", "dink"):
            return _lose_rally(user_id, "net", lane)
        if choice == "auto" and lane:
            return _lose_rally(user_id, "out", lane)
    if "tactics" in _match:
        _track_defense(user_id)
    if not _match["coop"]:
        defending = kitchen and kitchen["action"] in ("reach", "block")
        _match["awards"].contact(user_id, fast, pressure or bool(defending))
        _match["review"].turn(_match, user_id)
    other = _opponent(user_id)
    # Only opponents looking down opposite sides of the court reverse lanes.
    # The browser reports timing and intent. Derive special hits here so clients
    # cannot call a smash on a low ball or change the other player's position.
    style, special = "dink" if drop else choice, None
    if kitchen:
        net = True
        style, target, _match["kitchen"] = _kitchen_return(kitchen, lane, quality)
        # A pop-up leaves its hitter on the previous side, viewed in reverse by the attacker.
        if target == "pop":
            _match["kitchen"]["open"] = -_match["lane"]
        elif style == "smash":
            _match["kitchen"]["angled"] = bool(lane and lane == kitchen["open"])
    elif powered:
        special, style, spin = _SPECIALS[choice]
        _match["energy"][user_id] = 0
    elif choice == "auto":
        if _match["target"] == "high":
            style = "smash"
        elif fast and not _stretched():
            style = "drive"
        else:
            style = "normal"
    if "teams" in _match:
        if _sync_drive(user_id, quality, style, special):
            style, special = "drive", "sync"
        line = _match["partnerships"][-1]
        side = int(_side(user_id) == _match["b"])
        line["best"] = max(line["best"], rally + 1)
        if special == "sync":
            line["drives"][side] += 1
        # Count a successful cross-court cover, including a save. A miss,
        # a middle return or a ball hit straight at the partner is not a cover.
        incoming = _match["lane"]
        if rally and incoming and _formation(side)[int(incoming < 0)] != user_id:
            line["covers"][side] += 1
        _record_receiver(user_id)
        other = _doubles_receiver(user_id, lane)
        _match["forward"][user_id] = net
        receiver_net = _at_net(other)
    else:
        receiver_net = _match["net"]
    if not kitchen:
        target = "deep"
        if drop and quality not in ("perfect", "great"):
            style, target = "normal", "high"
        elif style == "dink":
            target = "short"
        elif _match["rally"] >= 1:  # the serve and first return always bounce
            if (style == "lob" and not receiver_net) or (style == "normal" and quality in ("weak", "save")):
                target = "high"
            elif receiver_net and style != "lob":
                target = "volley"
    if "tempo" in _match:
        _match.pop("last", None)
        cord = bool(_match.get("classic") and choice == "dink" and not powered
                    and quality == "good" and _match["fast"])
        _live_exchange(lane, style, quality, target)
        _match.update(serve_aim=None, drop=drop, cord=cord)
    if "teams" in _match:
        _match.update(hitter=user_id, guard=_match["signal"], signal=None)
    # A last-second rescue has no controlled spin.
    if "boss" in _match:
        # A smash finishes the setup instead of chaining unlimited pop-ups.
        _match["boss"]["stretched"] = (_match["origin"] * lane < 0 and _match["target"] != "high"
                                         and quality not in ("weak", "save"))
        origin = _match["lane"]
    else:
        origin = -_match["lane"]
    _match.update(origin=origin, lane=lane, special=special, spin="flat" if quality == "save" else spin,
                  fast=style in ("drive", "smash"),
                  style=style, quality=quality, source=_match["target"], target=target, net=net, receiver_net=receiver_net)
    _match["stats"][user_id][style] += 1
    if quality == "perfect":
        _match["perfect"][user_id] += 1
    # Match the solo meter. The fifth and later contacts earn a rally bonus.
    if not kitchen and not powered and quality != "save":
        gain = (2 if fast else 0) + int(rally >= 4)
        _match["energy"][user_id] = min(_FULL_ENERGY, _match["energy"][user_id] + gain)
    _match["rally"] += 1
    _match["turn"] = other
    _match["longest"] = max(_match["longest"], _match["rally"])
    if "boss" in _match:
        _boss_contact(user_id)
    elif "rush" in _match:
        _rush_attempt(user_id, lane)
    elif _match["coop"]:
        # Live turns alternate, so a full meter always needs both players.
        _match["team_save"] = False
        if _match["sync"] < TEAM_SYNC:
            _match["sync"] = _match["sync"] + 1 if quality == "perfect" else 0
        if _match["rally"] > _coop_best["rally"]:
            pair = " & ".join(_people[_match[k]]["pet"] or "Companion" for k in ("a", "b"))
            _coop_best.update(rally=_match["rally"], pair=pair)
    elif day and (_best_rally["day"] != day or _match["rally"] > _best_rally["rally"]):   # the day's longest rally
        _best_rally.update(day=day, rally=_match["rally"], by=sorted(_match["stats"]))
    _arm_shot()
    _publish_hit()
    return None


def _publish_hit():
    _publish({"type": "hit", "match": match_state(), "best": dict(_best_rally), "coop_best": dict(_coop_best)})


def miss(user_id: int, match_id: int, rally: int, *, shot: int) -> str | None:
    """Apply one verified missed return under the current match rules."""
    err = _check_turn(user_id, match_id, rally, shot)
    if err:
        return err
    return _lose_rally(user_id)


def _track_defense(uid, fault=None):
    row = _match["tactics"][uid]
    if fault:
        row["misses"] += 1
        if fault in ("out", "net"):
            row[fault] += 1
    # Exclude feeds and serves. The incoming lane is in the opponent's frame.
    if _match["rally"] and abs(_match["lane"]) >= .9:
        row["wide"] += 1
        if fault:
            row["left" if _match["lane"] > 0 else "right"] += 1
        else:
            row["recovered"] += 1


def _lose_rally(user_id, fault="miss", lane=0):
    other = _opponent(user_id)
    if "boss" in _match:
        _match["lives"] -= 1
        if not _match["lives"]:
            _end(winner=None, reason="out_of_lives")
            return None
        _boss_serve(other)
    elif "rush" in _match:
        _rush_attempt(user_id, None)
    elif _match["coop"]:
        charged = _match["sync"] == TEAM_SYNC
        _match["sync"] = 0
        _match["team_save"] = charged
        if charged:
            # Float the missed ball back through the middle. Only a real
            # return advances the team record, individual stats or energy.
            _match["team_saves"] += 1
            _match.update(turn=other, origin=-_match["lane"], lane=0, style="normal",
                          quality="save", source=_match["target"], target="high",
                          net=_match["receiver_net"], receiver_net=_match["net"],
                          fast=False, special=None, spin="flat")
            _arm_shot()
            _publish_hit()
            return None
        _match["lives"] -= 1
        if not _match["lives"]:
            _end(winner=None, reason="rallies")
            return None
    if _match["coop"]:
        if "boss" not in _match:
            a, b = _match["a"], _match["b"]
            server = b if _match["server"] == a else a
            _match.update(rally=0, server=server, turn=a if server == b else b, **_SERVE)
        _arm_shot(READY_SECONDS)
        _publish({"type": "point", "match": match_state(), "to": None})
        return None
    classic = _match.get("classic")
    scored = not classic or _side(_match["server"]) == other
    if "tactics" in _match:
        _track_defense(user_id, fault)
    if classic:
        change = None if scored else "second" if _match.get("service") == 1 else "side_out"
        _match["last"] = dict(reason=fault, lane=lane, loser=user_id, scored=scored, change=change, shot=_match["shot"])
    if scored:
        _match["score"][other] += 1
    _match["review"].turn(_match, user_id, fault, lane)
    # Keep the largest deficit through reconnects, even if a player later ties the score.
    side = _side(user_id)
    gap = _match["score"][other] - _match["score"][side]
    _match["deficit"][side] = max(_match["deficit"][side], gap)
    if "teams" in _match:
        _record_receiver(user_id)
        _match["misses"][user_id] += 1
    delay = READY_SECONDS
    server, receiver = other, user_id
    goal = KITCHEN_POINTS if "kitchen" in _match else WIN_POINTS
    if classic:
        game_over = scored and _match["score"][other] >= CLASSIC_POINTS and gap >= 2
        if scored:
            server = _match["server"]
        elif "teams" in _match:
            if change == "second":
                pair = _formation(int(side == _match["b"]))
                server = pair[1 - pair.index(_match["server"])]
                _match["service"] = 2
            else:
                server = _formation(int(other == _match["b"]))[1]
                _match["service"] = 1
    else:
        game_over = _match["score"][other] >= goal
    winners = [uid for uid in _match["stats"] if _side(uid) == other]
    _match["awards"].reset_runs(() if game_over else winners)
    if game_over:
        if "rotation" in _match:
            _rotate_teams(other)
            return None
        games = _match.get("series")
        if games is not None:
            games.append(_match["score"])
        if games is None or sum(game[other] >= WIN_POINTS for game in games) == 2:
            _end(winner=other, reason="points")
            return None
        # Keep the match, shot sequence, cumulative stats and court reservation.
        # Opening service alternates independently of who won the previous game.
        a, b = _match["a"], _match["b"]
        server, receiver = (b, a) if len(games) == 1 else (a, b)
        _match.update(score={a: 0, b: 0}, deficit={a: 0, b: 0}, energy=dict.fromkeys(_match["stats"], 0))
        for meter in _match.get("chemistry", {}).values():
            meter["links"] = ()  # Start fresh but keep the series drive totals.
        delay += GAME_BREAK_SECONDS
    if "teams" in _match:
        _doubles_serve(server)
    else:
        _match.update(rally=0, server=server, turn=receiver, **_SERVE)
        if "kitchen" in _match:
            _kitchen_feed()
        else:
            _live_serve()
    _arm_shot(delay)
    _publish({"type": "point", "match": match_state(), "to": other})
    return None


def forfeit(user_id: int, match_id: int) -> str | None:
    if not _match or match_id != _match["id"] or not playing(user_id):
        return "no_match"
    _end(winner=_opponent(user_id), reason="forfeit", departed=user_id)
    return None


def _end(winner: int | None, reason: str, *, departed: int | None = None) -> None:
    global _match
    _cancel_deadline()
    done = match_state()
    review = _match.get("review") if reason == "points" else None
    if reason == "points" and not done["coop"]:
        if "tactics" in _match:
            done["tactics"] = {str(uid): row.copy() for uid, row in _match["tactics"].items()}
        done["awards"] = _match["awards"].results(_match["stats"], _match["perfect"])
        if "teams" in done:
            done["partnerships"] = _match["partnerships"]
    for uid, p in _people.items():
        if playing(uid) or p["activity"] == "watching":
            p["activity"] = "rest"
    _last_cheer.clear()
    _match = None
    if done["coop"] or ("rotation" in done and reason != "points"):
        winner = None  # A departing partner cannot award an individual title.
    if reason == "time" and done["rush"]["score"] > done["previous_best"]:
        _rush_bests[_pair(done)] = done["rush"]["score"]
    if done["king"]:
        _king.finish(winner, reason)
    if "teams" in done and len(_king.line) < 2:
        if reason == "points":
            _pairs.offer(done)
        elif departed is not None:
            _pairs.propose(done["teams"], departed, dict(classic=done.get("classic", False),
                           showdown="series" in done, round_robin="rotation" in done))
            _pairs.publish()
    # One result across tabs, even when the process restarts and match numbers repeat.
    _publish({"type": "match_end", "match": done, "winner": winner, "reason": reason,
              "king": _king.state(), "result_id": uuid.uuid4().hex}, review=review)
    if done.get("tournament"):
        _tournament.finish(winner if winner not in _away else None, reason, done["score"])
    for uid, handle in _away.items():
        handle.cancel()
        _depart(uid)
    _away.clear()
    if done["king"] or _king.line:
        _king.refresh()


def reset() -> None:
    """Tests only."""
    global _match, _king, _tournament, _pairs, daily_boss
    _pairs.cancel()
    _pairs = _LiveDoubles()
    _tournament.cancel_timer()
    _tournament = _LiveTournament()
    daily_boss = DailyBoss()
    _king.cancel()
    _king = _KingCourt()
    _cancel_deadline()
    _last_cheer.clear()
    for handle in _away.values():
        handle.cancel()
    _away.clear()
    _subs.clear(); _people.clear(); _invites.clear(); _last_action.clear()
    _match = None
    _best_rally.update(day="", rally=0, by=[])
    _coop_best.update(rally=0, pair="")
    _rush_bests.clear()
