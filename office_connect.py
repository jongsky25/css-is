"""Office Connect landing page — the Team View payload.

ONE function, `team_view_data`, assembles everything `/` renders: three panels
(Wellness, AWA, CSS), each with a TEAM view and a PERSONAL view, plus the
greeting and the scope label. Pure assembly over storage + dashboard_insights;
no HTML, no routes.

Why a separate module:
  * `dashboard_insights` is deliberately conn-free and pure — it imports only
    the stdlib, numpy/pandas and css_is_engine. A conn-taking, three-subsystem
    assembler does not belong there.
  * `app.py` is already ~13.8k lines, and this is how it got there.
  * `storage.py` has the conn but knows nothing about the atoms cache.

The cache primitives (`get_atoms`, `view_memo`) live in app.py and are INJECTED
rather than imported, which keeps this module free of a circular import and lets
tests pass a no-op memo.

SCOPE IS THE SAFETY-CRITICAL PART. This page has no chief-only route guard —
every signed-in user sees their own team by design — so it resolves scope with
`storage.team_scope_for_user`: the team is the org unit the DIRECTORY puts you
in, and an account with no directory link resolves to "none" rather than to the
bureau. `_org_scope_for_user` answers None for that unlinked case, and
`_path_in_scope(path, None)` is True for everything, so using it directly here
would show an unlinked account every wellness and work-arrangement filing in the
bureau. When kind == "none" the team builders are not called at all and every
panel's "team" is None.

An `admin` role buys nothing here. Bureau-wide (kind == "bureau") is reached two
ways, neither of them a role: being recorded at the bureau-level org unit, whose
subtree is everyone, or holding an explicit 'all' grant on the account
(storage.BUREAU_ACCESS_LEVELS). A work-arrangement-only grant deliberately does
NOT widen this page — it spans all three modules, wellness included.
"""
from __future__ import annotations

from datetime import date, timedelta

import auth
import birthdays as bd
import css_is_engine as eng
import dashboard_insights as di
import office_calendar as ocal
import storage as st
import tzutil as tz

# How far back "recent activity" looks. Matches the 90-day cut the /css
# "recently concluded" strip already uses, so the two agree.
WINDOW_DAYS = 90
RECENT_N = 6
UPCOMING_N = 5

# The ACTIVITY INSIGHTS read the same window as the list, deliberately bound to
# it rather than restated. The card carries ONE window claim in its header, and a
# deck that quietly covered a different period than the rows above it made that
# header a lie on four slides out of five.
INSIGHT_DAYS = WINDOW_DAYS

# Score band -> semantic tone token. band7() returns a bare label string, so the
# mapping is ours to own. Never a colour: the template resolves tone -> var(--x).
_BAND_TONE = {"Excellent": "green", "Good": "green", "Fair": "amber", "Poor": "red"}


def _tone_for_band(band):
    return _BAND_TONE.get(band or "", "soft")


# --------------------------------------------------------------------------
# people
# --------------------------------------------------------------------------

def _initials(name):
    parts = [p for p in (name or "").replace(",", " ").split() if p]
    return ("".join(p[0] for p in parts[:2]) or "?").upper()


def _face(row, *, me_id=None):
    """The uniform person-mark every panel draws.

    Picture precedence: the DIRECTORY photo (/photo/{rp_id}), then the person's
    companion avatar, then initials. A teammate's *account* photo is
    deliberately unreachable — /me/photo is own-photo-only by design ("no id in
    the URL to enumerate", app.py) — so the companion is the fallback for
    everyone else, which conveniently puts the avatar people are growing in
    front of the team that shares it.
    """
    name = row.get("name") or row.get("username") or "—"
    rp_id = row.get("rp_id")
    return {
        "user_id": row.get("user_id"),
        "name": name,
        "initials": _initials(name),
        "section": row.get("section") or "",
        "photo_url": f"/photo/{rp_id}" if (rp_id and row.get("has_photo")) else None,
        "avatar_kind": row.get("avatar_kind") or st.AVATAR_DEFAULT,
        "is_me": row.get("user_id") == me_id,
    }


# --------------------------------------------------------------------------
# the activity index — memoised, bureau-wide, viewer-INDEPENDENT
# --------------------------------------------------------------------------

def _activity_index(conn, atoms, view_memo, today):
    """A flat lookup over every scored activity, built once per atoms key.

    Deliberately scope-free. Filtering happens per-request in Python against the
    viewer's own resolved scope, so there is no per-team cache entry to mis-key
    — which is what makes a cache bug here incapable of leaking one section's
    data to another.

    `build_events` carries no org path and no creator (it groups atoms, not
    rows), so both are joined back on from list_activity_instances.
    """
    insts = st.list_activity_instances(conn)
    events = view_memo("events", ("", "all"),
                       lambda: di.build_events(atoms, insts))
    lead = {i["id"]: i.get("lead_path") for i in insts}
    made = {i["id"]: i.get("created_by") for i in insts}

    by_event, by_rp, by_creator, recent, order = {}, {}, {}, [], []
    cut = (today - timedelta(days=WINDOW_DAYS)).isoformat()
    for e in events:
        ids = e.get("instance_ids") or []
        rp_ids = {s["rp_id"] for s in e.get("speakers") or [] if s.get("rp_id")}
        creators = {made[i] for i in ids if made.get(i)}
        paths = {lead[i] for i in ids if lead.get(i)}
        f2 = e.get("f2")
        speakers = [s for s in (e.get("speakers") or []) if not s.get("hidden")]
        top = speakers[0] if speakers else None
        if f2:
            score, shown, band, kind = (f2["overall"], f2["overall_shown"],
                                        f2["band"], "activity")
        elif top:
            score, shown, band, kind = (top["value"], top["shown"],
                                        top["band"], "speaker")
        else:
            score, shown, band, kind = None, None, None, None
        row = {
            "id": e["id"], "name": e["name"], "date": str(e["date"])[:10],
            "venue": e.get("venue") or "", "organizer": e.get("organizer") or "",
            "respondents": e.get("respondents", 0),
            # build_events sets no low-n flag on its f2 block, so derive it here.
            # Shown-but-muted, never hidden: hiding is how people conclude the
            # system lost their activity.
            "low_n": e.get("respondents", 0) < eng.N_MIN,
            "score": score, "shown": shown, "band": band,
            "tone": _tone_for_band(band), "score_kind": kind,
            # An f3-only activity has no Form-2 report and /reports/activities/{id}
            # 404s on it — the same fallback /css already uses.
            "url": (f"/reports/activities/{e['id']}" if f2
                    else f"/reports?type=3&activity={e['id']}"),
            "f3_only": not f2,
            "speaker_names": [s["name"] for s in speakers],
            # Per-speaker scores, kept so the PERSONAL deck can read your own
            # rating instead of the event's Form-2 overall. Crediting you with
            # the whole activity's score is the misleading claim to avoid: the
            # event review rates the event, not the person who spoke at it.
            "speakers_by_rp": {s["rp_id"]: {"name": s["name"], "value": s["value"],
                                            "shown": s["shown"], "band": s["band"]}
                               for s in speakers if s.get("rp_id")},
            "rp_ids": rp_ids, "creators": creators, "lead_paths": paths,
        }
        by_event[e["id"]] = row
        order.append(e["id"])
        for rp in rp_ids:
            by_rp.setdefault(rp, []).append(e["id"])
        for u in creators:
            by_creator.setdefault(u, []).append(e["id"])
        if row["date"] >= cut:
            recent.append(e["id"])
    # build_events is already newest-first; keep that order.
    return {"by_event": by_event, "by_rp": by_rp, "by_creator": by_creator,
            "recent": recent,
            # Every event id, newest-first. `recent` is the 90-day head of this;
            # the insights walk the whole list and cut it themselves, which is
            # what lets the deck span a year without a second pass over events.
            "order": order,
            # instance_id -> org path, kept so the upcoming feed (which cannot
            # come from build_events — see _upcoming) can scope-filter without
            # re-running the instances query.
            "lead": lead}


def _upcoming(conn, index, scope, kind, *, limit=UPCOMING_N):
    """Activities still ahead of us, scope-filtered.

    NOT from the index: build_events drops any event with zero respondents, and
    an activity that hasn't happened yet has none by definition. upcoming_events
    returns form_instance ids, so the org path is joined back on the same way.
    """
    rows = st.upcoming_events(conn, limit=limit * 4)
    if not rows:
        return []
    lead = index["lead"]
    out = []
    for r in rows:
        path = lead.get(r["id"])
        if kind == "unit" and not st._path_in_scope(path, scope):
            continue
        out.append({"id": r["id"], "name": r.get("topic") or "Untitled activity",
                    "date": str(r.get("event_date"))[:10],
                    "venue": r.get("venue") or "",
                    "registered": r.get("n_registered", 0),
                    "speakers": r.get("speakers") or [],
                    "url": (f"/monitor/{r['event_token']}" if r.get("event_token")
                            else "/monitor")})
        if len(out) >= limit:
            break
    return out


# --------------------------------------------------------------------------
# panels
# --------------------------------------------------------------------------

def _css_roles(ev, *, rp_ids, users, scope, personal):
    """Which links tie this activity to the viewer, or to the viewer's team.

    THE PREDICATE IS THE WHOLE DESIGN HERE. There is no staff->activity
    attendance relation in this schema: `attendee` rows are external registrants
    keyed by event + email with no admin_user link. A staff member is tied to an
    activity only as SPEAKER (form_instance.rp_id), CREATOR (created_by, a
    username) or via the ORGANISING UNIT (lead_org_id).

    CREATING AN ACTIVITY NEVER QUALIFIES IT. `created_by` records who filled in
    the form, which is a fact about the app, not about whose work the activity
    was: an administrator sets activities up for sections all over the bureau,
    and every one of them used to land on that administrator's own card and on
    their section's. What the organising unit says is what counts, and this page
    has no route guard behind which to hide getting that wrong.

    So:
      * PERSONAL is speaker-only. "I ran the form" is not "I was involved", and
        neither is "my section ran it" — the personal view is the one place a
        claim is about YOU, so it stays the narrowest of the three.
      * TEAM is the organising unit's subtree, plus anything one of the team
        actually spoke at (a section head wants their people's engagements at
        another section's event, which is real work done by real teammates).

    "ran" survives only as a CHIP on a row that already qualified — worth saying
    out loud, never a reason to be in the list.
    """
    if personal:
        return {"spoke"} if ev["rp_ids"] & rp_ids else set()
    roles = set()
    if any(st._path_in_scope(p, scope) for p in ev["lead_paths"]):
        roles.add("unit")
    if ev["rp_ids"] & rp_ids:
        roles.add("spoke")
    if not roles:
        return roles
    if ev["creators"] & users:
        roles.add("ran")
    return roles


