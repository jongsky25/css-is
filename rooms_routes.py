"""Conference room pages: availability board, request panel, My reservations (R2).

Rules live in rooms.py; this module only reads the request, calls them and renders.
Any signed-in user may use these pages (the auth middleware already requires login);
approving is a later increment."""
from __future__ import annotations
import re
from datetime import date, timedelta
from urllib.parse import parse_qs, quote, urlencode

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

import auth
import office_calendar
import ratelimit as rl
import rooms
import rooms_notify
import rooms_guidance
import storage as st
from request_security import safe_local_return

MODALITY_LABELS = {"f2f": "Face-to-face", "online": "Online", "hybrid": "Hybrid"}
STATUS_BADGE = {   # status -> (badge colour, icon + word)
    "requested": ("amber", "○ Requested"), "approved": ("green", "✓ Approved"),
    "declined": ("red", "✕ Declined"), "withdrawn": ("grey", "↩ Withdrawn"),
    "cancelled": ("red", "✕ Cancelled"), "expired": ("grey", "– Expired"),
}
_REF = re.compile(r"^CR-\d{4}-\d{4}$")
_NEXT_OK = ("/activities/", "/rooms", "/monitor/", "/calendar/entries/")


def _errkey(back):
    """The query key for an error shown on the page we send them back to: an activity page already uses `err`
    for its own codes, so room messages travel as `roomerr` there."""
    return "roomerr" if (back or "").startswith(("/activities/", "/calendar/entries/")) else "err"


def _safe_next(value, default):
    """A same-site path we are willing to send someone back to (an activity page or the room pages)."""
    v = safe_local_return(value, default="")
    return v if v.startswith(_NEXT_OK) and "//" not in v and "\\" not in v and len(v) < 300 else default


def _date_or_none(s):
    try:
        return date.fromisoformat(s or "")
    except ValueError:
        return None


