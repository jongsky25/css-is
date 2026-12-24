"""The preview and the full page share meeting actions, including a manual copy fallback."""
from playwright.sync_api import expect

import storage as st
from tests.test_calendar_entry_pages import conn  # noqa: F401
from tests.test_document_guidance_browser import browser  # noqa: F401
from tests.test_rooms_guidance_browser import room_page as calendar_page, room_writes


def test_meeting_link_on_narrow_preview_and_full_page(calendar_page):
    page, state, db, context = calendar_page
    title = 'CALEP Regional planning meeting'
    url = 'https://meet.google.com/abc-defg-hij?ref=' + 'a' * 100
    eid = st.cal_create(db, title, '2026-10-20', audience='bureau', meeting_url=url,
                        start_time='09:30', end_time='10:30', venue='Conference room A',
                        modality='hybrid', by='viewer@test.local')
    # Isolate clipboard activity from the host and exercise both outcomes.
    context.add_init_script("""Object.defineProperty(navigator, 'clipboard', {value: {
      writeText: async value => {
        if (window.denyCopy) throw new Error('Clipboard blocked');
        window.copied = value;
      }
    }})""")
    page.set_viewport_size({'width': 320, 'height': 690})
    page.goto('/calendar?day=2026-10-20')
    page.evaluate('document.documentElement.dataset.textscale="lg"')
    page.locator(f'a.cal-tt[href="/calendar/entries/{eid}"]').first.click()
    sheet = page.get_by_role('dialog', name=title, exact=True)
    join = sheet.get_by_role('link', name='Join Google Meet')
    expect(join).to_be_in_viewport(ratio=1)
    expect(join).to_have_attribute('href', url)
    assert sheet.locator('.cal-sheet-body').evaluate('el => el.scrollWidth <= el.clientWidth')
    copy = sheet.get_by_role('button', name='Copy meeting link')
    copy.click()
    expect(sheet.locator('.cal-meeting [role=status]')).to_have_text('Meeting link copied.')
    assert page.evaluate('window.copied') == url
    sheet.get_by_role('link', name='Open full page').click()
    page.evaluate('window.denyCopy = true')
    page.get_by_role('button', name='Copy meeting link').click()
    expect(page.locator('.cal-meeting [role=status]')).to_contain_text('Select the meeting link')
    expect(page.locator('.cal-meeting a')).to_have_text(url)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not room_writes(state)