def _css_panel(conn, index, *, me, roll_rows, scope, kind, today):
    """Activities, personal and team. See `_css_roles` for the predicate."""
    by_event = index["by_event"]

    def _row(eid, roles):
        r = dict(by_event[eid])
        r.pop("rp_ids", None), r.pop("creators", None), r.pop("lead_paths", None)
        r.pop("speakers_by_rp", None)
        r["roles"] = sorted(roles)
        return r

    # ---- personal -------------------------------------------------------
    my_rp = {me["rp_id"]} if me.get("rp_id") else set()
    my_ids = [eid for eid in index["order"]
              if _css_roles(by_event[eid], rp_ids=my_rp, users=set(),
                            scope=scope, personal=True)]
    personal_rows = [_row(eid, {"spoke"}) for eid in my_ids
                     if eid in set(index["recent"])]

    personal = {
        "rows": personal_rows[:RECENT_N],
        "total": len(personal_rows),
        "linked": bool(me.get("rp_id")),
        "window_days": WINDOW_DAYS,
        "insights": _css_insights(index, my_ids, today, rp_ids=my_rp, names={},
                                  personal=True),
    }

    # ---- team -----------------------------------------------------------
    team = None
    if kind != "none":
        team_rp_ids = {r["rp_id"] for r in roll_rows if r.get("rp_id")}
        team_users = {r["username"] for r in roll_rows if r.get("username")}
        names = {r["rp_id"]: r["name"] for r in roll_rows if r.get("rp_id")}
        team_ids, team_rows = [], []
        recent = set(index["recent"])
        for eid in index["order"]:
            ev = by_event[eid]
            roles = _css_roles(ev, rp_ids=team_rp_ids, users=team_users,
                               scope=scope, personal=False)
            if not roles:
                continue
            team_ids.append(eid)
            if eid not in recent:
                continue
            row = _row(eid, roles)
            row["who"] = sorted(names[r] for r in ev["rp_ids"] & team_rp_ids
                                if r in names)
            team_rows.append(row)
        team = {"rows": team_rows[:RECENT_N], "total": len(team_rows),
                "window_days": WINDOW_DAYS,
                "insights": _css_insights(index, team_ids, today,
                                          rp_ids=team_rp_ids, names=names,
                                          personal=False)}
    return {"team": team, "personal": personal}


# The seven-point bands, worst last, as `band7` names them. Kept in rank order
# rather than sorted by count so a reader can see the shape of the distribution
# at a glance instead of re-reading the labels every time it changes.
_CSS_BANDS = ["Excellent", "Good", "Fair", "Poor"]
_CSS_TOO_FEW = "Too few responses to read"
_CSS_UNRATED = "No ratings yet"
# How many people the "who spoke most" slide ranks before it stops. Past this the
# bars are a hairline each and the slide has stopped answering its own question.
_CSS_TOP_SPEAKERS = 8


def _month_span(cut, today):
    """Every calendar month the window touches, oldest first, as
    ((year, month), whole) pairs.

    `whole` says the window covers that month end to end. A 90-day window starts
    and ends mid-month, so its first and last buckets count part of a month
    against months counted in full — which is fine to DRAW (the bar is a true
    count of what happened in the window) but not fine to rank. See the
    "busiest" guard in _css_insights.
    """
    out, y, m = [], cut.year, cut.month
    while (y, m) <= (today.year, today.month):
        first = date(y, m, 1)
        last = date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)
        out.append(((y, m), cut <= first and today >= last))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _month_label(key):
    return f"{_MON[key[1] - 1]} {key[0]}"


def _css_insights(index, ids, today, *, rp_ids, names, personal):
    """The Activities card's later slides.

    Every number comes off the index already in hand — the same discipline as
    `_awa_insights`, and the reason this deck costs no extra query. `ids` is the
    already-scoped, newest-first list of event ids the caller's own predicate
    let through, so the deck can never disagree with the list above it about
    which activities count.

    Returns None when there is nothing to draw. An empty chart reads as "the
    data is broken" rather than "nothing has happened yet", which is what the
    slide's own empty state says properly.
    """
    by_event = index["by_event"]
    cut_date = today - timedelta(days=INSIGHT_DAYS)
    cut = cut_date.isoformat()
    rows = [by_event[eid] for eid in ids if by_event[eid]["date"] >= cut]
    if not rows:
        return None
    total = len(rows)

    # ---- how many, month by month ---------------------------------------
    span = _month_span(cut_date, today)
    keys = [k for k, _whole in span]
    whole = {k for k, w in span if w}
    per_month = {k: 0 for k in keys}
    for r in rows:
        try:
            d = date.fromisoformat(r["date"])
        except ValueError:
            continue
        k = (d.year, d.month)
        if k in per_month:
            per_month[k] += 1
    volume = di.count_bars_geom(
        [{"name": _month_label(k), "short": _MON[k[1] - 1], "n": per_month[k]}
         for k in keys],
        caption=("Activities you spoke at, by month" if personal
                 else "Activities by month"),
        key_header="Month", value_header="Activities")

    # ---- how they were rated --------------------------------------------
    # For the personal deck the band is YOUR speaker rating, never the event's
    # Form-2 overall: the event review rates the event, and handing you its
    # score because you happened to speak there is the claim to avoid.
    counts = {b: 0 for b in _CSS_BANDS}
    too_few = unrated = 0
    for r in rows:
        if personal:
            mine = next((r["speakers_by_rp"][rp] for rp in rp_ids
                         if rp in r["speakers_by_rp"]), None)
            band = (mine or {}).get("band")
        else:
            band = r["band"]
        if not band:
            unrated += 1
        elif r["low_n"]:
            too_few += 1
        elif band in counts:
            counts[band] += 1
        else:
            unrated += 1
    mix_rows = [{"label": b, "long": f"Rated {b.lower()}", "n": counts[b]}
                for b in _CSS_BANDS]
    if too_few:
        mix_rows.append({"label": _CSS_TOO_FEW,
                         "long": f"Fewer than {eng.N_MIN} responses",
                         "n": too_few})
    if unrated:
        mix_rows.append({"label": _CSS_UNRATED,
                         "long": "Nobody has rated these yet", "n": unrated})
    rated = sum(counts.values())
    mix = [{**m, "pct": round(m["n"] * 100 / total)} for m in mix_rows]

    # ---- who spoke most --------------------------------------------------
    # Only the team's own people are ranked. An outside resource person topping
    # your section's list is true but useless — the slide is asking who among us
    # is carrying the speaking, and `names` is exactly the roster.
    speakers = None
    if not personal and names:
        roster, tally = set(names), {}
        for r in rows:
            for rp in r["rp_ids"] & roster:
                tally[rp] = tally.get(rp, 0) + 1
        ranked = sorted(tally.items(), key=lambda kv: (-kv[1], names[kv[0]]))
        if ranked:
            top_n = ranked[0][1]
            speakers = [{"label": names[rp], "long": f"{n} of {total} activities",
                         "n": n, "pct": round(n * 100 / top_n)}
                        for rp, n in ranked[:_CSS_TOP_SPEAKERS]]

    # ---- reach ------------------------------------------------------------
    responses = sum(r["respondents"] for r in rows)
    thin = sum(1 for r in rows if r["low_n"])
    biggest = max(r["respondents"] for r in rows)
    reach = {"responses": responses, "activities": total,
             "avg": round(responses / total) if total else 0,
             "thin": thin, "n_min": eng.N_MIN, "biggest": biggest,
             # Pre-grouped for the tiles. A four-figure count set as "1240" is
             # read as a year before it is read as a number.
             "responses_shown": f"{responses:,}", "biggest_shown": f"{biggest:,}"}

    # "Busiest" only when ONE month holds the top AND the window covers that
    # month end to end. On a tie the superlative is simply false, and picking
    # whichever month sorted first is how a chart ends up disagreeing with the
    # sentence printed under it. A PARTIAL month leading is not a fact about a
    # month at all — a 90-day window ends mid-month, so August could "win" on
    # sixteen days against July's thirty-one.
    peaks = [b for b in volume["bars"] if b["n"] and b["n"] == volume["ymax"]]
    busiest = (peaks[0] if len(peaks) == 1
               and keys[volume["bars"].index(peaks[0])] in whole else None)
    top_band = max((m for m in mix if m["label"] in counts), key=lambda m: m["n"],
                   default=None)
    return {
        "window_days": INSIGHT_DAYS, "months": len(keys),
        "total": total, "since": _short_date(cut),
        "volume": volume,
        "mix": mix,
        "mix_table": {"caption": ("How your activities were rated" if personal
                                 else "How the team's activities were rated"),
                      "headers": ["Rating", "Activities"],
                      "rows": [[m["label"], str(m["n"])] for m in mix]},
        "speakers": speakers,
        "speakers_table": ({"caption": "Activities spoken at, by person",
                            "headers": ["Person", "Activities"],
                            "rows": [[s["label"], str(s["n"])] for s in speakers]}
                           if speakers else None),
        "reach": reach,
        "said": {
            "volume": (f"{total} activit{'y' if total == 1 else 'ies'} since "
                       f"{_short_date(cut)}"
                       + (f" — {busiest['name']} was the busiest with "
                          f"{busiest['n']}." if busiest else ".")),
            "mix": (f"{top_band['label']} is the most common rating — "
                    f"{top_band['n']} of the {rated} with enough responses."
                    if top_band and top_band["n"] and rated else None),
            "speakers": (f"{speakers[0]['label']} spoke at the most — "
                         f"{speakers[0]['n']} of the {total}."
                         if speakers else None),
            "reach": (f"{reach['responses_shown']} "
                      f"response{'' if responses == 1 else 's'} "
                      f"across {total} activit{'y' if total == 1 else 'ies'}"
                      + (f" · {thin} still below the {eng.N_MIN}-response mark."
                         if thin else ".")
                      if responses else None),
        },
    }


