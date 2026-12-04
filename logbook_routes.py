"""Pages for the monthly scanned logbook (logbook.py, docs/LOGBOOK_PLAN.md)."""
from __future__ import annotations

import os
from urllib.parse import parse_qs, quote

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

import gdocs_relay
import logbook
import storage as st


def make_router(templates, get_conn, today_local, *, audit):
    router = APIRouter()

    async def _posted(request):
        raw = parse_qs((await request.body()).decode("utf-8"), keep_blank_values=True)
        return {k: (v[0] if v else "").strip() for k, v in raw.items()}

    def _same_origin(request) -> bool:
        from request_security import same_origin_write
        canonical = os.environ.get("CSS_BASE_URL")
        if not canonical and os.environ.get("SPACE_HOST"):
            canonical = "https://" + os.environ["SPACE_HOST"]
        return same_origin_write(request, canonical)

    def _forbidden(request, why):
        return templates.TemplateResponse(request, "forbidden.html", {"capability": why, "show_scope": False},
                                          status_code=403)

    def _go(msg=None, err=None):
        q = f"?ok={quote(msg[:200])}" if msg else (f"?err={quote(err[:200])}" if err else "")
        return RedirectResponse("/logbook" + q, status_code=303)

    def _relay_ready(conn) -> bool:
        try:
            v = int(st.get_setting(conn, "travel.relay_version", "0") or 0)
        except ValueError:
            v = 0
        return gdocs_relay.configured() and v >= gdocs_relay.LOGBOOK_VERSION

    def _make_folder(conn, month, assignee_id):
        """Ask the relay for the month's folder and record it. Returns an error message, or None."""
        if not _relay_ready(conn):
            return ("Saved. The Drive folder will be made once the Google script is updated to version 5 "
                    "(Travel filing settings, Test the relay).")
        editors, readers = logbook.access_lists(conn, assignee_id)
        res = gdocs_relay.get_relay().logbook_folder(month=month, name=logbook.folder_name(month),
                                                     editors=editors, readers=readers)
        if not res.ok:
            return "Saved, but the Drive folder was not made: " + gdocs_relay.describe(res.error)
        logbook.save_folder(conn, month, str(res.data.get("folder_id") or ""), str(res.data.get("url") or ""))
        return None

    @router.get("/logbook", response_class=HTMLResponse)
    def logbook_page(request: Request):
        user = request.state.user
        conn = get_conn()
        try:
            q = dict(request.query_params)
            manage = logbook.may_manage(conn, user)
            return templates.TemplateResponse(request, "logbook.html", {
                "nav_active": "logbook", "months": logbook.listing(conn, today_local()),
                "manage": manage, "members": logbook.members(conn) if manage else [],
                "relay_ready": _relay_ready(conn), "me": user["id"],
                "msg": (q.get("ok") or "")[:200] or None, "err": (q.get("err") or "")[:200] or None},
                headers={"Cache-Control": "no-store"})
        finally:
            conn.close()

    @router.post("/logbook/{month}/assign")
    async def logbook_assign(request: Request, month: str):
        if not _same_origin(request):
            return _forbidden(request, "this request (it came from another site)")
        f = await _posted(request)
        user = request.state.user
        conn = get_conn()
        try:
            if not logbook.may_manage(conn, user):
                return _forbidden(request, "assigning the logbook (Admin Unit only)")
            try:
                month = logbook.check_month(month, today_local())
                assignee = int(f.get("assignee_id") or 0)
                row = logbook.assign(conn, month, assignee, user["id"])
            except (ValueError, logbook.LogbookError) as e:
                return _go(err=str(e) if isinstance(e, logbook.LogbookError) else "Choose a member of the Admin Unit.")
            audit(request, conn, "logbook_assigned", target_type="logbook_month", target_id=month,
                  summary=f"assigned {row['assignee_name']} to scan the logbook for {logbook.label(month)}")
            problem = _make_folder(conn, month, assignee)
            if problem:
                return _go(err=problem)
            return _go(msg=f"{row['assignee_name']} will scan the logbook for {logbook.label(month)}. "
                           "The Drive folder is ready.")
        finally:
            conn.close()

    @router.post("/logbook/{month}/folder")
    async def logbook_folder(request: Request, month: str):
        """Make the folder again (or for the first time once the script is updated), and refresh its access."""
        if not _same_origin(request):
            return _forbidden(request, "this request (it came from another site)")
        user = request.state.user
        conn = get_conn()
        try:
            if not logbook.may_manage(conn, user):
                return _forbidden(request, "the logbook folders (Admin Unit only)")
            try:
                month = logbook.check_month(month, today_local())
            except logbook.LogbookError as e:
                return _go(err=str(e))
            row = logbook.get(conn, month) or {}
            problem = _make_folder(conn, month, row.get("assignee_id"))
            audit(request, conn, "logbook_folder", target_type="logbook_month", target_id=month,
                  summary=f"made or refreshed the logbook folder for {logbook.label(month)}"
                          + (" (failed)" if problem else ""))
            return _go(err=problem) if problem else _go(msg=f"The folder for {logbook.label(month)} is ready.")
        finally:
            conn.close()

    @router.post("/logbook/{month}/scanned")
    async def logbook_scanned(request: Request, month: str):
        if not _same_origin(request):
            return _forbidden(request, "this request (it came from another site)")
        f = await _posted(request)
        user = request.state.user
        conn = get_conn()
        try:
            row = logbook.get(conn, month) if logbook.MONTH_RE.match(month or "") else None
            if not row or not logbook.may_mark(conn, user, row):
                return _forbidden(request, "marking the logbook scanned (the assigned person or the Admin Unit)")
            undo = f.get("undo") == "1"
            logbook.mark_scanned(conn, month, user["id"], scanned=not undo)
            audit(request, conn, "logbook_scanned", target_type="logbook_month", target_id=month,
                  summary=("removed the scanned mark for " if undo else "marked scanned the logbook for ")
                          + logbook.label(month))
            return _go(msg=(f"{logbook.label(month)}: scanned mark removed." if undo
                            else f"{logbook.label(month)} marked scanned. Thank you."))
        finally:
            conn.close()

    return router
