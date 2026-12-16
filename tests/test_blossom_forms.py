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
def test_default_blossom_owner(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        conn.execute("UPDATE admin_user SET avatar_kind=NULL, avatar_name=NULL WHERE id=?", (uid,))
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["level"], stats["stage"], stats["stage_name"]) == (6, 7, "Rose Posy")
        st.set_avatar_wardrobe(conn, uid, "plant", "personal", ["ceramic", "plant_label"], "meadow_arc")
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == "meadow_arc"
        assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == "Meadow Arc"

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        page.goto(origin + "/wellness")
        expect(page.locator(".avwrap[data-interactive] .blossom-mature")).to_have_attribute("data-form", "meadow_arc")
        for form, name in (("rose_posy", "Rose Posy"), ("meadow_arc", "Meadow Arc")):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown plant form")
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .blossom-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".blossom-sway")).to_have_css("animation-name", "none")
            if not page.get_by_label("Pet name").input_value():
                page.get_by_label("Pet name").fill("Peony")
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator(".avwrap[data-interactive] .blossom-mature").first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            plant = page.locator(".avwrap[data-interactive][data-kind=plant]")
            expect(page.locator(".stage-sub")).to_contain_text(name)
            expect(plant.locator('[data-anchor="pot"] [data-equipment="ceramic"]')).to_have_count(1)
            expect(plant.locator('[data-equipment="plant_label"]')).to_have_count(1)
            expect(plant.locator(".blossom-eyes")).to_be_visible()
            plant.get_by_role("button", name="Turn around").tap()
            turn = plant.locator(".companion-orbit")
            expect(turn.locator("image")).to_have_attribute("href", f"/static/avatars/turns/plant-{form}.webp")
            expect(turn).to_be_visible()
            expect(plant.locator(".blossom-eyes")).to_be_hidden()
            plant.locator(".av-care-btn").click()
            expect(turn).to_be_hidden()
            expect(plant.locator(".blossom-eyes")).to_be_visible()
            expect(plant.locator(".blossom-nod").first).to_have_css("animation-name", "blossom-nod")
            expect(plant.locator(".av-soilwet")).to_have_css("animation-name", "av-soak")
            plant.locator(".av-play-btn").press("Enter")
            expect(plant.locator(".av-foot-l")).to_be_visible()
            plant.scroll_into_view_if_needed()
            bounds = plant.locator(".blossom-mature").bounding_box()

            def point(fraction):
                return {"x": bounds["x"] + bounds["width"] * fraction, "y": bounds["y"] + bounds["height"] / 2}

            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.25)]})
            page.wait_for_function("document.querySelector('.plant-held')")
            expect(plant).to_have_attribute("data-reaction-side", "left")
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.75)]})
            expect(plant).to_have_attribute("data-reaction-side", "right")
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.25)]})
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.75)]})
            expect(page.locator(".av-dragging")).to_have_count(1)
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.emulate_media(reduced_motion="reduce")
            expect(plant.locator(".blossom-sway")).to_have_css("animation-name", "none")
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your plant’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip .blossom-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                assert st.get_user_profile(conn, uid)["avatar_name"] == "Peony"
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == name
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
            page.goto(origin + "/office", wait_until="domcontentloaded")
            expect(page.locator(".of-mate.me .blossom-mature").first).to_have_attribute("data-form", form)
        browser.close()
