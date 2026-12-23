"""Exercise both search interfaces against a fixed, synthetic staff account."""
import csv
import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit

import pytest

import documents
import storage as st
from scripts.search_accuracy import (
    EXTENDED, SUITES, combine, load_cases, read_rows, regressions, report_name, summarize,
)
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_meals import conn
from tests.test_search_rules import deadlines
from tests.test_search_typo_browser import context_for, seed
from tests.test_travel_reminders import filing
from tests.test_work_channels_browser import live_app

PRIVATE = "TF-2610-9999"
PROBES = ("open inbox", "manage users", PRIVATE, "Cobalt retreat")
FORBIDDEN = {"/admin/users", "/documents/intake", "/travel/f/" + PRIVATE}


def seed_documents(conn, direction, year):
    # Exercise real registry references in both directions on a fixed Manila day.
    st.set_setting(conn, "documents.enabled", "1")
    viewer = st.get_admin_user(conn, "viewer@test.local")
    ids = {}
    for n in range(1, 6):
        doc = documents.register(conn, viewer, {
            "type": "request", "direction": direction, "subject": f"District correspondence {n}",
        }, now=datetime(year, 10, 20, tzinfo=timezone.utc))
        assert doc["number"] == f"BLHSD-{direction}-{year}-{n:06d}"
        ids[f"doc{n}"] = doc["id"]
    return ids


@pytest.fixture(params=SUITES)
def suite(request):
    # Give each set its own account/database and search rate limit.
    return request.param