def _wellness_panel(conn, *, me, user, roll, week_start, kind):
    """This week's break hours — a wall of faces, not a table of names — plus the
    eight-week habit behind it, which is what the card's later slides read."""
    weekly = st.WELLNESS_WEEKLY_HOURS
    try:
        stats = st.wellness_stats(conn, me["user_id"])
    except Exception:
        stats = None

    personal = {
        "week_start": week_start, "weekly_hours": weekly,
        "stats": stats,
        "used": 0, "left": weekly, "ring": di.ring_geom(0), "state": "none",
        "insights": _wellness_insights(
            st.wellness_pattern(conn, week_start, only_user_id=me["user_id"]),
            whose="you"),
    }
    my_row = next((r for r in roll["rows"] if r["user_id"] == me["user_id"]), None)
    if my_row:
        personal.update(_cell(my_row, weekly, me["user_id"]))

    team = None
    if kind != "none":
        cells = [_cell(r, weekly, me["user_id"], face=True) for r in roll["rows"]]
        filed = sum(1 for c in cells if c["state"] != "none")
        team = {
            "week_start": week_start, "weekly_hours": weekly,
            "cells": cells, "people": len(cells), "filed": filed,
            "used": roll["week_used"], "entitled": roll["week_entitled"],
            "pct": roll["week_pct"], "ring": di.ring_geom(roll["week_pct"]),
            "sections": roll["sections"],
            "legend": [{"key": "completed", "label": "Break taken", "tone": "green"},
                       {"key": "approved", "label": "Approved, not yet taken",
                        "tone": "accent"},
                       {"key": "pending", "label": "Waiting on approval",
                        "tone": "amber"},
                       {"key": "none", "label": "Nothing filed", "tone": "soft"}],
            "aria_label": (f"Wellness hours for {len(cells)} people this week: "
                           f"{roll['week_used']} of {roll['week_entitled']}, "
                           f"{roll['week_pct']} percent."),
            "table": {
                "caption": "Wellness break hours this week, by person",
                "headers": ["Person", "Section", "Hours used", "Hours left",
                            "Status"],
                "rows": [[c["name"], c["section"], str(c["used"]),
                          str(c["left"]), c["status_label"]] for c in cells],
            },
            "insights": _wellness_insights(
                st.wellness_pattern(conn, week_start, user), whose="the team"),
        }
    return {"team": team, "personal": personal}


_MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _short_date(iso):
    try:
        d = date.fromisoformat(str(iso)[:10])
    except ValueError:
        return str(iso)
    return f"{_MON[d.month - 1]} {d.day}"


def _wellness_insights(pat, *, whose):
    """The wellness card's later slides: geometry + one plain sentence each.

    Returns None when there is nothing to draw. An empty chart is worse than no
    chart — it reads as "the data is broken" rather than "nobody has filed yet",
    which is what the slide's own empty state says properly."""
    if not pat or not pat["claims"]:
        return None
    yours = whose == "you"
    day_names = [d["name"] for d in pat["by_day"]]
    slot_names = [s["label"] for s in pat["by_slot"]]

    when = di.heat_geom(pat["grid"], day_names, slot_names,
                        caption="Wellness breaks by day and start time")
    days = di.count_bars_geom(pat["by_day"],
                              caption="Wellness breaks by weekday",
                              key_header="Weekday", value_header="Breaks")
    weeks = di.count_bars_geom(
        [{"name": _short_date(w["week_start"]), "short": _short_date(w["week_start"]),
          "n": w["people"]} for w in pat["by_week"]],
        caption=("Weeks you took a break" if yours
                 else "People taking a break each week"),
        key_header="Week of", value_header=("Breaks" if yours else "People"))

    total = sum(a["n"] for a in pat["by_activity"]) or 1
    activity = [{**a, "pct": round(a["n"] * 100 / total)}
                for a in pat["by_activity"]]
    activity_table = {
        "caption": "What people did on their wellness break",
        "headers": ["Activity", "Breaks"],
        "rows": [[a["label"], str(a["n"])] for a in activity],
    }

    peak, mood = when["peak"], pat["mood"]
    said = {
        "when": ((f"You take yours {peak['row']}, {peak['col'].lower()}."
                  if yours else
                  f"Most breaks land {peak['row']}, {peak['col'].lower()}.")
                 if peak else None),
        "days": (f"{pat['peak_day']['name']} is the most protected day — "
                 f"{pat['peak_day']['n']} of {pat['claims']} breaks."
                 if pat["peak_day"] and pat["peak_day"]["n"] else None),
        "weeks": (f"{pat['people']} {'week' if yours else 'people'} "
                  f"{'with a break' if yours else 'took a break'} over "
                  f"{pat['weeks']} weeks." if not yours else
                  f"{pat['claims']} breaks over the last {pat['weeks']} weeks."),
        "mood": _mood_sentence(mood, yours=yours),
    }
    return {"weeks_back": pat["weeks"], "claims": pat["claims"],
            "hours": pat["hours"], "people": pat["people"],
            "since": _short_date(pat["first_week"]),
            "when": when, "days": days, "week_trend": weeks,
            "activity": activity, "activity_table": activity_table,
            "mood": mood, "said": said}


def _mood_sentence(mood, *, yours):
    """How the break landed, said only as far as the answers support.

    Two separate questions with two separate denominators, so they get two
    separate clauses — and no clause at all when nobody has filled that part of
    the reflection in."""
    who = "you" if yours else "people"
    parts = []
    if mood.get("delta") is not None and mood.get("moods"):
        if mood["delta"] > 0:
            parts.append(f"{who} finish {mood['delta']} points better than "
                         f"{'you' if yours else 'they'} started")
        elif mood["delta"] == 0:
            parts.append(f"{who} finish about where {'you' if yours else 'they'} started")
        else:
            parts.append(f"{who} finish {abs(mood['delta'])} points lower than "
                         f"{'you' if yours else 'they'} started")
    if mood.get("refreshed_pct") is not None:
        parts.append(f"{mood['refreshed_pct']}% felt refreshed "
                     f"({mood['answered']} answered)")
    if not parts:
        return None
    return (" · ".join(parts)).capitalize() + "."


_WELL_STATE = {
    "completed": ("green", "Break taken"),
    "approved": ("accent", "Approved, not yet taken"),
    "pending": ("amber", "Waiting on approval"),
    "none": ("soft", "Nothing filed"),
}


def _cell(row, weekly, me_id, *, face=False):
    """One person's week: hours, state, tone and the ring geometry."""
    used = row["used"]
    if row["completed"]:
        state = "completed"
    elif row["approved"]:
        state = "approved"
    elif row["pending"]:
        state = "pending"
    else:
        state = "none"
    tone, label = _WELL_STATE[state]
    pct = round(used * 100 / weekly) if weekly else 0
    out = {
        "used": used, "left": row["left"], "pending": row["pending"],
        "approved": row["approved"], "completed": row["completed"],
        "reflections": row["reflections"],
        "state": state, "tone": tone, "status_label": label,
        "pct": pct, "ring": di.ring_geom(pct),
        "aria": (f"{row['name']}: {used} of {weekly} hours used — "
                 f"{label.lower()}."),
    }
    if face:
        out.update(_face(row, me_id=me_id))
        # The second line of the hover/focus name popup. Built here, not in the
        # template, so the wall and the chart_table fallback say the same thing.
        out["tip"] = f"{used} of {weekly} h · {label}"
    else:
        out["name"], out["section"] = row["name"], row.get("section", "")
    return out


_WA_TONE = {"approved": "green", "pending": "amber", "noawa": "accent", "": "soft"}


def _awa_team_block(conn, user, me, period_start, *, settled, summary=None):
    """The team half of the AWA card for ONE period: the roster as faces, the
    on-site-by-weekday bars, and the slides derived from them.

    `settled` says this period's filing closed long ago — it is being worked,
    not chased — which is what the unfiled rows get called."""
    if summary is None:
        summary = st.work_arrangement_period_summary(conn, period_start, user)
    headcount = summary["headcount"]
    faces = [{**_face(r, me_id=me["user_id"]),
              "arrangement_label": r["arrangement_label"],
              "weekday_name": _weekday_name(r["weekday"]),
              "status": r["status"], "filed": r["filed"],
              "noawa": r.get("noawa", False),
              "tone": ("accent" if r.get("noawa")
                       else _WA_TONE.get(r["status"], "soft")),
              "tip": (f"{r['arrangement_label'] or 'Not filed yet'}"
                      f"{' · ' + r['status'] if r['status'] else ''}"),
              "aria": (f"{r['name']} — "
                       f"{r['arrangement_label'] or 'nothing filed'}"
                       f"{', ' + r['status'] if r['status'] else ''}.")}
             for r in summary["roster"]]
    pct = round(summary["filed"] * 100 / headcount) if headcount else 0
    return {
        "period_start": summary["period_start"],
        "period_label": summary["period_label"],
        "headcount": headcount, "filed": summary["filed"],
        "approved": summary["approved"], "pending": summary["pending"],
        "unfiled": summary["unfiled"], "noawa": summary["noawa"],
        "pct": pct, "ring": di.ring_geom(pct), "faces": faces,
        "coverage": di.bars_geom(summary["totals"], headcount),
        "insights": _awa_insights(summary, settled=settled),
    }


