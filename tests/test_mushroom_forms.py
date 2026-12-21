from contextlib import closing

import pytest
from playwright.sync_api import expect, sync_playwright

import companion_leaderboard
import office_floor
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section
from tests.test_honey_farmdog import earn_weekly_breaks


def test_mushroom_threshold_and_locked_form(viewer, app_mod):
    points = (399, 400, 699, 700, 701)
    assert [st.avatar_stage_at("mushroom", p) for p in points] == [5, 6, 6, 7, 7]
    assert st.avatar_stage_at("mushroom", 0, "admin") == 7
    with closing(st.connect(app_mod.DB)) as conn:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, "mushroom", "Pip")
        earn_weekly_breaks(conn, uid, 69)
        assert 'id="mushroom-coat"' not in viewer.get("/me").text
        response = viewer.post("/me", data={"avatar_kind": "mushroom", "avatar_name": "Pip",
                               "avatar_appearance_mode": "seasonal", "mushroom_coat": "lantern_bell"})
        assert "Mushroom forms unlock at 700 wellness points." in response.text
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == "honeyfold"


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_mushroom_owner_forms_and_motion(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "mushroom", "Pip")
        st.set_avatar_wardrobe(conn, uid, "mushroom", "personal", ["pot_wrap", "decorative_stake"])
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"], stats["stage_name"]) == (700, 6, 7, "Honeyfold")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        for form, label in (("lantern_bell", "Lantern Bell"), ("honeyfold", "Honeyfold")):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown mushroom form")
            assert picker.locator("option").all_text_contents() == ["Honeyfold", "Lantern Bell"]
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .mushroom-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".mush-feet")).to_have_count(0)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator('.avwrap[data-interactive][data-kind=mushroom] .mushroom-mature').first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            mushroom = page.locator('.avwrap[data-interactive][data-kind=mushroom]')
            expect(mushroom.locator(".mushroom-mature")).to_have_attribute("data-form", form)
            expect(page.locator(".stage-sub")).to_contain_text(label)
            expect(mushroom.locator('[data-equipment="pot_wrap"]')).to_have_count(1)
            expect(mushroom.locator('[data-equipment="decorative_stake"]')).to_have_count(1)
            play = mushroom.locator(".av-play-btn")
            play.press("Enter")
            expect(mushroom.locator(".mush-feet")).to_be_visible()
            expect(mushroom.locator(".mush-foot-left")).to_have_css("animation-name", "mush-left-step")
            expect(mushroom.locator(".av-root-feet")).to_have_count(0)
            play.scroll_into_view_if_needed()
            box = play.bounding_box()
            y = box["y"] + box["height"] * .5
            def point(fraction):
                return {"x": box["x"] + box["width"] * fraction, "y": y}

            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.3)]})
            expect(mushroom).to_have_attribute("data-mush-side", "left")
            expect(mushroom).to_have_attribute("data-mush-hold", "")
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.7)]})
            expect(mushroom).to_have_attribute("data-mush-side", "right")
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            expect(mushroom.locator(".av-spore")).to_have_css("animation-name", "av-rise")
            # Moving immediately, before the hold, still drags the whole pot.
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point(.3)]})
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [point(.6)]})
            expect(page.locator(".av-dragging")).to_have_count(1)
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            mushroom.locator("[data-care-action=water]").click()
            expect(mushroom.locator(".av-soilwet")).to_have_count(1)
            page.emulate_media(reduced_motion="reduce")
            play.press("Enter")
            expect(mushroom.locator(".mush-feet")).to_be_hidden()
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your mushroom’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip")).to_contain_text(label)
            expect(page.locator(".gl-strip .mushroom-mature")).to_have_attribute("data-form", form)
            page.goto(origin + "/office", wait_until="domcontentloaded")
            expect(page.locator(".mushroom-mature").first).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Pip"
                assert set(profile["avatar_wardrobe"]["items"]) == {"pot_wrap", "decorative_stake"}
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == label
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
        browser.close()
