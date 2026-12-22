"""The birthday list stays usable on narrow screens and on paper."""
import storage as st
from tests.test_appearance_browser import page_for, seasonal_browser  # noqa: F401
from tests.test_birthday_calendar import acct  # noqa: F401


def test_month_picker_date_order_and_print(seasonal_browser, viewer, acct, app_mod):
    c, uid = acct
    today = app_mod._today_local()
    st.set_birthday(c, uid, today.month, today.day, "none")
    ctx, page = page_for(seasonal_browser, viewer, viewport={"width": 320, "height": 690},
                         reduced_motion="reduce")
    ctx.add_init_script("localStorage.css_tour_optout='1'")
    try:
        page.goto("http://testserver/calendar/birthdays", timeout=90000)
        page.evaluate("""() => {
            document.documentElement.dataset.theme='contrast';
            document.documentElement.dataset.textscale='lg';
        }""")
        picker = page.locator(".bd-month summary")
        picker.focus()
        page.keyboard.press("Enter")
        assert page.locator(".bd-choices a:visible").count() == 12
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.keyboard.press("Enter")
        page.get_by_role("link", name="By date", exact=True).click()
        assert page.locator(".bd-dates .bd-today").is_visible()
        page.get_by_role("link", name="Next month", exact=True).click()
        assert "order=date" in page.url
        assert page.locator(".bd-empty").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator(".bd-empty a").click()
        assert page.locator(".bd-order [aria-current]").inner_text() == "By date"
        page.emulate_media(media="print")
        assert str(today.year) in page.locator(".birthdays h1").inner_text()
        assert page.locator(".bd-dates time").is_visible()
        assert not page.locator(":is(.bd-controls, .bd-actions, #sfBtn, .bd-highlight):visible").count()
    finally:
        ctx.close()
