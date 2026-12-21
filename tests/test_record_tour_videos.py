"""Records the per-feature tutorial videos (scripts/tour_videos/README.md).

Not a check: it runs only when TOUR_VIDEO_DIR names a folder holding the
voiceovers (<video>_<lang>.mp3). For each one it opens the page as a staff
member on a phone (390x844, the test reference database: synthetic people and
data only), lets the intro play over the page, starts the page's tour and moves
to each next step when its narration line starts (scripts/tour_videos/timings.json).
It writes <video>_<lang>.webm and <video>_<lang>.offset (seconds of loading
before the page showed) beside the voiceovers; scripts/tour_videos/build.py
then adds the voice and captions.
"""
import json
import os
import shutil
import time
from pathlib import Path

import pytest

from tests.test_document_guidance_browser import browser  # noqa: F401

OUT = os.environ.get("TOUR_VIDEO_DIR")
HERE = Path(__file__).resolve().parents[1] / "scripts" / "tour_videos"
pytestmark = pytest.mark.skipif(not OUT, reason="Records tutorial videos only when TOUR_VIDEO_DIR is set")


def _jobs():
    if not OUT:
        return []
    narration = json.loads((HERE / "narration.json").read_text())["videos"]
    return [(video, lang) for video in narration for lang in ("en", "fil")
            if (Path(OUT) / f"{video}_{lang}.mp3").exists()]


def _as_admin(app_mod, admin):
    """The administrator, in the Administrative Section, past the welcome tour and the news."""
    import storage as st
    import tours
    from conftest import ROLE_USERS, join_admin_section
    conn = st.connect(app_mod.DB)
    user_id = st.get_admin_user(conn, ROLE_USERS["admin"])["id"]
    join_admin_section(conn, user_id)
    st.mark_welcome_tour_seen(conn, user_id)
    st.mark_whats_new_seen(conn, user_id, tours.WHATS_NEW[0]["id"])
    conn.close()
    return admin


def _as_chief(app_mod, who="chief"):
    """A section chief (synthetic section, chief and employee) whose employee has one
    wellness break and one work arrangement waiting, signed in; or, with who="staff",
    that employee."""
    import auth
    import storage as st
    import tzutil as tz
    from datetime import timedelta
    from starlette.testclient import TestClient
    from conftest import session_token
    conn = st.connect(app_mod.DB)
    unit = conn.execute("INSERT INTO org_unit(name, short_name, level, path) "
                        "VALUES ('Planning Section','PLAN','section','VIDEO/PLAN')").lastrowid
    chief_rp = conn.execute("INSERT INTO resource_person(name, is_internal, org_unit_id, designation) "
                            "VALUES ('Dela Cruz, Ana', 1, ?, 'Section Head')", (unit,)).lastrowid
    emp_rp = conn.execute("INSERT INTO resource_person(name, is_internal, org_unit_id) "
                          "VALUES ('Santos, Ben', 1, ?)", (unit,)).lastrowid
    chief = st.create_admin_user(conn, "video-chief@test.local", "x", "y", "section_manager", rp_id=chief_rp)
    emp = st.create_admin_user(conn, "video-staff@test.local", "x", "y", "viewer", rp_id=emp_rp)
    for user_id in (chief, emp):
        st.mark_welcome_tour_seen(conn, user_id)
    conn.commit()
    day = tz.today_local() + timedelta(days=1)
    while day.weekday() > 4:
        day += timedelta(days=1)
    st.create_wellness_claim(conn, emp, day.isoformat(), "15:00", st.WELLNESS_ACTIVITIES[0][0])
    st.create_work_arrangement(conn, emp, st.work_arrangement_open_periods()[0], "WFH", weekday=4)
    conn.commit()
    user = dict(st.get_admin_user(conn, "video-chief@test.local" if who == "chief" else "video-staff@test.local"))
    conn.close()
    client = TestClient(app_mod.app)
    client.cookies.set(auth.COOKIE_NAME, session_token({"id": user["id"], "username": user["username"],
                                                        "role": user["role"]}))
    return client


