"""Calendar document navigation and read-only notice review with synthetic staff."""
from playwright.sync_api import expect

import storage as st
from tests.test_calendar_entry_pages import conn, uid  # noqa: F401
from tests.test_document_guidance_browser import browser  # noqa: F401
from tests.test_rooms_guidance_browser import room_page as calendar_page, room_writes


def test_phone_shortcut_and_review_count_each_recipient_once(calendar_page):
    page, state, db, _ = calendar_page
    eid = st.cal_create(db, 'CALEP Staff meeting', '2026-10-20', by='viewer@test.local',
                        people=[(uid(db, 'viewer@test.local'), 'lead')], audience='bureau')
    page.set_viewport_size({'width': 320, 'height': 690})
    page.goto(f'/calendar/entries/{eid}#documents')
    page.evaluate('document.documentElement.dataset.textscale="lg"')
    expect(page.locator('[data-docs-fold]')).to_have_attribute('open', '')
    save = page.get_by_role('button', name='Save organizer details')
    expect(save).to_be_hidden()
    page.locator('input[value=outside]').check()
    page.locator('[name=invitation]').fill('Planning invitation')
    save.click()
    expect(page.locator('[name=host]')).to_be_focused()
    expect(page.locator('[name=invitation]')).to_have_value('Planning invitation')
    page.locator('input[value=blhsd]').check()
    expect(save).to_be_hidden()
    other = page.locator('.cal-other-docs')
    assert not other.evaluate('el => el.open')
    other.locator('summary').click()
    expect(other.locator('.cal-doc').first).to_be_visible()
    page.get_by_role('link', name='Prepare meeting email').click()
    expect(page.locator('#notice-heading')).to_be_in_viewport()
    extra = page.locator('#notice-extra')
    extra.fill('VIEWER@test.local, Guest@example.org; guest@example.org')
    page.locator('[data-notice-review]').click()
    expect(page.locator('[data-notice-preview]')).to_be_focused()
    expect(page.locator('[data-review-count]')).to_have_text('2 recipients')
    expect(page.locator('[data-review-extra]')).to_have_text('guest@example.org')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('[data-notice-edit]').click()
    expect(page.locator('#notice-agenda')).to_be_focused()
    extra.fill('viewer@test.local')
    page.locator('[data-notice-review]').click()
    expect(page.locator('[data-review-count]')).to_have_text('1 recipient')
    expect(page.locator('[data-review-extra]')).to_be_empty()
    assert not room_writes(state)


def test_notice_needs_a_recipient_and_keeps_the_agenda_on_error(calendar_page):
    page, state, db, _ = calendar_page
    eid = st.cal_create(db, 'CALEP Open meeting', '2026-10-20', by='viewer@test.local', audience='bureau')
    page.goto(f'/calendar/entries/{eid}#doc-notice_of_meeting')
    page.locator('#notice-agenda').fill('Team updates')
    extra = page.locator('#notice-extra')
    for value, message in [('', 'at least one'), ('invalid', 'invalid'),
                           ('\n'.join(f'p{i}@example.org' for i in range(21)), 'at most 20')]:
        extra.fill(value)
        page.locator('[data-notice-review]').click()
        expect(extra).to_be_focused()
        expect(extra).to_have_attribute('aria-invalid', 'true')
        expect(page.locator('#extra-error')).to_contain_text(message)
        expect(page.locator('[data-notice-preview]')).to_be_hidden()
    extra.fill('guest@example.org')
    page.locator('[data-notice-review]').click()
    expect(page.locator('[data-review-count]')).to_have_text('1 recipient')
    expect(page.locator('[data-review-agenda]')).to_have_text('Team updates')
    expect(page.locator('#extra-error')).to_be_empty()
    extra.fill('someone@example.org')
    expect(page.locator('[data-notice-preview]')).to_be_hidden()
    assert not room_writes(state)
