"""Shared-name choices in the search button and server-rendered results."""
import pytest
from playwright.sync_api import expect

import search_sources as sources
import storage as st
from tests.test_document_registry_grid_browser import grid_browser
from tests.test_meals import conn
from tests.test_search_typo_browser import context_for, seed
from tests.test_work_channels_browser import live_app


@pytest.fixture
def profiles(conn):
    # Use a rated person in the reference survey so both links can be followed.
    rp = conn.execute("SELECT id FROM resource_person WHERE name='Test Internal One'").fetchone()[0]
    conn.execute("UPDATE resource_person SET name='Mira Luntian', position='Training Officer' WHERE id=?", (rp,))
    uid = st.create_admin_user(conn, "mira@example.test", "x", "y", "viewer", rp_id=rp)
    st.mark_onboarded(conn, uid)
    conn.commit()
    return f"/people/{uid}", f"/dashboard/people/{rp}"


def test_exact_profile_choices_and_scope(profiles, viewer):
    query = {"q": "MIRA   Luntian", "category": "people"}
    rows = viewer.get("/api/search", params=query).json()
    assert [r["url"] for r in rows] == list(profiles)
    assert [r["section"] for r in rows] == ["Colleagues", "People"]
    assert all(r["profile_choice"] for r in rows)
    full = viewer.get("/search", params=query)
    assert full.context["groups"]["Choose a profile"] == rows
    assert full.context["hits"] == 2 and "Best match" not in full.context["groups"]
    assert all(f'data-search-section="{r["section"]}"' in full.text for r in rows)
    css = viewer.get("/search", params={**query, "scope": "css"})
    assert css.context["hits"] == 1 and "Choose a profile" not in css.text
    assert css.context["groups"]["Best match"][0]["url"] == profiles[1]
    assert "CSS ratings" in css.text
    prefix = viewer.get("/api/search?q=Mira&category=people").json()
    assert len(prefix) == 2 and not any(r.get("profile_choice") for r in prefix)
    doc = dict(title="Filing", hint="Mira Luntian", url="/documents/1", section="Documents")
    grouped = sources.group_results([*rows, doc], "mira luntian")
    assert next(iter(grouped)) == "Best match" and grouped["Best match"] == [doc]


@pytest.mark.parametrize("query", ["Luntian", "LUNTIAN   Mira"])
def test_surname_choices_preserve_both_links_and_reference_priority(profiles, viewer, query):
    params = {"q": query, "category": "people"}
    rows = viewer.get("/api/search", params=params).json()
    assert [r["url"] for r in rows] == list(profiles)
    full = viewer.get("/search", params=params).context["groups"]
    assert full["Choose a profile"] == rows and "Best match" not in full
    css = viewer.get("/api/search", params={**params, "scope": "css"}).json()
    assert [r["url"] for r in css] == [profiles[1]] and "profile_choice" not in css[0]
    normalized = " ".join(query.lower().split())
    doc = dict(title="Filing", reference=normalized, url="/documents/1", section="Documents")
    assert sources.group_results([*rows, doc], normalized)["Best match"] == [doc]


def test_compound_surname_requires_a_full_visible_pair():
    staff = dict(section="Colleagues", title="Lia Mae De La Cruz")
    report = dict(section="People", title=staff["title"])
    for query in ("de la cruz", "de la cruz lia mae", "cruz", "cruz lia mae de la"):
        assert sources._profile_choices([report, staff], query) == [
            dict(staff, profile_choice=True), dict(report, profile_choice=True)]
    for query in ("la cruz", "de la", "de la cruz lia", "mae de la cruz", "de la cru"):
        assert sources._profile_choices([report, staff], query) == [report, staff]
    other = dict(report, title="Jon De La Cruz")
    assert sources._profile_choices([other, staff], "de la cruz") == [other, staff]


@pytest.mark.parametrize("particle", ["Delos", "Delas"])
def test_joined_surname_particle_requires_the_same_visible_name(particle):
    surname = f"{particle} Santos"
    staff = dict(section="Colleagues", title=f"Ana Mae {surname}")
    report = dict(section="People", title=staff["title"])
    for query in (surname.lower(), surname.lower() + " ana mae"):
        assert sources._profile_choices([report, staff], query) == [
            dict(staff, profile_choice=True), dict(report, profile_choice=True)]
        assert sources._profile_choices([staff], query) == [staff]
    for query in (particle.lower(), surname.lower() + " ana", "de los santos"):
        assert sources._profile_choices([report, staff], query) == [report, staff]


