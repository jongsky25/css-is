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
import re
from heapq import nlargest
from itertools import islice
from datetime import date, timedelta

import dashboard_insights as di
import office_calendar as oc
import office_connect as oconn
import rooms
import storage as st
import search_office
import search_typo
import search_intents
import search_lookups
import survey_reports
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


def recovery_indexes(query):
    """Suggest only words already supplied. Leave codes, dates and addresses intact."""
    words = query.removesuffix("?").split()
    if len(query) > 100 or not 2 <= len(words) <= 8 or not all(w.isalpha() for w in words):
        return []
    content = set(tours.content_terms(words))
    unique = {}
    for index, word in enumerate(words):
        if search_intents.VOCABULARY.get(word.lower()) in ("", "view", "mine", "group"):
            continue
        if 3 <= len(word) <= 30 and word.lower() in content:
            unique.setdefault(word.lower(), index)
    # Prefer distinctive longer words, presented in the original reading order.
    return sorted(nlargest(2, unique.values(), key=lambda i: len(words[i])))


def recovery_phrases(query):
    """Try a more specific pair before offering single words. Mirror recover in search.js."""
    words = query.removesuffix("?").split()
    choices = [words[i] for i in recovery_indexes(query)]
    if len(words) > 2 and len(choices) == 2:
        choices.insert(0, " ".join(choices))
    return choices


def _title_score(title, query):
    """Keep the source's own ordering for equally strong matches."""
    title = (title or "").lower()
    if title == query:
        return 3
    if title.startswith(query):
        return 2
    return int(query in title)


def _score(row, query):
    if row.get("exact_lookup") or (row.get("reference") or "").lower() == query:
        return 4
    return _title_score(row.get("title"), query)


def _ranked_window(rows, terms, ctx):
    """Rank visible candidates before slicing. Keep date/queue ordering for filters."""
    bounds = _window(ctx)
    if not terms:
        return list(islice(rows, bounds.start, bounds.stop))
    query = " ".join(terms)
    return nlargest(bounds.stop, rows, key=lambda row: _score(row, query))[bounds.start:]


# Whole phrases shared by /search and the browser. Use only literal words,
# alternatives and bounded optional parts supported by both regex engines.
# Keep these on authorized page entries, never on personal records or Ask.
_PERSONAL_DOCS = r"(?:documents|docs|paperwork|papers)"
_PAPELES = r"(?:papeles|dokumento|docs|documents)"
_ASSIGNED = r"(?:naka[- ]?assign|nakaatang|binigay|ibinigay|itinalaga|para) sa akin"
_AGENDA_TIME = r"(?:ngayon|ngayong araw|today|mamaya|later)"
_MEETINGS = r"(?:mga )?(?:pulong|meetings?|pagpupulong)"
_SUPPLIES = r"(?:(?:office )?(?:supplies|stationery)|office materials|pens and paper|paper and pens)"
_GAMIT = r"(?:mga )?(?:(?:gamit|kagamitan) sa (?:opisina|tanggapan)|papel at panulat)"

_SCORES = r"(?:ratings?|scores?)"
_MARKS = rf"(?:marka|{_SCORES})"
_TODAY_SUFFIX = r"(?: ngayon| today| ngayong araw)?"
_BREAK_HOURS = r"(?:oras ng pahinga|wellness hours)"
_ROOM = r"(?:silid[- ]?pulungan|conference room|meeting room)"
_FOOD = r"(?:meals?|food|pagkain)"

_DOCUMENT = r"(?:dokumento|documents?|docs?)"
_TRAVEL_ITEMS = r"(?:expenses?|claims?|reimbursements?|reimbursement claims?)"
_TRIP = r"(?:biyahe|paglalakbay|travel)"
_SCHEDULE = r"(?:work schedule|work arrangement|awa|(?:iskedyul|schedule) (?:ng|sa) trabaho)"

_PHOTO = r"(?:profile (?:picture|pic|photo)|larawan|litrato)"
_NOTICE = r"(?:announcements?|advisory|advisories|notices?)"

