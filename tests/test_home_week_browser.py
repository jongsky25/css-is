""""My week" on the Me tab: seven day buttons, today's panel first, no script needed."""
from __future__ import annotations

from tests.test_appearance_browser import page_for, pw, seasonal_browser  # noqa: F401


def test_day_buttons_switch_the_panel_by_tap_and_keyboard(seasonal_browser, viewer):
    for width in (320, 390, 1280):
        context, page = page_for(seasonal_browser, viewer, reduced_motion="reduce",
                                 viewport={"width": width, "height": 900}, java_script_enabled=False)
        try:
            page.goto("http://testserver/?view=me")
            panels = page.locator(".mw-p")
            assert panels.count() == 7
            pw.expect(page.locator("#mw-p-0")).to_be_visible()
            assert page.locator(".mw-p:visible").count() == 1
            page.locator('label[for="mw-2"]').click()
            pw.expect(page.locator("#mw-p-2")).to_be_visible()
            pw.expect(page.locator("#mw-p-0")).to_be_hidden()
            page.locator("#mw-2").focus()
            page.keyboard.press("ArrowRight")
            pw.expect(page.locator("#mw-p-3")).to_be_visible()
            for n in range(7):        # 44 px tall; at least WCAG's 24 px wide on a 320 px screen
                box = page.locator(f'label[for="mw-{n}"]').bounding_box()
                assert box["height"] >= 44 and box["width"] >= 24, (width, n, box)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        finally:
            context.close()


def test_personal_layout_keeps_actions_readable_with_a_companion(seasonal_browser, viewer, app_mod, monkeypatch):
    import office_connect as oc
    from tests.conftest import in_the_directory
    from tests.test_home_me import _name_the_cat, task

    _name_the_cat(app_mod)
    monkeypatch.setattr(oc, 'needs_you', lambda *args: [
        dict(task('wellness', 'todo', '/wellness/apply', 'Book your wellness break'), cta='Apply for a break'),
        task('update', 'info', '/my/feedback', 'Feedback update')])
    with in_the_directory(app_mod, 'viewer@test.local'):
        context, page = page_for(seasonal_browser, viewer, reduced_motion='reduce',
                                 viewport={'width': 390, 'height': 844})
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        try:
            page.goto('http://testserver/?view=me')
            pw.expect(page.locator('#todo-h')).to_have_text('Needs you 1')
            pw.expect(page.locator('#info-h')).to_have_text('Updates 1')
            pw.expect(page.locator('.me-hero-pet .av-play-btn')).to_be_visible()
            for width, scale in [(320, 'lg'), (360, 'md'), (390, 'md'), (768, 'lg'), (1366, 'md')]:
                page.set_viewport_size({'width': width, 'height': 844})
                page.evaluate('size => document.documentElement.dataset.textscale = size', scale)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert page.locator('.me-st .k, .mw-d .dw').evaluate_all(
                    'els => els.every(el => el.scrollWidth <= el.parentElement.clientWidth)')
                assert page.locator('.me-item .tx').first.bounding_box()['width'] >= 190
                assert page.locator('.oc-hi').bounding_box()['width'] >= 105
                assert page.locator('.oc-seg a').first.bounding_box()['height'] >= 44
                pw.expect(page.locator('#todo-h')).to_be_in_viewport()
                if width == 1366:
                    assert page.locator('.me-week').bounding_box()['x'] > page.locator('.me-inbox').bounding_box()['x']
        finally:
            context.close()
