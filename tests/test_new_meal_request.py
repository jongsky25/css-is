"""Standalone meal form validation and recovery."""
from datetime import timedelta

import pytest

import rooms
import rooms_meals as rm
import tzutil as tz
from tests.test_meals import conn, submit


def test_date_and_time_guidance_match_the_rules(viewer):
    response = viewer.get('/meals/new')
    earliest = tz.today_local() + timedelta(days=rooms.MEAL_LEAD_DAYS)
    assert response.context['earliest'] == earliest
    assert f'min="{earliest}"' in response.text
    assert response.text.count(f'min="{rm.EARLIEST}" max="{rm.LATEST}"') == len(rm.MEALS)
    for target in ('meals-tabs', 'meals-form', 'meals-times', 'meals-send'):
        assert f'data-tour="{target}"' in response.text


@pytest.mark.parametrize('changes,field,target', [
    ({'title': ' '}, 'title', 'meal-title'),
    ({'venue': ''}, 'venue', 'meal-venue'),
    ({'day': 'invalid'}, 'day', 'meal-day'),
    ({'pax': '1001'}, 'pax', 'meal-pax'),
    ({'special': 'x' * 801}, 'special', 'meal-special'),
    ({'want_lunch': '0'}, 'meals', 'want-breakfast'),
    ({'time_lunch': '05:45'}, 'time_lunch', 'time-lunch'),
    ({'want_pm_snack': '1', 'time_pm_snack': ''}, 'time_pm_snack', 'time-pm_snack'),
])
def test_validation_points_to_correct_field_without_creating_request(viewer, conn, changes, field, target):
    response = submit(viewer, **changes)
    assert response.status_code == 400
    assert response.context['invalid'] == field
    assert f'href="#{target}"' in response.text
    assert 'aria-invalid="true"' in response.text
    assert not conn.execute('SELECT 1 FROM meal_request').fetchone()


def test_too_early_preserves_notes_and_delivery_choices(viewer, conn):
    page = submit(viewer, day=tz.today_local().isoformat(), special='No <pork>', want_am_snack='1',
                  time_am_snack='09:45', time_lunch='12:30')
    assert page.status_code == 400 and '2 calendar days' in page.text
    assert 'No &lt;pork&gt;' in page.text
    assert 'value="09:45"' in page.text and 'value="12:30"' in page.text
    assert 'request the room without meals' not in page.text
    assert not conn.execute('SELECT 1 FROM meal_request').fetchone()