def _with_supplies(app_mod):
    """Supplies on, with two catalog items in stock and the administrator's own
    requests: one sent and one draft, so every step of the Supplies tour shows."""
    from uuid import uuid4
    import storage as st
    import supplies as s
    import supplies_requests as rq
    import supplies_stock as stock
    from conftest import ROLE_USERS
    conn = st.connect(app_mod.DB)
    me = st.get_admin_user(conn, ROLE_USERS["admin"])["id"]
    user = st.get_admin_user_by_id(conn, me)
    s.grant_role(conn, user, me, "custodian", operation_key=str(uuid4()))
    s.set_enabled(conn, user, "1", expected_revision=0, operation_key=str(uuid4()))
    user = st.get_admin_user_by_id(conn, me)
    items = []
    for code, description, unit in (("BOND-A4", "Bond paper, A4", "Ream"), ("PEN-BLK", "Ballpen, black", "Box")):
        item = s.create_item(conn, user, {"code": code, "description": description, "unit": unit,
                                          "critical_level": "5", "target_level": "20"},
                             operation_key=str(uuid4()))["id"]
        stock.post_opening(conn, user, item, {"quantity": "30", "effective_date": "2026-10-19",
                                              "reason": "Opening count"},
                           expected_revision=1, operation_key=str(uuid4()))
        items.append(item)
    fields = {"purpose": "Training workshop materials", "date_needed": "2026-10-28",
              "lines": [{"item_id": items[0], "requested_quantity": "2"}]}
    sent = rq.save_draft(conn, user, fields, operation_key=str(uuid4()))["id"]
    rq.submit(conn, user, sent, expected_revision=rq.get_request(conn, user, sent)["revision"],
              operation_key=str(uuid4()))
    rq.save_draft(conn, user, fields | {"purpose": "Office supplies for the new quarter",
                                        "lines": [{"item_id": items[1], "requested_quantity": "1"}]},
                  operation_key=str(uuid4()))
    conn.close()


def _with_travel(app_mod):
    """Travel claims at each stage the processing pages show, for four synthetic travellers:
    one complete and waiting for the administrator's review, one marked ready with an open and a
    decided flag, one submitted and one submitted and received. Returns {"review_ref": ref}."""
    from datetime import timedelta
    import storage as st
    import travel
    import travel_review as review
    import tzutil as tz
    from conftest import ROLE_USERS
    conn = st.connect(app_mod.DB)
    st.set_setting(conn, "travel.enabled", "1")
    st.set_setting(conn, review.SETTING, "1")
    admin_id = st.get_admin_user(conn, ROLE_USERS["admin"])["id"]
    unit = conn.execute("SELECT id FROM org_unit WHERE path='BLHSD/ADMIN'").fetchone()[0]
    today = tz.today_local()
    made = []
    for i, (name, title, days) in enumerate((("Reyes, Carla", "Regional orientation, Iloilo", 12),
                                             ("Santos, Ben", "Data quality workshop, Cebu", 20),
                                             ("Garcia, Lito", "Field monitoring, Bohol", 30),
                                             ("Cruz, Mae", "Partners' meeting, Davao", 40))):
        rp = conn.execute("INSERT INTO resource_person(name, is_internal, org_unit_id) VALUES (?,1,?)",
                          (name, unit)).lastrowid
        uid = st.create_admin_user(conn, f"video-traveller{i}@test.local", "x", "y", "viewer", rp_id=rp)
        conn.commit()
        user = dict(st.get_admin_user_by_id(conn, uid))
        filing = travel.create_filing(
            conn, user, kind="liquidation",
            source={"source_kind": "blank", "title": title, "start": (today - timedelta(days=days)).isoformat(),
                    "end": (today - timedelta(days=days - 2)).isoformat()},
            answers={}, role="secretariat", dpo_no=f"2026-1{i}0", advance_amount="5000", today=today)
        for item in travel.view_items(conn, filing):       # every paper attached, as a sent claim has
            if item["requirement"] == "required" and item["handling"] != "fmis" and item["state"] != "na":
                travel.save_item(conn, travel.get_filing(conn, filing["id"]), item["code"],
                                 drive_url="https://docs.google.com/document/d/example/edit")
        made.append(travel.get_filing(conn, filing["id"]))
    to_review, flagged, waiting, received = made
    now = tz.now_iso()
    conn.execute("UPDATE travel_filing SET review_state='requested', reviewer_id=?, review_round=1, "
                 "review_requested_at=? WHERE id=?", (admin_id, now, to_review["id"]))
    conn.execute("INSERT INTO travel_flag(filing_id, kind, sig, detail, state, created_at) "
                 "VALUES (?, 'over_ceiling', 'video-1', ?, 'open', ?)",
                 (flagged["id"], "Taxi, airport to hotel: 1,450 against a 1,000 ceiling", now))
    conn.execute("INSERT INTO travel_flag(filing_id, kind, sig, detail, state, created_at, decided_at, decided_by, "
                 "note) VALUES (?, 'unlisted_route', 'video-2', ?, 'verified', ?, ?, 'admin', ?)",
                 (flagged["id"], "Hotel to venue, Mandaue", now, now,
                  "Venue moved; route confirmed with the organizer."))
    conn.execute("UPDATE travel_filing SET status='ready', ready_at=? WHERE id=?", (now, flagged["id"]))
    conn.execute("UPDATE travel_filing SET status='submitted', submitted_at=? WHERE id IN (?,?)",
                 (now, waiting["id"], received["id"]))
    conn.execute("UPDATE travel_filing SET received_at=?, received_by=? WHERE id=?", (now, admin_id, received["id"]))
    conn.commit()
    conn.close()
    return {"review_ref": to_review["ref_code"]}


