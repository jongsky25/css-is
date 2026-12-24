"""Personal search filters, using a fixed Manila date and synthetic records."""
from datetime import date, timedelta

import pytest

import search_rules
import search_sources as ss
import storage as st
import tzutil as tz
import work
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_documents import register, registry
from tests.test_meals import conn
from tests.test_search_typo_browser import context_for
from tests.test_telegram_work import seed as seed_work
from tests.test_travel_reminders import filing
from tests.test_work import workspace, document
from tests.test_work_channels_browser import live_app

TODAY = date(2026, 10, 20)  # Tuesday


@pytest.fixture
def deadlines(conn, monkeypatch):
    monkeypatch.setattr(tz, "today_local", lambda: TODAY)
    uid = st.get_admin_user(conn, "viewer@test.local")["id"]
    for i, (title, days, state) in enumerate([
        ("Prior week", -2, "open"), ("Harbor inspection", -1, "ready"), ("Coastal survey", 0, "open"),
        ("Field briefing", 1, "ready"), ("Sunday workshop", 5, "open"), ("Next Monday", 6, "open"),
        ("Submitted", -1, "submitted"), ("Withdrawn", -1, "withdrawn"), ("Undated", None, "open"),
    ], 1):
        filing(conn, uid, ref_code=f"TF-2610-{i:04}", act_title=title, status=state,
               deadline_date=(TODAY + timedelta(days=days)).isoformat() if days is not None else None)
    return conn


@pytest.mark.parametrize("phrase,dates", [
    ("What's due this week?", ("2026-12-28", "2027-01-03")),
    ("DUE NEXT WEEK", ("2027-01-04", "2027-01-10")),
    ("due tomorrow", ("2027-01-01", "2027-01-01")),
    ("ano ang due ngayon?", ("2026-12-31", "2026-12-31")),
])
def test_year_boundary(phrase, dates):
    assert search_rules.resolve(phrase, date(2026, 12, 31), "all", None).dates == dates


@pytest.mark.parametrize("query,subject,period", [
    ("Which of my documents are due next week?", "documents", "next week"),
    ("Mga tasks ko na due bukas", "tasks", "tomorrow"),
    ("Ano ang mga claims na due ngayon?", "claims", "today"),
    ("Which travel claims are due tomorrow?", "claims", "tomorrow"),
    ("Ano pa ang due bukas?", "all", "tomorrow"),
    ("Mga documents na due ngayong linggo", "documents", "this week"),
    ("Tasks ko na due ngayon", "tasks", "today"),
])
def test_question_filters_keep_source_and_period(query, subject, period):
    rule = search_rules.resolve(query, TODAY, "all", None)
    assert (rule.subject, rule.period) == (subject, period)
    assert search_rules.resolve(query, TODAY, "css", None) is None
    assert search_rules.resolve(query, TODAY, "all", ("people",)) is None
    for extra in (" for Bea", " in Cebu", " TF-2610-0456", " or tomorrow"):
        assert search_rules.resolve(query.rstrip("?") + extra, TODAY, "all", None) is None


def test_claim_deadlines_use_active_filings_and_local_day(viewer, admin, deadlines, monkeypatch):
    def hits(q, **params):
        response = viewer.get("/api/search", params={"q": q, "suggest": 1, **params})
        assert "X-Search-Status" not in response.headers
        return response.json()

    overdue = hits(" my   OVERDUE claims ")
    assert [r["title"] for r in overdue] == ["Prior week", "Harbor inspection"]
    assert "Overdue Oct 19" in overdue[1]["hint"] and "2026-10-05" not in overdue[1]["hint"]
    assert hits("overdue claims ko") == overdue
    assert hits("overdue", category="travel") == overdue
    assert [r["title"] for r in hits("due this week")] == [
        "Harbor inspection", "Coastal survey", "Field briefing", "Sunday workshop"]
    assert hits("What’s due this week?") == hits("due ngayong linggo")
    assert [r["title"] for r in hits("claims due today")] == ["Coastal survey"]
    assert [r["title"] for r in hits("my travel claims due tomorrow")] == ["Field briefing"]
    assert [r["title"] for r in hits("due next week")] == ["Next Monday"]
    assert not hits("my overdue claims", scope="css")
    assert not hits("due today", category="my_work")
    assert not hits("my overdue claims", category="documents")
    assert not admin.get("/api/search?q=my+overdue+claims").json()
    assert "Harbor inspection" not in admin.get("/search?q=due+this+week").text
    monkeypatch.setattr(tz, "today_local", lambda: TODAY + timedelta(days=1))
    assert hits("my overdue claims")[-1]["title"] == "Coastal survey"
    st.set_setting(deadlines, "travel.enabled", "0")
    assert not hits("my overdue claims")


