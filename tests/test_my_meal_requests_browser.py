"""Check the combined meal list using the local synthetic HTTP client."""
from playwright.sync_api import expect

import meals
import rooms
from tests.test_my_meal_requests import order
from tests.test_rooms_guidance_browser import browser, room_page, room_writes
from tests.test_rooms_meals_pages import book, conn


def test_filter_and_open_room_form_on_small_screen(room_page):
    page, state, c, context = room_page
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    page.set_viewport_size({'width': 320, 'height': 690})
    room = book(c, who='viewer@test.local', approve=False)
    order(c, 'A' * 220)
    page.goto('/meals/mine')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    expect(page.locator('article.mm-card')).to_have_count(2)
    page.get_by_role('link', name='Completed 0').press('Enter')
    expect(page.get_by_role('heading', name='No completed requests')).to_be_visible()
    page.get_by_role('link', name='Show all meal requests').click()
    page.get_by_role('link', name='Upcoming 2').click()
    expect(page.locator('.mm-filters [aria-current]')).to_contain_text('Upcoming')
    page.get_by_role('link', name='Edit meal form', exact=False).click()
    page.wait_for_url(f"**/rooms/meals/{room['id']}")
    expect(page.locator('#mf-pax')).to_have_value('20')
    assert not room_writes(state)


def test_withdrawal_requires_confirmation_and_only_changes_standalone_request(room_page):
    page, state, c, context = room_page
    context.new_cdp_session(page).send('Emulation.setScriptExecutionDisabled', {'value': True})
    page.set_viewport_size({'width': 390, 'height': 844})
    r = order(c, 'Staff planning')
    room = book(c, who='viewer@test.local', approve=False)
    page.goto('/meals/mine')
    page.locator('.mm-withdraw summary').press('Enter')
    expect(page.locator('.mm-withdraw form')).to_contain_text('Staff planning')
    assert not room_writes(state)
    page.get_by_role('button', name='Confirm withdrawal').click()
    page.wait_for_url(f"**/meals/{r['id']}")
    assert room_writes(state) == [f"/meals/{r['id']}/withdraw"]
    assert meals.get(c, r['id'])['status'] == 'withdrawn'
    assert rooms.get_reservation(c, room['id'])['status'] == 'requested'
    page.goto('/meals/mine?status=withdrawn')
    expect(page.locator('article.mm-card')).to_have_count(1)
    expect(page.locator('article.mm-card')).to_contain_text('Staff planning')
    expect(page.locator('.mm-withdraw')).to_have_count(0)
