"""Signed-in meal requests and the Administrative Section's order queue."""
from datetime import date, timedelta
from urllib.parse import parse_qs

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

import meals
import rooms
import rooms_meals as rm


def _my_request(record, today, *, section_member):
    """Project either kind of owned request onto one list without changing its workflow."""
    room = record.get("reservation")
    source = room or record
    lines = record["wanted"] if room else record["items"]
    states = {line["status"] for line in lines}
    active = not room or room["status"] in ("requested", "approved")
    day = date.fromisoformat(source["day"])
    if source["status"] == "withdrawn":
        group = "withdrawn"
    elif states == {"delivered"}:
        group = "completed"
    elif active and day >= today and (not states or states & {"pending", "requested"}):
        group = "upcoming"
    else:
        # A past date or a cancellation is not evidence of delivery.
        group = "other"

    editable = bool(room and active and not rooms.meal_request_reason(day, today)
                    and (section_member or not record["locked"]))
    return {
        "ref": source["ref_code"], "title": record["title"], "date": day,
        "venue": "Conference room" if room else record["venue"], "pax": record["pax"],
        "url": f"/rooms/meals/{source['id']}" if room else f"/meals/{source['id']}",
        "room_status": room["status"] if room else None, "editable": editable,
        "withdrawable": not room and group == "upcoming",
        "group": group, "items": sorted(lines, key=lambda line: line["deliver_at"]),
        "ordered": "requested" in states,
        "supplier_followup": group == "withdrawn" and not room and any(
            "supplier" in (line["status_note"] or "") for line in lines),
    }


def make_router(templates, get_conn, today_local):
    router = APIRouter()

    async def posted(request):
        return {k: v[0].strip() for k, v in parse_qs((await request.body()).decode(), keep_blank_values=True).items()}

    def render(request, template, conn, **ctx):
        status = ctx.pop("status_code", 200)
        if "meal_admin" not in ctx:
            ctx["meal_admin"] = rooms.is_room_admin(conn, request.state.user)
        return templates.TemplateResponse(request, template, {
            "nav_active": "rooms_meals" if request.url.path == "/meals" else
                          "rooms_meals_mine" if request.url.path == "/meals/new" else "meals_mine", "show_scope": False,
            "meal_types": rm.MEALS,
            "meal_labels": rm.LABEL, "status_labels": meals.STATUS_LABEL, "status_badges": rm.STATUS_BADGE,
            "today": today_local(), "meal_user_id": request.state.user["id"], **ctx,
        }, status_code=status)

    def forbidden(request, conn):
        return render(request, "forbidden.html", conn, capability="meal requests", status_code=403)

    @router.get("/meals/mine")
    def mine(request: Request):
        conn = get_conn()
        try:
            user = request.state.user
            today = today_local()
            owned = meals.list_requests(conn, user_id=user["id"])
            for (rid,) in conn.execute("SELECT m.reservation_id FROM room_meal m JOIN room_reservation r "
                                      "ON r.id=m.reservation_id WHERE r.requester_user_id=?", (user["id"],)).fetchall():
                form = rm.get_form(conn, rid)
                if form:
                    owned.append(form)
            member = rooms.is_room_admin(conn, user)
            cards = [_my_request(r, today, section_member=member) for r in owned]
            counts = dict(all=len(cards), upcoming=0, completed=0, withdrawn=0, other=0)
            for card in cards:
                counts[card["group"]] += 1
            selected = request.query_params.get("status", "all")
            if selected not in counts:
                selected = "all"
            if selected != "all":
                cards = [c for c in cards if c["group"] == selected]
            cards.sort(key=lambda c: (c["group"] != "upcoming",
                                      c["date"].toordinal() * (1 if c["group"] == "upcoming" else -1),
                                      c["ref"]))
            return render(request, "meals_mine.html", conn, cards=cards, counts=counts, selected=selected,
                          meal_admin=member)
        finally:
            conn.close()

    def new_form(request, conn, fields, error=None):
        earliest = today_local() + timedelta(days=rooms.MEAL_LEAD_DAYS)
        return render(request, "meals_new.html", conn, f=fields, err=str(error) if error else "",
                      invalid=error.field if error else None, status_code=400 if error else 200,
                      earliest=earliest, lead_days=rooms.MEAL_LEAD_DAYS,
                      times=rm.DEFAULT_TIME, first_time=rm.EARLIEST, last_time=rm.LATEST)

    @router.get("/meals/new")
    def new(request: Request):
        conn = get_conn()
        try:
            return new_form(request, conn, {})
        finally:
            conn.close()

    @router.post("/meals/new")
    async def create(request: Request):
        f = await posted(request)
        conn = get_conn()
        try:
            try:
                record = meals.create(conn, request.state.user, title=f.get("title"), day=f.get("day"), venue=f.get("venue"),
                                      pax=f.get("pax"), special_request=f.get("special"),
                                      wanted={m for m, _ in rm.MEALS if f.get(f"want_{m}") == "1"},
                                      times={m: f.get(f"time_{m}") for m, _ in rm.MEALS}, today=today_local())
            except meals.MealError as e:
                return new_form(request, conn, f, e)
            return RedirectResponse(f"/meals/{record['id']}", status_code=303)
        finally:
            conn.close()

    @router.get("/meals")
    def queue(request: Request):
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, request.state.user):
                return forbidden(request, conn)
            today = today_local()
            records = meals.list_requests(conn)
            records.extend(rm.list_for_admin(conn, "0001-01-01", "9999-12-31", show="all", include_unapproved=True))
            queue = _meal_queue(records, today, request.query_params)
            return render(request, "meals_queue.html", conn, today=today, **queue)
        finally:
            conn.close()

    def detail_page(request, conn, record, *, err="", draft=None):
        from collections import Counter

        counts = Counter(i["status"] for i in record["items"])
        return render(request, "meals_detail.html", conn, r=record, moves=rm.MOVES,
                      activity_date=rooms.queue_when(record), counts=counts,
                      err=err, draft=draft or {}, status_code=400 if err else 200)

    @router.get("/meals/{rid}")
    def detail(request: Request, rid: int):
        conn = get_conn()
        try:
            record = meals.get(conn, rid)
            if not record or not (record["requester_user_id"] == request.state.user["id"] or
                                  rooms.is_room_admin(conn, request.state.user)):
                return forbidden(request, conn)
            return detail_page(request, conn, record)
        finally:
            conn.close()

    @router.post("/meals/{rid}/tag")
    async def tag(request: Request, rid: int):
        f = await posted(request)
        conn = get_conn()
        try:
            if not rooms.is_room_admin(conn, request.state.user):
                return forbidden(request, conn)
            record = meals.get(conn, rid)
            if not record:
                return forbidden(request, conn)
            try:
                meals.tag(conn, rid, f.get("meal"), f.get("status"), request.state.user, f.get("note"), today=today_local())
            except meals.MealError as e:
                # A concurrent update may have changed the available choices.
                current = meals.get(conn, rid)
                if not current:
                    return forbidden(request, conn)
                return detail_page(request, conn, current, err=str(e), draft=f)
            return RedirectResponse(f"/meals/{rid}", status_code=303)
        finally:
            conn.close()

    @router.post("/meals/{rid}/withdraw")
    async def withdraw(request: Request, rid: int):
        conn = get_conn()
        try:
            record = meals.get(conn, rid)
            if not record or record["requester_user_id"] != request.state.user["id"]:
                return forbidden(request, conn)
            meals.withdraw(conn, rid, request.state.user)
            return RedirectResponse(f"/meals/{rid}", status_code=303)
        finally:
            conn.close()

    return router


