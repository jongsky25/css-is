"""Ranking before limits, and explicit recovery without widening permissions."""
from urllib.parse import parse_qs, urlsplit

import pytest

import search_sources as sources
import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_document_registry_pagination import seed_many
from tests.test_documents import registry
from tests.test_search_sources import conn, _entry
from tests.test_search_typo_browser import context_for
from tests.test_travel_reminders import filing
from tests.test_work_channels_browser import live_app


@pytest.fixture
def directory(conn):
    conn.executemany("INSERT INTO resource_person(name,position,is_internal) VALUES (?,?,1)",
                     [(f"Sample officer {i}", "Coral Bay") for i in range(23)] +
                     [("Visit Coral Bay", ""), ("Coral Bay Training", ""), ("Coral Bay", "")])
    conn.commit()
    return conn


def test_name_beats_position_and_pages_keep_order(directory, viewer):
    q = "?q=Coral+Bay&category=people"
    live = viewer.get("/api/search" + q).json()
    assert [row["title"] for row in live] == [
        "Coral Bay", "Coral Bay Training", "Visit Coral Bay", "Sample officer 0", "Sample officer 1"]
    first = viewer.get("/search" + q)
    second = viewer.get("/search" + q + "&section=People&page=2")
    assert first.context["groups"]["Best match"] == live[:1]
    assert first.context["more"] == ["People"] and second.context["hits"] == 6
    urls = [row["url"] for response in (first, second) for group in response.context["groups"].values()
            for row in group]
    assert len(urls) == len(set(urls)) == 26


def test_directory_treats_wildcards_as_text(directory, viewer):
    directory.execute("INSERT INTO resource_person(name,is_internal) VALUES ('Coral_Bay 50%',1)")
    directory.commit()
    for q in ("Coral_Bay", "50%"):
        rows = viewer.get("/api/search", params={"q": q, "category": "people"}).json()
        assert [r["title"] for r in rows] == ["Coral_Bay 50%"]


def test_old_reference_survives_newer_mentions_and_revocation(registry):
    c, users, unit, _ = registry
    ids = seed_many(c, users[0], unit, 25, subject="Newer record")
    c.execute("UPDATE document SET subject='Mentions REG-1' WHERE id<>?", (ids[0],))
    c.commit()
    for full in (False, True):
        rows = sources._documents(c, users[1], ["reg-1"], {"full": full})
        assert rows[0]["reference"] == "REG-1" and len(rows) == (21 if full else 5)
    c.execute("UPDATE document SET visibility='restricted' WHERE id=?", (ids[0],))
    c.commit()
    assert all(row["reference"] != "REG-1" for row in sources._documents(c, users[1], ["reg-1"], {}))


def test_activity_title_beats_venue_before_cap():
    events = [dict(id=i, f2=True, name=f"Workshop {i}", venue="Coral", date="2026-10-20", organizer="")
              for i in range(9)]
    events[7].update(name="Coral", f2=False)
    events[8].update(name="Coral")
    ctx = {"view_memo": lambda *args: events, "get_atoms": lambda c: [], "humandate": str}
    hits = sources._activities(None, None, ["coral"], ctx)
    assert [r["url"].split("/")[-1] for r in hits] == ["8", "0", "1", "2", "3"]


def test_visible_calendar_title_and_own_travel_reference_beat_partial_hits(conn, viewer):
    user = st.get_admin_user(conn, "viewer@test.local")
    _entry(conn, "ZQ Coral", days_ahead=1, audience="people", by="admin@test.local")
    eid = _entry(conn, "ZQ Coral", days_ahead=17, audience="bureau")
    filing(conn, user["id"], act_title="Travel claim", ref_code="TF-2610-0001")
    for n in range(2, 12):
        _entry(conn, f"ZQ Coral series {n}", days_ahead=n, audience="bureau")
        filing(conn, user["id"], act_title="TF-2610-0001 review", ref_code=f"TF-2610-{n:04}")
    cal = viewer.get("/api/search?q=zq+coral&category=calendar").json()
    assert cal[0]["url"] == f"/calendar/entries/{eid}"
    assert cal[1]["title"] == "ZQ Coral series 2"
    trips = viewer.get("/api/search?q=TF-2610-0001&category=travel").json()
    assert trips[0]["reference"] == "TF-2610-0001"
    assert len(trips) == 5


def test_busy_live_search_keeps_strong_late_titles_and_grouping():
    def source(name, titles):
        def run(*args):
            return [{"section": name, "title": title} for title in titles]
        return {"section": name, "key": name, "scopes": {"all"}, "run": run}

    pool = [source(f"group{i}", ["Hint only"] * 5) for i in range(6)]
    pool.append(source("Late", ["Coral Bay map", "Coral Bay"]))
    rows = sources.run_sources(None, None, ["coral", "bay"], {}, sources=pool)
    assert len(rows) == 30
    assert [r["title"] for r in rows[:2]] == ["Coral Bay", "Coral Bay map"]


