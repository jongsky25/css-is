from datetime import date, timedelta

from PIL import Image

from playwright.sync_api import expect, sync_playwright

import storage as st
from tests.avatar_integration_support import baseline_server


def test_bat_ladder():
    assert [st.avatar_stage_at("bat", p) for p in (399, 400, 699, 700, 701)] == [5, 6, 6, 7, 7]
    assert st.avatar_growth_ladder("bat", {"stage": 6})[-1]["name"] == "Vesper"
    assert st.avatar_stage_at("sunflower", 701) == 6


def test_vesper_existing_owner(baseline_server, app_mod, tmp_path):
    origin, cookie, uid = baseline_server
    conn = st.connect(app_mod.DB)
    st.set_user_avatar(conn, uid, "bat", "Plum")
    for week in range(70):
        day = (date(2021, 1, 4) + timedelta(weeks=week)).isoformat()
        conn.execute("INSERT INTO wellness_claim(user_id,week_start,break_date,start_time,hours,activity,status) "
                     "VALUES(?,?,?,'10:00',1,'exercise','completed')", (uid, day, day))
    conn.commit()
    stats = st.wellness_stats(conn, uid)
    conn.close()
    assert (stats["level"], stats["stage"], stats["stage_name"]) == (6, 7, "Vesper")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844})
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + "/me#companion")
        coat = page.locator("#bat-coat")
        expect(coat).to_have_value("plum")
        preview = page.locator("#companion-customizer-preview")
        coat.select_option("copper")
        expect(page.locator("#companion-customizer-preview .vesper")).to_have_attribute("data-coat", "copper")
        # Check the painted coat as well as the selected preference.
        capture = tmp_path / "copper-preview.png"
        preview.screenshot(path=capture)
        with Image.open(capture) as image:
            pixels = image.convert("RGB")
            copper = sum(r > g + 25 and g > b + 12 for r, g, b in pixels.get_flattened_data())
            assert copper > pixels.width * pixels.height * 0.1
        page.locator("#companion-customizer button[type=submit]").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/wellness")
        bat = page.locator('.avwrap[data-kind="bat"][data-interactive]')
        expect(bat.locator(".vesper")).to_have_attribute("data-coat", "copper")
        expect(bat.locator(".vesper-flight")).to_be_visible()
        button = bat.locator(".av-play-btn")
        # Tap both wings in the phone layout and capture the banked poses.
        # Compare the same instant of the wingbeat in both directions.
        paused_wings = page.add_style_tag(content=".vesper-strip { animation-delay:-.13s; animation-play-state:paused; }")
        for side, fraction, roll in (("left", .25, "-14deg"), ("right", .75, "14deg")):
            width = button.bounding_box()["width"]
            button.click(position={"x": width * fraction, "y": width / 2}, force=True)
            expect(bat).to_have_attribute("data-reaction-side", side)
            expect(bat.locator(".avstage")).to_have_css("rotate", roll, timeout=1500)
            frame = -4 if side == "left" else 4
            expect(bat.locator(".vesper-views")).to_have_css("--vesper-frame", str(frame))
            expect(bat.locator(".vesper-flight-heading")).to_have_css("--vesper-frame", str(frame))
            page.screenshot(clip=bat.locator(".av-tiltstage").bounding_box(),
                            path=tmp_path / f"bank-{side}.png")
        paused_wings.evaluate("style => style.remove()")
        button.press("Enter")
        expect(bat.locator(".vesper-listen")).to_be_visible()
        box = button.bounding_box()
        page.mouse.move(box["x"] + box["width"]/2, box["y"] + box["height"]/2)
        page.mouse.down()
        expect(bat.locator(".vesper-folded")).to_be_visible()
        page.mouse.up()
        expect(bat.locator(".vesper-folded")).to_be_hidden()
        page.emulate_media(reduced_motion="reduce")
        expect(bat.locator(".vesper-flight")).to_be_hidden()
        expect(bat.locator(".vesper-spread")).to_be_visible()
        expect(bat.locator(".vesper-views")).to_have_css("--vesper-frame", "0")
        page.emulate_media(reduced_motion="no-preference")
        page.goto(origin + "/?view=me")
        bat.scroll_into_view_if_needed()
        stage = page.locator(".av-play").first.bounding_box()
        for side, x in (("left", stage["x"] + 1), ("right", stage["x"] + stage["width"] - 1)):
            box = bat.bounding_box()
            page.mouse.move(x, box["y"] + box["height"] * .6)
            expect(bat).to_have_attribute("data-bat-bank", side)
            expect(bat.locator(".avmove")).to_have_css("transform", "none")
        browser.close()
