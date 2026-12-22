"""Coverage for the combined, requester-only meal list."""
from datetime import date, timedelta

import meals
import rooms
import rooms_meals as rm
import storage as st
import tzutil as tz
from tests.test_rooms_meals_pages import book, conn, _admin_account_is_in_the_section


def order(c, title, offset=2, *, who='viewer@test.local', **times):
    times = times or {'lunch': '12:15'}
    return meals.create(c, st.get_admin_user(c, who), title=title,
                        day=(tz.today_local() + timedelta(days=offset)).isoformat(),
                        venue='Training hall', pax=12, special_request=None, wanted=set(times),
                        times=times, today=tz.today_local() - timedelta(days=30))


def test_room_only_and_mixed_views_are_scoped_and_ordered(viewer, encoder, conn):
    room = book(conn, who='viewer@test.local', approve=False, title='Project review')
    page = viewer.get('/meals/mine')
    assert 'No meal requests yet' not in page.text
    assert 'Waiting for room approval' in page.text and 'Edit meal form' in page.text
    assert f'href="/rooms/meals/{room["id"]}"' in page.text
    assert 'Breakfast' not in page.text and 'AM snack' in page.text
    later = order(conn, 'Field meeting', offset=20)
    first = order(conn, 'Briefing')
    order(conn, 'Private meeting', who='encoder@test.local')
    page = viewer.get('/meals/mine?status=upcoming')
    assert [c['ref'] for c in page.context['cards']] == [first['ref_code'], room['ref_code'], later['ref_code']]
    assert page.context['counts']['all'] == 3 and 'Private meeting' not in page.text
    assert [c['title'] for c in encoder.get('/meals/mine').context['cards']] == ['Private meeting']
    assert viewer.get('/meals/mine?status=unknown').context['selected'] == 'all'


def test_filters_use_recorded_outcomes_and_keep_mark_dates(viewer, conn):
    admin = st.get_admin_user(conn, 'admin@test.local')
    today = order(conn, 'Today', offset=0, lunch='12:00', am_snack='09:00')
    meals.tag(conn, today['id'], 'am_snack', 'requested', admin)
    meals.tag(conn, today['id'], 'am_snack', 'delivered', admin)
    past = order(conn, 'No confirmation', offset=-3)
    missed = order(conn, 'Missed delivery', offset=-1)
    meals.tag(conn, missed['id'], 'lunch', 'requested', admin)
    meals.tag(conn, missed['id'], 'lunch', 'not_delivered', admin)
    page = viewer.get('/meals/mine')
    assert page.context['counts'] == dict(all=3, upcoming=1, completed=0, withdrawn=0, other=2)
    assert f"({tz.today_local().isoformat()})" in page.text
    assert 'No completed requests' in viewer.get('/meals/mine?status=completed').text
    meals.tag(conn, today['id'], 'lunch', 'requested', admin)
    meals.tag(conn, today['id'], 'lunch', 'delivered', admin)
    assert [c['ref'] for c in viewer.get('/meals/mine?status=completed').context['cards']] == [today['ref_code']]
    assert [c['ref'] for c in viewer.get('/meals/mine?status=other').context['cards']] == [missed['ref_code'], past['ref_code']]


def test_locked_and_closed_room_forms_only_offer_view(viewer, conn, monkeypatch):
    room = book(conn, who='viewer@test.local')
    rm.tag(conn, room['id'], 'lunch', 'requested', 'admin')
    page = viewer.get('/meals/mine')
    assert 'View meal form' in page.text and 'Edit meal form' not in page.text
    assert not page.context['cards'][0]['withdrawable']
    assert 'Ordered' in page.text and '12:00 PM' in page.text
    rm.tag(conn, room['id'], 'lunch', 'pending', 'admin')
    assert 'Edit meal form' in viewer.get('/meals/mine').text
    monkeypatch.setattr(tz, 'today_local', lambda: date.fromisoformat(room["day"]))
    assert 'Edit meal form' not in viewer.get('/meals/mine').text


def test_withdrawn_filter_distinguishes_cancelled_and_preserves_supplier_reminder(viewer, conn):
    user = st.get_admin_user(conn, 'viewer@test.local')
    admin = st.get_admin_user(conn, 'admin@test.local')
    room = book(conn, who='viewer@test.local')
    rooms.withdraw(conn, room['id'], user['id'])
    standalone = order(conn, 'Away day')
    meals.tag(conn, standalone['id'], 'lunch', 'requested', admin)
    meals.withdraw(conn, standalone['id'], user)
    cancelled = order(conn, 'Cancelled by supplier')
    meals.tag(conn, cancelled['id'], 'lunch', 'cancelled', admin)
    page = viewer.get('/meals/mine?status=withdrawn')
    assert {c['ref'] for c in page.context['cards']} == {room['ref_code'], standalone['ref_code']}
    assert 'cancel with the supplier' in page.text and 'Confirm withdrawal' not in page.text
    assert 'Cancelled by supplier' not in page.text
