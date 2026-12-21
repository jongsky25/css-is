import re
from contextlib import closing

import pytest
from playwright.sync_api import expect, sync_playwright

import companion_leaderboard
import office_floor
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section
from tests.test_honey_farmdog import earn_weekly_breaks


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_cactus_owner_selection_and_gestures(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "cactus", "Pip")
        st.set_avatar_wardrobe(conn, uid, "cactus", "personal", ["ceramic", "plant_label"])
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"]) == (700, 6, 7)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        picker = page.get_by_label("Fully grown cactus form")
        for form, label in (("carmine_cushion", "Carmine Cushion"), ("apricot_spire", "Apricot Spire")):
            page.goto(origin + "/me#companion-customizer")
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .cactus-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".cactus-lid")).to_have_count(0)
            for item in ("ceramic", "plant_label"):
                expect(preview.locator(f'[data-equipment="{item}"]')).to_have_count(1)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator(".avwrap[data-interactive] .cactus-mature").first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            pet = page.locator(".avwrap[data-interactive][data-kind=cactus]")
            expect(page.locator(".stage-sub")).to_contain_text(label)
            pet.locator(".av-play-btn").press("Enter")
            expect(pet.locator(".av-foot-r")).to_have_css("animation-name", "av-stride")
            pet.locator(".av-care-btn").click()
            expect(pet.locator(".cactus-stem")).to_have_css("animation-name", "cactus-swell")
            expect(pet.locator(".cactus-lid").first).to_have_css("animation-name", "cactus-blink")
            expect(pet.locator(".avstage")).to_have_css("animation-name", "none")
            pet.scroll_into_view_if_needed()
            crown = pet.locator(".cactus-lean")
            box = crown.bounding_box()
            def point(fraction):
                return {"x": box["x"] + fraction * box["width"], "y": box["y"] + box["height"] / 2}

            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.25)]})
            expect(pet).to_have_attribute("data-reaction-side", "left")
            page.wait_for_function("document.querySelector('.cactus-held')")
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.75)]})
            expect(pet).to_have_attribute("data-reaction-side", "right")
            expect(crown).not_to_have_css("transform", "none")
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            expect(crown).to_have_css("transform", "none")
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.25)]})
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.75)]})
            expect(pet).to_have_class(re.compile("av-dragging"))
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.emulate_media(reduced_motion="reduce")
            pet.locator(".cactus-walk-btn").click()
            expect(pet.locator(".av-foot-r")).to_have_css("animation-name", "none")
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your cactus’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip .cactus-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Pip"
                assert set(profile["avatar_wardrobe"]["items"]) == {"ceramic", "plant_label"}
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == label
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
            page.goto(origin + "/office", wait_until="domcontentloaded")
            expect(page.locator(".of-mate.me .cactus-mature").first).to_have_attribute("data-form", form)
        page.goto(origin + "/me#companion-customizer")
        page.locator("#avatar-appearance-mode").select_option("seasonal")
        page.get_by_role("button", name="Save companion").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/me#companion-customizer")
        expect(picker).to_have_value("apricot_spire")
        expect(page.locator("#avatar-appearance-mode")).to_have_value("seasonal")
        browser.close()
