"""Calendar colour choices on the synthetic calendar, including the no-script flow."""
from playwright.sync_api import expect

import calendar_tones as ct
from tests.test_appearance_browser import seasonal_browser, page_for
from test_calendar_tones import sections

URL = 'http://testserver/calendar/colours'


def test_filter_preview_reassign_and_release(seasonal_browser, admin, sections):
    context, page = page_for(seasonal_browser, admin, viewport={'width': 390, 'height': 844},
                             reduced_motion='reduce')
    context.add_init_script("localStorage.css_tour_optout='1'")
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    conn, unit = sections['conn'], sections['s7']
    try:
        page.goto(URL, timeout=90000)
        query = page.locator('#col-query')
        query.fill('missing unit')
        expect(page.locator('.col-results')).to_contain_text('No matches')
        query.fill('MAGENTA')
        expect(page.locator('.col-row:visible')).to_have_count(1)
        page.get_by_role('button', name='Clear').click()
        expect(query).to_be_focused()
        query.fill('Local Health Planning')
        row = page.locator(f'#unit-{unit}')
        row.locator('summary.col-line').press('Enter')
        row.locator('.col-move summary').press('Enter')
        row.locator('input[value=teal]').check()
        row.locator('.col-move summary').press('Enter')
        expect(row.locator('.col-preview')).to_contain_text('Section 8 Local Health Financing will lose Teal')
        assert unit not in ct.registry(conn)
        for width in (320, 390, 768, 1366):
            page.set_viewport_size({'width': width, 'height': 800})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        row.locator('button').click()
        page.wait_for_load_state('load')
        expect(page.locator('.cal-flash')).to_contain_text('Section 7 Local Health Planning now uses Teal')
        assert ct.registry(conn)[unit] == 'teal'
        assert ct.effective(conn)[sections['s8']] != 'teal'
        row.locator('summary.col-line').click()
        row.locator('input[value=release]').check()
        row.locator('button').click()
        page.wait_for_load_state('load')
        expect(page.locator('.cal-flash')).to_contain_text('Magenta (default)')
        assert unit not in ct.registry(conn)
        assert not errors
    finally:
        context.close()


def test_no_script_form_and_word_guide(seasonal_browser, admin, sections):
    context, page = page_for(seasonal_browser, admin, java_script_enabled=False,
                             viewport={'width': 320, 'height': 710})
    try:
        page.goto(URL, timeout=90000)
        expect(page.locator('.col-search')).to_be_hidden()
        page.locator('#word-guide summary').click()
        expect(page.locator('#word-guide li')).to_have_count(len(ct.PALETTE))
        unit = sections['s7']
        row = page.locator(f'#unit-{unit}')
        row.locator('summary.col-line').click()
        row.locator('input[value=pink]').check()
        row.locator('button').click()
        page.wait_for_load_state('load')
        expect(page.locator('.cal-flash')).to_contain_text('now uses Pink')
        assert ct.registry(sections['conn'])[unit] == 'pink'
        assert not page.locator(f'#unit-{sections["s8"]} input[value=pink]').count()
    finally:
        context.close()
