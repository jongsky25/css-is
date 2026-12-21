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


@pytest.mark.parametrize("kind,default,alternate", [
    ("fish", "marigold", "moonveil"), ("dolphin", "suncrest", "duskwake"),
    ("turtle", "ambervault", "jadestream"),
    ("plant", "rose_posy", "meadow_arc"),
    ("bonsai", "ember_stair", "eastward_pine"),
    ("cactus", "apricot_spire", "carmine_cushion"),
])
def test_painted_threshold_and_locked_form(viewer, app_mod, kind, default, alternate):
    points = (399, 400, 699, 700, 701)
    assert [st.avatar_stage_at(kind, p) for p in points] == [5, 6, 6, 7, 7]
    assert st.avatar_stage_at(kind, 0, "admin") == 7
    with closing(st.connect(app_mod.DB)) as conn:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, kind, "Pip")
        earn_weekly_breaks(conn, uid, 69)
        assert f'id="{kind}-coat"' not in viewer.get("/me").text
        response = viewer.post("/me", data={"avatar_kind": kind, "avatar_name": "Pip",
                               "avatar_appearance_mode": "seasonal", f"{kind}_coat": alternate})
        assert f"{kind.title()} forms unlock at 700 wellness points." in response.text
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == default


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
@pytest.mark.parametrize("kind,forms", [
    ("fish", (("moonveil", "Moonveil"), ("marigold", "Marigold Fan"))),
    ("dolphin", (("duskwake", "Duskwake"), ("suncrest", "Suncrest"))),
])
def test_swimmer_owner_forms_and_motion(baseline_server, app_mod, kind, forms):
    origin, cookie, uid = baseline_server
    with closing(st.connect(app_mod.DB)) as conn:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, kind, "Pip")
        items = ["scarf", "small_cap"] if kind == "dolphin" else ["small_cap"]
        st.set_avatar_wardrobe(conn, uid, kind, "personal", items)
        earn_weekly_breaks(conn, uid, 70)
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"], stats["stage_name"]) == (700, 6, 7, forms[1][1])

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        touch = context.new_cdp_session(page)
        for form, label in forms:
            page.goto(origin + "/me#companion-customizer")
            picker = page.get_by_label(f"Fully grown {kind} form")
            assert picker.locator("option").all_text_contents() == [forms[1][1], forms[0][1]]
            picker.select_option(form)
            preview = page.locator(f"#companion-customizer-preview .{kind}-mature")
            expect(preview).to_have_attribute("data-form", form)
            expect(preview.locator(f".{kind}-lid")).to_have_count(0)
            expect(preview.locator('[data-anchor="head"] [data-equipment="small_cap"]')).to_have_count(1)
            if kind == "dolphin":
                expect(preview.locator('[data-anchor="neck"] [data-equipment="scarf"]')).to_have_count(1)
            page.get_by_role("button", name="Save companion").click()
            page.wait_for_url("**/?msg=*")
            expect(page.locator(f'.avwrap[data-interactive][data-kind={kind}] .{kind}-mature').first).to_have_attribute("data-form", form)
            page.goto(origin + "/wellness")
            pet = page.locator(f'.avwrap[data-interactive][data-kind={kind}]')
            expect(pet.locator(f".{kind}-mature")).to_have_attribute("data-form", form)
            expect(page.locator(".stage-sub")).to_contain_text(label)
            pet.locator(".av-play-btn").press("Enter")
            expect(pet.locator(f".{kind}-stroke")).to_be_visible()
            expect(pet.locator(f".{kind}-stroke")).to_be_hidden(timeout=5000)
            pet.evaluate("w => w.classList.add('av-do-blink')")
            expect(pet.locator(f".{kind}-lid")).to_be_visible()
            pet.evaluate("w => w.classList.remove('av-do-blink')")
            for fraction, side in ((.25, "left"), (.75, "right")):
                face = pet.locator(f".{kind}-rest").bounding_box()
                point = {"x": face["x"] + face["width"] * fraction, "y": face["y"] + face["height"] / 2}
                touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
                expect(pet).to_have_attribute("data-reaction-side", side)
                expect(pet).to_have_class(re.compile(r"\bav-petting\b"))
                touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                if kind == "dolphin":
                    heading = pet.locator(".dolphin-heading")
                    expect(heading).to_have_attribute("transform", "translate(120 0) scale(-1 1)" if side == "left" else "translate(0 0)")
                    expect(heading).not_to_have_attribute("data-turning", "")
                else:
                    turn = pet.locator(".fish-turn")
                    expect(turn).to_have_css("--fish-yaw", "-1" if side == "left" else "1")
                    expect(turn).to_have_css("scale", "-1 1" if side == "left" else "1")
                    expect(pet.locator(".fish-portrait")).to_have_css("opacity", "0")
            if kind == "fish":
                # Reverse partway through a keyboard turn. The old reflection
                # collapsed the fish at the middle of this transition.
                midpoint, before, after = pet.evaluate("""w => {
                    const body = w.querySelector('.fish-turn');
                    const press = key => w.querySelector('.av-play-btn').dispatchEvent(
                        new KeyboardEvent('keydown', {key, bubbles:true}));
                    const yaw = () => Number(getComputedStyle(body).getPropertyValue('--fish-yaw'));
                    press('ArrowLeft');
                    const turn = body.getAnimations().find(a => a.transitionProperty === '--fish-yaw');
                    turn.pause();
                    turn.currentTime = turn.effect.getTiming().duration / 2;
                    const seen = getComputedStyle(w.querySelector('.fish-portrait')).opacity === '1'
                      && Math.abs(body.getScreenCTM().a) > .1;
                    const start = yaw();
                    press('ArrowRight');
                    return [seen, start, yaw()];
                }""")
                assert midpoint and abs(before) < .01 and abs(before-after) < .01
                expect(turn).to_have_css("--fish-yaw", "1")
            pet.locator(".av-explore-btn").click()
            expect(page.locator(f".av-explore-pet .{kind}-mature")).to_have_attribute("data-form", form)
            expect(pet.locator(".av-water")).to_have_count(1)
            pet.locator(".av-explore-btn").click()
            expect(pet.locator(f".{kind}-mature")).to_be_visible()
            page.emulate_media(reduced_motion="reduce")
            pet.locator(".av-play-btn").press("Enter")
            expect(pet.locator(f".{kind}-stroke")).to_be_hidden()
            page.emulate_media(reduced_motion="no-preference")
            page.get_by_role("link", name=f"Choose your {kind}’s form").click()
            expect(picker).to_have_value(form)
            expect(page.locator(".gl-strip")).to_contain_text(label)
            expect(page.locator(f".gl-strip .{kind}-mature")).to_have_attribute("data-form", form)
            with closing(st.connect(app_mod.DB)) as conn:
                profile = st.get_user_profile(conn, uid)
                assert profile["avatar_name"] == "Pip"
                assert profile["avatar_wardrobe"]["items"] == items
                assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == label
                assert next(p for p in office_floor.floor(conn) if p["id"] == uid)["preferences"]["coat"] == form
        browser.close()
