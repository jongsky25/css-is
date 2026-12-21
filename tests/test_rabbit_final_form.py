"""The seventh rabbit stage is derived from points and uses the owner's coat."""
import re
from datetime import date, timedelta
from pathlib import Path

from PIL import Image

import storage as st
from playwright.sync_api import expect, sync_playwright
from tests.avatar_integration_support import baseline_server


def test_painted_heads_stay_inside_every_turn_cell():
    art = Path(__file__).resolve().parents[1] / "static/avatars/rabbit"
    for coat in ("cream", "chestnut"):
        with Image.open(art / f"{coat}-turn-head.webp") as atlas:
            assert atlas.size == (25 * 192, 130)
            for index in range(25):
                cell = atlas.crop((index * 192, 0, (index + 1) * 192, 130))
                # Stray paint from an adjacent pose shows up as a sharp vertical line.
                visible = cell.getchannel("A").point(lambda alpha: 255 if alpha > 32 else 0)
                left, top, right, bottom = visible.getbbox()
                assert 0 < left < right < cell.width
                assert 0 < top < bottom < cell.height


def test_rabbit_thresholds():
    assert [st.avatar_stage_at("rabbit", p) for p in (399, 400, 699, 700, 701)] == [5, 6, 6, 7, 7]
    ladder = st.avatar_growth_ladder("rabbit", {"stage": 6})
    assert ladder[-1] == dict(stage=7, points_at=700, name="Fully grown", current=False, reached=False)


def test_rabbit_owner_and_interactions(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    conn = st.connect(app_mod.DB)
    st.set_user_avatar(conn, uid, "rabbit", "Clover")
    # One short break per historic week gives exactly ten points, with no streak.
    for week in range(70):
        day = (date(2021, 1, 4) + timedelta(weeks=week)).isoformat()
        conn.execute("INSERT INTO wellness_claim(user_id,week_start,break_date,start_time,hours,activity,status) "
                     "VALUES(?,?,?,'10:00',1,'exercise','completed')", (uid, day, day))
    conn.commit()
    stats = st.wellness_stats(conn, uid)
    assert (stats["points"], stats["level"], stats["stage"], stats["next_at"]) == (700, 6, 7, None)
    conn.close()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844})
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        # Pointer-follow requires an awake rabbit, even on overnight CI runs.
        page.clock.install(time="2026-12-07T12:00:00")
        page.goto(origin + "/me#companion")
        ladder = page.locator(".gl-strip")
        flourishing = ladder.locator('svg[data-avatar-stage="6"]').bounding_box()
        fully_grown = ladder.locator('svg[data-avatar-stage="7"]').bounding_box()
        assert fully_grown["height"] >= flourishing["height"] * 1.35
        assert ladder.locator('image[href*="-turn-"]').count() == 0
        page.locator("#rabbit-coat").select_option("chestnut")
        expect(page.locator("#companion-customizer-preview [data-coat=chestnut]")).to_have_count(1)
        page.locator("#companion-customizer button[type=submit]").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/wellness")
        rabbit = page.locator('.avwrap[data-stage="7"][data-interactive]')
        expect(rabbit.locator("[data-coat=chestnut]")).to_have_count(1)
        # The play button handles keyboard, touch-generated clicks and mouse clicks.
        button = rabbit.locator(".av-play-btn")
        stage = rabbit.locator(".av-tiltstage")
        stage.scroll_into_view_if_needed()
        box = rabbit.bounding_box()
        frames = rabbit.locator(".rabbit-views")
        for x, expected in ((.275, "-6"), (.725, "6"), (.96, "12")):
            page.mouse.move(box["x"] + x * box["width"], box["y"] + .5 * box["height"])
            expect(frames).to_have_css("--rabbit-frame", expected)
        expect(frames).to_have_css("--rabbit-frame", "0", timeout=3500)
        button.focus()
        button.press("Enter")
        expect(frames).to_have_css("--rabbit-frame", "8")
        # Hold the left side while the head still faces right. The side is judged
        # from the visible view, not the strip of views that slides as it turns.
        box = button.bounding_box()
        page.mouse.move(box["x"] + box["width"] * .35, box["y"] + box["height"] * .55)
        page.mouse.down()
        expect(rabbit).to_have_attribute("data-reaction-side", "left")
        expect(frames).to_have_css("--rabbit-frame", "-12")
        page.mouse.up()
        # The release is not a tap until a zero-delay timer clears the flag.
        page.wait_for_function("w => !w._avPetted", arg=rabbit.element_handle())
        expect(rabbit).not_to_have_class(re.compile("av-rabbit-listen"))
        button.press("Enter")
        expect(rabbit).to_have_class(re.compile("av-rabbit-listen"))
        button.press("Enter")
        expect(rabbit).to_have_class(re.compile("av-rabbit-binky"))
        box = button.bounding_box()
        page.mouse.move(box["x"] + box["width"] * .35, box["y"] + box["height"] * .55)
        page.mouse.down()
        expect(rabbit).to_have_class(re.compile("av-petting"))
        expect(frames).to_have_css("--rabbit-frame", "-12")
        page.mouse.up()
        expect(rabbit).not_to_have_class(re.compile("av-petting"))
        # A rabbit that had wandered left still turns to the hand on its left: the side is judged from where the
        # art comes to rest, not from where it is mid-way back (this failed CI at random when a roam had just ended).
        page.wait_for_timeout(600)
        page.evaluate("""()=>{const w=document.querySelector('.avwrap[data-stage="7"][data-interactive]');
            const m=w.querySelector('.avmove');m.style.transition='none';m.style.transform='translate(-40px,0)';
            w._avGX=-40;m.getBoundingClientRect();}""")
        page.mouse.down()
        expect(rabbit).to_have_class(re.compile("av-petting"))
        expect(frames).to_have_css("--rabbit-frame", "-12")
        page.mouse.up()
        expect(rabbit).not_to_have_class(re.compile("av-petting"))
        page.emulate_media(reduced_motion="reduce")
        button.press("Enter")
        expect(rabbit).not_to_have_class(re.compile("av-rabbit-(listen|binky)"))
        browser.close()


