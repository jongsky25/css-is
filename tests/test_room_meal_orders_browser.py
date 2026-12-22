"""Staff review and record supplier orders through real browser submissions."""
from playwright.sync_api import expect

import rooms_meals as rm
import tzutil as tz
from conftest import in_the_directory
from tests.test_rooms_meals_pages import book, conn
from tests.test_rooms_guidance_browser import browser, room_page, room_writes


def test_group_review_and_filtering_without_scripts(room_page, app_mod):
    page, state, c, context = room_page
    room = book(c, hours=tuple(range(7, 13)))
    rid = room["id"]
    rm.tag(c, rid, "breakfast", "requested", "admin", "Existing order")
    with in_the_directory(app_mod, "viewer@test.local", path="ORDER/ADMIN"):
        page.set_viewport_size({"width": 390, "height": 844})
        context.new_cdp_session(page).send("Emulation.setScriptExecutionDisabled", {"value": True})
        page.goto("/rooms/meals")
        page.locator(".ro-filter summary").press("Enter")
        page.locator("input[type=date][name=from]").fill(room["day"])
        page.locator("input[type=date][name=to]").fill(room["day"])
        page.locator("select[name=show]").select_option("all")
        page.locator("input[name=waiting][type=checkbox]").check()
        page.get_by_role("button", name="Apply filters").press("Enter")
        review = page.locator(".ro-batch")
        review.locator("summary").press("Enter")
        expect(review.get_by_role("listitem")).to_have_count(2)
        expect(review).not_to_contain_text("Breakfast")
        assert not room_writes(state)
        review.get_by_role("button", name="Mark 2 meals as requested").press("Enter")
        expect(page.locator(".ro-card .flash")).to_contain_text("Marked as requested")
        expect(page.locator(".ro-batch")).to_have_count(0)
        assert page.url.endswith(f"#r{rid}") and "show=all" in page.url and "waiting=1" in page.url
        assert room_writes(state) == [f"/rooms/meals/{rid}/tag-all"]
        items = rm.get_form(c, rid)["wanted"]
        assert all(i["status"] == "requested" for i in items)
        assert items[0]["status_note"] == "Existing order"


def test_delivery_date_and_completed_order_feedback(room_page, app_mod):
    page, state, c, context = room_page
    rid = book(c, title="Training " + "A" * 120, hours=(12,))["id"]
    rm.tag(c, rid, "lunch", "requested", "admin")
    with in_the_directory(app_mod, "viewer@test.local", path="ORDER/ADMIN"):
        page.set_viewport_size({"width": 320, "height": 690})
        page.goto("/rooms/meals")
        page.evaluate("document.documentElement.dataset.theme='contrast';document.documentElement.dataset.textscale='lg'")
        editor = page.locator(".ro-edit")
        editor.locator("summary").press("Enter")
        status = editor.locator("select")
        expect(status.locator("option[value=delivered]")).to_be_disabled()
        expect(status.locator("option[value=not_delivered]")).to_be_disabled()
        status.press("ArrowDown")
        expect(status).to_have_value("cancelled")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        c.execute("UPDATE room_reservation SET day=? WHERE id=?", (tz.today_local().isoformat(), rid))
        c.commit()
        page.goto("/rooms/meals")
        editor.locator("summary").press("Enter")
        page.keyboard.press("Tab")
        expect(status).to_be_focused()
        status.select_option("delivered")
        editor.get_by_label("Note for Lunch").fill("Received all portions")
        assert not room_writes(state)
        editor.get_by_role("button", name="Update Lunch").press("Enter")
        expect(page.locator(".ro-page .flash")).to_contain_text("Lunch · Delivered")
        expect(page.locator(".ro-meal")).to_have_count(0)
        page.get_by_role("link", name="See all forms in these dates").click()
        expect(page.locator(".ro-meal")).to_contain_text("Received all portions")
        assert room_writes(state) == [f"/rooms/meals/{rid}/tag"]
