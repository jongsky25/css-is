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
    assert "Guide" in r.text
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
    assert "Watch the video" not in viewer.get("/rooms").text
    guide = viewer.get("/help").text
    assert 'id="help-work_arrangement_file"' in guide and 'href="/help/videos#wellness_apply-en"' in guide


def test_the_videos_play_on_a_page_inside_office_connect(viewer):
    page = viewer.get("/help/videos")
    assert page.status_code == 200
    for key, links in tours.VIDEOS.items():
        for lang, url in links.items():
            assert f'id="{key}-{lang}"' in page.text
            assert url.replace("/view", "/preview") in page.text           # the Drive player, embedded
    assert "Office calendar" in page.text and 'href="/calendar?tour=1"' in page.text
