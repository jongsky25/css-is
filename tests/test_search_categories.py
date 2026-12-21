"""Full search uses the live permissions and scopes, with a larger bounded window."""
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

import search_sources as sources
import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


@pytest.fixture
def people(app_mod):
    conn = st.connect(app_mod.DB)
    conn.executemany("INSERT INTO resource_person(name, is_internal) VALUES (?, 1)",
                     [("Example Workshop",)] + [(f"Example Workshop {i:02d}",) for i in range(1, 23)])
    conn.commit()
    try:
        yield conn
    finally:
        conn.execute("DELETE FROM resource_person WHERE name LIKE 'Example Workshop%'")
        conn.commit()
        conn.close()


def test_full_results_expand_only_the_requested_sources(viewer, people):
    q = "q=Example+Workshop&category=people"
    hits = viewer.get("/api/search?" + q).json()
    assert len(hits) == 5
    response = viewer.get("/search?" + q)
    assert response.headers["cache-control"] == "no-store"
    assert response.context["hits"] == 20
    assert response.context["more"] == ["People"]
    assert response.context["results"] == []
    assert "Example Workshop 19" in response.text and "Example Workshop 20" not in response.text
    assert "More results in People" in response.text
    next_page = viewer.get("/search?" + q + "&section=People&page=2")
    assert next_page.context["hits"] == 3
    assert "Example Workshop 20" in next_page.text and "Example Workshop 19" not in next_page.text
    assert "Previous results" in next_page.text and "More results in People" not in next_page.text
    assert viewer.get("/search?q=Example&category=pages&section=People&page=2").context["section"] == ""
    tied = viewer.get("/search?q=Example&category=people")
    assert "Best match" not in tied.context["groups"]
    assert viewer.get("/api/search?q=Example+Workshop&category=documents").json() == []
    assert viewer.get("/api/search?q=Example+Workshop&category=pages").json() == []


def test_filter_runs_before_cap_and_never_widens_css(monkeypatch, viewer):
    calls = []

    def source(key, section):
        def run(conn, user, terms, ctx):
            calls.append(key)
            return [{"title": "Workshop", "hint": "Sample", "url": f"/{key}/{i}",
                     "section": section} for i in range(5)]
        return {"key": key, "section": section, "scopes": {"all"}, "run": run}

    monkeypatch.setattr(sources, "SOURCES", [source(str(i), "Other") for i in range(6)]
                        + [source("colleagues", "Colleagues")])
    rows = viewer.get("/api/search?q=workshop&category=people").json()
    assert calls == ["colleagues"] and len(rows) == 5
    calls.clear()
    assert viewer.get("/api/search?q=workshop&category=people&scope=css").json() == []
    assert viewer.get("/search?q=workshop&category=documents&scope=css").context["hits"] == 0
    assert not calls


def test_suggestions_respect_category_and_best_requires_a_literal_match(viewer):
    assert viewer.get("/api/search?q=reimbursment&suggest=1&category=documents").json() == []
    pages = viewer.get("/search?q=reimbursment&category=pages")
    assert any(it["url"] == "/travel" for it in pages.context["close_results"])
    assert "Best match" not in pages.context["groups"]
    assert viewer.get("/search?q=my+desk").context["groups"]["Best match"][0]["url"] == "/documents/actions"


def test_reference_takes_priority_and_partial_is_visible(monkeypatch, viewer):
    def records(conn, user, terms, ctx, scope):
        ctx["partial"] = True
        return [{"title": "Office training", "hint": "DOC-31", "url": "/documents/2", "section": "Documents"},
                {"title": "DOC-31 review", "hint": "DOC-32", "url": "/documents/3", "section": "Documents"}]

    monkeypatch.setattr(sources, "run_sources", records)
    response = viewer.get("/search?q=DOC-31")
    assert response.context["groups"]["Best match"][0]["url"] == "/documents/2"
    assert len(response.context["groups"]["Documents"]) == 1
    assert "Some results couldn’t load" in response.text
    assert "No matches." not in response.text