@pytest.mark.parametrize("video,lang", _jobs())
def test_record(browser, viewer, admin, app_mod, video, lang, tmp_path):  # noqa: F811
    narration = json.loads((HERE / "narration.json").read_text())["videos"][video]
    starts = json.loads((HERE / "timings.json").read_text())[video][lang]
    # Who the video is recorded as: staff (default), the administrator, or a section chief.
    viewer = {"admin": lambda: _as_admin(app_mod, admin), "chief": lambda: _as_chief(app_mod),
              # a staff member of that section (past the welcome tour), with requests of their own
              "staff": lambda: _as_chief(app_mod, "staff")}.get(
        narration.get("as"), lambda: viewer)()
    url = narration["url"]
    if narration.get("with") == "supplies":                 # sample data the page needs
        _with_supplies(app_mod)
    elif narration.get("with") == "travel":
        url = url.format(**_with_travel(app_mod))           # e.g. the claim waiting for review
    lines = narration[lang]
    assert len(starts) == len(lines)
    # Documents on, as in the office, so its page shows no "not enabled" notice
    # (this is the test's own temporary database).
    import storage as st
    conn = st.connect(app_mod.DB)
    st.set_setting(conn, "documents.enabled", "1")
    conn.commit()
    conn.close()
    import subprocess
    # The tour card speaks the video's language (Help Center: "Mga tour sa Filipino").
    viewer.get("/help/language", params={"to": lang, "next": "/"})
    audio = Path(OUT) / f"{video}_{lang}.mp3"
    total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                           "-of", "csv=p=0", str(audio)]).decode())

    # The same local server the tour tests use, with video recording on.
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    from urllib.parse import urlsplit

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def handle_request(self):
            if self.command == "POST":
                raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                response = viewer.post(self.path, content=raw, follow_redirects=False,
                                       headers={"Content-Type": self.headers.get("Content-Type", "")})
            else:
                response = viewer.get(self.path, follow_redirects=False)
            self.send_response(response.status_code)
            for key, value in response.headers.items():
                if key.lower() not in ("content-length", "content-encoding", "set-cookie", "connection", "transfer-encoding"):
                    self.send_header(key, value)
            self.send_header("Content-Length", str(len(response.content)))
            self.end_headers()
            try:
                self.wfile.write(response.content)
            except (BrokenPipeError, ConnectionResetError):
                pass

        do_GET = do_POST = handle_request

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context(base_url=f"http://127.0.0.1:{server.server_port}",
                                  viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  record_video_dir=str(tmp_path), record_video_size={"width": 390, "height": 844},
                                  reduced_motion="reduce", service_workers="block")
    page = context.new_page()
    created = time.monotonic()                    # the recording starts with the page
    page.route("**/*", lambda route: route.continue_()
               if urlsplit(route.request.url).hostname == "127.0.0.1"
               and not urlsplit(route.request.url).path.endswith("/stream") else route.abort())
    page.goto(url)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(300)
    zero = time.monotonic()

    def at(t):                                    # wait until t seconds into the voiceover
        delay = zero + t - time.monotonic()
        if delay > 0:
            page.wait_for_timeout(delay * 1000)

    card = page.locator(".tour-card")
    at(starts[1] - 0.2)
    page.evaluate("document.querySelector('[data-tour-replay]').click()")    # "?" → Take a tour of this page
    card.wait_for()
    steps = len(lines) - 2
    for i in range(1, steps):
        at(starts[i + 1] - 0.2)
        card.locator(".tour-next").click()
    at(starts[-1] - 0.2)
    card.locator(".tour-skip").click()            # the outro plays over the page again
    at(total + 0.8)
    recorded = page.video.path()
    context.close()
    server.shutdown()
    shutil.copy(recorded, Path(OUT) / f"{video}_{lang}.webm")
    (Path(OUT) / f"{video}_{lang}.offset").write_text(f"{zero - created:.3f}")
