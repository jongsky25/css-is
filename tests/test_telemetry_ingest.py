"""
Passive UX telemetry — storage round-trip + POST /telemetry ingest
(docs/UX_TELEMETRY_HANDOFF_PLAN.md).

Covers: storage round-trip, login-gated ingest (the auth middleware 401s an
anonymous beacon before the handler ever runs), unknown event types dropped,
oversized batches capped, and server-side re-sanitization of a client that sends
raw (unmasked) text — the defense-in-depth the doc calls out as the single most
important thing a naive port could get wrong.
"""
import html
import storage as st
import version as ver


def _meta(row):
    """A stored event's meta minus the server's version stamp (every ingested
    event carries meta.v since v3.26 — asserted here once per call)."""
    m = dict(row["meta"] or {})
    assert m.pop("v") == ver.APP_VERSION
    return m or None


def _reset(conn):
    conn.execute("DELETE FROM ui_event")
    conn.commit()


# ---- storage round-trip ------------------------------------------------------

def test_storage_roundtrip(db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        st.create_ui_events(conn, [
            {"user_id": 1, "role": "viewer", "session_id": "s1", "event_type": "pageview",
             "route": "/dashboard", "component": None, "element_selector": None,
             "element_text": None, "meta": {"from": "/login"}},
            {"user_id": 1, "role": "viewer", "session_id": "s1", "event_type": "dead_click",
             "route": "/dashboard", "component": "stats", "element_selector": "div.card",
             "element_text": "Total", "meta": None},
        ])
        rows = st.list_ui_events(conn)
        assert len(rows) == 2
        assert rows[0]["event_type"] == "dead_click"      # newest first
        assert rows[0]["component"] == "stats"
        assert rows[1]["meta"] == {"from": "/login"}
    finally:
        _reset(conn); conn.close()


def test_create_ui_events_noop_on_empty_batch(db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        st.create_ui_events(conn, [])
        assert st.list_ui_events(conn) == []
    finally:
        conn.close()


# ---- POST /telemetry ----------------------------------------------------------

def test_telemetry_requires_login(client, db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn); conn.close()
    r = client.post("/telemetry", json={"events": [
        {"event_type": "pageview", "route": "/dashboard", "session_id": "s1"},
    ]})
    assert r.status_code == 401
    conn = st.connect(db_path)
    assert st.list_ui_events(conn) == []
    conn.close()


def test_telemetry_accepts_batch_when_signed_in(viewer, db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", json={"events": [
            {"event_type": "pageview", "route": "/dashboard", "session_id": "s1"},
            {"event_type": "dead_click", "route": "/dashboard", "session_id": "s1",
             "component": "stats", "element_selector": "div.card", "element_text": "Total"},
        ]})
        assert r.status_code == 204
        rows = st.list_ui_events(conn)
        assert len(rows) == 2
        assert all(r["role"] == "viewer" for r in rows)
    finally:
        _reset(conn); conn.close()


def test_telemetry_drops_unknown_event_types(viewer, db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", json={"events": [
            {"event_type": "not_a_real_type", "route": "/dashboard", "session_id": "s1"},
        ]})
        assert r.status_code == 204
        assert st.list_ui_events(conn) == []
    finally:
        _reset(conn); conn.close()


def test_telemetry_caps_oversized_batch(viewer, db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        events = [{"event_type": "pageview", "route": "/x", "session_id": "s1"}
                  for _ in range(200)]
        r = viewer.post("/telemetry", json={"events": events})
        assert r.status_code == 204
        assert len(st.list_ui_events(conn)) == 50   # ui_telemetry.MAX_BATCH
    finally:
        _reset(conn); conn.close()


def test_telemetry_resanitizes_raw_route_and_text_server_side(viewer, db_path):
    """The client is supposed to mask before sending, but the server must never
    trust that alone — a stale script or a hand-crafted POST should still land
    sanitized."""
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", json={"events": [
            {"event_type": "dead_click", "route": "/directory/person/482/edit",
             "session_id": "s1", "element_text": "Call 09171234567 about client 90210"},
        ]})
        assert r.status_code == 204
        row = st.list_ui_events(conn)[0]
        assert row["route"] == "/directory/person/{id}/edit"
        assert "###" in row["element_text"]
        assert "09171234567" not in row["element_text"]
        assert "90210" not in row["element_text"]
    finally:
        _reset(conn); conn.close()


