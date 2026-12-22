"""The same navigation examples run against live search and the native fallback."""
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect

import search_sources
import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


# Only public navigation labels and invented commands, never recorded queries.
DESTINATIONS = {
    "Show me event evaluations": "/reports?type=2",
    "patingin ng mga marka ng bawat team": "/dashboard/teams",
    "pakikilahok sa survey": "/dashboard/participation",
    "How have scores changed over time?": "/dashboard/trends",
    "sino ang naka-onsite ngayong araw?": "/work-arrangement/day",
    "my remaining wellness hours": "/wellness",
    "mag-apply ng wellness": "/wellness/apply",
    "kailan bakante ang conference room?": "/rooms",
    "my reserved rooms": "/rooms/mine",
    "mag order ng pagkain": "/meals/new",
    "Nasaan ang mga food orders ko?": "/meals/mine",
    "Show me my pending papers": "/documents/actions",
    "patingin po ng mga dokumento ko": "/documents/actions",
    "docs na kailangan kong suriin": "/documents/actions",
    "Which assignments are assigned to me?": "/documents/actions?view=work",
    "mga gawaing itinalaga sa akin": "/documents/actions?view=work",
    "Anong tasks ang dapat kong tapusin?": "/documents/actions?view=work",
    "my next meeting": "/calendar",
    "ipakita ang susunod na pagpupulong": "/calendar",
    "May meeting ba ako mamaya?": "/calendar",
    "how do I order stationery?": "/supplies",
    "saan pwedeng humingi ng kagamitan sa tanggapan?": "/supplies",
    "paano magrequest ng office supplies?": "/supplies",
    "my tasks": "/documents/actions?view=work",
    "Open my tasks": "/documents/actions?view=work",
    "my to-do list": "/documents/actions?view=work",
    "my to do list": "/documents/actions?view=work",
    "my todo list": "/documents/actions?view=work",
    "Open my to-do list": "/documents/actions?view=work",
    "Go to my todo": "/documents/actions?view=work",
    "to-do list": "/documents/actions?view=work",
    "Go to   my calendar": "/calendar",
    "open my room bookings": "/rooms/mine",
    "Open my travel claims": "/travel",
    "Buksan ang mga dokumento ko": "/documents/actions",
    "buksan ang kalendaryo": "/calendar",
    "buksan ang mga gawain ko": "/documents/actions?view=work",
    "who is onsite": "/work-arrangement/day",
    "Who is onsite?": "/work-arrangement/day",
    "Who’s in the office?": "/work-arrangement/day",
    "who is working from home": "/work-arrangement/day",
    "Who’s working from home?": "/work-arrangement/day",
    "Who is WFH?": "/work-arrangement/day",
    "is the conference room free?": "/rooms",
    "Is the conference room available": "/rooms",
    "My schedule ?": "/calendar",
    # The benchmark stays frozen. Guard the new matches independently here.
    "pending docs ko": "/documents/actions",
    "i-track ang dokumento": "/documents",
    "ano ang mga gawain ko?": "/documents/actions?view=work",
    "mga naka-assign sa akin": "/documents/actions?view=work",
    "sino ang nasa opisina ngayon?": "/work-arrangement/day",
    "ilang wellness hours ko?": "/wellness",
    "meeting ko bukas": "/calendar",
    "profile ko": "/me",
    "paano mag file ng travel claim?": "/travel",
    "mag request ng supplies": "/supplies",
    "ulat ng activities": "/reports?type=2",
    # Additional phrasings outside the scored set.
    "Ipakita po ang mga pending docs ko": "/documents/actions",
    "PAKITA  ANG   DOCS KO": "/documents/actions",
    "Itrack ang mga dokumento": "/documents",
    "i track ang document": "/documents",
    "mga nakaassign sa akin": "/documents/actions?view=work",
    "ipakita ang tasks na naka assign sa akin": "/documents/actions?view=work",
    "buksan po ang profile ko": "/me",
    "ilang oras ang natitira sa wellness ko?": "/wellness",
    "mga pulong ko ngayon": "/calendar",
    "pakita po ang mga meeting ko bukas": "/calendar",
    "sino ang onsite ngayon?": "/work-arrangement/day",
    "mag-request ng office supplies": "/supplies",
    "magrequest ng supplies": "/supplies",
    "paano mag-file ng travel reimbursement?": "/travel",
    "ulat ng mga aktibidad": "/reports?type=2",
    "ipakita ang office calendar": "/calendar",
    "mag-book ng room": "/rooms",
    "mag-request ng pagkain": "/meals/new",
    "magfile ng wellness": "/wellness/apply",
    "mag-file ng AWA": "/work-arrangement/file",
    "naka-WFH": "/work-arrangement/day",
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
        ("team ratings", {"category": "people"}),
        ("my booked rooms", {"scope": "css"}),
        ("onsite staff", {"scope": "css"}),
        ("submit a meal request", {"category": "documents"}),
        ("sino naka WFH bukas?", {}),
        ("wellness hours left for Mira", {}),
        ("how are ratings changing over time for Paolo?", {}),
        ("free conference room slots at 3 pm", {}),
        ("my meal orders MR-101", {}),
        ("show me my pending papers", {"scope": "css"}),
        ("upcoming meetings", {"category": "people"}),
        ("my unfinished tasks", {"category": "documents"}),
        ("saan pwedeng humingi ng papel at panulat?", {"category": "help"}),
        ("open my tasks", {"scope": "css"}),
        ("who is working from home", {"scope": "css"}),
        ("is the conference room free?", {"category": "people"}),
        ("who is working from home tomorrow?", {}),
        ("is the conference room free at 3 pm?", {}),
        ("my to-do list", {"scope": "css"}),
        ("my todo list", {"category": "documents"}),
        ("open my to-do list for Friday", {}),
        ("open my tasks", {"category": "documents"}),
        ("open inbox", {}),
        ("ipakita po ang inbox", {}),
        ("ipakita ang mga gawain ko", {"scope": "css"}),
        ("mga naka-assign sa akin", {"category": "people"}),
        ("pakita ang buksan ang mga gawain ko", {}),
        ("mga naka-assign sa akin ni Mira", {}),
        ("i-track ang dokumento DOC-123", {}),
        ("sino ang nasa opisina bukas?", {}),
        ("meeting ko bukas sa Manila", {}),
        ("ilang wellness hours ni Mira?", {}),
        ("open my tas", {}),
        ("open my tasks for Friday", {}),
        ("open open my tasks", {}),
        ("show open my paperwork", {}),
        ("patingin ng docs ko DOC-123", {}),
        ("upcoming meetings with Mira", {}),
        ("tasks assigned to me by Paolo", {}),
        ("saan mag-request ng supplies para sa Cebu?", {}),
    ]:
        page = viewer.get("/search", params={"q": query, **constraints})
        assert not page.context["groups"].get("Best match")
        assert not any(r["url"] in ("/documents/actions?view=work", "/documents/intake")
                       for r in page.context["results"])


