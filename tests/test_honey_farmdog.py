from datetime import date, timedelta

import pytest
from playwright.sync_api import expect, sync_playwright

import office_floor
import companion_leaderboard
import storage as st
from tests.avatar_integration_support import baseline_server
from tests.conftest import join_admin_section


def earn_weekly_breaks(conn, uid, weeks):
    for week in range(weeks):
        day = (date(2021, 1, 4) + timedelta(weeks=week)).isoformat()
        conn.execute("INSERT INTO wellness_claim(user_id,week_start,break_date,start_time,hours,activity,status) "
                     "VALUES(?,?,?,'10:00',1,'exercise','completed')", (uid, day, day))
    conn.commit()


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
        earn_weekly_breaks(conn, uid, 70)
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
        page.goto(origin + "/me#companion-customizer")
        form = page.get_by_label("Fully grown dog form")
        expect(form).to_have_value("farmdog")
        assert form.locator("option").all_text_contents() == ["Honey Farmdog", "Golden Spaniel"]
        form.select_option("spaniel")
        art = page.locator("#companion-customizer-preview .farmdog")
        expect(art).to_have_attribute("data-form", "spaniel")
        expect(art.locator(".farmdog-face")).to_have_attribute("href", "/static/avatars/dog/spaniel/head.webp")
        page.get_by_role("button", name="Save companion").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/wellness")
        expect(dog.locator(".farmdog")).to_have_attribute("data-form", "spaniel")
        expect(page.locator(".stage-sub")).to_contain_text("Golden Spaniel")
        page.get_by_role("link", name="Choose your dog’s form").click()
        expect(form).to_have_value("spaniel")
        expect(page.locator(".gl-strip")).to_contain_text("Golden Spaniel")
        conn = st.connect(app_mod.DB)
        try:
            assert companion_leaderboard.board(conn, {"id": uid})["me"]["stage_name"] == "Golden Spaniel"
            mate = next(m for m in office_floor.floor(conn) if m["id"] == uid)
            assert mate["preferences"]["coat"] == "spaniel"
        finally:
            conn.close()
        form.select_option("farmdog")
        expect(art).to_have_attribute("data-form", "farmdog")
        page.get_by_role("button", name="Save companion").click()
        page.wait_for_url("**/?msg=*")
        page.goto(origin + "/wellness")
        expect(dog.locator(".farmdog")).to_have_attribute("data-form", "farmdog")
        browser.close()


def test_dog_forms_unlock_after_stage_six(viewer, app_mod):
    conn = st.connect(app_mod.DB)
    try:
        uid = st.get_admin_user(conn, "viewer@test.local")["id"]
        st.set_user_avatar(conn, uid, "dog", "Honey")
        earn_weekly_breaks(conn, uid, 69)
        assert st.wellness_stats(conn, uid)["stage"] == 6
        assert 'id="dog-coat"' not in viewer.get("/me").text
        response = viewer.post("/me", data={"avatar_kind": "dog", "avatar_name": "Honey",
                                            "avatar_appearance_mode": "seasonal", "dog_coat": "spaniel"})
        assert "Dog forms unlock at 700 wellness points." in response.text
        assert st.get_user_profile(conn, uid)["avatar_wardrobe"]["coat"] == "farmdog"
    finally:
        conn.close()
