"""Storage, numbering and defaults for an activity's public advisory (the poster itself is drawn by advisory.py).

An advisory belongs to one activity (link tree). It starts from the activity's own details, so a manager edits a
ready draft instead of typing a poster: the headline and body come from the title, dates and venue; the table comes
from the link tree's resource links and the registration window; the QR code points at the link tree.

The advisory number is `YYYY-MMDD-NNN` (reservation date, then the day's running count). It is allocated once, when the
advisory is first saved, and never changes; editing raises the revision. A database unique key on (date, count)
means two managers saving at the same moment cannot receive the same number.

Nothing here reads attendees or any personal data. Who may manage an activity is decided by the routes."""
from __future__ import annotations

import json
from datetime import datetime

import advisory
import certificate as cert
import storage as st
import tzutil as tz

CONTACT = ("contact_name", "contact_phone", "contact_email")
DEFAULT_EMAIL = "blhsd@doh.gov.ph"
_SETTING = "advisory.default_{}"                       # the last contact used, offered on the next advisory
COLUMNS = ("headline", "attention", "body", "rows_json", "qr_url") + CONTACT


def format_number(day, seq: int) -> str:
    return f"{day.year}-{day.month:02d}{day.day:02d}-{seq:03d}"


def next_sequence(conn, day):
    prefix = format_number(day, 0)[:-3]
    numbers = conn.execute("""
        SELECT number FROM advisory_record WHERE number LIKE ?
        UNION ALL SELECT number FROM advisory_retired WHERE number LIKE ?
    """, (prefix + '%', prefix + '%'))
    legacy = conn.execute('SELECT COALESCE(MAX(seq),0) FROM event_advisory WHERE seq_date=?',
                          (day.isoformat(),)).fetchone()[0]
    return max([legacy] + [int(number[len(prefix):]) for (number,) in numbers
                           if number[len(prefix):].isdigit()]) + 1


def _row(conn, event_id):
    cur = conn.execute("SELECT * FROM event_advisory WHERE event_id=?", (event_id,))
    r = cur.fetchone()
    if not r:
        return None
    out = dict(zip([c[0] for c in cur.description], r))
    try:
        out["rows"] = [tuple(x) for x in json.loads(out.pop("rows_json") or "[]")]
    except ValueError:
        out["rows"] = []
    out["published"] = bool(out["published"])
    return out


def get(conn, event_id):
    """The saved advisory as a dict (rows as (label, value) pairs), or None."""
    return _row(conn, event_id)


def public_summary(conn, event_id):
    """What the public link tree needs, only when the advisory is published: number, headline and revision."""
    import advisory_workflow, advisory_distribution
    managed=advisory_workflow.for_event(conn,event_id)
    if managed:
        public=conn.execute('SELECT issue_id FROM advisory_publication WHERE advisory_id=?',(managed['id'],)).fetchone()
        if public is not None:
            if not public[0]:return None
            issue=advisory_distribution.rows(conn,'SELECT * FROM advisory_issue WHERE id=?',(public[0],))[0]
            if not advisory_distribution.live(conn,issue) or issue['audience']=='internal':return None
            payload=conn.execute('SELECT payload_json FROM advisory_revision WHERE id=?',(issue['revision_id'],)).fetchone()[0]
            return {'number':managed['number'],'headline':json.loads(payload)['content']['headline'],'revision':issue['revision_id']}
    a = _row(conn, event_id)
    if not a or not a["published"]:
        return None
    return {"number": a["number"], "headline": a["headline"], "revision": a["revision"]}


def _deadline_text(close_at):
    """'Nov 20, 12:00 NN' from an ISO datetime, or '' when there is none."""
    try:
        d = datetime.fromisoformat(str(close_at).strip()[:19])
    except ValueError:
        return ""
    hour = d.strftime("%I:%M").lstrip("0")
    suffix = "NN" if (d.hour, d.minute) == (12, 0) else d.strftime("%p")
    return f"{d.strftime('%b')} {d.day}, {hour} {suffix}"


def dates_text(ev) -> str:
    return cert._long_date_range(cert._parse_date(ev.get("event_date")), cert._parse_date(ev.get("end_date"))).replace("–", "-")


