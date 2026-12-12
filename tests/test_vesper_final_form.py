from datetime import date, timedelta

from io import BytesIO
from PIL import Image

from playwright.sync_api import expect, sync_playwright

import appearance_storage
import storage as st
from tests.avatar_integration_support import baseline_server


def test_bat_ladder():
    assert [st.avatar_stage_at("bat", p) for p in (399, 400, 699, 700, 701)] == [5, 6, 6, 7, 7]
    assert st.avatar_growth_ladder("bat", {"stage": 6})[-1]["name"] == "Vesper"
    assert st.avatar_stage_at("dog", 701) == 6


def test_vesper_existing_owner(baseline_server, app_mod):
    check_vesper_owner(baseline_server, app_mod, "chromium")


def assert_painted_coat(svg, coat):
    """Sample fur and membranes from the painted SVG, away from the costume."""
    pixels = Image.open(BytesIO(svg.screenshot())).convert("RGB")
    w, h = pixels.size
    for region in [(0.44, 0.65, 0.56, 0.78), (0.08, 0.40, 0.26, 0.66)]:
        x1, y1, x2, y2 = region
        sample = pixels.crop((int(x1*w), int(y1*h), int(x2*w), int(y2*h)))
        if coat == "copper":
            count = sum(r > g + 10 and g > b + 12 for r, g, b in sample.getdata())
        else:
            count = sum(b > g + 4 and r > g + 5 for r, g, b in sample.getdata())
        assert count > sample.width * sample.height * .08, (coat, region, count)
    return pixels


def check_vesper_owner(baseline_server, app_mod, engine, capture=None):
    origin, cookie, uid = baseline_server
    conn = st.connect(app_mod.DB)
    appearance_storage.mutate(conn, "admin@test.local", appearance_storage.load(conn)["revision"],
                              "publish", {"theme": "default", "outfit": "newyear_gala"})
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
        browser = getattr(pw, engine).launch()
        context = browser.new_context(is_mobile=True, has_touch=True, viewport={"width": 390, "height": 844})
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + "/me#companion")
        coat = page.locator("#bat-coat")
        expect(coat).to_have_value("plum")
        preview = page.locator("#companion-customizer-preview > svg")
        expect(preview.locator("[data-gala-bow=navy]")).to_be_visible()
        assert_painted_coat(preview, "plum")

        def check_preview(color):
            expect(preview.locator(".vesper")).to_have_attribute("data-coat", color)
            pixels = assert_painted_coat(preview, color)
            # Midnight Gala uses navy cloth with RGB (32, 51, 84).
            assert sum(abs(r - 32) + abs(g - 51) + abs(b - 84) < 12
                       for r, g, b in pixels.getdata()) > 12

        coat.select_option("copper")
        check_preview("copper")
        page.locator("#companion-customizer-cancel").click()
        check_preview("plum")
        coat.select_option("copper")
        check_preview("copper")
        if capture:
            page.locator("#companion-customizer").screenshot(path=capture)
        page.locator("#companion-customizer button[type=submit]").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/me#companion")
        expect(coat).to_have_value("copper")
        check_preview("copper")
        page.goto(origin + "/wellness")
        bat = page.locator('.avwrap[data-kind="bat"][data-interactive]')
        expect(bat.locator(".vesper")).to_have_attribute("data-coat", "copper")
        expect(bat.locator(".vesper-flight")).to_be_visible()
        live = bat.locator("svg[data-avatar-kind=bat]")
        expect(live.locator(".vesper-strip")).to_have_attribute("href", "/static/avatars/bat/copper/wingbeat.webp")
        # Sample the same power stroke regardless of browser frame timing.
        live.locator(".vesper-strip").evaluate("""strip => {
            const stroke = strip.getAnimations()[0];
            stroke.pause();
            stroke.currentTime = 450;
        }""")
        assert_painted_coat(live, "copper")
        button = bat.locator(".av-play-btn")
        button.press("Enter")
        expect(bat.locator(".vesper-listen")).to_be_visible()
        box = button.bounding_box()
        page.mouse.move(box["x"] + box["width"]/2, box["y"] + box["height"]/2)
        page.mouse.down()
        expect(bat.locator(".vesper-folded")).to_be_visible()
        expect(bat.locator(".vesper-lids")).to_be_visible()
        expect(bat.locator(".vesper-lids")).to_have_attribute("href", "/static/avatars/bat/copper/blink.webp")
        page.mouse.up()
        expect(bat.locator(".vesper-folded")).to_be_hidden()
        page.emulate_media(reduced_motion="reduce")
        expect(bat.locator(".vesper-flight")).to_be_hidden()
        expect(bat.locator(".vesper-spread")).to_be_visible()
        browser.close()