def _awa_panel_build(conn, *, me, user, today, kind):
    open_ps = st.work_arrangement_open_periods()
    ps_file = open_ps[0] if open_ps else None
    ps_now = st.work_arrangement_schedule_period()

    try:
        cur = st.my_work_arrangement_for(conn, me["user_id"], ps_now)
    except Exception:
        cur = None
    in_force = {"period_label": st.work_arrangement_period_label(ps_now),
                "arrangement_label": (cur or {}).get("arrangement_label"),
                "weekday_name": _weekday_name((cur or {}).get("weekday")),
                "status": (cur or {}).get("status"), "filed": bool(cur)}

    # The fortnight being WORKED — who is on-site on Tuesday. This is the
    # operational question and the card leads with it; it is never the period
    # open for filing, whose deadline falls before it even starts, so it needs
    # its own summary rather than a slice of the filing one.
    now = None
    day = None
    if kind != "none":
        now = _awa_team_block(conn, user, me, ps_now, settled=True)
        # ...and the single day, which is what someone opening the page at 9am
        # actually wants. On a weekend nobody is scheduled, so show the Monday
        # rather than an empty card nobody can act on.
        d = today
        if d.weekday() >= 5:
            d = st.work_arrangement_day_step(d, 1)
        day = st.work_arrangement_day(conn, d, user)
        day["is_today"] = (d == today)
        day["faces"] = [_face(r, me_id=me["user_id"])
                        for r in day["groups"]["onsite"]]

    # The team schedule is for approving chiefs and bureau-wide AWA grant holders;
    # everyone else on a team saw its link and got "No access" (UX telemetry,
    # December 2026: 12 refusals in 30 days).
    can_schedule = st.user_can_view_work_arrangement_schedule(conn, user)
    if not ps_file:
        return {"now": now, "day": day, "team": None, "can_schedule": can_schedule,
                "personal": {"state": "none_open", "in_force": in_force,
                             "period_label": None}}

    summary = st.work_arrangement_period_summary(conn, ps_file, user)
    deadline = summary["deadline"]
    days_left = (deadline - today).days
    state = ("closing_today" if days_left == 0
             else "open" if days_left > 0 else "closed")

    mine = next((r for r in summary["roster"] if r["user_id"] == me["user_id"]), None)
    personal = {
        "state": state, "period_label": summary["period_label"],
        "deadline_label": summary["deadline_label"], "days_left": days_left,
        "in_force": in_force,
        "filed": bool(mine and mine["filed"]),
        "noawa": bool(mine and mine.get("noawa")),
        "arrangement_label": (mine or {}).get("arrangement_label"),
        "weekday_name": _weekday_name((mine or {}).get("weekday")),
        "status": (mine or {}).get("status"),
        # Only offer the CTA when there is something to do AND the window is open.
        "can_file": bool(state in ("open", "closing_today")
                         and mine and not mine["filed"] and not mine.get("noawa")),
    }

    team = None
    if kind != "none":
        team = {**_awa_team_block(conn, user, me, ps_file, settled=False,
                                  summary=summary),
                "state": state, "deadline_label": summary["deadline_label"],
                "days_left": days_left}
    return {"now": now, "day": day, "team": team, "personal": personal,
            "can_schedule": can_schedule}


def _awa_insights(summary, *, settled=False):
    """The AWA card's later slides, all derived from the period summary already
    in hand — no extra query for any of them.

    Three questions the filing bar cannot answer: what people chose, which day
    the office empties out, and which section is still chasing.

    `settled` is a period already being worked rather than one still being
    filed for, so the rows are counted the same way but named for a fortnight
    whose deadline is long past."""
    roster = summary["roster"]
    filed = [r for r in roster if r["filed"] and not r.get("noawa")]

    # ---- what people chose ---------------------------------------------
    # `choice` marks the rows that are an actual arrangement someone picked.
    # The two that are not — "No AWA" and the unfiled — are counted in the mix
    # but must stay out of "most common", or a barely-filed period reports
    # "Not filed yet is the most common arrangement", which is not one at all.
    counts = {}
    for r in filed:
        counts[r["arrangement"]] = counts.get(r["arrangement"], 0) + 1
    noawa = sum(1 for r in roster if r.get("noawa"))
    unfiled = sum(1 for r in roster if not r["filed"] and not r.get("noawa"))
    mix_rows = [{"label": st.WORK_ARRANGEMENT_LABELS.get(code, code),
                 "long": long, "n": counts.get(code, 0), "choice": True}
                for code, _short, long in st.WORK_ARRANGEMENT_TYPES]
    mix_rows.append({"label": st.WORK_ARRANGEMENT_NOAWA, "choice": False,
                     "long": "Out of the schedule this period", "n": noawa})
    mix_rows.append({"label": "Nothing filed" if settled else "Not filed yet",
                     "long": ("No arrangement on record for this period"
                              if settled else "Still to file"),
                     "n": unfiled, "choice": False})
    mix_total = sum(m["n"] for m in mix_rows) or 1
    mix = [{**m, "pct": round(m["n"] * 100 / mix_total)}
           for m in mix_rows if m["n"] or m["label"] != st.WORK_ARRANGEMENT_NOAWA]

    # ---- which day people are away -------------------------------------
    # The stored weekday is the day OFF (CWW) or the day at home (WFH); either
    # way it is the day that person is not at their desk, which is the whole
    # question a section chief has about the fortnight.
    away = {idx: 0 for idx, _n in st.WORK_ARRANGEMENT_WEEKDAYS}
    for r in filed:
        if r.get("weekday") is not None:
            away[r["weekday"]] = away.get(r["weekday"], 0) + 1
    day_off = di.count_bars_geom(
        [{"name": name, "short": name[:3], "n": away.get(idx, 0)}
         for idx, name in st.WORK_ARRANGEMENT_WEEKDAYS],
        caption="People away from their desk, by weekday",
        key_header="Weekday", value_header="People away")

    # ---- who is still chasing ------------------------------------------
    sections = {}
    for r in roster:
        if r.get("noawa"):
            continue
        s = sections.setdefault(r["section"] or "—",
                                {"section": r["section"] or "—",
                                 "people": 0, "filed": 0})
        s["people"] += 1
        s["filed"] += 1 if r["filed"] else 0
    by_section = sorted(
        ({**s, "pct": round(s["filed"] * 100 / s["people"]) if s["people"] else 0}
         for s in sections.values()),
        key=lambda s: (s["pct"], s["section"]))

    chosen = [m for m in mix if m["choice"]]
    top = max(chosen, key=lambda m: m["n"]) if chosen else None
    filed_n = sum(m["n"] for m in chosen)
    busiest = max(day_off["bars"], key=lambda b: b["n"]) if day_off["bars"] else None
    behind = by_section[0] if len(by_section) > 1 else None
    return {
        "mix": mix, "day_off": day_off, "by_section": by_section,
        "mix_table": {"caption": ("Arrangements in force this period" if settled
                                  else "Arrangements filed for this period"),
                      "headers": ["Arrangement", "People"],
                      "rows": [[m["label"], str(m["n"])] for m in mix]},
        "section_table": {"caption": "Filing progress by section",
                          "headers": ["Section", "Filed", "People"],
                          "rows": [[s["section"], str(s["filed"]),
                                    str(s["people"])] for s in by_section]},
        "said": {
            "mix": (f"{top['label']} is the most common choice — {top['n']} of "
                    f"the {filed_n} "
                    f"{'on an arrangement' if settled else 'filed so far'}."
                    if top and top["n"] else None),
            "day_off": (f"{busiest['name']} is the emptiest day — "
                        f"{busiest['n']} away." if busiest and busiest["n"] else None),
            "sections": (f"{behind['section']} is furthest behind — "
                         f"{behind['filed']} of {behind['people']} filed."
                         if behind and behind["pct"] < 100 else None),
        },
    }


def _scope_label(conn, scope_path, rows):
    """What to call the team on the scope line.

    The unit's OWN name, looked up on org_unit.path (UNIQUE, so one indexed
    row). Naming it after the first roster row's section was fine while a scope
    was always one section, but a division — or the bureau-level unit, which is
    now the only route to a bureau-wide view — spans several, and the first one
    alphabetically is not what the viewer is looking at."""
    if not scope_path:
        return "your team"
    row = conn.execute(
        "SELECT short_name, name FROM org_unit WHERE path=? LIMIT 1",
        (scope_path,)).fetchone()
    if row and (row[0] or row[1]):
        return row[0] or row[1]
    return rows[0]["section"] if rows else "your team"


def _weekday_name(idx):
    if idx is None:
        return None
    return dict(st.WORK_ARRANGEMENT_WEEKDAYS).get(idx)


# --------------------------------------------------------------------------
# the payload
# --------------------------------------------------------------------------

def _approvals_waiting(conn, user, *, reads=None):
    """Requests waiting on THIS approver's decision, across the wellness and
    work-arrangement queues — the two share one chief gate
    (storage.user_is_approving_chief / its user_is_wellness_chief alias), so
    an AWA approver and a wellness approver are the same person here. None
    when both queues are empty (including for anyone who isn't an approving
    chief), so callers can treat "nothing to show" as a single falsy check.

    storage.pending_approval_counts is the single source of truth here — the
    nav bell (app.py's auth middleware) calls the same function, so the two
    can never disagree about what's waiting."""
    counts = reads.approvals(conn, user) if reads is not None else st.pending_approval_counts(conn, user)
    wellness, awa = counts["wellness"], counts["awa"]
    if not (wellness or awa):
        return None
    return {"wellness": wellness, "awa": awa, "total": wellness + awa}


