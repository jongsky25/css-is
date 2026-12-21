"""Home's "What's new" tour: each announcement once per account, after the welcome tour."""
import json
import re

import pytest
from playwright.sync_api import expect

import storage as st
import tours
from conftest import ROLE_USERS
from tests.test_document_guidance_browser import browser  # noqa: F401  (serve_as needs it)
from tests.test_tours_browser import serve_as  # noqa: F401

NEW = {"id": "2099-01-01-test", "title": "Something new", "body": "Try it.", "url": "/calendar?tour=1"}


def _page_tour(html):
    return json.loads(re.search(r"window\.PAGE_TOUR=(\[.*?\]);", html).group(1))


def _account(app_mod, role, welcomed=True, seen=None):
    conn = st.connect(app_mod.DB)
    user_id = st.get_admin_user(conn, ROLE_USERS[role])["id"]
    conn.execute("UPDATE admin_user SET welcome_tour_seen=?, whats_new_seen=? WHERE id=?",
                 ("2026-12-01T00:00:00" if welcomed else None, seen, user_id))
    conn.commit()
    conn.close()
    return user_id


def _seen(app_mod, user_id):
    conn = st.connect(app_mod.DB)
    try:
        return st.whats_new_seen(conn, user_id)
    finally:
        conn.close()


def test_news_shows_once_after_the_welcome_tour(app_mod, viewer):
    user_id = _account(app_mod, "viewer")
    home = viewer.get("/").text
    assert 'window.TOUR_KIND="whats_new"' in home
    assert f'window.TOUR_MARK="{tours.WHATS_NEW[0]["id"]}"' in home
    steps = _page_tour(home)
    news_for_staff = [e for e in tours.WHATS_NEW if not e.get("cap")]     # chiefs' news is not theirs
    assert [s["title"] for s in steps] == [e["title"] for e in news_for_staff][:tours.WHATS_NEW_MAX]
    assert all("target" not in s and s["url"] for s in steps)          # centred cards with "Show me"
    assert viewer.post("/tour/whats-new/seen", data={"id": tours.WHATS_NEW[0]["id"]}).json() == {"ok": True}
    assert _seen(app_mod, user_id) == tours.WHATS_NEW[0]["id"]
    home = viewer.get("/").text
    assert "window.TOUR_KIND" not in home and _page_tour(home) == tours.tour_for("home_page")
    replay = viewer.get("/?whatsnew=1").text                            # "?" → What's new
    assert 'window.TOUR_KIND="whats_new"' in replay and 'href="/?whatsnew=1"' in replay


def test_only_newer_announcements_and_only_for_whom_they_concern(app_mod, viewer, admin, monkeypatch):
    for role in ("viewer", "admin"):
        _account(app_mod, role, seen=tours.WHATS_NEW[0]["id"])
    assert "window.TOUR_KIND" not in viewer.get("/").text
    monkeypatch.setattr(tours, "WHATS_NEW", [NEW | {"id": "2099-01-02-x"}, NEW | {"cap": "operate"}]
                        + tours.WHATS_NEW)
    assert [s["title"] for s in _page_tour(viewer.get("/").text)] == ["Something new"]
    assert [s["title"] for s in _page_tour(admin.get("/").text)] == ["Something new", "Something new"]


def test_the_welcome_tour_comes_first_and_covers_the_news(app_mod, viewer):
    user_id = _account(app_mod, "viewer", welcomed=False)
    assert 'window.TOUR_KIND="welcome"' in viewer.get("/").text
    viewer.post("/tour/welcome/seen")
    assert _seen(app_mod, user_id) == tours.WHATS_NEW[0]["id"]
    assert "window.TOUR_KIND" not in viewer.get("/").text


def test_an_unknown_announcement_is_refused(app_mod, viewer):
    user_id = _account(app_mod, "viewer")
    assert viewer.post("/tour/whats-new/seen", data={"id": "nope"}).status_code == 400
    assert _seen(app_mod, user_id) is None


@pytest.mark.tour_autostart
def test_show_me_records_it_and_opens_that_tour(app_mod, viewer, serve_as, monkeypatch):
    # Fixed news, so the test does not depend on what is announced today.
    monkeypatch.setattr(tours, "WHATS_NEW", [NEW | {"id": "2099-01-03-a", "url": "/help"},
                                             NEW | {"id": "2099-01-02-b", "url": "/supplies?tour=1&step=2"}])
    user_id = _account(app_mod, "viewer")
    page = serve_as(viewer, tours_off=False)
    page.set_viewport_size({"width": 390, "height": 800})
    page.goto("/")
    card = page.locator(".tour-card")
    expect(card.locator(".tour-h")).to_have_text(tours.WHATS_NEW[0]["title"])
    box = card.bounding_box()
    assert abs(box["x"] + box["width"] / 2 - 195) < 3, "a card with no target sits in the middle"
    card.locator(".tour-next").click()
    show = card.locator(".tour-show")
    expect(show).to_have_attribute("href", tours.WHATS_NEW[1]["url"])
    show.click()
    page.wait_for_url("**" + tours.WHATS_NEW[1]["url"])
    expect(page.locator(".tour-card")).to_be_visible()                 # that page's tour opens
    for _ in range(50):
        if _seen(app_mod, user_id):
            break
        page.wait_for_timeout(100)
    assert _seen(app_mod, user_id) == tours.WHATS_NEW[0]["id"]