def test_filter_precedes_live_limit_and_pagination(viewer, deadlines):
    uid = st.get_admin_user(deadlines, "viewer@test.local")["id"]
    for i in range(23):
        filing(deadlines, uid, ref_code=f"TF-2610-{100+i:04}", act_title=f"October {i}",
               deadline_date=TODAY.isoformat())
    for i in range(25):
        filing(deadlines, uid, ref_code=f"TF-2610-{200+i:04}", act_title=f"Unrelated {i}",
               deadline_date=TODAY.isoformat(), status="submitted")
    query = "?q=due+today&category=travel"
    assert len(viewer.get("/api/search" + query).json()) == 5
    first = viewer.get("/search" + query)
    second = viewer.get("/search" + query + "&section=Travel+claims&page=2")
    assert first.context["more"] == ["Travel claims"] and first.context["hits"] == 20
    assert second.context["hits"] == 4 and "Coastal survey" in second.text
    assert "Unrelated" not in first.text and "Unrelated" not in second.text
    assert not first.context["close_results"] and not first.context["results"]
    assert viewer.get("/search?q=due+today&section=Meals&page=2").context["section"] == ""


def filtered(c, user, phrase):
    ctx = {"today": TODAY, "category": "all", "rule": search_rules.resolve(phrase, TODAY, "all", None)}
    rows = ss.run_sources(c, user, phrase.split(), ctx)
    assert "partial" not in ctx
    return rows


@pytest.mark.usefixtures("plain_user_four")
def test_active_tasks_and_responsible_lead_keep_document_permissions(workspace):
    c, u, unit, _ = workspace
    item, task = seed_work(workspace, owner=3)
    c.execute("UPDATE work_case SET due_date='2026-10-20' WHERE id=?", (item["id"],))
    c.execute("UPDATE work_task SET due_date='2026-10-19' WHERE id=?", (task["id"],))
    c.commit()
    assert [r["title"] for r in filtered(c, u[0], "due this week")] == [item["title"]]
    assert [r["title"] for r in filtered(c, u[3], "due this week")] == [task["title"]]
    assert not filtered(c, u[0], "tasks due today")
    c.execute("UPDATE work_case SET lead_id=? WHERE id=?", (u[3]["id"], item["id"]))
    assert not filtered(c, u[0], "due this week")
    assert [r["title"] for r in filtered(c, u[3], "due this week")] == [task["title"], item["title"]]
    assert [r["title"] for r in filtered(c, u[3], "tasks due this week")] == [task["title"]]
    c.execute("UPDATE work_case SET lead_id=NULL WHERE id=?", (item["id"],))
    assert not filtered(c, u[1], "due this week")  # records access alone
    for status in ("done", "cancelled"):
        c.execute("UPDATE work_task SET status=? WHERE id=?", (status, task["id"]))
        assert not filtered(c, u[3], "my overdue tasks")
    c.execute("UPDATE work_task SET status='todo' WHERE id=?", (task["id"],))
    c.execute("UPDATE work_case SET status='completed' WHERE id=?", (item["id"],))
    assert not filtered(c, u[3], "my overdue tasks")
    c.execute("UPDATE work_case SET status='open' WHERE id=?", (item["id"],))
    c.commit()
    assert filtered(c, u[3], "my overdue tasks")
    doc = document(c, u[0], unit)
    c.execute("INSERT INTO document_access VALUES(?,?,?)", (doc["id"], u[3]["id"], "test"))
    c.commit()
    work.link_document(c, u[0], item["id"], item["revision"], doc["id"])
    c.execute("UPDATE document SET visibility='restricted' WHERE id=?", (doc["id"],))
    c.execute("DELETE FROM document_access WHERE document_id=?", (doc["id"],))
    c.commit()
    assert not filtered(c, u[3], "my overdue tasks")


