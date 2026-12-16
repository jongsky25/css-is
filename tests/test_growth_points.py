"""Companion growth points from 2027 (docs/COMPANION_GROWTH_POINTS_PLAN.md): each way to earn, the old rates kept
before the change so nobody shrinks, and the board and the hub agreeing."""
from __future__ import annotations
from datetime import date, datetime, timedelta

import companion_leaderboard as lb
import growth_points as gp
import storage as st
from test_calendar_home import world, add                              # noqa: F401  (throwaway org + accounts)

N, OLD = gp.NEW, gp.OLD


def pts(w, who, source=None):
    got = gp.breakdown(w["conn"], w[who]["id"])
    return got.get(source, 0) if source else sum(got.values())


def brk(w, who, day, reflect=False, hours=1):
    c = w["conn"]
    cid = c.execute("INSERT INTO wellness_claim(user_id, week_start, break_date, start_time, hours, activity, status) "
                    "VALUES (?,?,?,'10:00',?,'exercise','completed')",
                    (w[who]["id"], st.wellness_week_start(date.fromisoformat(day)), day, hours)).lastrowid
    if reflect:
        c.execute("INSERT INTO wellness_reflection(claim_id) VALUES (?)", (cid,))
    c.commit()


def test_points_before_2027_keep_their_old_value_and_new_ones_earn_the_new_rate(world):
    brk(world, "s1", "2026-12-15", reflect=True)
    brk(world, "s1", "2027-01-12", reflect=True)
    got = {(e[2], e[1]): e[3] for e in gp.events(world["conn"], [world["s1"]["id"]])}
    assert got[("break", "2026-12-15")] == OLD["break"] and got[("reflection", "2026-12-15")] == OLD["reflection"]
    assert got[("break", "2027-01-12")] == N["break"] and got[("reflection", "2027-01-12")] == N["reflection"]
    assert N["break"] < OLD["break"]                                     # wellness was lowered to make room


def test_nobody_shrinks_at_the_change(world):
    """Everything earned in 2026 counts exactly as the old formula counted it."""
    for d in ("2026-11-02", "2026-11-03", "2026-11-10"):
        brk(world, "s1", d, reflect=d == "2026-11-02")
    old_formula = 3 * OLD["break"] + OLD["reflection"] + OLD["full_week"]
    assert sum(e[3] for e in gp.events(world["conn"], [world["s1"]["id"]])) == old_formula


def test_streak_weeks_keep_the_rate_of_their_own_week():
    run = ["2027-01-11", "2027-01-04", "2026-12-28", "2026-12-21"]
    assert gp.streak_points(run) == 2 * N["streak_week"] + 2 * OLD["streak_week"]


def awa(w, who, period, filed, status="pending", supersedes=None):
    w["conn"].execute("INSERT INTO work_arrangement(user_id, period_start, arrangement, status, created_at, supersedes_id) "
                      "VALUES (?,?,'REG',?,?,?)", (w[who]["id"], period, status, filed, supersedes))
    w["conn"].commit()


def test_awa_filed_by_its_friday_deadline_earns_once_a_period_approval_not_needed(world):
    due = st.work_arrangement_deadline("2027-01-01")                    # Friday, December 25, 2026
    awa(world, "s1", "2027-01-01", f"{due}T16:00:00")                    # on the deadline, still pending
    awa(world, "s1b", "2027-01-01", f"{due + timedelta(days=1)}T09:00:00")   # a day late
    awa(world, "d1", "2027-01-01", f"{due}T09:00:00", status="cancelled")
    awa(world, "s3", "2026-12-16", "2026-12-01T09:00:00")                # before the change
    assert pts(world, "s1", "awa_on_time") == N["awa_on_time"]
    assert pts(world, "s1b", "awa_on_time") == pts(world, "d1", "awa_on_time") == pts(world, "s3", "awa_on_time") == 0


def test_whereabouts_sent_by_the_monday_of_its_week(world):
    c = world["conn"]
    c.execute("INSERT INTO whereabouts_week(user_id, week_start, submitted_at) VALUES (?,?,?)",
              (world["s1"]["id"], "2027-01-04", "2027-01-04T08:00:00"))
    c.execute("INSERT INTO whereabouts_week(user_id, week_start, submitted_at) VALUES (?,?,?)",
              (world["s1b"]["id"], "2027-01-04", "2027-01-05T08:00:00"))
    c.commit()
    assert pts(world, "s1", "whereabouts_on_time") == N["whereabouts_on_time"]
    assert pts(world, "s1b", "whereabouts_on_time") == 0


def test_travel_claim_submitted_by_its_deadline(world):
    c = world["conn"]
    for who, sent, ref in (("s1", "2027-02-10T10:00:00", "TF-1"), ("s1b", "2027-02-20T10:00:00", "TF-2")):
        c.execute("INSERT INTO travel_filing(ref_code, user_id, kind, source_kind, act_title, act_start, act_end, "
                  "deadline_date, deadline_rule, status, submitted_at) VALUES (?,?,'reimbursement','blank','Trip',"
                  "'2027-02-01','2027-02-02','2027-02-15','after_fact','submitted',?)", (ref, world[who]["id"], sent))
    c.commit()
    assert pts(world, "s1", "travel_on_time") == N["travel_on_time"]
    assert pts(world, "s1b", "travel_on_time") == 0


