"""Responsive layout and read-only email review against a rendered calendar entry."""
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

import tzutil as tz
from tests.test_calendar_entry_pages import conn, create, uid  # noqa: F401
from tests.test_document_guidance_browser import browser  # noqa: F401
# Reuse the local HTTP adapter and shared browser (actual TestClient requests; external hosts blocked).
from tests.test_rooms_guidance_browser import room_page as calendar_page, room_writes as writes


@pytest.mark.parametrize('width,theme', [(360, 'light'), (390, 'dark'), (768, 'light'), (1280, 'light'), (1440, 'dark'), (1440, 'contrast')])
def test_workspace_resizes_and_notice_requires_review(calendar_page, viewer, width, theme):
    page, state, c, context = calendar_page
    eid = create(viewer, title='Quarterly planning meeting', kind='meeting', venue='Conference room A',
                 start_time='09:00', end_time='11:00', people=[str(uid(c, 'viewer@test.local'))])
    sent = []

    def capture_send(route):
        # Only the final send is answered here; it must not deliver a real notice.
        sent.append(route.request.post_data)
        route.fulfill(status=200, body='Notice submitted')

    page.route('**/notice/send', capture_send)
    page.set_viewport_size({'width': width, 'height': 1000})
    page.goto('/calendar')
    page.evaluate('(theme) => localStorage.setItem("theme", theme)', theme)
    page.goto(f'/calendar/entries/{eid}')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, theme)
    # Facts first: the summary card leads, and on a phone or tablet the paperwork starts folded.
    summary = page.locator('.cal-summary').bounding_box()
    assert summary['y'] < page.locator('#documents').bounding_box()['y']
    fold = page.locator('[data-docs-fold]')
    if width <= 1000:
        assert not fold.evaluate('d => d.open') and not page.locator('input[value=outside]').is_visible()
        fold.locator('summary').first.click()
    assert fold.evaluate('d => d.open')
    assert not page.locator('.cal-outside-fields').is_visible()
    page.locator('input[value=outside]').check()
    assert page.locator('.cal-outside-fields').is_visible()
    page.locator('input[value=blhsd]').check()
    main = page.locator('.cal-work-main').bounding_box()
    side = page.locator('.cal-context').bounding_box()
    assert (side['x'] > main['x'] + main['width']) if width > 1000 else (side['y'] > main['y'])
    agenda = page.locator('#notice-agenda')
    agenda.fill('1. Opening\n2. Updates')
    page.locator('#notice-extra').fill('guest@example.org')
    page.locator('[data-notice-review]').click()
    expect(page.locator('[data-notice-preview]')).to_be_visible()
    expect(page.locator('[data-review-extra]')).to_contain_text('guest@example.org')
    expect(page.locator('[data-review-agenda]')).to_contain_text('2. Updates')
    assert not sent and not writes(state)
    page.locator('[data-notice-edit]').click()
    expect(page.locator('[data-notice-preview]')).not_to_be_visible()
    expect(agenda).to_have_value('1. Opening\n2. Updates')
    page.locator('#notice-extra').fill('invalid')
    page.locator('[data-notice-review]').click()
    expect(page.locator('[data-notice-preview]')).not_to_be_visible()
    page.locator('#notice-extra').fill('guest@example.org')
    page.locator('[data-notice-review]').click()
    # Changes invalidate an existing review even if fields are edited by keyboard.
    agenda.fill('Updated agenda')
    expect(page.locator('[data-notice-preview]')).not_to_be_visible()
    page.locator('[data-notice-review]').click()
    if width == 1440 and theme == 'contrast':
        with page.expect_request('**/notice/send'):
            page.locator('[data-notice-send]').click()
        assert len(sent) == 1 and 'agenda=Updated+agenda' in sent[0]
    assert not writes(state)


@pytest.mark.parametrize('width,theme', [(390, 'light'), (390, 'dark'), (1280, 'contrast')])
def test_status_row_offers_only_other_statuses(calendar_page, viewer, width, theme):
    page, state, c, context = calendar_page
    eid = create(viewer, title='Alignment meeting', kind='meeting', start_time='09:30')
    page.set_viewport_size({'width': width, 'height': 900})
    page.goto('/calendar')
    page.evaluate('(theme) => localStorage.setItem("theme", theme)', theme)
    page.goto(f'/calendar/entries/{eid}')
    row = page.locator('.cal-quick-status')
    # A confirmed item is not offered "confirmed" again.
    expect(row.locator('button')).to_have_text(['Mark tentative', 'Postpone'])
    expect(row.locator('.cal-people-link')).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not writes(state)


