"""The home Calendar tab on a phone: no seasonal banner, and the date range reads on one line."""
from __future__ import annotations

from tests.test_appearance import submit
from tests.test_appearance_browser import page_for, pw, seasonal_browser  # noqa: F401


def test_calendar_tab_has_no_banner_and_a_readable_range(seasonal_browser, admin, viewer):
    assert submit(admin, "publish", theme="christmas", outfit="christmas",
                  artwork_present="1", artwork="1", effects="1").status_code == 303
    for width in (320, 390, 430, 1280):
        context, page = page_for(seasonal_browser, viewer, reduced_motion="reduce",
                                 viewport={"width": width, "height": 900})
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        try:
            page.goto("http://testserver/?view=calendar&layout=schedule")
            if width == 430:                      # the larger text setting phones often use
                page.evaluate('document.documentElement.dataset.textscale="lg"')
            assert page.locator(".celebration").count() == 0
            assert "Maligayang Pasko" not in page.locator("main").inner_text()
            rng = page.locator(".cal-ctl .cal-range")
            pw.expect(rng).to_be_visible()
            box = rng.bounding_box()
            line = float(rng.evaluate("e=>parseFloat(getComputedStyle(e).lineHeight)"))
            assert box["width"] >= 150, (width, box)                  # never a letter-wide column
            if width <= 640:                                          # on phones it has a line of its own
                assert box["height"] <= line * 1.6, (width, box)
            for other in (".cal-q", ".cal-fdrop > summary", ".cal-nav"):
                o = page.locator(other).first.bounding_box()
                overlap = not (o["x"] >= box["x"] + box["width"] or box["x"] >= o["x"] + o["width"]
                               or o["y"] >= box["y"] + box["height"] or box["y"] >= o["y"] + o["height"])
                assert not overlap, (width, other, o, box)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        finally:
            context.close()
