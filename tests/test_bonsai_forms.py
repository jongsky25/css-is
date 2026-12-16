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
def test_bonsai_owner_artwork_and_motion(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "bonsai", "Juniper")
        st.set_avatar_wardrobe(conn, uid, "bonsai", "personal", ["ceramic", "plant_label"])
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["level"], stats["stage"], stats["stage_name"]) == (6, 7, "Ember Stair")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        for form, name in (("eastward_pine", "Eastward Pine"), ("ember_stair", "Ember Stair")):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown bonsai form")
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .bonsai-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator("filter")).to_have_count(0)
            expect(preview.locator('[data-anchor="pot"] [data-equipment="ceramic"]')).to_have_count(1)
            expect(preview.locator('[data-equipment="plant_label"]')).to_have_count(1)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator(".avwrap[data-interactive] .bonsai-mature").first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            pet = page.locator(".avwrap[data-interactive][data-kind=bonsai]")
            tree = pet.locator(".bonsai-tree")
            expect(page.locator(".stage-sub")).to_contain_text(name)
            expect(pet.locator(".av-foot-l")).to_be_visible()
            pet.locator(".av-play-btn").press("Enter")
            expect(pet.locator(".av-foot-r")).to_have_css("animation-name", "bonsai-root-step")
            pet.locator(".av-care-btn").click()
            expect(tree).to_have_attribute("filter", re.compile("bend"))
            page.wait_for_function("""Math.abs(document.querySelector(
                '.avwrap[data-interactive][data-kind=bonsai] [data-part="left"]').scale.baseVal) > 1""")
            expect(pet.locator(".avstage")).to_have_css("animation-name", "none")
            pet.scroll_into_view_if_needed()
            # The idle loop bends the tree in a breeze at random intervals of several
            # seconds, and one starting just after the release kept the bend filter
            # past the assertion below. Stop it so only the touch moves the tree.
            pet.evaluate("w => clearTimeout(w._avIdleT)")
            bounds = tree.bounding_box()

            def point(fraction):
                return {"x": bounds["x"] + bounds["width"] * fraction, "y": bounds["y"] + bounds["height"] / 2}

            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.25)]})
            expect(pet).to_have_attribute("data-reaction-side", "left")
            page.wait_for_function("document.querySelector('.bonsai-held')")
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.75)]})
            expect(pet).to_have_attribute("data-reaction-side", "right")
            # Idle breezes bend the tree again once it is still, so watch for the hold letting go
            # rather than for the filter being absent when the check happens to look.
            tree.evaluate("""t => { t._avSettled = false; new MutationObserver(() => {
                if (!t.hasAttribute('filter')) t._avSettled = true; }).observe(t, {attributeFilter: ['filter']}); }""")
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.wait_for_function("document.querySelector('.avwrap[data-interactive][data-kind=bonsai] .bonsai-tree')._avSettled")
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.25)]})
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.75)]})
            expect(page.locator(".av-dragging")).to_have_count(1)
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.emulate_media(reduced_motion="reduce")
            pet.locator(".bonsai-walk-btn").click()
            expect(pet.locator(".av-foot-r")).to_have_css("animation-name", "none")
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your bonsai’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip .bonsai-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Juniper"
                assert set(profile["avatar_wardrobe"]["items"]) == {"ceramic", "plant_label"}
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == name
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
            page.goto(origin + "/office", wait_until="domcontentloaded")
            expect(page.locator(".of-mate.me .bonsai-mature").first).to_have_attribute("data-form", form)
        page.goto(origin + "/me#companion-customizer")
        page.locator("#avatar-appearance-mode").select_option("seasonal")
        page.get_by_role("button", name="Save companion").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/me#companion-customizer")
        expect(picker).to_have_value("ember_stair")
        expect(page.locator("#avatar-appearance-mode")).to_have_value("seasonal")
        browser.close()