@pytest.mark.parametrize('width', [390, 1440])
def test_the_item_sheet_shows_the_facts_and_leaves_paperwork_to_the_full_page(calendar_page, viewer, width):
    page, state, c, context = calendar_page
    eid = create(viewer, title='CALEP Sheet facts', kind='meeting', venue='Conference room A', start_date='2026-10-20',
                 start_time='09:00', end_time='11:00', meeting_url='https://meet.google.com/abc-defg-hij',
                 people=[str(uid(c, 'viewer@test.local'))])
    page.set_viewport_size({'width': width, 'height': 900})
    page.goto('/calendar?day=2026-10-20')
    page.locator(f'.cal-tt[href="/calendar/entries/{eid}"]').first.click()
    sheet = page.locator('#cal-sheet')
    expect(sheet.locator('.cal-summary')).to_contain_text('Tue, Oct 20, 2026 · 09:00–11:00')
    expect(sheet.get_by_role('link', name='Join Google Meet')).to_be_visible()
    expect(sheet.locator('.cal-docs')).to_be_hidden()
    link = sheet.get_by_role('link', name='Documents and email')
    expect(link).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    link.click()                                             # the full page, with the documents open
    expect(page.locator('[data-docs-fold]')).to_have_attribute('open', '')
    expect(page.get_by_role('heading', name='Documents for this activity')).to_be_visible()
    expect(page.locator('.cal-sheet-only')).to_be_hidden()


def test_the_phone_toolbar_shows_all_layouts_and_keeps_actions_in_reach(calendar_page):
    page, state, c, context = calendar_page
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto('/calendar?view=month&scope=bureau')
    m = page.evaluate("""() => {
      const box = s => document.querySelector(s).getBoundingClientRect();
      const views = document.querySelector('.cal-views'), on = views.querySelector('[aria-current="true"]').getBoundingClientRect();
      return {
        actionsByTitle: Math.abs(box('.cal-page-head').top - box('.cal-add').top) < 12,
        allLayouts: views.scrollWidth <= views.clientWidth && views.querySelectorAll('a').length === 5,
        toolbarEnd: Math.round(box('#cal-f').bottom + scrollY),
        pageWidth: document.documentElement.scrollWidth,
        small: [...document.querySelectorAll('.cal-views a, .cal-actions .cal-btn, .cal-jump summary, .cal-nav a, .cal-fdrop > summary, .cal-q, .cal-scope select')]
                 .filter(e => e.getBoundingClientRect().height < 43.5).map(e => e.className || e.textContent),
        chosenInSight: on.left >= views.getBoundingClientRect().left - 1 && on.right <= views.getBoundingClientRect().right + 1,
      };
    }""")
    assert m['actionsByTitle'] and m['allLayouts'] and m['pageWidth'] <= 390 and m['small'] == [] and m['chosenInSight'], m
    assert m['toolbarEnd'] <= 300, m                                          # it used to end near 545 px
    expect(page.get_by_role('link', name='Nov 2026 →')).to_be_visible()       # the arrow keeps its full name
    expect(page.get_by_text('Save as preferred view')).to_have_count(0)
    page.goto('/calendar')                                                    # the month was remembered without a button
    expect(page.locator('.cal-views [aria-current="true"]')).to_have_text('Month')
    page.locator('.cal-fdrop > summary').click()
    panel = page.locator('.cal-fpanel').bounding_box()
    assert panel['x'] >= 0 and panel['x'] + panel['width'] <= 390


@pytest.mark.parametrize('font', ['system-ui', 'DejaVu Sans'])
def test_the_phone_header_stays_on_one_row_with_wider_fonts(calendar_page, font):
    page, *_ = calendar_page
    page.goto('/calendar')
    page.evaluate('font => document.body.style.fontFamily = font', font)
    for width in (320, 375, 390, 393, 401, 430):
        page.set_viewport_size({'width': width, 'height': 844})
        height = page.locator('.topnav').evaluate('e => e.getBoundingClientRect().height')
        assert height < 80, (font, width, height)


