"""Unscored challenges. Ambiguity should never earn a first-choice point."""
import documents
import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_meals import conn
from tests.test_search_page_intent import _fill_search, _open_palette
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


AMBIGUOUS = (
    "Which papers that need my review are due tomorrow?",
    "Gaano pa karaming oras ng pahinga ang natitira kay Ana?",
    "Check kung sino ang pumasok sa opisina noong Lunes",
    "Tingnan kung sino ang naka WFH bukas",
    "Do I file or check my work arrangement?",
    "Track a document or request supplies",
    "My meal orders and room bookings",
    "What's due today or tomorrow?",
    "Which claims are due today for Bea?",
    "Mga tasks na due ngayon sa team A",
    "Pa-track ng document para kay Noel",
    "Show me our reports and survey ratings",
    "Compare survey ratings for team A",
    "My unused wellness hours, for Pia",
    "Which documents do I need to act on by the end of Friday?",
    "Document actions due tomorrow, for Paolo",
    "Sa mga docs ko, ano ang due bukas o ngayon?",
    "Am I on site or working from home next week?",
    "Who is on site or working from home this week?",
    "My shared tasks or my room bookings",
    "My shared tasks in Cebu",
    "Review my documents by the end of today REF-448",
    "How many unused wellness hours did I have last week?",
    "Do not open the work schedule for this week",
)


def test_no_false_best_match_or_restricted_document(viewer, conn, grid_browser, app_mod, monkeypatch):
    st.set_setting(conn, "documents.enabled", "1")
    owner = st.get_admin_user(conn, "admin@test.local")
    hidden = documents.register(conn, owner, {"type": "memo", "subject": "Sealed orchard instruction"})
    conn.execute("UPDATE document SET visibility='restricted' WHERE id=?", (hidden["id"],))
    conn.commit()
    path = f"/documents/{hidden['id']}"
    queries = (*AMBIGUOUS, hidden["number"], hidden["subject"])
    for query in queries:
        response = viewer.get("/search", params={"q": query})
        assert response.status_code == 200
        ctx = response.context
        assert not ctx["limited"] and not ctx["partial"]
        assert not ctx["groups"].get("Best match"), query
        assert path not in [row["url"] for row in ctx["results"] + ctx["close_results"]]
        if query == hidden["number"]:
            assert hidden["subject"] not in response.text

    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, has_touch=True, service_workers="block")
        try:
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/api/ai/**", lambda r: (errors.append("Unexpected AI request"), r.abort()))
            page.goto(base + "/")
            _open_palette(page)
            field = page.locator("#cmdkInput")
            box = page.locator("#cmdkResults")
            for query in queries:
                _fill_search(page, field, query)
                page.wait_for_function("!document.querySelector('#cmdkResults .palette-loading')")
                assert not box.locator(".palette-error, .search-best").count(), query
                assert not box.locator(f'a[href="{path}"]').count()
                if query == hidden["number"]:
                    assert hidden["subject"] not in box.inner_text()
            assert not errors
        finally:
            context.close()
