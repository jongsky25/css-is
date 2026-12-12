from contextlib import closing

import pytest
from playwright.sync_api import expect, sync_playwright

import companion_leaderboard
import office_floor
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section
from tests.test_honey_farmdog import earn_weekly_breaks


def test_owl_threshold_and_locked_form(viewer, app_mod):
    points = (399, 400, 699, 700, 701)
    assert [st.avatar_stage_at("owl", p) for p in points] == [5, 6, 6, 7, 7]
    assert st.avatar_stage_at("owl", 0, "admin") == 7
    with closing(st.connect(app_mod.DB)) as conn:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, "owl", "Pip")
        earn_weekly_breaks(conn, uid, 69)
        assert 'id="owl-coat"' not in viewer.get("/me").text
        response = viewer.post("/me", data={"avatar_kind": "owl", "avatar_name": "Pip",
                               "avatar_appearance_mode": "seasonal", "owl_coat": "pearlwing"})
        assert "Owl forms unlock at 700 wellness points." in response.text
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == "honeyruff"


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_owl_owner_forms_and_motion(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "owl", "Pip")
        st.set_avatar_wardrobe(conn, uid, "owl", "personal", ["small_cap"])
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"], stats["stage_name"]) == (700, 6, 7, "Honeyruff")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        for form, label in (("pearlwing", "Pearlwing"), ("honeyruff", "Honeyruff")):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown owl form")
            assert picker.locator("option").all_text_contents() == ["Honeyruff", "Pearlwing"]
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .owl-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".owl-wings, .owl-swivel")).to_have_count(0)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator('.avwrap[data-interactive][data-kind=owl] .owl-mature').first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            owl = page.locator('.avwrap[data-interactive][data-kind=owl]')
            expect(owl.locator(".owl-mature")).to_have_attribute("data-form", form)
            expect(page.locator(".stage-sub")).to_contain_text(label)
            owl.locator(".av-play-btn").press("Enter")
            expect(owl.locator(".owl-wings")).to_be_visible()
            # Sample the actual animated wing bounds at both stroke extremes and glide.
            clipping = owl.evaluate("""wrap => {
                const svg = wrap.querySelector('svg[data-avatar-kind]');
                const viewport = svg.getBoundingClientRect();
                const flight = svg.getAnimations({subtree:true}).filter(a =>
                    ['owl-beat', 'owl-flight'].includes(a.animationName));
                if (flight.length !== 3) return flight.map(a => a.animationName);
                for (const phase of [.17, .29, .52, .72, .82]) {
                    for (const a of flight) a.currentTime = phase * 2400;
                    for (const wing of svg.querySelectorAll('.owl-wing')) {
                        const r = wing.getBoundingClientRect();
                        if (r.left < viewport.left || r.right > viewport.right ||
                            r.top < viewport.top || r.bottom > viewport.bottom) return {phase, wing:r.toJSON(), viewport:viewport.toJSON()};
                    }
                }
                return null;
            }""")
            assert clipping is None, clipping
            expect(owl.locator(".owl-wings")).to_be_hidden(timeout=5000)
            owl.evaluate("w => w.classList.add('av-do-slowblink')")
            expect(owl.locator(".owl-blink")).to_be_visible()
            expect(owl.locator(".owl-blink")).to_have_css("overflow", "hidden")
            expect(owl.locator(".owl-lids")).to_have_css("animation-name", "owl-blink")
            owl.evaluate("w => w.classList.remove('av-do-slowblink')")
            swivel = owl.locator(".owl-turn")
            strip = owl.locator(".owl-poses")
            expect(owl.locator(".owl-swivel")).to_have_css("overflow", "hidden")
            for fraction, side in ((.25, "left"), (.75, "right")):
                face = owl.locator(".owl-face").bounding_box()
                point = {"x": face["x"] + face["width"] * fraction, "y": face["y"] + face["height"] / 2}
                touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
                expect(owl).to_have_attribute("data-reaction-side", side)
                expect(swivel).to_have_css("--owl-pose", "-12" if side == "left" else "12")
                frame = 0 if side == "left" else 24
                expect(strip).to_have_css("transform", f"matrix(1, 0, 0, 1, {-100 * frame}, 0)")
                touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                expect(swivel).to_have_css("--owl-pose", "0")
            # Track the mouse across the neck axis with the body facing forward.
            page.wait_for_function("w => Date.now() >= w._avPartBusyUntil", arg=owl.element_handle())
            face = owl.locator(".owl-face").bounding_box()
            for fraction, direction in ((-.25, "-12"), (1.25, "12"), (.5, "0")):
                page.mouse.move(face["x"] + fraction * face["width"], face["y"] + face["height"] / 2)
                expect(swivel).to_have_css("--owl-pose", direction)
                expect(owl.locator(".av-tiltstage")).to_have_css("transform", "none")
            page.emulate_media(reduced_motion="reduce")
            expect(owl.locator(".owl-swivel")).to_be_hidden()
            owl.locator(".av-play-btn").press("Enter")
            expect(owl.locator(".owl-wings")).to_be_hidden()
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your owl’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip")).to_contain_text(label)
            expect(page.locator(".gl-strip .owl-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Pip"
                assert profile["avatar_wardrobe"]["items"] == ["small_cap"]
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == label
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
        browser.close()
