"""Synthetic records through live and full search, including revoked access."""
import pytest
from playwright.sync_api import expect

import rooms
import search_sources
import storage as st
import supplies
import tzutil as tz
import work
from conftest import in_the_directory
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_documents import registry, register
from tests.test_document_registry_pagination import seed_many
from tests.test_documents_intake import seed as seed_inbox
from tests.test_meals import conn, submit as submit_meal
from tests.test_search_typo_browser import context_for
from tests.test_supplies import supplies_db, key
from tests.test_supplies_requests import request_db, draft, submit
from tests.test_telegram_work import seed as seed_work
from tests.test_travel_reminders import filing
from tests.test_work import workspace, document
from tests.test_wellness import wellness_org, _client_for_id, _monday_this_week
from tests.test_work_channels_browser import live_app


def search(c, user, query, category, scope="all"):
    ctx = {"category": category, "today": tz.today_local()}
    items = search_sources.run_sources(c, user, query.lower().split(), ctx, scope)
    assert not ctx.get("partial")
    return items


@pytest.mark.usefixtures("plain_user_four")
def test_inbox_and_current_document_actions(registry):
    c, u, unit, _ = registry
    seed_inbox(registry, 2)
    doc = register(c, u[0], unit, subject="Estuary report")
    rows = search(c, u[1], "scan 0.pdf", "documents")
    assert [r["url"] for r in rows] == ["/documents/intake/1"]
    assert not search(c, u[0], "scan 0.pdf", "documents")
    assert not search(c, u[1], "checksum0", "documents")
    secret = register(c, u[0], unit, "OUT", subject="Private report")
    c.execute("UPDATE document SET visibility='restricted' WHERE id=?", (secret["id"],))
    c.execute("UPDATE document_intake SET document_id=? WHERE id=1", (secret["id"],))
    c.execute("UPDATE document_intake SET email_primary=0 WHERE id=2")
    c.commit()
    assert not search(c, u[1], "scan", "documents")
    c.execute("UPDATE document_intake SET document_id=NULL WHERE id=1")
    c.commit()
    hits = search(c, u[1], doc["number"], "documents")
    assert hits[0]["reference"] == doc["number"]
    assert hits[0]["url"] == f"/documents/{doc['id']}"
    assert any(r["section"] == "For me" for r in hits)
    assert not search(c, u[4], "Estuary", "documents")
    c.execute("DELETE FROM document_role_grant WHERE user_id=?", (u[1]["id"],))
    c.commit()
    assert not search(c, u[1], "scan 0.pdf", "documents")
    st.set_setting(c, "documents.enabled", "0")
    assert not search(c, u[0], "Estuary", "documents")


def test_document_steps_narrow_before_loading_workflows(registry, monkeypatch):
    import documents_actions
    c, u, unit, _ = registry
    seed_many(c, u[0], unit, 65, verified=False)
    original = documents_actions._cards
    seen = []

    def tracked(conn, scope, documents, *args, **kwargs):
        seen.extend(d["id"] for d in documents)
        return original(conn, scope, documents, *args, **kwargs)

    monkeypatch.setattr(documents_actions, "_cards", tracked)
    rows = search(c, u[1], "Page record 0001", "documents")
    assert seen == [1] and any(row["section"] == "For me" for row in rows)
    assert not search(c, u[1], "MissingKeyword", "documents")
    assert seen == [1]


def test_document_review_tracks_current_reviewer(registry):
    c, u, unit, _ = registry
    doc = register(c, u[0], unit, "OUT", subject="Coastal policy")
    c.execute("UPDATE document SET status='in_review',reviewer_id=? WHERE id=?", (u[1]["id"], doc["id"]))
    c.commit()
    row, = search(c, u[1], "Coastal", "approvals")
    assert row["url"] == f"/documents/{doc['id']}"
    assert not search(c, u[0], "Coastal", "approvals")
    c.execute("UPDATE document SET status='approved' WHERE id=?", (doc["id"],))
    c.commit()
    assert not search(c, u[1], "Coastal", "approvals")


