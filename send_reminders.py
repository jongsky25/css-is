"""
Office Connect scheduled reminders
===================================

The app itself never runs a background scheduler (see retention.py's own
docstring on this) — every "email someone on a schedule, not in reaction to a
request" job lives here instead, meant to be run once a day from cron /
Windows Task Scheduler, the same way retention.py and daily_backup.py are:

    python send_reminders.py                 # every job below
    python send_reminders.py --events         # just tomorrow's event reminders
    python send_reminders.py --dry-run        # print what would be sent, send nothing

Run it once a day and leave it: the jobs that shouldn't fire daily gate
themselves on the right weekday (the digest) or the right date (the filing
nudges, the day-before reminders), so there is nothing to stagger by hand.

Jobs (each independently selectable so they can be scheduled at different
times of day; with no flags at all, every job runs):

  --events            Email every registrant with an address on file, plus the
                      activity's creator and section chief, a reminder for
                      activities happening TOMORROW.
  --wellness-expiry   Re-notify the approver of a still-pending wellness break
                      whose one-click decide link is about to expire.
  --digest            One email per approver bundling every wellness break AND
                      work arrangement still awaiting their decision — a
                      catch-all in case an individual notification was missed.
                      Weekly (Mondays), not on every run.
  --csm-rp            Email a resource person their own CSM results once their
                      session's feedback has concluded (only if they have a
                      login — the results page is not public).
  --csm-activity      Email an activity's creator + section chief its overall
                      CSM results once concluded.
  --wellness-file     Nudge staff who haven't used any of this week's wellness
                      break entitlement yet, the day before it lapses.
  --awa-file          Nudge staff with no work arrangement filed for the
                      earliest still-open period, the day before its deadline.

Requires CSS_BASE_URL (same as the live app — see app.py's _base_url) so the
links in these emails point at the real site; a mail transport configured per
mailer.py (CSS_MAIL_RELAY_* or CSS_SMTP_*); nothing is sent if neither is set.
"""
from __future__ import annotations
import argparse
import os
from datetime import date, timedelta
from urllib.parse import quote

import auth
import birthdays as bd
import calendar_ics as cics
import mailer
import storage as st
import tzutil as tz


_NO_BASE_URL = ("CSS_BASE_URL is not set, so reminder emails would carry no "
                "usable link — skipping. Set it to the site's public origin.")


def _base_url():
    """The public origin for the links in these emails, or None when it isn't
    configured. Deliberately NOT a SystemExit: run() is also called from the
    app's own scheduler loop (app._scheduler_loop), and SystemExit is a
    BaseException — an `except Exception` guard would not hold it, so a
    missing env var would take the whole scheduler down with it."""
    url = os.environ.get("CSS_BASE_URL")
    return url.rstrip("/") if url else None


def _person_name(conn, account_id):
    """Mirrors app.py's _person_name — the directory display name for an
    account, falling back to its username (email)."""
    u = st.get_admin_user_by_id(conn, account_id)
    if not u:
        return None
    rp = st.get_rp(conn, u["rp_id"]) if u.get("rp_id") else None
    return (rp["name"] if rp else None) or u["username"]


def _send(conn, feature, to, subj, body, html=None, attachments=None):
    """mailer.send() + an email_log row (docs/ADMIN_EMAIL_FEATURES_PLAN.md
    Phase 6). Every call site here is a real attempt worth logging — a
    disabled job never reaches its function at all (run() drops it from
    `jobs` before any job function runs), so there is no 'skipped_off' case
    to handle at this level."""
    result = (mailer.send(to, subj, body, html=html, attachments=attachments) if attachments
              else mailer.send(to, subj, body, html=html))
    st.log_email_send(conn, feature, to, subj, mailer.send_status(result), result.get("detail"))
    return result


def remind_tomorrows_events(conn, base, dry_run=False):
    """Email every registrant + the creator/section chief a reminder for each
    activity happening tomorrow. Self-limiting: an activity's event_date only
    ever equals "tomorrow" on one calendar day, so a once-daily run can't
    double-remind the same activity."""
    lead_days = _param(conn, "event_reminder_lead_days")
    tomorrow = (tz.today_local() + timedelta(days=lead_days)).isoformat()
    sent = 0
    for ev in st.list_events_on_date(conn, tomorrow):
        monitor_link = f"{base}/monitor/{ev['event_token']}"
        notified_accounts = set()

        creator = st.get_admin_user(conn, ev["created_by"]) if ev.get("created_by") else None
        if creator and creator.get("username"):
            creator_name = _person_name(conn, creator["id"]) or creator["username"]
            subj, body, html = mailer.event_reminder_message(
                creator_name, ev["title"], ev["event_date"], ev.get("venue"), monitor_link)
            if dry_run:
                print(f"[dry-run] event reminder -> {creator['username']} ({ev['title']})")
            else:
                _send(conn, JOB_FEATURE["events"], creator["username"], subj, body, html=html)
            notified_accounts.add(creator["id"])
            sent += 1

        lead_org_id = st.event_lead_org_id(conn, ev["id"])
        for chief_id in st.org_unit_chiefs(conn, lead_org_id):
            if chief_id in notified_accounts:
                continue
            chief = st.get_admin_user_by_id(conn, chief_id)
            if not chief or not chief.get("username"):
                continue
            chief_name = _person_name(conn, chief_id)
            subj, body, html = mailer.event_reminder_message(
                chief_name, ev["title"], ev["event_date"], ev.get("venue"), monitor_link)
            if dry_run:
                print(f"[dry-run] event reminder -> {chief['username']} ({ev['title']})")
            else:
                _send(conn, JOB_FEATURE["events"], chief["username"], subj, body, html=html)
            notified_accounts.add(chief_id)
            sent += 1

        for att in st.event_attendees_status(conn, ev["id"]):
            if not att.get("email"):
                continue
            token = auth.make_recovery_token(att["id"])
            link = f"{base}/e/{ev['event_token']}/resume?rt={quote(token)}"
            subj, body, html = mailer.event_reminder_message(
                att["name"], ev["title"], ev["event_date"], ev.get("venue"), link)
            if dry_run:
                print(f"[dry-run] event reminder -> {att['email']} ({ev['title']})")
            else:
                _send(conn, JOB_FEATURE["events"], att["email"], subj, body, html=html)
            sent += 1
    return sent


