"""Pages for the virtual office floor (office_floor.py). Chat and pokes are never stored."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

import office_floor as of
import storage as st
import tzutil as tz

_ERRORS = {"empty": "Type something first.", "too_fast": "A moment, please.",
           "self": "You cannot poke yourself.", "kind": "Unknown action.", "unknown": "That person is not on the floor.",
           "spot": "Unknown place."}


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

    @router.get("/office", response_class=HTMLResponse)
    def office_page(request: Request):
        conn = get_conn()
        try:
            people = of.floor(conn)
            uid = request.state.user["id"]
            try:
                statuses = st.colleague_status_for(conn, request.state.user, tz.today_local())
            except Exception:                 # noqa: BLE001 — no status means everyone stays at their desk
                statuses = {}
            collected = of.collected_parols(conn, uid)
            equipped = of.equipped_players(conn)
            extras = of.today_extras(conn, uid, tz.now_local())
            of.place(people, statuses, extras, of.moved())
        finally:
            conn.close()
        return templates.TemplateResponse(request, "office_floor.html", {
            "parols": of.PAROLS, "collected": collected, "equipped": equipped,
            "nav_active": "office", "people": people, "scenes": of.scenes(people),
            "room": extras["room"], "spot_labels": of.SPOT_LABELS, "move_spots": of.MOVE_SPOTS,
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
                yield f"data: {json.dumps({'type': 'snapshot', 'presence': of.presence(), 'spots': of.moved(), 'points': of.moved_points(), 'skins': skins, 'collected': collected})}\n\n"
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

    @router.post("/office/move")
    async def office_move(request: Request):
        data = await _json(request)
        err = of.move(request.state.user["id"], str(data.get("spot") or ""), data.get("point"))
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
            status = st.colleague_status_for(conn, request.state.user, tz.today_local()).get(uid)
            if status in ("field", "leave", "off", "wfh") or not of.at_parol(uid, key):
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
