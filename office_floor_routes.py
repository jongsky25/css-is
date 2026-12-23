"""Pages for the virtual office floor (office_floor.py). Chat and pokes are never stored."""
from __future__ import annotations

import asyncio
import json
import sqlite3

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

from starlette.concurrency import run_in_threadpool

import office_championship as championship
import office_floor as of
import office_gym as gym
import office_gym_records as records
import storage as st
import tzutil as tz

_ERRORS = {"empty": "Type something first.", "too_fast": "A moment, please.",
           "self": "You cannot poke yourself.", "kind": "Unknown action.", "unknown": "That person is not on the floor.",
           "line_full": "Someone is already waiting here. Try again in a moment.",
           "occupied": "Someone is already using that item.", "spot": "Choose a place in your reported setting.",
           "not_here": "That person is not in the gym room.", "activity": "Choose a workout or the court.",
           "in_match": "Finish or leave your match first.", "court_busy": "The court is in use. Watch, or wait for the match to end.",
           "king_busy": "Finish your activity or leave the King of the Court queue first.",
           "pairs_busy": "Live Doubles has this player or court reserved.",
           "pairs_stale": "The lineup changed. Check the teams and try again.",
           "draw_busy": "The tournament has this player or court reserved.",
           "draw_stale": "The bracket changed. Check the current round.",
           "king_stale": "That pairing has changed. Check your place in line.",
           "paused": "Play is paused while a player reconnects.",
           "not_watching": "Watch the match to cheer.",
           "tactic": "Choose a shot and position.", "quality": "Invalid shot timing.",
           "lane": "Choose left, center or right.", "fast": "Invalid shot speed.",
           "no_invite": "That challenge has ended.", "no_match": "That match has ended.",
           "not_your_turn": "It is the other player's turn.", "stale": "The rally moved on."}


class _GymStream(StreamingResponse):
    async def stream_response(self, send):
        # A disconnect can cancel send() while the generator is suspended at
        # yield. Close it now so the reconnect timer never waits for collection.
        try:
            await super().stream_response(send)
        finally:
            await self.body_iterator.aclose()