def test_mobile_filter_and_full_results(grid_browser, app_mod, monkeypatch, people, tmp_path):
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, people, base, service_workers="block", has_touch=True)
        page = context.new_page()
        try:
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            field = page.locator("#cmdkInput")
            field.fill("Example")
            page.locator("#cmdkResults a").first.wait_for()
            assert not page.locator("#cmdkResults .search-best").count()
            field.fill("Example Workshop")
            tools = page.locator("#cmdk .search-tools")
            tools.locator("select").select_option("documents")
            page.locator("#cmdkResults .palette-empty").wait_for()
            assert not page.locator("#cmdkResults a").count()
            tools.locator("select").select_option("people")
            page.locator("#cmdkResults .search-best").wait_for()
            assert field.input_value() == "Example Workshop"
            assert page.locator("#cmdkResults a").count() == 5
            assert page.locator("#cmdkResults a").first.locator(".pi-title").text_content() == "Example Workshop"
            for width in (320, 390):
                page.set_viewport_size({"width": width, "height": 844})
                assert page.locator(".palette").evaluate("el => el.scrollWidth <= el.clientWidth")
            page.screenshot(path=str(tmp_path / "category.png"))
            tools.locator("a").tap()
            page.wait_for_url("**/search?*")
            params = parse_qs(urlsplit(page.url).query)
            assert params["category"] == ["people"] and params["q"] == ["Example Workshop"]
            assert page.locator(".search-list a").count() == 20
            expect(page.locator(".search-filters summary")).to_be_visible()
            expect(page.locator(".search-filters summary strong")).to_have_text("People")
            expect(page.locator(".search-categories [aria-current]")).to_have_text("People")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.screenshot(path=str(tmp_path / "expanded.png"))
            page.locator(".search-more a").tap()
            page.get_by_text("Example Workshop 22", exact=True).wait_for()
            assert page.locator(".search-list a").count() == 3
            page.get_by_text("Previous results", exact=False).tap()
            page.locator(".search-best").wait_for()
            page.locator(".search-filters summary").tap()
            page.locator(".search-categories").get_by_text("Documents", exact=True).tap()
            page.locator(".search-none").wait_for()
            assert page.locator(".gsearch-page input[name=q]").input_value() == "Example Workshop"
            page.goto(base + "/")
            inline = page.locator(".oc-search")
            inline.locator(".gsearch-input").fill("Example Workshop")
            inline.locator("select").select_option("people")
            inline.locator(".search-best").wait_for()
            assert inline.locator(".gsearch-results a").count() == 5
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            inline.locator(".gsearch-input").fill("")
            assert not inline.locator(".search-tools").is_visible()
        finally:
            context.close()


def test_late_exact_record_preserves_manual_selection(grid_browser, app_mod, monkeypatch, people):
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, people, base, service_workers="block")
        page = context.new_page()
        pending = []
        def hold(route):
            pending.append(route)
            page.evaluate("window.pendingRecord = true")
        page.route("**/api/search?*", hold)
        try:
            page.goto(base + "/")
            page.locator("#navSearchBtn").click()
            field = page.locator("#cmdkInput")
            field.fill("room")
            page.wait_for_function("window.pendingRecord")
            field.press("ArrowDown")
            selected = page.locator("#cmdkResults [aria-selected=true]")
            before = selected.get_attribute("href")
            pending.pop().fulfill(json=[{"title": "Room", "hint": "DOC-9",
                                         "section": "Documents", "url": "/documents/9"}])
            page.locator('#cmdkResults a[href="/documents/9"]').wait_for()
            assert page.locator("#cmdkResults a").first.get_attribute("href") == "/documents/9"
            assert selected.get_attribute("href") == before
            assert field.get_attribute("aria-activedescendant") == selected.get_attribute("id")
        finally:
            context.close()
