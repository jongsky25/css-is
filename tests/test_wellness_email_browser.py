"""The signed email page works on a narrow screen and without client scripts."""
import auth
import storage as st
from tests.test_appearance_browser import seasonal_browser, page_for
from tests.test_notifications import sent
from tests.test_wellness import wellness_org


def test_keyboard_and_optional_message(seasonal_browser, client, wellness_org, future_weekday, sent):
    conn = wellness_org["conn"]
    cid = st.create_wellness_claim(conn, wellness_org["emp"], future_weekday, "13:15", "exercise",
                                   note="A" * 160)
    token = auth.make_wellness_decide_token(cid, wellness_org["chief"])
    context, page = page_for(seasonal_browser, client, viewport={"width": 320, "height": 690})
    context.add_init_script("localStorage.theme='contrast';localStorage.textscale='lg'")
    try:
        page.goto(f"http://testserver/wellness/decide/{cid}?token={token}&action=approve")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.get_by_role("button", name="Confirm approval").is_visible()
        page.get_by_role("radio", name="Approve").press("ArrowRight")
        assert page.get_by_role("radio", name="Deny").is_checked()
        note = page.get_by_label("Message to W-Test Employee")
        note.fill("Please reschedule.")
        note.press("Enter")
        note.press_sequentially("Team briefing.")
        assert st.get_wellness_claim(conn, cid)["status"] == "pending" and not sent
        page.get_by_role("button", name="Confirm denial").press("Enter")
        page.get_by_role("heading", name="Break denied").wait_for()
        assert not page.get_by_role("radio").count()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        claim = st.get_wellness_claim(conn, cid)
        assert claim["decide_note"].splitlines() == ["Please reschedule.", "Team briefing."]
        assert len(sent) == 1 and claim["status"] == "denied"
    finally:
        context.close()


def test_switch_to_approval_without_scripts(seasonal_browser, client, wellness_org, future_weekday, sent):
    conn = wellness_org["conn"]
    cid = st.create_wellness_claim(conn, wellness_org["emp"], future_weekday, "23:30", "hobby")
    token = auth.make_wellness_decide_token(cid, wellness_org["chief"])
    context, page = page_for(seasonal_browser, client, java_script_enabled=False)
    try:
        page.goto(f"http://testserver/wellness/decide/{cid}?token={token}&action=deny")
        assert page.get_by_role("button", name="Confirm denial").is_visible()
        assert "11:30 PM – 12:30 AM (+1 day)" in page.locator("main").inner_text()
        page.get_by_role("radio", name="Approve").check()
        page.get_by_role("button", name="Confirm approval").click()
        page.get_by_role("heading", name="Break approved").wait_for()
        assert st.get_wellness_claim(conn, cid)["decide_note"] is None
        assert len(sent) == 1
    finally:
        context.close()
