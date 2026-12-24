"""The standalone Office calendar keeps the viewed date through navigation and filtering."""
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect

import storage as st
from tests.test_calendar_entry_pages import conn  # noqa: F401
from tests.test_document_guidance_browser import browser  # noqa: F401
from tests.test_rooms_guidance_browser import room_page as calendar_page, room_writes


def test_jump_filter_search_and_clear_keep_the_viewed_day(calendar_page):
    page, state, db, _ = calendar_page
    day = '2027-04-12'
    title = 'CALEP Planning workshop'
    eid = st.cal_create(db, title, day, by='viewer@test.local', audience='bureau',
                        start_time='10:30', end_time='11:30')
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto('/calendar?scope=bureau&kind=meeting')
    jump = page.locator('.cal-jump summary')
    jump.click()
    page.locator('#cal-jump-day').press('Escape')
    expect(jump).to_be_focused()
    expect(page.locator('#cal-jump-day')).to_be_hidden()
    jump.click()
    page.locator('#cal-jump-day').fill(day)
    page.locator('.cal-jump-panel button').click()
    expect(page.locator('.cal-agenda')).to_contain_text(title)
    assert parse_qs(urlsplit(page.url).query)['kind'] == ['meeting']
    # The form is native until the deferred calendar script enables automatic filtering.
    page.wait_for_selector('html.cal-js')
    page.locator('.cal-fdrop summary').click()
    page.locator('#cal-f select[name=status]').select_option('confirmed')
    page.wait_for_url('**status=confirmed**', wait_until='domcontentloaded')
    assert parse_qs(urlsplit(page.url).query)['day'] == [day]
    page.keyboard.press('s')
    expect(page.locator('.cal-q')).to_be_focused()
    page.locator('.cal-q').fill('CALEP')
    page.locator('.cal-q').press('Enter')
    page.wait_for_url('**q=CALEP**', wait_until='domcontentloaded')
    expect(page.locator('#cal-f .cal-range')).to_contain_text('Search in 2027')
    page.get_by_title('Clear the search').click()
    page.wait_for_load_state('domcontentloaded')
    expect(page.locator('#cal-f .cal-range')).to_contain_text('Apr 12')
    expect(page.locator('.cal-add')).to_have_attribute('href', '/calendar/new?day=' + day)
    page.locator(f'.cal-item:has(a[href="/calendar/entries/{eid}"]) .cal-time').click(force=True)
    expect(page.locator('#cal-sheet .cal-detail')).to_contain_text(title)
    assert not room_writes(state)


def test_month_jump_and_arrows_without_script(calendar_page):
    page, state, db, context = calendar_page
    context.new_cdp_session(page).send('Emulation.setScriptExecutionDisabled', {'value': True})
    page.set_viewport_size({'width': 320, 'height': 690})
    page.goto('/calendar?view=month&scope=mine&month=2026-10&kind=training')
    page.locator('.cal-jump summary').click()
    page.locator('#cal-jump-day').fill('2027-02')
    page.locator('.cal-jump-panel button').click()
    assert parse_qs(urlsplit(page.url).query) == {
        'view': ['month'], 'month': ['2027-02'], 'scope': ['mine'], 'kind': ['training']}
    page.locator('.cal-nav a').last.click()
    assert parse_qs(urlsplit(page.url).query)['month'] == ['2027-03']
    assert not room_writes(state)