def _meal_queue(records, today, params):
    """Filter requests, counting a mixed order once in each applicable view."""
    from datetime import date

    query = params.get("q", "").strip()[:240]
    terms = query.casefold().split()
    counts = {"all": 0, "order": 0, "delivery": 0, "withdrawn": 0}
    selected = params.get("status", "all")
    if selected not in counts:
        selected = "all"
    cards = []
    for record in records:
        room = record.get("reservation")
        source = room or record
        day = date.fromisoformat(source["day"])
        venue = "Conference room" if room else record["venue"]
        fields = (source["ref_code"], record["title"], venue, record["requester_name"], source["day"])
        if terms:
            text = " ".join(fields).casefold()
            if not all(term in text for term in terms):
                continue

        lines = sorted(record["wanted"] if room else record["items"], key=lambda i: i["deliver_at"])
        active = source["status"] == ("approved" if room else "submitted")
        states = {line["status"] for line in lines}
        groups = {"all"}
        if source["status"] == "withdrawn":
            groups.add("withdrawn")
        if active and day >= today and "pending" in states:
            groups.add("order")
        if active and day <= today and "requested" in states:
            groups.add("delivery")
        for group in groups:
            counts[group] += 1
        if selected not in groups:
            continue

        cards.append({
            "ref": source["ref_code"], "title": record["title"], "day": day,
            "when": rooms.queue_when(source), "venue": venue, "pax": record["pax"],
            "requester": record["requester_name"], "lines": lines,
            "room_id": room["id"] if room else None, "status": source["status"],
            "url": f"/rooms/meals/{room['id']}" if room else f"/meals/{record['id']}",
            "supplier": [rm.LABEL[i["meal"]] for i in lines if not room and "withdrawn" in groups
                         and i["status"] == "cancelled" and i["status_note"] == meals.WITHDRAWN_ORDER_NOTE],
        })

    # Upcoming activities first. Keep past requests available, most recent first.
    cards.sort(key=lambda c: (c["day"] < today, abs((c["day"] - today).days),
                              c["lines"][0]["deliver_at"] if c["lines"] else "", c["ref"]))
    return dict(cards=cards, counts=counts, selected=selected, query=query, has_requests=bool(records))