def test_telemetry_form_abandon_keeps_field_count_only(viewer, db_path):
    """form_abandon's meta carries a touched-field COUNT (clamped int); any
    other meta keys a client might sneak in are dropped by the server-side
    meta cleaner."""
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", json={"events": [
            {"event_type": "form_abandon", "route": "/create", "session_id": "s1",
             "element_selector": "form#createForm",
             "meta": {"fields": 4, "values": "should never persist"}},
            {"event_type": "form_abandon", "route": "/create", "session_id": "s1",
             "meta": {"fields": 99999}},
        ]})
        assert r.status_code == 204
        rows = st.list_ui_events(conn)
        assert len(rows) == 2
        assert _meta(rows[1]) == {"fields": 4}       # newest first; oldest last
        assert _meta(rows[0]) == {"fields": 500}     # clamped
    finally:
        _reset(conn); conn.close()


def test_telemetry_rage_click_keeps_interactive_flag_only_when_true(viewer, db_path):
    """rage_click's meta.interactive (the burst landed on a real control) is
    kept only as a literal True — a string or any other truthy value is not."""
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", json={"events": [
            {"event_type": "rage_click", "route": "/wellness", "session_id": "s1",
             "meta": {"interactive": True}},
            {"event_type": "rage_click", "route": "/wellness", "session_id": "s1",
             "meta": {"interactive": "yes"}},
        ]})
        assert r.status_code == 204
        rows = st.list_ui_events(conn)
        assert _meta(rows[1]) == {"interactive": True}
        assert _meta(rows[0]) is None
    finally:
        _reset(conn); conn.close()


def test_telemetry_client_error_keeps_a_validated_location(viewer, db_path):
    """Script path (masked), line/col and well-formed frames survive ingest; a
    third-party URL or a frame of the wrong shape does not."""
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", json={"events": [
            {"event_type": "client_error", "route": "/wellness", "session_id": "s1",
             "meta": {"name": "TypeError", "message": "pet is null",
                      "source": "/static/js/avatars.js", "line": 612, "col": 9,
                      "frames": ["careClick /static/js/avatars.js:612:9",
                                 "x juan@example.com:1:1"]}},
            {"event_type": "client_error", "route": "/wellness", "session_id": "s1",
             "meta": {"name": "Error", "source": "https://evil.example/a.js?u=1",
                      "line": "12", "col": True}},
        ]})
        assert r.status_code == 204
        rows = st.list_ui_events(conn)
        assert _meta(rows[1]) == {"name": "TypeError", "message": "pet is null",
                                   "source": "/static/js/avatars.js", "line": 612, "col": 9,
                                   "frames": ["careClick /static/js/avatars.js:612:9"]}
        assert _meta(rows[0]) == {"name": "Error"}
    finally:
        _reset(conn); conn.close()


def test_telemetry_new_measurement_fields_survive_ingest(viewer, db_path):
    """v3.26: search hits (0 included), page timings, the viewport class —
    each validated; anything outside the vocabulary or range is dropped."""
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", json={"events": [
            {"event_type": "search", "route": "/people", "session_id": "s1",
             "meta": {"hits": 0}},
            {"event_type": "page_timing", "route": "/", "session_id": "s1",
             "meta": {"ttfb_ms": 120, "dom_ms": 800, "load_ms": 1400, "junk": "x"}},
            {"event_type": "pageview", "route": "/", "session_id": "s1",
             "meta": {"vp": "phone"}},
            {"event_type": "pageview", "route": "/", "session_id": "s1",
             "meta": {"vp": "iPhone 15 Pro", "load_ms": -5}},
            {"event_type": "http_error", "route": "/", "session_id": "s1",
             "meta": {"status": 500}},                      # server-only: refused
        ]})
        assert r.status_code == 204
        rows = st.list_ui_events(conn)[::-1]                # oldest first
        assert [x["event_type"] for x in rows] == ["search", "page_timing", "pageview", "pageview"]
        assert _meta(rows[0]) == {"hits": 0}
        assert _meta(rows[1]) == {"ttfb_ms": 120, "dom_ms": 800, "load_ms": 1400}
        assert _meta(rows[2]) == {"vp": "phone"}
        assert _meta(rows[3]) is None
    finally:
        _reset(conn); conn.close()


