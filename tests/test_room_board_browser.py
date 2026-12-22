"""Staff room board and request panel, using local HTTP and real availability data."""
from playwright.sync_api import expect

import rooms
import storage as st
from tests.test_rooms_guidance_browser import browser, room_page, room_writes
from tests.test_rooms_pages import bookable_day, conn, slot_id


def test_free_time_suggestion_keeps_the_duration_and_draft(room_page):
    page, state, c, context = room_page
    page.set_default_timeout(90000)
    page.set_viewport_size({'width': 390, 'height': 844})
    d = bookable_day(c, 5)
    other = st.get_admin_user(c, 'encoder@test.local')['id']
    rooms.request(c, title='Private draft', day=d, slot_ids=[slot_id(c, 8)], requester_user_id=other)
    held = rooms.request(c, title='Meeting', day=d, slot_ids=[slot_id(c, 9), slot_id(c, 10)], requester_user_id=other)
    rooms.approve(c, held['id'], 'approver')
    rooms.add_block(c, 'approver', d, [slot_id(c, 12)], 'Maintenance')
    page.goto('/rooms?week=' + d.isoformat())
    expect(page.locator('.rm-daystrip [aria-current]')).to_contain_text('8 free')
    assert 'Private draft' not in page.locator('.rm-board').inner_text()
    page.locator(f'button[data-day="{d}"][data-slot="{slot_id(c, 8)}"]').click()
    expect(page.locator('#rm-clash')).to_contain_text('pending', timeout=30000)
    page.locator('#rm-title').fill('Test workshop')
    page.locator('#rm-from').select_option(str(slot_id(c, 9)))
    page.locator('#rm-to').select_option(str(slot_id(c, 10)))
    expect(page.locator('#rm-clash')).to_contain_text('booked or unavailable')
    page.get_by_role('button', name='Try 1 PM – 3 PM').click()
    expect(page.locator('#rm-from')).to_have_value(str(slot_id(c, 13)))
    expect(page.locator('#rm-to')).to_have_value(str(slot_id(c, 14)))
    expect(page.locator('#rm-title')).to_have_value('Test workshop')
    expect(page.locator('#rm-alternative')).to_be_hidden()
    expect(page.locator('#rm-clash')).to_contain_text('Free to request')
    page.keyboard.press('Escape')
    assert page.locator('button.rm-cell[aria-pressed=true]').count() == 2
    assert not room_writes(state)


def test_prefill_repeat_and_meal_guidance_fit_on_a_narrow_screen(room_page):
    page, state, c, context = room_page
    page.set_default_timeout(90000)
    page.set_viewport_size({'width': 320, 'height': 690})
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    d = bookable_day(c, 8)
    page.goto('/rooms?date=' + d.isoformat())
    expect(page.locator('.rm-daystrip [aria-current]')).to_have_attribute('data-day', d.isoformat())
    page.locator('#rm-open').click()
    expect(page.locator('#rm-meal-hint')).to_contain_text('Request by')
    expect(page.locator('#rm-until')).to_be_hidden()
    page.locator('#rm-repeat').select_option('1')
    expect(page.locator('#rm-until')).to_be_visible()
    page.locator('#rm-day').fill(page.locator('#rm-day').get_attribute('min'))
    page.locator('#rm-day').press('Tab')
    expect(page.locator('#rm-meal-hint')).to_contain_text('Too late')
    assert page.locator('#rm-panel').evaluate('el => el.scrollWidth <= el.clientWidth')
    assert not room_writes(state)


def test_desktop_drag_starts_on_the_new_day_and_never_crosses_columns(room_page):
    page, state, c, _ = room_page
    page.set_default_timeout(90000)
    d = bookable_day(c, 5)
    page.goto('/rooms?week=' + d.isoformat())
    days = page.locator('.rm-grid:not(.second) thead th[data-day]:not(.closed)').evaluate_all(
        'headings => headings.map(h => h.dataset.day)')

    def cell(day, hour):
        return page.locator(f'button[data-day="{day}"][data-slot="{slot_id(c, hour)}"]')

    cell(days[0], 9).click()
    cell(days[1], 13).hover()
    page.mouse.down()
    cell(days[1], 15).hover()
    page.mouse.up()
    expect(page.locator('#rm-day')).to_have_value(days[1])
    expect(page.locator('#rm-from')).to_have_value(str(slot_id(c, 13)))
    expect(page.locator('#rm-to')).to_have_value(str(slot_id(c, 15)))
    assert page.locator('button.rm-cell[aria-pressed=true]').count() == 3
    cell(days[0], 10).hover()
    page.mouse.down()
    cell(days[1], 11).hover()
    page.mouse.up()
    expect(page.locator('#rm-day')).to_have_value(days[1])
    expect(page.locator('#rm-to')).to_have_value(str(slot_id(c, 15)))
    assert not room_writes(state)
