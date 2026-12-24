"""The meal form keeps failed edits separate from the saved order and its PDF."""
from datetime import date, timedelta
from urllib.parse import quote

import auth
import rooms
import rooms_meals as rm
import tzutil as tz
from tests.test_rooms_meals_pages import S, book, conn, day, _admin_account_is_in_the_section


def test_staff_retry_keeps_notes_and_meals_without_changing_form(encoder, conn):
    r = book(conn)
    url = f"/rooms/meals/{r['id']}"
    response = encoder.post(url, data={'pax': '', 'want_pm_snack': '1', 'time_pm_snack': '15:15',
                                       'special': '3 vegetarian <b>portions</b>'})
    assert response.status_code == 400
    assert '3 vegetarian &lt;b&gt;portions&lt;/b&gt;' in response.text
    assert 'name="want_pm_snack" value="1" checked' in response.text
    assert 'name="want_lunch" value="0" checked' in response.text
    assert 'value="15:15"' in response.text
    saved = rm.get_form(conn, r['id'])
    assert saved['version'] == 1 and saved['pax'] == 20 and not saved['special_request']
    assert '3 vegetarian &lt;b&gt;portions&lt;/b&gt;' not in encoder.get(url).text


def test_guest_retry_keeps_valid_fields_and_shows_error(client, conn):
    r = rooms.request_external(conn, name='Guest', org='Office', email='guest@example.org', phone='',
                               title='Visit', day=day(conn), slot_ids=S(conn, 10), consent=True,
                               meals_requested=True, attendees=22)
    base = f"/room/t/{quote(auth.make_room_track_token(r['id']))}/meals"
    page = client.post(base, data={'pax': '18', 'want_lunch': '1', 'time_lunch': '20:00',
                                   'special': 'No pork'})
    assert page.status_code == 400 and 'between 06:00 and 19:00' in page.text
    assert 'value="18"' in page.text and 'value="20:00"' in page.text and 'No pork' in page.text
    assert 'name="want_lunch" value="1" checked' in page.text
    assert rm.get_form(conn, r['id'])['pax'] == 22


def test_deadline_is_inclusive_then_form_is_read_only(encoder, conn, monkeypatch):
    r = book(conn)
    url = f"/rooms/meals/{r['id']}"
    deadline = date.fromisoformat(r['day']) - timedelta(days=rooms.MEAL_LEAD_DAYS)
    monkeypatch.setattr(tz, 'today_local', lambda: deadline)
    page = encoder.get(url).text
    assert f'datetime="{deadline}"' in page and 'Save the meal form' in page
    monkeypatch.setattr(tz, 'today_local', lambda: deadline + timedelta(days=1))
    page = encoder.get(url).text
    assert 'deadline has passed' in page and 'Save the meal form' not in page
    assert f'href="{url}/form.pdf"' in page and '20 people' in page


def test_locked_order_uses_saved_values_and_keeps_section_editable(encoder, admin, conn):
    r = book(conn)
    url = f"/rooms/meals/{r['id']}"
    rm.tag(conn, r['id'], 'lunch', 'requested', 'admin')
    page = encoder.post(url, data={'pax': '5', 'want_lunch': '1', 'time_lunch': '12:45',
                                   'special': 'Unsaved note'})
    assert page.status_code == 400 and 'Unsaved note' not in page.text
    assert '20 people' in page.text and '12:00 PM' in page.text and '12:45 PM' not in page.text
    section = admin.get(url).text
    assert 'Check with the supplier' in section and 'Save the meal form' in section
