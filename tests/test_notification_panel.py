"""The panel presents eligible rows without marking them as seen or changing Home's list."""
import office_connect as oc
from playwright.sync_api import expect
from tests.test_shared_accessibility import browser, goto, shell_page  # noqa: F401


def row(url, text, count=1):
    return dict(text=text, url=url, count=count)


def test_group_totals_use_counts_and_keep_repeat_destinations():
    items = [row('/my/feedback', 'Feedback'), row('/approvals#awa', 'Arrangements', 3),
             row('/travel', 'Overdue', 2), row('/travel', 'Due soon'),
             row('/work/mine', 'Browse My work', 0), row('/work/updates', 'Discussion'),
             row('/documents/19', 'Review'), row('/rooms/mine', 'Room decision'),
             row('/work-arrangement/week?week=2026-10-19', 'Confirm'),
             row('/calendar/updates', 'Calendar changes', 2), row('/other', 'Unknown')]
    original = [dict(n) for n in items]
    review, updates, links = oc.notification_groups(items)
    assert [n['text'] for n in review] == ['Arrangements', 'Overdue', 'Due soon', 'Review', 'Confirm']
    assert [n['text'] for n in updates] == ['Feedback', 'Discussion', 'Room decision', 'Calendar changes', 'Unknown']
    assert links == [items[4]]
    assert items == original
    assert sum(n['count'] for n in review + updates) == sum(n['count'] for n in items)


def test_bell_groups_and_empty_state(shell_page, monkeypatch, app_mod):
    page, state, *_ = shell_page
    rows = [row('/my/feedback', 'Feedback'), row('/travel', 'Overdue', 2),
            row('/calendar/updates', 'Calendar changes', 3), row('/work/mine', 'Browse My work', 0)]
    monkeypatch.setattr(app_mod, '_notification_items', lambda *a, **kw: rows)
    goto(page, '/?view=me')
    bell, panel = page.locator('.fb-bell'), page.locator('.notif-menu')
    expect(bell).to_have_accessible_name('Notifications, 6 total')
    bell.press('Enter')
    expect(panel.locator('h2')).to_have_text(['To review 2', 'Updates 4'])
    expect(panel.locator('.notif-more')).to_have_attribute('href', '/work/mine')
    page.keyboard.press('Tab')
    expect(panel.locator('.notif-close')).to_be_focused()
    page.keyboard.press('Tab')
    expect(panel.locator('a').first).to_be_focused()
    page.keyboard.press('Escape')
    expect(bell).to_be_focused()
    expect(panel).to_be_hidden()
    bell.click()
    panel.locator('.notif-close').click()
    expect(bell).to_be_focused()
    expect(bell.locator('.fb-badge')).to_have_text('6')
    rows.clear()
    page.reload()
    bell.click()
    expect(panel.locator('.notif-empty')).to_contain_text('Nothing new.')
    expect(bell.locator('.fb-badge')).to_have_count(0)
    assert panel.locator('a, h2').count() == 0
    page.mouse.click(4, 3)
    expect(panel).to_be_hidden()
    assert set(state['posts']) <= {'/telemetry'}  # only the shell’s passive analytics beacon


def test_long_panel_stays_on_screen_for_home_and_signed_in_survey(shell_page, monkeypatch, app_mod):
    page, state, _, ids = shell_page
    rows = [row('/work/5#task-3', 'Review ' + 'W' * 85), row('/approvals#wellness', 'Wellness breaks', 101)]
    rows += [row('/calendar/updates', f'Update {n}') for n in range(14)]
    monkeypatch.setattr(app_mod, '_notification_items', lambda *a, **kw: rows)
    for route in ('/', '/r/' + ids['qr_token']):
        goto(page, route)
        bell, panel = page.locator('.fb-bell'), page.locator('.notif-menu')
        for width, height in [(320, 690), (390, 844), (740, 320), (1366, 850)]:
            page.set_viewport_size({'width': width, 'height': height})
            page.evaluate("document.documentElement.dataset.textscale='lg'")
            expect(bell).to_have_accessible_name('Notifications, 116 total')
            bell.click()
            expect(panel).to_be_in_viewport(ratio=1)
            assert panel.locator('.notif-list').evaluate(
                'el => el.scrollWidth <= el.clientWidth && el.scrollHeight > el.clientHeight')
            last = panel.locator('.notif-item').last
            last.scroll_into_view_if_needed()
            expect(last).to_be_in_viewport(ratio=1)
            expect(panel.locator('.notif-close')).to_be_in_viewport(ratio=1)
            expect(panel.locator('.notif-item').first).to_have_attribute('href', '/work/5#task-3')
            panel.locator('.notif-close').click()
    assert set(state['posts']) <= {'/telemetry'}  # only the shell’s passive analytics beacon


def test_zero_count_shortcut_works_without_scripts(browser, app_mod, viewer, monkeypatch):
    from tests.test_appearance_browser import page_for

    rows = [row('/work/mine', 'Browse My work', 0)]
    monkeypatch.setattr(app_mod, '_notification_items', lambda *a, **kw: rows)
    context, page = page_for(browser, viewer, java_script_enabled=False, viewport={'width': 390, 'height': 844})
    try:
        page.goto('http://testserver/')
        bell = page.locator('.fb-bell')
        bell.press('Enter')
        expect(bell.locator('.fb-badge')).to_have_count(0)
        expect(page.locator('.notif-menu .notif-close')).to_be_hidden()
        link = page.locator('.notif-more')
        expect(link).to_be_visible()
        expect(link).to_have_attribute('href', '/work/mine')
        bell.press('Enter')
        expect(link).to_be_hidden()
    finally:
        context.close()