def team_view_data(conn, user, *, get_atoms, view_memo,
                   today=None, week_start=None, reads=None):
    """Everything the Office Connect landing page renders, in one pass."""
    today = today or tz.today_local()
    week_start = week_start or st.wellness_week_start(today)

    scope_path, kind = st.team_scope_for_user(conn, user)
    profile = st.get_user_profile(conn, user["id"]) or {}
    me = {
        "user_id": user["id"],
        "username": user["username"],
        "role": user.get("role"),
        "name": profile.get("person_name") or user["username"],
        "rp_id": profile.get("rp_id"),
        "photo_url": profile.get("photo_url"),
        "avatar_kind": profile.get("avatar_kind") or st.AVATAR_DEFAULT,
        "avatar_name": profile.get("avatar_name"),
        "avatar_mood": profile.get("avatar_mood"),
        "initials": _initials(profile.get("person_name") or user["username"]),
    }

    notes = []
    if kind == "none":
        notes.append({
            "key": "unlinked",
            "text": ("Your account isn't linked to a directory record yet, so we "
                     "can't show your team or match you to activities you spoke at."),
            "url": "/me", "cta": "Complete your profile",
        })

    # Approvals waiting on YOU — surfaced before any click into either queue,
    # so a chief who approves both wellness and AWA doesn't have to open each
    # one blind just to find out whether there's anything to decide.
    approvals = _approvals_waiting(conn, user, reads=reads)
    if approvals:
        if approvals["wellness"]:
            n = approvals["wellness"]
            notes.append({
                "key": "wellness_approvals", "tone": "amber",
                "text": f"{n} wellness break{'' if n == 1 else 's'} waiting on your decision.",
                "url": "/approvals#wellness", "cta": "Review",
            })
        if approvals["awa"]:
            n = approvals["awa"]
            notes.append({
                "key": "awa_approvals", "tone": "amber",
                "text": f"{n} work arrangement request{'' if n == 1 else 's'} waiting on your decision.",
                "url": "/approvals#awa", "cta": "Review",
            })

    # The team roster, fresh (never memoised — its only sane key is the scope
    # path, which is exactly the hazard, and view_memo's key tracks the atoms,
    # which do not count admin_user: a new hire would go unnoticed).
    roll = ({"rows": [], "sections": [], "week_used": 0, "week_entitled": 0,
             "week_pct": 0, "scope_path": None} if kind == "none"
            else st.wellness_week_rollup(conn, week_start, user))

    atoms = get_atoms(conn)
    index = view_memo("oc_activity_index", (),
                      lambda: _activity_index(conn, atoms, view_memo, today))

    scope_label = ("the whole bureau" if kind == "bureau"
                   else _scope_label(conn, scope_path, roll["rows"])
                   if kind == "unit" else None)

    return {
        "me": me,
        "scope": {"path": scope_path, "kind": kind, "label": scope_label,
                  "size": len(roll["rows"])},
        "panels": {
            "wellness": _wellness_panel(conn, me=me, user=user, roll=roll,
                                        week_start=week_start, kind=kind),
            "awa": _awa_panel_build(conn, me=me, user=user, today=today, kind=kind),
            "css": {**_css_panel(conn, index, me=me, roll_rows=roll["rows"],
                                 scope=scope_path, kind=kind, today=today),
                    "upcoming": _upcoming(conn, index, scope_path, kind)},
        },
        "notes": notes,
        "approvals": approvals,
    }


# ── Team: today, by name (docs/HOME_PAGE_PLAN.md section 12, layout C) ──────

TEAM_NAMES_OPEN = 15          # larger scopes show counts, with the names one tap away

_TODAY_GROUPS = (("onsite", "In the office", "green"), ("wfh", "From home", "accent"),
                 ("field", "In the field", "accent"), ("leave", "On leave", "amber"),
                 ("dayoff", "Day off", "amber"), ("noawa", st.WORK_ARRANGEMENT_NOAWA, "soft"),
                 ("unfiled", "Nothing filed", "soft"))


def team_today(data):
    """Who is where today, by name, for the Team tab. Reads the one-day roster the page
    already built (storage.work_arrangement_day, the same rows as /work-arrangement/day),
    so it shows nobody the day page would not. None without a team or a roster."""
    day = ((data or {}).get("panels") or {}).get("awa", {}).get("day")
    if not day or data["scope"]["kind"] == "none":
        return None
    counts, groups = day["counts"], []
    for key, label, tone in _TODAY_GROUPS:
        names = [r["name"] for r in day["groups"].get(key, [])]
        if names:
            groups.append({"key": key, "label": label, "tone": tone, "n": len(names), "names": names})
    head = day.get("headcount", 0)
    away = sum(counts.get(k, 0) for k in ("wfh", "field", "leave", "dayoff"))
    unfiled = counts.get("unfiled", 0)
    return {
        "is_today": day.get("is_today", True), "weekday_name": day["weekday_name"],
        "date_label": day["date_label"], "holiday": (day.get("holiday") or {}).get("name"),
        "headcount": head, "groups": groups, "open": head <= TEAM_NAMES_OPEN,
        # "0 in the office" read as an empty office when nobody had filed at all
        "none_filed": bool(head) and unfiled == head,
        "tiles": [{"n": counts.get("onsite", 0), "label": "in the office"},
                  {"n": away, "label": "home, field or off"},
                  {"n": unfiled, "label": "nothing filed"}],
        "url": "/work-arrangement/day",
    }


def _name_list(names, limit=4):
    names = list(dict.fromkeys(n for n in names if n))
    more = len(names) - limit
    return ", ".join(names[:limit]) + (f" and {more} more" if more > 0 else "")


def team_needs(conn, user, data, tasks, bell):
    """What the team needs from this person, for the Team tab.

    `rows` is for approvers only (None for everyone else): requests to decide, by
    name, then who has not filed for the period that is open. The counts come from
    the same queues as /approvals. `mine` counts what waits on the Me tab, so the
    personal to-do no longer has to sit on Team."""
    approval_urls = ("/approvals",)
    personal = [t for t in needs_you(tasks, bell)
                if t["tone"] == "todo" and not t["url"].startswith(approval_urls)]
    out = {"rows": None, "mine": len(personal)}
    if not st.user_is_approving_chief(conn, user):
        return out
    rows = []
    wellness = st.list_wellness_approvals(conn, user)
    if wellness:
        rows.append({"key": "wellness", "icon": "🌱", "tone": "todo", "cta": "Review", "url": "/approvals#wellness",
                     "title": f"{_plural(len(wellness), 'wellness break')} to decide",
                     "detail": _name_list(c["person_name"] for c in wellness)})
    awa = st.list_work_arrangement_approvals(conn, user)
    if awa:
        rows.append({"key": "awa", "icon": "🗓️", "tone": "todo", "cta": "Review", "url": "/approvals#awa",
                     "title": f"{_plural(len(awa), 'work arrangement')} to decide",
                     "detail": _name_list(w.get("person_name") or w.get("username") for w in awa)})
    # the rest of the approvals the to-do strip and the bell know of (documents, rooms)
    approvals = next((t for t in tasks if t["key"] == "approvals"), None)
    if approvals and "document review" in approvals["detail"]:
        part = next(p for p in approvals["detail"].split(" · ") if "document review" in p)
        rows.append({"key": "documents", "icon": "📄", "tone": "todo", "cta": "Review", "url": "/approvals",
                     "title": f"{part} to decide", "detail": ""})
    seen = {r["url"] for r in rows}
    for i, b in enumerate(bell or ()):
        url = b.get("url") or ""
        if url.startswith("/approvals") and url not in seen and url not in ("/approvals",):
            seen.add(url)
            rows.append({"key": f"bell-{i}", "icon": _bell_icon(url), "tone": "todo", "cta": "Review",
                         "url": url, "title": b["text"], "detail": ""})
    team = ((data or {}).get("panels") or {}).get("awa", {}).get("team")
    if team and team.get("unfiled") and team.get("state") in ("open", "closing_today"):
        n = len(team["unfiled"])
        due = "closes today" if team["state"] == "closing_today" else f"due {team['deadline_label']}"
        rows.append({"key": "unfiled", "icon": "📝", "tone": "info", "cta": "See",
                     "url": "/work-arrangement/schedule",
                     "title": f"{n} {'has' if n == 1 else 'have'} not filed for {_short_period(team['period_label'])}",
                     "detail": f"{_name_list(team['unfiled'])} · {due}"})
    out["rows"] = rows
    return out


def team_week(data, *, chief=False, schedule=False, css_url="/css"):
    """One line per module for the Team tab; the charts sit below it, folded away."""
    if not data or data["scope"]["kind"] == "none":
        return []
    panels, rows = data["panels"], []
    w = panels["wellness"].get("team")
    if w:
        rows.append({"key": "wellness", "icon": "🌱", "title": "Wellness breaks",
                     "detail": (f"{w['filed']} of {w['people']} filed this week · {w['pct']}% of hours used"
                                if w["people"] else "Nobody on the team yet"),
                     "cta": "Open", "url": "/wellness/dashboard" if chief else "/wellness"})
    a = panels["awa"]
    now, nxt = a.get("now"), a.get("team")
    if now or nxt:
        parts = []
        if now:
            said = (now.get("insights") or {}).get("said") or {}
            parts.append(said.get("day_off") or said.get("mix")
                         or f"{now['filed']} of {now['headcount']} on an arrangement now")
        if nxt and nxt.get("state") in ("open", "closing_today"):
            parts.append(f"{nxt['filed']} of {nxt['headcount']} filed for {_short_period(nxt['period_label'])}")
        rows.append({"key": "awa", "icon": "🗓️", "title": "Work arrangement",
                     "detail": " · ".join(p.rstrip(".") for p in parts),
                     "cta": "Schedule" if schedule else "Day by day",
                     "url": "/work-arrangement/schedule" if schedule else "/work-arrangement/day"})
    c = panels["css"].get("team")
    if c:
        n, up = c["total"], len(panels["css"].get("upcoming") or [])
        detail = (f"{_plural(n, 'activity').replace('activitys', 'activities')} in the last {c['window_days']} days"
                  if n else f"None in the last {c['window_days']} days")
        rows.append({"key": "css", "icon": "📊", "title": "Activities",
                     "detail": detail + (f" · {up} coming up" if up else ""), "cta": "Open", "url": css_url})
    return rows


# ── Your to-do — the landing page as a personal task hub ─────────────────────
#
# The 30-day UX handoff: staff land here (523 views, 33 users) and leave for
# the same handful of self-service tasks — apply for a break, file a work
# arrangement, clear approvals, check an activity's roster — while the page
# leads with team analytics. This strip answers "what do I need to do?" first,
# one card per task, each with its single next step. Built straight from
# storage (not from team_view_data), so it works for an account with no
# directory link too, and one failing source never takes the others down.

_TONE_ORDER = {"todo": 0, "wait": 1, "info": 2, "done": 3}


