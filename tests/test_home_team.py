"""The Team tab (docs/HOME_PAGE_PLAN.md section 12, layout C): who is where today, by name."""
from __future__ import annotations

import re

import office_connect as oc
import storage as st
import tzutil as tz
from tests.conftest import _auth_client, in_the_directory


def _day(groups, **extra):
    names = {k: [{"name": n} for n in v] for k, v in groups.items()}
    counts = {k: len(v) for k, v in names.items()}
    return {"scope": {"kind": "unit"},
            "panels": {"awa": {"day": {"groups": names, "counts": counts, "headcount": sum(counts.values()),
                                       "weekday_name": "Tuesday", "date_label": "Tuesday, October 20, 2026",
                                       "is_today": True, **extra}}}}


def test_today_names_each_group_and_counts_who_is_away():
    t = oc.team_today(_day({"onsite": ["Ana", "Ben"], "wfh": ["Cy"], "dayoff": ["Di"], "leave": [], "unfiled": ["Ed"]}))
    assert [(g["key"], g["names"]) for g in t["groups"]] == [
        ("onsite", ["Ana", "Ben"]), ("wfh", ["Cy"]), ("dayoff", ["Di"]), ("unfiled", ["Ed"])]
    assert [x["n"] for x in t["tiles"]] == [2, 2, 1]
    assert t["open"] and not t["none_filed"]


def test_today_says_nobody_has_filed_instead_of_an_empty_office():
    t = oc.team_today(_day({"onsite": [], "unfiled": ["Ana", "Ben"]}))
    assert t["none_filed"]


def test_a_large_scope_keeps_names_one_tap_away():
    people = [f"P{n}" for n in range(oc.TEAM_NAMES_OPEN + 1)]
    assert not oc.team_today(_day({"onsite": people}))["open"]


def test_no_team_means_no_strip():
    assert oc.team_today(None) is None
    assert oc.team_today({"scope": {"kind": "none"}, "panels": {"awa": {"day": None}}}) is None


def test_team_page_leads_with_today_by_name(app_mod):
    with in_the_directory(app_mod, "viewer@test.local", "manager@test.local"):
        html = _auth_client(app_mod, "viewer").get("/").text
        weekday = tz.today_local().weekday() < 5
        assert 'data-layout="me"' in html and "data-team-scope" in html       # compact top, scope in the greeting
        assert 'class="oc-scope"' not in html
        if weekday:
            today = html.index('id="tm-today-h"')
            assert today < html.index('class="oc-panels"')
            assert today < html.index('id="todo-h"') if 'id="todo-h"' in html else True
            assert "Nobody has filed a work arrangement for this period yet." in html
            assert not re.search(r"\d+ in the office today", html)             # the to-do row and the deck slide are gone
            assert 'aria-label="Who is in the office/onsite"' not in html
        # Me is untouched
        me = _auth_client(app_mod, "viewer").get("/?view=me").text
        assert 'id="tm-today-h"' not in me


def test_team_page_names_people_once_someone_has_filed(app_mod):
    with in_the_directory(app_mod, "viewer@test.local", "manager@test.local"):
        conn = st.connect(app_mod.DB)
        try:
            uid = st.get_admin_user(conn, "viewer@test.local")["id"]
            ps = st.work_arrangement_schedule_period()
            st.set_work_arrangement_reopen(conn, ps, uid, "test")
            wid = st.create_work_arrangement(conn, uid, ps, "REG")
            conn.execute("UPDATE work_arrangement SET status='approved' WHERE id=?", (wid,))
            conn.commit()
        finally:
            conn.close()
        html = _auth_client(app_mod, "section_manager").get("/").text
        strip = html[html.index('id="tm-today-h"'):html.index("</section>", html.index('id="tm-today-h"'))]
        assert 'data-group="onsite"' in strip and "LF-viewer" in strip
        assert 'data-group="unfiled"' in strip and "LF-manager" in strip
        assert "<details" not in strip                                         # a small team shows names outright


# ------------------------------------------------------------ Needs you ---

def _team(unfiled=(), state="open"):
    return {"scope": {"kind": "unit"},
            "panels": {"awa": {"day": None, "team": {"unfiled": list(unfiled), "state": state,
                                                      "period_label": "November 1-15, 2026",
                                                      "deadline_label": "Friday, October 30, 2026"}}}}


def test_staff_get_no_needs_you_list_only_the_count_waiting_on_me(app_mod):
    conn = st.connect(app_mod.DB)
    try:
        user = dict(st.get_admin_user(conn, "viewer@test.local"))
        tasks = [{"key": "awa", "icon": "x", "tone": "todo", "title": "File", "detail": "", "cta": "Go",
                  "url": "/work-arrangement/file"},
                 {"key": "office", "icon": "x", "tone": "info", "title": "5 in", "detail": "", "cta": "See",
                  "url": "/work-arrangement/day"}]
        out = oc.team_needs(conn, user, _team(["Ana"]), tasks, [{"text": "1 travel claim due", "url": "/travel", "count": 1}])
        assert out == {"rows": None, "mine": 2}                     # the filing and the travel claim
    finally:
        conn.close()


def test_an_approver_sees_who_is_waiting_and_who_has_not_filed(app_mod):
    with in_the_directory(app_mod, "viewer@test.local", "manager@test.local"):
        conn = st.connect(app_mod.DB)
        try:
            staff = dict(st.get_admin_user(conn, "viewer@test.local"))
            chief = dict(st.get_admin_user(conn, "manager@test.local"))
            conn.execute("UPDATE resource_person SET designation='Section Head' WHERE id="
                         "(SELECT rp_id FROM admin_user WHERE id=?)", (chief["id"],))
            st.create_work_arrangement(conn, staff["id"], st.work_arrangement_open_periods()[0], "REG")
            conn.commit()
            out = oc.team_needs(conn, chief, _team(["LF-manager", "B", "C", "D", "E"]), [],
                                [{"text": "1 conference room request waiting", "url": "/approvals#rooms", "count": 1}])
            rows = {r["key"]: r for r in out["rows"]}
            assert rows["awa"]["title"] == "1 work arrangement to decide" and rows["awa"]["detail"] == "LF-viewer"
            assert rows["awa"]["url"] == "/approvals#awa"
            assert rows["unfiled"]["title"] == "5 have not filed for Nov 1–15"
            assert rows["unfiled"]["detail"] == "LF-manager, B, C, D and 1 more · due Friday, October 30, 2026"
            assert [r["url"] for r in out["rows"]] == ["/approvals#awa", "/approvals#rooms", "/work-arrangement/schedule"]
            assert oc.team_needs(conn, chief, _team(["A"], state="closed"), [], [])["rows"][-1]["key"] == "awa"
        finally:
            conn.close()
        html = _auth_client(app_mod, "section_manager").get("/").text
        needs = html[html.index('id="todo-h"'):html.index("</section>", html.index('id="todo-h"'))]
        assert 'data-need="awa"' in needs and "LF-viewer" in needs and "Needs you" in needs
        staff_html = _auth_client(app_mod, "viewer").get("/").text
        assert 'id="todo-h"' not in staff_html and 'class="tm-mine"' in staff_html
        for gone in ("Your to-do", 'class="doors"', 'id="leaderboard"', 'data-tour="oc-growth"'):
            assert gone not in html and gone not in staff_html
        assert 'class="me-shortcuts"' in html
