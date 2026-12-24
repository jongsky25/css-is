"""Synthetic requests. Exact records still require the original source permissions."""
from datetime import date

import pytest
from playwright.sync_api import expect

import documents
import search_intents
import search_lookups
import search_rules
import search_typo
import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_meals import conn
from tests.test_search_rules import deadlines
from tests.test_search_typo_browser import context_for, seed
from tests.test_travel_reminders import filing
from tests.test_work_channels_browser import live_app


@pytest.mark.parametrize("query", [
    "Track BLHSD-OUT-2024-000054 and BLHSD-OUT-2024-000056",
    "Check TF-2610-0003 or TF-2610-0004",
    "Where is TF-2610-0004 for Carlo?",
    "Track BLHSD-IN-2026-000001 tomorrow",
    "Document no. BLHSD-IN-2026-000001 for Pia",
    "Pakibuksan ang BLHSD-OUT-2024-000054 or BLHSD-OUT-2024-000055",
    "Track BLHSD-IN-2026-000001-A",
    "Check TF-2610-000",
    "Find unofficial-TF-2610-0004",
    "Find TF-2610-0004.1",
    "Claim BLHSD-OUT-2026-000002",
    "Please open TF-2610-0004 in Cebu",
    "do not open TF-2610-0004",
    "Please " * 20 + "TF-2610-0004",
])
def test_no_partial_or_conflicting_reference(query):
    assert search_lookups.parse(query.lower()) is None


@pytest.mark.parametrize("query", [
    "My travel claim for next week",
    "Travel reimbursement due today or tomorrow",
    "Which travel claim is due today for Mila?",
    "Which travel claims are due at 4 pm tomorrow?",
    "Which claim is due tomorrow TF-2610-0003?",
    "Mga kahilingan ko na due bukas",
    "Travel claims due next week in Iloilo",
    "Do I have a wellness claim due today?",
    "What travel claim was submitted today?",
    "What travel claim is due 2026-10-20?",
    "What claims come due by the end of Friday?",
    "My claims due by the end of today, or tomorrow?",
    "My travel claims due tomorrow, in Cebu",
    "My travel claims, due today for Bea",
    "May kailangan ba akong ihabol na travel claim bukas para kay Mila?",
    "May kailangan ba akong ihabol na travel claim?",
])
def test_unsupported_deadline_stays_literal(query):
    assert search_rules.resolve(query, date(2026, 10, 20), "all", None) is None


def test_travel_title_prefers_an_exact_leading_article():
    lookup = search_lookups.parse("travel filing for the north forum")
    short = {"title": "North Forum"}
    full = {"title": "The North Forum"}
    assert list(lookup.select([short, full])) == [short, {**full, "exact_lookup": True}]
    assert list(lookup.select([short])) == [{**short, "exact_lookup": True}]
    assert search_lookups.parse("travel claim for the forum").text == "the forum"


def test_scoped_exact_requests_and_permission_changes(viewer, deadlines):
    st.set_setting(deadlines, "documents.enabled", "1")
    owner = st.get_admin_user(deadlines, "admin@test.local")
    doc = documents.register(deadlines, owner, {"type": "memo", "subject": "Survey circular"})
    number = doc["number"]
    filing(deadlines, owner["id"], ref_code="TF-2610-9123", act_title="Private session")
    # A visible subject containing the number must never stand in for the real document.
    other = documents.register(deadlines, owner, {"type": "memo", "subject": "Regarding " + number})
    deadlines.execute("UPDATE document SET visibility='bureau', verification='verified' WHERE id IN (?,?)",
                      (doc["id"], other["id"]))
    deadlines.commit()

    def hits(q, **params):
        response = viewer.get("/api/search", params={"q": q, **params})
        assert response.status_code == 200 and "X-Search-Status" not in response.headers
        return response.json()

    query = f"Pa-track po ng {number}?"
    row, = hits(query, category="documents")
    assert hits(f"Document no. {number}") == [row]
    assert hits(f"Pakibuksan ang {number}") == [row]
    assert row["exact_lookup"] and row["url"] == f"/documents/{doc['id']}"
    assert not hits(query, category="travel")
    assert not hits(query, scope="css")
    assert not hits("Patingin po ng travel claim TF-2610-9123")
    assert not hits("Find my claim TF-2610-0003", category="people")
    assert not hits("Check claim TF-2610-0003", scope="css")
    assert hits("Check my claim TF-2610-0003", category="travel")[0]["title"] == "Coastal survey"
    deadlines.execute("UPDATE document SET visibility='restricted' WHERE id=?", (doc["id"],))
    deadlines.commit()
    assert not hits(query)
    assert not hits(f"Document no. {number}")
    assert not hits(f"Pakibuksan ang {number}")
    assert "Survey circular" not in viewer.get("/search", params={"q": query}).text
    st.set_setting(deadlines, "travel.enabled", "0")
    assert not hits("Check claim TF-2610-0003")


