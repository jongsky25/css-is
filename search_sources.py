"""Record sources for /api/search.

Each source is a dict

    {"key": str, "section": str, "scopes": {"all", "css", ...},
     "run": run(conn, user, terms, ctx) -> list[row]}

and a row is the shape window.SEARCH_INDEX already uses:
{title, hint, url, section, kw}.

`ctx` carries what a source needs from app.py as callables/values — `get_atoms`,
`view_memo`, `humandate`, `is_chief`, `today` — so this module never imports
`app` (same pattern as office_connect.team_view_data).

`run_sources` is the one loop: it picks the sources for the requested scope,
isolates each in try/except (one broken source never breaks search), caps each
section and the whole response.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta

import dashboard_insights as di
import office_calendar as oc
import office_connect as oconn
import rooms
import storage as st
import search_office
import search_typo
import tours

log = logging.getLogger("search_sources")

SECTION_CAP = 5
TOTAL_CAP = 30
SCOPES = ("all", "css")
FULL_SECTION_CAP = 20

# A category narrows the current scope. It can never add sources to it.
CATEGORIES = {
    "all": ("All results", None),
    "pages": ("Pages", ()),
    "people": ("People", ("people", "colleagues")),
    "documents": ("Documents", ("documents", "inbox", "for_me")),
    "calendar": ("Calendar", ("calendar",)),
    "work": ("My items", ("todo", "requests", "room")),
    "my_work": ("My work", ("shared_work",)),
    "travel": ("Travel", ("travel",)),
    "supplies": ("Supplies", ("catalog", "supply_requests")),
    "meals": ("Meals", ("meals",)),
    "approvals": ("Approvals", ("approvals",)),
    "activities": ("Activities", ("activities",)),
    "help": ("Help", ("help",)),
}


def category_options(scope):
    return {key: label for key, (label, _) in CATEGORIES.items()
            if scope != "css" or key in ("all", "pages", "people", "activities")}


def source_selected(ctx, key):
    if ctx.get("rule") and key not in ctx["rule"].sources:
        return False
    selected = CATEGORIES[ctx.get("category", "all")][1]
    return selected is None or key in selected


def _limit(ctx):
    # Fetch one extra authorized row to flag a full section on /search.
    return FULL_SECTION_CAP + 1 if ctx.get("full") else SECTION_CAP


def _window(ctx):
    offset = ctx.get("offset", 0)
    return slice(offset, offset + _limit(ctx))


def match_strength(row, query):
    """Whole reference, exact name/phrase, then title prefix. See search.js."""
    if not query or row.get("match") == "close":
        return 0
    reference = row.get("reference") or (row["hint"] if row["section"] == "Documents" else "")
    if reference.lower() == query:
        return 3
    title = row["title"].lower()
    if title == query or query in row.get("aliases", ()):
        return 2
    return int(len(query) >= 2 and title.startswith(query))


def group_results(rows, query):
    """Promote a unique strongest match and preserve each source's ordering."""
    groups, seen = {}, set()
    best, highest = None, 0
    for row in rows:
        # Requests and bookings share a landing page but carry distinct dates.
        key = row["url"]
        if row["section"] == "My requests" or (key == "/rooms/mine" and "mod" not in row):
            key = (key, row["title"], row["hint"])
        if key in seen:
            continue
        seen.add(key)
        group = "Pages" if "mod" in row else row["section"]
        groups.setdefault(group, []).append(row)
        value = match_strength(row, query)
        if value > highest:
            best, highest = (group, row), value
        elif value == highest:
            best = None
    if best:
        group, row = best
        groups[group].remove(row)
        groups = {"Best match": [row], **groups}
    return groups


def _like_where(terms, cols):
    """(clause, params) — AND across terms, OR across columns, LIKE match."""
    parts, params = [], []
    for t in terms:
        parts.append("(" + " OR ".join(f"lower(COALESCE({c},'')) LIKE ?" for c in cols) + ")")
        params.extend(f"%{t}%" for _ in cols)
    return " AND ".join(parts), params


