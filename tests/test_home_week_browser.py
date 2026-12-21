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
