"""Keyboard and no-script journeys through standalone meal request details."""
from datetime import timedelta

from playwright.sync_api import expect

import meals
import storage as st
import tzutil as tz
from conftest import in_the_directory
from tests.test_meals import conn
from tests.test_rooms_guidance_browser import browser, room_page, room_writes


def request_path(c, owner):
    r = meals.create(c, st.get_admin_user(c, owner), title="Training day",
                     day=(tz.today_local() + timedelta(days=3)).isoformat(),
                     venue="Learning centre", pax=18, special_request="Vegetarian " + "a" * 180,
                     wanted={"lunch", "am_snack"}, times={"lunch": "12:15", "am_snack": "09:30"})
    return f"/meals/{r['id']}"


def test_section_updates_lunch_only_by_keyboard(room_page, app_mod):
    page, state, c, context = room_page
    path = request_path(c, "encoder@test.local")
    with in_the_directory(app_mod, "viewer@test.local", path="DETAIL/ADMIN"):
        page.set_viewport_size({"width": 320, "height": 690})
        page.goto(path)
        page.evaluate("document.documentElement.dataset.theme='contrast';document.documentElement.dataset.textscale='lg'")
        lunch = page.locator("article.md-meal").filter(has_text="Lunch")
        lunch.locator("summary").press("Enter")
        page.keyboard.press("Tab")
        status = page.locator("#status-lunch")
        expect(status).to_be_focused()
        status.select_option("requested")
        page.locator("#note-lunch").fill("Order confirmed")
        assert not room_writes(state)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_role("button", name="Update Lunch").press("Enter")
        expect(lunch.locator(".badge")).to_have_text("Ordered")
        expect(lunch.locator(".md-note")).to_have_text("Order confirmed")
        expect(page.locator(".md-counts")).to_have_text("1 awaiting order · 1 ordered")
        lunch.locator("summary").press("Enter")
        expect(status.locator("option[value=delivered]")).to_be_disabled()
        expect(status.locator("option[value=not_delivered]")).to_be_disabled()
        assert room_writes(state) == [path + "/tag"]


def test_owner_reviews_then_withdraws_without_scripts(room_page):
    page, state, c, context = room_page
    path = request_path(c, "viewer@test.local")
    page.set_viewport_size({"width": 390, "height": 844})
    context.new_cdp_session(page).send("Emulation.setScriptExecutionDisabled", {"value": True})
    page.goto(path)
    review = page.locator(".md-withdraw")
    button = review.get_by_role("button", name="Withdraw meal request")
    expect(button).to_be_hidden()
    review.locator("summary").press("Enter")
    expect(review.get_by_role("listitem")).to_have_count(2)
    assert not room_writes(state)
    button.click()
    expect(page.locator(".md-counts")).to_have_text("2 cancelled")
    expect(review).to_have_count(0)
    assert room_writes(state) == [path + "/withdraw"]
