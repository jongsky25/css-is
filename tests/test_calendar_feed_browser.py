"""Calendar subscriptions on a profile with synthetic staff and isolated clipboard writes."""
from playwright.sync_api import expect

import storage as st
from tests.test_calendar_entry_pages import conn  # noqa: F401
from tests.test_document_guidance_browser import browser  # noqa: F401
from tests.test_rooms_guidance_browser import room_page, room_writes  # noqa: F401


def test_calendar_link_copy_and_manual_fallback(room_page):
    page, state, c, context = room_page
    uid = st.get_admin_user(c, 'viewer@test.local')['id']
    st.feed_reset(c, uid)
    before = st.feed_get(c, uid)
    context.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
      value: {writeText: async value => {
        if (window.blockCopy) throw new Error('blocked');
        window.copied = value;
      }}
    })""")
    page.set_viewport_size({'width': 320, 'height': 690})
    page.goto('/me#calendar-feed', timeout=90000)
    box = page.locator('#calendar-feed')
    expect(box.locator('h2')).to_be_in_viewport()
    assert box.bounding_box()['y'] >= page.locator('.topnav').bounding_box()['height']
    page.evaluate("""() => {
      document.documentElement.dataset.textscale = 'lg';
      document.documentElement.dataset.theme = 'contrast';
    }""")
    field = box.locator('input[readonly]')
    expect(field).to_be_hidden()
    copy = box.get_by_role('button', name='Copy link')
    copy.press('Enter')
    expect(box.locator('#feed-copy-status')).to_contain_text('Link copied')
    assert page.evaluate('window.copied') == field.input_value()
    assert field.input_value().endswith('/calendar/feed/' + before['token'] + '.ics')
    expect(field).to_be_hidden()
    page.evaluate('window.blockCopy = true')
    copy.click()
    expect(field).to_be_focused()
    assert field.evaluate('e => e.selectionStart === 0 && e.selectionEnd === e.value.length')
    expect(box.locator('#feed-copy-status')).to_contain_text('Copy the selected link')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.emulate_media(media='print')
    expect(box).to_be_hidden()
    assert st.feed_get(c, uid) == before
    assert not [path for path in room_writes(state) if path.startswith('/me/calendar-feed')]


def test_calendar_link_works_without_javascript(room_page):
    page, state, c, context = room_page
    uid = st.get_admin_user(c, 'viewer@test.local')['id']
    token = st.feed_reset(c, uid)
    context.new_cdp_session(page).send('Emulation.setScriptExecutionDisabled', {'value': True})
    page.goto('/me#calendar-feed', timeout=90000)
    box = page.locator('#calendar-feed')
    expect(box.locator('#feed-copy')).to_be_hidden()
    box.locator('.feed-address summary').click()
    field = box.locator('input[readonly]')
    expect(field).to_be_visible()
    assert field.input_value().endswith('/calendar/feed/' + token + '.ics')
    assert box.locator('a[href^="webcal:"]').get_attribute('href').endswith('/' + token + '.ics')
    box.locator('select').select_option('section')
    box.locator('.feed-settings button').click()
    expect(box.locator('.flash')).to_contain_text('Settings saved')
    assert st.feed_get(c, uid)['scope'] == 'section'