def test_a_day_of_care_earns_a_point_once(world):
    uid = world["s1"]["id"]
    morning = datetime(2027, 1, 6, 8, 0)
    st.record_avatar_care(world["conn"], uid, now=morning)
    st.record_avatar_care(world["conn"], uid, now=morning + timedelta(hours=9))   # past the cooldown, same day
    st.record_avatar_care(world["conn"], uid, now=morning + timedelta(days=1))
    assert pts(world, "s1", "care_day") == 2 * N["care_day"]


def test_feedback_that_gets_fixed(world):
    c = world["conn"]
    for who, status in (("s1", "Done"), ("s1b", "New")):
        c.execute("INSERT INTO spot_feedback(created_at, user_id, page_url, message, status, updated_at) "
                  "VALUES ('2027-01-05T09:00:00',?,'/x','m',?,'2027-01-06T09:00:00')", (world[who]["id"], status))
    c.commit()
    assert pts(world, "s1", "feedback_done") == N["feedback_done"]
    assert pts(world, "s1b", "feedback_done") == 0


def test_birthday_cards_are_capped_each_month(world):
    c = world["conn"]
    others = [world[k]["id"] for k in ("s1b", "d1", "s3", "dir", "nobody")]
    for i, to in enumerate(others + [world["s1"]["id"] + 1000]):           # six cards in January
        c.execute("INSERT INTO birthday_card(to_user_id, from_user_id, year, design, message, created_at) "
                  "VALUES (?,?,2027,'d','m',?)", (to, world["s1"]["id"], f"2027-01-{10 + i:02d}T09:00:00"))
    c.commit()
    assert pts(world, "s1", "birthday_card") == gp.BIRTHDAY_MONTHLY_CAP


def css_activity(w, responses, day="2027-01-20"):
    c = w["conn"]
    eid = c.execute("INSERT INTO event(event_token, title, event_date, created_by, created_at) VALUES (?,?,?,?,?)",
                    (f"tok{responses}", "Orientation", day, w["s1"]["username"], day)).lastrowid
    fid = c.execute("INSERT INTO form_instance(survey_type, form, qr_token, event_date) VALUES (2,'F2',?,?)",
                    (f"qr{responses}", day)).lastrowid
    c.execute("INSERT INTO event_form(event_id, form_instance_id) VALUES (?,?)", (eid, fid))
    for _ in range(responses):
        c.execute("INSERT INTO response(form_instance_id, submitted_at) VALUES (?,?)", (fid, day + "T10:00:00"))
    c.commit()
    return eid


def test_css_responses_collected_reward_the_people_who_run_the_activity(world):
    eid = css_activity(world, 30)
    entry = add(world, "Orientation", people=[world["s1b"]])
    world["conn"].execute("UPDATE calendar_entry SET event_id=? WHERE id=?", (eid, entry["id"] if isinstance(entry, dict) else entry))
    world["conn"].commit()
    for who in ("s1", "s1b"):                                             # the creator and the staff on its calendar item
        assert pts(world, who, "css_10") + pts(world, who, "css_30") == N["css_10"] + N["css_30"], who
    assert pts(world, "s3") == 0                                          # nobody else; respondents are never linked


def test_css_below_ten_responses_earns_nothing_and_ten_earns_the_first_step(world):
    css_activity(world, 9)
    assert pts(world, "s1") == 0
    css_activity(world, 10, day="2027-02-03")
    assert pts(world, "s1", "css_10") == N["css_10"] and pts(world, "s1", "css_30") == 0


def test_the_board_and_the_hub_agree(world):
    brk(world, "s1", "2026-12-15", reflect=True)
    brk(world, "s1", "2027-01-05")
    css_activity(world, 12)
    board = next(r for r in lb.board(world["conn"], world["s1"], "all", "bureau", date(2027, 3, 1))["rows"]
                 if r["user_id"] == world["s1"]["id"])
    no_streak = sum(e[3] for e in gp.events(world["conn"], [world["s1"]["id"]]))
    assert board["points"] - gp.streak_points(gp.streak_weeks(
        {r[0] for r in world["conn"].execute("SELECT week_start FROM wellness_claim WHERE user_id=?",
                                            (world["s1"]["id"],))}, st.wellness_week_start(date(2027, 3, 1)))) == no_streak


def test_the_profile_lists_the_new_ways_before_they_start_and_uses_them_after():
    before = gp.ways_to_earn("2026-12-20")
    assert {w["key"] for w in before["now"]} == set(OLD) and before["coming"]
    assert {w["key"] for w in before["coming"]} == set(N)
    after = gp.ways_to_earn("2027-01-02")
    assert {w["key"] for w in after["now"]} == set(N) and not after["coming"]
    assert all(w["href"] for w in after["now"])                           # each line goes where you'd do it