def test_adding_on_a_phone_starts_with_the_short_sheet_and_warns_of_a_clash(calendar_page, viewer):
    page, state, c, context = calendar_page
    me = uid(c, 'viewer@test.local')
    create(viewer, title='CALEP Standing meeting', start_date='2026-10-20', start_time='09:00', end_time='10:00', people=[str(me)])
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto('/calendar?day=2026-10-20')
    page.locator('a.cal-add').click()
    quick = page.locator('#cal-quick')
    expect(quick).to_be_visible()                                              # not the long form
    expect(quick.locator('input[name="venue"]')).to_be_visible()
    quick.locator('input[name="start_time"]').fill('09:30')
    quick.locator('input[name="start_time"]').dispatch_event('change')
    expect(quick.locator('input[name="end_time"]')).to_have_value('10:30')     # an hour after the start
    quick.locator('input[name="title"]').fill('CALEP Second thing')
    quick.get_by_role('link', name='More options…').click()
    page.wait_for_url('**/calendar/new?**')
    expect(page.locator('#cal-form input[name="start_time"]')).to_have_value('09:30')
    me_box = page.locator(f'.cf-people input[name="people"][value="{me}"]')
    me_box.check()
    chips = page.locator('#people-chosen .cf-chip')
    expect(chips).to_have_count(1)
    warn = page.locator('#cal-form [data-overlaps]')
    expect(warn).to_contain_text('CALEP Standing meeting, 09:00–10:00')
    expect(warn).to_contain_text('You can still save.')
    chips.first.click()                                                        # the chip takes the person off again
    expect(me_box).not_to_be_checked()
    expect(warn).to_be_hidden()
    assert page.evaluate('document.documentElement.scrollWidth') <= 390
    page.set_viewport_size({'width': 1280, 'height': 900})                     # on a desk, Add still goes to the full form
    page.goto('/calendar?day=2026-10-20')
    page.locator('a.cal-add').click()
    page.wait_for_url('**/calendar/new?day=2026-10-20')


def test_the_key_folds_on_a_phone_and_the_feedback_button_covers_nothing(calendar_page):
    page, state, c, context = calendar_page
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto('/calendar?scope=bureau')
    key = page.locator('details.cal-key')
    expect(key.locator('summary')).to_be_visible()
    expect(key.get_by_text('Icon = type')).to_be_hidden()
    key.locator('summary').click()
    expect(key.get_by_text('Icon = type')).to_be_visible()
    if page.locator('.sf-float').count():
        assert page.locator('.sf-float').evaluate('e => getComputedStyle(e).position') == 'static'
    page.set_viewport_size({'width': 1280, 'height': 900})
    page.goto('/calendar?scope=bureau')
    expect(page.locator('details.cal-key').get_by_text('Icon = type')).to_be_visible()      # room for it on a desk


def test_home_calendar_layouts_and_menus_fit_large_text(calendar_page):
    page, state, _, _ = calendar_page
    page.set_viewport_size({'width': 320, 'height': 844})
    page.goto('/?view=calendar&layout=month')
    page.evaluate('document.documentElement.dataset.textscale="lg"')
    views = page.locator('.cal-views')
    expect(views.get_by_role('link')).to_have_text(['List', 'People', 'Timeline', 'Week', 'Month'])
    assert views.evaluate('e => e.scrollWidth <= e.clientWidth')
    assert page.evaluate("""() => [...document.querySelectorAll(
        '.cal-views a, .cal-actions .cal-btn, .cal-nav a, .cal-fdrop > summary, .cal-q, .cal-scope select'
    )].every(e => e.offsetHeight >= 44 && e.offsetWidth >= 44)""")
    for menu, panel in (('.cal-actions .cal-more', '.cal-menu'), ('.cal-fdrop', '.cal-fpanel')):
        page.locator(menu + ' > summary').click()
        box = page.locator(panel).bounding_box()
        assert box['x'] >= 0 and box['x'] + box['width'] <= 320
        page.keyboard.press('Escape')
        expect(page.locator(panel)).to_be_hidden()
    page.locator('.cal-nav .cal-hop').last.click()
    expect(views.locator('[aria-current]')).to_have_text('Month')
    assert 'view=calendar' in page.url and 'month=' in page.url
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not writes(state)


def test_home_calendar_time_opens_the_entry_sheet(calendar_page, viewer):
    page, state, c, _ = calendar_page
    day = tz.today_local().isoformat()
    eid = create(viewer, title='CALEP Home agenda', kind='travel', start_date=day,
                 start_time='09:00', end_time='11:00', people=[str(uid(c, 'viewer@test.local'))])
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto(f'/?view=calendar&layout=agenda&day={day}')
    item = page.locator('.cal-item').filter(has=page.locator(f'a[href="/calendar/entries/{eid}"]')).first
    # Tap outside the title, where the time is displayed.
    box = item.locator('.cal-time').bounding_box()
    page.mouse.click(box['x'] + 8, box['y'] + 8)
    expect(page.locator('#cal-sheet .cal-summary')).to_contain_text('09:00–11:00')
    page.locator('[data-sheet-close]').click()
    expect(page.locator('#cal-sheet')).to_be_hidden()
    item.get_by_title('Travel claim').click()
    # The new filing form redirects to its own operation ID.
    target = urlsplit(page.url)
    assert target.path.startswith('/travel/new/')
    assert parse_qs(target.query)['entry'] == [str(eid)]
    assert not writes(state)