PAGE_PATTERNS = {
    "my_profile": "|".join((
        r"(?:(?:edit|change|update|replace|upload) )?(?:my )?profile (?:picture|pic|photo)",
        rf"(?:(?:palitan|baguhin|i[- ]?update|change|edit|update) (?:ang )?)?(?:aking {_PHOTO}|{_PHOTO} ko)",
    )),
    "advisories": "|".join((
        rf"(?:(?:mga|latest|new|recent) )?office {_NOTICE}(?: natin)?",
        rf"(?:latest |new |recent )?{_NOTICE} (?:from|in) the office",
        rf"(?:mga )?(?:anunsyo|anunsiyo|pabatid|{_NOTICE}) (?:sa|ng) (?:opisina|tanggapan|office)",
    )),
    # The register is separate from personal document actions and intake.
    "document_register": "|".join((
        r"(?:(?:where|how) (?:can|do) i )?(?:look ?up|find|track|trace|search for) (?:a |my )?documents?",
        r"document (?:tracker|tracking|lookup)",
        rf"(?:maghanap|mag[- ]?search|search) ng (?:mga )?{_DOCUMENT}",
        rf"(?:saan|paano) (?:ako )?mag[- ]?(?:track|search) ng (?:mga )?{_DOCUMENT}",
        rf"(?:saan|paano) ko (?:susundan|masusundan) ang galaw ng (?:mga )?{_PAPELES}",
        rf"(?:saan|paano) ko (?:mahahanap|masusubaybayan|makikita) ang (?:mga )?(?:{_DOCUMENT}|document tracker)",
    )),
    "travel_mine": "|".join((
        rf"(?:my |where (?:are|can i find) my )?travel {_TRAVEL_ITEMS}",
        r"my reimbursement claims?",
        rf"(?:mga )?travel {_TRAVEL_ITEMS} ko(?: nasaan(?: na)?)?",
        rf"nasaan (?:na )?ang (?:mga )?travel {_TRAVEL_ITEMS} ko",
        rf"(?:nasaan (?:na )?ang )?(?:mga )?kahilingan kong mabayaran sa {_TRIP}",
        rf"(?:mga )?(?:gastos|ginastos|gastusin)(?: ko)? sa {_TRIP}",
        rf"(?:mga )?(?:hinihingi kong bayad|reimbursements? ko|claims? ko) sa {_TRIP}",
    )),
    # Keep personal schedules distinct from the calendar and the filing form.
    "work_arrangement": "|".join((
        r"my work (?:schedule|arrangement)",
        rf"{_SCHEDULE} ko",
        r"(?:aking |ang aking )?iskedyul ng trabaho",
        r"(?:iskedyul|schedule) ko sa trabaho",
    )),
    "work_arrangement_file": "|".join((
        r"(?:file|submit|change|update) (?:my )?(?:work schedule|work arrangement|awa)",
        rf"(?:(?:paano|saan) (?:ako )?)?(?:magsumite|magpasa|mag[- ]?(?:file|submit)|submit) ng {_SCHEDULE}",
        rf"(?:baguhin|palitan) ang {_SCHEDULE} ko",
    )),
    "documents": "|".join((
        rf"my (?:pending )?{_PERSONAL_DOCS}",
        rf"(?:the )?{_PERSONAL_DOCS} (?:waiting for|awaiting|for|assigned to) me",
        rf"(?:the )?{_PERSONAL_DOCS} for my (?:review|action)",
        rf"(?:what|which) {_PERSONAL_DOCS} (?:are )?pending (?:with me|my review)",
        rf"(?:mga )?pending (?:na )?{_PAPELES} ko",
        rf"alin sa (?:mga )?{_PAPELES} ang nasa akin(?: pa)?",
        rf"may pending (?:na )?{_PAPELES} (?:pa )?ba ako",
        rf"(?:mga )?{_PAPELES} (?:ko|(?:na )?(?:para|naghihintay) sa akin)",
        rf"(?:mga )?(?:{_PAPELES} na|dokumentong) (?:dapat|kailangan) kong (?:asikasuhin|suriin|i-review)",
    )),
    "work": "|".join((
        r"my (?:open|pending|unfinished|assigned) (?:tasks|assignments)",
        r"(?:what |which )?(?:tasks|assignments) (?:are )?assigned to me",
        r"(?:what|which) tasks (?:do i (?:need|have) to|should i) (?:do|finish|complete)",
        rf"(?:(?:ano ang|anong) )?(?:mga )?(?:gawaing?|tasks?)(?: na)? {_ASSIGNED}",
        r"(?:what|which) (?:tasks|assignments|work) (?:is|are) left for me",
        r"(?:(?:ano (?:pa )?ang|ano pang|anong) )?(?:mga )?"
        r"(?:(?:assigned|open|unfinished|pending) )?(?:tasks?|assignments?|gawain) ko",
        r"may (?:mga )?(?:tasks?|assignments?|gawain) (?:pa )?ba ako",
        r"(?:(?:ano (?:pa )?ang|ano pang|anong) )?(?:mga )?"
        r"(?:(?:gawaing|gawain na|tasks? (?:ang|na)) )?(?:dapat|kailangan) kong (?:tapusin|gawin)",
    )),
    "calendar": "|".join((
        r"(?:what is|what's) on my (?:calendar|agenda)(?: today)?",
        rf"(?:ano ang |anong )?(?:agenda|calendar) ko {_AGENDA_TIME}",
        rf"ano (?:ang )?nakatakda sa akin {_AGENDA_TIME}",
        r"(?:my )?(?:upcoming|next) meetings?(?: ko)?",
        r"(?:mga )?susunod (?:na|kong) (?:pulong|meetings?|pagpupulong)",
        r"(?:what meetings do i have|do i have (?:any )?meetings|my meetings) today",
        rf"(?:ano ang |anong )?{_MEETINGS} ko {_AGENDA_TIME}",
        rf"may {_MEETINGS} ba ako {_AGENDA_TIME}",
    )),
    "supplies": "|".join((
        _SUPPLIES,
        _GAMIT,
        rf"(?:(?:where|how) (?:can|do) i |can i |may i )?(?:request|order) {_SUPPLIES}",
        r"pang[- ]?office na (?:gamit|kagamitan)",
        rf"(?:saan (?:ako )?pu?wedeng )?humingi ng (?:{_GAMIT}|{_SUPPLIES})",
        rf"(?:(?:saan|paano|pu?wede(?:ng)?) )?mag(?:re)?[- ]?request ng (?:{_SUPPLIES}|{_GAMIT})",
        rf"(?:(?:(?:saan|paano) )?pahingi|request|kailangan ko) ng (?:{_SUPPLIES}|{_GAMIT})",
    )),
    # CSS reports. Keep evaluations, unit scores, response counts and
    # changes over time separate, even when they share the same nouns.
    "activities": "|".join((
        rf"(?:mga )?{_MARKS} ng (?:mga )?(?:aktibidad|activities|activity)",
        rf"(?:activity|event) (?:evaluations?|{_SCORES}|assessments?)",
        r"(?:mga )?(?:pagsusuri|pagtatasa|evaluations?) ng (?:mga )?(?:gawain|aktibidad|activity|activities)",
    )),
    "teams": "|".join((
        rf"(?:team|unit) {_SCORES}(?: natin)?",
        rf"{_SCORES} (?:by|per) (?:team|unit)",
        rf"(?:mga )?{_MARKS} ng (?:mga |bawat )?(?:pangkat|team|unit)",
    )),
    "participation": "|".join((
        r"ilan (?:na )?ang (?:sumagot|tumugon) sa (?:sarbey|survey|talatanungan)",
        r"how many (?:people )?(?:answered|responded to|completed) the survey",
        r"survey (?:participation|response rates?)",
        r"(?:pakikilahok|participation) sa (?:mga )?(?:sarbey|survey)",
    )),
    "trends": "|".join((
        rf"{_SCORES} trends?(?: over time)?",
        rf"how (?:are {_SCORES} changing|have {_SCORES} changed) over time",
        rf"(?:ano ang )?(?:trends?|pagbabago) ng (?:mga )?{_MARKS}",
        rf"paano nagbabago ang (?:mga )?{_MARKS}(?: sa paglipas ng panahon)?",
    )),
    # The roster opens on today's date. Other dates stay with Ask.
    "work_arrangement_day": "|".join((
        r"(?:on[- ]?site|remote) (?:staff|employees)(?: today)?",
        r"who (?:works remotely|is (?:working )?(?:remotely|on[- ]?site|from home|(?:at|in) the office))(?: today)?",
        rf"(?:sino|sinu[- ]sino|sino[- ]sino) (?:ang )?(?:nasa (?:opisina|tanggapan)|on[- ]?site){_TODAY_SUFFIX}",
        rf"(?:on[- ]?site|remote|wfh) ba ang (?:staff|mga kawani|mga empleyado){_TODAY_SUFFIX}",
        r"(?:mga )?(?:kawani|empleyado) sa (?:opisina|tanggapan)(?: ngayon)?",
        rf"(?:mga |sino (?:ang )?)?naka[- ]?(?:on[- ]?site|wfh){_TODAY_SUFFIX}",
        rf"sino (?:ang )?(?:nagtatrabaho sa bahay|nasa bahay at nagtatrabaho){_TODAY_SUFFIX}",
    )),
    "wellness": "|".join((
        r"(?:my )?(?:remaining wellness (?:hours|time)|wellness (?:hours|time) (?:left|remaining))",
        r"remaining wellness (?:hours|time) ko",
        r"how (?:much wellness time is|many wellness hours are) (?:left|remaining)",
        r"ilan(?:g| pang) oras (?:ang )?natitira sa (?:pahinga|wellness) ko",
        r"how many wellness hours do i have left",
        rf"natitira(?:ng| kong) {_BREAK_HOURS}",
        rf"(?:ilang )?{_BREAK_HOURS} (?:ang|na) natitira(?: sa akin| ko)?",
    )),
    "wellness_apply": "|".join((
        r"(?:request|book|apply for) (?:a )?wellness break",
        r"mag[- ]?(?:apply|file) ng wellness(?: break)?",
        r"(?:humiling|maghain ng kahilingan) (?:ng oras para magpahinga|para sa pahinga)",
    )),
    # Availability, personal reservations, new meal requests and order history.
    "rooms": "|".join((
        r"(?:available|free) (?:conference room|meeting|meeting room) (?:slots|times)",
        rf"(?:bakanteng|available na) oras sa {_ROOM}",
        rf"(?:kailan|kelan) (?:bakante|maluwag) ang {_ROOM}",
    )),
    "rooms_mine": "|".join((
        r"my (?:booked|reserved) rooms?",
        rf"(?:mga )?(?:inireserba|pinareserba|na[- ]?book) kong (?:silid|rooms?|{_ROOM})",
        r"(?:mga )?(?:silid|rooms?) na (?:inireserba|pinareserba|na[- ]?book|ni[- ]?reserve) ko",
        rf"(?:mga )?(?:reserbasyon|bookings?) ko sa (?:silid|{_ROOM})",
    )),
    "rooms_meals_mine": "|".join((
        rf"(?:place|submit|make|file) (?:a |an )?{_FOOD} (?:request|order)",
        rf"(?:humiling|magpahanda|mag[- ]?(?:order|request)) ng {_FOOD}(?: para sa {_MEETINGS})?",
    )),
    "meals_mine": "|".join((
        rf"(?:where are )?my {_FOOD} (?:orders?|requests?)",
        rf"(?:nasaan ang )?(?:mga )?{_FOOD} (?:orders?|requests?) ko",
        rf"(?:nasaan ang )?(?:mga )?(?:hiniling kong|hiling ko para sa) {_FOOD}",
    )),
}


