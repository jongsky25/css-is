"""The same navigation examples run against live search and the native fallback."""
from playwright.sync_api import expect

import search_sources
import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


# Only public navigation labels and invented commands, never recorded queries.
DESTINATIONS = {
    "my tasks": "/documents/actions?view=work",
    "Open my tasks": "/documents/actions?view=work",
    "Go to   my calendar": "/calendar",
    "open my room bookings": "/rooms/mine",
    "Open my travel claims": "/travel",
    "Buksan ang mga dokumento ko": "/documents/actions",
    "buksan ang kalendaryo": "/calendar",
    "buksan ang mga gawain ko": "/documents/actions?view=work",
    "who is onsite": "/work-arrangement/day",
    "Who is onsite?": "/work-arrangement/day",
    "Who’s in the office?": "/work-arrangement/day",
    "My schedule ?": "/calendar",
}


def test_full_page_navigation_examples(viewer):
    actual = {}
    for query in DESTINATIONS:
        result = viewer.get("/search", params={"q": query})
        assert result.status_code == 200
        top = result.context["groups"].get("Best match", [])
        actual[query] = top[0]["url"] if top else None
    assert actual == DESTINATIONS


def test_commands_cannot_broaden_search_or_match_incomplete_titles(viewer):
    for query, constraints in [
        ("open my tasks", {"scope": "css"}),
        ("open my tasks", {"category": "documents"}),
        ("open inbox", {}),
        ("open my tas", {}),
        ("open my tasks for Friday", {}),
        ("open open my tasks", {}),
    ]:
        page = viewer.get("/search", params={"q": query, **constraints})
        assert not page.context["groups"].get("Best match")
        assert not any(r["url"] in ("/documents/actions?view=work", "/documents/intake")
                       for r in page.context["results"])


def test_record_matching_stays_literal_and_ambiguous_titles_have_no_winner():
    page = {"title": "My tasks", "url": "/work", "section": "Office", "mod": "office"}
    record = {"title": "My tasks", "url": "/documents/7", "section": "Documents", "hint": "DOC-7"}
    query = "open my tasks"
    assert search_sources.match_strength(record, query) == 0
    assert search_sources.match_strength(dict(page, match="close"), query) == 0
    assert search_sources.group_results([page, record], query)["Best match"] == [page]
    tied = dict(record, title="Open my tasks")
    assert "Best match" not in search_sources.group_results([page, tied], query)


def test_mobile_navigation_before_ask(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda r: (asked.append(r.request.url), r.abort()))
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            selected = results.locator('a[aria-selected="true"]')
            # Synchronous input and selection measure what a quick Enter will do.
            actual = field.evaluate("""(input, queries) => Object.fromEntries(queries.map(q => {
                input.value = q;
                input.dispatchEvent(new Event('input', {bubbles: true}));
                const row = document.querySelector('#cmdkResults a[aria-selected=true]');
                return [q, row && row.getAttribute('href')];
            }))""", list(DESTINATIONS))
            assert actual == DESTINATIONS
            field.fill("Who is onsite tomorrow?")
            expect(selected).to_have_attribute("data-ask", "")
            with page.expect_response("**/api/search?**"):
                field.fill("Who is onsite?")
            expect(selected).to_have_attribute("href", "/work-arrangement/day")
            expect(results.locator("[data-ask]")).to_have_count(1)
            page.screenshot(path=str(tmp_path / "search-onsite.png"))
            field.press("Enter")
            expect(page).to_have_url(base + "/work-arrangement/day")
            assert not asked
        finally:
            context.close()
            conn.close()