def make_router(templates, get_conn):
    router = APIRouter()

    async def _json(request):
        try:
            body = await request.body()
            if len(body) > 4096:
                return {}
            data = json.loads(body or b"{}")
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    def report_settings(conn, user):
        day = tz.today_local()
        statuses = st.colleague_status_for(conn, user, day)
        uid = user["id"]
        if uid not in statuses:
            own = st._basic_status_rows(conn, day).get(uid)
            if own:
                statuses = {**statuses, uid: own[1]}
        return statuses

    @router.get("/office/settings")
    def office_settings(request: Request):
        conn = get_conn()
        try:
            statuses = report_settings(conn, request.state.user)
            return JSONResponse({uid: of.assigned_scene(status) for uid, status in statuses.items()},
                                headers={"Cache-Control": "no-store"})
        finally:
            conn.close()

    @router.get("/office/context")
    def office_context(request: Request):
        conn = get_conn()
        try:
            user = request.state.user
            state, _ = of.floor_context(conn, user, report_settings(conn, user), tz.now_local())
            return JSONResponse(state, headers={"Cache-Control": "no-store"})
        finally:
            conn.close()

    @router.post("/office/join")
    async def join_room(request: Request):
        data = await _json(request)
        user = request.state.user
        conn = get_conn()
        try:
            now = tz.now_local()
            extras = of.today_extras(conn, user["id"], now)
            rid = extras.get("reservation_id")
            scene = of.assigned_scene(report_settings(conn, user).get(user["id"]))
            if not rid or rid != data.get("reservation") or scene != "office":
                return JSONResponse({"error": "This booking is unavailable."}, status_code=409)
            of.set_booking_joined(user["id"], rid, now.date().isoformat(), data.get("joined") is True)
            return JSONResponse({"ok": True})
        finally:
            conn.close()

    # ---- the gym room (office_gym.py, docs/OFFICE_GYM_PLAN.md): live room in memory, weekly bests in SQLite ----
    def _own_companion(conn, uid):
        me = next((p for p in of.floor(conn) if p["id"] == uid), None)
        if not me:
            return {"pet": "", "kind": "plant", "stage": 1, "label": "Companion"}
        label = next((a["label"] for a in st.AVATAR_CATALOG if a["key"] == me["kind"]), "Companion")
        return {"pet": me["pet"] or label, "kind": me["kind"], "stage": me["stage"], "label": label}

    @router.get("/office/gym", response_class=HTMLResponse)
    def gym_page(request: Request):
        conn = get_conn()
        try:
            me = _own_companion(conn, request.state.user["id"])
            weekly_peak, daily_peak = championship.records(conn, request.state.user["id"])
        finally:
            conn.close()
        now = tz.now_local()
        return templates.TemplateResponse(request, "office_gym.html", {
            "nav_active": "office", "me": request.state.user["id"], "mine": me,
            "weekly_peak": weekly_peak, "daily_peak": daily_peak, "weekly_rewards": championship.REWARDS,
            "card_names": gym.CARD_NAMES, "card_themes": gym.CARD_THEMES,
            "workouts": gym.WORKOUTS, "win_points": gym.WIN_POINTS, "kitchen_points": gym.KITCHEN_POINTS, "coop_lives": gym.COOP_LIVES,
            "team_sync": gym.TEAM_SYNC, "boss_hp": gym.BOSS_HP, "boss_rush_hp": gym.BOSS_RUSH_HP,
            "today": now.date().isoformat(), "office_now": now.isoformat(timespec="milliseconds")})

    def _private(operation, *args):
        conn = get_conn()
        try:
            return operation(conn, *args)
        finally:
            conn.close()

    @router.post("/office/gym/records")
    async def gym_records(request: Request):
        uid = request.state.user["id"]
        data = await _json(request)
        try:
            await run_in_threadpool(_private, records.configure, uid, data.get("action"), data.get("generation"))
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        gym.records_changed(uid)
        return JSONResponse({"ok": True}, headers={"Cache-Control": "no-store"})

    @router.post("/office/gym/window")
    async def gym_window(request: Request):
        uid = request.state.user["id"]
        data = await _json(request)
        try:
            result = await run_in_threadpool(_private, records.window, uid, data, gym.companions())
        except ValueError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    @router.get("/office/gym/stream")
    async def gym_stream(request: Request):
        uid = request.state.user["id"]
        conn = get_conn()
        try:
            me = _own_companion(conn, uid)
            initial_records = records.read(conn, uid)
        finally:
            conn.close()

        async def stream():
            archive = initial_records
            q = gym.join(uid, me)
            try:
                # The room queue only carries public match data and private invalidations.
                # Attach the account's own records to this stream alone.
                initial = dict(gym.snapshot(), archive=archive)
                yield f"data: {json.dumps(initial)}\n\n"
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        # Keep active player connections responsive even between serves.
                        async with asyncio.timeout(1 if gym.playing(uid) else 25):
                            ev = await q.get()
                    except TimeoutError:
                        of.touch(uid)
                        yield ": keepalive\n\n"
                    else:
                        if ev["type"] == "records_changed":
                            archive = await run_in_threadpool(_private, records.read, uid)
                            ev = dict(ev, archive=archive)
                        elif archive and records.participant(ev, uid):
                            try:
                                archive = await run_in_threadpool(_private, records.record, uid, archive["generation"],
                                                                  ev, gym.companions(), tz.today_local())
                                ev = dict(ev, archive=archive)
                            except sqlite3.Error:
                                # The completed game and its awards must still reach the player.
                                ev = dict(ev, records_error=True)
                        yield f"data: {json.dumps(ev)}\n\n"
            finally:
                gym.leave(uid, q, reconnect=True)

        return _GymStream(stream(), media_type="text/event-stream",
                          headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    def _gym_reply(err):
        if err:
            return JSONResponse({"ok": False, "error": _ERRORS.get(err, err)}, status_code=429 if err == "too_fast" else 409)
        return JSONResponse({"ok": True})

    def _int(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return -1

    @router.post("/office/gym/activity")
    async def gym_activity(request: Request):
        data = await _json(request)
        return _gym_reply(gym.set_activity(request.state.user["id"], str(data.get("activity") or ""),
                                           _int(data.get("match"))))

    @router.get("/office/gym/weekly")
    def weekly_standings(request: Request):
        conn = get_conn()
        try:
            now = tz.now_local()
            board = championship.standings(conn, request.state.user["id"], now.date())
            board["reset_seconds"] = 86400 - (now.hour * 3600 + now.minute * 60 + now.second)
            return JSONResponse(board, headers={"Cache-Control": "no-store"})
        finally:
            conn.close()

    def _credit_week(uid, day, score):
        conn = get_conn()
        try:
            return championship.record(conn, uid, day, score)
        finally:
            conn.close()

    @router.get("/office/gym/daily-boss")
    async def daily_boss_board(request: Request):
        now = tz.now_local()
        board = gym.daily_boss.board(request.state.user["id"], now.date())
        board["reset_seconds"] = 86400 - (now.hour * 3600 + now.minute * 60 + now.second)
        return JSONResponse(board, headers={"Cache-Control": "no-store"})

    @router.post("/office/gym/daily-boss")
    async def daily_boss_run(request: Request):
        data = await _json(request)
        uid, day = request.state.user["id"], tz.now_local().date()
        if data.get("action") == "start":
            result = gym.daily_boss.start(uid, day, data.get("day"))
        elif data.get("action") == "finish":
            result = gym.daily_boss.finish(uid, day, data.get("token"), data.get("shots"))
            if result is not None:
                result["weekly"] = await run_in_threadpool(_credit_week, uid, day, result["score"])
        else:
            result = None
        if result is None:
            return JSONResponse({"error": "Run unavailable. Reopen today's challenge."}, status_code=409)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    @router.post("/office/gym/cheer")
    async def gym_cheer(request: Request):
        data = await _json(request)
        return _gym_reply(gym.cheer(request.state.user["id"], _int(data.get("match"))))

    @router.post("/office/gym/pairs")
    async def gym_pairs(request: Request):
        data = await _json(request)
        return _gym_reply(gym.pairs_action(request.state.user["id"], data.get("action"),
                                           data.get("side"), data.get("call"), data.get("showdown", False),
                                           data.get("round_robin", False), data.get("partner"),
                                           classic=data.get("classic", False)))

    @router.post("/office/gym/tournament")
    async def gym_tournament(request: Request):
        data = await _json(request)
        return _gym_reply(gym.tournament_action(request.state.user["id"], data.get("action"),
                                                data.get("draw"), data.get("call")))

    @router.post("/office/gym/king")
    async def gym_king(request: Request):
        data = await _json(request)
        return _gym_reply(gym.king_action(request.state.user["id"], data.get("action"), data.get("call")))

    @router.post("/office/gym/challenge")
    async def gym_challenge(request: Request):
        data = await _json(request)
        return _gym_reply(gym.challenge(request.state.user["id"], _int(data.get("to")),
                                        card=data.get("card"), coop=data.get("coop", False), rush=data.get("rush", False),
                                        showdown=data.get("showdown", False), clutch=data.get("clutch", False),
                                        kitchen=data.get("kitchen", False), classic=data.get("classic", False),
                                        boss=data.get("boss", False), boss_rush=data.get("boss_rush", False)))

    @router.post("/office/gym/accept")
    async def gym_accept(request: Request):
        data = await _json(request)
        return _gym_reply(gym.accept(request.state.user["id"], _int(data.get("from")),
                                     coop=data.get("coop", False), rush=data.get("rush", False),
                                     showdown=data.get("showdown", False), clutch=data.get("clutch", False),
                                     kitchen=data.get("kitchen", False), classic=data.get("classic", False),
                                     boss=data.get("boss", False), boss_rush=data.get("boss_rush", False)))

    @router.post("/office/gym/decline")
    async def gym_decline(request: Request):
        data = await _json(request)
        return _gym_reply(gym.decline(request.state.user["id"], _int(data.get("from"))))

    @router.post("/office/gym/plan")
    async def gym_plan(request: Request):
        data = await _json(request)
        return _gym_reply(gym.plan(request.state.user["id"], _int(data.get("match")),
                                   _int(data.get("shot")), data.get("option")))

    @router.post("/office/gym/hit")
    async def gym_hit(request: Request):
        data = await _json(request)
        return _gym_reply(gym.hit(request.state.user["id"], _int(data.get("match")), _int(data.get("rally")),
                                  shot=_int(data.get("shot")), day=tz.today_local().isoformat(), lane=data.get("lane", 0),
                                  fast=data.get("fast", False), quality=data.get("quality"),
                                  choice=data.get("choice", "auto"), spin=data.get("spin", "flat"),
                                  net=data.get("net", False), powered=data.get("powered", False)))

    @router.post("/office/gym/miss")
    async def gym_miss(request: Request):
        data = await _json(request)
        return _gym_reply(gym.miss(request.state.user["id"], _int(data.get("match")), _int(data.get("rally")),
                                   shot=_int(data.get("shot"))))

    @router.post("/office/gym/forfeit")
    async def gym_forfeit(request: Request):
        data = await _json(request)
        return _gym_reply(gym.forfeit(request.state.user["id"], _int(data.get("match"))))

    @router.get("/office", response_class=HTMLResponse)
    def office_page(request: Request):
        conn = get_conn()
        try:
            people = of.floor(conn)
            uid = request.state.user["id"]
            try:
                statuses = report_settings(conn, request.state.user)
            except Exception:                 # noqa: BLE001 — no status means everyone stays at their desk
                statuses = {}
            collected = of.collected_parols(conn, uid)
            equipped = of.equipped_players(conn)
            context, extras = of.floor_context(conn, request.state.user, statuses, tz.now_local())
            of.place(people, statuses, extras, of.moved(), viewer_id=uid)
        finally:
            conn.close()
        return templates.TemplateResponse(request, "office_floor.html", {
            "office_today": tz.today_local().isoformat(), "floor_context": context, "parols": of.PAROLS, "collected": collected, "equipped": equipped,
            "nav_active": "office", "people": people, "scenes": of.scenes(people),
            "gym_invite": uid in (extras.get("breaks") or ()),
            "office_furniture": of.OFFICE_FURNITURE, "items": of.ITEMS, "item_labels": of.ITEM_LABELS,
            "office_crowd": of.OFFICE_CROWD, "home_scene": of.assigned_scene(statuses.get(uid)), "room": extras["room"], "spot_labels": of.SPOT_LABELS, "move_spots": of.MOVE_SPOTS,
            "me": uid, "presence": of.presence(), "presets": of.PRESETS, "max_text": of.MAX_TEXT},
            headers={"Cache-Control": "no-store"})

    @router.get("/office/stream")
    async def office_stream(request: Request):
        uid = request.state.user["id"]

        async def stream():
            q = of.join(uid)
            try:
                conn = get_conn()
                try:
                    skins = of.equipped_players(conn)
                    collected = of.collected_parols(conn, uid)
                finally:
                    conn.close()
                yield f"data: {json.dumps({'type': 'snapshot', 'presence': of.presence(), 'spots': of.moved(), 'points': of.moved_points(), 'items': of.moved_items(), 'trays': of.cafe_trays(), 'skins': skins, 'collected': collected})}\n\n"
                while True:
                    if await request.is_disconnected():
                        break
                    try:
                        ev = await asyncio.wait_for(q.get(), timeout=25)
                        yield f"data: {json.dumps(ev)}\n\n"
                    except asyncio.TimeoutError:
                        of.touch(uid)          # an open office page keeps its owner online
                        yield ": keepalive\n\n"
            finally:
                of.leave(uid, q)

        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @router.post("/office/say")
    async def office_say(request: Request):
        data = await _json(request)
        err = of.say(request.state.user["id"], data.get("text") or "")
        if err:
            return JSONResponse({"ok": False, "error": _ERRORS.get(err, err)}, status_code=400 if err != "too_fast" else 429)
        return JSONResponse({"ok": True})

    @router.post("/office/poke")
    async def office_poke(request: Request):
        data = await _json(request)
        try:
            to_id = int(data.get("to"))
        except (TypeError, ValueError):
            return JSONResponse({"ok": False, "error": _ERRORS["unknown"]}, status_code=400)
        conn = get_conn()
        try:
            exists = conn.execute("SELECT 1 FROM admin_user WHERE id=? AND active=1", (to_id,)).fetchone()
        finally:
            conn.close()
        if not exists:
            return JSONResponse({"ok": False, "error": _ERRORS["unknown"]}, status_code=400)
        err = of.poke(request.state.user["id"], to_id, str(data.get("kind") or "poke"))
        if err:
            return JSONResponse({"ok": False, "error": _ERRORS.get(err, err)}, status_code=400 if err != "too_fast" else 429)
        return JSONResponse({"ok": True})

    @router.post("/office/refreshment")
    async def finish_refreshment(request: Request):
        data = await _json(request)
        user = request.state.user
        conn = get_conn()
        try:
            scene = of.assigned_scene(report_settings(conn, user).get(user["id"]))
        finally:
            conn.close()
        if scene == "cafe" and of.finish_refreshment(user["id"], data.get("action")):
            return JSONResponse({"ok": True})
        return JSONResponse({"error": "Take a seat with a fresh order first."}, status_code=409)

    @router.post("/office/move")
    async def office_move(request: Request):
        data = await _json(request)
        user = request.state.user
        conn = get_conn()
        try:
            statuses = report_settings(conn, user)
        finally:
            conn.close()
        scene = of.assigned_scene(statuses.get(user["id"]))
        if data.get("scene", scene) != scene:
            return JSONResponse({"error": "Your reported setting changed. Refresh the floor."}, status_code=409)
        err = of.move(user["id"], str(data.get("spot") or ""), data.get("point"),
                      scene=scene, item=data.get("item"))
        if err:
            return JSONResponse({"ok": False, "error": _ERRORS.get(err, err)}, status_code=400 if err != "too_fast" else 429)
        return JSONResponse({"ok": True})

    @router.post("/office/parol")
    async def collect_parol(request: Request):
        uid = request.state.user["id"]
        key = (await _json(request)).get("parol")
        if not isinstance(key, str) or key not in of.PAROLS:
            return JSONResponse({"error": "Unknown parol."}, status_code=400)
        conn = get_conn()
        try:
            status = report_settings(conn, request.state.user).get(uid)
            if of.assigned_scene(status) != "office" or not of.at_parol(uid, key):
                return JSONResponse({"error": "Walk up to this parol in the office first."}, status_code=409)
            with conn:
                conn.execute("INSERT INTO office_parol VALUES (?, ?) ON CONFLICT DO NOTHING", (uid, key))
                collected = of.collected_parols(conn, uid)
            return {"ok": True, "collected": collected}
        finally:
            conn.close()

    @router.post("/office/skin")
    async def select_skin(request: Request):
        uid = request.state.user["id"]
        equipped = (await _json(request)).get("equipped")
        if not isinstance(equipped, bool):
            return JSONResponse({"error": "Choose a skin first."}, status_code=400)
        conn = get_conn()
        try:
            with conn:
                if equipped:
                    if len(of.collected_parols(conn, uid)) != len(of.PAROLS):
                        return JSONResponse({"error": "Find all 12 parols first."}, status_code=409)
                    conn.execute("INSERT INTO office_christmas_skin VALUES (?) ON CONFLICT DO NOTHING", (uid,))
                else:
                    conn.execute("DELETE FROM office_christmas_skin WHERE user_id=?", (uid,))
            of.publish_skin(uid, equipped)
            return {"ok": True, "equipped": equipped}
        finally:
            conn.close()

    return router