def exact_page(row, query):
    """Recognize only complete, authorized page names. Mirror exactPage in search.js."""
    if not query or "mod" not in row or row.get("match") == "close":
        return False
    title = row["title"].lower().replace("’", "'")
    aliases = row.get("aliases", ())
    phrase = query.replace("’", "'").removesuffix("?").rstrip()
    if phrase == title or phrase in aliases:
        return True
    pattern = row.get("page_pattern")
    prefixes = ("open ", "go to ", "buksan ang ", "ipakita ang ", "pakita ang ",
                "buksan po ang ", "ipakita po ang ", "pakita po ang ")
    if pattern:
        prefixes += ("show me ", "show ", "patingin ng ", "patingin po ng ")
    for prefix in prefixes:
        if phrase.startswith(prefix):
            phrase = phrase[len(prefix):]
            break
    if phrase == title or phrase in aliases or (pattern and re.fullmatch(pattern, phrase)):
        return True
    rules = row.get("page_intents")
    return bool(rules and search_intents.matches(rules, query))


def match_strength(row, query):
    """Whole reference, exact name/phrase, then title prefix. See search.js."""
    if not query or row.get("match") == "close":
        return 0
    reference = row.get("reference") or (row["hint"] if row["section"] == "Documents" else "")
    if row.get("exact_lookup") or reference.lower() == query:
        return 3
    title = row["title"].lower()
    if title == query or exact_page(row, query):
        return 2
    return int(len(query) >= 2 and title.startswith(query))


