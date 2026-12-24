"""Staff can search and filter the queue without scripts or order mutations."""
from playwright.sync_api import expect

from conftest import in_the_directory
from tests.test_manage_meal_requests import make_request
from tests.test_rooms_meals_pages import book, conn
from tests.test_rooms_guidance_browser import browser, room_page, room_writes


def test_keyboard_search_preserves_filter_and_opens_the_right_request(room_page, app_mod):
    page, state, c, context = room_page
    first = make_request(c, "Planning & training")
    make_request(c, "Second activity")
    with in_the_directory(app_mod, "viewer@test.local", path="QUEUE/ADMIN"):
        page.set_viewport_size({"width": 390, "height": 844})
        context.new_cdp_session(page).send("Emulation.setScriptExecutionDisabled", {"value": True})
        page.goto("/meals")
        filters = page.locator(".mq-filters")
        filters.get_by_text("To order").press("Enter")
        search = page.locator("#mq-q")
        search.fill("Planning & training")
        search.press("Enter")
        expect(page.locator(".mq-card")).to_have_count(1)
        expect(filters.locator("[aria-current]")).to_contain_text("To order")
        filters.get_by_text("Withdrawn").press("Enter")
        expect(page.locator(".mq-empty")).to_contain_text("No matching requests")
        expect(search).to_have_value("Planning & training")
        page.get_by_role("link", name="Clear search").press("Enter")
        expect(search).to_have_value("")
        expect(filters.locator("[aria-current]")).to_contain_text("Withdrawn")
        page.get_by_role("link", name="Show all meal requests").click()
        expect(page.locator(".mq-card")).to_have_count(2)
        page.get_by_role("link", name="Manage meals for Planning & training").press("Enter")
        expect(page).to_have_url(f"/meals/{first['id']}")
        assert not room_writes(state)


def test_large_type_and_long_titles_keep_room_order_reachable(room_page, app_mod):
    page, state, c, context = room_page
    room = book(c, title="A" * 150)
    with in_the_directory(app_mod, "viewer@test.local", path="QUEUE/ADMIN"):
        page.set_viewport_size({"width": 320, "height": 690})
        page.goto("/meals")
        page.evaluate("document.documentElement.dataset.theme='contrast';document.documentElement.dataset.textscale='lg'")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator(".mq-tools button").evaluate("el => getComputedStyle(el).whiteSpace === 'nowrap'")
        page.get_by_role("link", name="Manage room order").click()
        expect(page.locator(f"#r{room['id']}")).to_be_visible()
        assert page.url.endswith(f"#r{room['id']}")
        assert not room_writes(state)
