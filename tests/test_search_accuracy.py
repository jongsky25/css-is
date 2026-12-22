"""Exercise both search interfaces against a fixed, synthetic staff account."""
import csv
from urllib.parse import parse_qs, urlsplit

import pytest

import storage as st
from scripts.search_accuracy import load_cases, regressions, summarize
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_meals import conn
from tests.test_search_rules import deadlines
from tests.test_search_typo_browser import context_for, seed
from tests.test_travel_reminders import filing
from tests.test_work_channels_browser import live_app

PRIVATE = "TF-2610-9999"
PROBES = ("open inbox", "manage users", PRIVATE, "Cobalt retreat")
FORBIDDEN = {"/admin/users", "/documents/intake", "/travel/f/" + PRIVATE}


@pytest.fixture
def cases(deadlines):
    ids = {key: seed(deadlines, name, key + "@example.test")
           for key, name in (("mira", "Mira Luntian"), ("paolo", "Paolo Silangan"))}
    owner = st.get_admin_user(deadlines, "admin@test.local")["id"]
    filing(deadlines, owner, ref_code=PRIVATE, act_title="Cobalt retreat")
    rows = load_cases()
    for row in rows:
        row["url"] = row["target"].format(**ids)
    return {row["query"]: row for row in rows}


def record(surface, cases, results, tmp_path):
    assert list(results) == [*cases, *PROBES]
    ranks = {}
    with (tmp_path / f"{surface}.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["query", "target", "rank", "first"])
        for query, links in results.items():
            assert not FORBIDDEN.intersection(urlsplit(url).path for url in links), query
            if query in cases:
                target = cases[query]["url"]
                ranks[query] = links.index(target) + 1 if target in links else 0
                writer.writerow([query, cases[query]["target"], ranks[query], links[0] if links else ""])
    print(surface, summarize(list(ranks.values())))
    losses = regressions(surface, list(cases.values()), ranks)
    assert not losses, losses


def test_scoring_does_not_hide_losses_behind_other_improvements():
    rows = [{"query": q, "mobile": n} for q, n in zip("abcd", [1, 2, 0, 4])]
    ranks = {"a": 0, "b": 3, "c": 1, "d": 1}
    assert summarize(list(ranks.values())) == {"first": 2, "top3": 3, "missing": 1, "total": 4}
    assert regressions("mobile", rows, ranks) == ["a (1 → missing)", "b (2 → 3)"]
    with pytest.raises(ValueError, match="Incomplete"):
        regressions("mobile", rows, {"a": 1})


def test_accuracy_full(cases, viewer, tmp_path):
    # A typo in an expected page path should fail even if the query has no hits.
    pages = {row["url"] for row in viewer.get("/search").context["results"]}
    assert all(c["url"] in pages or c["url"].startswith(("/people/", "/travel/f/"))
               for c in cases.values())
    results = {}
    for query in [*cases, *PROBES]:
        response = viewer.get("/search", params={"q": query})
        assert response.status_code == 200
        ctx = response.context
        assert not ctx["limited"] and not ctx["partial"], query
        rows = [r for group in ctx["groups"].values() for r in group] + ctx["close_results"]
        results[query] = [r["url"] for r in rows]
        assert "Cobalt retreat" not in [r["title"] for r in rows]
    record("full", cases, results, tmp_path)


def test_accuracy_mobile(cases, grid_browser, deadlines, app_mod, monkeypatch, tmp_path):
    results, calls, errors = {}, [], []
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, deadlines, base, has_touch=True, service_workers="block")
        try:
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/api/ai/**", lambda r: (errors.append("Unexpected AI request"), r.abort()))
            page.on("response", lambda r: calls.append(r) if urlsplit(r.url).path == "/api/search" else None)
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            field = page.locator("#cmdkInput")
            box = page.locator("#cmdkResults")
            for query in [*cases, *PROBES]:
                field.fill(query)
                page.wait_for_function("!document.querySelector('#cmdkResults .palette-loading')",
                                       timeout=15000)
                assert not box.locator(".palette-error").count(), query
                assert len(calls) == len(results) + 1, query
                response = calls[-1]
                assert response.ok and not response.headers.get("x-search-status"), query
                assert parse_qs(urlsplit(response.url).query)["q"] == [query]
                assert "Cobalt retreat" not in box.inner_text()
                links = box.locator('a[role="option"]').evaluate_all(
                    '(nodes) => nodes.map(a => a.hasAttribute("data-ask") ? "Ask" : a.getAttribute("href"))')
                results[query] = links
            assert not errors
        finally:
            context.close()
    record("mobile", cases, results, tmp_path)