def _activities(conn, user, terms, ctx):
    # Search the SAME event list the Activities report is built from (atoms
    # grouped into events), so a hit's id matches /reports/activities/<id>.
    # The plain `event` table holds only link-tree events, not the historical
    # backlog — those activities live as grouped form instances. build_events
    # is memoized + prewarmed, so this is an in-memory filter, not a rebuild.
    atoms = ctx["get_atoms"](conn)
    events = ctx["view_memo"]("events", ("", "all"),
                              lambda: di.build_events(atoms, st.list_activity_instances(conn)))
    rows = []
    skip = ctx.get("offset", 0)
    for e in events:
        if not e["f2"]:                       # listing shows only F2-reviewed events
            continue
        hay = " ".join([e["name"] or "", e.get("organizer") or "",
                        e.get("venue") or ""]).lower()
        if all(t in hay for t in terms):
            if skip:
                skip -= 1
                continue
            rows.append({
                "title": e["name"],
                "hint": (e["organizer"] or "Event") + " · " + ctx["humandate"](e["date"]),
                "url": f"/reports/activities/{e['id']}",
                "section": "Activities", "kw": "",
            })
            if len(rows) >= _limit(ctx):      # events are newest-first already
                break
    return rows


def _people(conn, user, terms, ctx):
    w, p = _like_where(terms, ["rp.name", "rp.position", "rp.designation", "rp.focus_area"])
    rows = []
    for r in conn.execute(
        f"SELECT rp.id, rp.name,"
        f" COALESCE(rp.position, rp.designation, '') AS role_text,"
        f" COALESCE(ou.name, rp.agency, '') AS unit"
        f" FROM resource_person rp"
        f" LEFT JOIN org_unit ou ON ou.id = rp.org_unit_id"
        f" WHERE {w} ORDER BY rp.id LIMIT ? OFFSET ?", [*p, _limit(ctx), ctx.get("offset", 0)]
    ).fetchall():
        hint = " · ".join(x for x in [r["role_text"], r["unit"]] if x) or "Directory"
        rows.append({
            "title": r["name"],
            "hint": hint,
            "url": f"/dashboard/people/{r['id']}",
            "section": "People", "kw": "",
        })
    return rows


# ── office-wide sources (scope "all" only) ───────────────────────────────────
#
# Each one calls the SAME function as the page it links to, as the signed-in person, so search
# can never show something that page would not. No new SQL where an existing function answers.

CAL_BACK_DAYS = 30
CAL_AHEAD_DAYS = 90


# A help row's hint is the matching step, cut to fit one or two lines of the results list.
HELP_HINT_CHARS = 140


def _long_enough(terms):
    return len(" ".join(terms)) >= 2


def _span(a, b):
    f = lambda d: f"{d:%b} {d.day}"                                  # noqa: E731
    return f(a) if a == b else f"{f(a)} – {f(b)}"


def _calendar(conn, user, terms, ctx):
    if not _long_enough(terms):
        return []
    today = ctx["today"]
    items = oc.items_between(conn, user, today - timedelta(days=CAL_BACK_DAYS),
                             today + timedelta(days=CAL_AHEAD_DAYS), scope="blend",
                             layers=["entries", "activities"])
    live = [i for i in items if i["kind"] != "banner" and i["status"] not in ("cancelled", "postponed")]
    hits = [i for i in live if all(t in (i["title"] or "").lower() for t in terms)]

    def nearest(i):                                    # upcoming first, then past; closest day first
        a = date.fromisoformat(i["start"])
        return (a < today, abs((a - today).days))
    hits.sort(key=nearest)
    rows = []
    for i in hits[_window(ctx)]:
        a, b = date.fromisoformat(i["start"]), date.fromisoformat(i["end"])
        # date, time and "tentative" only — never notes, a meeting link or a leave reason
        bits = [_span(a, b)]
        if i["start_time"]:
            bits.append(i["start_time"])
        if i["status"] == "tentative":
            bits.append("tentative")
        rows.append({"title": i["title"], "hint": " · ".join(bits), "url": i["url"] or "/calendar",
                     "section": "Calendar", "kw": ""})
    return rows


