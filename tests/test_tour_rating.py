""" "Was this tour helpful?": a count per tour, and a "no" with a note reaches Spot Feedback."""
import pytest
from playwright.sync_api import expect

import storage as st
from conftest import ROLE_USERS
from tests.test_document_guidance_browser import browser  # noqa: F401  (serve_as needs it)
from tests.test_tours_browser import serve_as  # noqa: F401


def _feedback(app_mod):
    conn = st.connect(app_mod.DB)
    try:
        return [r[0] for r in conn.execute("SELECT message FROM spot_feedback ORDER BY id")]
    finally:
        conn.close()


def test_answers_are_counted_once_per_person_and_shown_to_the_feedback_team(app_mod, viewer, admin):
    assert viewer.post("/tour/rating", data={"key": "rooms", "helpful": "1"}).json() == {"ok": True}
    assert viewer.post("/tour/rating", data={"key": "rooms", "helpful": "0"}).json() == {"ok": True}  # changed mind
    admin.post("/tour/rating", data={"key": "rooms", "helpful": "1"})
    conn = st.connect(app_mod.DB)
    assert st.tour_ratings(conn)["rooms"] == {"yes": 1, "no": 1}
    conn.close()
    assert "Helpful: 1 · Not helpful: 1" in admin.get("/help").text
    assert "Not helpful:" not in viewer.get("/help").text               # counts are for the feedback team
    assert viewer.post("/tour/rating", data={"key": "nope", "helpful": "1"}).status_code == 400


def test_a_no_with_a_note_goes_to_spot_feedback(app_mod, viewer):
    before = _feedback(app_mod)
    viewer.post("/tour/rating", data={"key": "supplies", "helpful": "0"})              # no note: count only
    assert _feedback(app_mod) == before
    viewer.post("/tour/rating", data={"key": "supplies", "helpful": "0", "note": "Which form?",
                                      "page_url": "/supplies"})
    assert _feedback(app_mod)[len(before):] == ["The Supplies tour was not helpful: Which form?"]


@pytest.mark.parametrize("width", [390, 1280])
def test_the_last_step_asks_and_a_no_can_say_why(serve_as, app_mod, viewer, width):
    conn = st.connect(app_mod.DB)
    user_id = st.get_admin_user(conn, ROLE_USERS["viewer"])["id"]
    conn.close()
    page = serve_as(viewer)
    page.set_viewport_size({"width": width, "height": 900})
    page.goto("/rooms?tour=1")
    card = page.locator(".tour-card")
    expect(card.locator(".tour-rate")).to_be_hidden()                    # not before the end
    while card.locator(".tour-next").text_content() != "Done":
        card.locator(".tour-next").click()
    expect(card.locator(".tour-rate")).to_be_visible()
    card.locator(".tour-no").click()
    expect(page.locator("#tour-why-text")).to_be_focused()
    page.locator("#tour-why-text").fill("The grid confused me")
    card.locator(".tour-send").click()
    expect(card.locator(".tour-thanks")).to_have_text("Thank you. The team will read this.")
    for _ in range(50):
        if "The Conference room tour was not helpful: The grid confused me" in _feedback(app_mod):
            break
        page.wait_for_timeout(100)
    assert "The Conference room tour was not helpful: The grid confused me" in _feedback(app_mod)
    conn = st.connect(app_mod.DB)
    assert conn.execute("SELECT helpful FROM tour_rating WHERE user_id=? AND page_key='rooms'",
                        (user_id,)).fetchone()[0] == 0
    conn.close()
