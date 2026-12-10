"""The 💬 feedback button no longer floats over the home page's buttons.

docs/HOME_PAGE_PLAN.md, Phase 0: fixed in the corner, it sat on the "Needs you" and
to-do buttons and the calendar's "+" while scrolling. On the home page it now waits
at the end of the page."""
from __future__ import annotations

import pytest

from tests.conftest import in_the_directory
from tests.test_appearance_browser import page_for, seasonal_browser  # noqa: F401


@pytest.mark.parametrize("view", ["me", "team", "calendar"])
def test_feedback_button_sits_at_the_end_and_covers_nothing(seasonal_browser, viewer, app_mod, view):
    with in_the_directory(app_mod, "viewer@test.local"):
        for width in (390, 1280):
            context, page = page_for(seasonal_browser, viewer, reduced_motion="reduce",
                                     viewport={"width": width, "height": 800})
            context.add_init_script("localStorage.setItem('css_tour_optout','1')")
            try:
                page.goto(f"http://testserver/?view={view}")
                btn = page.locator("#sfBtn")
                assert btn.evaluate("(el)=>getComputedStyle(el).position") == "static"
                assert btn.is_visible() and "Send feedback" in btn.inner_text()
                covered = page.evaluate("""()=>{const b=document.getElementById('sfBtn').getBoundingClientRect();
                    return [...document.querySelectorAll('main a, main button, main input')].filter(el=>{
                      const r=el.getBoundingClientRect(); if(!r.width||!r.height) return false;
                      return r.left<b.right && b.left<r.right && r.top<b.bottom && b.top<r.bottom;
                    }).map(el=>el.outerHTML.slice(0,80))}""")
                assert covered == []
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            finally:
                context.close()