def _todo(conn, user, terms, ctx):
    if not _long_enough(terms):
        return []
    rows = []
    for t in oconn.home_tasks(conn, user, ctx["today"]):
        hay = f"{t['title']} {t.get('detail') or ''}".lower()
        if all(x in hay for x in terms):
            rows.append({"title": t["title"], "hint": t.get("detail") or "To do", "url": t["url"],
                         "section": "My to-do", "kw": ""})
    return rows[_window(ctx)]


def _requests(conn, user, terms, ctx):
    """The person's OWN wellness claims and work arrangement — never anyone else's, whatever
    their role (an approver's queue is a different page)."""
    if not _long_enough(terms):
        return []
    uid, hd, rows = user["id"], ctx["humandate"], []
    for c in st.list_my_wellness_claims(conn, uid, limit=_limit(ctx) * 2):
        hay = " ".join(["wellness break", c["break_date"], hd(c["break_date"]), c["status"]]).lower()
        if all(t in hay for t in terms):
            rows.append({"title": f"Wellness break · {hd(c['break_date'])}",
                         "hint": f"{c['start_time']} · {c['status']}", "url": "/wellness",
                         "section": "My requests", "kw": ""})
    open_ps = st.work_arrangement_open_periods()
    if open_ps:
        ps = open_ps[0]
        wa = st.my_pending_work_arrangement(conn, uid, ps) or st.my_work_arrangement_for(conn, uid, ps)
        if wa:
            label = st.work_arrangement_period_label(ps)
            hay = " ".join(["work arrangement awa", label, wa.get("arrangement_label") or "",
                            wa["status"]]).lower()
            if all(t in hay for t in terms):
                rows.append({"title": f"Work arrangement · {label}",
                             "hint": f"{wa.get('arrangement_label') or ''} · {wa['status']}".strip(" ·"),
                             "url": "/work-arrangement", "section": "My requests", "kw": ""})
    return rows[_window(ctx)]


_ROOM_WORDS = ("room", "conference", "book")


def _room(conn, user, terms, ctx):
    if not _long_enough(terms):
        return []
    rows, hd = [], ctx["humandate"]
    if any(w in t for t in terms for w in _ROOM_WORDS):
        rows.append({"title": "Book the conference room", "hint": "Request a time slot", "url": "/rooms",
                     "section": "Conference room", "kw": ""})
    for r in rooms.list_for_user(conn, user["id"], upcoming_only=True, today=ctx["today"]):
        hay = " ".join([r["title"] or "", r["day"], hd(r["day"]), "conference room"]).lower()
        if all(t in hay for t in terms):
            rows.append({"title": r["title"] or "Conference room", "hint": f"{hd(r['day'])} · {r['status']}",
                         "url": "/rooms/mine", "section": "Conference room", "kw": ""})
    return rows[_window(ctx)]