@pytest.mark.parametrize("query", ["TF-2610-0001 review", "name@example.test example", "a" * 101 + " term",
                                   "2026 May", "<img> example", "single", "one two " * 5])
def test_no_fragments_of_identifiers_addresses_or_overlong_queries(query):
    assert sources.recovery_indexes(query) == []


def test_native_recovery_is_explicit_and_preserves_css_scope(directory, viewer):
    response = viewer.get("/search?q=Coral+Uncharted&scope=css&category=people")
    assert response.context["recovery_words"] == ["Coral", "Uncharted"]
    assert response.context["hits"] == 0
    assert "Search all categories" in response.text and "Try “Coral”" in response.text
    assert "q=Coral&amp;category=people&amp;scope=css" in response.text
    assert "q=Coral+Uncharted&amp;category=all&amp;scope=css" in response.text
    api = viewer.get("/api/search?q=Coral+Uncharted&scope=css&category=people")
    assert api.json() == [] and api.headers["X-Search-Word-Indexes"] == "0 1"
    assert "X-Search-Word-Indexes" not in viewer.get("/api/search?q=Coral+Bay&category=people").headers
    for q in ("my pending approvals", "my overdue claims"):
        response = viewer.get("/api/search", params={"q": q})
        assert "X-Search-Filter" in response.headers and "X-Search-Word-Indexes" not in response.headers


def test_mobile_recovery_does_not_search_ahead(grid_browser, directory, app_mod, monkeypatch, tmp_path):
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, directory, base, service_workers="block", has_touch=True)
        page = context.new_page()
        requests = []
        page.on("request", lambda req: requests.append(parse_qs(urlsplit(req.url).query))
                if urlsplit(req.url).path == "/api/search" else None)
        try:
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            palette = page.locator("#cmdk")
            field = palette.locator("#cmdkInput")
            category = palette.locator(".search-tools select")
            recovery = palette.locator(".search-recovery")
            field.fill("Coral Uncharted")
            category.select_option("people")
            recovery.get_by_text("Try “Coral”").wait_for(timeout=5000)
            assert all(r["q"] == ["Coral Uncharted"] for r in requests)
            for width in (320, 390):
                page.set_viewport_size({"width": width, "height": 844})
                assert recovery.evaluate("el => el.scrollWidth <= el.clientWidth")
                assert recovery.locator("button").evaluate_all("bs => bs.every(b => b.offsetHeight >= 44)")
            page.screenshot(path=str(tmp_path / "recovery.png"))
            recovery.get_by_text("Try “Coral”").tap()
            palette.locator("#cmdkResults a").first.wait_for(timeout=5000)
            assert field.input_value() == "Coral" and category.input_value() == "people"
            assert not recovery.is_visible()
            field.fill("Coral Bay")
            category.select_option("documents")
            recovery.get_by_text("Search all categories").tap(timeout=5000)
            palette.locator(".search-best").wait_for(timeout=5000)
            assert category.input_value() == "all" and field.input_value() == "Coral Bay"
            assert palette.locator("#cmdkResults a .pi-title").first.inner_text() == "Coral Bay"
            page.screenshot(path=str(tmp_path / "ranked.png"))
            field.fill("Where can I find Coral Bay?")
            pair = recovery.get_by_text("Try “Coral Bay”")
            pair.wait_for(timeout=5000)
            before = len(requests)
            pair.tap()
            palette.locator(".search-best").wait_for(timeout=5000)
            assert field.input_value() == "Coral Bay"
            assert [r["q"] for r in requests[before:]] == [["Coral Bay"]]
            field.fill("zxvnoresults")
            recovery.get_by_text("Edit search").tap(timeout=5000)
            assert field.evaluate("el => document.activeElement===el && el.selectionEnd===el.value.length && !el.selectionStart")
            field.press("Escape")
            page.goto(base + "/css")
            inline = page.locator("form[data-search][data-scope=css]")
            inline.locator("input[name=q]").fill("Coral Uncharted")
            inline.locator(".search-tools select").select_option("people")
            inline.get_by_text("Search all categories").tap(timeout=5000)
            inline.get_by_text("Try “Coral”").tap(timeout=5000)
            inline.locator('.gsearch-results a[href^="/dashboard/people/"]').first.wait_for(timeout=5000)
            assert requests[-1]["scope"] == ["css"] and requests[-1]["q"] == ["Coral"]
        finally:
            context.close()


def test_question_recovery_preserves_pairs_and_checks_identifiers(directory, viewer):
    q = "Where can I find Coral Bay?"
    response = viewer.get("/search", params={"q": q, "category": "people"})
    assert response.context["hits"] == 0
    assert response.context["recovery_words"] == ["Coral Bay", "Coral", "Bay"]
    assert "q=Coral+Bay&amp;category=people&amp;scope=all" in response.text
    assert sources.recovery_phrases("Saan ko makikita ang Coral Bay?") == ["Coral Bay", "Coral", "Bay"]
    assert sources.recovery_phrases("What is TF-2610-0001 for?") == []
    assert sources.recovery_phrases("Which person uses x@example.org?") == []
