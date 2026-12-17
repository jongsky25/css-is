"""
Guided page tours (Track B / UI-plan Phase 4).

The tour itself is client-side (tour.js + localStorage), so these are render +
data assertions: the engine is wired into the dashboard chrome, the source data
(tours.py) is well-formed, and the /help manual renders the role-filtered guide.
"""

import tours


def test_tour_for_returns_steps_and_empties():
    home = tours.tour_for("home")
    assert len(home) >= 3
    # every step is a well-formed dict the JS can render
    for s in home:
        assert s.get("target") and s.get("title") and s.get("body")
    # unknown / public pages have no tour
    assert tours.tour_for("nope") == []
    assert tours.tour_for("") == []


def test_tour_engine_wired_into_dashboard(admin):
    r = admin.get("/dashboard")
    assert r.status_code == 200
    # per-page payload + the engine script
    assert 'window.PAGE_KEY="pulse"' in r.text
    assert "window.PAGE_TOUR" in r.text
    assert "/static/js/tour.js" in r.text
    # the nav "?" affordance: replay this page + open the guide
    assert "data-tour-replay" in r.text
    assert 'href="/help"' in r.text


def test_tour_absent_on_login(client):
    # /login is public chrome with no tour wiring.
    r = client.get("/login")
    assert r.status_code == 200
    assert "window.PAGE_TOUR" not in r.text
    assert "/static/js/tour.js" not in r.text


def test_help_manual_renders(admin):
    r = admin.get("/help")
    assert r.status_code == 200
    assert "Help Center" in r.text
    # the Home tour section + its replay-in-context link (the hub moved to /css
    # in the onboarding fork — the tour markup lives there now)
    assert ">CSS hub<" in r.text and ">Home page<" in r.text
    assert "/css?tour=1" in r.text
    # the searchable section markers the filter JS keys on
    assert "data-help-sec" in r.text


def test_a_question_picks_its_step():
    steps = tours.tour_for("supplies")
    words = tours.content_terms("How do I request supplies?".split())
    assert words == ["request", "supplies"]
    assert steps[tours.best_step(steps, words)]["title"] == "Request supplies"
    assert tours.content_terms(["how", "do", "i"]) == ["how", "do", "i"]   # only filler: keep it
    assert tours.best_step(steps, ["zzqx"]) is None


def test_a_step_link_opens_the_tour_there():
    assert tours.step_url("/supplies?tour=1", 0) == "/supplies?tour=1"
    assert tours.step_url("/supplies?tour=1", 1) == "/supplies?tour=1&step=2"
    assert tours.step_url("/help", 2) == "/help?step=3"


def test_the_assistant_answers_help_with_the_step(admin, monkeypatch):
    import app
    section = {"label": "Supplies", "replay_url": "/supplies?tour=1", "steps": tours.tour_for("supplies")}
    answer = app._help_answer(section, "how do I request supplies")
    assert answer["url"] == "/supplies?tour=1&step=2" and answer["text"].startswith("Request supplies: ")
    vague = app._help_answer(section, "zzqx")
    assert vague["url"] == "/supplies?tour=1"


def test_each_video_belongs_to_a_tour_in_both_languages():
    for key, links in tours.VIDEOS.items():
        assert key in tours.TOURS and set(links) == {"en", "fil"}, key
        assert all(url.startswith("https://drive.google.com/file/d/") for url in links.values()), key


def test_a_page_with_a_video_links_it_from_help(viewer):
    page = viewer.get("/calendar").text
    assert page.count("Watch the video (English)") == 1 and "Watch the video (Filipino)" in page
    assert 'href="/help/videos#calendar-fil"' in page and 'href="/help/videos"' in page
    assert "Watch the video" not in viewer.get("/wellness/leaderboard").text   # a page with no video
    guide = viewer.get("/help").text
    assert 'id="help-work_arrangement_file"' in guide and 'href="/help/videos#wellness_apply-en"' in guide


def test_the_videos_play_on_a_page_inside_office_connect(admin, app_mod):
    import storage as st
    from conftest import ROLE_USERS, join_admin_section
    conn = st.connect(app_mod.DB)                   # in the Administrative Section, so the travel processing
    join_admin_section(conn, st.get_admin_user(conn, ROLE_USERS["admin"])["id"])   # pages are theirs too
    conn.close()
    page = admin.get("/help/videos")                                   # an administrator opens every page
    assert page.status_code == 200
    for key, links in tours.VIDEOS.items():
        for lang, url in links.items():
            assert f'id="{key}-{lang}"' in page.text
            assert url.replace("/view", "/preview") in page.text           # the Drive player, embedded
    assert "Office calendar" in page.text and 'href="/calendar?tour=1"' in page.text