@pytest.fixture
def cases(deadlines, suite):
    ids = {key: seed(deadlines, name, key + "@example.test")
           for key, name in (("mira", "Mira Luntian"), ("paolo", "Paolo Silangan"))}
    owner = st.get_admin_user(deadlines, "admin@test.local")["id"]
    filing(deadlines, owner, ref_code=PRIVATE, act_title="Cobalt retreat")
    if suite == "fresh" or suite.startswith("round"):
        if suite == "fresh":
            people = {"bea": "Bea Del Rosario", "joel": "Joel De Leon",
                      "iris": "Iris Rivera", "toni": "Toni Rivera"}
            start = 101
            titles = ("Office calendar orientation", "Travel expenses briefing",
                      "Conference room inspection")
        elif suite == "round2":
            people = {"ana": "Ana Dela Cruz", "rico": "Rico Del Mundo",
                      "nina": "Nina San Juan", "cora": "Cora Lim"}
            start = 121
            titles = ("Budget coordination meeting", "Regional planning workshop")
        elif suite == "round3":
            people = {"mila": "Mila De Los Santos", "lara": "Lara Reyes",
                      "ben": "Ben San Pedro", "rene": "Rene Valdez"}
            start = 141
            titles = ("Coordination briefing", "Workshop on office supplies")
        elif suite == "round4":
            people = {"lea": "Lea De La Rosa", "rina": "Rina Lim",
                      "dan": "Dan Del Valle", "noel": "Noel Silva"}
            start = 161
            titles = ("Planning seminar", "Office equipment briefing")
        elif suite == "round5":
            people = {"rosa": "Rosa De Guzman", "nico": "Nico Vergara",
                      "elsa": "Elsa San Miguel", "jun": "Jun Bautista"}
            start = 181
            titles = ("Regional budget forum", "Field operations planning")
        elif suite == "round6":
            people = {"celine": "Celine Delos Reyes", "raul": "Raul Cortez",
                      "pilar": "Pilar De Castro", "anton": "Anton Luna"}
            start = 201
            titles = ("Field visits workshop", "Operations review seminar")
        elif suite == "round7":
            people = {"marco": "Marco Delos Santos", "lina": "Lina Padilla",
                      "celia": "Celia De Vera", "ariel": "Ariel Ramos"}
            start = 221
            titles = ("Planning coordination day", "Budget review session")
        elif suite == "round8":
            people = {"nina": "Nina Delas Alas", "tom": "Tom Diaz",
                      "luis": "Luis De Ocampo", "belen": "Belen Flores"}
            start = 241
            titles = ("School visits briefing", "Curriculum planning session")
        elif suite == "round9":
            people = {"emma": "Emma Delos Cruz", "nora": "Nora Pascual",
                      "leo": "Leo De Jesus", "daniel": "Daniel Mendoza"}
            start = 261
            titles = ("Math training seminar", "School leadership forum")
        elif suite == "round10a":
            people = {"amado": "Amado Valdez", "grace": "Grace Delos Angeles",
                      "noel": "Noel San Diego", "jasmin": "Jasmin Mercado", "pia": "Pia De Torres"}
            start = 281
            titles = ("Faculty orientation", "Science visit", "Regional health council visit", "North district forum")
            ids.update(seed_documents(deadlines, "IN", 2026))
        elif suite == "round10b":
            people = {"gloria": "Gloria De Castro", "ben": "Ben Del Mundo",
                      "karla": "Karla David", "rene": "Rene De Los Rios", "clara": "Clara Flores"}
            start = 301
            titles = ("Clinic outreach", "Arts workshop", "Library site walk", "Quarterly planning retreat")
            ids.update(seed_documents(deadlines, "OUT", 2026))
        elif suite == "round11a":
            people = {"diego": "Diego Serrano", "alma": "Alma Dela Peña", "leon": "Leon De Guzman",
                      "mila": "Mila Robles", "pat": "Patricia Velasco"}
            start = 321
            titles = ("Reading camp", "City council visit", "South division consultations", "Mountain school orientation")
            ids.update(seed_documents(deadlines, "IN", 2025))
        elif suite == "round11b":
            people = {"jessa": "Jessa Rivera", "lino": "Lino De Luna", "dulce": "Dulce Castillo",
                      "tess": "Tess Delos Angeles", "ramon": "Ramon Ponce"}
            start = 341
            titles = ("Art festival", "Barangay council session", "Health education fair", "Community partners meeting")
            ids.update(seed_documents(deadlines, "OUT", 2025))
        elif suite == "round12a":
            people = {'celina': 'Celina Cabrera', 'fidel': 'Fidel De Ramos', 'marco': 'Marco Salazar', 'ruth': 'Ruth Manalo', 'belen': 'Belen Lucero'}
            start = 401
            titles = ('Patient safety orientation', 'Campus partnership', 'Nutrition week meeting', 'Western region budget workshop')
            ids.update(seed_documents(deadlines, "IN", 2024))
        elif suite == "round12b":
            people = {'elena': 'Elena Aguilar', 'efren': 'Efren Del Fierro', 'dina': 'Dina Navarro', 'basilio': 'Basilio Perez', 'amalia': 'Amalia Villamor'}
            start = 421
            titles = ('Audit training week', 'Learning day', 'Central district planning', 'Canteen inspection visit')
            ids.update(seed_documents(deadlines, "OUT", 2024))
        elif suite == "round12c":
            people = {'olivia': 'Olivia Zamora', 'victor': 'Victor De Peralta', 'agnes': 'Agnes Espino', 'freddie': 'Freddie Rivas', 'nelia': 'Nelia Sison'}
            start = 441
            titles = ('Field seminar', 'Program forum', 'Volunteer appreciation day', 'Dental education workshop')
            ids.update(seed_documents(deadlines, "IN", 2023))
        else:
            raise ValueError(f"Missing search fixtures for {suite}")
        for key, name in people.items():
            ids[key] = seed(deadlines, name, key + "@example.test")
        viewer_id = st.get_admin_user(deadlines, "viewer@test.local")["id"]
        for number, title in enumerate(titles, start):
            filing(deadlines, viewer_id, ref_code=f"TF-2610-{number:04}", act_title=title)
    rows = load_cases(suite)
    for row in rows:
        row["url"] = row["target"].format(**ids)
    return {row["query"]: row for row in rows}


