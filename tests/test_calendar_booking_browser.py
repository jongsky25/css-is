"""Real calendar booking links and withdrawal with synthetic accounts."""
from playwright.sync_api import expect

import rooms
import storage as st
from conftest import in_the_directory
from tests.test_calendar_rooms_pages import book, conn, day
from tests.test_rooms_guidance_browser import browser, room_page, room_writes


def test_approver_opens_the_exact_request_on_a_narrow_phone(room_page, app_mod):
    page, state, c, context = room_page
    page.set_default_timeout(90000)
    page.set_viewport_size({'width': 320, 'height': 690})
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    b = book(c, title='Planning' * 15, approve=False)
    rid = b['id']
    with in_the_directory(app_mod, 'viewer@test.local', path='BOOKING/ADMIN'):
        page.goto(f'/calendar/rooms/{rid}')
        expect(page.locator('.booking-status')).to_have_text('Awaiting approval')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.locator('.booking-withdraw').count() == 0
        page.get_by_role('link', name='Review in Approvals').click()
        page.wait_for_url(f'**/approvals#room-{rid}')
        target = page.locator(f'#room-{rid}:target')
        expect(target).to_contain_text(b['ref_code'])
        expect(target).to_have_css('outline-style', 'solid')
        assert not room_writes(state)
        assert rooms.get_reservation(c, rid)['status'] == 'requested'


def test_booker_can_review_and_withdraw_without_script(room_page):
    page, state, c, context = room_page
    page.set_default_timeout(90000)
    page.set_viewport_size({'width': 390, 'height': 844})
    context.new_cdp_session(page).send('Emulation.setScriptExecutionDisabled', {'value': True})
    eid = st.cal_create(c, 'CALEP Private agenda', day(c).isoformat(), audience='people')
    try:
        b = book(c, who='viewer@test.local')
        rid = b['id']
        c.execute('UPDATE room_reservation SET calendar_entry_id=? WHERE id=?', (eid, rid))
        c.commit()
        page.goto(f'/calendar/rooms/{rid}')
        confirm = page.locator('.booking-withdraw button')
        expect(confirm).to_be_hidden()
        page.locator('.booking-withdraw summary').press('Enter')
        expect(confirm).to_be_visible()
        expect(page.locator('.booking-withdraw')).to_contain_text('24 hours')
        assert not room_writes(state)
        page.get_by_label('Reason (optional)').fill('Moved online')
        confirm.click()
        page.wait_for_url('**/rooms/mine?done=withdrawn')
        assert room_writes(state) == [f'/rooms/{rid}/withdraw']
        reservation = rooms.get_reservation(c, rid)
        assert reservation['status'] == 'withdrawn' and reservation['decide_note'] == 'Moved online'
        assert st.cal_get(c, eid)['status'] == 'confirmed'
    finally:
        st.cal_delete(c, eid)
