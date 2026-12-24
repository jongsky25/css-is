"""Reviewing an occurrence must not quietly cancel the whole series."""
from datetime import date

from playwright.sync_api import expect

import recurrence
import storage as st
from tests.test_calendar_guidance_browser import DAY, browser, calendar_page, conn, make, writes


def test_series_cancellation_review(calendar_page):
    page, state, c, context = calendar_page
    page.set_default_timeout(90000)
    page.set_viewport_size({'width': 320, 'height': 690})
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    eid = make(c, rrule=recurrence.build('weekly', date.fromisoformat(DAY), date(2026, 11, 29)),
               start_time='09:00', end_time='11:00')
    item = f'/calendar/entries/{eid}'
    page.goto(item + '?date=2026-11-08')
    review = page.get_by_role('link', name='Cancel item — review first')
    review.click()
    expect(page.locator('.cr-event')).to_contain_text('Sun, Nov 8, 2026 · 09:00–11:00')
    expect(page.locator('.cr-scope')).to_contain_text('whole series')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    confirm = page.get_by_role('button', name='Cancel whole series')
    confirm.scroll_into_view_if_needed()
    feedback = page.locator('.sf-float').bounding_box()
    button = confirm.bounding_box()
    assert feedback['width'] >= 44 and feedback['y'] >= button['y'] + button['height']
    page.get_by_role('link', name='See options for Nov 8 only').click()
    expect(page.locator('#series').get_by_role('button', name='Skip this date')).to_be_visible()
    assert page.url.endswith(item + '?date=2026-11-08#series')
    assert not writes(state)
    review.click()
    confirm.click()
    page.wait_for_url('**/entries/' + str(eid) + '?ok=*')
    assert writes(state) == [item + '/cancel']
    assert st.cal_get(c, eid)['status'] == 'cancelled'