def record(surface, cases, results, tmp_path, suite):
    assert list(results) == [*cases, *PROBES]
    ranks = {}
    with (tmp_path / report_name(surface, suite)).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["query", "target", "rank", "first"])
        for query, links in results.items():
            assert not FORBIDDEN.intersection(urlsplit(url).path for url in links), query
            if query in cases:
                target = cases[query]["url"]
                ranks[query] = links.index(target) + 1 if target in links else 0
                writer.writerow([query, cases[query]["target"], ranks[query], links[0] if links else ""])
    print(suite, surface, summarize(list(ranks.values())))
    losses = regressions(surface, list(cases.values()), ranks)
    assert not losses, losses
    # A task assessment may mean individual performance, and office needs
    # may refer to services other than supplies. Preserve both as misses
    # until a safe destination exists, and guard every other first choice.
    ambiguous = {
        "round12b": "Nasaan ang mga resulta ng pagtatasa sa gawain?",
        "round12c": "mga kailangan sa opisina",
    }
    assert not {q: rank for q, rank in ranks.items() if rank != 1 and q != ambiguous.get(suite)}


def test_holdout_is_distinct_and_language_tasks_are_matched():
    def key(row):
        return re.sub(r"[\W_]+", "", row["query"].casefold())

    counts = {"development": 112, "holdout": 104, "pages": 24, "services": 33, "fresh": 104}
    seen = set()
    for name in SUITES:
        # Compare the frozen study designs. The later date-specific route
        # for one English query changes scoring, not its original task group.
        rows = read_rows(SUITES[name])
        queries = {key(r) for r in rows}
        assert len(queries) == len(rows) == counts.get(name, 100), name
        assert queries.isdisjoint(seen), name
        seen.update(queries)
        if name not in ("holdout", "fresh") and not name.startswith("round"):
            continue
        if name in EXTENDED:
            count = 25
            for group, size in (("Typo", 5), ("Name", 5), ("Claim", 4), ("Reference", 5), ("Deadline", 6)):
                assert sum(r["language"] == group for r in rows) == size
        else:
            count = 30 if name.startswith("round") else 28
        tasks = [[(r["area"], r["target"]) for r in rows if r["language"] == language]
                 for language in ("English", "Filipino", "Mixed")]
        assert len(tasks[0]) == count and tasks[0] == tasks[1] == tasks[2]


def test_reports_keep_holdout_and_development_separate(tmp_path):
    # A run of the entire module produces both sets in the same basetemp.
    for suite in SUITES:
        for surface in ("mobile", "full"):
            root = tmp_path / f"test_accuracy_{surface}_{suite}_0"
            root.mkdir()
            with (root / report_name(surface, suite)).open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["query", "target", "rank", "first"])
                for r in load_cases(suite):
                    writer.writerow([r["query"], r["target"], r[surface], ""])
    for suite in SUITES:
        rows, losses = combine(tmp_path, suite)
        assert not losses
        assert [r["query"] for r in rows] == [r["query"] for r in load_cases(suite)]


def test_scoring_does_not_hide_losses_behind_other_improvements():
    rows = [{"query": q, "mobile": n} for q, n in zip("abcd", [1, 2, 0, 4])]
    ranks = {"a": 0, "b": 3, "c": 1, "d": 1}
    assert summarize(list(ranks.values())) == {"first": 2, "top3": 3, "missing": 1, "total": 4}
    assert regressions("mobile", rows, ranks) == ["a (1 → missing)", "b (2 → 3)"]
    with pytest.raises(ValueError, match="Incomplete"):
        regressions("mobile", rows, {"a": 1})


def test_accuracy_full(cases, viewer, tmp_path, suite, app_mod):
    # A typo in an expected page path should fail even if the query has no hits.
    # The blank results page omits shortcuts that require a complete phrase.
    state = viewer.get("/search").context["request"].state
    pages = {row["url"] for row in app_mod.search_index_for(state.user, state.is_chief, state.records_access)}
    assert all(c["url"] in pages or c["url"].startswith(("/people/", "/travel/f/"))
               or re.fullmatch(r"/documents/\d+", c["url"])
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
    record("full", cases, results, tmp_path, suite)


def test_accuracy_mobile(cases, grid_browser, deadlines, app_mod, monkeypatch, tmp_path, suite):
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
    record("mobile", cases, results, tmp_path, suite)