def group_results(rows, query):
    """Promote a unique strongest match and preserve each source's ordering."""
    groups, seen, choices = {}, set(), []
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
        section_rows = groups.setdefault(group, [])  # Retain continuation links after promotion.
        if row.get("profile_choice"):
            choices.append(row)
            group = "Choose a profile"
        else:
            section_rows.append(row)
        value = match_strength(row, query)
        if value > highest:
            best, highest = (group, row), value
        elif value == highest:
            best = None
    if choices:
        groups = {"Choose a profile": choices, **groups}
    if best:
        group, row = best
        groups[group].remove(row)
        groups = {"Best match": [row], **groups}
    return groups


def _activities(conn, user, terms, ctx):
    # Search the SAME event list the Activities report is built from (atoms
    # grouped into events), so a hit's id matches /reports/activities/<id>.
    # The plain `event` table holds only link-tree events, not the historical
    # backlog — those activities live as grouped form instances. build_events
    # is memoized + prewarmed, so this is an in-memory filter, not a rebuild.
    atoms = ctx["get_atoms"](conn)
    events = ctx["view_memo"]("events", ("", "all"),
                              lambda: di.build_events(atoms, st.list_activity_instances(conn)))

    def matches():
        for e in events:
            if not e["f2"]:  # Only F2-reviewed events appear in the report.
                continue
            hay = " ".join([e["name"] or "", e.get("organizer") or "", e.get("venue") or ""]).lower()
            if all(t in hay for t in terms):
                yield e

    query = " ".join(terms)
    bounds = _window(ctx)
    hits = nlargest(bounds.stop, matches(), key=lambda e: _title_score(e["name"], query))
    return [{"title": e["name"], "hint": (e["organizer"] or "Event") + " · " + ctx["humandate"](e["date"]),
             "url": f"/reports/activities/{e['id']}", "section": "Activities", "kw": ""}
            for e in hits[bounds.start:]]