_ALL_JOBS = {"events", "wellness_expiry", "digest", "csm_rp", "csm_activity",
            "wellness_file", "awa_file", "whereabouts",
            "whereabouts_nudge", "whereabouts_rollup", "calendar_css_nudge",
            "birthday_coordinators", "birthday_month", "birthday_greeting",
            "calendar_day_before", "travel_filing_due", "documents", "work_updates", "intake_digest",
            "supplies_digest"}

# job name -> the admin toggle that can switch it off (see /admin/email).
JOB_FEATURE = {
    "documents": "job_documents",
    "work_updates": "job_work_updates",
    "intake_digest": "job_intake_digest",
    "events": "job_events",
    "wellness_expiry": "job_wellness_expiry",
    "digest": "job_digest",
    "csm_rp": "job_csm_rp",
    "csm_activity": "job_csm_activity",
    "wellness_file": "job_wellness_file",
    "awa_file": "job_awa_file",
    "whereabouts": "job_whereabouts",
    "whereabouts_nudge": "job_whereabouts_nudge",
    "whereabouts_rollup": "job_whereabouts_rollup",
    "calendar_css_nudge": "job_calendar_css_nudge",
    "birthday_coordinators": "job_birthday_coordinators",
    "birthday_month": "job_birthday_month",
    "birthday_greeting": "job_birthday_greeting",
    "calendar_day_before": "job_calendar_day_before",
    "travel_filing_due": "job_travel_filing_due",
    "supplies_digest": "job_supplies_digest",
}

import email_params
from email_params import PARAMS, param as _param   # noqa: E402 - admin-tunable knobs live in email_params


def remind_wellness_expiring(conn, base, dry_run=False):
    """Re-notify the approver of any still-pending wellness break whose
    one-click decide link is about to expire. The reminder mints a FRESH
    token (a new 14-day window), not a resend of the original — the old one
    would be about to stop verifying anyway. Marked per claim once sent, so
    the days-wide catch-up window can't turn into a daily nag."""
    max_age_days = auth._WELLNESS_DECIDE_MAX_AGE // 86400
    min_age_days = max_age_days - _param(conn, "wellness_expiry_days_before")
    dash_link = f"{base}/approvals#wellness"
    sent = 0
    for claim_id in st.list_stale_pending_wellness_claims(conn, min_age_days, max_age_days):
        claim = st.get_wellness_claim(conn, claim_id)
        if not claim or claim["status"] != "pending":
            continue
        reminded = 0
        for approver_id in st.get_approvers_for(conn, claim["user_id"]):
            approver = st.get_admin_user_by_id(conn, approver_id)
            if not approver or not approver.get("username"):
                continue
            approver_name = _person_name(conn, approver_id)
            token = auth.make_wellness_decide_token(claim_id, approver_id)
            decide_base = f"{base}/wellness/decide/{claim_id}?token={quote(token)}"
            subj, body, html = mailer.wellness_pending_reminder_message(
                approver_name, claim["person_name"], claim["break_date"],
                claim["start_time"], claim["hours"], dash_link,
                approve_link=f"{decide_base}&action=approve",
                deny_link=f"{decide_base}&action=deny")
            if dry_run:
                print(f"[dry-run] wellness expiry reminder -> {approver['username']} "
                      f"(claim {claim_id})")
            else:
                _send(conn, JOB_FEATURE["wellness_expiry"], approver["username"], subj, body,
                     html=html)
            sent += 1
            reminded += 1
        # Only once something actually went out: a claim whose chain has no
        # reachable approver yet hasn't been reminded, so don't record it as
        # though it had.
        if reminded and not dry_run:
            st.mark_wellness_decide_reminded(conn, claim_id)
    return sent


def send_csm_results_to_rps(conn, base, dry_run=False):
    """Email a resource person their own CSM results once their session's
    feedback has concluded. Only sent when the RP has a login (an
    admin_user account) — the results page requires signing in, so there's
    nowhere useful to send an external speaker with no account."""
    sent = 0
    for row in st.list_concluded_rp_forms_pending_csm_email(conn, _param(conn, "csm_results_delay_days")):
        # No account = no way to reach the (login-gated) results page yet — leave
        # unmarked so this is retried once the RP does get one, rather than a
        # skip that can no longer notify them if that ever changes.
        account = st.get_admin_user_by_rp(conn, row["rp_id"])
        if not account or not account.get("username"):
            continue
        ev = st.get_event_by_id(conn, row["event_id"]) if row["event_id"] else None
        results_path = st.event_rp_results_url(conn, row["event_id"]) if ev else None
        if not ev or not results_path:
            continue
        rp = st.get_rp(conn, row["rp_id"])
        link = f"{base}{results_path}"
        subj, body, html = mailer.csm_rp_results_message(
            rp["name"] if rp else None, row["topic"], ev["title"], link)
        if dry_run:
            print(f"[dry-run] CSM results (RP) -> {account['username']} ({row['topic']})")
        else:
            _send(conn, JOB_FEATURE["csm_rp"], account["username"], subj, body, html=html)
            st.mark_form_csm_results_emailed(conn, row["form_id"])
        sent += 1
    return sent