def defaults(conn, ev, qr_url: str) -> dict:
    """A first draft from the activity's link-tree details. Every field stays editable."""
    title = (ev.get("title") or "").strip()
    when = dates_text(ev)
    venue = (ev.get("venue") or "").strip()
    online = (ev.get("modality") or "f2f") == "online"
    place = f", {'via' if online else 'at'} {venue}" if venue else ""
    headline = f"{title} on {when}" if when else title
    body = (f"We are pleased to announce **{title}**" + (f" happening on **{when}**" if when else "") + place + ". "
            "Please see the important deadlines and links below.")
    rows = []
    if st.get_event_forms(conn, ev["id"]):
        window = st.get_event_window(conn, ev["id"]) or {}
        due = _deadline_text(window.get("close_at"))
        rows.append((f"Registration{f' (Due {due})' if due else ''}", qr_url))
    for link in st.list_event_links(conn, ev["id"]):
        if not link["visible_after_done"] and link["url"]:
            rows.append((link["label"], link["url"]))
    out = {"headline": headline, "attention": "", "body": body, "rows": rows[:advisory.MAX_ROWS], "qr_url": qr_url}
    for key in CONTACT:
        saved = st.get_setting(conn, _SETTING.format(key), "")
        out[key] = saved or (DEFAULT_EMAIL if key == "contact_email" else "")
    return out


def poster_fields(stored: dict, number: str) -> dict:
    """The dict advisory.py draws, from a stored advisory or a form."""
    out = {k: stored.get(k, "") for k in ("headline", "attention", "body", "qr_url") + CONTACT}
    out["rows"] = stored.get("rows") or []
    out["number"] = number
    out["link_text"] = stored.get("qr_url", "")
    return out


def validate(fields: dict, number: str = "2026-0101-001") -> str:
    """'' when the advisory is acceptable, otherwise a plain sentence for the person editing it."""
    clean = advisory.normalise(poster_fields(fields, number))
    if not clean["headline"]:
        return "Add a headline."
    if not clean["contact_name"]:
        return "Add a contact person for queries."
    try:
        advisory.render_png(poster_fields(fields, number), 0.25)
    except advisory.AdvisoryTooLong as e:
        return str(e)
    return ""


def save(conn, ev, fields: dict, user: dict, *, today=None) -> dict:
    """Compatibility wrapper; managed drafts use the transactional workflow service."""
    from documents_storage import transaction
    with transaction(conn):
        return save_in_transaction(conn, ev, fields, user, today=today)


def save_in_transaction(conn, ev, fields: dict, user: dict, *, today=None, remember_contact=True) -> dict:
    if not conn.in_transaction:
        raise RuntimeError("Advisory saving requires a caller transaction")
    import advisory_workflow
    if advisory_workflow.for_event(conn, ev['id']):
        raise ValueError("Open the private advisory draft to edit this advisory.")
    clean = advisory.normalise(poster_fields(fields, "-"))
    now, who = tz.now_iso(), (user or {}).get("username")
    values = {"headline": clean["headline"], "attention": clean["attention"], "body": clean["body"],
              "rows_json": json.dumps(clean["rows"]), "qr_url": clean["qr_url"],
              **{k: clean[k] for k in CONTACT}}
    existing = _row(conn, ev["id"])
    if existing:
        changed = any(existing.get(k if k != "rows_json" else "rows") != (v if k != "rows_json" else [tuple(r) for r in clean["rows"]])
                      for k, v in values.items())
        if changed:
            conn.execute("UPDATE event_advisory SET " + ", ".join(f"{k}=?" for k in values) +
                         ", revision=revision+1, updated_by=?, updated_at=? WHERE event_id=?",
                         (*values.values(), who, now, ev["id"]))
    else:
        day = today or tz.today_local()
        seq = next_sequence(conn, day)
        conn.execute("INSERT INTO event_advisory(event_id, number, seq_date, seq, " + ", ".join(values) +
                     ", created_by, created_at, updated_by, updated_at) VALUES (?,?,?,?," +
                     ",".join("?" * len(values)) + ",?,?,?,?)",
                     (ev["id"], format_number(day, seq), day.isoformat(), seq, *values.values(), who, now, who, now))
    for key in CONTACT:
        if remember_contact and clean[key]:
            conn.execute("INSERT INTO app_setting(key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                         (_SETTING.format(key), clean[key]))
    return _row(conn, ev["id"])


def set_published(conn, event_id, published: bool) -> bool:
    """Show or withdraw the advisory on the public link tree. False when there is no saved advisory yet."""
    import advisory_workflow
    if advisory_workflow.for_event(conn, event_id):
        raise ValueError("Managed advisory publication is not available yet.")
    cur = conn.execute("UPDATE event_advisory SET published=?, published_at=CASE WHEN ? THEN ? ELSE published_at END "
                       "WHERE event_id=?", (1 if published else 0, 1 if published else 0, tz.now_iso(), event_id))
    conn.commit()
    return cur.rowcount > 0
