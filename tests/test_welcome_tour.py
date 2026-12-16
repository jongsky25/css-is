"""The welcome tour: once per account on Home, by role, and replayable from "?"."""
import json
import re

import pytest
from playwright.sync_api import expect

import storage as st
import tours
from conftest import ROLE_USERS
from tests.test_document_guidance_browser import browser  # noqa: F401  (serve_as needs it)
from tests.test_tours_browser import serve_as  # noqa: F401


def _page_tour(html):
    return json.loads(re.search(r"window\.PAGE_TOUR=(\[.*?\]);", html).group(1))


def _reset(app_mod, role):
    conn = st.connect(app_mod.DB)
    user_id = st.get_admin_user(conn, ROLE_USERS[role])["id"]
    conn.execute("UPDATE admin_user SET welcome_tour_seen=NULL WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    return user_id


def test_home_shows_it_once_per_account_and_it_can_be_replayed(app_mod, viewer):
    _reset(app_mod, "viewer")
    home = viewer.get("/").text
    assert "window.TOUR_WELCOME=true" in home
    assert _page_tour(home)[0]["title"] == "Welcome to Office Connect"
    assert "window.TOUR_WELCOME" not in viewer.get("/calendar").text      # Home only
    assert viewer.post("/tour/welcome/seen").json() == {"ok": True}
    home = viewer.get("/").text
    assert "window.TOUR_WELCOME" not in home
    assert _page_tour(home) == tours.tour_for("home_page")                # Home's own tour is back
    assert 'href="/?welcome=1"' in home
    assert "window.TOUR_WELCOME=true" in viewer.get("/?welcome=1").text


def test_each_role_sees_its_own_steps(app_mod, viewer, admin):
    _reset(app_mod, "viewer")
    _reset(app_mod, "admin")
    staff = [s["title"] for s in _page_tour(viewer.get("/").text)]
    boss = [s["title"] for s in _page_tour(admin.get("/").text)]
    assert staff == ["Welcome to Office Connect", "Search or ask", "The menu", "What needs you",
                     "Help on every page"]
    assert {"Your approvals", "For chiefs", "Administrator"} <= set(boss)
    assert all("cap" not in s for s in _page_tour(admin.get("/").text))


@pytest.mark.tour_autostart
@pytest.mark.parametrize("width,menu", [(390, ".nav-toggle"), (1280, ".navgroups")])
def test_a_first_visit_walks_through_and_is_remembered(serve_as, app_mod, viewer, width, menu):
    user_id = _reset(app_mod, "viewer")
    page = serve_as(viewer, tours_off=False)
    page.set_viewport_size({"width": width, "height": 900})
    page.goto("/")
    card = page.locator(".tour-card")
    expect(card.locator(".tour-h")).to_have_text("Welcome to Office Connect")
    expect(card.locator(".tour-step")).to_have_text("1 of 5")      # every step has a place on screen
    card.locator(".tour-next").click()
    expect(card.locator(".tour-h")).to_have_text("Search or ask")
    card.locator(".tour-next").click()
    expect(card.locator(".tour-h")).to_have_text("The menu")
    spot = page.locator(".tour-spot").bounding_box()
    target = page.locator(".topnav " + menu).bounding_box()
    assert abs(spot["x"] + 6 - target["x"]) < 2, "the menu step points at the menu that is on screen"
    while card.locator(".tour-next").text_content() != "Done":
        card.locator(".tour-next").click()
    card.locator(".tour-next").click()
    expect(card).to_have_count(0)
    page.wait_for_function("() => true")
    conn = st.connect(app_mod.DB)
    expect_seen = lambda: conn.execute("SELECT welcome_tour_seen FROM admin_user WHERE id=?",  # noqa: E731
                                       (user_id,)).fetchone()[0]
    for _ in range(50):
        if expect_seen():
            break
        page.wait_for_timeout(100)
    assert expect_seen(), "finishing records it on the account"
    conn.close()
    page.reload()
    page.wait_for_timeout(900)                     # longer than the tour's start delay
    expect(page.locator(".tour-card")).to_have_count(0)