def test_server_records_http_errors_signed_in_people_hit(viewer, db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        assert viewer.get("/admin/users").status_code == 403
        assert viewer.get("/static/js/does-not-exist.js").status_code == 404   # skipped
        rows = st.list_ui_events(conn)
        assert [(x["event_type"], x["route"]) for x in rows] == [("http_error", "/admin/users")]
        assert _meta(rows[0]) == {"status": 403, "method": "GET"}
        assert rows[0]["role"] == "viewer"
    finally:
        _reset(conn); conn.close()


def _quiet_client(app_mod, signed_in):
    """A client for the same account that gets the 500 page instead of a raised error."""
    from starlette.testclient import TestClient
    c = TestClient(app_mod.app, raise_server_exceptions=False)
    c.cookies.update(signed_in.cookies)
    return c


def test_a_server_crash_records_its_cause_without_the_message(app_mod, viewer, db_path, monkeypatch):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)

    def boom(*_a, **_k):
        raise RuntimeError("private detail: someone@example.com")
    monkeypatch.setattr(app_mod.st, "get_user_photo", boom)
    try:
        assert _quiet_client(app_mod, viewer).get("/me/photo").status_code == 500
        rows = st.list_ui_events(conn)
        assert [(x["event_type"], x["route"]) for x in rows] == [("http_error", "/me/photo")]
        meta = _meta(rows[0])
        assert meta["status"] == 500 and meta["method"] == "GET"
        assert meta["error"].startswith("RuntimeError at test_telemetry_ingest.py:")
        assert "someone" not in meta["error"] and "private" not in meta["error"]
    finally:
        _reset(conn); conn.close()


def test_a_browser_leaving_mid_request_is_not_a_server_error(app_mod, viewer, db_path, monkeypatch):
    from starlette.requests import ClientDisconnect
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)

    async def gone(_request):
        raise ClientDisconnect()
    monkeypatch.setattr(app_mod, "_posted", gone)
    try:
        _quiet_client(app_mod, viewer).post("/me", data={"avatar_kind": "cat"})
        assert st.list_ui_events(conn) == []
    finally:
        _reset(conn); conn.close()


def test_a_turned_back_filing_records_the_message_shown(viewer, db_path):
    """UX telemetry (December 2026): AWA filing came back 400 21 times in 30 days
    with nothing saying which rule. The message the person saw now rides along."""
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/work-arrangement/file", data={"arrangement": "nonsense"})
        assert r.status_code == 400
        rows = st.list_ui_events(conn)
        assert [(x["event_type"], x["route"]) for x in rows] == [("http_error", "/work-arrangement/file")]
        meta = _meta(rows[0])
        assert meta["status"] == 400 and meta["method"] == "POST"
        assert isinstance(meta["reason"], str) and 0 < len(meta["reason"]) <= 101
        assert meta["reason"][:40] in html.unescape(r.text)          # the same words the page showed
    finally:
        _reset(conn); conn.close()


def test_an_abandoned_form_keeps_only_whether_an_error_showed(viewer, db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", json={"events": [
            {"event_type": "form_abandon", "route": "/wellness/apply", "session_id": "s1",
             "meta": {"fields": 3, "blocked": True, "text": "should not be kept"}},
            {"event_type": "form_abandon", "route": "/wellness/apply", "session_id": "s1",
             "meta": {"fields": 1, "blocked": "yes"}}]})
        assert r.status_code == 204
        rows = st.list_ui_events(conn)[::-1]
        assert [_meta(x) for x in rows] == [{"fields": 3, "blocked": True}, {"fields": 1}]
    finally:
        _reset(conn); conn.close()


def test_telemetry_ignores_malformed_body(viewer, db_path):
    conn = st.connect(db_path); st.init_db(conn); _reset(conn)
    try:
        r = viewer.post("/telemetry", content=b"not json",
                        headers={"Content-Type": "application/json"})
        assert r.status_code == 204
        assert st.list_ui_events(conn) == []
    finally:
        conn.close()


def test_dismissing_taps_are_not_dead_clicks(app_mod):
    """UX telemetry (December 2026): taps that close the phone menu (its backdrop),
    skip a tour (its backdrop), go somewhere on the Office map, or land beside an
    open pop-up were counted as dead clicks."""
    import os
    root = os.path.dirname(app_mod.__file__)
    tel = open(os.path.join(root, "static", "js", "telemetry.js")).read()
    assert "[data-tap-area],[data-mm-close]" in tel
    assert "isDialogBackdrop(el, e)" in tel
    tour = open(os.path.join(root, "static", "js", "tour.js")).read()
    assert 'backdrop.setAttribute("data-tap-area", "")' in tour
    floor = open(os.path.join(root, "templates", "office_floor.html")).read()
    assert 'id="of-destinations" role="group" aria-label="Choose a destination" data-tap-area' in floor
