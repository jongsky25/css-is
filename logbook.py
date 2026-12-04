"""Monthly scanned logbook (Spot Feedback #230, docs/LOGBOOK_PLAN.md).

Each month has one Google Drive folder, in the documents relay's root under "Logbook", and one Admin Unit
member assigned to scan that month's logbook into it (for example with an iPhone's document scanner, saving
straight to Google Drive). Every signed-in account sees the list of months; every office account can open
the folders. The scans stay in Drive: this module keeps only the month, who is assigned, the folder link
and who marked the month scanned."""
from __future__ import annotations

import calendar
import re
from datetime import date

import auth
import rooms
import storage as st
import tzutil as tz

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
AHEAD = 2           # months after the current one that can already be assigned
REMIND_FROM_DAY = 25


class LogbookError(ValueError):
    pass


def _rows(conn, sql, args=()):
    cur = conn.execute(sql, args)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def month_of(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def shift(month: str, n: int) -> str:
    y, m = int(month[:4]), int(month[5:7]) - 1 + n
    return f"{y + m // 12:04d}-{m % 12 + 1:02d}"


def label(month: str) -> str:
    return f"{calendar.month_name[int(month[5:7])]} {month[:4]}"


def folder_name(month: str) -> str:
    """What the Drive folder is called: sorts by date and reads well, e.g. "2026-12 December"."""
    return f"{month} {calendar.month_name[int(month[5:7])]}"


def may_manage(conn, user) -> bool:
    """Admin Unit members and Administrators assign the person and make the folders."""
    return bool(user) and (rooms.is_room_admin(conn, user) or auth.can(user.get("role") or "", "operate"))


def members(conn):
    """Who can be assigned: every active member of the Administrative Section (owner decision, Dec 4, 2026)."""
    return _rows(conn, f"""SELECT a.id, COALESCE(NULLIF(rp.name,''), a.username) AS name, a.username,
                                  rp.email AS email
                           FROM admin_user a JOIN resource_person rp ON rp.id=a.rp_id AND rp.is_internal=1
                                AND rp.archived_at IS NULL
                           JOIN org_unit ou ON ou.id=rp.org_unit_id
                           WHERE a.active=1 AND {rooms._ADMIN_UNIT_SQL}
                           ORDER BY name COLLATE NOCASE""")


def get(conn, month: str):
    found = _rows(conn, """SELECT l.*, COALESCE(NULLIF(rp.name,''), a.username) AS assignee_name,
                                  COALESCE(NULLIF(sp.name,''), s.username) AS scanned_name
                           FROM logbook_month l
                           LEFT JOIN admin_user a ON a.id=l.assignee_id LEFT JOIN resource_person rp ON rp.id=a.rp_id
                           LEFT JOIN admin_user s ON s.id=l.scanned_by LEFT JOIN resource_person sp ON sp.id=s.rp_id
                           WHERE l.month=?""", (month,))
    return found[0] if found else None


def check_month(month: str, today: date) -> str:
    month = (month or "").strip()
    if not MONTH_RE.match(month):
        raise LogbookError("That month is not valid.")
    if month > shift(month_of(today), AHEAD):
        raise LogbookError(f"Months can be assigned up to {AHEAD} months ahead.")
    return month


def listing(conn, today: date):
    """Every month that has a row, plus the current month and the next AHEAD months, newest first."""
    saved = {r["month"]: r for r in _rows(conn, "SELECT month FROM logbook_month")}
    current = month_of(today)
    months = set(saved) | {shift(current, i) for i in range(AHEAD + 1)}
    out = []
    for m in sorted(months, reverse=True):
        row = get(conn, m) or {"month": m}
        row["label"] = label(m)
        row["is_current"] = m == current
        row["is_future"] = m > current
        if row.get("scanned_at"):
            row["state"] = "scanned"
        elif row.get("assignee_id"):
            row["state"] = "waiting" if m <= current else "assigned"
        else:
            row["state"] = "unassigned"
        out.append(row)
    return out


def assign(conn, month: str, assignee_id: int, by_id: int):
    if assignee_id not in {m["id"] for m in members(conn)}:
        raise LogbookError("Choose a member of the Admin Unit.")
    now = tz.now_iso()
    conn.execute("""INSERT INTO logbook_month(month, assignee_id, assigned_by, assigned_at) VALUES (?,?,?,?)
                    ON CONFLICT(month) DO UPDATE SET assignee_id=excluded.assignee_id,
                        assigned_by=excluded.assigned_by, assigned_at=excluded.assigned_at""",
                 (month, assignee_id, by_id, now))
    conn.commit()
    return get(conn, month)


def save_folder(conn, month: str, folder_id: str, url: str):
    conn.execute("""INSERT INTO logbook_month(month, folder_id, folder_url) VALUES (?,?,?)
                    ON CONFLICT(month) DO UPDATE SET folder_id=excluded.folder_id, folder_url=excluded.folder_url""",
                 (month, folder_id, url))
    conn.commit()


def may_mark(conn, user, row) -> bool:
    return bool(row) and (row.get("assignee_id") == user.get("id") or may_manage(conn, user))


def mark_scanned(conn, month: str, user_id: int, scanned=True):
    if scanned:
        conn.execute("UPDATE logbook_month SET scanned_at=?, scanned_by=? WHERE month=?", (tz.now_iso(), user_id, month))
    else:
        conn.execute("UPDATE logbook_month SET scanned_at=NULL, scanned_by=NULL WHERE month=?", (month,))
    conn.commit()


def access_lists(conn, assignee_id):
    """(editors, readers) for the relay: the assignee and the Admin Unit can add scans; every office account views."""
    import advisory_new
    by_id = {m["id"]: m for m in members(conn)}
    editors = []
    for m in ([by_id[assignee_id]] if assignee_id in by_id else []) + list(by_id.values()):
        a = advisory_new._address({"email": m.get("email"), "username": m.get("username")})
        if a and a not in editors:
            editors.append(a)
    return editors, advisory_new.everyone(conn)


def bell_rows(conn, user_id, today: date):
    """The assignee is reminded from the 25th of their month, and about any earlier month still not scanned."""
    current = month_of(today)
    due = _rows(conn, "SELECT month FROM logbook_month WHERE assignee_id=? AND scanned_at IS NULL AND month<=? "
                      "ORDER BY month", (user_id, current))
    out = []
    for r in due:
        if r["month"] == current and today.day < REMIND_FROM_DAY:
            continue
        out.append({"text": f"Scan the logbook for {label(r['month'])}", "url": "/logbook", "count": 1})
    return out