@pytest.mark.usefixtures("plain_user_four")
def test_linked_document_limits_both_work_item_and_task(workspace):
    c, u, unit, _ = workspace
    item, task = seed_work(workspace, owner=3, title="Estuary briefing")
    url = f"/work/{item['id']}"
    assert [r["url"] for r in search(c, u[3], "Estuary", "my_work")] == [url]
    assert [r["url"] for r in search(c, u[3], "Synthetic task", "my_work")] == [f"{url}#task-{task['id']}"]
    assert not search(c, u[0], "Synthetic task", "my_work")
    assert not search(c, u[4], "Estuary", "my_work")
    doc = document(c, u[0], unit)
    c.execute("INSERT INTO document_access VALUES(?,?,?)", (doc["id"], u[3]["id"], "test"))
    c.commit()
    work.link_document(c, u[0], item["id"], item["revision"], doc["id"])
    c.execute("UPDATE document SET visibility='restricted' WHERE id=?", (doc["id"],))
    c.execute("DELETE FROM document_access WHERE document_id=?", (doc["id"],))
    c.commit()
    assert not search(c, u[3], "Estuary", "my_work")
    assert not search(c, u[3], "Synthetic task", "my_work")
    st.set_setting(c, "work.enabled", "0")
    assert not search(c, u[0], "Estuary", "my_work")


def test_catalog_owner_and_current_supply_approver(request_db):
    c, u, units, _, item = request_db
    row, = search(c, u[2], "TEST-PAPER", "supplies")
    assert row["url"] == "/supplies/requests/new?q=TEST-PAPER"
    assert not search(c, u[0], "TEST-PAPER", "supplies")
    assert not search(c, u[2], "TEST-PAPER", "supplies", "css")
    rid = draft(c, u, item, purpose="Estuary planning")
    assert search(c, u[2], "Estuary", "supplies")[0]["url"] == f"/supplies/requests/{rid}"
    ref = submit(c, u, rid)["control_number"]
    assert "Estuary" not in str(search(c, u[2], ref, "supplies"))
    assert not search(c, u[3], ref, "supplies")
    assert not search(c, u[0], ref, "approvals")
    for who, where in [(2, 0), (3, 2), (4, 0)]:
        grant = supplies.grant_role(c, u[0], u[who]["id"], "request_approver",
                                    unit_id=units[where], operation_key=key())
    assert not search(c, u[2], ref, "approvals")
    assert not search(c, u[3], ref, "approvals")
    row, = search(c, u[4], ref, "approvals")
    assert row["url"] == f"/supplies/requests/{rid}"
    assert not search(c, u[4], "Estuary", "approvals")
    supplies.revoke_role(c, u[0], grant["id"], expected_revision=1, operation_key=key())
    assert not search(c, u[4], ref, "approvals")
    st.set_setting(c, "supplies.enabled", "0")
    assert not search(c, u[2], ref, "supplies")


@pytest.fixture
def claims(conn):
    uid = st.get_admin_user(conn, "viewer@test.local")["id"]
    for i in range(23):
        filing(conn, uid, ref_code=f"TF-2026-{i+1:04}", act_venue="Cebu", act_title=f"Coastal survey {i+1}")
    return conn


def test_claims_are_personal_and_paginated(viewer, admin, claims):
    q = "q=Cebu+survey&category=travel"
    assert len(viewer.get("/api/search?" + q).json()) == 5
    assert not admin.get("/api/search?" + q).json()
    assert admin.get("/search?" + q).context["hits"] == 0
    assert not viewer.get("/api/search?" + q + "&scope=css").json()
    assert not viewer.get("/api/search?q=Coatsal&category=travel&suggest=1").json()
    first = viewer.get("/search?" + q)
    assert first.context["hits"] == 20 and first.context["more"] == ["Travel claims"]
    second = viewer.get("/search?" + q + "&section=Travel+claims&page=2")
    assert second.context["hits"] == 3 and "TF-2026-0001" in second.text
    ref = viewer.get("/search?q=tf-2026-0001")
    hit, = ref.context["groups"]["Best match"]
    assert hit["url"] == "/travel/f/TF-2026-0001"
    assert viewer.get(hit["url"]).status_code == 200
    st.set_setting(claims, "travel.enabled", "0")
    assert not viewer.get("/api/search?" + q).json()


