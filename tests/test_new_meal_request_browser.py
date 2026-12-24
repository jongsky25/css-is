"""End-to-end standalone meal form checks against the local synthetic client."""
import re
from datetime import timedelta

from playwright.sync_api import expect

import meals
import rooms
import tzutil as tz
from tests.test_meals import conn
from tests.test_rooms_guidance_browser import browser, room_page, room_writes


def fill_activity(page):
    page.goto('/meals/new')
    page.locator('#meal-title').fill('Training day')
    earliest = tz.today_local() + timedelta(days=rooms.MEAL_LEAD_DAYS)
    page.locator('#meal-day').fill(earliest.isoformat())
    page.locator('#meal-pax').fill('18')
    page.locator('#meal-venue').fill('Meeting centre')
    page.locator('#meal-special').fill('Three vegetarian lunches')


def test_choose_meals_by_keyboard_and_send_only_selected_times(room_page):
    page, state, c, context = room_page
    page.set_viewport_size({'width': 390, 'height': 844})
    fill_activity(page)
    submit = page.get_by_role('button', name='Submit meal request')
    submit.click()
    expect(page.locator('#want-breakfast')).to_be_focused()
    assert not room_writes(state)
    lunch = page.locator('#want-lunch')
    time = page.locator('#time-lunch')
    expect(time).to_be_hidden()
    lunch.press('Space')
    expect(time).to_be_visible()
    time.fill('12:45')
    lunch.press('Space')
    expect(time).to_be_disabled()
    lunch.press('Space')
    expect(time).to_have_value('12:45')
    page.locator('#want-am_snack').check()
    expect(page.locator('.nm-count')).to_have_text('2 meals · 18 people')
    page.locator('#time-am_snack').fill('22:00')
    page.locator('#want-am_snack').uncheck()
    expect(page.locator('.nm-count')).to_have_text('1 meal · 18 people')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    submit.click()
    page.wait_for_url(re.compile(r'/meals/\d+$'))
    assert room_writes(state) == ['/meals/new']
    saved = meals.get(c, int(page.url.split('/')[-1]))
    assert [(i['meal'], i['deliver_at']) for i in saved['items']] == [('lunch', '12:45')]
    assert saved['special_request'] == 'Three vegetarian lunches'
    assert not c.execute('SELECT 1 FROM room_reservation').fetchone()


def test_no_script_recovery_at_narrow_width(room_page):
    page, state, c, context = room_page
    page.set_viewport_size({'width': 320, 'height': 690})
    context.new_cdp_session(page).send('Emulation.setScriptExecutionDisabled', {'value': True})
    fill_activity(page)
    page.locator('#want-lunch').check()
    page.locator('#time-lunch').fill('')
    submit = page.get_by_role('button', name='Submit meal request')
    submit.click()
    expect(page.locator('#nm-error')).to_contain_text('Give a delivery time for Lunch')
    expect(page.locator('#meal-special')).to_have_value('Three vegetarian lunches')
    expect(page.locator('#want-lunch')).to_be_checked()
    assert not c.execute('SELECT 1 FROM meal_request').fetchone()
    page.get_by_role('link', name='Go to field').click()
    expect(page.locator('#time-lunch')).to_be_focused()
    page.locator('#time-lunch').fill('12:15')
    submit.click()
    page.wait_for_url(re.compile(r'/meals/\d+$'))
    assert room_writes(state) == ['/meals/new', '/meals/new']
    assert c.execute('SELECT COUNT(*) FROM meal_request').fetchone()[0] == 1


def test_server_date_error_clears_on_correction_without_resubmitting(room_page):
    page, state, c, context = room_page
    fill_activity(page)
    page.locator('#want-lunch').check()
    page.locator('#meal-day').fill(tz.today_local().isoformat())
    # Simulate a stale client missing the current minimum date.
    page.locator('#meal-day').evaluate('input => input.form.submit()')
    expect(page.locator('#nm-error')).to_contain_text('2 calendar days')
    page.wait_for_load_state('load')  # the correction handler is a deferred script
    expect(page.locator('#meal-day')).to_have_attribute('aria-invalid', 'true')
    expect(page.locator('#want-lunch')).to_be_checked()
    page.get_by_role('link', name='Change date').click()
    expect(page.locator('#meal-day')).to_be_focused()
    page.locator('#meal-day').fill((tz.today_local() + timedelta(days=rooms.MEAL_LEAD_DAYS)).isoformat())
    expect(page.locator('#nm-error')).to_be_hidden()
    expect(page.locator('#meal-day')).to_have_attribute('aria-describedby', 'nm-date-hint')
    assert room_writes(state) == ['/meals/new']
    assert not c.execute('SELECT 1 FROM meal_request').fetchone()