def _people(conn, user, terms, ctx):
    # Use literal substrings. In particular, % and _ are not directory wildcards.
    cols = ("rp.name", "rp.position", "rp.designation", "rp.focus_area")
    clause = "(" + " OR ".join(f"instr(lower({col}), ?) > 0" for col in cols) + ")"
    where = " AND ".join([clause] * len(terms))
    query = " ".join(terms)
    params = [word for word in terms for _ in cols]
    rows = []
    candidates = conn.execute(f"""
        SELECT rp.id, rp.name, rp.hidden_public, rp.position, rp.designation,
               COALESCE(rp.position, rp.designation, '') AS role_text,
               COALESCE(ou.name, rp.agency, '') AS unit
        FROM resource_person rp LEFT JOIN org_unit ou ON ou.id = rp.org_unit_id
        WHERE {where}
        ORDER BY lower(rp.name)=? DESC, instr(lower(rp.name),?)=1 DESC,
                 instr(lower(rp.name),?)>0 DESC, rp.id""", [*params, query, query, query])
    # Apply the report's visibility check before counting or paging matches.
    visible = (r for r in candidates if survey_reports.can_view_resource_person(user, dict(r)))
    bounds = _window(ctx)
    for r in islice(visible, bounds.start, bounds.stop):
        hint = " · ".join(x for x in [r["role_text"], r["unit"]] if x) or "Directory"
        rows.append({
            "title": r["name"],
            "hint": hint,
            "url": f"/dashboard/people/{r['id']}",
            "section": "People", "profile_label": "CSS ratings", "kw": "",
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

    query = " ".join(terms)

    def nearest(i):  # For equally strong titles, upcoming first and then closest past.
        a = date.fromisoformat(i["start"])
        return (-_title_score(i["title"], query), a < today, abs((a - today).days))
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
    return _ranked_window(rows, terms, ctx)


def _requests(conn, user, terms, ctx):
    """The person's OWN wellness claims and work arrangement — never anyone else's, whatever
    their role (an approver's queue is a different page)."""
    if not _long_enough(terms):
        return []
    uid, hd, rows = user["id"], ctx["humandate"], []
    for _, day, start, status in st.my_wellness_claim_headers(conn, uid):
        label = hd(day)
        hay = " ".join(["wellness break", day, label, status]).lower()
        if all(t in hay for t in terms):
            rows.append({"title": f"Wellness break · {label}",
                         "hint": f"{start} · {status}", "url": "/wellness",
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
    return _ranked_window(rows, terms, ctx)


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
    query = " ".join(terms)
    hits = []
    for p in st.colleague_directory(conn):
        hay = " ".join([p["name"], p["nickname"], p["position"], p["unit"]]).lower()
        if not all(t in hay for t in terms):
            continue
        words = p["name"].lower().split()
        exact = (words and terms[0] == words[0]) or terms[0] == p["nickname"].lower()
        score = 3 if p["nickname"].lower() == query else _title_score(p["name"], query)
        hits.append(((-score, not exact), p["name"].lower(), p))
    if not hits:
        return []
    hits.sort(key=lambda h: h[:2])
    status = st.colleague_status_for(conn, user, ctx["today"])
    rows = []
    for _rank, _n, p in hits[_window(ctx)]:
        bits = [b for b in (p["position"], p["unit"]) if b]
        bits.append(_today_label(status.get(p["user_id"])))
        rows.append({"title": p["name"], "hint": " · ".join(bits), "url": f"/people/{p['user_id']}",
                     "section": "Colleagues", "profile_label": "Staff profile", "kw": ""})
    return rows


def _documents(conn, user, terms, ctx):
    import documents
    if not documents.enabled(conn):
        return []
    import documents_registry
    # Use the register's authorized, deduplicated selection. The register itself
    # retains its newest-first cursor. Search needs only these four fields.
    query = " ".join(terms)
    with documents_registry.snapshot(conn):
        selected = documents_registry.Selection(conn, user, query)
        sql = selected.read_ctes() + """
            SELECT d.id,d.number,d.subject,d.status
            FROM registry_selected r JOIN document d ON d.id=r.id
            ORDER BY lower(d.number)=:literal DESC, lower(d.subject)=:literal DESC,
                instr(lower(d.subject),:literal)=1 DESC, instr(lower(d.subject),:literal)>0 DESC,
                r.sort_id DESC LIMIT :take"""
        params = {**selected.params, "literal": query, "take": _limit(ctx)}
        return [{"title": title, "reference": number, "hint": number + " · " + state.replace("_", " ").title(),
                 "url": f"/documents/{rid}", "section": "Documents", "kw": ""}
                for rid, number, title, state in conn.execute(sql, params)]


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
    *search_office.sources(_ranked_window),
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
    normalized = " ".join(query.lower().split())
    head, space, _ = normalized.partition(" ")
    corrected = search_typo.corrected_navigation(normalized, search_intents.VOCABULARY) if pages else None
    suggestions = {}
    for page in pages:
        if page.get('exact_only') or (scope != 'all' and page.get('mod') != scope):
            continue
        text = ' '.join(page.get(k, '') for k in ('title','hint','kw','section'))
        if search_typo.exact(query, text) or exact_page(page, normalized):
            denied.add(page['url'])
        candidates.append((page, text))
        if corrected and search_intents.matches(page.get("page_intents", ()), corrected):
            suggestions[page["url"]] = page
        # Check multiword aliases independently so a typo in "my documents"
        # can match without mixing words from unrelated aliases.
        if space and page.get("page_pattern"):
            candidates.extend((page, alias) for alias in page.get("aliases", ())
                              if alias.startswith(head + space))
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
                       'section':'Colleagues','profile_label':'Staff profile','kw':''}
                colleague_ids[row['url']] = person['user_id']
                text = ' '.join(person[k] for k in ('name','nickname','position','unit'))
                candidates.append((row,text))
    ranked = search_typo.rank(query, candidates, denied)
    if len(suggestions) == 1:
        url, page = next(iter(suggestions.items()))
        if url not in denied:
            ranked = [{**page, "match": "close"}] + [r for r in ranked if r["url"] != url]
            ranked = ranked[:search_typo.MAX_CLOSE]
    if any(r['section']=='Colleagues' for r in ranked):
        statuses = st.colleague_status_for(conn, user, ctx['today'])
        for row in ranked:
            if row['section']=='Colleagues':
                label = _today_label(statuses.get(colleague_ids[row['url']]))
                row['hint'] = ' · '.join(filter(None,(row['hint'],label)))
    return ranked


# Names are display strings, not structured surname fields. Keep the existing
# last-word shortcut and accept a known particle only with a preceding name.
_SURNAME_PARTICLES = {"de", "del", "dela", "delos", "delas", "de la", "de los", "de las", "san", "santa"}


def _surname_query(name, query):
    parts = name.split()
    for size in (1, 2, 3):
        if len(parts) <= size:
            break
        if size > 1 and " ".join(parts[-size:-1]) not in _SURNAME_PARTICLES:
            continue
        surname = " ".join(parts[-size:])
        if query in (surname, surname + " " + " ".join(parts[:-size])):
            return True
    return False


def _profile_choices(rows, query):
    """Offer each visible destination separately. A shared name is not an identity."""
    if not query:
        return rows
    # Compare only visible titles from both sources. A surname shared by
    # different full names, or a term from the position/unit, is insufficient.
    def names(section):
        return {row["title"].lower() for row in rows if row.get("section") == section}

    shared = names("Colleagues") & names("People")
    if query in shared:
        matches = {query}
    else:
        matches = {name for name in shared if _surname_query(name, query)}
    if not matches:
        return rows

    staff, reports, rest = [], [], []
    for row in rows:
        if row.get("section") in ("Colleagues", "People") and row["title"].lower() in matches:
            (staff if row["section"] == "Colleagues" else reports).append(row)
        else:
            rest.append(row)
    return [dict(row, profile_choice=True) for row in staff + reports] + rest


def run_sources(conn, user, terms, ctx, scope="all", sources=None):
    """Collect bounded rows in source order, promoting shared profile choices last.
    A source that raises is logged and skipped. The live API also has a total cap."""
    scope = normalize_scope(scope)
    out = []
    lookup = search_lookups.parse(" ".join(terms)) if scope == "all" and not ctx.get("rule") else None
    if ctx.get("rule"):
        terms = []  # The entire phrase is a filter, not text to find in a title.
    for src in (SOURCES if sources is None else sources):
        if ctx.get("section") and ctx["section"] != src["section"]:
            continue
        if scope not in src["scopes"] or not source_selected(ctx, src["key"]):
            continue
        try:
            if lookup and src["key"] == lookup.source:
                # Keep the source's own permission checks, flags and row limits.
                rows = src["run"](conn, user, lookup.text.split(), ctx)
                rows = list(lookup.select(rows))
            else:
                rows = src["run"](conn, user, terms, ctx)
            rows = rows[:_limit(ctx)]
            if ctx.get("full") and len(rows) > FULL_SECTION_CAP:
                ctx.setdefault("more", []).append(src["section"])
                rows = rows[:FULL_SECTION_CAP]
        except Exception:
            ctx["partial"] = True
            log.exception("search source %r failed", src.get("key"))
            continue
        out.extend(rows)
    query = " ".join(terms)
    if not ctx.get("full") and len(out) > TOTAL_CAP:
        # Reserve space for strong matches even from late sources. Keep rows
        # from one section together so the palette has one heading per group.
        out = nlargest(TOTAL_CAP, out, key=lambda row: _score(row, query))
        groups = {}
        for row in out:
            groups.setdefault(row["section"], []).append(row)
        out = [row for group in groups.values() for row in group]
    return _profile_choices(out, query)
