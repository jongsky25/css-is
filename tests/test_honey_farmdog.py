from datetime import date, timedelta

import pytest
from playwright.sync_api import expect, sync_playwright

import companion_leaderboard
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section


def test_dog_thresholds():
    assert [st.avatar_stage_at("dog", p) for p in (399, 400, 699, 700, 701)] == [5, 6, 6, 7, 7]
    assert st.avatar_growth_ladder("dog", {"stage": 6})[-1] == dict(
        stage=7, points_at=700, name="Honey Farmdog", current=False, reached=False)


@pytest.mark.parametrize("baseline_server", ["viewer@test.local"], indirect=True)
def test_earned_farmdog(baseline_server, app_mod):
    origin, cookie, uid = baseline_server
    conn = st.connect(app_mod.DB)
    try:
        join_admin_section(conn, uid)
        st.set_user_avatar(conn, uid, "dog", "Honey")
        for week in range(70):
            day = (date(2021, 1, 4) + timedelta(weeks=week)).isoformat()
            conn.execute("INSERT INTO wellness_claim(user_id,week_start,break_date,start_time,hours,activity,status) "
                         "VALUES(?,?,?,'10:00',1,'exercise','completed')", (uid, day, day))
        conn.commit()
        stats = st.wellness_stats(conn, uid)
        assert (stats["points"], stats["level"], stats["stage"], stats["stage_name"], stats["next_at"]) == (
            700, 6, 7, "Honey Farmdog", None)
        row = companion_leaderboard.board(conn, {"id": uid}, period="all")["me"]
        assert (row["stage_name"], row["points"]) == ("Honey Farmdog", 700)
    finally:
        conn.close()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        context.add_cookies([cookie])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + "/wellness")
        dog = page.locator('.avwrap[data-kind="dog"][data-interactive]')
        button = dog.locator(".av-play-btn")
        button.press("Enter")
        expect(dog.locator(".farmdog-right")).to_be_visible()
        expect(dog.locator(".farmdog-face")).to_be_visible()
        touch = context.new_cdp_session(page)
        for fraction, side in ((.25, "right"), (.75, "left")):
            bounds = dog.locator(".farmdog-face").bounding_box()
            point = {"x": bounds["x"] + bounds["width"] * fraction, "y": bounds["y"] + bounds["height"] / 2}
            touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
            expect(dog).to_have_attribute("data-reaction-side", side)
            expect(dog.locator(".farmdog-head")).not_to_have_css("transform", "none")
            touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            expect(dog.locator(".farmdog-head")).to_have_css("transform", "none")
        page.emulate_media(reduced_motion="reduce")
        button.press("Enter")
        expect(dog.locator(".farmdog-right")).to_be_hidden()
        browser.close()