def send_csm_results_to_activity(conn, base, dry_run=False):
    """Email an activity's creator + section chief its overall CSM results
    once concluded — mirrors send_csm_results_to_rps, but the per-activity
    summary rather than one speaker's own numbers."""
    sent = 0
    for event_id in st.list_concluded_events_pending_csm_email(conn, _param(conn, "csm_results_delay_days")):
        ev = st.get_event_by_id(conn, event_id)
        report_path = st.event_report_url(conn, event_id)
        if not ev or not report_path:
            continue
        link = f"{base}{report_path}"
        notified_accounts = set()

        creator = st.get_admin_user(conn, ev["created_by"]) if ev.get("created_by") else None
        if creator and creator.get("username"):
            creator_name = _person_name(conn, creator["id"]) or creator["username"]
            subj, body, html = mailer.csm_activity_results_message(
                creator_name, ev["title"], link)
            if dry_run:
                print(f"[dry-run] CSM results (activity) -> {creator['username']} ({ev['title']})")
            else:
                _send(conn, JOB_FEATURE["csm_activity"], creator["username"], subj, body,
                     html=html)
            notified_accounts.add(creator["id"])
            sent += 1

        lead_org_id = st.event_lead_org_id(conn, event_id)
        for chief_id in st.org_unit_chiefs(conn, lead_org_id):
            if chief_id in notified_accounts:
                continue
            chief = st.get_admin_user_by_id(conn, chief_id)
            if not chief or not chief.get("username"):
                continue
            chief_name = _person_name(conn, chief_id)
            subj, body, html = mailer.csm_activity_results_message(chief_name, ev["title"], link)
            if dry_run:
                print(f"[dry-run] CSM results (activity) -> {chief['username']} ({ev['title']})")
            else:
                _send(conn, JOB_FEATURE["csm_activity"], chief["username"], subj, body, html=html)
            notified_accounts.add(chief_id)
            sent += 1

        if not dry_run:
            st.mark_event_csm_results_emailed(conn, event_id)
    return sent


def remind_wellness_to_file(conn, base, dry_run=False):
    """Nudge staff who haven't used any of this week's 2-hour wellness
    entitlement yet — breaks can only be scheduled Monday-Friday, so unused
    hours lapse once the week's Friday passes."""
    today = tz.today_local()
    if today.weekday() != _param(conn, "wellness_file_weekday"):
        return 0
    week_start = st.wellness_week_start(today)
    friday_label = (date.fromisoformat(week_start) + timedelta(days=4)).isoformat()
    link = f"{base}/wellness/apply"
    sent = 0
    for staffer in st.staff_without_wellness_claim_this_week(conn, week_start):
        name = _person_name(conn, staffer["id"])
        subj, body, html = mailer.wellness_file_reminder_message(name, friday_label, link)
        if dry_run:
            print(f"[dry-run] wellness file reminder -> {staffer['username']}")
        else:
            _send(conn, JOB_FEATURE["wellness_file"], staffer["username"], subj, body, html=html)
        sent += 1
    return sent


def remind_awa_to_file(conn, base, dry_run=False):
    """Nudge staff with no work arrangement filed yet for the earliest
    still-open period, timed for the day before its Friday filing deadline —
    self-limiting to that one day, same trick as remind_wellness_to_file."""
    today = tz.today_local()
    open_periods = st.work_arrangement_open_periods()
    if not open_periods:
        return 0
    period_start = open_periods[0]
    lead_days = _param(conn, "awa_file_lead_days")
    if today != st.work_arrangement_deadline(period_start) - timedelta(days=lead_days):
        return 0
    label = st.work_arrangement_period_label(period_start)
    deadline_label = st.work_arrangement_deadline_label(period_start)
    link = f"{base}/work-arrangement/file"
    sent = 0
    for staffer in st.staff_without_work_arrangement(conn, period_start):
        name = _person_name(conn, staffer["id"])
        subj, body, html = mailer.work_arrangement_file_reminder_message(
            name, label, deadline_label, link)
        if dry_run:
            print(f"[dry-run] AWA file reminder -> {staffer['username']} ({label})")
        else:
            _send(conn, JOB_FEATURE["awa_file"], staffer["username"], subj, body, html=html)
        sent += 1
    return sent


def send_whereabouts_weekly(conn, base, dry_run=False):
    """The Monday "where will you be this week?" email: each staff member gets
    their Monday-Friday already plotted from their filed work arrangement, with a
    signed one-click link to confirm or change it to Office / Field / Leave.

    Sent on the configured weekday, with one day of catch-up so a Space that was
    asleep at 7am Monday still sends on Tuesday. Never twice for the same week:
    each send is recorded per person, so the daily sweep and any manual re-run
    skip anyone already emailed."""
    win = _whereabouts_window(conn, "whereabouts_weekday")
    if not win:
        return 0
    _today, monday = win
    if len(st.holidays_between(conn, monday, monday + timedelta(days=4))) >= 5:
        return 0                    # a week with no working day has nothing to report
    label = st.whereabouts_week_label(monday)
    defaults = st.whereabouts_defaults(conn, monday)
    import office_calendar as oc
    people = oc.birthday_people(conn)
    sent = 0
    for staffer in st.whereabouts_recipients(conn, monday):
        days = st.whereabouts_week(conn, staffer["id"], monday, defaults=defaults)
        week_events, week_more = [], 0
        if st.calendar_email_extras(conn, staffer["id"])["week"]:
            acct = st.get_admin_user_by_id(conn, staffer["id"])
            if acct:
                week_events, week_more = oc.week_ahead(conn, acct, monday)
        week_birthdays = []
        if people and st.bday_notify_pref(conn, staffer["id"]):
            week_birthdays = [(c["name"], f"{c['date']:%a}") for c in oc.celebrants_between(
                conn, oc.viewer_paths(conn, staffer["id"]), monday, monday + timedelta(days=6), people=people)]
        plotted = [(d["label"], st.whereabouts_choice_label(d)
                    + (f" — {d['note']}" if d["choice"] == "field" and d["note"] else ""))
                   for d in days]
        token = auth.make_whereabouts_token(staffer["id"], monday.isoformat())
        link = f"{base}/whereabouts/week?token={quote(token)}"
        name = _person_name(conn, staffer["id"])
        subj, body, html = mailer.whereabouts_week_message(name, label, plotted, link, birthdays=week_birthdays,
                                                          events=week_events, events_more=week_more)
        if dry_run:
            print(f"[dry-run] whereabouts -> {staffer['username']} ({label})")
        else:
            res = _send(conn, JOB_FEATURE["whereabouts"], staffer["username"], subj, body,
                        html=html)
            # Only a send that actually went out is recorded as emailed, so a
            # relay outage retries tomorrow instead of silently skipping the week.
            if mailer.send_status(res) == "sent":
                st.mark_whereabouts_emailed(conn, staffer["id"], monday)
        sent += 1
    return sent


