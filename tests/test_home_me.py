"""The Me tab (docs/HOME_PAGE_PLAN.md, option C): a status row, one "Needs you" list
built from the to-do strip and the nav bell, the companion below them, and shortcuts."""
from __future__ import annotations

from datetime import timedelta

import office_connect as oc
import storage as st
import tzutil as tz
from tests.conftest import _auth_client, in_the_directory


def task(key, tone, url, title="t"):
    return {"key": key, "icon": "•", "tone": tone, "title": title, "detail": "", "cta": "Go", "url": url}


# ------------------------------------------------------------ Needs you ---

def test_needs_you_keeps_actions_and_drops_what_the_status_row_shows():
    tasks = [task("office", "info", "/work-arrangement/day"),
             task("calendar_today", "info", "/?view=calendar"),
             task("wellness", "done", "/wellness"),
             task("awa", "todo", "/work-arrangement/file"),
             task("event-1", "info", "/monitor/abc")]
    keys = [t["key"] for t in oc.needs_you(tasks, [])]
    assert keys == ["awa", "event-1"]


def test_needs_you_adds_what_only_the_bell_knows():
    bell = [{"text": "1 travel claim due soon", "url": "/travel", "count": 1},
            {"text": "2 updates on your feedback", "url": "/my/feedback", "count": 2},
            {"text": "Scan this month's logbook", "url": "/logbook", "count": 1}]
    out = oc.needs_you([task("awa", "todo", "/work-arrangement/file")], bell)
    titles = [t["title"] for t in out]
    assert titles[:3] == ["t", "1 travel claim due soon", "Scan this month's logbook"]   # actions first
    assert titles[-1] == "2 updates on your feedback"                                      # updates last
    travel = out[1]
    assert travel["url"] == "/travel" and travel["icon"] == "🧳" and travel["tone"] == "todo"
    assert out[-1]["tone"] == "info" and out[-1]["cta"] == "See"


def test_needs_you_never_lists_the_same_thing_twice():
    tasks = [task("approvals", "todo", "/approvals", "3 requests waiting on you"),
             task("work-1", "todo", "/documents/7#step", "Memo")]
    bell = [{"text": "2 wellness breaks waiting on your decision", "url": "/approvals#wellness", "count": 2},
            {"text": "1 work arrangement request waiting", "url": "/approvals#awa", "count": 1},
            {"text": "1 document review awaiting your decision", "url": "/approvals", "count": 1},
            {"text": "Contribute: Memo", "url": "/documents/7#step", "count": 1},
            {"text": "Browse My work", "url": "/work/mine", "count": 0},
            {"text": "1 conference room request waiting", "url": "/approvals#rooms", "count": 1},
            {"text": "1 conference room request waiting", "url": "/approvals#rooms", "count": 1}]
    out = oc.needs_you(tasks, bell)
    assert [t["url"] for t in out] == ["/approvals", "/documents/7#step", "/approvals#rooms"]


# ----------------------------------------------------------- status row ---

def test_status_row_reads_hours_left_arrangement_and_whereabouts(app_mod):
    conn = st.connect(app_mod.DB)
    try:
        user = dict(st.get_admin_user(conn, "viewer@test.local"))
        today = tz.today_local()
        s = oc.me_status(conn, user, today, wa_now={"arrangement_label": "Compressed workweek", "status": "pending"},
                         wa_label="October 16-31, 2026")
        assert s["wellness"]["label"] == f"{st.WELLNESS_WEEKLY_HOURS} h left"
        assert s["awa"] == {"label": "Compressed workweek (pending)", "sub": "Oct 16–31",
                            "url": "/work-arrangement"}
        assert s["where"]["url"] == "/work-arrangement/week" and s["where"]["label"]
        assert oc.me_status(conn, user, today)["awa"]["label"] == "Not filed"
        saturday = today + timedelta(days=(5 - today.weekday()) % 7)
        assert oc.me_status(conn, user, saturday)["where"]["label"] == "Weekend"
    finally:
        conn.close()


# ----------------------------------------------------------------- page ---

def test_me_leads_with_status_and_needs_you_and_drops_the_team_furniture(app_mod):
    html = _auth_client(app_mod, "viewer").get("/?view=me").text
    status, needs = html.index('class="me-status"'), html.index('id="todo-h"')
    assert status < needs < html.index("My week") < html.index('class="me-shortcuts"')
    for gone in ('class="doors"', 'data-tour="oc-leaderboard"', 'data-tour="oc-growth"',
                 'data-tour="oc-wellness"', 'data-tour="oc-awa"', "Your to-do"):
        assert gone not in html, gone
    for href in ("/wellness", "/work-arrangement", "/work-arrangement/week", "/css"):
        assert f'href="{href}"' in html, href


