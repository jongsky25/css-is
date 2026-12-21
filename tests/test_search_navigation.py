"""Search-only vocabulary, permission changes, and phone interaction."""
from urllib.parse import parse_qs, urlsplit

import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_search_typo_browser import context_for
from tests.test_work_channels_browser import live_app


def test_inbox_access_follows_the_current_records_grant(viewer, app_mod):
    def destinations():
        return [it["url"] for it in viewer.get("/search?q=inbox").context["results"]]

    conn = st.connect(app_mod.DB)
    user = st.get_admin_user(conn, "viewer@test.local")
    url = "/documents/intake"
    grant = None
    try:
        assert url not in destinations()
        grant = conn.execute(
            "INSERT INTO document_role_grant(user_id,role,created_at) VALUES (?,'records','2026-12-01')",
            (user["id"],)).lastrowid
        conn.commit()
        assert destinations()[0] == url
        assert url in viewer.get("/").text
        conn.execute("UPDATE document_role_grant SET revoked_at='2026-12-02' WHERE id=?", (grant,))
        conn.commit()
        assert url not in destinations()
        assert url not in viewer.get("/").text
        assert all(row["url"] != url for row in viewer.get("/api/search?q=inbxo&suggest=1").json())
    finally:
        if grant:
            conn.execute("DELETE FROM document_role_grant WHERE id=?", (grant,))
            conn.commit()
        conn.close()


def test_native_aliases_and_css_scope(viewer):
    for phrase, target in [("My   desk", "/documents/actions"), ("document register", "/documents"),
                           ("tasks ko", "/documents/actions?view=work"), ("my room bookings", "/rooms/mine")]:
        page = viewer.get("/search", params={"q": phrase})
        assert page.context["results"][0]["url"] == target
        css = viewer.get("/search", params={"q": phrase, "scope": "css"})
        assert all(it["mod"] == "css" for it in css.context["results"])
        assert 'name="scope" value="css"' in css.text


def test_phone_destinations_and_long_document_title(grid_browser, app_mod, monkeypatch, tmp_path):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        page = context.new_page()
        asked = []
        page.route("**/api/ai/route", lambda route: (asked.append(True), route.fulfill(json={"kind": "fallback"})))
        title = "Annual planning meeting minutes for the next financial year"
        record = {"title": title, "url": "/documents", "hint": "DOC-2026-00123", "section": "Documents"}
        page.route("**/api/search?*", lambda route: route.fulfill(json=[record]))
        try:
            page.goto(base + "/")
            button = page.locator("#navSearchBtn")
            assert min(button.bounding_box()[key] for key in ("width", "height")) >= 44
            button.tap()
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            assert results.locator(".palette-group").first.text_content() == "Quick links"
            assert results.locator('a[href="/approvals"]').count() == 0
            assert results.locator('a[href="/documents/actions"]').count() == 1
            examples = {
                "/documents/actions": ["my desk", "For me", "my documents", "para sa akin", "docs",
                                       "documents for me", "my pending documents", "mga dokumento ko", "documents"],
                "/documents": ["register", "document register", "track document", "records", "hanapin ang dokumento",
                               "find a document", "search documents", "mga dokumento", "document records"],
                "/documents/actions?view=work": ["my tasks", "assigned tasks", "mga gawain ko", "work items",
                                                 "tasks ko", "my assignments", "my to do", "mga kailangan kong gawin", "my work"],
                "/rooms/mine": ["my room bookings", "booking ko", "my room reservations", "my bookings",
                                "room bookings", "mga booking ko"],
                "/rooms": ["book room", "reserve room", "mag book ng room", "book a room", "room availability",
                           "meeting room", "conference room", "magbook ng room", "magreserba ng silid"],
                "/wellness/apply": ["apply wellness", "mag file ng wellness", "file wellness", "take a break", "apply for a break"],
                "/wellness": ["wellness balance", "wellness hours", "wellness ko", "oras ng wellness", "my wellness break"],
                "/work-arrangement/file": ["file awa", "mag file ng awa", "file my awa", "change awa", "magfile ng awa"],
                "/work-arrangement": ["my awa", "awa status", "awa ko", "iskedyul ko sa trabaho", "my work arrangement"],
                "/work-arrangement/day": ["office attendance", "nasa opisina", "naka wfh"],
                "/calendar": ["my calendar", "kalendaryo", "iskedyul ko", "my schedule", "my meetings", "mga pulong", "office calendar"],
                "/travel": ["reimbursement", "travel reimbursement", "travel claims ko", "my claims",
                            "liquidation", "cash advance", "my travel claims", "per diem", "itinerary"],
                "/supplies": ["supply request", "request supplies", "office supplies", "stock", "mga gamit sa opisina", "supplies"],
                "/meals/new": ["order food", "request food", "mag request ng pagkain", "request meals"],
                "/meals/mine": ["my meals", "meal requests ko", "pagkain ko", "my meal requests"],
                "/office": ["office floor", "virtual room"],
                "/logbook": ["logbook", "log book"],
                "/advisories": ["advisories"],
                "/me": ["my profile", "rename"],
            }
            for target, queries in examples.items():
                for query in queries:
                    assert page.evaluate("q => CSSSearch.search(q)[0]?.url", query) == target, query
                    assert page.evaluate("q => CSSSearch.search(q, 'css').length", query) == 0, query
            page.screenshot(path=str(tmp_path / "phone-quick-links.png"))
            # Exercise Enter before the debounced lookup, even on slow browsers.
            page.clock.install(time="2026-10-20T06:00:00Z")
            page.clock.pause_at("2026-10-20T06:01:00Z")
            field.fill("May 2026")
            assert results.locator("a[data-ask]").count() == 0
            field.fill(title)
            field.press("Enter")
            assert not asked and not results.locator("a").count()
            page.clock.resume()
            results.locator(".pi-hint", has_text=record["hint"]).wait_for()
            assert results.locator('[aria-selected=true]').get_attribute("href") == "/documents"
            for width in (320, 390):
                page.set_viewport_size({"width": width, "height": 844})
                assert results.evaluate("el => el.scrollWidth <= el.clientWidth")
                assert results.locator(".pi-hint").evaluate("el => el.clientWidth > 0 && el.scrollWidth <= el.clientWidth")
            page.screenshot(path=str(tmp_path / "phone-search.png"))
            field.press("Enter")
            page.wait_for_url(base + "/documents")
            assert not asked
        finally:
            context.close()
            conn.close()