def test_css_reporting_scope_and_partial_page_title(viewer):
    reports = viewer.get("/search", params={"scope": "css", "q": "ratings ng bawat team"}).context
    assert reports["groups"]["Best match"][0]["url"] == "/dashboard/teams"
    assert all(item["mod"] == "css" for item in reports["results"])
    # The home page also mentions wellness. Favor the page title, without
    # labeling a fragment as an exact match.
    partial = viewer.get("/search", params={"q": "wellnes", "category": "pages"}).context
    assert partial["results"][0]["url"] == "/wellness"
    assert "Best match" not in partial["groups"]


def test_document_alias_typo_stays_a_suggestion_in_scope(viewer):
    params = {"q": "my documetns", "category": "pages"}
    full = viewer.get("/search", params=params).context
    assert "Best match" not in full["groups"]
    first = full["close_results"][0]
    assert (first["url"], first["match"]) == ("/documents/actions", "close")
    assert viewer.get("/search", params={**params, "scope": "css"}).context["hits"] == 0
    assert viewer.get("/search", params={**params, "category": "documents"}).context["hits"] == 0
    exact = viewer.get("/search", params={"q": "show my pending paperwork"}).context
    assert exact["groups"]["Best match"][0]["url"] == "/documents/actions"
    assert not any(r["url"] == "/documents/actions" for r in exact["close_results"])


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
            for query in ("ipakita po ang inbox", "sino ang nasa opisina bukas?",
                          "i-track ang dokumento DOC-123", "profile ko ni Mira",
                          "patingin ng docs ko DOC-123", "tasks assigned to me by Paolo",
                          "upcoming meetings with Mira", "show open my paperwork"):
                assert not page.evaluate("q => CSSSearch.search(q).length", query), query
            assert not page.evaluate("CSSSearch.search('pending docs ko', 'css').length")
            assert page.evaluate("CSSSearch.search('ulat ng activities', 'css')[0].url") == "/reports?type=2"
            for name, query in (("documents", "mga papeles na naghihintay sa akin"),
                                ("work", "tasks assigned to me"),
                                ("calendar", "May meetings ba ako today?"),
                                ("supplies", "Saan magre-request ng office supplies?")):
                with page.expect_response("**/api/search?**") as lookup:
                    field.fill(query)
                assert parse_qs(urlsplit(lookup.value.url).query)["q"] == [query]
                expect(results.locator(".palette-loading")).to_have_count(0)
                expect(selected).to_have_attribute("href", {
                    "documents": "/documents/actions", "work": "/documents/actions?view=work",
                    "calendar": "/calendar", "supplies": "/supplies",
                }[name])
                if query.endswith("?"):
                    expect(results.locator("a[data-ask]")).to_contain_text(query)
                page.screenshot(path=tmp_path / f"phrases-{name}.png")
            field.fill("Who is onsite tomorrow?")
            expect(selected).to_have_attribute("data-ask", "")
            with page.expect_response("**/api/search?**"):
                field.fill("Who is onsite?")
            expect(selected).to_have_attribute("href", "/work-arrangement/day")
            expect(results.locator("[data-ask]")).to_have_count(1)
            page.screenshot(path=str(tmp_path / "search-onsite.png"))
            field.press("Enter")
            expect(page).to_have_url(base + "/work-arrangement/day")
            page.locator("#navSearchBtn").tap()
            with page.expect_response("**/api/search?**"):
                field.fill("my to-do list")
            expect(selected).to_have_attribute("href", "/documents/actions?view=work")
            expect(selected.locator(".pi-title")).to_have_text("My work")
            page.screenshot(path=tmp_path / "search-todo.png")
            field.press("Enter")
            expect(page).to_have_url(base + "/documents/actions?view=work")
            expect(page.locator('[data-tour="documents-work-views"] [aria-current="page"]')).to_have_text(
                "Needs my action")
            assert not asked
        finally:
            context.close()
            conn.close()


