"""Calendar drafts on narrow screens, using real local routes and synthetic staff."""
from playwright.sync_api import expect

from tests.conftest import in_the_directory
from tests.test_calendar_entry_pages import conn, uid  # noqa: F401
from tests.test_document_guidance_browser import browser  # noqa: F401
from tests.test_rooms_guidance_browser import room_page as calendar_page, room_writes


def test_quick_add_keeps_actions_in_view_and_resets_each_draft(calendar_page):
    page, state, db, _ = calendar_page
    page.set_viewport_size({'width': 320, 'height': 560})
    page.goto('/?view=calendar&day=2026-10-20')
    page.evaluate('document.documentElement.dataset.textscale="lg"')
    add = page.locator('a.cal-add')
    add.click()
    quick = page.get_by_role('dialog', name='Quick add')
    expect(quick.locator('[name=title]')).to_be_focused()
    expect(quick.locator('[data-audience]')).to_have_value('people')
    assert quick.evaluate('e => e.scrollWidth <= e.clientWidth')
    body = quick.locator('.cq-body')
    assert body.evaluate('e => e.scrollWidth <= e.clientWidth && e.scrollHeight > e.clientHeight')
    save = quick.get_by_role('button', name='Add event')
    for control in (save, quick.get_by_role('link'), quick.get_by_role('button', name='Cancel')):
        expect(control).to_be_in_viewport(ratio=1)
        assert control.bounding_box()['height'] >= 44
    start, end = quick.locator('[name=start_time]'), quick.locator('[name=end_time]')
    start.fill('08:00')
    end.fill('11:30')
    quick.locator('[data-end]').fill('2026-10-21')
    quick.locator('[data-start]').fill('2026-10-22')
    expect(quick.locator('[data-end]')).to_have_value('')
    expect(quick.locator('.datefix-disp').last).to_have_text('Same day')
    quick.get_by_role('button', name='Cancel').click()
    expect(add).to_be_focused()
    add.click()
    expect(quick.locator('[data-start]')).to_have_value('2026-10-20')
    quick.locator('[name=title]').fill('CALEP Quick draft')
    start.fill('09:30')
    start.dispatch_event('change')
    expect(end).to_have_value('10:30')
    save.click()
    expect(page.locator('.cal-flash')).to_contain_text('Added to the calendar')
    assert room_writes(state) == ['/calendar/new']
    assert db.execute("SELECT audience FROM calendar_entry WHERE title='CALEP Quick draft'").fetchone()[0] == 'people'


def test_people_only_draft_goes_to_people_search_without_saving(calendar_page, app_mod):
    page, state, db, _ = calendar_page
    with in_the_directory(app_mod, 'viewer@test.local'):
        page.set_viewport_size({'width': 390, 'height': 844})
        page.goto('/calendar?day=2026-10-20')
        page.locator('a.cal-add').click()
        quick = page.locator('#cal-quick')
        quick.locator('[name=title]').fill('CALEP Planning & review')
        quick.locator('[name=venue]').fill('Room B')
        audience = quick.locator('[data-audience]')
        audience.select_option('people')
        expect(quick.locator('[type=submit]')).to_be_hidden()
        audience.select_option('unit')
        expect(quick.locator('[type=submit]')).to_be_visible()
        audience.select_option('people')
        quick.get_by_role('link', name='Choose people').click()
        expect(page.locator('#cal-form [autofocus]')).to_have_attribute('id', 'people-search')
        expect(page.locator('#people-search')).to_be_focused()
        expect(page.locator('#people-search')).to_be_in_viewport()
        expect(page.locator('[name=title]')).to_have_value('CALEP Planning & review')
        expect(page.locator('[name=venue]')).to_have_value('Room B')
        expect(page.locator('[name=audience]')).to_have_value('people')
        expect(page.locator('[name=start_date]')).to_have_value('2026-10-20')
        page.locator('#people-search').fill('LF-viewer')
        page.locator(f'#people input[value="{uid(db, "viewer@test.local")}"]').check()
        expect(page.locator('.cf-chip')).to_contain_text('LF-viewer')
        assert not room_writes(state)
        for width in (320, 390, 768, 1366):
            page.set_viewport_size({'width': width, 'height': 800})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
            expect(page.locator('.cf-save')).to_be_in_viewport(ratio=1)
