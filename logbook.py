"""Monthly scanned logbook (Spot Feedback #230, docs/LOGBOOK_PLAN.md).

Each month has one Google Drive folder, in the documents relay's root under "Logbook". One standing list of
Admin Unit members (one or more people, owner request Dec 5, 2026; it replaced the per-month assignee) scans
the logbook into it (for example with an iPhone's document scanner, saving straight to Google Drive). Every
signed-in account sees the list of months; every office account can open the folders. The scans stay in
Drive: this module keeps only the month, the folder link and who marked the month scanned."""
from __future__ import annotations

import calendar
import json
import re
from datetime import date

import auth
import rooms
import storage as st
import tzutil as tz

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
AHEAD = 2           # months after the current one whose folder can already be made
SCANNERS_KEY = "logbook.scanners"   # JSON list of admin_user ids: who scans the logbook every month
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
        raise LogbookError(f"Folders can be made up to {AHEAD} months ahead.")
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
        else:
            row["state"] = "waiting" if m <= current else "ahead"
        out.append(row)
    return out


def scanners(conn):
    """The people who scan the logbook (active Admin Unit members only), as [{id, name, ...}].

    Until the list is first saved, it starts from whoever was assigned to the current or a later month
    under the old one-person-per-month assignment, so nobody already assigned is lost."""
    raw = st.get_setting(conn, SCANNERS_KEY)
    if raw is None:
        ids = [r["assignee_id"] for r in _rows(conn, "SELECT DISTINCT assignee_id FROM logbook_month "
                                                     "WHERE assignee_id IS NOT NULL AND month>=? ORDER BY month",
                                               (month_of(tz.today_local()),))]
    else:
        try:
            ids = [int(i) for i in json.loads(raw)]
        except (ValueError, TypeError):
            ids = []
    by_id = {m["id"]: m for m in members(conn)}
    return [by_id[i] for i in dict.fromkeys(ids) if i in by_id]


def scanner_ids(conn) -> set:
    return {m["id"] for m in scanners(conn)}


def set_scanners(conn, ids):
    ids = list(dict.fromkeys(int(i) for i in ids))
    if not ids:
        raise LogbookError("Choose at least one person.")
    allowed = {m["id"] for m in members(conn)}
    if any(i not in allowed for i in ids):
        raise LogbookError("Choose members of the Admin Unit.")
    st.set_setting(conn, SCANNERS_KEY, json.dumps(ids))
    if st.get_setting(conn, SCANNERS_KEY + "_since") is None:
        st.set_setting(conn, SCANNERS_KEY + "_since", month_of(tz.today_local()))
    conn.commit()
    return scanners(conn)


def save_folder(conn, month: str, folder_id: str, url: str):
    conn.execute("""INSERT INTO logbook_month(month, folder_id, folder_url) VALUES (?,?,?)
                    ON CONFLICT(month) DO UPDATE SET folder_id=excluded.folder_id, folder_url=excluded.folder_url""",
                 (month, folder_id, url))
    conn.commit()


def may_mark(conn, user) -> bool:
    return bool(user) and (user.get("id") in scanner_ids(conn) or may_manage(conn, user))


def mark_scanned(conn, month: str, user_id: int, scanned=True):
    if scanned:
        conn.execute("""INSERT INTO logbook_month(month, scanned_at, scanned_by) VALUES (?,?,?)
                        ON CONFLICT(month) DO UPDATE SET scanned_at=excluded.scanned_at,
                            scanned_by=excluded.scanned_by""", (month, tz.now_iso(), user_id))
    else:
        conn.execute("UPDATE logbook_month SET scanned_at=NULL, scanned_by=NULL WHERE month=?", (month,))
    conn.commit()


def access_lists(conn):
    """(editors, readers) for the relay: the scanners and the Admin Unit can add scans; every office account views."""
    import advisory_new
    editors = []
    for m in scanners(conn) + members(conn):
        a = advisory_new._address({"email": m.get("email"), "username": m.get("username")})
        if a and a not in editors:
            editors.append(a)
    return editors, advisory_new.everyone(conn)


def bell_rows(conn, user_id, today: date):
    """Each scanner is reminded from the 25th of the month, and about any earlier month (since the list was
    set, or with a folder) still not scanned, until one of them marks it scanned."""
    if user_id not in scanner_ids(conn):
        return []
    current = month_of(today)
    since = st.get_setting(conn, SCANNERS_KEY + "_since") or current
    done = {r["month"] for r in _rows(conn, "SELECT month FROM logbook_month WHERE scanned_at IS NOT NULL")}
    due = {r["month"] for r in _rows(conn, "SELECT month FROM logbook_month WHERE month<=?", (current,))}
    m = since
    while m <= current:
        due.add(m)
        m = shift(m, 1)
    out = []
    for m in sorted(due - done):
        if m == current and today.day < REMIND_FROM_DAY:
            continue
        out.append({"text": f"Scan the logbook for {label(m)}", "url": "/logbook", "count": 1})
    return out