def _whereabouts_window(conn, param_key, offset=0):
    """(today, monday) when today is the job's weekday (+ `offset`) or the day
    after it (one day of catch-up), else None. Always within Mon-Fri."""
    today = tz.today_local()
    day = _param(conn, param_key) + offset
    if today.weekday() not in (day, day + 1) or today.weekday() > 4:
        return None
    return today, st.whereabouts_week_start(today)


def nudge_whereabouts(conn, base, dry_run=False):
    """The day after the Monday email, nudge anyone who hasn't answered it —
    once per person per week. Never the same day the Monday email itself went
    out (a catch-up send must not be followed by an instant nudge)."""
    win = _whereabouts_window(conn, "whereabouts_weekday", offset=1)
    if not win:
        return 0
    today, monday = win
    label = st.whereabouts_week_label(monday)
    sent = 0
    for p in st.whereabouts_nonresponders(conn, monday):
        if p["nudged_at"]:
            continue
        emailed = conn.execute(
            "SELECT emailed_at FROM whereabouts_week WHERE user_id=? AND week_start=?",
            (p["id"], monday.isoformat())).fetchone()[0] or ""
        if emailed[:10] >= today.isoformat():
            continue
        token = auth.make_whereabouts_token(p["id"], monday.isoformat())
        link = f"{base}/whereabouts/week?token={quote(token)}"
        subj, body, html = mailer.whereabouts_nudge_message(
            _person_name(conn, p["id"]), label, link)
        if dry_run:
            print(f"[dry-run] whereabouts nudge -> {p['username']} ({label})")
        else:
            res = _send(conn, JOB_FEATURE["whereabouts_nudge"], p["username"], subj, body,
                        html=html)
            if mailer.send_status(res) == "sent":
                st.mark_whereabouts_nudged(conn, p["id"], monday)
        sent += 1
    return sent


def nudge_calendar_css(conn, base, dry_run=False):
    """The day after a TRAINING that lived only on the calendar, ask whoever added it
    whether to collect feedback — once per item (css_nudged_at). Skips anything that
    already looks like an activity. A dry run never marks, so it can be repeated."""
    import office_calendar as oc
    today = tz.today_local()
    sent = 0
    for c in st.cal_css_nudge_candidates(conn, today):
        creator = st.get_admin_user(conn, c["created_by"])
        if not creator or not creator.get("username"):
            continue
        entry = st.cal_get(conn, c["id"])
        if oc.activity_candidates_for_entry(conn, entry):
            if not dry_run:
                st.cal_mark_css_nudged(conn, c["id"])       # already an activity: never ask
            continue
        when = _human_range(c["start_date"], c["end_date"])
        link = f"{base}/calendar/entries/{c['id']}"
        subj, body, html = mailer.calendar_css_nudge_message(
            _person_name(conn, creator["id"]) or creator["username"], c["title"], when, link)
        if dry_run:
            print(f"[dry-run] calendar CSS nudge -> {creator['username']} ({c['title']})")
        else:
            res = _send(conn, JOB_FEATURE["calendar_css_nudge"], creator["username"], subj,
                        body, html=html)
            if mailer.send_status(res) == "sent":
                st.cal_mark_css_nudged(conn, c["id"])
        sent += 1
    return sent


def _human_range(start, end=None):
    a = date.fromisoformat(start)
    if not end or end == start:
        return f"{a:%B} {a.day}, {a.year}"
    b = date.fromisoformat(end)
    return f"{a:%B} {a.day} – {b:%B} {b.day}, {b.year}"


def _already_sent(conn, feature, to, subject):
    """Has this exact email already gone to this person? The birthday jobs are idempotent by
    asking the email log, so a catch-up run or a manual re-run never doubles up."""
    return bool(conn.execute("SELECT 1 FROM email_log WHERE feature=? AND recipient=? AND subject=? "
                             "AND status IN ('sent', 'not_configured') LIMIT 1", (feature, to, subject)).fetchone())


def send_calendar_day_before(conn, base, dry_run=False):
    """The day before a calendar entry starts, remind everyone on it — one email per person listing
    all of tomorrow's. CSS activities (an entry linked to one) are left to the existing day-before
    activity reminder (`events`), so nobody is told twice. Honours the person's own switch, and the
    email log makes a re-run harmless."""
    import office_calendar as oc
    tomorrow = tz.today_local() + timedelta(days=1)
    sent = 0
    for uid, entries in oc.entries_starting_on(conn, tomorrow).items():
        acct = st.get_admin_user_by_id(conn, uid)
        if not acct or not acct["active"] or not st.calendar_email_extras(conn, uid)["daybefore"]:
            continue
        items = []
        ics = []
        for e in entries:
            full = st.cal_get(conn, e["id"])
            if full:
                ics.append(cics.entry_event(full, base))
            when = (e["start_time"] + (f"–{e['end_time']}" if e["end_time"] else "")) if e["start_time"] else "All day"
            items.append({"title": e["title"], "when": when, "where": e["venue"] or "",
                          "url": f"{base}/calendar/entries/{e['id']}"})
        subj, body, html = mailer.calendar_day_before_message(
            _person_name(conn, uid) or acct["username"], f"{tomorrow:%A, %B} {tomorrow.day}", items,
            f"{base}/calendar?scope=mine&day={tomorrow.isoformat()}")
        subj = f"{subj} ({tomorrow:%b} {tomorrow.day})"
        if _already_sent(conn, JOB_FEATURE["calendar_day_before"], acct["username"], subj):
            continue
        if dry_run:
            print(f"[dry-run] calendar day-before -> {acct['username']} ({len(items)})")
        else:
            _send(conn, JOB_FEATURE["calendar_day_before"], acct["username"], subj, body, html=html,
                  attachments=[cics.attachment(ics, "tomorrow.ics")] if ics else None)
        sent += 1
    return sent