def make_router(templates, get_conn, today_local, *, base_url=None, qr_data_uri=None):
    """`base_url(request)` and `qr_data_uri(url)` are app.py's own (this module cannot import app)."""
    router = APIRouter()
    templates.env.globals["room_hour"] = rooms.hour_label
    templates.env.globals["room_modalities"] = MODALITY_LABELS

    async def _posted(request):
        raw = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
        return {k: (v[0] if v else "").strip() for k, v in raw.items()}

    def _board_page(request, conn, q, *, f=None, error="", status_code=200, ok=None, bump=None, series=None):
        today = today_local()
        f = f or {}
        wanted = (_date_or_none(q.get("week")) or _date_or_none(f.get("day"))
                  or _date_or_none(q.get("date")) or _date_or_none(q.get("day")) or today)
        board = rooms.board(conn, wanted, request.state.user["id"], today)
        board2 = rooms.board(conn, board["next"], request.state.user["id"], today)
        # Keep a linked booking or form date in view on the single-day layout.
        dates = [d["iso"] for d in board["days"]]
        active = next((x for x in (q.get("day"), f.get("day"), q.get("date"), q.get("week"), today.isoformat()) if x in dates), None)
        if not active:
            active = next((d["iso"] for d in board["days"] if not d["closed"]), dates[0])
        slots = board["slots"]
        defaults = {"day": q.get("date") or "", "from_slot": q.get("from") or "",
                    "to_slot": q.get("to") or "", "modality": "f2f"}
        form = {**defaults, **f}
        if not form["from_slot"] and slots:
            form["from_slot"] = str(slots[2]["id"] if len(slots) > 2 else slots[0]["id"])   # 9 AM
            form["to_slot"] = form["to_slot"] or form["from_slot"]
        mine_open = len(rooms.list_for_user(conn, request.state.user["id"], upcoming_only=True, today=today))
        can_encode = rooms.is_room_admin(conn, request.state.user)
        return templates.TemplateResponse(request, "rooms.html", {
            "room_pending": rooms.pending_count(conn) if can_encode else None,
            "nav_active": "rooms", "tab": "board", "board": board, "board2": board2,
            "active_day": active, "meal_lead": rooms.MEAL_LEAD_DAYS, "f": form, "error": error, "ok": ok, "slots": slots,
            "mine_open": mine_open, "earliest": board["earliest"], "today": today,
            "can_encode": can_encode, "accounts": rooms.account_options(conn) if can_encode else [],
            "bump": bump, "series": series,
        }, status_code=status_code)

    @router.get("/rooms", response_class=HTMLResponse)
    def rooms_board(request: Request):
        q = dict(request.query_params)
        conn = get_conn()
        try:
            ok = (q.get("flash") or "")[:300] or None
            if _REF.match(q.get("ok", "")):
                r = rooms.get_by_ref(conn, q["ok"])
                if r and r["requester_user_id"] == request.state.user["id"]:
                    ok = (f"Request {r['ref_code']} sent. The Administrative Section will decide, "
                          "and you'll see the result under My reservations.")
            return _board_page(request, conn, q, ok=ok)
        finally:
            conn.close()

    @router.post("/rooms/request")
    async def rooms_request(request: Request):
        f = await _posted(request)
        user = request.state.user
        conn = get_conn()
        try:
            try:
                day = _date_or_none(f.get("day"))
                if day is None:
                    raise rooms.RoomError("Pick a date.")
                ids = rooms.slot_range(conn, f.get("from_slot"), f.get("to_slot"))
                attendees = f.get("attendees", "")
                if attendees and not attendees.isdigit():
                    raise rooms.RoomError("Attendees must be a number.")
                kw = dict(title=f.get("title"), requester_user_id=user["id"], purpose=f.get("purpose"),
                          attendees=int(attendees) if attendees else None, modality=f.get("modality") or "f2f",
                          meals_requested=bool(f.get("meals")), actor=user["username"], today=today_local(),
                          standby=bool(f.get("standby")))
                if f.get("repeat") in ("1", "2"):
                    until = _date_or_none(f.get("until"))
                    if until is None:
                        raise rooms.RoomError("Say the last date the meeting repeats on.")
                    made = rooms.request_series(conn, every_weeks=int(f["repeat"]), until=until, skip_bad=bool(f.get("skip_bad")),
                                                day=day, slot_ids=ids, **kw)
                    res = made["reservations"][0]
                    res["_n"] = len(made["reservations"])
                else:
                    res = rooms.request(conn, day=day, slot_ids=ids, **kw)
            except rooms.SeriesIssues as e:
                return _board_page(request, conn, {"week": f.get("day", "")}, f=f, status_code=409, series=e.plan,
                                   error=f"{e} Nothing has been requested yet.")
            except rooms.RoomError as e:
                if request.headers.get("accept") == "application/json":
                    return JSONResponse({"error": str(e)}, status_code=400)
                return _board_page(request, conn, {"week": f.get("day", "")}, f=f, error=str(e),
                                   status_code=400)
        finally:
            conn.close()
        if request.headers.get("accept") == "application/json":
            return JSONResponse({"message": f"Room request {res['ref_code']} sent for approval."})
        return RedirectResponse(f"/rooms/mine?ok={res['ref_code']}" + (f"&series={res['_n']}" if res.get("_n", 1) > 1 else ""), status_code=303)

    @router.get("/rooms/mine", response_class=HTMLResponse)
    def rooms_mine(request: Request):
        q = dict(request.query_params)
        user = request.state.user
        today = today_local()
        conn = get_conn()
        try:
            rooms_notify.mark_seen(conn, user["id"], rooms_notify.REQUESTER_KINDS)
            rows = rooms.list_for_user(conn, user["id"])
            relationships = rooms_guidance.relationship_index(rows)
            # Match withdraw_series: include live dates from today, even before the selected date.
            remaining = {}
            for member in reversed(rows):
                if (member["series_id"] and member["status"] in ("requested", "approved")
                        and member["day"] >= today.isoformat()):
                    remaining.setdefault(member["series_id"], []).append({
                        "date": rooms.queue_when(member), "approved": member["status"] == "approved",
                        "meals": member["meals_requested"],
                    })
            for r in rows:
                r["hours"] = rooms.hours_text(conn, r)
                r["timeline"] = rooms.timeline(conn, r)
                r["badge"] = STATUS_BADGE.get(r["status"], ("grey", r["status"].title()))
                r["day_date"] = date.fromisoformat(r["day"])
                ev = conn.execute("SELECT event_token, title FROM event WHERE id=?", (r["event_id"],)).fetchone() if r["event_id"] else None
                r["activity"] = {"token": ev[0], "title": ev[1]} if ev else None
                # A room requester may have lost access to the associated calendar item.
                r["linked"] = None
                if not ev and r["calendar_entry_id"]:
                    entry = office_calendar.viewable_entry(conn, user, r["calendar_entry_id"])
                    if entry:
                        r["linked"] = {"title": entry["title"], "url": f"/calendar/entries/{entry['id']}"}
                r["meal_closed"] = bool(rooms.meal_request_reason(r["day"], today))
                r["remaining_dates"] = remaining.get(r["series_id"], [])
                if r["status"] == "requested" and r["standby"]:
                    r["badge"] = ("amber", "○ Provisional (standby)")
                r["offers"] = rooms.suggestions_for(conn, r, today=today)
                r["series"] = rooms.series_summary(conn, r)
                r["was_bumped"] = r["status"] == "cancelled" and r["bumped_by_reservation_id"] is not None
                r["guidance"] = rooms_guidance.reservation(r, relationships=relationships, offers=r["offers"], today=today)
            upcoming = sorted((r for r in rows if r["status"] in ("requested", "approved")
                               and r["day_date"] >= today), key=lambda r: (r["day"], r["id"]))
            attention = [r for r in rows if r["guidance"]["state"] == "attention" and r["day_date"] >= today]            # cancelled/declined, date still ahead, needs a new time
            earlier = [r for r in rows if r not in upcoming and r not in attention]
            msg = err = None
            if q.get("took"):
                r = rooms.get_by_ref(conn, q.get("ok", ""))
                if r and r["requester_user_id"] == user["id"]:
                    msg = (f"New time booked: {r['ref_code']}." if r["status"] == "approved"
                           else f"New request {r['ref_code']} sent. The Administrative Section will decide.")
            elif _REF.match(q.get("ok", "")):
                r = rooms.get_by_ref(conn, q["ok"])
                if r and r["requester_user_id"] == user["id"]:
                    n = q.get("series", "")
                    msg = (f"Request {r['ref_code']} sent" + (f" for {n} dates" if n.isdigit() else "") +
                           ". The Administrative Section will decide; you'll see the result here.")
            elif q.get("done") == "series":
                msg = f"Withdrew {q.get('n', '')} date(s) of the repeating request. Check availability before requesting those hours again."[:200]
            elif q.get("done") == "withdrawn":
                msg = "Reservation withdrawn. Check availability before requesting these hours again."
            elif q.get("err"):
                err = q["err"][:200]
            return templates.TemplateResponse(request, "rooms_mine.html", {
                "room_pending": rooms.pending_count(conn) if rooms.is_room_admin(conn, user) else None,
                "nav_active": "rooms", "tab": "mine", "upcoming": upcoming, "earlier": earlier,
                "attention": attention, "can_create": auth.can(user["role"], "create_activity"),
                "msg": msg, "err": err, "mine_open": len(upcoming), "today": today})
        finally:
            conn.close()

    @router.post("/rooms/{rid}/withdraw-series")
    async def rooms_withdraw_series(rid: int, request: Request):
        f = await _posted(request)
        user = request.state.user
        conn = get_conn()
        try:
            try:
                n = rooms.withdraw_series(conn, rid, user["id"], reason=f.get("reason"), actor=user["username"], today=today_local())
            except rooms.RoomError as e:
                return RedirectResponse("/rooms/mine?" + urlencode({"err": str(e)}), status_code=303)
        finally:
            conn.close()
        return RedirectResponse("/rooms/mine?" + urlencode({"done": "series", "n": n}), status_code=303)

    @router.post("/rooms/{rid}/withdraw")
    async def rooms_withdraw(rid: int, request: Request):
        f = await _posted(request)
        user = request.state.user
        back = _safe_next(f.get("next"), "")
        conn = get_conn()
        try:
            try:
                rooms.withdraw(conn, rid, user["id"], reason=f.get("reason"), actor=user["username"])
            except rooms.RoomError as e:
                return RedirectResponse((back or "/rooms/mine") + ("&" if "?" in back else "?") + urlencode({_errkey(back): str(e)}),
                                        status_code=303)
        finally:
            conn.close()
        return RedirectResponse(back or "/rooms/mine?done=withdrawn", status_code=303)

    @router.get("/rooms/api/day")
    def rooms_api_day(request: Request, date: str = ""):
        """One day's hours for the activity form's room chip (signed in): free / requested / booked /
        closed, never a title. Uses the staff rules: same-day requests, 90 days ahead."""
        d = _date_or_none(date)
        if d is None:
            return JSONResponse({"error": "Pick a date."}, status_code=400)
        conn = get_conn()
        try:
            return JSONResponse(rooms.day_view(conn, d, today_local()))
        finally:
            conn.close()

    @router.post("/rooms/{rid}/move")
    async def rooms_move(rid: int, request: Request):
        """Make a reservation follow its activity to a new day (see rooms.request_move)."""
        f = await _posted(request)
        user = request.state.user
        back = _safe_next(f.get("next"), "/rooms/mine")
        sep = "&" if "?" in back else "?"
        conn = get_conn()
        try:
            try:
                day = _date_or_none(f.get("day"))
                if day is None:
                    raise rooms.RoomError("Pick a date.")
                new = rooms.request_move(conn, rid, day, user, today=today_local())
            except rooms.RoomError as e:
                return RedirectResponse(back + sep + urlencode({_errkey(back): str(e)}), status_code=303)
        finally:
            conn.close()
        return RedirectResponse(back + sep + urlencode({"roomok": "Move requested" if new["source"] == "move" else "Request moved"}),
                                status_code=303)

    def _forbidden(request):
        return templates.TemplateResponse(
            request, "forbidden.html", {"capability": "room approvals", "show_scope": False}, status_code=403)

    @router.post("/rooms/encode")
    async def rooms_encode(request: Request):
        """An Administrative Section member books the room for someone: approved at once.
        When approved bookings are in the way the page comes back asking for a reason (Book
        anyway) and nothing changes until it is given."""
        f = await _posted(request)
        user = request.state.user
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, user):
                return _forbidden(request)
            try:
                day = _date_or_none(f.get("day"))
                if day is None:
                    raise rooms.RoomError("Pick a date.")
                ids = rooms.slot_range(conn, f.get("from_slot"), f.get("to_slot"))
                attendees = f.get("attendees", "")
                if attendees and not attendees.isdigit():
                    raise rooms.RoomError("Attendees must be a number.")
                for_user = int(f["for_user"]) if (f.get("for_user") or "").isdigit() else None
                res = rooms.encode(
                    conn, by=user["username"], title=f.get("title"), day=day, slot_ids=ids,
                    requester_user_id=for_user,
                    ext={"name": f.get("for_name"), "org": f.get("for_org")} if not for_user else None,
                    purpose=f.get("purpose"), attendees=int(attendees) if attendees else None,
                    modality=f.get("modality") or "f2f", meals_requested=bool(f.get("meals")),
                    note=f.get("note"), bump_reason=f.get("bump_reason") if f.get("bump") else None,
                    today=today_local())
            except rooms.NeedsBump as e:
                return _board_page(request, conn, {"week": f.get("day", "")}, f=f, status_code=409,
                                   error="Those hours are already booked. Nothing has changed yet.",
                                   bump={"affected": e.affected, "reason": f.get("bump_reason", "")})
            except rooms.RoomError as e:
                return _board_page(request, conn, {"week": f.get("day", "")}, f=f, error=str(e), status_code=400)
        finally:
            conn.close()
        msg = f"Booked {res['ref_code']}: {res['title']}."
        if res.get("bumped"):
            msg += f" {len(res['bumped'])} earlier booking(s) cancelled; their owners can pick a new time."
        return RedirectResponse(f"/rooms?week={res['day']}&" + urlencode({"flash": msg}), status_code=303)

    @router.post("/rooms/{rid}/take")
    async def rooms_take(rid: int, request: Request):
        """The owner of a cancelled/declined reservation picks one of the offered new times."""
        f = await _posted(request)
        user = request.state.user
        back = _safe_next(f.get("next"), "")
        conn = get_conn()
        try:
            try:
                ids = [int(x) for x in (f.get("slots") or "").split(",") if x.strip().isdigit()]
                new = rooms.take_suggestion(conn, rid, user["id"], f.get("day", ""), ids,
                                            today=today_local(), actor=user["username"])
            except (rooms.RoomError, ValueError) as e:
                return RedirectResponse((back or "/rooms/mine") + ("&" if "?" in back else "?") + urlencode({_errkey(back): str(e)}),
                                        status_code=303)
        finally:
            conn.close()
        if back:
            return RedirectResponse(back + ("&" if "?" in back else "?") + urlencode({"roomok": "New time booked"
                                                                                       if new["status"] == "approved" else "New request sent"}),
                                    status_code=303)
        return RedirectResponse("/rooms/mine?" + urlencode({"ok": new["ref_code"], "took": new["status"]}), status_code=303)

    def _blocks_page(request, conn, *, f=None, error="", field="", confirm=None, status_code=200):
        today = today_local()
        return templates.TemplateResponse(request, "rooms_blocks.html", {
            "nav_active": "rooms", "tab": "blocks", "blocks": rooms.list_blocks(conn, today),
            "slots": rooms.list_slots(conn), "error": error, "field": field, "f": f or {}, "confirm": confirm,
            "msg": (request.query_params.get("msg") or "")[:200] if not f and not error else "",
            "room_pending": rooms.pending_count(conn),
            "mine_open": len(rooms.list_for_user(conn, request.state.user["id"], upcoming_only=True, today=today)),
            "min_day": today}, status_code=status_code)

    @router.get("/rooms/blocks", response_class=HTMLResponse)
    def rooms_blocks(request: Request):
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, request.state.user):
                return _forbidden(request)
            return _blocks_page(request, conn)
        finally:
            conn.close()

    @router.post("/rooms/blocks")
    async def rooms_block_add(request: Request):
        f = await _posted(request)
        user = request.state.user
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, user):
                return _forbidden(request)
            if f.get("edit"):
                return _blocks_page(request, conn, f=f)
            field = "day"
            try:
                day = _date_or_none(f.get("day"))
                if day is None:
                    raise rooms.RoomError("Pick a date.")
                if day < today_local():
                    raise rooms.RoomError("That date has already passed.")
                ids = None
                if not f.get("whole_day"):
                    field = "to" if f.get("from_slot") else "from"
                    ids = rooms.slot_range(conn, f.get("from_slot"), f.get("to_slot"))
                    if ids[0] != int(f["from_slot"]):
                        raise rooms.RoomError("Choose an end time later than the start time.")
                field = "reason"
                if not f.get("reason") or len(f["reason"]) > 200:
                    raise rooms.RoomError("Enter a reason of up to 200 characters.")
                field = ""
                reviewed = [int(i) for i in f.get("reviewed", "").split(",") if i.isdecimal()]
                out = rooms.add_block(conn, user["username"], day, ids, f["reason"],
                                      confirm=f.get("confirm") == "1", reviewed=reviewed, today=today_local())
            except rooms.NeedsBump as e:
                review = {"bookings": e.affected, "when": rooms.queue_when({"day": day.isoformat()}),
                          "hours": rooms.hours_text(conn, {"slot_ids": ids}) if ids else "Whole day",
                          "changed": bool(f.get("confirm"))}
                return _blocks_page(request, conn, f=f, confirm=review, status_code=409)
            except rooms.RoomError as e:
                return _blocks_page(request, conn, f=f, error=str(e), field=field, status_code=400)
        finally:
            conn.close()
        count = len(out["cancelled"])
        msg = "Room closed." + (f" {count} booking{'s' if count != 1 else ''} cancelled." if count else "")
        return RedirectResponse("/rooms/blocks?" + urlencode({"msg": msg}), status_code=303)

    @router.post("/rooms/blocks/reopen")
    async def rooms_block_reopen(request: Request):
        f = await _posted(request)
        user = request.state.user
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, user):
                return _forbidden(request)
            try:
                reviewed = (f["day"], f.get("hours"), f.get("reason")) if "day" in f else None
                rooms.remove_block(conn, user["username"], [i for i in f.get("ids", "").split(",") if i.isdecimal()],
                                   reviewed=reviewed, today=today_local())
            except rooms.RoomError as e:
                return _blocks_page(request, conn, error=str(e), status_code=409)
        finally:
            conn.close()
        return RedirectResponse("/rooms/blocks?" + urlencode({"msg": "Closure removed. Other closures still apply."}), status_code=303)

    # ---- decide by email link (public: the signed token IS the credential) ----
    def _link_approver(conn, rid, token):
        """The approver this token is valid for on this reservation, or None. They must still be
        an active account that may decide room requests today."""
        t_rid, uid = auth.verify_room_decide_token(token)
        if t_rid != rid or not uid:
            return None
        u = st.get_admin_user_by_id(conn, uid)
        if not u or not u.get("active") or not rooms.is_room_admin(conn, {"id": uid, "role": u.get("role")}):
            return None
        return u

    def _decision_page(request, conn, rid, approver, token="", action="", *, done=False,
                       error="", note=""):
        """Never render a credential or reservation details for an invalid link."""
        card = rooms.get_reservation(conn, rid) if approver else None
        context = {"card": card, "show_scope": False, "done": done}
        status = 200
        if not card:
            status = 400
        elif card["status"] != "requested":
            if card["status"] in ("approved", "declined", "cancelled"):
                context["decider"] = rooms.person_label(conn, card["decided_by"])
        else:
            today = today_local()
            day, slots = card["day"], card["slot_ids"]
            unavailable = ""
            if rooms._d(day) < today:
                unavailable = "This date has passed."
            elif rooms._blocked_reason(conn, day, slots):
                unavailable = "The room is closed for these hours."
            elif rooms._approved_overlapping(conn, day, slots):
                unavailable = "Another booking holds these hours."
            name, unit, external = rooms.requester_label(conn, card)
            card.update(requester_name=name, requester_unit=unit, is_external=external)
            if card["source"] == "move" and card["moves_reservation_id"]:
                previous = rooms.get_reservation(conn, card["moves_reservation_id"])
                if previous and previous["status"] == "approved":
                    context["move_from"] = rooms.queue_when(previous)
            context.update(token=token, action=action, note=note, err=error, unavailable=unavailable,
                           reviewed=rooms.email_review(card), rivals=len(rooms.competing(conn, rid)),
                           approver_name=rooms.person_label(conn, approver["username"]))
            if error:
                status = 400
        if card:
            card.update(hours=rooms.hours_text(conn, card), when=rooms.queue_when(card))
        return templates.TemplateResponse(request, "rooms_decide_link.html", context, status_code=status,
                                          headers={"Cache-Control": "private, no-store",
                                                   "Referrer-Policy": "no-referrer",
                                                   "X-Robots-Tag": "noindex, nofollow"})

    @router.get("/rooms/decide/{rid}", response_class=HTMLResponse)
    def rooms_decide_link_form(request: Request, rid: int, token: str = "", action: str = ""):
        """Email previews and link scanners must never save a decision."""
        conn = get_conn()
        try:
            return _decision_page(request, conn, rid, _link_approver(conn, rid, token), token, action)
        finally:
            conn.close()

    @router.post("/rooms/decide/{rid}")
    async def rooms_decide_link_submit(request: Request, rid: int):
        f = await _posted(request)
        token, action, note = f.get("token", ""), f.get("action", ""), f.get("note", "")
        conn = get_conn()
        try:
            approver = _link_approver(conn, rid, token)
            if not approver or action not in ("approve", "decline"):
                return _decision_page(request, conn, rid, None)
            try:
                rooms.decide_by_email(conn, rid, approver["username"], action, note, f.get("reviewed"), today_local())
            except rooms.RoomError as exc:
                # An already decided request is information. Never echo another booking's title.
                if isinstance(exc, rooms.SlotTaken):
                    error = "These hours are no longer available. Nothing was saved."
                elif isinstance(exc, rooms.ReviewChanged):
                    action = ""
                    error = str(exc)
                else:
                    error = str(exc)
                return _decision_page(request, conn, rid, approver, token, action, error=error, note=note)
            return _decision_page(request, conn, rid, approver, done=True)
        finally:
            conn.close()

    # ====================================================================
    # Guests: the permanent QR page (/room) and their tracking link. No login.
    # ====================================================================
    def _public_page(request, conn, *, f=None, error="", field="", status_code=200, sent=False, changed=False):
        today = today_local()
        days = rooms.public_days(conn, today)
        wanted = (f.get("day") if f is not None else request.query_params.get("date")) or ""
        picked = next((d for d in days if d["day"] == wanted), None)
        if wanted and not picked and not error:
            error = "That day is unavailable. Pick another day."
        form = {"modality": "f2f", **(f or {})}
        avail = rooms.public_day(conn, wanted, today) if picked else None
        slots = rooms.list_slots(conn)
        periods = []
        if avail:
            # Compress adjacent hours into readable ranges without exposing internal booking data.
            states = {h["id"]: h["state"] for h in avail["hours"]}
            for slot in slots:
                state = states[slot["id"]]
                slot["state"] = state
                if periods and periods[-1]["state"] == state and periods[-1]["end"] == slot["start_time"]:
                    periods[-1]["end"] = slot["end_time"]
                else:
                    periods.append({"state": state, "start": slot["start_time"], "end": slot["end_time"]})
        later = {}
        for day in days[6:]:
            month = date.fromisoformat(day["day"]).strftime("%B %Y")
            later.setdefault(month, []).append(day)
        meal_notice = rooms.meal_request_reason(wanted, today) if picked else None
        return templates.TemplateResponse(request, "room_public.html", {
            "days": days, "soon": days[:6], "later": later, "picked": picked, "avail": avail,
            "periods": periods, "today": today.isoformat(), "meal_notice": meal_notice,
            "meal_days": rooms.MEAL_LEAD_DAYS, "horizon": rooms.GUEST_MAX_DAYS_AHEAD,
            "f": form, "error": error, "field": field, "sent": sent, "slots": slots,
            "carry": f is not None, "changed": changed, "show_scope": False},
            status_code=status_code, headers={"Cache-Control": "no-store"})

    @router.get("/room", response_class=HTMLResponse)
    @router.get("/room/", response_class=HTMLResponse)
    def room_public(request: Request):
        conn = get_conn()
        try:
            return _public_page(request, conn, sent=request.query_params.get("sent") == "1")
        finally:
            conn.close()

    @router.get("/room/day")
    def room_public_day(request: Request, date: str = ""):
        """One day's hours for the page's date picker: free / requested / booked / closed, no titles."""
        if not rl.allow("room_view", request.client.host if request.client else None):
            return JSONResponse({"error": "Too many look-ups. Please wait a moment."}, status_code=429)
        d = _date_or_none(date)
        if d is None:
            return JSONResponse({"error": "Pick a date."}, status_code=400)
        conn = get_conn()
        try:
            return JSONResponse(rooms.public_day(conn, d, today_local()))
        finally:
            conn.close()

    @router.post("/room")
    async def room_public_submit(request: Request):
        f = await _posted(request)
        ip = request.client.host if request.client else None
        conn = get_conn()
        try:
            if f.get("website"):                       # the hidden field only a bot fills in: look like it worked
                return RedirectResponse("/room?sent=1", status_code=303)
            if "change_day" in f:
                # Keep personal details out of URLs and never file a request while browsing dates.
                if not rl.allow("room_view", ip):
                    return _public_page(request, conn, f=f, status_code=429, error="Please wait before changing days again.")
                f["day"] = f.pop("change_day")
                f.pop("from_slot", None)
                f.pop("to_slot", None)
                return _public_page(request, conn, f=f, changed=True)
            if not rl.allow("room", ip):
                return _public_page(request, conn, f=f, status_code=429, error=(
                    "You've sent several requests in a short time. Please wait a while, or call the "
                    "Administrative Section."))
            field = ""
            try:
                day = _date_or_none(f.get("day"))
                if day is None:
                    raise rooms.RoomError("Pick a day first.")
                field = "to" if f.get("from_slot") else "from"
                ids = rooms.slot_range(conn, f.get("from_slot"), f.get("to_slot"))
                if ids[0] != int(f["from_slot"]):
                    raise rooms.RoomError("Choose an end time later than the start time.")
                field = "attendees"
                attendees = f.get("attendees", "")
                if attendees and (not attendees.isdecimal() or len(attendees) > 3 or not 1 <= int(attendees) <= 500):
                    raise rooms.RoomError("Enter a number of people from 1 to 500.")
                field = "title" if not f.get("title") else ""
                res = rooms.request_external(
                    conn, name=f.get("name"), org=f.get("org"), email=f.get("email"), phone=f.get("phone"),
                    title=f.get("title"), day=day, slot_ids=ids, consent=bool(f.get("consent")),
                    purpose=f.get("purpose"), attendees=int(attendees) if attendees else None,
                    modality=f.get("modality") or "f2f", meals_requested=bool(f.get("meals")),
                    today=today_local())
            except rooms.RoomError as e:
                if isinstance(e, rooms.GuestFieldError):
                    field = e.field
                elif isinstance(e, rooms.SlotTaken):
                    field = "from"
                    f.pop("from_slot", None)
                    f.pop("to_slot", None)
                return _public_page(request, conn, f=f, error=str(e), field=field, status_code=400)
        finally:
            conn.close()
        return RedirectResponse(f"/room/t/{quote(auth.make_room_track_token(res['id']))}?new=1", status_code=303)

    def _track(conn, token):
        rid = auth.verify_room_track_token(token)
        res = rooms.get_reservation(conn, rid) if rid else None
        return res if res and res["requester_user_id"] is None else None

    track_headers = {"Cache-Control": "no-store", "Referrer-Policy": "same-origin",
                     "X-Robots-Tag": "noindex, nofollow"}

    def _invalid_track(request):
        return templates.TemplateResponse(request, "room_track.html", {"invalid": True, "show_scope": False},
                                          status_code=404, headers=track_headers)

    def _withdraw_review(res, today):
        if res["status"] not in ("requested", "approved") or rooms._d(res["day"]) < today:
            return None
        # Recheck the facts that affect the guest's decision, including newly added meals.
        return "|".join((res["status"], res["day"], ",".join(map(str, res["slot_ids"])),
                         str(int(bool(res["meals_requested"])))))

    def _track_page(request, conn, token, res, *, err="", new=False):
        today = today_local()
        res["hours"] = rooms.hours_text(conn, res)
        res["when"] = rooms.queue_when(res)
        offers = rooms.suggestions_for(conn, res, today=today)
        if res["meals_requested"]:
            offers = [o for o in offers if not rooms.meal_request_reason(o["day"], today)]
        guidance = rooms_guidance.reservation(
            res, peers=rooms_guidance.guest_relations(conn, res), offers=offers, today=today)
        return templates.TemplateResponse(request, "room_track.html", {
            "guidance": guidance, "r": res, "token": token,
            "timeline": rooms.timeline(conn, res, names=False), "offers": offers,
            "was_bumped": res["status"] == "cancelled" and res["bumped_by_reservation_id"] is not None,
            "review": _withdraw_review(res, today), "meal_cutoff": rooms.meal_request_reason(res["day"], today),
            "err": err, "new": new and res["status"] in ("requested", "approved"),
            "show_scope": False},
            status_code=409 if err else 200, headers=track_headers)

    @router.get("/room/t/{token}", response_class=HTMLResponse)
    def room_track(request: Request, token: str):
        conn = get_conn()
        try:
            res = _track(conn, token)
            if not res:
                return _invalid_track(request)
            new = request.query_params.get("new") == "1"
            if not new and res["ext_email"] and not res["ext_email_verified_at"]:
                rooms.mark_email_verified(conn, res["id"])
            return _track_page(request, conn, token, res, new=new)
        finally:
            conn.close()

    @router.post("/room/t/{token}/withdraw")
    async def room_track_withdraw(request: Request, token: str):
        f = await _posted(request)
        conn = get_conn()
        try:
            # Hold the write lock from the review check through rooms.withdraw's commit.
            conn.execute("BEGIN IMMEDIATE")
            res = _track(conn, token)
            if not res:
                conn.rollback()
                return _invalid_track(request)
            review = _withdraw_review(res, today_local())
            if not review or f.get("reviewed") != review:
                conn.rollback()
                return _track_page(request, conn, token, res,
                                   err="Nothing was withdrawn. Check the current status and hours below.")
            rooms.withdraw(conn, res["id"], None, reason=f.get("reason"), guest=True)
        finally:
            conn.close()
        return RedirectResponse(f"/room/t/{quote(token)}?done=withdrawn", status_code=303)

    @router.post("/room/t/{token}/take")
    async def room_track_take(request: Request, token: str):
        f = await _posted(request)
        conn = get_conn()
        try:
            res = _track(conn, token)
            if not res:
                return _invalid_track(request)
            try:
                slots = (f.get("slots") or "").split(",")
                if not all(x.isdecimal() and len(x) <= 20 for x in slots):
                    raise rooms.RoomError("Choose a time from the current suggestions.")
                ids = [int(x) for x in slots]
                new = rooms.take_suggestion(conn, res["id"], None, f.get("day", ""), ids, today=today_local(), guest=True)
            except rooms.RoomError as e:
                return _track_page(request, conn, token, res, err=str(e))
        finally:
            conn.close()
        return RedirectResponse(f"/room/t/{quote(auth.make_room_track_token(new['id']))}?new=1", status_code=303)

    # ---- the door / TV display (R10) ----
    def _display_response(request, conn):
        base = base_url(request) if base_url else str(request.base_url).rstrip("/")
        data = rooms.display_data(conn, rooms.tz.now_local())
        resp = templates.TemplateResponse(request, "rooms_display.html", {
            "d": data, "qr": qr_data_uri(base + "/room") if qr_data_uri else None, "url": base + "/room", "show_scope": False})
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["X-Robots-Tag"] = "noindex, nofollow"
        return resp

    @router.get("/rooms/display", response_class=HTMLResponse)
    def rooms_display(request: Request):
        """The door screen for anyone signed in (a laptop on a lectern). A TV, which can't sign in, uses its own
        private address from the setup page."""
        conn = get_conn()
        try:
            return _display_response(request, conn)
        finally:
            conn.close()

    @router.get("/rooms/display/{token}", response_class=HTMLResponse)
    def rooms_display_token(request: Request, token: str):
        conn = get_conn()
        try:
            if not rooms.display_token_ok(conn, token):
                return HTMLResponse("This display address isn't valid. Ask the Administrative Section for the current one.", status_code=404,
                                    headers={"X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store",
                                             "Referrer-Policy": "no-referrer"})
            return _display_response(request, conn)
        finally:
            conn.close()

    @router.get("/rooms/display-setup", response_class=HTMLResponse)
    def rooms_display_setup(request: Request):
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, request.state.user):
                return _forbidden(request)
            return _display_setup(request, conn)
        finally:
            conn.close()

    def _display_setup(request, conn, error=""):
        base = base_url(request) if base_url else str(request.base_url).rstrip("/")
        token = rooms.display_token(conn)
        url = f"{base}/rooms/display/{token}"
        return templates.TemplateResponse(request, "rooms_display_setup.html", {
            "nav_active": "rooms", "tab": "display", "url": url, "token": token,
            "qr": qr_data_uri(url) if qr_data_uri else None,
            "titles": rooms.display_titles_on(conn), "error": error,
            "saved": request.query_params.get("saved") if not error else None,
            "room_pending": rooms.pending_count(conn),
            "mine_open": len(rooms.list_for_user(conn, request.state.user["id"], upcoming_only=True, today=today_local()))},
            status_code=409 if error else 200, headers={"Cache-Control": "no-store"})

    @router.post("/rooms/display-setup")
    async def rooms_display_setup_post(request: Request):
        f = await _posted(request)
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, request.state.user):
                return _forbidden(request)
            if f.get("action") == "reset":
                try:
                    rooms.reset_display_token(conn, expected=f.get("current", ""))
                except rooms.RoomError as e:
                    return _display_setup(request, conn, error=str(e))
                saved = "address"
            elif f.get("action") == "titles":
                st.set_setting(conn, rooms.DISPLAY_TITLES_KEY, "1" if f.get("show_titles") == "1" else "0")
                saved = "privacy"
            else:
                return RedirectResponse("/rooms/display-setup", status_code=303)
        finally:
            conn.close()
        return RedirectResponse("/rooms/display-setup?saved=" + saved, status_code=303)

    # ---- the printable QR poster (section members) ----
    @router.get("/rooms/poster", response_class=HTMLResponse)
    def rooms_poster(request: Request):
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, request.state.user):
                return _forbidden(request)
            url = (base_url(request) if base_url else str(request.base_url).rstrip("/")) + "/room"
            return templates.TemplateResponse(request, "rooms_poster.html", {
                "nav_active": "rooms", "tab": "poster", "url": url, "meal_lead_days": rooms.MEAL_LEAD_DAYS,
                "qr": qr_data_uri(url) if qr_data_uri else None,
                "room_pending": rooms.pending_count(conn),
                "mine_open": len(rooms.list_for_user(conn, request.state.user["id"], upcoming_only=True, today=today_local()))})
        finally:
            conn.close()

    @router.post("/rooms/{rid}/decide")
    async def rooms_decide(rid: int, request: Request):
        """Approve or decline a request from the Approvals inbox. First to act wins: a
        second approver is told who got there first."""
        f = await _posted(request)
        user = request.state.user
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, user):
                return templates.TemplateResponse(
                    request, "forbidden.html", {"capability": "room approvals", "show_scope": False},
                    status_code=403)
            try:
                if f.get("action") == "approve":
                    res = rooms.approve(conn, rid, user["username"], f.get("note"), today=today_local(),
                                        decline_rivals=f.get("decline_rivals") == "1", reviewed=f.get("reviewed", ""))
                    q = {"ok": f"Approved {res['ref_code']}: {res['title']}."}
                elif f.get("action") == "confirm_standby":
                    res = rooms.confirm_standby(conn, rid, user["username"], f.get("note"), today=today_local(),
                                                reviewed=f.get("reviewed", ""))
                    q = {"ok": f"Confirmed {res['ref_code']}: {res['title']}."
                         + (f" {len(res['bumped'])} booking(s) released." if res["bumped"] else "")}
                elif f.get("action") == "decline":
                    res = rooms.decline(conn, rid, user["username"], f.get("note"))
                    q = {"ok": f"Declined {res['ref_code']}."}
                elif f.get("action") == "approve_series":
                    if f.get("decline_rivals"):
                        raise rooms.RoomError("Review competing requests one date at a time.")
                    out = rooms.approve_series(conn, rid, user["username"], f.get("note"), today=today_local())
                    msg = f"Approved {len(out['approved'])} date(s)."
                    if out["skipped"]:
                        msg += " Not approved: " + "; ".join(f"{m['day']} ({why.rstrip('.')})" for m, why in out["skipped"]) + "."
                    q = {"ok": msg}
                elif f.get("action") == "decline_series":
                    out = rooms.decline_series(conn, rid, user["username"], f.get("note"))
                    q = {"ok": f"Declined {len(out['declined'])} date(s)."}
                else:
                    raise rooms.RoomError("Choose Approve or Decline.")
            except rooms.RoomError as e:
                q = {"err": str(e)}
        finally:
            conn.close()
        return RedirectResponse("/approvals?" + urlencode(q) + "&queue=rooms#rooms", status_code=303)

    return router
