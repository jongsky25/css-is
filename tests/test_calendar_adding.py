"""Faster adding (calendar refinement phase 5): the overlap heads-up, the place on Quick add and the
folded rarer fields. The heads-up reads through the same visibility rules as the calendar."""
from __future__ import annotations

import storage as st
from conftest import in_the_directory
from tests.test_calendar_entry_pages import conn, create, uid  # noqa: F401

DAY = "2026-10-12"


def ask(client, people, start="09:30", end="10:30", day=DAY, **extra):
    params = [("date", day), ("start", start), ("end", end), *[("people", str(p)) for p in people], *extra.items()]
    r = client.get("/calendar/overlaps", params=params)
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    return r.json()["overlaps"]


def test_overlaps_require_login(client):
    assert client.get("/calendar/overlaps", follow_redirects=False).status_code in (302, 303, 401)


def test_someone_already_booked_then_is_named_with_the_item(app_mod, viewer, conn):
    with in_the_directory(app_mod, "viewer@test.local", path="CALAD/D1/S1"):
        me = uid(conn, "viewer@test.local")
        eid = create(viewer, title="CALEP Budget review", start_time="09:00", end_time="10:00", people=[str(me)])
        got = ask(viewer, [me])
        assert len(got) == 1 and got[0]["title"] == "CALEP Budget review" and got[0]["when"] == "09:00–10:00"
        assert got[0]["names"] and all(got[0]["names"])
        assert ask(viewer, [me], start="10:00", end="11:00") == []          # back to back is not an overlap
        assert ask(viewer, [me], day="2026-10-13") == []
        assert ask(viewer, [me], exclude=str(eid)) == []                   # editing that same item
        assert ask(viewer, [me + 9999]) == []                              # someone not on it


def test_an_item_the_asker_cannot_see_is_never_named(viewer, admin, conn):
    them = uid(conn, "admin@test.local")
    create(admin, title="CALEP Private talk", audience="people", start_time="09:00", end_time="10:00", people=[str(them)])
    assert ask(viewer, [them]) == []
    assert [o["title"] for o in ask(admin, [them])] == ["CALEP Private talk"]


def test_cancelled_items_and_bad_input_give_nothing(viewer, conn):
    me = uid(conn, "viewer@test.local")
    eid = create(viewer, title="CALEP Off", start_time="09:00", end_time="10:00", people=[str(me)])
    viewer.post(f"/calendar/entries/{eid}/cancel")
    assert ask(viewer, [me]) == []
    for params in ({"date": "nonsense"}, {"date": DAY, "start": "25:00", "end": "26:00", "people": "1"},
                   {"date": DAY, "start": "10:00", "end": "09:00", "people": "1"}, {"date": DAY, "people": "x"},
                   {"date": DAY, "start": "09:00", "end": "10:00"}):
        assert viewer.get("/calendar/overlaps", params=params).json()["overlaps"] == []


def test_quick_add_takes_a_place_and_hands_it_to_the_full_form(viewer, conn):
    page = viewer.get("/calendar").text
    quick = page.split('id="cal-quick"')[1].split("</dialog>")[0]
    assert 'name="venue"' in quick and "data-overlaps" in quick and "calendar_times.js" in page
    eid = create(viewer, title="CALEP Quick place", venue="Conference room A", repeat="none")
    assert st.cal_get(conn, eid)["venue"] == "Conference room A"
    assert 'value="Room 2"' in viewer.get("/calendar/new?day=2026-10-12&venue=Room+2").text


def test_the_full_form_folds_the_rarer_fields_until_they_are_used(viewer, conn):
    blank = viewer.get("/calendar/new").text
    assert blank.count('<details class="cf-fold') == 2 and '<details class="cf-fold" open' not in blank
    assert 'id="people-chosen"' in blank and "data-overlaps" in blank
    eid = create(viewer, title="CALEP Noted", time_note="AM")
    assert '<details class="cf-fold" open' in viewer.get(f"/calendar/entries/{eid}/edit").text