def _name_the_cat(app_mod):
    conn = st.connect(app_mod.DB)
    uid = st.get_admin_user(conn, "viewer@test.local")["id"]
    st.set_user_avatar(conn, uid, "cat", "Mingming")
    conn.close()


def test_the_companion_stays_at_the_top_in_the_greeting(app_mod):
    _name_the_cat(app_mod)
    html = _auth_client(app_mod, "viewer").get("/?view=me").text
    stage = html.index('class="oc-pet-stage av-play me-hero-pet"')     # the compact stage (Phase 1)
    assert html.count('class="oc-pet-stage') == 1
    assert html.rfind('<div class="oc-hero" data-layout="me">', 0, stage) != -1
    assert 'class="oc-pet-edit"' not in html            # "Your profile →" already leads there
    assert stage < html.index('class="me-status"') < html.index('class="me-shortcuts"')
    shortcuts = html[html.index('class="me-shortcuts"'):]
    assert 'href="/wellness/leaderboard"' in shortcuts and "How Mingming grows" in shortcuts


def test_at_christmas_the_companion_stands_in_the_banner(app_mod):
    from tests.test_appearance import submit
    _name_the_cat(app_mod)
    admin = _auth_client(app_mod, "admin")
    assert submit(admin, "publish", theme="christmas", outfit="christmas_elf",
                  artwork_present="1", artwork="1").status_code == 303
    html = _auth_client(app_mod, "viewer").get("/?view=me").text
    # one banner, drawn by the page instead of the layout, holding the only stage
    assert html.count('class="celebration celebration-home"') == 1
    assert html.count('class="oc-pet-stage') == 1
    banner = html.index('class="celebration celebration-home"')
    stage = html.index('class="oc-pet-stage av-play me-banner-pet"')
    assert banner < stage < html.index("</section>", banner) < html.index('class="oc-hero" data-layout="me"')
    # the Team view keeps the layout banner and the companion's room in the greeting
    with in_the_directory(app_mod, "viewer@test.local"):
        team = _auth_client(app_mod, "viewer").get("/?view=team").text
    assert team.count('class="celebration celebration-home"') == 1 and "av-play me-banner-pet" not in team
    assert team.index('class="celebration celebration-home"') < team.index('class="oc-pet-stage av-play"')
    assert 'class="oc-hero" data-layout="me"' not in team                  # the room needs the full greeting


def test_needs_you_shows_the_bell_rows_on_the_page(app_mod, monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, "_notification_items",
                        lambda *a, **k: [{"text": "1 travel claim is overdue", "url": "/travel", "count": 1}])
    html = _auth_client(app_mod, "viewer").get("/?view=me").text
    needs = html[html.index('id="todo-h"'):html.index("</section>", html.index('id="todo-h"'))]
    assert "1 travel claim is overdue" in needs and 'href="/travel"' in needs


def test_the_team_view_keeps_the_personal_rows_on_me(app_mod):
    with in_the_directory(app_mod, "admin@test.local"):
        html = _auth_client(app_mod, "admin").get("/").text
    assert 'class="me-status"' not in html and 'id="req-h"' not in html
    for gone in ("Your to-do", 'class="doors"', 'data-tour="oc-leaderboard"', 'data-tour="oc-growth"'):
        assert gone not in html
    assert 'class="tm-mine"' in html and 'class="me-shortcuts"' in html


def test_my_week_has_seven_days_with_my_breaks_rooms_and_calendar(app_mod):
    import tzutil as tz
    conn = st.connect(app_mod.DB)
    user = dict(st.get_admin_user(conn, "viewer@test.local"))
    today = tz.today_local()
    tomorrow = today + timedelta(days=1)
    eid = st.cal_create(conn, "MW Section huddle", tomorrow.isoformat(), audience="bureau", start_time="09:00")
    late = st.cal_create(conn, "MW Learning exchange", tomorrow.isoformat(), audience="bureau", time_note="PM")
    try:
        cid = st.create_wellness_claim(conn, user["id"], tomorrow.isoformat(), "15:00", "exercise", hours=1)
    except Exception:                       # a weekend tomorrow: no break can be filed
        cid = None
    try:
        week = oc.my_week(conn, user, today=today)
        assert [d["iso"] for d in week["days"]] == [(today + timedelta(days=n)).isoformat() for n in range(7)]
        assert week["days"][0]["is_today"] and week["days"][1]["label"] == "Tomorrow"
        titles = [i["title"] for i in week["days"][1]["items"]]
        assert titles.index("MW Section huddle") < titles.index("MW Learning exchange")
        if cid:
            brk = next(i for i in week["days"][1]["items"] if i["title"].startswith("Wellness break"))
            assert brk["time"] == "15:00–16:00" and brk["tag"] == "pending" and brk["url"] == "/wellness"
            assert titles.index("MW Section huddle") < titles.index(brk["title"]) < titles.index("MW Learning exchange")
        html = _auth_client(app_mod, "viewer").get("/?view=me").text
        assert html.count('name="mw-day"') == 7 and html.count(' checked') >= 1
        assert 'id="mw-0" checked' in html                 # today is chosen first
        assert "MW Section huddle" in html and "Tomorrow · " in html
    finally:
        st.cal_delete(conn, eid); st.cal_delete(conn, late)
        if cid:
            conn.execute("DELETE FROM wellness_claim WHERE id=?", (cid,)); conn.commit()
        conn.close()


