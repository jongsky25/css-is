"""Closure and reopening workflows with the real room service."""
from playwright.sync_api import expect

import rooms
from conftest import in_the_directory
from tests.test_rooms_bump_pages import booked, conn, day, sid
from tests.test_rooms_guidance_browser import browser, room_page, room_writes


def test_keyboard_partial_day_error_recovery_and_reopen(room_page, app_mod):
    page, state, c, context = room_page
    d = day(c)
    with in_the_directory(app_mod, "viewer@test.local", path="CLOSURE/ADMIN"):
        page.set_viewport_size({"width": 320, "height": 690})
        context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
        page.goto("/rooms/blocks")
        page.locator("#b-day").fill(d.isoformat())
        start, end = page.locator("#b-from"), page.locator("#b-to")
        expect(start).to_be_hidden()
        page.get_by_role("radio", name="Whole day").press("ArrowRight")
        expect(start).to_be_visible()
        expect(start).to_have_value("")
        start.select_option(str(sid(c, 12)))
        end.select_option(str(sid(c, 9)))
        page.locator("#b-reason").fill("Maintenance " + "A" * 150)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        submit = page.get_by_role("button", name="Close the room")
        submit.press("Enter")
        expect(page.locator("#cl-error")).to_contain_text("later than the start time")
        expect(end).to_be_focused()
        expect(start).to_have_value(str(sid(c, 12)))
        assert not rooms.list_blocks(c)
        end.select_option(str(sid(c, 13)))
        submit.press("Enter")
        expect(page.locator(".cl-item")).to_contain_text("12 PM – 2 PM")
        page.wait_for_load_state("load")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        review = page.locator(".cl-reopen")
        review.locator("summary").press("Enter")
        expect(review).to_contain_text("Cancelled bookings stay cancelled")
        assert room_writes(state) == ["/rooms/blocks", "/rooms/blocks"]
        review.get_by_role("button", name="Confirm reopening").press("Enter")
        expect(page.locator(".cl-list")).to_contain_text("No closures coming up")
        assert not rooms.list_blocks(c) and room_writes(state)[-1] == "/rooms/blocks/reopen"


def test_review_edit_and_confirm_whole_day_without_javascript(room_page, app_mod):
    page, state, c, context = room_page
    old = booked(c, "encoder@test.local", title="Planning workshop")
    with in_the_directory(app_mod, "viewer@test.local", path="CLOSURE/ADMIN"):
        page.set_viewport_size({"width": 390, "height": 844})
        context.new_cdp_session(page).send("Emulation.setScriptExecutionDisabled", {"value": True})
        page.goto("/rooms/blocks")
        page.locator("#b-day").fill(old["day"])
        page.locator("#b-reason").fill("Repairs")
        submit = page.get_by_role("button", name="Close the room")
        submit.click()
        expect(page.locator(".cl-booking")).to_contain_text("Planning workshop")
        page.locator(".cl-booking summary").press("Enter")
        expect(page.locator(".cl-booking ul")).to_be_visible()
        page.get_by_role("button", name="Edit closure").click()
        expect(page.locator("#b-reason")).to_have_value("Repairs")
        expect(page.locator("#b-from")).to_be_hidden()
        assert not rooms.list_blocks(c)
        submit.click()
        expect(page.locator(".cl-review")).to_contain_text("Whole day")
        assert rooms.get_reservation(c, old["id"])["status"] == "approved"
        page.get_by_role("button", name="Cancel 1 booking and close room").click()
        expect(page.locator(".cl-page .flash")).to_contain_text("1 booking cancelled")
        assert rooms.get_reservation(c, old["id"])["status"] == "cancelled"
        assert rooms.list_blocks(c)[0]["whole_day"]
        assert room_writes(state) == ["/rooms/blocks"] * 4
