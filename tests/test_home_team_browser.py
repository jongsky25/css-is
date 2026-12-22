"""Team home layout and native disclosures, using synthetic rosters."""
import office_connect as oc
from tests.conftest import _auth_client, in_the_directory
from tests.test_appearance_browser import page_for, pw, seasonal_browser  # noqa: F401
from tests.test_home_me import _name_the_cat
from tests.test_home_team import _day


def test_team_decisions_and_filing_reminder_are_separate(seasonal_browser, app_mod, monkeypatch):
    roster = oc.team_today(_day(dict(onsite=['Ana', 'Ben'], field=['Cy'], unfiled=['Dee'])))
    rows = [
        dict(key='awa', icon='🗓️', tone='todo', title='2 work arrangements to decide',
             detail='Ana, Ben', url='/approvals#awa', cta='Review'),
        dict(key='unfiled', icon='📝', tone='info', title='1 has not filed',
             detail='Dee', url='/work-arrangement/schedule', cta='See')]
    monkeypatch.setattr(oc, 'team_today', lambda data: roster)
    monkeypatch.setattr(oc, 'team_needs', lambda *args: dict(rows=rows, mine=2))
    manager = _auth_client(app_mod, 'section_manager')
    with in_the_directory(app_mod, 'manager@test.local'):
        context, page = page_for(seasonal_browser, manager, reduced_motion='reduce',
                                 viewport={'width': 390, 'height': 844})
        context.add_init_script("localStorage.css_tour_optout='1'")
        try:
            page.goto('http://testserver/')
            approvals = page.get_by_role('region', name='Needs you', exact=True)
            pw.expect(approvals.get_by_role('link')).to_have_attribute('href', '/approvals#awa')
            pw.expect(approvals.get_by_role('link')).to_be_in_viewport()
            reminder = page.get_by_role('region', name='Filing reminder')
            pw.expect(reminder.get_by_role('link')).to_have_attribute('href', '/work-arrangement/schedule')
            pw.expect(page.locator('.tm-mine')).to_contain_text('2 things need you on Me')
            pw.expect(page.locator('.tm-groups .n').first).to_have_text('Ana, Ben')
            assert page.locator('.tm-groups details').count() == 0
            for width, scale in [(320, 'lg'), (360, 'md'), (768, 'lg'), (1366, 'md')]:
                page.set_viewport_size({'width': width, 'height': 844})
                page.evaluate('s => document.documentElement.dataset.textscale = s', scale)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert page.locator('.tm-tiles a').evaluate_all(
                    'els => els.length === 3 && els.every(el => el.clientHeight >= 44 && el.scrollWidth <= el.clientWidth)')
                today = page.locator('.tm-today').bounding_box()
                if width == 1366:
                    assert approvals.bounding_box()['x'] >= today['x'] + today['width']
                else:
                    assert approvals.bounding_box()['y'] >= today['y'] + today['height']
            rows.pop(0)
            page.reload()
            pw.expect(approvals).to_contain_text('Nothing from your team is waiting on you.')
            pw.expect(reminder).to_be_visible()
        finally:
            context.close()


def test_team_roster_expands_by_keyboard_and_respects_artwork(seasonal_browser, viewer, app_mod, monkeypatch):
    people = ['LongSurname' * 5] + [f'Person {n}' for n in range(oc.TEAM_NAMES_OPEN)]
    roster = oc.team_today(_day(dict(onsite=people)))
    monkeypatch.setattr(oc, 'team_today', lambda data: roster)
    _name_the_cat(app_mod)
    with in_the_directory(app_mod, 'viewer@test.local'):
        context, page = page_for(seasonal_browser, viewer, reduced_motion='reduce',
                                 viewport={'width': 320, 'height': 750})
        context.add_init_script("localStorage.css_tour_optout='1'; localStorage.textscale='lg'")
        try:
            page.goto('http://testserver/')
            pw.expect(page.locator('.tm-needs')).to_have_count(0)
            summary = page.locator('.tm-groups summary')
            names = page.locator('.tm-groups .n')
            pw.expect(names).to_be_hidden()
            assert summary.bounding_box()['height'] >= 44
            summary.focus()
            page.keyboard.press('Enter')
            pw.expect(names).to_be_visible()
            pw.expect(names).to_contain_text(people[-1])
            assert 'Hide names' in summary.inner_text()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.keyboard.press('Space')
            pw.expect(names).to_be_hidden()
            assert 'Show names' in summary.inner_text()
            stage = page.locator('.me-hero-pet')
            backdrop = 'el => getComputedStyle(el, "::after").backgroundImage'
            assert 'home-window.webp' in stage.evaluate(backdrop)
            for attr in ('data-season-artwork', 'data-theme'):
                page.evaluate("a => document.documentElement.setAttribute(a, a === 'data-theme' ? 'contrast' : '1')", attr)
                assert stage.evaluate(backdrop) == 'none'
                pw.expect(stage.locator('.av-play-btn')).to_be_visible()
                page.evaluate('a => document.documentElement.removeAttribute(a)', attr)
        finally:
            context.close()