def test_phone_reports_attendance_and_bookings(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda route: (asked.append(route.request.url), route.abort()))
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            selected = results.locator("a[aria-selected=true]")
            assert page.evaluate("CSSSearch.search('team ratings','css')[0].url") == "/dashboard/teams"
            assert not page.evaluate("CSSSearch.search('onsite staff','css').length")
            for name, query, target in [
                ("ratings", "Ratings ng bawat team", "/dashboard/teams"),
                ("roster", "Sino naka WFH today?", "/work-arrangement/day"),
                ("balance", "Natitirang oras ng pahinga", "/wellness"),
                ("apply", "Mag-apply ng wellness break", "/wellness/apply"),
                ("slots", "Free conference room slots", "/rooms"),
                ("bookings", "My booked rooms", "/rooms/mine"),
                ("new", "Humiling ng pagkain", "/meals/new"),
                ("history", "Nasaan ang meal requests ko?", "/meals/mine"),
            ]:
                with page.expect_response("**/api/search?**") as lookup:
                    field.fill(query)
                assert parse_qs(urlsplit(lookup.value.url).query)["q"] == [query]
                expect(results.locator(".palette-loading")).to_have_count(0)
                expect(selected).to_have_attribute("href", target)
                if query.endswith("?"):
                    expect(results.locator("a[data-ask]")).to_contain_text(query)
                page.screenshot(path=tmp_path / f"services-{name}.png")
            field.press("Enter")
            expect(page).to_have_url(base + "/meals/mine")
            page.locator("#navSearchBtn").tap()
            for query in ("Sino naka WFH bukas?", "Is the conference room free at 3 pm?"):
                field.fill(query)
                expect(selected).to_have_attribute("data-ask", "")
            assert not asked
        finally:
            context.close()
            conn.close()


def test_phone_roster_and_room_questions(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda route: (asked.append(route.request.url), route.abort()))
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            selected = results.locator("a[aria-selected=true]")
            for query, qualified, name in [
                ("who is working from home", "Who is working from home tomorrow?", "roster"),
                ("is the conference room free?", "Is the conference room free at 3 pm?", "room"),
            ]:
                page.goto(base + "/")
                page.locator("#navSearchBtn").tap()
                with page.expect_response("**/api/search?**") as lookup:
                    field.fill(query)
                assert parse_qs(urlsplit(lookup.value.url).query)["q"] == [query]
                expect(results.locator(".palette-loading")).to_have_count(0)
                expect(selected).to_have_attribute("href", DESTINATIONS[query])
                expect(results.locator("a[data-ask]")).to_contain_text(query)
                page.screenshot(path=tmp_path / f"search-{name}.png")
                field.press("ArrowDown")
                expect(selected).to_have_attribute("data-ask", "")
                field.press("ArrowUp")
                field.press("Enter")
                expect(page).to_have_url(base + DESTINATIONS[query])
                page.locator("#navSearchBtn").tap()
                field.fill(qualified)
                expect(selected).to_have_attribute("data-ask", "")
                expect(selected).to_contain_text(qualified)
            assert not asked
        finally:
            context.close()
            conn.close()


def test_taglish_home_keeps_original_query_and_ask_option(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            asked = []
            page.route("**/api/ai/**", lambda route: (asked.append(route.request.url), route.abort()))
            page.goto(base + "/")
            home = page.locator(".oc-search")
            field = home.locator(".gsearch-input")
            query = "Ilang wellness hours ko?"
            with page.expect_response("**/api/search?**") as lookup:
                field.fill(query)
            assert parse_qs(urlsplit(lookup.value.url).query)["q"] == [query]
            expect(home.locator("a[aria-selected=true]")).to_have_attribute("href", "/wellness")
            expect(home.locator("a[data-ask]")).to_contain_text(query)
            page.screenshot(path=str(tmp_path / "taglish-home.png"))
            field.press("Enter")
            expect(page).to_have_url(base + "/wellness")
            assert not asked
        finally:
            context.close()
            conn.close()
