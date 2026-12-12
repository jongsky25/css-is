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


def test_bird_threshold_and_locked_form(viewer, app_mod):
    points = (399, 400, 699, 700, 701)
    assert [st.avatar_stage_at("bird", p) for p in points] == [5, 6, 6, 7, 7]
    assert st.avatar_stage_at("bird", 0, "admin") == 7
    with closing(st.connect(app_mod.DB)) as conn:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, "bird", "Pip")
        earn_weekly_breaks(conn, uid, 69)
        assert 'id="bird-coat"' not in viewer.get("/me").text
        response = viewer.post("/me", data={"avatar_kind": "bird", "avatar_name": "Pip",
                               "avatar_appearance_mode": "seasonal", "bird_coat": "tideplume"})
        assert "Bird forms unlock at 700 wellness points." in response.text
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == "cloverfan"


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_bird_owner_forms_and_motion(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "bird", "Pip")
        st.set_avatar_wardrobe(conn, uid, "bird", "personal", ["small_cap"])
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"], stats["stage_name"]) == (700, 6, 7, "Cloverfan")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        for form, label in (("tideplume", "Tideplume"), ("cloverfan", "Cloverfan")):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown bird form")
            assert picker.locator("option").all_text_contents() == ["Cloverfan", "Tideplume"]
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .bird-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".bird-blink, [href$='turn.webp'], [href$='glance.webp']")).to_have_count(0)
            expect(preview.locator('[data-anchor="head"] [data-equipment="small_cap"]')).to_have_count(1)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator('.avwrap[data-interactive][data-kind=bird] .bird-mature').first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            bird = page.locator('.avwrap[data-interactive][data-kind=bird]')
            expect(bird.locator(".bird-mature")).to_have_attribute("data-form", form)
            expect(page.locator(".stage-sub")).to_contain_text(label)
            bird.locator(".av-play-btn").press("Enter")
            expect(bird.locator(".bird-wing").first).to_have_css("animation-name", "bird-stroke")
            # Sample the actual animated wing bounds at both stroke extremes and glide.
            clipping = bird.evaluate("""wrap => {
                const svg = wrap.querySelector('svg[data-avatar-kind]');
                const viewport = svg.getBoundingClientRect();
                const flight = svg.getAnimations({subtree:true}).filter(a =>
                    ['bird-stroke', 'bird-flight'].includes(a.animationName));
                if (flight.length !== 3) return flight.map(a => a.animationName);
                for (const phase of [.17, .28, .49, .65, .79, .93]) {
                    for (const a of flight) a.currentTime = phase * 2400;
                    for (const wing of svg.querySelectorAll('.bird-wing')) {
                        const r = wing.getBoundingClientRect();
                        if (r.left < viewport.left || r.right > viewport.right ||
                            r.top < viewport.top || r.bottom > viewport.bottom) return {phase, wing:r.toJSON(), viewport:viewport.toJSON()};
                    }
                }
                return null;
            }""")
            assert clipping is None, clipping
            expect(bird.locator(".bird-wing").first).to_have_css("animation-name", "none", timeout=5000)
            bird.evaluate("w => w.classList.add('av-do-slowblink')")
            expect(bird.locator(".bird-blink")).to_be_visible()
            expect(bird.locator(".bird-blink")).to_have_css("animation-name", "bird-blink")
            bird.evaluate("w => w.classList.remove('av-do-slowblink')")
            for fraction, side in ((.25, "left"), (.75, "right")):
                face = bird.locator(".bird-face").bounding_box()
                point = {"x": face["x"] + face["width"] * fraction, "y": face["y"] + face["height"] / 2}
                touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
                expect(bird).to_have_attribute("data-reaction-side", side)
                expect(bird).to_have_class(re.compile(r"\bav-petting\b"))
                pose = bird.locator(".bird-turn-" + side)
                expect(pose).to_have_css("opacity", "1")
                expect(bird.locator(".bird-forward")).to_have_css("opacity", "0")
                touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                expect(bird.locator(".bird-forward")).to_have_css("opacity", "1")
            page.emulate_media(reduced_motion="reduce")
            bird.locator(".av-play-btn").press("Enter")
            expect(bird.locator(".bird-wing").first).to_have_css("animation-name", "none")
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name="Choose your bird’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip")).to_contain_text(label)
            expect(page.locator(".gl-strip .bird-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Pip"
                assert profile["avatar_wardrobe"]["items"] == ["small_cap"]
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == label
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
        browser.close()