def test_personal_deadline_filter_and_dates(viewer, deadlines):
    for query, period, code in [
        ("Do I have a claim with a deadline today?", "today", "0003"),
        ("Anong travel claim ko ang due bukas?", "tomorrow", "0004"),
        ("Which travel reimbursement is due next week?", "next week", "0006"),
    ]:
        response = viewer.get("/api/search", params={"q": query, "category": "travel"})
        assert response.headers["X-Search-Filter"].startswith(f"Due {period} (")
        row, = response.json()
        assert row["reference"] == "TF-2610-" + code
        for params in ({"scope": "css"}, {"category": "people"}):
            assert "X-Search-Filter" not in viewer.get("/api/search", params={"q": query, **params}).headers


def test_phrase_spelling_is_only_a_suggestion(viewer):
    query = "survey ratngs by team"
    response = viewer.get("/search", params={"q": query, "category": "pages"})
    assert "Best match" not in response.context["groups"]
    first = response.context["close_results"][0]
    assert first["url"] == "/dashboard/teams" and first["match"] == "close"
    assert not viewer.get("/api/search", params={"q": query, "category": "people", "suggest": 1}).json()
    for unsupported in ("ratngs", "survye ratngs", "survey ratngs 2025", "TF-2610-0004 ratngs"):
        assert search_typo.corrected_navigation(unsupported, search_intents.VOCABULARY) is None


def test_conversational_queries_live_and_full(viewer, deadlines, grid_browser, app_mod, monkeypatch):
    uid = seed(deadlines, "Mariel Gubat", "mg@example.test")
    viewer_id = st.get_admin_user(deadlines, "viewer@test.local")["id"]
    filing(deadlines, viewer_id, ref_code="TF-2610-7024", act_title="North District Conference", deadline_date=None)
    cases = {
        "Which papers do I need to review by the end of today?": "/documents/actions?deadline=today",
        "Which papers are due for my review this week?": "/documents/actions?deadline=week",
        "May kailangan ba akong ihabol na claim bukas?": "/travel/f/TF-2610-0004",
        "Sa mga docs ko, ano ang due bukas?": "/documents/actions?deadline=tomorrow",
        "How many unused wellness hours do I have?": "/wellness",
        "Saan masusundan ang usad ng dokumento?": "/documents",
        "Which of our shared tasks are still open on my end?": "/documents/actions?view=work",
        "Compare our survey ratings across teams": "/dashboard/teams",
        "Am I on site or working from home this week?": "/work-arrangement",
        "Hanapin si Mariel Gubat": f"/people/{uid}",
        "Find the staff profile for Mariel Gubat": f"/people/{uid}",
        "Travel filing for the North District Conference": "/travel/f/TF-2610-7024",
        "Yung travel claim para sa North District Conference": "/travel/f/TF-2610-7024",
        "I need to order supplies for the office": "/supplies",
        "I need to turn in my work schedule": "/work-arrangement/file",
        "What travel claim do I need to turn in next week?": "/travel/f/TF-2610-0006",
        "Patingin po ng survey ratings kada team": "/dashboard/teams",
        "How have our ratings changed over time?": "/dashboard/trends",
        "My shared assignments that I need to do": "/documents/actions?view=work",
        "What is my work setup this week?": "/work-arrangement",
        "Find Mariel Gubat’s staff profile": f"/people/{uid}",
        "Nasaan na ang travel claim TF-2610-0003?": "/travel/f/TF-2610-0003",
        "Which of my travel claims is due tomorrow?": "/travel/f/TF-2610-0004",
        "May deadline ba ang travel claim ko sa susunod na linggo?": "/travel/f/TF-2610-0006",
    }
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, deadlines, base, has_touch=True, service_workers="block")
        page = context.new_page()
        asked = []
        page.route("**/api/ai/**", lambda r: (asked.append(True), r.abort()))
        try:
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            field = page.locator("#cmdkInput")
            box = page.locator("#cmdkResults")
            for query, url in cases.items():
                result = viewer.get("/search", params={"q": query}).context
                assert next(iter(result["groups"].values()))[0]["url"] == url, query
                # Dispatch Enter in the same turn as input so even a slow CI
                # worker exercises the pre-response selection deterministically.
                field.evaluate("""(input, query) => {
                    input.value = query;
                    input.dispatchEvent(new Event("input", {bubbles: true}));
                    if (query.includes("TF-") || query.includes("due tomorrow")) {
                        input.dispatchEvent(new KeyboardEvent("keydown", {
                            key: "Enter", bubbles: true, cancelable: true
                        }));
                    }
                }""", query)
                expect(box.locator(".palette-loading")).to_have_count(0)
                expect(box.locator('a[aria-selected="true"]')).to_have_attribute("href", url)
                if result["filter_message"]:
                    expect(box.locator("[data-ask]")).to_have_count(0)
            assert not asked
        finally:
            context.close()