def _travel_recipient(conn, acct):
    """Where a travel reminder goes: the person's directory email, else their login."""
    rp = st.get_rp(conn, acct["rp_id"]) if acct.get("rp_id") else None
    return ((rp or {}).get("email") or "").strip() or acct["username"]


def send_travel_filing_due(conn, base, dry_run=False):
    """One email a day per person listing their travel claims that are due within the lead days
    (or overdue) and any submitted cash advance whose activity is over with no liquidation filed.
    Withdrawn and submitted filings are never mentioned. The subject carries the date, so the
    email log makes a re-run the same day harmless."""
    import travel
    if not travel.enabled(conn):
        return 0
    today = tz.today_local()
    horizon = (today + timedelta(days=_param(conn, "travel_filing_lead_days"))).isoformat()
    per_user = {}
    for f in travel._rows(conn, "SELECT * FROM travel_filing WHERE status IN ('open','ready') "
                                "AND deadline_date IS NOT NULL AND deadline_date<=? "
                                "ORDER BY deadline_date, id", (horizon,)):
        per_user.setdefault(f["user_id"], {"due": [], "cas": []})["due"].append(f)
    import travel_rules
    import travel_checklist
    for f in travel._rows(conn, "SELECT * FROM travel_filing WHERE kind='ca' AND status IN ('open','ready') "
                                "AND deadline_date IS NULL AND act_start>? ORDER BY act_start, id", (today.isoformat(),)):
        hand_in = travel_rules.ca_hand_in_by(conn, f["act_start"])
        if hand_in.isoformat() <= horizon:                  # DM 2026-0521: at FMS 3 working days before departure
            urgent = travel_checklist.truthy(travel.answers_of(f).get("urgent_travel"))
            when = ("Urgent: hand in to FMS as soon as possible" if urgent else
                    "Hand in to FMS today" if hand_in == today else
                    f"Hand in to FMS by {hand_in:%b} {hand_in.day}" if hand_in > today else
                    f"Late for FMS (was due {hand_in:%b} {hand_in.day})")
            per_user.setdefault(f["user_id"], {"due": [], "cas": []})["due"].append({**f, "_when": when})
    for (uid,) in conn.execute("SELECT DISTINCT user_id FROM travel_filing WHERE kind='ca' "
                               "AND status='submitted' AND act_end<?", (today.isoformat(),)).fetchall():
        cas = travel.unliquidated_cas(conn, uid, today)
        if cas:
            per_user.setdefault(uid, {"due": [], "cas": []})["cas"] = cas
    sent = 0
    for uid, got in sorted(per_user.items()):
        acct = st.get_admin_user_by_id(conn, uid)
        if not acct or not acct["active"]:
            continue
        to = _travel_recipient(conn, acct)
        items = [{"title": f["act_title"], "kind": f["kind"], "url": f"{base}/travel/f/{f['ref_code']}",
                  "when": f.get("_when") or travel.deadline_words(f, today)[0] or ""} for f in got["due"]]
        owed = [{"title": f["act_title"], "url": f"{base}/travel/f/{f['ref_code']}"} for f in got["cas"]]
        subj, body, html = mailer.travel_filing_due_message(
            _person_name(conn, uid) or acct["username"], items, owed, f"{base}/travel")
        subj = f"{subj} ({today:%b} {today.day})"
        if _already_sent(conn, JOB_FEATURE["travel_filing_due"], to, subj):
            continue
        if dry_run:
            print(f"[dry-run] travel filing due -> {to} ({len(items)} due, {len(owed)} to liquidate)")
        else:
            _send(conn, JOB_FEATURE["travel_filing_due"], to, subj, body, html=html)
        sent += 1
    return sent


def send_supplies_digest(conn, base, dry_run=False):
    """A weekly summary to each supply custodian: open stock warnings and approved requests still to hand
    over or waiting for stock. Stock warnings stay in-app all week; this is the one email about them.
    Nothing is sent when there is nothing to chase."""
    import supplies as supplies_mod
    import supplies_mail
    if not supplies_mod.enabled(conn) or tz.today_local().weekday() != _param(conn, "supplies_digest_weekday"):
        return 0
    digest = supplies_mail.digest_for(conn)
    if not digest:
        return 0
    today = tz.today_local()
    week_label = f"{today.strftime('%B')} {today.day}"
    sent = 0
    for custodian in supplies_mail.custodians(conn):
        to = custodian.get("username")
        if not to or "@" not in to:
            continue
        subj, body, html = mailer.supply_digest_message(
            _person_name(conn, custodian["id"]), week_label, digest, f"{base}/supplies/warnings")
        if _already_sent(conn, JOB_FEATURE["supplies_digest"], to, subj):
            continue
        if dry_run:
            print(f"[dry-run] supplies digest -> {to} ({digest['warning_count']} warnings, "
                  f"{digest['to_issue']} to hand over, {digest['awaiting_stock']} waiting)")
        else:
            _send(conn, JOB_FEATURE["supplies_digest"], to, subj, body, html=html)
        sent += 1
    return sent