def _plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def _task_approvals(conn, user, *, reads=None):
    counts = reads.approvals(conn, user) if reads is not None else st.pending_approval_counts(conn, user)
    import documents
    if reads is not None:
        document_reviews = reads.document_reviews(conn, user)
    else:
        document_reviews = documents.count_visible(conn, user, queue='review') if documents.enabled(conn) else 0
    n = counts["wellness"] + counts["awa"] + document_reviews
    if not n:
        return None
    parts = [p for p in (
        _plural(counts["wellness"], "wellness break") if counts["wellness"] else "",
        _plural(counts["awa"], "work arrangement") if counts["awa"] else "",
        _plural(document_reviews, "document review") if document_reviews else "") if p]
    return {"key": "approvals", "icon": "✅", "tone": "todo",
            "title": f"{_plural(n, 'request')} waiting on you",
            "detail": " · ".join(parts), "cta": "Review", "url": "/approvals"}


def _task_wellness(conn, user, today):
    uid = user["id"]
    claims = st.list_my_wellness_claims(conn, uid)
    iso = today.isoformat()
    to_check_in = [c for c in claims if c["status"] == "approved"
                   and st.wellness_check_in_ready(c)]
    if to_check_in:
        c = to_check_in[-1]                      # the oldest one still open
        more = len(to_check_in) - 1
        return {"key": "wellness", "icon": "🌱", "tone": "todo",
                "title": "Check in on your wellness break",
                "detail": f"{c['break_date']} · {c['start_time']}"
                          + (f" · and {more} more" if more else ""),
                "cta": "Check in", "url": f"/wellness/claims/{c['id']}/complete"}
    weekly = st.WELLNESS_WEEKLY_HOURS
    used = st.wellness_hours_used(conn, uid, st.wellness_week_start())
    left = max(0, weekly - used)
    left = int(left) if float(left).is_integer() else left
    pending = [c for c in claims if c["status"] == "pending" and c["break_date"] >= iso]
    if left > 0:
        detail = (f"{_plural(len(pending), 'request')} awaiting approval"
                  if pending else "Book it for any remaining workday this week.")
        return {"key": "wellness", "icon": "🌱", "tone": "todo",
                "title": f"{_plural(left, 'hour')} of wellness break left this week",
                "detail": detail, "cta": "Apply for a break", "url": "/wellness/apply"}
    if pending:
        c = pending[-1]
        return {"key": "wellness", "icon": "🌱", "tone": "wait",
                "title": "Wellness break awaiting approval",
                "detail": f"{c['break_date']} · {c['start_time']}",
                "cta": "View", "url": "/wellness"}
    return {"key": "wellness", "icon": "🌱", "tone": "done",
            "title": f"All {weekly} wellness hours booked this week",
            "detail": "Nice. Next week's open on Monday.", "cta": "View", "url": "/wellness"}


def _task_awa(conn, user, today):
    open_ps = st.work_arrangement_open_periods()
    if not open_ps:
        return None
    ps = open_ps[0]
    uid = user["id"]
    label = st.work_arrangement_period_label(ps)
    deadline = st.work_arrangement_deadline(ps)
    if st.get_work_arrangement_noawa(conn, uid, ps):
        return None                              # not on AWA — nothing to file
    approved = st.my_work_arrangement_for(conn, uid, ps)
    pending = st.my_pending_work_arrangement(conn, uid, ps)
    if pending:
        return {"key": "awa", "icon": "🗓️", "tone": "wait",
                "title": f"Work arrangement for {label} awaiting approval",
                "detail": pending.get("arrangement_label") or "",
                "cta": "View", "url": "/work-arrangement"}
    if approved:
        return {"key": "awa", "icon": "🗓️", "tone": "done",
                "title": f"Work arrangement filed for {label}",
                "detail": approved.get("arrangement_label") or "",
                "cta": "View", "url": "/work-arrangement"}
    days_left = (deadline - today).days
    if days_left < 0:
        return None                              # window already shut
    due = ("due today" if days_left == 0 else
           f"due {st.work_arrangement_deadline_label(ps)}"
           f" · {_plural(days_left, 'day')} left")
    return {"key": "awa", "icon": "🗓️", "tone": "todo",
            "title": f"File your work arrangement for {label}",
            "detail": due, "cta": "File now", "url": "/work-arrangement/file"}


def _task_office_today(conn, user, today):
    if today.weekday() >= 5:
        return None
    day = st.work_arrangement_day(conn, today, user)
    n = day["counts"]["onsite"]
    return {"key": "office", "icon": "🏢", "tone": "info",
            "title": f"{n} in the office today",
            "detail": f"{day['counts']['wfh']} from home · {day['counts']['dayoff']} off",
            "cta": "See who", "url": "/work-arrangement/day"}


def _task_calendar_today(conn, user, today):
    """"2 things on the calendar today" — the person's own items plus what is bureau-wide,
    straight to the Calendar tab. Holidays and bureau-wide banners ("MORATORIUM…") are
    background, not things to do, so they do not count."""
    items = [i for i in ocal.items_between(conn, user, today, today, scope="blend", layers=["entries", "activities"])
             if i["kind"] != "banner"]
    if not items:
        return None
    n = len(items)

    def label(i):
        return (f"{i['start_time']} " if i["start_time"] else "") + i["title"]
    more = f" · +{n - 2} more" if n > 2 else ""
    return {"key": "calendar_today", "icon": "📅", "tone": "info",
            "title": f"{n} {'thing' if n == 1 else 'things'} on the calendar today",
            "detail": " · ".join(label(i) for i in items[:2]) + more,
            "cta": "Open the calendar", "url": "/?view=calendar"}


def _task_whereabouts_mismatch(conn, user, today):
    """"Confirm where you'll be": the calendar has them on a trip but their own whereabouts say
    something else, this week or next. A soft nudge to the form, never a block."""
    mon = today - timedelta(days=today.weekday())
    ms = ocal.mismatches(conn, [user["id"]], today, mon + timedelta(days=11), kinds=("trip_conflict",))
    if not ms:
        return None
    m = ms[0]
    d = date.fromisoformat(m["day"])
    return {"key": "whereabouts_mismatch", "icon": "🧭", "tone": "todo",
            "title": "Confirm where you'll be",
            "detail": f"{m['detail']} on {d.strftime('%a, %b')} {d.day}" + (f" · +{len(ms) - 1} more" if len(ms) > 1 else ""),
            "cta": "Check my week",
            "url": f"/work-arrangement/week?week={(d - timedelta(days=d.weekday())).isoformat()}"}


def _task_activities(conn, user):
    """The activities this person's team runs that are still collecting — straight
    to their Monitor page, skipping the /css → /monitor hop (131 trips a month)."""
    if not auth.can(user["role"], "manage_event"):
        return []
    # The same team rule as the Monitor feed: an activity an admin filed for this
    # person's section is theirs to run, not only the ones they created.
    owner, team_scope, _kind = st.event_feed_scope(conn, user)
    events = [e for e in st.list_events(conn, created_by=owner, team_scope=team_scope,
                                        lifecycles={"upcoming", "ongoing"})
              if e.get("event_kind") != "outside"]
    out = []
    for e in events[:3]:
        reg, done = e.get("registered") or 0, e.get("completed") or 0
        out.append({"key": f"event-{e['id']}", "icon": "📋", "tone": "info",
                    "title": e["title"],
                    "detail": (f"{done} of {reg} finished" if reg else "No registrations yet")
                              + (" · ongoing" if e["lifecycle"] == "ongoing" else " · upcoming"),
                    "cta": "Monitor", "url": f"/monitor/{e['event_token']}"})
    return out


def home_tasks(conn, user, today=None, *, reads=None):
    """The landing page's to-do strip: what this person needs to do next,
    most urgent first (to do → waiting → for information → done)."""
    today = today or tz.today_local()
    tasks = []
    import work_inbox
    try:
        tasks.extend(work_inbox.home_rows(conn, user, today, reads=reads))
    except Exception:
        pass
    for build in (lambda: _task_approvals(conn, user, reads=reads),
                  lambda: _task_wellness(conn, user, today),
                  lambda: _task_awa(conn, user, today),
                  lambda: _task_office_today(conn, user, today),
                  lambda: _task_calendar_today(conn, user, today),
                  lambda: _task_whereabouts_mismatch(conn, user, today)):
        try:
            t = build()
        except Exception:                        # noqa: BLE001 — one source never breaks the strip
            t = None
        if t:
            tasks.append(t)
    try:
        tasks.extend(_task_activities(conn, user))
    except Exception:                            # noqa: BLE001
        pass
    tasks.sort(key=lambda t: _TONE_ORDER[t["tone"]])   # stable: keeps build order within a tone
    return tasks


# ── "Coming up" — the calendar on the landing page (office calendar C1) ──────────
#
# A slim card for the Team and Me views: the next seven days from the office
# calendar, plus who is away on a trip. It reads the SAME function the /calendar
# page does (office_calendar.items_between), so what a person may see here can never
# differ from what they may see there: visibility is decided once, in that module.
#
# Team shows items owned by the viewer's unit (or its descendants for a chief),
# or the whole bureau for a bureau-wide viewer. The calendar's section scope also
# includes bureau-wide items owned elsewhere, so narrow the home card separately.
# Me — and anyone with no directory link — shows their own plus bureau-wide items.

CAL_WEEK_DAYS = 7
CAL_WEEK_ITEMS = 5
CAL_WEEK_AWAY = 6
_CAL_SCOPE_LABEL = {"blend": "Yours and bureau-wide", "section": "Your team", "bureau": "The whole bureau"}


def _day_label(iso, today):
    d = date.fromisoformat(iso)
    if d == today:
        return "Today"
    if d == today + timedelta(days=1):
        return "Tomorrow"
    return f"{d.strftime('%a, %b')} {d.day}"


def _range_label(start, end):
    a, b = date.fromisoformat(start), date.fromisoformat(end)
    if a == b:
        return f"{a.strftime('%b')} {a.day}"
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.strftime('%b')} {a.day}–{b.day}"
    return f"{a.strftime('%b')} {a.day} – {b.strftime('%b')} {b.day}"


