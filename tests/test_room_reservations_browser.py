"""Exercise the signed-in reservations list, including plain HTML form submissions."""
from datetime import timedelta

import pytest
from playwright.sync_api import expect

import rooms
import storage as st
from tests.test_room_reservations import request_for
from tests.test_rooms_guidance_browser import browser, room_page, room_writes
from tests.test_rooms_pages import bookable_day, conn, slot_id


def test_filter_and_approved_move_link_on_narrow_screen(room_page):
    page, state, c, context = room_page
    original = request_for(c, 'Moved meeting')
    rooms.approve(c, original['id'], 'approver')
    moved = rooms.request_move(c, original['id'], rooms.add_working_days(c, bookable_day(c), 1),
                               st.get_admin_user_by_id(c, original['requester_user_id']))
    rooms.approve(c, moved['id'], 'approver')
    request_for(c, 'Budget' * 15, hour=12)
    request_for(c, 'Planning', hour=13)
    page.set_viewport_size({'width': 320, 'height': 690})
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    page.goto('/rooms/mine')
    search = page.get_by_role('searchbox', name='Find a meeting or reference')
    visible = page.locator('.rv-item:visible')
    expect(visible).to_have_count(4)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    search.fill('budget')
    expect(visible).to_have_count(1)
    search.fill('unknown')
    expect(page.locator('#rv-results')).to_contain_text('No matches')
    expect(visible).to_have_count(0)
    page.locator('.rv-search button').click()
    expect(search).to_be_focused()
    expect(visible).to_have_count(4)
    search.fill(original['ref_code'].lower())
    expect(visible).to_have_count(1)
    visible.get_by_role('link', name=moved['ref_code']).press('Enter')
    expect(page.locator(f"#room-{moved['id']}")).to_be_focused()
    expect(search).to_have_value('')
    expect(visible).to_have_count(4)
    assert not room_writes(state)


def test_one_date_withdrawal_without_javascript(room_page):
    page, state, c, context = room_page
    day = bookable_day(c)
    entries = rooms.request_series(c, title='Planning', day=day, every_weeks=1,
                                   until=day + timedelta(weeks=2), slot_ids=[slot_id(c, 9)],
                                   requester_user_id=st.get_admin_user(c, 'viewer@test.local')['id'])['reservations']
    context.new_cdp_session(page).send('Emulation.setScriptExecutionDisabled', {'value': True})
    page.goto('/rooms/mine')
    rid = entries[1]['id']
    item = page.locator(f'#room-{rid}')
    item.locator('summary').filter(has_text='Withdraw the whole series').press('Enter')
    expect(item.locator('li')).to_have_count(3)
    item.locator('summary').filter(has_text='Withdraw this date').press('Enter')
    assert not room_writes(state)
    item.get_by_role('button', name='Withdraw this date only').click()
    page.wait_for_url('**/rooms/mine?done=withdrawn')
    assert room_writes(state) == [f'/rooms/{rid}/withdraw']
    assert [rooms.get_reservation(c, r['id'])['status'] for r in entries] == ['requested', 'withdrawn', 'requested']


@pytest.mark.parametrize('bumped,action,status', [(True, 'Book', 'approved'), (False, 'Request', 'requested')])
def test_replacement_matches_button_label(room_page, bumped, action, status):
    page, state, c, context = room_page
    r = request_for(c, 'Planning')
    if bumped:
        rooms.approve(c, r['id'], 'approver')
        rooms.encode(c, by='approver', title='Priority use', day=r['day'], slot_ids=r['slot_ids'],
                     ext={'name': 'Office'}, bump_reason='Priority briefing')
    else:
        rooms.decline(c, r['id'], 'approver', 'Room needed')
    page.goto('/rooms/mine')
    button = page.locator('.rv-options button').first
    expect(button).to_contain_text(action)
    assert not room_writes(state)
    button.click()
    page.wait_for_url(f'**/rooms/mine?ok=*&took={status}')
    assert room_writes(state) == [f"/rooms/{r['id']}/take"]
    assert any(row['status'] == status for row in rooms.list_for_user(c, r['requester_user_id']))