def test_failures_are_not_reported_as_empty(grid_browser, app_mod, monkeypatch):
    conn = st.connect(app_mod.DB)
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block")
        page = context.new_page()

        attempts = []

        def serve(route):
            query = parse_qs(urlsplit(route.request.url).query)["q"][0]
            attempts.append(query)
            if query == "failedword" and attempts.count(query) == 2:
                route.fulfill(json=[{"title": "Recovered record", "section": "Documents",
                                     "hint": "Sample", "url": "/documents/7"}])
            elif query in ("limitedword", "partialword"):
                route.fulfill(content_type="application/json", json=[], headers={"X-Search-Status": query[:-4]})
            elif query == "emptyword":
                route.fulfill(content_type="application/json", json=[])
            else:
                route.fulfill(status=503, body="Unavailable")

        page.route("**/api/search?*", serve)
        try:
            page.goto(base + "/")
            page.evaluate("""() => {
              window.emptyEvents = 0;
              window.addEventListener('csi:search-empty', () => window.emptyEvents++);
            }""")
            field = page.locator(".oc-search .gsearch-input")
            results = page.locator(".oc-search .gsearch-results")
            for query, message in [("calendar", "Couldn’t load"), ("failedword", "Couldn’t load"),
                                   ("limitedword", "Wait a minute"), ("partialword", "Some results")]:
                field.fill(query)
                results.locator(".palette-error", has_text=message).wait_for()
                retry = page.locator(".oc-search .search-recovery").get_by_text("Try again")
                if query == "limitedword":
                    assert not retry.is_visible()
                else:
                    assert retry.is_visible()
                if query == "calendar":
                    assert results.locator('a[href="/calendar"]').is_visible()
                if query == "failedword":
                    retry.click()
                    results.get_by_text("Recovered record").wait_for(timeout=5000)
                    assert not retry.is_visible() and field.input_value() == query
            assert page.evaluate("window.emptyEvents") == 0
            field.fill("emptyword")
            results.get_by_text("No matches.", exact=False).wait_for()
            assert page.evaluate("window.emptyEvents") == 1
        finally:
            context.close()
            conn.close()