def test_super_admin_can_preview_mature_species_without_points(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    conn = st.connect(app_mod.DB)
    try:
        st.set_user_avatar(conn, uid, "cat", "Clover")
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"]) == (0, 1, 7)
        assert st.avatar_stage_at("rabbit", 0, "system_admin") == 1
    finally:
        conn.close()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844})
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + "/me#companion")
        preview = page.locator("#companion-customizer-preview")
        expect(preview.locator('[data-avatar-kind="cat"][data-avatar-stage="7"]')).to_have_count(1)
        page.locator('label.avcard').filter(has=page.locator('input[value="bat"]')).click()
        expect(preview.locator('[data-avatar-kind="bat"][data-avatar-stage="7"]')).to_have_count(1)
        page.locator('label.avcard').filter(has=page.locator('input[value="rabbit"]')).click()
        page.locator("#rabbit-coat").select_option("chestnut")
        expect(preview.locator('[data-avatar-stage="7"] [data-coat="chestnut"]')).to_have_count(1)
        page.locator("#companion-customizer button[type=submit]").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/wellness")
        expect(page.locator('.avwrap[data-stage="7"] [data-coat="chestnut"]')).to_have_count(1)
        browser.close()


def test_chasing_rabbit_turns_through_front_without_collapsing(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    conn = st.connect(app_mod.DB)
    try:
        st.set_user_avatar(conn, uid, "rabbit", "Clover")
    finally:
        conn.close()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + "/?view=me")
        rabbit = page.locator(".avwrap[data-chase]").first
        rabbit.scroll_into_view_if_needed()
        rabbit.locator(".av-play-btn").press("Enter")
        expect(rabbit).not_to_have_class(re.compile("av-rabbit-listen"))
        play = page.locator(".av-play").first.bounding_box()
        box = rabbit.bounding_box()
        y = box["y"] + box["height"] * .5
        for side, x, frame in [("left", play["x"] + 2, "-12"),
                               ("right", play["x"] + play["width"] - 2, "12")]:
            page.mouse.move(x, y)
            expect(rabbit).to_have_attribute("data-rabbit-facing", side)
            expect(rabbit.locator(".rabbit-views")).to_have_css("--rabbit-frame", frame)
            # Translation is independent of heading, even during a reversal.
            assert rabbit.locator(".avmove").evaluate(
                "el => new DOMMatrix(getComputedStyle(el).transform === 'none' ? undefined : getComputedStyle(el).transform).a === 1"
            )
        page.emulate_media(reduced_motion="reduce")
        expect(rabbit.locator(".rabbit-views")).to_have_css("--rabbit-frame", "0")
        browser.close()