def send_birthday_greetings(conn, base, dry_run=False):
    """Greet each celebrant on their birthday -- or on the last working day before it when it falls
    on a weekend or holiday. Mandatory for everyone with a birthday on file (no opt-out; removing the
    birthday is the way out). A greeting is never sent late: if the day was missed, nothing goes.
    Once per person per year (the email log, keyed on a subject that carries the year)."""
    import office_calendar as oc
    today = tz.today_local()
    sent = 0
    hols = {y: st.holidays_between(conn, date(y, 1, 1) - timedelta(days=14), date(y, 12, 31))
            for y in (today.year, today.year + 1)}              # a Jan birthday is greeted in late Dec
    for p in oc.birthday_people(conn):
        acct = st.get_admin_user_by_id(conn, p["user_id"])
        if not acct or not acct["active"] or not acct["username"]:
            continue
        for year, hol in hols.items():
            when = bd.email_send_date(p["month"], p["day"], year,
                                      lambda d: d.weekday() < 5 and d.isoformat() not in hol)
            if when != today:
                continue
            subj, body, html = mailer.birthday_greeting_message(p["name"], p["user_id"] + year, base)
            subj = f"{subj} ({year})"
            if _already_sent(conn, JOB_FEATURE["birthday_greeting"], acct["username"], subj):
                continue
            if dry_run:
                print(f"[dry-run] birthday greeting -> {acct['username']}")
            else:
                _send(conn, JOB_FEATURE["birthday_greeting"], acct["username"], subj, body, html=html)
            sent += 1
    return sent


def send_birthday_coordinators(conn, base, dry_run=False):
    """The day before a birthday, tell each celebration coordinator an admin ticked (OPTIONAL: with
    nobody ticked this sends nothing). A coordinator only hears about people who chose to share
    their birthday with them, and never about themselves. Once per coordinator per day."""
    import office_calendar as oc
    coordinators = st.birthday_coordinators(conn)
    if not coordinators:
        return 0
    tomorrow = tz.today_local() + timedelta(days=1)
    people = oc.birthday_people(conn)
    sent = 0
    for co in coordinators:
        cel = oc.celebrants_between(conn, oc.viewer_paths(conn, co["id"]), tomorrow, tomorrow, people=people)
        if not cel:
            continue
        subj, body, html = mailer.birthday_tomorrow_message(
            _person_name(conn, co["id"]) or co["username"], f"{tomorrow:%A, %B} {tomorrow.day}",
            [(c["name"], c["unit"]) for c in cel], f"{base}/calendar/birthdays?month={tomorrow.month}")
        if _already_sent(conn, JOB_FEATURE["birthday_coordinators"], co["username"], subj):
            continue
        if dry_run:
            print(f"[dry-run] birthday tomorrow -> {co['username']} ({len(cel)})")
        else:
            _send(conn, JOB_FEATURE["birthday_coordinators"], co["username"], subj, body, html=html)
        sent += 1
    return sent


def send_birthday_month(conn, base, dry_run=False):
    """On the first working day of the month (or, if the app was asleep, any day through the 7th that
    has not been sent yet), each coordinator gets the month's celebrants shared with them."""
    import office_calendar as oc
    coordinators = st.birthday_coordinators(conn)
    today = tz.today_local()
    if not coordinators or today < oc.first_working_day(conn, today.year, today.month) or today.day > 7:
        return 0
    first = today.replace(day=1)
    last = (first.replace(year=first.year + (first.month == 12), month=first.month % 12 + 1)) - timedelta(days=1)
    label = f"{first:%B %Y}"
    people = oc.birthday_people(conn)
    sent = 0
    for co in coordinators:
        cel = oc.celebrants_between(conn, oc.viewer_paths(conn, co["id"]), first, last, people=people)
        if not cel:
            continue
        subj, body, html = mailer.birthday_month_message(
            _person_name(conn, co["id"]) or co["username"], label,
            [(f"{c['date']:%a} {c['date'].day}", c["name"], c["unit"]) for c in cel],
            f"{base}/calendar/birthdays?month={first.month}")
        if _already_sent(conn, JOB_FEATURE["birthday_month"], co["username"], subj):
            continue
        if dry_run:
            print(f"[dry-run] birthday month -> {co['username']} ({len(cel)})")
        else:
            _send(conn, JOB_FEATURE["birthday_month"], co["username"], subj, body, html=html)
        sent += 1
    return sent


def _rollup_calendar_lines(conn, staff, monday):
    """Extra lines for a chief's Tuesday roll-up: staff whose own report disagrees with the
    calendar this week (a trip they reported as Office/Leave, or leave on a day an item lists them).
    Names and days only — never the item's title, which may not be the chief's to read."""
    import office_calendar as oc
    names = {}
    for m in oc.mismatches(conn, list(staff), monday, monday + timedelta(days=4),
                           kinds=("trip_conflict", "leave_on_entry")):
        d = date.fromisoformat(m["day"])
        what = ("reported something other than Field on a day the calendar has them on a trip"
                if m["kind"] == "trip_conflict" else "is on leave on a day a calendar item lists them")
        names.setdefault(staff[m["user_id"]], []).append(f"{d:%a} {d.day}: {what}")
    return [f"{n} — " + "; ".join(v) for n, v in sorted(names.items(), key=lambda kv: kv[0].lower())]


def send_whereabouts_rollup(conn, base, dry_run=False):
    """Tuesday by default (alongside the staff nudge), tell each chief who among
    the staff they approve for is still undeclared. Skips a chief with nobody
    missing; once per chief per week; and never counts someone whose Monday
    email only went out today (a catch-up send)."""
    win = _whereabouts_window(conn, "whereabouts_rollup_weekday")
    if not win:
        return 0
    today, monday = win
    label = st.whereabouts_week_label(monday)
    link = f"{base}/work-arrangement/day"
    sent = 0
    for chief_id, e in st.whereabouts_rollups(conn, monday, before=today).items():
        chief = st.get_admin_user_by_id(conn, chief_id)
        if not chief or not chief.get("username"):
            continue
        lines = _rollup_calendar_lines(conn, e["staff"], monday)
        subj, body, html = mailer.whereabouts_rollup_message(
            _person_name(conn, chief_id), label, e["missing"], e["total"], link, calendar_lines=lines)
        if dry_run:
            print(f"[dry-run] whereabouts roll-up -> {chief['username']} "
                  f"({len(e['missing'])} undeclared)")
        else:
            res = _send(conn, JOB_FEATURE["whereabouts_rollup"], chief["username"], subj,
                        body, html=html)
            if mailer.send_status(res) == "sent":
                st.mark_whereabouts_rollup_sent(conn, chief_id, monday)
        sent += 1
    return sent


