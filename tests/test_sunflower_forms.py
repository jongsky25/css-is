from contextlib import closing

import pytest
from playwright.sync_api import expect, sync_playwright

import companion_leaderboard
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section
from tests.test_honey_farmdog import earn_weekly_breaks


def test_sunflower_unlock():
    assert [st.avatar_stage_at("sunflower", p) for p in (399, 400, 699, 700, 701)] == [5, 6, 6, 7, 7]
    assert st.avatar_stage_at("sunflower", 0, "admin") == 7


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_sunflower_owner(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "sunflower", "Sol")
        earn_weekly_breaks(conn, uid, 70)
        st.set_avatar_wardrobe(conn, uid, "sunflower", "personal", ["ceramic", "plant_label"])
        stats = st.wellness_stats(conn, uid)
        assert (stats["level"], stats["stage"], stats["stage_name"]) == (6, 7, "Golden Mantle")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        ctx.add_cookies([cookie])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        touch = ctx.new_cdp_session(page)
        for form, name in (("copper_chorus", "Copper Chorus"), ("golden_mantle", "Golden Mantle")):
            page.goto(origin + "/me#companion-customizer")
            page.get_by_label("Fully grown sunflower form").select_option(form)
            preview = page.locator("#companion-customizer-preview .sunflower-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".sunflower-profile")).to_have_count(0)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator(".avwrap[data-interactive] .sunflower-mature").first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            pet = page.locator(".avwrap[data-interactive][data-kind=sunflower]")
            expect(pet.locator(".blossom-eyes")).to_be_visible()
            expect(pet.locator('[data-equipment="ceramic"]')).to_be_visible()
            expect(pet.locator('[data-equipment="plant_label"]')).to_be_visible()
            expect(page.locator(".stage-sub")).to_contain_text(name)
            pet.locator(".av-play-btn").press("Enter")
            expect(pet.locator(".av-foot-r")).to_be_visible()
            pet.locator(".av-care-btn").click()
            expect(pet.locator(".sunflower-nod").first).to_have_css("animation-name", "sunflower-nod")
            pet.scroll_into_view_if_needed()
            box = pet.locator(".sunflower-mature").bounding_box()

            def point(fraction):
                return [{"x": box["x"] + box["width"] * fraction, "y": box["y"] + box["height"] / 2}]

            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": point(.24)})
            page.wait_for_function("document.querySelector('.sunflower-held')")
            expect(pet.locator(".sunflower-left").first).to_have_css("opacity", "1")
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": point(.76)})
            expect(pet.locator(".sunflower-right").first).to_have_css("opacity", "1")
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            expect(pet.locator(".sunflower-front").first).to_have_css("opacity", "1")
            page.emulate_media(reduced_motion="reduce")
            expect(pet.locator(".sunflower-nod").first).to_have_css("animation-name", "none")
            page.emulate_media(reduced_motion="no-preference")
            page.goto(origin + "/office", wait_until="domcontentloaded")
            expect(page.locator(".of-mate.me .sunflower-mature").first).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == name
        browser.close()
