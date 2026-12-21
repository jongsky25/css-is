from contextlib import closing

import pytest
from playwright.sync_api import expect, sync_playwright

import companion_leaderboard
import office_floor
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section
from tests.test_honey_farmdog import earn_weekly_breaks


def test_succulent_unlock(viewer, app_mod):
    assert [st.avatar_stage_at("succulent", p) for p in (399, 400, 699, 700, 701)] == [5, 6, 6, 7, 7]
    assert st.avatar_stage_at("succulent", 0, "admin") == 7
    with closing(st.connect(app_mod.DB)) as conn:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, "succulent", "Fern")
        earn_weekly_breaks(conn, uid, 69)
        assert 'id="succulent-coat"' not in viewer.get("/me").text
        response = viewer.post("/me", data={"avatar_kind": "succulent", "avatar_name": "Fern",
                               "avatar_appearance_mode": "seasonal", "succulent_coat": "rose_spire"})
        assert "Succulent forms unlock at 700 wellness points." in response.text
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == "blue_saucer"


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_succulent_owner_and_motion(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "succulent", "Fern")
        st.set_avatar_wardrobe(conn, uid, "succulent", "personal", ["ceramic", "plant_label"])
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["level"], stats["stage"], stats["stage_name"]) == (6, 7, "Blue Saucer")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        for form, label in (("rose_spire", "Rose Spire"), ("blue_saucer", "Blue Saucer")):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown succulent form")
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .succulent-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".succulent-eyes")).to_have_count(0)
            for item in ("ceramic", "plant_label"):
                expect(preview.locator(f'[data-equipment="{item}"]')).to_have_count(1)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator(".avwrap[data-interactive] .succulent-mature").first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            pet = page.locator(".avwrap[data-interactive][data-kind=succulent]")
            expect(pet.locator(".succulent-mature")).to_have_attribute("data-form", form)
            expect(page.locator(".stage-sub")).to_contain_text(label)
            pet.locator(".av-care-btn").click()
            expect(pet.locator(".succulent-crown")).to_have_css("animation-name", "succulent-swell")
            expect(pet.locator(".succulent-stalk")).to_have_css("animation-name", "succulent-sway")
            expect(pet.locator(".avstage")).to_have_css("animation-name", "none")
            pet.locator(".succulent-walk-btn").click()
            expect(pet.locator(".av-root-feet")).to_be_visible()
            pet.locator(".av-play-btn").press("Enter")
            expect(pet.locator(".av-root-feet")).to_be_hidden(timeout=5000)
            pet.scroll_into_view_if_needed()
            face = pet.locator(".succulent-crown").bounding_box()

            def point(fraction):
                return {"x": face["x"] + face["width"] * fraction, "y": face["y"] + face["height"] / 2}

            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.3)]})
            expect(pet).to_have_attribute("data-reaction-side", "left")
            expect(pet.locator(".succulent-eyes")).to_be_visible()
            page.wait_for_function("document.querySelector('.succulent-held')")
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.7)]})
            expect(pet).to_have_attribute("data-reaction-side", "right")
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            expect(pet.locator(".succulent-lean")).to_have_css("transform", "none")
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.3)]})
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.7)]})
            expect(page.locator(".av-dragging")).to_have_count(1)
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            page.emulate_media(reduced_motion="reduce")
            pet.locator(".succulent-walk-btn").click()
            expect(pet.locator(".av-root-feet")).to_be_hidden()
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your succulent’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip .succulent-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Fern"
                assert set(profile["avatar_wardrobe"]["items"]) == {"ceramic", "plant_label"}
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == label
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
            page.goto(origin + "/office", wait_until="domcontentloaded")
            expect(page.locator(".of-mate.me .succulent-mature").first).to_have_attribute("data-form", form)
        page.goto(origin + "/me#companion-customizer")
        page.locator("#avatar-appearance-mode").select_option("seasonal")
        page.get_by_role("button", name="Save companion").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/me#companion-customizer")
        expect(picker).to_have_value("blue_saucer")
        expect(page.locator("#avatar-appearance-mode")).to_have_value("seasonal")
        browser.close()