def test_team_keeps_coming_up(app_mod):
    with in_the_directory(app_mod, "admin@test.local"):
        html = _auth_client(app_mod, "admin").get("/").text
    assert "Coming up" in html and 'name="mw-day"' not in html


def test_my_requests_lists_what_i_asked_for_with_its_steps(app_mod):
    import tzutil as tz
    conn = st.connect(app_mod.DB)
    user = dict(st.get_admin_user(conn, "viewer@test.local"))
    today = tz.today_local()
    day = today + timedelta(days=1)
    cid = st.create_wellness_claim(conn, user["id"], day.isoformat(), "15:00", "exercise", hours=1)
    try:
        reqs = oc.my_requests(conn, user, today=today)
        brk = next(r for r in reqs["items"] if r["kind"] == "Wellness break")
        assert brk["status"] == "Awaiting approval" and brk["tone"] == "wait" and brk["url"] == "/wellness"
        assert [s["state"] for s in brk["steps"]] == ["done", "now", "todo"]
        html = _auth_client(app_mod, "viewer").get("/?view=me").text
        mine = html[html.index('id="req-h"'):html.index("</section>", html.index('id="req-h"'))]
        assert "Wellness break" in mine and "Awaiting approval" in mine and 'data-state="now"' in mine
        assert html.index('id="todo-h"') < html.index('id="req-h"') < html.index("My week")
        needs = html[html.index('id="todo-h"'):html.index('id="req-h"')]
        assert 'class="me-item t-wait"' not in needs          # waiting rows moved out of "Needs you"
    finally:
        conn.execute("DELETE FROM wellness_claim WHERE id=?", (cid,)); conn.commit(); conn.close()


def test_a_failing_module_leaves_the_others(app_mod, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("rooms down")
    monkeypatch.setattr(oc, "_REQUEST_SOURCES", (boom, oc._req_wellness))
    conn = st.connect(app_mod.DB)
    try:
        assert set(oc.my_requests(conn, dict(st.get_admin_user(conn, "viewer@test.local")))) == {"items", "n_more"}
    finally:
        conn.close()
    assert _auth_client(app_mod, "viewer").get("/?view=me").status_code == 200


def test_every_request_source_runs_against_the_real_schema(app_mod):
    """my_requests hides a failing module, so check each source's queries directly."""
    import tzutil as tz
    conn = st.connect(app_mod.DB)
    try:
        st.init_db(conn)
        user = dict(st.get_admin_user(conn, "viewer@test.local"))
        for source in oc._REQUEST_SOURCES:
            assert isinstance(source(conn, user, tz.today_local()), list), source.__name__
    finally:
        conn.close()


def test_updates_do_not_inflate_actions_and_waiting_survives_request_failure(viewer, monkeypatch):
    rows = [task("file", "todo", "/work-arrangement/file", "File"),
            task("pending", "wait", "/wellness", "Pending"),
            task("feedback", "info", "/my/feedback", "Feedback")]
    monkeypatch.setattr(oc, "needs_you", lambda *args: rows)

    def unavailable(*args, **kwargs):
        raise RuntimeError("request list unavailable")

    monkeypatch.setattr(oc, "my_requests", unavailable)
    html = viewer.get("/?view=me").text
    assert 'id="todo-h">Needs you <small>1</small>' in html
    for tone, title in (("todo", "File"), ("wait", "Pending"), ("info", "Feedback")):
        group = html.split(f'id="{tone}-h"', 1)[1].split("</section>", 1)[0]
        assert f'>{title}</span>' in group and group.count('<li ') == 1
    rows.pop(0)
    html = viewer.get("/?view=me").text
    assert "Nothing needs you right now." in html and 'id="info-h"' in html