def test_surname_alone_does_not_pair_different_names_or_partial_matches():
    report = dict(section="People", title="Mira Luntian")
    staff = dict(section="Colleagues", title="Paolo Luntian")
    assert sources._profile_choices([report, staff], "luntian") == [report, staff]
    staff["title"] = report["title"]
    for query in ("lunt", "luntian m", "officer"):
        assert sources._profile_choices([report, staff], query) == [report, staff]


@pytest.mark.parametrize("field,value", [("hidden_public", 1), ("designation", "Director")])
def test_report_visibility_is_independent_of_directory(conn, profiles, viewer, admin, field, value):
    staff, report = profiles
    conn.execute(f"UPDATE resource_person SET {field}=? WHERE name='Mira Luntian'", (value,))
    conn.commit()
    q = "?q=Mira+Luntian&category=people"
    rows = viewer.get("/api/search" + q).json()
    assert [r["url"] for r in rows] == [staff] and "profile_choice" not in rows[0]
    assert viewer.get("/search" + q + "&scope=css").context["hits"] == 0
    surname = viewer.get("/api/search?q=Luntian&category=people").json()
    assert [r["url"] for r in surname] == [staff] and "profile_choice" not in surname[0]
    assert viewer.get(report, follow_redirects=False).status_code == 303
    assert [r["url"] for r in admin.get("/api/search" + q).json()] == [staff, report]


def test_shared_names_keep_distinct_destinations_and_paging(conn, viewer):
    uid = seed(conn, "River Stone", "river@example.test")
    conn.executemany("INSERT INTO resource_person(name,is_internal) VALUES ('River Stone',1)",
                     [()] * sources.FULL_SECTION_CAP)
    conn.commit()
    q = "?q=River+Stone&category=people"
    first = viewer.get("/search" + q)
    choices = first.context["groups"]["Choose a profile"]
    assert choices[0]["url"] == f"/people/{uid}"
    assert "More results in People" in first.text
    rest = viewer.get("/search" + q + "&section=People&page=2")
    remaining = rest.context["groups"]["People"]
    assert len(remaining) == 1
    assert len({r["url"] for r in choices + remaining}) == sources.FULL_SECTION_CAP + 2
    unrated = viewer.get(choices[1]["url"], follow_redirects=False)
    assert unrated.status_code == 200 and "No ratings available" in unrated.text
    assert "River Stone" in unrated.text and 'href="/dashboard/people"' in unrated.text


def test_phone_profile_choices(grid_browser, app_mod, conn, profiles, monkeypatch, tmp_path):
    staff, report = profiles
    with live_app(app_mod.app) as base:
        monkeypatch.setenv("CSS_BASE_URL", base)
        context = context_for(grid_browser, conn, base, service_workers="block", has_touch=True)
        try:
            page = context.new_page()
            page.goto(base + "/")
            page.locator("#navSearchBtn").tap()
            field = page.locator("#cmdkInput")
            results = page.locator("#cmdkResults")
            selected = results.locator('a[aria-selected="true"]')
            for query, name in [("Luntian", "surname"), ("Luntian Mira", "reversed"),
                                ("Mira Luntian", "choices")]:
                field.fill(query)
                expect(results.locator(".palette-loading")).to_have_count(0)
                expect(results.locator(".palette-group").first).to_have_text("Choose a profile")
                expect(results.locator(".pi-tag")).to_have_text(["Staff profile", "CSS ratings"])
                expect(selected).to_have_attribute("href", staff)
                page.screenshot(path=tmp_path / f"profile-{name}.png")
            field.press("ArrowDown")
            expect(selected).to_have_attribute("href", report)
            field.press("Enter")
            expect(page).to_have_url(base + report)
            expect(page.locator("h1").first).to_contain_text("Mira Luntian")
            page.goto(base + "/search?q=Mira+Luntian&category=people")
            expect(page.locator(".search-expanded h2").first).to_contain_text("Choose a profile")
            expect(page.locator(".sl-tag")).to_have_text(["Staff profile", "CSS ratings"])
            page.screenshot(path=tmp_path / "profile-full.png")
            page.locator(".search-list a").first.tap()
            expect(page).to_have_url(base + staff)
            expect(page.locator("h1").first).to_contain_text("Mira Luntian")
        finally:
            context.close()