def calendar_week_block(conn, user, *, view, today=None):
    """The "Coming up" card's data, or None when the calendar has nothing to say about
    this account. `view` is "team" or "me"."""
    today = today or tz.today_local()
    end = today + timedelta(days=CAL_WEEK_DAYS - 1)
    ctx = ocal.viewer_context(conn, user)
    if view == "me" or ctx["kind"] == "none":
        scope = "blend"
    else:
        scope = "bureau" if ctx["kind"] == "bureau" else "section"
    items = ocal.items_between(conn, user, today, end, scope=scope)
    if view == "team" and ctx["kind"] == "unit":
        owner_ids = {unit_id for i in items if i["layer"] in ("entries", "activities")
                     for unit_id in (i.get("owner_org_ids") or [i["owner_org_id"]]) if unit_id}
        paths = {row[0]: row[1] for row in conn.execute(
            "SELECT id, path FROM org_unit WHERE id IN (%s)" % ",".join("?" * len(owner_ids)),
            sorted(owner_ids))} if owner_ids else {}
        root = ctx["scope_path"]
        items = [i for i in items if i["layer"] not in ("entries", "activities")
                 or any(path == root or path.startswith(root + "/")
                        for unit_id in (i.get("owner_org_ids") or [i["owner_org_id"]])
                        if (path := paths.get(unit_id)))]
    work = [i for i in items if i["layer"] in ("entries", "activities")]
    holidays = [i for i in items if i["layer"] == "holidays"]
    celebrating = []
    for i in items:
        if i["layer"] == "birthdays":
            d = date.fromisoformat(i["start"])
            celebrating.append({"name": i["title"].replace("🎂 ", ""), "when": bd.week_label(d, today),
                                "date": i["start"], "today": d == today})
    celebrating.sort(key=lambda c: (c["date"], c["name"].lower()))
    shown = []
    for i in work[:CAL_WEEK_ITEMS]:
        # a trip already under way is shown as today, with its real dates beside it
        first = max(i["start"], today.isoformat())
        shown.append({
            "title": i["title"], "url": i["url"], "when": _day_label(first, today),
            "is_today": first == today.isoformat(),
            "time": (i["start_time"] + (f"–{i['end_time']}" if i["end_time"] else "")
                     if i["start_time"] else i["time_note"] or ""),
            "dates": _range_label(i["start"], i["end"]) if i["end"] != i["start"] else "",
            "tone": i["tone"], "owner": i["owner_label"], "status": i["status"], "kind": i["kind"],
            "venue": i["venue"], "people": i["people"][:3], "more_people": max(len(i["people"]) - 3, 0),
            "chip": (i["css"] or {}).get("chip"), "life": (i["css"] or {}).get("lifecycle"),
        })
    away = {}
    for i in work:
        if i["kind"] != "travel" or i["status"] in ("postponed", "tentative"):
            continue
        for p in i["people"]:
            if p["role"] == "travel":
                rec = away.setdefault(p["user_id"], {**{k: p[k] for k in ("user_id", "name", "initials", "photo_url")},
                                                     "trips": []})
                rec["trips"].append({"title": i["title"], "dates": _range_label(i["start"], i["end"]),
                                     "url": i["url"], "start": i["start"]})
    away_people = sorted(away.values(), key=lambda a: (min(t["start"] for t in a["trips"]), a["name"].lower()))
    return {
        "scope": scope, "scope_label": _CAL_SCOPE_LABEL[scope],
        "range": _range_label(today.isoformat(), end.isoformat()),
        "items": shown, "n_more": max(len(work) - CAL_WEEK_ITEMS, 0), "n_total": len(work),
        "holidays": [{"title": h["title"], "when": _day_label(h["start"], today)} for h in holidays],
        "celebrating": celebrating,
        "away": away_people[:CAL_WEEK_AWAY], "n_away_more": max(len(away_people) - CAL_WEEK_AWAY, 0),
        "calendar_url": f"/calendar?scope={scope}", "add_url": f"/calendar/new?day={today.isoformat()}",
    }


# ── The Me tab: a status row and one "Needs you" list ────────────────────────
#
# docs/HOME_PAGE_PLAN.md, option C. Three numbers answer "where do I stand"
# (wellness hours left, the arrangement in force, where I'll be today), and one
# list answers "what needs me". That list is the to-do strip's actionable rows
# plus whatever the nav bell knows that the strip does not (travel deadlines,
# room and meal updates, feedback replies, the logbook reminder, decisions on
# my own requests), so the bell and the page can no longer disagree. The bell's
# rows are the ones the auth middleware already built for this request: no
# second read of any queue.

_STATUS_INFO_KEYS = {"office", "calendar_today"}       # shown by the status row and "Coming up" instead
_UPDATE_PATHS = {"/wellness", "/work-arrangement", "/my/feedback", "/rooms/mine", "/rooms/meals", "/work/updates"}
_BELL_ICONS = (("/travel", "🧳"), ("/rooms", "🏢"), ("/my/feedback", "💬"), ("/logbook", "📒"),
               ("/documents", "📄"), ("/work-arrangement", "🗓️"), ("/work", "📋"), ("/wellness", "🌱"),
               ("/calendar", "📅"), ("/approvals", "✅"))
_SHORT_DAY = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _hours(n):
    return int(n) if float(n).is_integer() else n


def _short_period(label):
    """"October 16-31, 2026" -> "Oct 16–31": the status row has a third of a phone's width."""
    words = (label or "").replace(",", "").split()
    if len(words) >= 2 and words[-1].isdigit() and len(words[-1]) == 4:
        words = words[:-1]
    return " ".join(w[:3] if w.isalpha() else w.replace("-", "–") for w in words)


def _where_today(conn, user, today):
    """Where the whereabouts form has this person today, and the next day that differs."""
    url = "/work-arrangement/week"
    if today.weekday() >= 5:
        return {"label": "Weekend", "sub": "Back on Monday", "url": url}
    days = st.whereabouts_week(conn, user["id"], st.whereabouts_week_start(today))
    iso = today.isoformat()
    now = next((d for d in days if d["iso"] == iso), None)
    label = st.whereabouts_choice_label(now) if now else "Office"
    if now and now.get("holiday"):
        label = "Holiday"
    later = next((d for d in days if d["iso"] > iso and st.whereabouts_choice_label(d) != label), None)
    sub = (f"{_SHORT_DAY[later['date'].weekday()]}: {st.whereabouts_choice_label(later)}"
           if later else "Rest of the week")
    return {"label": label, "sub": sub, "url": url}


def me_status(conn, user, today=None, *, wa_now=None, wa_label=""):
    """The Me tab's three numbers. Each part fails alone: one broken source shows
    a dash, never a missing page."""
    today = today or tz.today_local()
    out = {}
    try:
        uid = user["id"]
        weekly = st.WELLNESS_WEEKLY_HOURS
        left = max(0, weekly - st.wellness_hours_used(conn, uid, st.wellness_week_start()))
        iso = today.isoformat()
        nxt = sorted((c for c in st.list_my_wellness_claims(conn, uid)
                      if c["status"] in ("pending", "approved") and c["break_date"] >= iso),
                     key=lambda c: (c["break_date"], c["start_time"]))
        if nxt:
            d = date.fromisoformat(nxt[0]["break_date"])
            when = "Today" if d == today else _SHORT_DAY[d.weekday()]
            sub = f"{when} {nxt[0]['start_time']} · {nxt[0]['status']}"
        else:
            sub = "this week"
        out["wellness"] = {"label": f"{_hours(left)} h left", "sub": sub, "url": "/wellness"}
    except Exception:                            # noqa: BLE001
        out["wellness"] = {"label": "—", "sub": "this week", "url": "/wellness"}
    label = (wa_now or {}).get("arrangement_label") or "Not filed"
    if wa_now and wa_now.get("status") == "pending":
        label += " (pending)"
    out["awa"] = {"label": label, "sub": _short_period(wa_label), "url": "/work-arrangement"}
    try:
        out["where"] = _where_today(conn, user, today)
    except Exception:                            # noqa: BLE001
        out["where"] = {"label": "—", "sub": "", "url": "/work-arrangement/week"}
    return out


# The bell groups links by destination, never by words in a notification (which
# can include a user-supplied title). Keep each provider's text, order and count.
_BELL_TOPICS = {
    "/approvals#wellness": "wellness", "/approvals#awa": "arrangement",
    "/approvals#rooms": "room", "/approvals": "document",
    "/my/feedback": "message", "/work/updates": "message", "/wellness": "wellness",
    "/work-arrangement": "arrangement", "/work-arrangement/week": "arrangement",
    "/rooms": "room", "/calendar": "calendar", "/travel": "travel",
    "/logbook": "document", "/documents": "document", "/work": "document",
}


def notification_groups(items):
    """Present existing authorized rows. A zero-count shortcut adds nothing to the badge."""
    review, updates, links = [], [], []
    for item in items:
        url = item["url"].partition("?")[0]
        path = url.partition("#")[0]
        area = "/" + path.lstrip("/").partition("/")[0]
        topic = _BELL_TOPICS.get(url) or _BELL_TOPICS.get(path) or _BELL_TOPICS.get(area, "bell")
        if not item["count"]:
            links.append(item)
        elif (area in ("/approvals", "/travel", "/logbook") or path == "/work-arrangement/week"
              or (path.startswith(("/work/", "/documents/")) and path not in _UPDATE_PATHS)):
            review.append(dict(item, topic=topic))
        else:
            updates.append(dict(item, topic=topic))
    return review, updates, links


def _bell_icon(url):
    return next((icon for prefix, icon in _BELL_ICONS if url.startswith(prefix)), "🔔")


def needs_you(tasks, bell):
    """One list: the to-do strip's rows that ask something of the person, then the
    bell's rows the strip does not already cover, actions before updates."""
    out = [t for t in tasks if t["key"] not in _STATUS_INFO_KEYS and t["tone"] != "done"]
    urls = {t["url"] for t in out}
    approvals = any(t["key"] == "approvals" for t in out)
    for i, row in enumerate(bell or ()):
        url = row.get("url") or ""
        if not url or url in urls or url == "/work/mine":
            continue
        # the approvals row already counts wellness, arrangement and document reviews;
        # room requests are not in it
        if approvals and url.startswith("/approvals") and url != "/approvals#rooms":
            continue
        urls.add(url)
        update = url.split("#", 1)[0].split("?", 1)[0] in _UPDATE_PATHS
        out.append({"key": f"bell-{i}", "icon": _bell_icon(url), "tone": "info" if update else "todo",
                    "title": row["text"], "detail": "", "cta": "See" if update else "Open", "url": url})
    out.sort(key=lambda t: _TONE_ORDER[t["tone"]])
    return out


