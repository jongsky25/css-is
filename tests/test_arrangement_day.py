"""Verify what the daily roster shows to each kind of viewer."""
from datetime import date

import pytest

import storage as st
from tests.test_work_arrangement import _approved, _at, _client_for_id, _open, sept, wa_org


DAY = "/work-arrangement/day"
FRIDAY = "2026-09-04"


@pytest.fixture()
def day_team(sept, monkeypatch):
    conn, staff = sept["conn"], sept["staff"]
    _approved(sept, staff[0])
    st.create_work_arrangement(conn, staff[1], _open(), "WFH", 4)
    _at(monkeypatch, date.fromisoformat(FRIDAY))
    monday = date(2026, 8, 31)
    try:
        for uid in staff[:3]:
            st.mark_whereabouts_emailed(conn, uid, monday)
        st.save_whereabouts_week(conn, staff[2], monday, {FRIDAY: ("field", "Planning workshop")})
        yield sept
    finally:
        for uid in staff[:3]:
            conn.execute("DELETE FROM whereabouts WHERE user_id=?", (uid,))
            conn.execute("DELETE FROM whereabouts_week WHERE user_id=?", (uid,))
        conn.commit()


def test_reporting_gaps_only_visible_to_schedule_viewers(app_mod, day_team):
    staff = _client_for_id(app_mod, day_team["staff"][0]).get(DAY).text
    chief = _client_for_id(app_mod, day_team["chief"]).get(DAY).text
    for html in (staff, chief):
        assert "WA-Test Staff0" in html and "WA-Test DivChief" not in html
        assert "Planning workshop" in html and "Reported this week" in html
        assert "Pending approval" in html and "Friday WFH" in html
    assert 'data-filter="missing"' not in staff and "data-missing" not in staff
    assert "Not reported" not in staff and 'href="/work-arrangement/schedule?' not in staff
    assert 'data-filter="missing"' in chief and chief.count("data-missing") == 2
    assert 'href="/work-arrangement/schedule?period=2026-09-01"' in chief


def test_calendar_source_keeps_private_trip_note_out(app_mod, day_team, monkeypatch):
    uid = day_team["staff"][0]
    monkeypatch.setattr(st, "cal_travel_defaults", lambda *args, **kwargs: {
        (uid, FRIDAY): {"public": False, "note": "Private destination"}
    })
    html = _client_for_id(app_mod, day_team["chief"]).get(DAY).text
    assert "Calendar trip" in html and "Private destination" not in html


def test_empty_states_and_navigation(app_mod, day_team):
    unlinked = _client_for_id(app_mod, day_team["loner"]).get(DAY).text
    assert "Complete your profile" in unlinked and "WA-Test Staff" not in unlinked
    chief = _client_for_id(app_mod, day_team["chief"])
    weekend = chief.get(DAY + "?day=2026-09-05").text
    assert "weekend" in weekend and "Back to today" in weekend
    assert 'href="/work-arrangement/day?day=2026-09-07"' in weekend
    assert 'href="/work-arrangement/day?day=2026-09-04"' in weekend
    holiday = chief.get(DAY + "?day=2026-12-25").text
    assert "Christmas Day" in holiday
    assert 'href="/work-arrangement/roster?week=2026-12-25"' in holiday
    assert 'href="/work-arrangement/week?week=2026-12-25"' in holiday
    assert 'href="/work-arrangement/schedule?period=2026-12-16"' in holiday
    for html in (unlinked, weekend, holiday):
        assert 'id="wd-search"' not in html and 'data-filter="' not in html
    for value in ("0001-01-01", "9999-12-16", "9999-12-31", "2026-02-30"):
        response = chief.get(DAY, params={"day": value}, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"] == DAY