def test_the_help_center_groups_guides_like_the_menu(viewer, admin):
    page = viewer.get("/help").text
    assert "Help Center" in page and 'href="/help/videos"' in page and 'href="/?welcome=1"' in page
    groups = [g for g in ("Getting started", "Wellness", "AWA", "Office", "Travel", "Calendar")
              if f'class="help-group-h">{g}<' in page]
    assert groups[0] == "Getting started" and len(groups) >= 4
    assert page.index("<h3>Home page</h3>") < page.index("<h3>My wellness break</h3>") < page.index("<h3>Office calendar</h3>")
    assert 'class="help-group-h">Administrator<' not in page               # only what this person can open
    assert 'class="help-group-h">Administrator<' in admin.get("/help").text


def test_each_guide_prints_on_one_page(viewer):
    one = viewer.get("/help/print/rooms")
    assert one.status_code == 200 and "How to use Conference room" in one.text
    assert one.text.count('class="guide"') == 1 and "/rooms" in one.text
    assert all(s["title"] in one.text for s in tours.tour_for("rooms"))
    video = viewer.get("/help/print/calendar").text
    assert "/help/videos#calendar-fil" in video
    every = viewer.get("/help/print").text
    assert every.count('class="guide"') == every.count("How to use ") > 10
    assert viewer.get("/help/print/users").status_code == 404           # an admin page: not this person's


def test_every_tour_has_its_filipino_text_step_for_step():
    import tours_fil
    assert set(tours_fil.TOURS) == set(tours.TOURS)
    for key, steps in tours.TOURS.items():
        assert len(tours_fil.TOURS[key]) == len(steps), key
        assert all(title and body for title, body in tours_fil.TOURS[key]), key
    assert len(tours_fil.WELCOME) == len(tours.WELCOME)
    assert set(tours_fil.WHATS_NEW) == {e["id"] for e in tours.WHATS_NEW}
    fil = tours.tour_for("supplies", "fil")
    assert [s["target"] for s in fil] == [s["target"] for s in tours.tour_for("supplies")]
    assert fil[1]["title"] != tours.tour_for("supplies")[1]["title"]


def test_choosing_filipino_switches_tours_and_guides(viewer):
    r = viewer.get("/help/language", params={"to": "fil", "next": "/calendar"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/calendar"
    assert "help_lang=fil" in r.headers["set-cookie"]
    page = viewer.get("/calendar").text
    assert 'window.TOUR_LANG="fil"' in page and tours.tour_for("calendar", "fil")[0]["title"] in page
    assert "Tours in English" in page
    guide = viewer.get("/help").text
    assert "Read in English" in guide and tours.tour_for("rooms", "fil")[0]["body"] in guide
    assert "Paano gamitin ang" in viewer.get("/help/print/rooms").text
    viewer.get("/help/language", params={"to": "en", "next": "/help"})
    assert 'window.TOUR_LANG="en"' in viewer.get("/calendar").text


def test_switching_language_only_returns_to_this_site(viewer):
    for bad in ("//evil.example", "https://evil.example", "/\\evil.example"):
        r = viewer.get("/help/language", params={"to": "fil", "next": bad}, follow_redirects=False)
        assert r.headers["location"] == "/help", bad


def test_a_question_in_filipino_finds_the_step_and_answers_in_filipino(viewer):
    rows = [r for r in viewer.get("/api/search", params={"q": "paano mag-request ng supplies"}).json()
            if r["section"] == "Help"]
    hit = next(r for r in rows if r["url"].startswith("/supplies?tour=1"))
    assert hit["hint"].startswith(tours.tour_for("supplies", "fil")[1]["title"])


def test_the_glossary_explains_office_words_in_both_languages(viewer):
    guide = viewer.get("/help").text
    assert 'id="glossary"' in guide
    for word in tours.GLOSSARY:
        assert word["term"] in guide and word["fil"] in guide


def test_manager_videos_show_only_to_whoever_opens_those_pages(viewer, admin):
    staff = viewer.get("/help/videos").text
    assert 'id="wellness_approvals-en"' not in staff and 'id="work_arrangement_schedule-en"' not in staff
    boss = admin.get("/help/videos").text
    assert 'id="work_arrangement_schedule-fil"' in boss and 'id="wellness_team-en"' in boss


def test_travel_processing_news_is_only_for_the_administrative_section():
    import app
    entry = next(e for e in tours.WHATS_NEW if e["id"] == "2026-12-17-travel-processing-videos")
    assert entry["cap"] == "room_admin" and tours.VIDEOS.keys() >= {
        "travel_review", "travel_verify", "travel_receive", "travel_preaudit"}
    assert app._cap_ok({"role": "admin"}, entry["cap"]) is False        # the admin role alone is not enough
    assert app._cap_ok({"role": "viewer", "room_approver": True}, entry["cap"]) is True
