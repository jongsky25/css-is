"""Review Word calendar nicknames using synthetic directory accounts."""
import calendar_people as cp
from playwright.sync_api import expect

from test_calendar_people import world
from tests.test_appearance_browser import page_for, seasonal_browser

URL = "http://testserver/calendar/nicknames"


def test_review_new_and_existing_nicknames(seasonal_browser, admin, world, monkeypatch):
    monkeypatch.setattr(cp, "NICKNAME_PREFILL", {
        "Riza Calpe": "Riz", "Teodoro Calpe": "Teddy", "Mae Calpe": "M", "Nobody Atall": "Nope",
    })
    context, page = page_for(seasonal_browser, admin, viewport={"width": 320, "height": 740},
                             reduced_motion="reduce")
    context.add_init_script("localStorage.css_tour_optout='1'")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(URL, timeout=90000)
        save = page.locator(".nn-save button")
        total = page.locator(".nn-total")
        toggle = page.locator(".nn-toggle")
        replace = page.locator("#nn-replace [name=apply]")
        expect(total).to_contain_text("1 selected")
        expect(replace).not_to_be_checked()
        expect(page.locator("#nn-issues input")).to_have_count(0)
        toggle.click()
        expect(save).to_be_disabled()
        replace.press("Space")
        expect(save).to_be_enabled()
        expect(total).to_contain_text("1 replacement")
        toggle.click()
        expect(total).to_contain_text("2 selected")
        for font in ("system-ui", "DejaVu Sans"):  # a wider system font widens the feedback button
            page.add_style_tag(content=f"body, .sf-float {{ font-family:'{font}' !important }}")
            for width in (320, 390, 700, 768, 900, 1366):
                page.set_viewport_size({"width": width, "height": 800})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert save.evaluate("""button => {
                    const box = button.getBoundingClientRect();
                    const feedback = document.querySelector('.sf-float').getBoundingClientRect();
                    return box.bottom <= innerHeight && (box.right <= feedback.left || box.bottom <= feedback.top);
                }"""), (font, width)
        toggle.click()
        expect(replace).to_be_checked()
        save.click()
        page.wait_for_load_state("load")
        expect(page.locator(".cal-flash")).to_contain_text("Set 1 nickname.")
        expect(page.locator("#nn-done summary")).to_contain_text("Already set (1)")
        people = {p["user_id"]: p["nickname_raw"] for p in cp.load_directory(world["conn"])}
        assert people[world["tek"]] == "Teddy" and people[world["riza"]] == ""
        assert not errors
    finally:
        context.close()


def test_nickname_defaults_without_scripts(seasonal_browser, admin, world, monkeypatch):
    monkeypatch.setattr(cp, "NICKNAME_PREFILL", {"Riza Calpe": "Riz", "Teodoro Calpe": "Teddy"})
    context, page = page_for(seasonal_browser, admin, java_script_enabled=False,
                             viewport={"width": 390, "height": 844})
    try:
        page.goto(URL, timeout=90000)
        expect(page.locator(".nn-toggle")).to_be_hidden()
        page.locator(".nn-save button").click()
        page.wait_for_load_state("load")
        expect(page.locator(".cal-flash")).to_contain_text("Set 1 nickname.")
        people = {p["user_id"]: p["nickname_raw"] for p in cp.load_directory(world["conn"])}
        assert people[world["riza"]] == "Riz" and people[world["tek"]] == "Tek"
    finally:
        context.close()
