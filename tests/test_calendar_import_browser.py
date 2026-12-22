"""Exercise the Word importer with a synthetic administrator and a real .docx."""
import pytest
from playwright.sync_api import expect

from tests.test_document_guidance_browser import browser
from tests.test_rooms_guidance_browser import room_page
from test_calendar_import_page import HOL_DAY, conn, make_docx, no_holiday, titles, units


@pytest.fixture
def viewer(admin):
    # The local HTTP fixture serves requests through this signed-in client.
    return admin


def check_fit(page):
    # Navigation commits before the stylesheet, deferred scripts and fonts are ready.
    page.wait_for_load_state('load')
    page.evaluate("document.fonts.ready")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator('.word-import select:visible').evaluate_all(
        "fields => fields.every(el => el.getBoundingClientRect().right <= innerWidth)")


def test_word_import_on_phone(room_page, units, no_holiday):
    page, _, db, _ = room_page
    page.set_default_timeout(60000)
    page.set_viewport_size({'width': 320, 'height': 730})
    page.goto('/calendar/import')
    check_fit(page)
    page.locator('#wi-file').set_input_files({
        'name': 'Calendar of activities.docx',
        'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'buffer': make_docx(),
    })
    page.locator('.wi-upload button').click()
    page.wait_for_load_state('load')
    count = page.locator('#cal-sum')
    expect(count).to_have_text('4 of 4 selected', timeout=30000)
    assert titles(db) == []
    check_fit(page)
    expect(page.locator('#wi-colours select:visible')).to_have_count(3)
    for colour, unit in [('cyan', 'Section 4'), ('green', 'Bureau'), ('yellow', 'Section 1')]:
        page.locator(f'[name=map_{colour}]').select_option(str(units[unit]))
    # Section 1 also has Blue, a default absent from the uploaded document.
    expect(page.locator('#wi-conflict')).to_contain_text('Blue')
    for field in page.locator('#wi-colours details select[aria-invalid=true]').all()[::-1]:
        field.select_option('')
    expect(page.locator('[name=owner_3] option[value=cyan]')).to_have_text('Cyan (Section 4)')
    expect(page.locator('#wi-conflict')).to_be_hidden()
    page.locator('[name=audience][value=unit]').check()
    expect(count).to_contain_text('1 bureau-wide')
    expect(page.locator('#wi-warning')).to_contain_text('1 selected item')
    page.locator('[name=map_cyan]').select_option('')
    expect(count).to_contain_text('2 bureau-wide')
    page.locator('[name=map_cyan]').select_option(str(units['Section 4']))
    page.locator('.wi-tools summary').click()
    page.locator('[data-bulk=none]').click()
    expect(count).to_have_text('0 of 4 selected')
    page.locator('[data-bulk=all]').click()
    page.locator('[data-bulk-owner]').select_option('cyan')
    page.locator('[data-bulk=owner]').click()
    expect(page.locator('#wi-warning')).to_be_hidden()
    page.locator(f'[name="hol_{HOL_DAY}"]').check()
    expect(count).to_have_text('4 of 4 selected + 1 holiday')
    page.locator('.cal-clean summary').click()
    check_fit(page)
    page.locator('.cal-sticky button').click()
    page.wait_for_load_state('load')
    expect(page.locator('.cal-flash.err:visible')).to_have_count(0)
    expect(page.locator('h1')).to_have_text('Import summary')
    assert len(titles(db)) == 4
    check_fit(page)
    page.locator('.wi-result a[href$="/people"]').click()
    expect(page.locator('h1')).to_have_text('Match the names')
    check_fit(page)
    page.locator('.wi-links a').first.click()
    page.locator('.cal-undo summary').click()
    page.once('dialog', lambda dialog: dialog.accept())
    page.locator('.cal-undo button').click()
    expect(page.locator('h1')).to_have_text('Review the import')
    assert titles(db) == []
