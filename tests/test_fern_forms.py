from contextlib import closing

import pytest
from playwright.sync_api import expect, sync_playwright

import companion_leaderboard
import office_floor
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section
from tests.test_honey_farmdog import earn_weekly_breaks


def test_fern_stage_boundaries():
    assert [st.avatar_stage_at("fern", p) for p in (399, 400, 699, 700, 701)] == [5, 6, 6, 7, 7]
    assert st.avatar_stage_at("fern", 0, "admin") == 7


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_painted_fern_owner(baseline_server, app_mod, tmp_path):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "fern", "Moss")
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["level"], stats["stage"], stats["stage_name"]) == (6, 7, "Tideglass Fan")
        st.set_avatar_wardrobe(conn, uid, "fern", "personal", ["ceramic", "plant_label"], "willowfall_fern")
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == "willowfall_fern"
        assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == "Willowfall Fern"

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        page.goto(origin + "/wellness")
        expect(page.locator(".avwrap[data-interactive] .fern-mature")).to_have_attribute("data-form", "willowfall_fern")
        for form, name in (("tideglass_fan", "Tideglass Fan"), ("willowfall_fern", "Willowfall Fern")):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown fern form")
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .fern-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".fern-branch")).to_have_count(0)
            expect(page.get_by_label("Pet name")).to_have_value("Moss")
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator(".avwrap[data-interactive] .fern-mature").first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            plant = page.locator(".avwrap[data-interactive][data-kind=fern]")
            expect(page.locator(".stage-sub")).to_contain_text(name)
            expect(plant.locator('[data-anchor="pot"] [data-equipment="ceramic"]')).to_have_count(1)
            expect(plant.locator('[data-equipment="plant_label"]')).to_have_count(1)
            expect(plant.locator(".fern-eyes")).to_be_visible()
            expect(plant.locator(".fern-branch")).to_have_count(6)
            expect(plant.locator(".av-foot-l")).to_be_visible()
            plant.locator("svg[data-avatar-kind=fern]").screenshot(path=tmp_path / f"{form}.png")
            plant.locator(".av-care-btn").click()
            expect(plant.locator("[data-water-tip] .fern-wave")).to_have_css("animation-name", "fern-dip")
            expect(plant.locator(".av-soilwet")).to_have_css("animation-name", "av-soak")
            plant.locator(".av-play-btn").press("Enter")
            expect(plant.locator(".av-foot-l")).to_be_visible()
            plant.scroll_into_view_if_needed()
            bounds = plant.locator("svg[data-avatar-kind=fern]").bounding_box()

            def point(fraction):
                return {"x": bounds["x"] + bounds["width"] * fraction, "y": bounds["y"] + bounds["height"] / 2}

            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.25)]})
            page.wait_for_function("document.querySelector('.fern-held')")
            expect(plant).to_have_attribute("data-reaction-side", "left")
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.75)]})
            expect(plant).to_have_attribute("data-reaction-side", "right")
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.25)]})
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.75)]})
            expect(page.locator(".av-dragging")).to_have_count(1)
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.emulate_media(reduced_motion="reduce")
            expect(plant.locator(".fern-wave").first).to_have_css("animation-name", "none")
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your fern’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip .fern-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                assert st.get_user_profile(conn, uid)["avatar_name"] == "Moss"
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == name
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
            page.goto(origin + "/office", wait_until="domcontentloaded")
            expect(page.locator(".of-mate.me .fern-mature").first).to_have_attribute("data-form", form)
        browser.close()
