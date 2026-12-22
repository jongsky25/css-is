"""Booking details respect the room service and calendar visibility independently."""
from datetime import date, timedelta

import pytest

import rooms
import storage as st
import tzutil as tz
from conftest import in_the_directory
from tests.test_calendar_rooms_pages import book, conn, day


def test_viewer_gets_the_schedule_and_board_without_management_controls(viewer, conn):
    b = book(conn)
    page = viewer.get(f"/calendar/rooms/{b['id']}").text
    assert b['ref_code'] in page and rooms.hours_text(conn, b) in page
    assert 'The room is reserved for these hours.' in page
    assert f'href="/rooms?week={b["day"]}"' in page
    assert f'href="/calendar?day={b["day"]}"' in page
    assert 'Manage this booking' not in page and 'Confirm withdrawal' not in page
    assert rooms.get_reservation(conn, b['id']) == b


def test_standby_request_only_links_an_approver_to_its_queue_row(app_mod, viewer, admin, conn):
    held = book(conn)
    pending = rooms.request(conn, title='Standby review', day=held['day'], slot_ids=held['slot_ids'],
                            requester_user_id=held['requester_user_id'], standby=True)
    url = f"/calendar/rooms/{pending['id']}"
    assert viewer.get(url).status_code == 404
    assert admin.get(url).status_code == 404
    with in_the_directory(app_mod, 'viewer@test.local', path='BOOKING/ADMIN'):
        page = viewer.get(url).text
        assert 'Standby' in page and 'No hours are reserved by this request.' in page
        assert f'href="/approvals#room-{pending["id"]}"' in page
        assert f'id="room-{pending["id"]}"' in viewer.get('/approvals').text
        assert 'Confirm withdrawal' not in page
    assert rooms.get_reservation(conn, pending['id']) == pending


@pytest.mark.parametrize('existing', [False, True])
def test_meal_cutoff_preserves_existing_forms(app_mod, admin, conn, existing, monkeypatch):
    b = book(conn)
    rid = b['id']
    url = f'/calendar/rooms/{rid}'
    with in_the_directory(app_mod, 'admin@test.local', path='BOOKING/ADMIN'):
        deadline = date.fromisoformat(b['day']) - timedelta(days=rooms.MEAL_LEAD_DAYS)
        monkeypatch.setattr(tz, 'today_local', lambda: deadline)
        page = admin.get(url).text
        assert rooms.queue_when({'day': deadline.isoformat()}) in page
        assert f'href="/rooms/meals/{rid}">Request meals</a>' in page
        if existing:
            admin.post(f'/rooms/meals/{rid}/start', follow_redirects=False)
        monkeypatch.setattr(tz, 'today_local', lambda: deadline + timedelta(days=1))
        page = admin.get(url).text
        assert 'Meal requests closed' in page
        assert (f'href="/rooms/meals/{rid}"' in page) is existing
        assert ('Open the meal form' in page) is existing


def test_private_calendar_item_is_not_exposed_to_booker(viewer, conn):
    eid = st.cal_create(conn, 'CALEP Confidential briefing', day(conn).isoformat(), audience='people')
    try:
        b = book(conn, who='viewer@test.local')
        conn.execute('UPDATE room_reservation SET calendar_entry_id=? WHERE id=?', (eid, b['id']))
        conn.commit()
        page = viewer.get(f"/calendar/rooms/{b['id']}").text
        assert 'linked calendar item' in page and 'Confidential briefing' not in page
        assert f'/calendar/entries/{eid}' not in page and '/make-item' not in page
        assert 'Confirm withdrawal' in page and '24 hours' in page
        assert rooms.get_reservation(conn, b['id'])['status'] == 'approved'
    finally:
        st.cal_delete(conn, eid)
