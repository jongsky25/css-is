from contextlib import closing
import re

from playwright.sync_api import expect, sync_playwright
import pytest

import companion_leaderboard
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section
from tests.test_honey_farmdog import earn_weekly_breaks


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_painted_turtle_owner(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "turtle", "Pip")
        st.set_avatar_wardrobe(conn, uid, "turtle", "personal", ["small_cap", "scarf"])
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"], stats["stage_name"]) == (700, 6, 7, "Ambervault")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        ctx.add_cookies([cookie])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.clock.install(time="2026-12-07T12:20:00")
        touch = ctx.new_cdp_session(page)
        for form in ("jadestream", "ambervault"):
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label("Fully grown turtle form")
            picker.select_option(form)
            preview = page.locator("#companion-customizer-preview .turtle-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(".turtle-frames")).to_have_count(0)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator('.avwrap[data-interactive] .turtle-mature').first).to_have_attribute("data-form", form)
            page.goto(origin + "/me")
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip .turtle-mature")).to_have_attribute("data-form", form)
            expect(page.locator(".gl-strip")).to_contain_text(form.title())
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Pip"
                assert profile["avatar_wardrobe"] == dict(mode="personal", items=["scarf", "small_cap"], coat=form)
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == form.title()
            page.goto(origin + "/office")
            page.locator('#of-destinations [data-scene="office"]').click()
            floor_pet = page.locator(f'.of-scene-office .of-seat .avwrap:has(.turtle-mature[data-form="{form}"])').first
            gait = floor_pet.locator(".turtle-floor-gait")
            floor_pet.evaluate("w => w.classList.add('of-travelling', w.dataset.gait)")
            expect(gait).to_have_css("display", "block")
            expect(gait.locator("image")).to_have_css("animation-name", "of-turtle-stride")
            # A full stride, including its wrap, should keep the feet on the same ground line.
            heights = floor_pet.evaluate("""w => {
                const stage = w.querySelector('.avstage');
                w.style.setProperty('--of-step', '1s');
                const animations = stage.getAnimations({subtree:true});
                return Array.from({length:17}, (_, i) => {
                    for (const a of animations) {
                        a.pause();
                        a.currentTime = i * 1000 / 16 + 1;
                    }
                    return new DOMPoint(60, 120).matrixTransform(stage.getCTM()).y;
                });
            }""")
            assert max(heights) - min(heights) < 1
            page.emulate_media(reduced_motion="reduce")
            expect(gait).to_have_css("display", "none")
            expect(floor_pet.locator(".turtle-rest")).not_to_have_css("display", "none")
            page.emulate_media(reduced_motion="no-preference")
            page.clock.set_system_time("2026-12-07T23:20:00")
            page.goto(origin + "/wellness")
            pet = page.locator('.avwrap[data-kind=turtle][data-interactive]')
            expect(pet.locator(".turtle-mature")).to_have_attribute("data-form", form)
            expect(page.locator(".stage-sub")).to_contain_text(form.title())
            art = pet.locator(".turtle-frames")
            cap = pet.locator('[data-anchor=head]:has([data-equipment=small_cap])')
            collar = pet.locator('[data-anchor=neck]:has([data-equipment=scarf])')
            play = pet.locator(".av-play-btn")
            # The turn lasts under a second, so on a slow runner it can end before its art has loaded.
            # The first press loads the art, and the first drawing sets the transform.
            play.press("ArrowLeft")
            expect(pet.locator(".turtle-mature")).to_have_attribute("transform", re.compile("translate"))
            play.press("ArrowLeft")
            expect(art).to_be_visible()
            expect(pet.locator(".turtle-mature")).to_have_attribute("transform", "translate(120 0) scale(-1 1)")
            # The eight-second hide-and-peek runs on the page's installed clock, which fell to
            # about half of real time on a slow CI runner. Advance that clock instead of
            # waiting on it, and stop the idle loop, which plays the same sequence at random.
            pet.evaluate("w => clearTimeout(w._avIdleT)")
            play.press("Enter")
            expect(art).to_be_visible()
            page.clock.run_for(3500)                  # the shell hides the cap from 3.2 s to 5.9 s
            expect(cap).to_have_css("opacity", "0")
            expect(collar).to_have_css("opacity", "0")
            page.clock.run_for(5000)                  # the sequence ends at 8 s; a walk waits at least 4 s more
            expect(art).to_be_hidden()
            expect(cap).to_have_css("opacity", "1")
            for fraction, side in ((.25, "left"), (.75, "right")):
                rect = pet.locator("svg[data-avatar-kind=turtle]").bounding_box()
                point = {"x": rect["x"] + fraction * rect["width"], "y": rect["y"] + rect["height"]*.6}
                touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
                expect(pet).to_have_attribute("data-reaction-side", side)
                expect(art).to_be_visible()
                page.wait_for_function("""() => {
                    const box=document.querySelector('.avwrap[data-interactive] .turtle-frames').viewBox.baseVal;
                    return (box.y/69)*12+box.x/120 >= 33;
                }""")
                # An idle plod can start right after the release and show the frames again, so watch for the release
                # hiding them rather than for them being hidden when the check happens to look (as in the bonsai test).
                art.first.evaluate("""a => { a._avSettled = false; new MutationObserver(() => {
                    if (a.style.display === 'none') a._avSettled = true; }).observe(a, {attributeFilter: ['style']}); }""")
                touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                page.wait_for_function("document.querySelector('.avwrap[data-interactive] .turtle-frames')._avSettled")
            page.get_by_role("button", name="Hide and peek").click()
            expect(art).to_be_visible()
            page.emulate_media(reduced_motion="reduce")
            expect(art).to_be_hidden()
            pet.locator(".av-play-btn").press("Enter")
            expect(art).to_be_hidden()
            with page.expect_response(lambda r: r.url.endswith("/avatar/care")) as response:
                pet.locator(".av-care-btn").click()
            assert response.value.ok
            button = pet.locator(".av-play-btn")
            button.scroll_into_view_if_needed()
            box = button.bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x + 24, y, steps=3)
            page.mouse.up()
            position_key = pet.get_attribute("data-drag-key") or "css-av-pos"
            position = page.evaluate("key => JSON.parse(localStorage.getItem(key))", position_key)
            assert position and position["x"] > 0
            page.reload()
            expect(pet).to_have_css("transform", f"matrix(1, 0, 0, 1, {position['x']}, {position['y']})")
            page.evaluate("key => localStorage.removeItem(key)", position_key)
            page.emulate_media(reduced_motion="no-preference")
        browser.close()


def test_turtle_keeps_form_across_growth_and_wardrobe_changes(viewer, app_mod):
    with closing(st.connect(app_mod.DB)) as conn:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, "turtle", "Pip")
        earn_weekly_breaks(conn, uid, 70)
        st.set_avatar_wardrobe(conn, uid, "turtle", "personal", ["scarf"], "jadestream")
        viewer.post("/me", data={"avatar_kind": "turtle", "avatar_name": "Pip",
                                "avatar_appearance_mode": "seasonal"})
        saved = st.get_user_profile(conn, uid)["avatar_wardrobe"]
        assert saved == {"mode": "seasonal", "items": [], "coat": "jadestream"}

        claim = conn.execute("SELECT id FROM wellness_claim WHERE user_id=? LIMIT 1", (uid,)).fetchone()[0]
        conn.execute("UPDATE wellness_claim SET status='cancelled' WHERE id=?", (claim,))
        conn.commit()
        assert st.wellness_stats(conn, uid)["stage"] == 6
        assert 'id="turtle-coat"' not in viewer.get("/me").text
        conn.execute("UPDATE wellness_claim SET status='completed' WHERE id=?", (claim,))
        conn.commit()
        assert st.wellness_stats(conn, uid)["stage_name"] == "Jadestream"
