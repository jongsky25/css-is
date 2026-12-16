"""Companion growth points: the one calculation (docs/COMPANION_GROWTH_POINTS_PLAN.md).

Before START only wellness earned points, at the old rates, and those keep their value so no companion shrinks.
From START, wellness earns less and other features earn too: filing the AWA on time, the weekly whereabouts report,
travel claims on time, daily companion care, Spot Feedback marked Done, birthday cards and CSS responses collected.

Every point is an event (user, day, source, points) worked out from records the app already keeps, so nothing is
stored twice and a change of rules needs no migration. The current streak is added on top, as before."""
from __future__ import annotations

from datetime import date, timedelta

START = "2027-01-01"            # the first AWA period of 2027 (owner decision, December 16, 2026)

# Before START (unchanged from the first wellness release).
OLD = {"break": 10, "reflection": 5, "full_week": 5, "streak_week": 2}
# From START.
NEW = {"break": 5, "reflection": 3, "full_week": 3, "streak_week": 1,
       "awa_on_time": 10, "whereabouts_on_time": 2, "travel_on_time": 10, "care_day": 1,
       "feedback_done": 5, "birthday_card": 2, "css_10": 5, "css_30": 5}
BIRTHDAY_MONTHLY_CAP = 10
CSS_STEPS = ((10, "css_10"), (30, "css_30"))

# How each source reads on the profile, in the order it is listed there.
LABELS = {
    "break": "Take a wellness break", "reflection": "Write a reflection afterwards",
    "full_week": "Use your full 2 hours in a week", "streak_week": "Each week of an unbroken streak",
    "awa_on_time": "File your AWA by its Friday deadline", "whereabouts_on_time": "Send your weekly whereabouts by Monday",
    "travel_on_time": "Submit a travel claim by its deadline", "care_day": "Care for your companion (once a day)",
    "feedback_done": "Send Spot Feedback that gets fixed", "birthday_card": "Send a coworker a birthday card",
    "css_10": "Collect 10 CSS responses for an activity you run", "css_30": "Reach 30 CSS responses for that activity",
}
LINKS = {"break": "/wellness/apply", "reflection": "/wellness", "full_week": "/wellness/apply",
         "awa_on_time": "/work-arrangement", "whereabouts_on_time": "/whereabouts", "travel_on_time": "/travel",
         "care_day": "/wellness", "feedback_done": "/my/feedback", "streak_week": "/wellness",
         "birthday_card": "/birthday/cards", "css_10": "/css", "css_30": "/css"}


def _rate(source, day):
    if source in OLD and day < START:
        return OLD[source]
    return NEW[source] if day >= START else 0


def _day(value):
    return (value or "")[:10]


def _users(user_ids):
    return None if user_ids is None else {int(u) for u in user_ids}


