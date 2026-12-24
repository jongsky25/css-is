"""My reservations lists only the signed-in requester's records and permitted links."""
from datetime import timedelta

import rooms
import storage as st
import tzutil as tz
from tests.test_rooms_pages import bookable_day, conn, slot_id


def request_for(c, title, *, day=None, hour=9, **kwargs):
    return rooms.request(c, title=title, day=day or bookable_day(c), slot_ids=[slot_id(c, hour)],
                         requester_user_id=st.get_admin_user(c, 'viewer@test.local')['id'], **kwargs)


def test_calendar_links_check_visibility_before_showing_title(viewer, conn):
    eid = st.cal_create(conn, 'CALEP Private minutes', bookable_day(conn).isoformat(), audience='people')
    try:
        r = request_for(conn, 'Planning room', calendar_entry_id=eid)
        html = viewer.get('/rooms/mine').text
        assert 'Planning room' in html and 'linked calendar item is unavailable' in html
        assert 'Private minutes' not in html and f'/calendar/entries/{eid}' not in html
        assert f'/create?from_room={r["id"]}' not in html
        st.cal_update(conn, eid, audience='bureau')
        html = viewer.get('/rooms/mine').text
        assert 'CALEP Private minutes' in html and f'href="/calendar/entries/{eid}"' in html
    finally:
        st.cal_delete(conn, eid)


def test_closed_meal_window_keeps_the_existing_form_only(viewer, conn, monkeypatch):
    first = bookable_day(conn)
    with_form = request_for(conn, 'Workshop', day=first, meals_requested=True)
    without = request_for(conn, 'Briefing', day=first, hour=11)
    open_html = viewer.get('/rooms/mine').text
    assert f'href="/rooms/meals/{without["id"]}"' in open_html
    assert f'/create?from_room={without["id"]}' not in open_html
    monkeypatch.setattr(tz, 'today_local', lambda: first)
    html = viewer.get('/rooms/mine').text
    assert f'href="/rooms/meals/{with_form["id"]}"' in html
    assert 'Meal requests closed' in html and f'href="/rooms/meals/{without["id"]}"' not in html


def test_series_review_includes_earlier_live_dates_and_excludes_closed_dates(viewer, conn):
    day = bookable_day(conn)
    entries = rooms.request_series(conn, title='Project updates', day=day, every_weeks=1,
                                   until=day + timedelta(weeks=3), slot_ids=[slot_id(conn, 9)],
                                   requester_user_id=st.get_admin_user(conn, 'viewer@test.local')['id'])['reservations']
    rooms.approve(conn, entries[0]['id'], 'approver')
    rooms.withdraw(conn, entries[1]['id'], entries[1]['requester_user_id'])
    rooms.decline(conn, entries[2]['id'], 'approver', 'Room needed')
    page = viewer.get('/rooms/mine')
    expected = [rooms.queue_when(entries[i]) for i in (0, 3)]
    assert [[item['date'] for item in r['remaining_dates']] for r in page.context['upcoming']] == [expected, expected]
    assert 'Withdraw all 2 remaining dates?' in page.text
    assert 'Withdraw this date only' in page.text
    assert f'/rooms/{entries[1]["id"]}/withdraw' not in page.text
    assert f'/rooms/{entries[2]["id"]}/withdraw' not in page.text
