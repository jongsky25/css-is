"""Access, reporting and date boundaries on the weekly roster."""
from datetime import date
import re

import storage as st
from tests.test_arrangement_day import day_team, FRIDAY
from tests.test_work_arrangement import _client_for_id, sept, wa_org


ROSTER = "/work-arrangement/roster"


def test_daily_report_gaps_and_week_count(app_mod, day_team):
    chief = _client_for_id(app_mod, day_team["chief"]).get(ROSTER).text
    viewer = _client_for_id(app_mod, day_team["staff"][0]).get(ROSTER).text
    # Three people were asked. One reported Friday only, so has daily gaps
    # but does not count toward the two missing reports for the whole week.
    assert "2 people have yet to report this week" in chief
    assert "No report" in chief and "No report" not in viewer
    assert "yet to report" not in viewer and 'id="wr-period"' not in viewer
    for page in (chief, viewer):
        assert "Planning workshop" in page and "Working from home" in page
        assert page.count("data-weekday=") == 5
        assert 'data-selected="2026-09-04"' in page
        assert "WA-Test DivChief" not in page


def test_bureau_only_shows_basic_status_for_outsiders(app_mod, day_team):
    conn, outside = day_team["conn"], day_team["dchief"]
    chief = _client_for_id(app_mod, day_team["chief"])
    old = st.colleague_status_scope(conn)
    monday = date(2026, 8, 31)
    try:
        st.set_colleague_status_scope(conn, "bureau")
        st.mark_whereabouts_emailed(conn, outside, monday)
        st.save_whereabouts_week(conn, outside, monday, {FRIDAY: ("field", "Private destination")})
        st.save_whereabouts_week(conn, day_team["staff"][1], monday, {
            "2026-09-02": ("leave", "Private reason")})
        page = chief.get(ROSTER + "?scope=bureau").text
        assert "Private destination" not in page and "Private reason" not in page
        assert "Planning workshop" in page
        entries = [li for li in re.findall(r"<li data-short=.*?</li>", page, re.S)
                   if "WA-Test DivChief" in li]
        assert entries and all("wr-status" not in li and "wr-note" not in li for li in entries)
        assert "WA-Test DivChief" not in chief.get(ROSTER).text
        st.set_colleague_status_scope(conn, "team")
        page = chief.get(ROSTER + "?scope=bureau").text
        assert "Whole bureau" not in page and "WA-Test DivChief" not in page
    finally:
        st.set_colleague_status_scope(conn, old)
        conn.execute("DELETE FROM whereabouts WHERE user_id=?", (outside,))
        conn.execute("DELETE FROM whereabouts_week WHERE user_id=?", (outside,))
        conn.commit()


def test_week_links_and_empty_states(app_mod, day_team):
    unlinked = _client_for_id(app_mod, day_team["loner"]).get(ROSTER + "?scope=bureau").text
    assert "Complete your profile" in unlinked and "WA-Test Staff" not in unlinked
    assert 'id="wr-search"' not in unlinked
    chief = _client_for_id(app_mod, day_team["chief"])
    for day in ("2026-09-05", "2026-09-06"):
        html = chief.get(ROSTER, params={"week": day}).text
        assert 'data-selected="2026-09-04"' in html
    holiday = chief.get(ROSTER + "?week=2026-12-25").text
    assert "Christmas Day" in holiday
    assert 'href="/work-arrangement/schedule?period=2026-12-16"' in holiday
    assert 'href="/work-arrangement/week?week=2026-12-21"' in holiday
    for bad in ("9999-12-31", "0001-01-01", "invalid"):
        response = chief.get(ROSTER, params={"week": bad}, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == ROSTER