def events(conn, user_ids=None):
    """[(user_id, day 'YYYY-MM-DD', source, points)] for everything that earned points. `user_ids` limits it."""
    import storage as st
    want = _users(user_ids)
    keep = (lambda uid: True) if want is None else (lambda uid: uid in want)
    out = []

    def who(col):
        """SQL to keep only the wanted people, so one person's points do not scan everyone's records."""
        if want is None:
            return "", ()
        return f" AND {col} IN ({','.join('?' * len(want))})", tuple(sorted(want))

    def add(uid, day, source, pts=None):
        if uid is None or not keep(uid) or not day:
            return
        pts = _rate(source, day) if pts is None else pts
        if pts:
            out.append((uid, day, source, pts))

    # ---- wellness: every date, old rate before START and new rate after
    w, wp = who("user_id")
    for uid, day in conn.execute("SELECT user_id, break_date FROM wellness_claim WHERE status='completed'" + w, wp):
        add(uid, _day(day), "break")
    cw, cwp = who("c.user_id")
    for uid, day in conn.execute("SELECT c.user_id, c.break_date FROM wellness_reflection r "
                                 "JOIN wellness_claim c ON c.id=r.claim_id WHERE 1=1" + cw, cwp):
        add(uid, _day(day), "reflection")
    for uid, wk in conn.execute("SELECT user_id, week_start FROM wellness_claim WHERE status='completed'" + w +
                                " GROUP BY user_id, week_start HAVING SUM(hours) >= ?", wp + (st.WELLNESS_WEEKLY_HOURS,)):
        add(uid, _day(wk), "full_week")

    # ---- from START only
    # AWA: the first filing for a period, if it came by the period's Friday deadline. Approval is not needed.
    for uid, period, filed in conn.execute(
            "SELECT user_id, period_start, MIN(created_at) FROM work_arrangement "
            "WHERE period_start >= ? AND status != 'cancelled' AND supersedes_id IS NULL" + w +
            " GROUP BY user_id, period_start", (START,) + wp):
        try:
            on_time = _day(filed) and date.fromisoformat(_day(filed)) <= st.work_arrangement_deadline(period)
        except (TypeError, ValueError):
            on_time = False
        if on_time:
            add(uid, _day(period), "awa_on_time")
    # Whereabouts: the week's report sent by its Monday.
    for uid, monday, sent in conn.execute("SELECT user_id, week_start, submitted_at FROM whereabouts_week "
                                          "WHERE submitted_at IS NOT NULL AND week_start >= ?" + w, (START,) + wp):
        if _day(sent) <= _day(monday):
            add(uid, _day(monday), "whereabouts_on_time")
    # Travel: a claim with a deadline, submitted by it.
    for uid, sent, due in conn.execute(
            "SELECT user_id, submitted_at, deadline_date FROM travel_filing WHERE status='submitted' "
            "AND deadline_date IS NOT NULL AND deadline_date != '' AND submitted_at >= ?" + w, (START,) + wp):
        if _day(sent) <= _day(due):
            add(uid, _day(sent), "travel_on_time")
    # Daily care: one counted care a day.
    for uid, day in conn.execute("SELECT user_id, day FROM avatar_care_day WHERE day >= ?" + w, (START,) + wp):
        add(uid, _day(day), "care_day")
    # Spot Feedback marked Done (not a duplicate of another item).
    dup = "duplicate_of" in {r[1] for r in conn.execute("PRAGMA table_info(spot_feedback)")}
    for uid, done in conn.execute(
            "SELECT user_id, updated_at FROM spot_feedback WHERE status='Done' AND user_id IS NOT NULL "
            "AND updated_at >= ?" + (" AND duplicate_of IS NULL" if dup else "") + w, (START,) + wp):
        add(uid, _day(done), "feedback_done")
    # Birthday cards sent, at most BIRTHDAY_MONTHLY_CAP points a month.
    month_total = {}
    bw, bwp = who("from_user_id")
    for uid, sent in conn.execute("SELECT from_user_id, created_at FROM birthday_card WHERE created_at >= ?" + bw +
                                  " ORDER BY created_at, id", (START,) + bwp):
        key = (uid, _day(sent)[:7])
        pts = min(NEW["birthday_card"], BIRTHDAY_MONTHLY_CAP - month_total.get(key, 0))
        if pts > 0:
            month_total[key] = month_total.get(key, 0) + pts
            add(uid, _day(sent), "birthday_card", pts)
    # CSS collected: per activity held from START, to its creator and the staff on its calendar item.
    usernames = {name.lower(): uid for uid, name in conn.execute("SELECT id, username FROM admin_user")
                 if name}
    for event_id, held, creator, n in conn.execute(
            "SELECT e.id, e.event_date, e.created_by, COUNT(r.id) FROM event e "
            "JOIN event_form ef ON ef.event_id=e.id JOIN response r ON r.form_instance_id=ef.form_instance_id "
            "WHERE e.event_date >= ? AND r.submitted_at IS NOT NULL GROUP BY e.id", (START,)):
        team = {usernames.get((creator or "").lower())}
        team |= {uid for (uid,) in conn.execute(
            "SELECT p.user_id FROM calendar_entry_person p JOIN calendar_entry c ON c.id=p.entry_id "
            "WHERE c.event_id=?", (event_id,))}
        for need, source in CSS_STEPS:
            if n >= need:
                for uid in team - {None}:
                    add(uid, _day(held), source)
    return out


def _streak_weeks(conn, user_id, today=None):
    """The Mondays of the current unbroken run of weeks with a completed break (as storage.wellness_streak)."""
    import storage as st
    weeks = {r[0] for r in conn.execute("SELECT DISTINCT week_start FROM wellness_claim "
                                        "WHERE user_id=? AND status='completed'", (user_id,))}
    return streak_weeks(weeks, st.wellness_week_start(today) if today else st.wellness_week_start())


def streak_weeks(weeks, this_week):
    cur = date.fromisoformat(str(this_week))
    if cur.isoformat() not in weeks:
        cur -= timedelta(days=7)
    run = []
    while cur.isoformat() in weeks:
        run.append(cur.isoformat())
        cur -= timedelta(days=7)
    return run


def streak_points(run):
    return sum(_rate("streak_week", wk) for wk in run)


def total(conn, user_id):
    """All-time points for one person: every event plus the current streak."""
    return sum(e[3] for e in events(conn, [user_id])) + streak_points(_streak_weeks(conn, user_id))


def breakdown(conn, user_id):
    """{source: points} for one person, the current streak included, for the profile."""
    out = {}
    for _uid, _day_, source, pts in events(conn, [user_id]):
        out[source] = out.get(source, 0) + pts
    streak = streak_points(_streak_weeks(conn, user_id))
    if streak:
        out["streak_week"] = streak
    return out


def by_user(conn, start=None, end=None):
    """{user_id: points} from events between start and end (inclusive, 'YYYY-MM-DD'); all events when no window.
    The streak is not included: a period board counts what was earned in the period, as it did before."""
    out = {}
    for uid, day, _source, pts in events(conn):
        if start and not (start <= day <= end):
            continue
        out[uid] = out.get(uid, 0) + pts
    return out


def _rows(rates):
    return [{"key": k, "label": label, "points": rates[k], "href": LINKS.get(k, "")}
            for k, label in LABELS.items() if k in rates]


def ways_to_earn(today=None):
    """{"now": [{key, label, points, href}], "coming": [...] or [], "start": START} for the profile: the rates that
    apply today, and before START the rates that start then, so nobody is surprised on the day."""
    import tzutil as tz
    today = str(today or tz.today_local())
    if today >= START:
        return {"now": _rows(NEW), "coming": [], "start": START}
    return {"now": _rows(OLD), "coming": _rows(NEW), "start": START}
