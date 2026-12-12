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


def test_fish_threshold_and_locked_form(viewer, app_mod):
    points = (399, 400, 699, 700, 701)
    assert [st.avatar_stage_at("fish", p) for p in points] == [5, 6, 6, 7, 7]
    assert st.avatar_stage_at("fish", 0, "admin") == 7
    with closing(st.connect(app_mod.DB)) as conn:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, "fish", "Pip")
        earn_weekly_breaks(conn, uid, 69)
        assert 'id="fish-coat"' not in viewer.get("/me").text
        response = viewer.post("/me", data={"avatar_kind": "fish", "avatar_name": "Pip",
                               "avatar_appearance_mode": "seasonal", "fish_coat": "moonveil"})
        assert "Fish forms unlock at 700 wellness points." in response.text
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == "marigold"


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_fish_owner_forms_and_motion(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "fish", "Pip")
        st.set_avatar_wardrobe(conn, uid, "fish", "personal", ["small_cap"])
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"], stats["stage_name"]) == (700, 6, 7, "Marigold Fan")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        for form, label in (("moonveil", "Moonveil"), ("marigold", "Marigold Fan")):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown fish form")
            assert picker.locator("option").all_text_contents() == ["Marigold Fan", "Moonveil"]
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .fish-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".fish-lid")).to_have_count(0)
            expect(preview.locator('[data-anchor="head"] [data-equipment="small_cap"]')).to_have_count(1)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator('.avwrap[data-interactive][data-kind=fish] .fish-mature').first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            fish = page.locator('.avwrap[data-interactive][data-kind=fish]')
            expect(fish.locator(".fish-mature")).to_have_attribute("data-form", form)
            expect(page.locator(".stage-sub")).to_contain_text(label)
            # Reverse direction before reaching profile. Keep the viewport at full
            # width while the fish moves through the painted three-quarter poses.
            play = fish.locator(".av-play-btn")
            play.press("ArrowLeft")
            angles = fish.locator(".fish-angles")
            expect(angles).to_be_visible()
            assert angles.evaluate("e => e.viewBox.baseVal.width") == 120
            play.press("ArrowRight")
            expect(angles).to_be_hidden()
            expect(fish.locator(".fish-profile")).to_have_attribute("transform", "")
            fish.locator(".av-play-btn").press("Enter")
            expect(fish.locator(".fish-stroke")).to_be_visible()
            expect(fish.locator(".fish-stroke")).to_be_hidden(timeout=5000)
            fish.evaluate("w => w.classList.add('av-do-blink')")
            expect(fish.locator(".fish-lid")).to_be_visible()
            fish.evaluate("w => w.classList.remove('av-do-blink')")
            for fraction, side in ((.25, "left"), (.75, "right")):
                face = fish.locator(".fish-mature").bounding_box()
                point = {"x": face["x"] + face["width"] * fraction, "y": face["y"] + face["height"] / 2}
                touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
                expect(fish).to_have_attribute("data-reaction-side", side)
                expect(fish).to_have_class(re.compile(r"\bav-petting\b"))
                touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                expect(fish.locator(".fish-turn")).to_have_css("transform", "none")
            fish.locator(".av-explore-btn").click()
            expect(page.locator(".av-explore-pet .fish-mature")).to_have_attribute("data-form", form)
            expect(fish.locator(".av-water")).to_have_count(1)
            fish.locator(".av-explore-btn").click()
            expect(fish.locator(".fish-mature")).to_be_visible()
            page.emulate_media(reduced_motion="reduce")
            fish.locator(".av-play-btn").press("Enter")
            expect(fish.locator(".fish-stroke")).to_be_hidden()
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your fish’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip")).to_contain_text(label)
            expect(page.locator(".gl-strip .fish-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Pip"
                assert profile["avatar_wardrobe"]["items"] == ["small_cap"]
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == label
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
        browser.close()