# ── "My week" on the Me tab (docs/HOME_PAGE_PLAN.md, option C) ───────────────
#
# Seven days from today, each with what is on MY calendar: my own and bureau-wide
# entries and activities (the "blend" scope, read through office_calendar so
# visibility is decided once), my room requests, my reported leave and my
# wellness breaks. Holidays name the day. The Team tab keeps "Coming up".

_MW_WELLNESS = ("pending", "approved")


def _plus_hours(hhmm, hours):
    try:
        h, m = (int(x) for x in hhmm.split(":"))
        mins = h * 60 + m + round(float(hours or 0) * 60)
        return f"{mins // 60 % 24:02d}:{mins % 60:02d}"
    except (AttributeError, ValueError):
        return ""


def my_week(conn, user, *, today=None):
    today = today or tz.today_local()
    end = today + timedelta(days=CAL_WEEK_DAYS - 1)
    uid = user["id"]
    items = ocal.items_between(conn, user, today, end, scope="blend")
    days = []
    for n in range(CAL_WEEK_DAYS):
        d = today + timedelta(days=n)
        days.append({"iso": d.isoformat(), "dow": d.strftime("%a"), "num": d.day,
                     "label": _day_label(d.isoformat(), today),
                     "long": f"{d.strftime('%A, %B')} {d.day}", "is_today": n == 0,
                     "weekend": d.weekday() >= 5, "holiday": "", "items": []})
    by_iso = {x["iso"]: x for x in days}

    def put(day_iso, row):
        if day_iso in by_iso:
            by_iso[day_iso]["items"].append(row)

    for i in items:
        layer = i["layer"]
        if layer == "holidays":
            if i["start"] in by_iso:
                by_iso[i["start"]]["holiday"] = i["title"]
            continue
        mine = any(p.get("user_id") == uid for p in i.get("people") or [])
        if layer in ("rooms", "leave") and not mine:
            continue
        if layer not in ("entries", "activities", "rooms", "leave"):
            continue
        tag = {"rooms": "Room", "leave": "Leave"}.get(layer, "")
        if i["status"] == "tentative":
            tag = (tag + " · " if tag else "") + ("pending" if layer == "rooms" else "tentative")
        elif i["status"] == "postponed":
            tag = (tag + " · " if tag else "") + "postponed"
        a, b = max(i["start"], today.isoformat()), min(i["end"], end.isoformat())
        for k in range((date.fromisoformat(b) - date.fromisoformat(a)).days + 1):
            day_iso = (date.fromisoformat(a) + timedelta(days=k)).isoformat()
            put(day_iso, {"title": i["title"], "url": i["url"], "tag": tag, "tone": i["tone"],
                          "start_time": i["start_time"], "time_note": i["time_note"],
                          "time": (i["start_time"] + (f"–{i['end_time']}" if i["end_time"] else "")
                                   if i["start_time"] else i["time_note"] or ""),
                          "dates": _range_label(i["start"], i["end"]) if i["end"] != i["start"] else ""})
    for c in st.list_my_wellness_claims(conn, uid):
        if c["status"] not in _MW_WELLNESS or not (today.isoformat() <= c["break_date"] <= end.isoformat()):
            continue
        stop = _plus_hours(c["start_time"], c["hours"])
        put(c["break_date"], {"title": f"Wellness break · {c['activity_label']}", "url": "/wellness",
                              "tag": "pending" if c["status"] == "pending" else "", "tone": "green",
                              "start_time": c["start_time"], "time_note": None,
                              "time": (c["start_time"] or "") + (f"–{stop}" if stop else ""), "dates": ""})
    for x in days:
        x["items"].sort(key=lambda r: (*ocal._time_rank(r), r["title"].lower()))
    return {"days": days, "n_total": sum(len(x["items"]) for x in days),
            "calendar_url": "/calendar?scope=blend", "add_url": f"/calendar/new?day={today.isoformat()}"}


# ── "My requests" on the Me tab (docs/HOME_PAGE_PLAN.md, option C) ──────────
#
# What I asked for that is still under way, each with its steps: wellness breaks,
# work-arrangement filings, room requests, supply requests and travel papers.
# Each module's own tables are read directly and only for this person; a module
# that is missing or fails is left out, never the page. "Needs you" keeps what I
# must do; a request waiting on someone else is shown here instead.

MY_REQUESTS_MAX = 6


def _steps(names, now):
    """names: the step labels in order; now: index of the current step (len = all done)."""
    return [{"label": n, "state": "done" if k < now else "now" if k == now else "todo"}
            for k, n in enumerate(names)]


def _short_day(iso):
    d = date.fromisoformat(iso)
    return f"{d.strftime('%a, %b')} {d.day}"


def _req_wellness(conn, user, today):
    out = []
    for c in st.list_my_wellness_claims(conn, user["id"]):
        if c["break_date"] < today.isoformat() or c["status"] not in ("pending", "approved"):
            continue
        waiting = c["status"] == "pending"
        out.append({"icon": "🌱", "kind": "Wellness break", "url": "/wellness",
                    "title": f"{_short_day(c['break_date'])} · {c['start_time']} · {c['activity_label']}",
                    "status": "Awaiting approval" if waiting else "Approved",
                    "tone": "wait" if waiting else "done",
                    "steps": _steps(["Filed", "Approval", "Break"], 1 if waiting else 2),
                    "sort": (0 if waiting else 1, c["break_date"])})
    return out


def _req_awa(conn, user, today):
    out = []
    for w in st.list_my_work_arrangements(conn, user["id"], limit=6):
        if w["status"] != "pending":
            continue
        out.append({"icon": "🗓️", "kind": "Work arrangement", "url": "/work-arrangement",
                    "title": f"{w['period_label']} · {w['arrangement_label']}",
                    "status": "Awaiting approval", "tone": "wait",
                    "steps": _steps(["Filed", "Approval"], 1), "sort": (0, w["period_start"])})
    return out


def _req_rooms(conn, user, today):
    import rooms
    out = []
    for r in rooms.list_for_user(conn, user["id"], upcoming_only=True, today=today, limit=20):
        waiting = r["status"] == "requested"
        out.append({"icon": "🏢", "kind": "Room", "url": "/rooms/mine",
                    "title": f"{_short_day(r['day'])} · {r['title']}",
                    "status": "Awaiting approval" if waiting else "Approved",
                    "tone": "wait" if waiting else "done",
                    "steps": _steps(["Requested", "Approval", "Meeting"], 1 if waiting else 2),
                    "sort": (0 if waiting else 1, r["day"])})
    return out


def _req_supplies(conn, user, today):
    rows = conn.execute(
        "SELECT q.id, q.control_number, q.purpose, q.approval_status, "
        " COALESCE((SELECT SUM(r.reserved_quantity) FROM supply_reservation r WHERE r.request_id=q.id),0), "
        " (SELECT COUNT(*) FROM supply_issue i WHERE i.request_id=q.id), "
        " (SELECT COUNT(*) FROM supply_issue i WHERE i.request_id=q.id AND COALESCE((SELECT a.status "
        "   FROM supply_issue_acknowledgment a WHERE a.issue_id=i.id ORDER BY a.revision DESC LIMIT 1),'pending')='pending') "
        "FROM supply_request q WHERE q.requester_id=? AND q.approval_status IN ('submitted','returned','approved') "
        "ORDER BY q.id DESC LIMIT 20", (user["id"],)).fetchall()
    out = []
    names = ["Submitted", "Approval", "Issuing", "Receipt"]
    for rid, number, purpose, status, reserved, issues, ack_pending in rows:
        if status == "submitted":
            now, label, tone = 1, "Awaiting approval", "wait"
        elif status == "returned":
            now, label, tone = 0, "Returned to you", "todo"
        elif reserved:
            now, label, tone = 2, "Being issued", "wait"
        elif ack_pending:
            now, label, tone = 3, "Confirm you received it", "todo"
        else:
            continue                              # approved, issued and received: finished
        out.append({"icon": "📦", "kind": "Supplies", "url": f"/supplies/requests/{rid}",
                    "title": f"{number or 'Request'} · {purpose}", "status": label, "tone": tone,
                    "steps": _steps(names, now), "sort": (0, str(rid))})
    return out


def _req_travel(conn, user, today):
    rows = conn.execute(
        "SELECT ref_code, kind, act_title, status, review_state FROM travel_filing "
        "WHERE user_id=? AND status IN ('open','ready') AND purged_at IS NULL "
        "ORDER BY act_start DESC, id DESC LIMIT 20", (user["id"],)).fetchall()
    kinds = {"ca": "Cash advance", "liquidation": "Liquidation", "reimbursement": "Reimbursement"}
    out = []
    for ref, kind, title, status, review in rows:
        if review == "requested":
            now, label, tone = 1, "In review", "wait"
        elif review == "changes":
            now, label, tone = 0, "Changes asked", "todo"
        elif status == "ready" or review == "approved":
            now, label, tone = 2, "Ready to submit", "todo"
        else:
            now, label, tone = 0, "Being prepared", "todo"
        out.append({"icon": "🧳", "kind": kinds.get(kind, "Travel"), "url": f"/travel/f/{ref}",
                    "title": title, "status": label, "tone": tone,
                    "steps": _steps(["Preparation", "Review", "Submission"], now), "sort": (0, ref or "")})
    return out


_REQUEST_SOURCES = (_req_wellness, _req_awa, _req_rooms, _req_supplies, _req_travel)


def my_requests(conn, user, *, today=None):
    """{"items": up to MY_REQUESTS_MAX, "n_more": int}: requests still under way,
    the ones I must act on first, then those waiting on someone, then approved ones."""
    today = today or tz.today_local()
    items = []
    for source in _REQUEST_SOURCES:
        try:
            items.extend(source(conn, user, today))
        except Exception:                          # noqa: BLE001 — a module's tables may be absent
            continue
    items.sort(key=lambda r: (_TONE_ORDER[r["tone"]], r["sort"]))
    return {"items": items[:MY_REQUESTS_MAX], "n_more": max(len(items) - MY_REQUESTS_MAX, 0)}