def _help(conn, user, terms, ctx):
    """Page guides whose text holds every content word of the search ("how do I"
    and the like are dropped). The row answers with the best-matching step and
    links to the tour opened at that step, so the hint reads as a short answer and
    the click is "Show me"."""
    if not _long_enough(terms):
        return []
    words = tours.content_terms(terms)
    rows = []
    for g in ctx["help_catalog"]():
        # A question in Filipino matches the Filipino text of the same tour, and is
        # answered in Filipino; the link opens the same step either way.
        best = None
        for steps in (g["steps"], tours.tour_for(g["key"], "fil")):
            hay = (g["label"] + " " + " ".join((s.get("title") or "") + " " + (s.get("body") or "")
                                               for s in steps)).lower()
            if not all(t in hay for t in words):
                continue
            i, score = tours.match_step(steps, words)
            if best is None or score > best[2]:
                best = (steps, i, score)
        if best is None:
            continue
        steps, i, score = best
        score += 2 * sum(t in g["label"].lower() for t in words)     # the page itself is named
        if i is None:
            hint, url = "Page guide", g["replay_url"]
        else:
            body = steps[i]["body"]
            body = body if len(body) <= HELP_HINT_CHARS else body[:HELP_HINT_CHARS - 1].rsplit(" ", 1)[0] + "…"
            hint, url = f"{steps[i]['title']}: {body}", tours.step_url(g["replay_url"], i)
        rows.append((-score, len(rows), {"title": f"How to use {g['label']}", "hint": hint,
                                          "url": url, "section": "Help", "kw": ""}))
    # The guide whose step answers best comes first.
    return [row for _s, _n, row in sorted(rows)][_window(ctx)]


def _today_label(state):
    return {"onsite": "In the office today", "wfh": "Working from home today",
            "field": "In the field today", "leave": "On leave today",
            "off": "Off today"}.get(state, st.BASIC_STATUS_LABELS["unknown"])


def _colleagues(conn, user, terms, ctx):
    """People in the directory — name, nickname, position or unit — with today's BASIC status
    only (see storage.colleague_status_for; it honours the admin's bureau/team switch)."""
    if not _long_enough(terms):
        return []
    hits = []
    for p in st.colleague_directory(conn):
        hay = " ".join([p["name"], p["nickname"], p["position"], p["unit"]]).lower()
        if not all(t in hay for t in terms):
            continue
        words = p["name"].lower().split()
        exact = (words and terms[0] == words[0]) or terms[0] == p["nickname"].lower()
        hits.append((0 if exact else 1, p["name"].lower(), p))
    if not hits:
        return []
    hits.sort(key=lambda h: h[:2])
    status = st.colleague_status_for(conn, user, ctx["today"])
    rows = []
    for _rank, _n, p in hits[_window(ctx)]:
        bits = [b for b in (p["position"], p["unit"]) if b]
        bits.append(_today_label(status.get(p["user_id"])))
        rows.append({"title": p["name"], "hint": " · ".join(bits), "url": f"/people/{p['user_id']}",
                     "section": "Colleagues", "kw": ""})
    return rows


def _documents(conn, user, terms, ctx):
    import documents
    if not documents.enabled(conn):
        return []
    query = " ".join(terms)
    return [{"title": doc["subject"], "reference": doc["number"],
             "hint": doc["number"] + " · " + doc["status"].replace("_", " ").title(),
             "url": "/documents/"+str(doc["id"]),
             "section": "Documents", "kw": ""} for doc in documents.list_page(conn,user,query,limit=_limit(ctx),totals=False,snippets=False)['documents']]


SOURCES = [
    {"key": "documents", "section": "Documents", "scopes": {"all"}, "run": _documents},
    {"key": "activities", "section": "Activities", "scopes": {"all", "css"}, "run": _activities},
    {"key": "people", "section": "People", "scopes": {"all", "css"}, "run": _people},
    {"key": "calendar", "section": "Calendar", "scopes": {"all"}, "run": _calendar},
    {"key": "todo", "section": "My to-do", "scopes": {"all"}, "run": _todo},
    {"key": "requests", "section": "My requests", "scopes": {"all"}, "run": _requests},
    {"key": "room", "section": "Conference room", "scopes": {"all"}, "run": _room},
    {"key": "help", "section": "Help", "scopes": {"all"}, "run": _help},
    {"key": "colleagues", "section": "Colleagues", "scopes": {"all"}, "run": _colleagues},
    *search_office.sources(_window),
]


def browse_section(ctx, scope, section):
    # Documents have their own register with cursor-based navigation.
    return any(src["section"] == section and src["key"] != "documents"
               and scope in src["scopes"] and source_selected(ctx, src["key"])
               for src in SOURCES)