def send_approvals_digest(conn, base, dry_run=False):
    """One email per approver bundling EVERY wellness break and work
    arrangement still awaiting their decision — a catch-all in case an
    individual pending-approval notification was missed or lost. Skips an
    approver who has nothing pending; never sent to someone with an empty
    digest.

    Weekly, not daily: the same items stay pending until they're decided, so
    a digest on every run would re-list them every morning and train people
    to ignore it. Gated to one weekday, like the filing nudges below."""
    if tz.today_local().weekday() != _param(conn, "digest_weekday"):
        return 0
    wellness_by_approver = {}
    for (claim_id,) in conn.execute("SELECT id FROM wellness_claim WHERE status='pending' ORDER BY id"):
        claim = st.get_wellness_claim(conn, claim_id)
        if not claim:
            continue
        line = (f"{claim['person_name']} — {claim['break_date']} {claim['start_time']} "
               f"({claim['hours']}h)")
        for approver_id in st.get_approvers_for(conn, claim["user_id"]):
            wellness_by_approver.setdefault(approver_id, []).append(line)

    awa_by_approver = {}
    for (wa_id,) in conn.execute("SELECT id FROM work_arrangement WHERE status='pending' ORDER BY id"):
        wa = st.get_work_arrangement(conn, wa_id)
        if not wa:
            continue
        line = f"{wa['person_name']} — {wa['period_label']} ({wa['arrangement_label']})"
        for approver_id in st.get_approvers_for(conn, wa["user_id"]):
            awa_by_approver.setdefault(approver_id, []).append(line)

    wellness_link = f"{base}/approvals#wellness"
    awa_link = f"{base}/approvals#awa"
    sent = 0
    for approver_id in set(wellness_by_approver) | set(awa_by_approver):
        approver = st.get_admin_user_by_id(conn, approver_id)
        if not approver or not approver.get("username"):
            continue
        approver_name = _person_name(conn, approver_id)
        wellness_lines = wellness_by_approver.get(approver_id, [])
        awa_lines = awa_by_approver.get(approver_id, [])
        subj, body, html = mailer.approvals_digest_message(
            approver_name, wellness_lines, awa_lines, wellness_link, awa_link)
        if dry_run:
            print(f"[dry-run] approvals digest -> {approver['username']} "
                  f"({len(wellness_lines)} wellness, {len(awa_lines)} AWA)")
        else:
            _send(conn, JOB_FEATURE["digest"], approver["username"], subj, body, html=html)
        sent += 1
    return sent


# Set once the back catalogue has been baselined (see
# storage.baseline_csm_results_emailed). Keyed in app_setting rather than done
# at column-add time, so it is still correct on a database that took the
# columns in an earlier deploy.
_BASELINE_SETTING = "csm_results_baselined"


def _baseline_once(conn, dry_run=False):
    """Before the CSM jobs ever send: stamp everything that concluded BEFORE
    this feature existed, so the first sweep announces nothing retroactively.
    A no-op on every later run."""
    if st.get_setting(conn, _BASELINE_SETTING) == "1":
        return
    delay_days = _param(conn, "csm_results_delay_days")
    if dry_run:
        events = st.list_concluded_events_pending_csm_email(conn, delay_days)
        forms = st.list_concluded_rp_forms_pending_csm_email(conn, delay_days)
        print(f"[dry-run] would baseline {len(events)} past activity/activities and "
              f"{len(forms)} speaker session(s) as already-announced, sending nothing")
        return
    n_events, n_forms = st.baseline_csm_results_emailed(conn, delay_days)
    st.set_setting(conn, _BASELINE_SETTING, "1")
    print(f"Baselined {n_events} past activity/activities and {n_forms} speaker "
          f"session(s) as already-announced (no email sent for the back catalogue).")


def run(db_path="css_is.db", dry_run=False, jobs=None):
    """Run the selected jobs (all of them if `jobs` is None/empty). Returns a
    {job_name: emails_sent} report — empty when there is no CSS_BASE_URL to
    build links with, which is a skip, not a failure."""
    base = _base_url()
    if not base:
        print(_NO_BASE_URL)
        return {}
    jobs = set(jobs) if jobs else set(_ALL_JOBS)
    email_params.install_policy(db_path)
    conn = st.connect(db_path)
    report = {}
    try:
        st.init_db(conn)
        # CLI flags/callers choose which jobs to consider; the admin toggle
        # can only subtract from that set, never add to it. A disabled job
        # is reported as absent, not as 0, so a report can tell "didn't run"
        # apart from "ran, sent nothing".
        disabled = {j for j in jobs if not st.email_feature_enabled(conn, JOB_FEATURE[j])}
        jobs -= disabled
        if dry_run:
            for j in sorted(disabled):
                print(f"{j}: skipped (turned off in /admin/email)")
        _baseline_once(conn, dry_run=dry_run)
        if "events" in jobs:
            report["events"] = remind_tomorrows_events(conn, base, dry_run=dry_run)
        if "wellness_expiry" in jobs:
            report["wellness_expiry"] = remind_wellness_expiring(conn, base, dry_run=dry_run)
        if "digest" in jobs:
            report["digest"] = send_approvals_digest(conn, base, dry_run=dry_run)
        if "csm_rp" in jobs:
            report["csm_rp"] = send_csm_results_to_rps(conn, base, dry_run=dry_run)
        if "csm_activity" in jobs:
            report["csm_activity"] = send_csm_results_to_activity(conn, base, dry_run=dry_run)
        if "wellness_file" in jobs:
            report["wellness_file"] = remind_wellness_to_file(conn, base, dry_run=dry_run)
        if "awa_file" in jobs:
            report["awa_file"] = remind_awa_to_file(conn, base, dry_run=dry_run)
        if "whereabouts" in jobs:
            report["whereabouts"] = send_whereabouts_weekly(conn, base, dry_run=dry_run)
        if "whereabouts_nudge" in jobs:
            report["whereabouts_nudge"] = nudge_whereabouts(conn, base, dry_run=dry_run)
        if "whereabouts_rollup" in jobs:
            report["whereabouts_rollup"] = send_whereabouts_rollup(conn, base, dry_run=dry_run)
        if "calendar_day_before" in jobs:
            report["calendar_day_before"] = send_calendar_day_before(conn, base, dry_run=dry_run)
        if "work_updates" in jobs:
            import work_digests
            report["work_updates"] = work_digests.deliver(conn, base, dry_run=dry_run)
        if "intake_digest" in jobs:
            import documents_intake_digest
            report["intake_digest"] = documents_intake_digest.deliver(conn, base, dry_run=dry_run)
        if "documents" in jobs:
            import documents_notify
            report["documents"] = documents_notify.deliver(conn, base, dry_run=dry_run)
        if "travel_filing_due" in jobs:
            report["travel_filing_due"] = send_travel_filing_due(conn, base, dry_run=dry_run)
        if "supplies_digest" in jobs:
            report["supplies_digest"] = send_supplies_digest(conn, base, dry_run=dry_run)
        if "birthday_greeting" in jobs:
            report["birthday_greeting"] = send_birthday_greetings(conn, base, dry_run=dry_run)
        if "birthday_coordinators" in jobs:
            report["birthday_coordinators"] = send_birthday_coordinators(conn, base, dry_run=dry_run)
        if "birthday_month" in jobs:
            report["birthday_month"] = send_birthday_month(conn, base, dry_run=dry_run)
        if "calendar_css_nudge" in jobs:
            report["calendar_css_nudge"] = nudge_calendar_css(conn, base, dry_run=dry_run)
    finally:
        conn.close()
    return report


