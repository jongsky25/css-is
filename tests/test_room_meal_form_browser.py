"""Real request, keyboard and no-script paths for room meal orders."""
from playwright.sync_api import expect

import rooms_meals as rm
from tests.test_rooms_guidance_browser import browser, room_page, room_writes
from tests.test_rooms_meals_pages import book, conn


def test_meal_selection_and_keyboard_save(room_page, monkeypatch):
    page, state, c, context = room_page
    monkeypatch.setattr(rm, '_notify', lambda *args, **kwargs: None)
    r = book(c, who='viewer@test.local')
    url = f"/rooms/meals/{r['id']}"
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto(url)
    count = page.locator('.mf-count')
    expect(count).to_have_text('2 meals · 20 people')
    breakfast = page.get_by_role('group', name='Breakfast')
    time = breakfast.locator('input[type=time]')
    expect(time).to_be_disabled()
    breakfast.get_by_role('radio', name='No').press('ArrowLeft')
    expect(time).to_be_enabled()
    expect(count).to_have_text('3 meals · 20 people')
    time.fill('07:45')
    page.locator('#mf-pax').fill('')
    page.get_by_role('button', name='Save the meal form').click()
    expect(page.locator('#mf-pax')).to_be_focused()
    assert not room_writes(state)
    page.locator('#mf-pax').fill('24')
    page.locator('#mf-special').fill('Vegetarian option')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.get_by_role('button', name='Save the meal form').click()
    page.wait_for_url('**/meals/*?saved=1')
    expect(page.locator('.mf-page .flash.ok')).to_contain_text('Meal form saved')
    saved = rm.get_form(c, r['id'])
    assert saved['pax'] == 24 and saved['special_request'] == 'Vegetarian option'
    assert saved['wanted'][0]['deliver_at'] == '07:45'
    assert room_writes(state) == [url]


def test_retry_and_save_without_javascript(room_page, monkeypatch):
    page, state, c, context = room_page
    monkeypatch.setattr(rm, '_notify', lambda *args, **kwargs: None)
    r = book(c, who='viewer@test.local', approve=False)
    url = f"/rooms/meals/{r['id']}"
    context.new_cdp_session(page).send('Emulation.setScriptExecutionDisabled', {'value': True})
    page.set_viewport_size({'width': 320, 'height': 690})
    page.goto(url)
    page.locator('#mf-pax').fill('')
    page.locator('#mf-special').fill('No pork')
    page.locator('[data-meal=pm_snack] label').filter(has_text='Yes').click()
    page.locator('[name=time_pm_snack]').fill('15:45')
    submit = page.get_by_role('button', name='Save the meal form')
    submit.click()
    expect(page.locator('.mf-page .flash.err')).to_contain_text('how many pax')
    expect(page.locator('#mf-special')).to_have_value('No pork')
    expect(page.locator('[name=time_pm_snack]')).to_have_value('15:45')
    expect(page.locator('[name=want_pm_snack][value="1"]')).to_be_checked()
    assert rm.get_form(c, r['id'])['version'] == 1
    page.locator('#mf-pax').fill('26')
    submit.click()
    page.wait_for_url('**/meals/*?saved=1')
    saved = rm.get_form(c, r['id'])
    assert saved['pax'] == 26 and saved['wanted'][-1]['deliver_at'] == '15:45'
    assert room_writes(state) == [url, url]


def test_all_no_allows_empty_headcount_and_ignores_unselected_times(room_page):
    page, state, c, context = room_page
    r = book(c, who='viewer@test.local', approve=False)
    url = f"/rooms/meals/{r['id']}"
    page.goto(url)
    page.locator('#mf-pax').fill('')
    page.locator('[name=time_lunch]').fill('22:00')
    for meal in ('am_snack', 'lunch'):
        page.locator(f'[data-meal={meal}] label').filter(has_text='No').click()
    expect(page.locator('.mf-count')).to_have_text('No meals selected')
    expect(page.locator('[name=time_lunch]')).to_be_disabled()
    page.get_by_role('button', name='Save the meal form').click()
    page.wait_for_url('**/meals/*?saved=1')
    saved = rm.get_form(c, r['id'])
    assert not saved['wanted'] and saved['pax'] is None
    assert room_writes(state) == [url]