def test_contribution_deadline_precedes_document_and_child_limit(registry):
    c, u, unit, _ = registry
    doc = register(c, u[0], unit, subject="Guidance request")
    c.execute("UPDATE document SET due_date='2026-11-20', instruction_state='not_required' WHERE id=?", (doc["id"],))
    for day in (14, 15, 16, 17, 20):
        rid = c.execute("""INSERT INTO document_assignment(document_id,user_id,role,action,status,created_at,due_date)
            VALUES (?,?,'contributor','Sensitive detail','assigned','2026-10-01',?)""",
            (doc["id"], u[0]["id"], f"2026-10-{day}")).lastrowid
    c.commit()
    row, = filtered(c, u[0], "documents due today")
    assert row["url"].endswith(f"#document-contribution-{rid}")
    assert "Due today, Oct 20" in row["hint"] and "Sensitive detail" not in str(row)
    assert not filtered(c, u[3], "due today")
    c.execute("UPDATE document SET status='closed' WHERE id=?", (doc["id"],))
    assert not filtered(c, u[0], "due today")


def test_unrelated_queries_remain_literal(viewer, deadlines):
    uid = st.get_admin_user(deadlines, "viewer@test.local")["id"]
    filing(deadlines, uid, act_title="Due this week workshop", ref_code="TF-2610-0555", status="submitted")
    response = viewer.get("/api/search?q=due+this+week+workshop&category=travel")
    assert "X-Search-Filter" not in response.headers
    assert response.json()[0]["reference"] == "TF-2610-0555"
    assert search_rules.resolve("due this week", TODAY, "css", None) is None
    assert search_rules.resolve("my overdue claims", TODAY, "all", ("people",)) is None


def test_empty_and_partial_filters_are_distinct(viewer, monkeypatch):
    q = "?q=my+pending+approvals&suggest=1"
    response = viewer.get("/api/search" + q)
    assert response.json() == [] and response.headers["X-Search-Filter"] == "No pending approvals for you."
    assert "No pending approvals for you." in viewer.get("/search" + q).text

    def unavailable(*args):
        raise RuntimeError("Unavailable")

    monkeypatch.setattr(st, "pending_approval_headers", unavailable)
    partial = viewer.get("/api/search" + q)
    assert partial.headers["X-Search-Status"] == "partial" and "X-Search-Filter" not in partial.headers
    html = viewer.get("/search" + q).text
    assert "Some results couldn’t load" in html and "No pending approvals for you." not in html


def test_phone_shortcuts_and_inline_question_without_ai(grid_browser, deadlines, app_mod, monkeypatch, tmp_path):
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, deadlines, base, service_workers="block", has_touch=True)
        page = context.new_page()
        asked = []
        page.route("**/api/ai/route", lambda r: (asked.append(True), r.fulfill(json={"kind": "fallback"})))
        try:
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            shortcuts = page.locator(".search-shortcuts")
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            notice = page.locator("#cmdk .search-filter-message")
            for width in (320, 390):
                page.set_viewport_size({"width": width, "height": 844})
                assert shortcuts.evaluate("el => el.scrollWidth <= el.clientWidth")
                assert shortcuts.locator("button").evaluate_all("bs => bs.every(b => b.offsetHeight >= 44)")
            page.screenshot(path=str(tmp_path / "shortcuts.png"))
            shortcuts.get_by_text("Pending approvals").tap()
            results.get_by_text("No pending approvals for you.").wait_for(timeout=5000)
            assert not results.locator("a").count()
            field.fill("")
            shortcuts.get_by_text("Overdue claims").tap()
            results.get_by_text("Harbor inspection").wait_for(timeout=5000)
            assert results.locator("a").count() == 2 and field.input_value() == "my overdue claims"
            field.fill("")
            shortcuts.get_by_text("Due this week").tap()
            notice.wait_for(timeout=5000)
            assert "October 19-25, 2026" in notice.inner_text()
            assert results.locator("a").count() == 4
            page.screenshot(path=str(tmp_path / "week.png"))
            field.fill("What’s due this week?")
            field.press("Enter")
            notice.wait_for(timeout=5000)
            assert not results.locator("a[data-ask]").count()
            page.locator("#cmdk .search-tools a").tap()
            page.wait_for_url("**/search?*")
            assert page.locator(".search-list a").count() == 4
            assert "October 19–25, 2026" in page.locator("main .search-filter-message").inner_text()
            page.goto(base + "/")
            home = page.locator('form[data-search][data-scope="all"]')
            box = home.locator("input[name=q]")
            box.fill("What needs my approval?")
            home.get_by_text("No pending approvals for you.").wait_for(timeout=5000)
            box.fill("Ano ang due bukas?")
            home.get_by_text("Field briefing").wait_for(timeout=5000)
            assert not home.locator("[data-ask]").count()
            box.press("Enter")
            page.wait_for_url("**/travel/f/TF-2610-0004", timeout=5000)
            assert not asked
        finally:
            context.close()
