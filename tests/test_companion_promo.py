"""Year-end companion promotion: every companion at its top stage until January 1, 2027, with a notice each
account sees until it closes it (storage.COMPANION_PROMO_END)."""
from __future__ import annotations

import os
from datetime import date

import pytest

import storage as st
from tests.conftest import _auth_client
from tests.test_document_registration_browser import browser  # noqa: F401  (fixture)

END = date(2027, 1, 1)


@pytest.fixture
def promo(monkeypatch):
    monkeypatch.setattr(st, "COMPANION_PROMO_END", END)


def test_every_companion_is_at_its_top_stage_until_the_end_date(promo):
    for kind in ("rabbit", "owl", "cactus"):
        top = len(st.avatar_thresholds(kind))
        assert st.avatar_stage_at(kind, 0, "viewer", today=date(2026, 12, 31)) == top
        assert st.avatar_stage_at(kind, 0, "viewer", today=END) == 1      # back to what the points earned
        assert st.avatar_stage_at(kind, 80, "viewer", today=END) == 3


def test_points_are_unchanged_and_mature_forms_can_be_chosen(app_mod, promo):
    conn = st.connect(app_mod.DB)
    try:
        uid = conn.execute("SELECT id FROM admin_user WHERE role <> 'admin' ORDER BY id LIMIT 1").fetchone()[0]
        stats = st.wellness_stats(conn, uid, "owl")
        assert stats["stage"] == len(st.avatar_thresholds("owl")) and stats["points"] == 0
    finally:
        conn.close()


def test_the_notice_shows_until_closed_and_only_while_the_promotion_runs(app_mod, promo):
    c = _auth_client(app_mod, "viewer")
    try:
        assert "Your companion is fully grown, for a limited time" in c.get("/me").text
        assert "January 1, 2027" in c.get("/me").text
        assert c.post("/companion-promo/seen").json() == {"ok": True}
        assert "companion-promo" not in c.get("/me").text
    finally:
        c.close()


def test_no_notice_after_the_promotion(app_mod):
    c = _auth_client(app_mod, "viewer")
    try:
        assert "companion-promo" not in c.get("/me").text
    finally:
        c.close()


def test_phone_notice_closes_for_good(app_mod, promo, browser):
    from tests.test_advisory_draft_browser import serve_page
    c = _auth_client(app_mod, "viewer")
    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    serve_page(page, c)
    try:
        page.goto("http://office.test/me")
        notice = page.locator("#companion-promo")
        assert notice.is_visible() and "temporary" in notice.inner_text()
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        if os.environ.get("PROMO_SHOT"):
            notice.screenshot(path=os.environ["PROMO_SHOT"])
        with page.expect_response("**/companion-promo/seen"):
            notice.get_by_role("button", name="Got it").click()
        assert notice.is_hidden()
        page.reload()
        assert page.locator("#companion-promo").count() == 0
    finally:
        context.close()
        c.close()