def test_meals_and_room_approval_use_separate_permissions(app_mod, viewer, admin, conn):
    order = submit_meal(viewer, title="Coastal lunch", special="SensitiveNote").headers["location"]
    uid = st.get_admin_user(conn, "viewer@test.local")["id"]
    room = rooms.request(conn, title="Coastal review", day=rooms.add_working_days(conn, tz.today_local(), 3),
                         slot_ids=[rooms.list_slots(conn)[0]["id"]], requester_user_id=uid, meals_requested=True)
    url = "/api/search?q=Coastal&category=meals"
    items = viewer.get(url).json()
    assert {r["url"] for r in items} == {order, f"/rooms/meals/{room['id']}"}
    assert "SensitiveNote" not in str(items)
    assert not viewer.get("/api/search?q=SensitiveNote&category=meals").json()
    approval = "/api/search?q=Coastal&category=approvals"
    assert not admin.get(approval).json()
    with in_the_directory(app_mod, "admin@test.local", path="ADMINFX/ADMIN"):
        assert not admin.get(url).json()
        row, = admin.get(approval).json()
        assert row["url"] == f"/approvals#room-{room['id']}"
        assert f'id="room-{room["id"]}"' in admin.get("/approvals").text


def test_only_current_chain_approver_finds_pending_items(app_mod, wellness_org, admin):
    c, emp = wellness_org["conn"], wellness_org["emp"]
    monday = _monday_this_week()
    wid = c.execute("""INSERT INTO wellness_claim(user_id,week_start,break_date,start_time,hours,activity,status,created_at)
                       VALUES (?,?,?,'10:00',1,'exercise','pending',?)""",
                    (emp, st.wellness_week_start(monday), monday.isoformat(), tz.now_iso())).lastrowid
    aid = c.execute("""INSERT INTO work_arrangement(user_id,period_start,arrangement,weekday,status)
                       VALUES (?,'2026-11-01','CWW',0,'pending')""", (emp,)).lastrowid
    c.commit()
    query = "/api/search?q=W-Test+Employee&category=approvals"
    assert not admin.get(query).json()
    with _client_for_id(app_mod, wellness_org["chief"]) as chief:
        response = chief.get(query)
        assert {row["url"] for row in response.json()} == {f"/approvals#awa-{aid}", f"/approvals#wellness-{wid}"}
        pending = chief.get("/api/search?q=my+pending+approvals&suggest=1")
        assert pending.json() == response.json()
        assert pending.headers["X-Search-Filter"] == "Waiting for your approval"
        assert chief.get("/search?q=What+needs+my+approval%3F").context["hits"] == 2
        assert "exercise" not in response.text and "CWW" not in response.text
        html = chief.get("/approvals").text
        assert f'id="awa-{aid}"' in html and f'id="wellness-{wid}"' in html
        c.execute("UPDATE work_arrangement SET status='approved' WHERE id=?", (aid,))
        c.commit()
        only, = chief.get("/api/search?q=my+pending+approvals").json()
        assert only["url"] == f"/approvals#wellness-{wid}"


def test_reference_survives_a_busy_live_search():
    def full(*args):
        return [{"title": "Other claim", "section": "Other", "url": f"/{i}"} for i in range(5)]

    def exact(*args):
        return [{"title": "My claim", "section": "Travel claims", "reference": "TF-2026-0001",
                 "url": "/travel/f/TF-2026-0001"}]

    source = {"key": "fake", "section": "Other", "run": full, "scopes": {"all"}}
    rows = search_sources.run_sources(None, None, ["tf-2026-0001"], {},
                                      sources=[source] * 6 + [{**source, "run": exact}])
    assert len(rows) == 30 and rows[0]["reference"] == "TF-2026-0001"


def test_mobile_claim_search(grid_browser, claims, app_mod, monkeypatch, tmp_path):
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, claims, base, service_workers="block", has_touch=True)
        page = context.new_page()
        try:
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            field = page.locator("#cmdkInput")
            field.fill("tf-2026-0001")
            tools = page.locator("#cmdk .search-tools")
            tools.locator("select").select_option("travel")
            page.locator("#cmdkResults .search-best").wait_for(timeout=5000)
            assert page.locator("#cmdkResults a").first.get_attribute("href") == "/travel/f/TF-2026-0001"
            field.fill("Coastal survey")
            page.locator("#cmdkResults a").nth(4).wait_for(timeout=5000)
            page.screenshot(path=str(tmp_path / "travel.png"))
            tools.locator("a").tap()
            page.wait_for_url("**/search?*")
            expect(page.locator(".search-filters summary")).to_be_visible()
            expect(page.locator(".search-filters summary strong")).to_have_text("Travel")
            expect(page.locator(".search-categories [aria-current]")).to_have_text("Travel")
            assert page.locator(".search-list a").count() == 20
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(tmp_path / "travel-full.png"))
        finally:
            context.close()