def main():
    ap = argparse.ArgumentParser(description="Office Connect scheduled reminder emails.")
    ap.add_argument("--db", default="css_is.db")
    ap.add_argument("--dry-run", action="store_true",
                    help="Print what would be sent; send nothing.")
    ap.add_argument("--events", action="store_true", help="Tomorrow's event reminders.")
    ap.add_argument("--wellness-expiry", action="store_true",
                    help="Re-notify approvers of soon-to-expire pending wellness breaks.")
    ap.add_argument("--digest", action="store_true",
                    help="Send each approver a digest of everything still pending on them.")
    ap.add_argument("--csm-rp", action="store_true",
                    help="Email resource persons their own CSM results once concluded.")
    ap.add_argument("--csm-activity", action="store_true",
                    help="Email an activity's creator/chief its overall CSM results.")
    ap.add_argument("--wellness-file", action="store_true",
                    help="Nudge staff who haven't filed a wellness break this week.")
    ap.add_argument("--awa-file", action="store_true",
                    help="Nudge staff who haven't filed a work arrangement for the open period.")
    ap.add_argument("--whereabouts", action="store_true",
                    help="Email each staff member their week to confirm Office/Field/Leave.")
    ap.add_argument("--whereabouts-nudge", action="store_true",
                    help="Nudge staff who haven't answered the Monday whereabouts email.")
    ap.add_argument("--whereabouts-rollup", action="store_true",
                    help="Tell each chief who in their area hasn't reported their week.")
    ap.add_argument("--calendar-css-nudge", action="store_true",
                    help="Ask the creator of a past calendar-only training if they want feedback.")
    ap.add_argument("--calendar-day-before", action="store_true",
                    help="Remind people on a calendar entry that starts tomorrow.")
    ap.add_argument("--travel-filing-due", action="store_true",
                    help="Remind people of travel claims that are due soon or overdue.")
    ap.add_argument("--supplies-digest", action="store_true",
                    help="Email each supply custodian the weekly summary of warnings and requests to hand over.")
    ap.add_argument("--birthday-greeting", action="store_true",
                    help="Greet people on their birthday (or the working day before a weekend one).")
    ap.add_argument("--birthday-coordinators", action="store_true",
                    help="Tell birthday coordinators who has a birthday tomorrow.")
    ap.add_argument("--birthday-month", action="store_true",
                    help="Send birthday coordinators the month's celebrants.")
    ap.add_argument("--documents", action="store_true", help="Deliver document notices and schedule deadlines.")
    args = ap.parse_args()

    jobs = {j for j, flag in (("documents", args.documents), ("events", args.events),
                              ("wellness_expiry", args.wellness_expiry),
                              ("digest", args.digest),
                              ("csm_rp", args.csm_rp),
                              ("csm_activity", args.csm_activity),
                              ("wellness_file", args.wellness_file),
                              ("awa_file", args.awa_file),
                              ("whereabouts", args.whereabouts),
                              ("whereabouts_nudge", args.whereabouts_nudge),
                              ("whereabouts_rollup", args.whereabouts_rollup),
                              ("calendar_css_nudge", args.calendar_css_nudge),
                              ("calendar_day_before", args.calendar_day_before),
                              ("travel_filing_due", args.travel_filing_due),
                              ("supplies_digest", args.supplies_digest),
                              ("birthday_greeting", args.birthday_greeting),
                              ("birthday_coordinators", args.birthday_coordinators),
                              ("birthday_month", args.birthday_month)) if flag}
    # run() treats a missing CSS_BASE_URL as a skip, because the in-process
    # caller must not be killed by it. On the command line it IS a failure:
    # exit non-zero so a cron/Task Scheduler run reports it instead of
    # looking like a quiet night with nothing to send.
    if not _base_url():
        raise SystemExit(_NO_BASE_URL)
    report = run(db_path=args.db, dry_run=args.dry_run, jobs=jobs or None)
    for job, n in report.items():
        print(f"{job}: {n} email(s) {'would be ' if args.dry_run else ''}sent")


if __name__ == "__main__":
    main()
