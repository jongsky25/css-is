from contextlib import closing
import re

import pytest
from playwright.sync_api import expect, sync_playwright

import companion_leaderboard
import office_floor
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section
from tests.test_honey_farmdog import earn_weekly_breaks


def test_cat_unlock(viewer, app_mod):
    assert [st.avatar_stage_at("cat", p) for p in (399, 400, 699, 700, 701)] == [5, 6, 6, 7, 7]
    with closing(st.connect(app_mod.DB)) as conn:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, "cat", "Pip")
        earn_weekly_breaks(conn, uid, 69)
        assert 'id="cat-coat"' not in viewer.get("/me").text
        response = viewer.post("/me", data={"avatar_kind": "cat", "avatar_name": "Pip",
                               "avatar_appearance_mode": "seasonal", "cat_coat": "sable"})
        assert "Cat forms unlock at 700 wellness points." in response.text
        assert st.get_admin_user_by_id(conn, uid)["cat_coat"] == "ochre"


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_cat_owner_and_painted_motion(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "cat", "Pip")
        st.set_avatar_wardrobe(conn, uid, "cat", "personal", ["small_cap", "scarf"])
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
        for form in ("sable", "ochre"):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown cat form")
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .cat-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".cat-frames")).to_have_count(0)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator(".avwrap[data-interactive] .cat-mature").first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            pet = page.locator(".avwrap[data-interactive][data-kind=cat]")
            art = pet.locator(".cat-mature")
            expect(art).to_have_attribute("data-form", form)
            cap = art.locator('[data-anchor=head]:has([data-equipment=small_cap])')
            collar = art.locator('[data-anchor=neck]:has([data-equipment=scarf])')
            start_head, start_neck = cap.get_attribute("transform"), collar.get_attribute("transform")
            frames = art.locator(".cat-frames")
            button = pet.locator(".av-play-btn")
            button.press("Enter")
            expect(frames).to_be_visible()
            expect(cap).not_to_have_attribute("transform", start_head)
            expect(collar).not_to_have_attribute("transform", start_neck)
            expect(frames).to_be_hidden(timeout=8000)
            bounds = button.bounding_box()
            for event, fraction, side in [("touchStart", .25, "left"), ("touchMove", .75, "right")]:
                pt = {"x": bounds["x"] + bounds["width"] * fraction, "y": bounds["y"] + bounds["height"]/2}
                touch.send("Input.dispatchTouchEvent", {"type": event, "touchPoints": [pt]})
                expect(pet).to_have_attribute("data-reaction-side", side)
                expect(pet).to_have_class(re.compile("av-petting"))
                expect(frames).to_be_visible()
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            expect(frames).to_be_hidden()
            expect(art.locator(".cat-rest")).to_be_visible()
            # Moving immediately drags, while moving after a hold pets the other cheek.
            page.mouse.move(bounds["x"] + 50, bounds["y"] + 50)
            page.mouse.down()
            page.mouse.move(bounds["x"] + 70, bounds["y"] + 50)
            expect(pet).to_have_class(re.compile("av-dragging"))
            page.mouse.up()
            page.emulate_media(reduced_motion="reduce")
            button.press("Enter")
            expect(frames).to_be_hidden()
            button.press("ArrowRight")
            assert "translate" in pet.evaluate("w=>w.style.transform")
            pet.locator(".av-care-btn").click()
            expect(pet).to_have_class(re.compile("av-caring-feed"))
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your cat’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip .cat-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Pip"
                assert profile["avatar_wardrobe"]["items"] == ["scarf", "small_cap"]
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == form.title()
                mate = next(row for row in office_floor.floor(conn) if row["id"] == uid)
                assert mate["preferences"]["coat"] == form
        browser.close()
