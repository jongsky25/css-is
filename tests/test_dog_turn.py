import pytest
from playwright.sync_api import expect, sync_playwright

import storage as st
from tests.avatar_integration_support import baseline_server


@pytest.mark.parametrize("coat", ["farmdog", "spaniel"])
def test_turn_passes_through_full_width_chest(baseline_server, app_mod, coat):
    origin, cookie, uid = baseline_server
    conn = st.connect(app_mod.DB)
    try:
        st.set_user_avatar(conn, uid, "dog", "Scout")
        st.set_avatar_wardrobe(conn, uid, "dog", "none", [], coat)
    finally:
        conn.close()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        # The bearing transition runs while the companion is awake.
        page.clock.install(time="2026-12-07T12:00:00")
        page.context.add_cookies([cookie])
        page.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page.goto(origin + "/wellness")
        dog = page.locator('.avwrap[data-interactive][data-kind="dog"]')
        face = dog.locator(".farmdog-face")
        button = dog.locator(".av-play-btn")
        button.focus()
        width = dog.locator(".farmdog-body").bounding_box()["width"]
        button.press("ArrowLeft")
        # Sample the actual directional transition at its chest-on midpoint.
        dog.locator(".dog-bearing").evaluate("""rig => {
          const turn = rig.getAnimations().find(a => a.transitionProperty === '--dog-bearing');
          turn.pause();
          turn.currentTime = turn.effect.getTiming().duration / 2;
        }""")
        chest = dog.locator(".dog-brisket")
        views = dog.locator(".dog-views")
        expect(chest).to_have_css("opacity", "1")
        expect(views).to_have_css("--dog-frame", "8")
        assert chest.bounding_box()["width"] > width * .55
        # The inside forepaw holds its ground as the hips pass the centreline.
        contact = dog.locator(".dog-step.fore-near image").evaluate("""leg => {
          const rig = leg.closest('.dog-bearing');
          const turn = rig.getAnimations().find(a => a.transitionProperty === '--dog-bearing');
          const box = leg.getBBox();
          const toe = new DOMPoint(box.x + box.width / 2, box.y + box.height);
          return [.495, .505].map(t => {
            turn.currentTime = turn.effect.getTiming().duration * t;
            const p = toe.matrixTransform(leg.getScreenCTM());
            return [p.x, p.y];
          });
        }""")
        for a, b in zip(*contact):
            assert abs(a - b) < 1
        dog.locator(".dog-bearing").evaluate("el => el.getAnimations().forEach(a => a.finish())")
        expect(chest).to_have_css("opacity", "0")
        box = face.bounding_box()
        page.mouse.move(box["x"] + box["width"] * 1.25, box["y"] + box["height"] / 2)
        expect(views).to_have_css("--dog-frame", "0")
        page.emulate_media(reduced_motion="reduce")
        expect(dog.locator(".dog-portrait")).to_be_hidden()
        browser.close()