def normalize_scope(scope):
    return scope if scope in SCOPES else "all"


def close_matches(conn, user, query, ctx, scope='all', pages=(), excluded=()):
    try:
        return _close_matches(conn,user,query,ctx,scope,pages,excluded)
    except Exception:
        # Keep exact search usable without logging search terms or candidates.
        ctx['partial'] = True
        log.warning('Spelling suggestions unavailable')
        return []


def _close_matches(conn, user, query, ctx, scope='all', pages=(), excluded=()):
    """Only permission-filtered navigation/help and the existing staff directory.

    No document bodies, survey people, private requests or calendar records enter
    the approximate matcher. Exact record sources keep their existing selection.
    """
    if not search_typo.eligible(query):
        return []
    scope = normalize_scope(scope)
    candidates = []
    denied = set(excluded)
    colleague_ids = {}
    if ctx.get("category", "all") not in ("all", "pages"):
        pages = ()
    for page in pages:
        if scope != 'all' and page.get('mod') != scope:
            continue
        text = ' '.join(page.get(k, '') for k in ('title','hint','kw','section'))
        if search_typo.exact(query, text):
            denied.add(page['url'])
        candidates.append((page, text))
    if scope == 'all' and source_selected(ctx, "help"):
        for guide in ctx['help_catalog']():
            text = guide['label']+' '+' '.join((s.get('title','')+' '+s.get('body','')) for s in guide['steps'])
            candidates.append(({'title':'How to use '+guide['label'], 'hint':'Page guide',
                                'url':guide['replay_url'], 'section':'Help', 'kw':''}, text))
    if scope == 'all' and source_selected(ctx, "colleagues"):
        people = st.colleague_directory(conn)
        # Refuse approximate directory matching rather than ranking a partial list.
        if len(people) <= 2000:
            for person in sorted(people, key=lambda p:(p['name'].casefold(),p['user_id'])):
                bits = [b for b in (person['position'],person['unit']) if b]
                row = {'title':person['name'],'hint':' · '.join(bits), 'url':f"/people/{person['user_id']}",
                       'section':'Colleagues','kw':''}
                colleague_ids[row['url']] = person['user_id']
                text = ' '.join(person[k] for k in ('name','nickname','position','unit'))
                candidates.append((row,text))
    ranked = search_typo.rank(query, candidates, denied)
    if any(r['section']=='Colleagues' for r in ranked):
        statuses = st.colleague_status_for(conn, user, ctx['today'])
        for row in ranked:
            if row['section']=='Colleagues':
                label = _today_label(statuses.get(colleague_ids[row['url']]))
                row['hint'] = ' · '.join(filter(None,(row['hint'],label)))
    return ranked


def run_sources(conn, user, terms, ctx, scope="all", sources=None):
    """Rows from every source for `scope`, in source order. A source that raises is
    logged and skipped. The live API has both per-source and total caps.
    The full page keeps a separate bounded group for each source."""
    scope = normalize_scope(scope)
    out = []
    if ctx.get("rule"):
        terms = []  # The entire phrase is a filter, not text to find in a title.
    for src in (SOURCES if sources is None else sources):
        if ctx.get("section") and ctx["section"] != src["section"]:
            continue
        if scope not in src["scopes"] or not source_selected(ctx, src["key"]):
            continue
        try:
            rows = src["run"](conn, user, terms, ctx)[:_limit(ctx)]
            if ctx.get("full") and len(rows) > FULL_SECTION_CAP:
                ctx.setdefault("more", []).append(src["section"])
                rows = rows[:FULL_SECTION_CAP]
        except Exception:
            ctx["partial"] = True
            log.exception("search source %r failed", src.get("key"))
            continue
        out.extend(rows)
    if ctx.get("full"):
        return out
    if len(out) > TOTAL_CAP:
        query = " ".join(terms)
        out.sort(key=lambda row: row.get("reference", "").lower() != query)
    return out[:TOTAL_CAP]
