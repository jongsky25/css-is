"""Selecting a day keeps the existing calendar, filters and add actions in sync."""
from playwright.sync_api import expect

import storage as st
from tests.test_calendar_schedule_browser import grid_browser, schedule_page  # noqa: F401


def test_week_shortcuts_follow_the_day_into_quick_add_and_back(schedule_page):
    page, conn, base, errors, writes = schedule_page
    st.cal_create(conn, 'Short check-in', '2026-10-21', start_time='08:30', end_time='09:00', audience='bureau')
    page.goto(base + '/calendar?view=schedule&day=2026-10-20&scope=bureau')
    button = page.locator('[data-pick="2026-10-21"]')
    button.click()
    expect(button).to_have_attribute('aria-pressed', 'true')
    expect(page.locator('#cal-schedule-day')).to_have_value('2026-10-21')
    expect(page.locator('#cal-f input[name=day]')).to_have_value('2026-10-21')
    link = page.locator('.cal-schedule-brief').filter(has_text='Short check-in')
    expect(link).to_be_visible()
    assert link.evaluate('e => e.scrollHeight <= e.clientHeight + 1')
    page.locator('.cal-add').click()
    expect(page.locator('#cal-quick [data-start]')).to_have_value('2026-10-21')
    assert 'day=2026-10-21' in page.locator('#cal-quick input[name=next]').input_value()
    page.keyboard.press('Escape')
    page.locator('[data-schedule-toggle]').click()
    expect(page.locator('#cal-schedule-grid')).to_be_hidden()
    expect(page.locator('#cal-schedule-list')).to_be_visible()
    page.locator('[data-schedule-toggle]').click()
    expect(page.locator('#cal-schedule-grid')).to_be_focused()
    expect(link).to_be_visible()
    assert not errors and not writes


def test_home_month_day_preview_includes_overflow_and_respects_filters(schedule_page):
    page, conn, base, errors, writes = schedule_page
    for i in range(5):
        st.cal_create(conn, f'Planning {i}', '2026-10-21', audience='bureau')
    st.cal_create(conn, 'Different type', '2026-10-21', audience='bureau', kind='travel')
    st.cal_create(conn, 'Cross-week trip', '2026-10-23', end_date='2026-10-26', audience='bureau')
    page.set_viewport_size({'width': 320, 'height': 740})
    page.goto(base + '/?view=calendar&layout=month&month=2026-10&kind=meeting&scope=bureau')
    preview = page.locator('.cal-month-preview')
    expect(preview).to_be_visible()
    before = page.url
    date = page.locator('.cal-mlink[data-date="2026-10-21"]')
    date.click()
    expect(preview.locator('h2')).to_contain_text('5 items')
    expect(preview.locator('.cal-preview-row:visible')).to_have_count(5)
    expect(preview).not_to_contain_text('Different type')
    href = preview.locator('.cal-preview-list').get_attribute('href')
    assert all(key in href for key in ['view=calendar', 'kind=meeting', 'scope=bureau', 'day=2026-10-21'])
    expect(page.locator('.cal-add')).to_have_attribute('href', '/calendar/new?day=2026-10-21')
    preview.locator('button').click()
    expect(page.locator('#cal-quick [data-start]')).to_have_value('2026-10-21')
    page.keyboard.press('Escape')
    expect(preview.locator('button')).to_be_focused()  # closing the dialog returns focus shortly after
    date.press('ArrowRight')
    expect(page.locator('.cal-mlink[data-date="2026-10-22"]')).to_be_focused()
    expect(preview.locator('.cal-preview-empty')).to_be_visible()
    page.keyboard.press('ArrowRight')
    expect(preview.locator('.cal-preview-row:visible')).to_have_count(1)
    page.locator('.cal-mlink[data-date="2026-10-26"]').click()
    expect(preview.locator('.cal-preview-row:visible')).to_contain_text('Cross-week trip')
    assert page.url == before and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors and not writes


def test_month_without_scripts_keeps_ordinary_filtered_day_links(schedule_page):
    page, conn, base, errors, writes = schedule_page
    page.context.new_cdp_session(page).send('Emulation.setScriptExecutionDisabled', {'value': True})
    page.goto(base + '/calendar?view=month&month=2026-10&scope=bureau&kind=meeting')
    expect(page.locator('.cal-month-preview')).to_be_hidden()
    page.locator('.cal-mlink[data-date="2026-10-21"]').click()
    assert all(key in page.url for key in ['scope=bureau', 'kind=meeting', 'day=2026-10-21'])
    assert not errors and not writes
