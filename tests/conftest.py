"""
Shared fixtures for the Office Connect HTTP test suite.

Strategy
--------
* Build a synthetic reference database once; give each test a private copy.
* Point app.DB at that test copy, with one ACTIVE account per role and a known
  password, plus one PENDING (invited, no-password) account for token tests.
* Provide a FastAPI TestClient and per-role authenticated clients. We log a
  role in through the same registered-session issuer the app uses,
  which is exactly what a real browser carries after /login.
"""
from __future__ import annotations
import contextlib, os, tempfile, sqlite3
import time
from datetime import datetime, timedelta
import tzutil as tz
import pytest

# The year-end companion promotion (storage.COMPANION_PROMO_END) is off unless a test turns it on.
os.environ["COMPANION_PROMO_END"] = "2000-01-01"
# Set before collection so module-level date constants use the same clock.
_TEST_NOW = datetime.fromisoformat(os.environ.get("CSS_TEST_NOW", "2026-10-20T06:00:00"))
_REAL_TIME = time.time
_TEST_EPOCH = _TEST_NOW.replace(tzinfo=tz.LOCAL_TZ).timestamp()
_REAL_NOW_LOCAL = tz.now_local
_REAL_TODAY_LOCAL = tz.today_local
def pytest_configure(config):
    started = time.monotonic()
    time.time = lambda: _TEST_EPOCH + time.monotonic() - started
    tz.now_local = lambda: _TEST_NOW
    tz.today_local = lambda: tz.now_local().date()
    global _REAL_INIT_DB
    if os.getenv("CSS_TEST_REAL_INIT_DB") != "1":
        _REAL_INIT_DB = _install_schema_template()


def _init_db_dependencies(st, real):
    """Every function storage.init_db calls directly, so a test patch disables the template."""
    import sys, types
    code, found = real.__code__, {}
    for name in code.co_names:
        value = getattr(st, name, None) or sys.modules.get(name)
        if isinstance(value, types.ModuleType):
            for attr in code.co_names:
                if callable(getattr(value, attr, None)):
                    found[(name, attr)] = getattr(value, attr)
        elif callable(value) and name != "init_db":  # storage.init_db is this wrapper
            found[(name,)] = value
    return found


# Values init_db randomizes per database (tests/test_schema_template.py fails when
# a new one appears, so the list stays complete).
_PER_DATABASE_RANDOM = """
UPDATE app_setting SET value=lower(hex(randomblob(16))) WHERE key='telegram_change_epoch';
UPDATE document_step_generation SET token=lower(hex(randomblob(24))) WHERE id=1;
UPDATE integration_stream SET epoch=lower(hex(randomblob(16))) WHERE singleton=1;
"""


def _install_schema_template():
    """Build the schema once per session; copy it into each new, empty test database.

    storage.init_db rebuilds ~900 lines of schema and migrations (~0.25 s) and
    most tests call it on a fresh database. Copying a template built by the real
    function gives the identical result. Any non-empty database, open transaction
    or patched init_db dependency uses the real function.
    """
    import sqlite3 as _sqlite3, storage as st
    real, state = st.init_db, {}

    def template():
        if "path" not in state:
            path = os.path.join(tempfile.mkdtemp(prefix="schema-template-"), "template.db")
            conn = st.connect(path)
            real(conn)
            conn.commit()
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            conn.close()
            # Snapshot after the real run, which imports init_db's local modules.
            state["path"], state["deps"] = path, _init_db_dependencies(st, real)
        return state["path"]

    def init_db(conn):
        if (not conn.in_transaction
                and conn.execute("SELECT count(*) FROM sqlite_master").fetchone()[0] == 0
                and template() and _init_db_dependencies(st, real) == state["deps"]):
            with _sqlite3.connect(state["path"]) as source:
                source.backup(conn)
            # init_db gives each database its own random tokens; so does each copy.
            conn.executescript(_PER_DATABASE_RANDOM)
            return None
        return real(conn)

    init_db.real = real
    st.init_db = init_db
    return real


_REAL_INIT_DB = None


def pytest_unconfigure(config):
    if _REAL_INIT_DB is not None:
        import storage as st
        st.init_db = _REAL_INIT_DB
    time.time = _REAL_TIME
    tz.now_local = _REAL_NOW_LOCAL
    tz.today_local = _REAL_TODAY_LOCAL



def pytest_ignore_collect(collection_path, config):
    # Current avatar browser acceptance runs explicitly in its dedicated job.
    opt_in = {
        'test_avatar_animal_batch_browser.py',
        'test_avatar_chase_writes_browser.py',
        'test_avatar_container_resize_browser.py',
        'test_avatar_geometry_browser.py',
        'test_avatar_motion_preference_browser.py',
        'test_avatar_pagehide_browser.py',
        'test_avatar_pointer_browser.py',
        'test_avatar_static_preview_browser.py',
        'test_avatar_visibility_browser.py',
        'test_companion_customizer_browser.py',
        'test_home_search_boot_browser.py',
        "test_avatar_frame_budget_browser.py",
    }
    if collection_path.name == "test_record_tour_videos.py":    # makes videos, not a check
        return not os.getenv("TOUR_VIDEO_DIR")
    return collection_path.name in opt_in and os.getenv("CSS_AVATAR_BASELINE") != "1"


def pytest_addoption(parser):
    parser.addoption("--shuffle-seed", type=int, default=None,
                     help="Deterministically shuffle test cases with this seed")
    parser.addoption("--shard", default=None,
                     help="Run only shard i/n of the suite, split by file (scripts/test_shards.py)")


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    shard = config.getoption("--shard")
    if shard is not None:
        import json
        from scripts import test_shards
        index, total = test_shards.parse(shard)
        files = {item.nodeid.split("::")[0] for item in items}
        pinned = {item.nodeid.split("::")[0] for item in items if item.get_closest_marker("ai_evaluation")}
        plan = test_shards.assign(files, total, json.loads(test_shards.WEIGHTS.read_text()), pinned)
        keep = [item for item in items if plan[item.nodeid.split("::")[0]] == index]
        dropped = [item for item in items if plan[item.nodeid.split("::")[0]] != index]
        if dropped:
            config.hook.pytest_deselected(items=dropped)
        items[:] = keep
    seed = config.getoption("--shuffle-seed")
    if seed is not None:
        import hashlib
        items.sort(key=lambda item: hashlib.sha256(f"{seed}:{item.nodeid}".encode()).digest())


def pytest_report_header(config):
    return f"Application clock: {_TEST_NOW.isoformat()}; shuffle seed: {config.getoption('--shuffle-seed')}"


@pytest.fixture(autouse=True)
def isolated_scheduler(monkeypatch):
    # TestClient lifespan otherwise starts real background consumers against each
    # test database. Worker tests invoke their tick/run entry points explicitly;
    # startup tests can opt in with monkeypatch.setenv('CSS_NO_SCHEDULER', '0').
    monkeypatch.setenv("CSS_NO_SCHEDULER", "1")


@pytest.fixture(autouse=True)
def application_clock(monkeypatch):
    # Epoch-based tokens and local dates share one reference. Monotonic time and
    # short elapsed intervals keep advancing, so worker timeouts still work.
    started = time.monotonic()
    monkeypatch.setattr(time, "time", lambda: _TEST_EPOCH + time.monotonic() - started)
    monkeypatch.setattr(tz, "now_local", lambda: _TEST_NOW)
    monkeypatch.setattr(tz, "today_local", lambda: tz.now_local().date())


@pytest.fixture
def real_application_clock(monkeypatch):
    """Opt into the real timezone adapter when testing that adapter itself."""
    monkeypatch.setattr(tz, "now_local", _REAL_NOW_LOCAL)


PW = "Test1234!"
ROLE_USERS = {
    "viewer":          "viewer@test.local",
    "encoder":         "encoder@test.local",
    "section_manager": "manager@test.local",
    "admin":           "admin@test.local",
}


@pytest.fixture(autouse=True)
def _page_tours_stay_closed(request):
    """A page tour opens by itself on a person's first visit to a page and covers
    it until dismissed, which is right for people and wrong for a browser test
    about something else. Every browser context starts as a person who has
    turned tours off; a tour opened with ?tour=1 still opens. A test about the
    first-visit tour itself is marked `tour_autostart`."""
    if request.node.get_closest_marker("tour_autostart"):
        yield
        return
    try:
        from playwright.sync_api._generated import Browser
    except ImportError:
        yield
        return
    optout = "try{localStorage.setItem('css_tour_optout','1')}catch(e){}"
    new_context, new_page = Browser.new_context, Browser.new_page

    def context_with_tours_off(self, *args, **kwargs):
        context = new_context(self, *args, **kwargs)
        context.add_init_script(optout)
        return context

    def page_with_tours_off(self, *args, **kwargs):
        page = new_page(self, *args, **kwargs)
        page.add_init_script(optout)
        return page

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(Browser, "new_context", context_with_tours_off)
        patch.setattr(Browser, "new_page", page_with_tours_off)
        yield


@pytest.fixture(scope="session", autouse=True)
def _browser_request_origins():
    """HTTP clients model a browser's Origin; security tests can clear it.

    This exercises the production origin check, not an authentication bypass.
    TestClient does not synthesize browser security headers itself. Explicit
    per-request headers still override the default, including hostile origins.
    """
    from starlette.testclient import TestClient
    from urllib.parse import urlsplit
    original = TestClient.__init__

    def browser_init(self, *args, **kwargs):
        original(self, *args, **kwargs)
        url = urlsplit(str(self.base_url))
        self.headers.setdefault('Origin', f'{url.scheme}://{url.netloc}')

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(TestClient, '__init__', browser_init)
        yield

def join_admin_section(conn, user_id, path="BLHSD/ADMIN"):
    """Make this account a member of the Administrative Section (the only room approvers)."""
    row = conn.execute("SELECT id FROM org_unit WHERE path=?", (path,)).fetchone()
    unit = row[0] if row else conn.execute(
        "INSERT INTO org_unit(name, short_name, level, path) VALUES (?,?,?,?)",
        ("Administrative Section", "ADMIN", "section", path)).lastrowid
    rp = conn.execute("INSERT INTO resource_person(name, is_internal, org_unit_id) VALUES (?,1,?)",
                      (f"ADMIN-{user_id}", unit)).lastrowid
    conn.execute("UPDATE admin_user SET rp_id=? WHERE id=?", (rp, user_id))
    conn.commit()
    return user_id


@pytest.fixture(scope="session")
def reference_database(tmp_path_factory):
    """No production input: a documented, nonempty example for all three surveys."""
    import storage as st, auth
    path = str(tmp_path_factory.mktemp("reference") / "reference.db")
    conn = st.connect(path)
    st.init_db(conn)
    h, salt = auth.hash_password(PW)
    for role, username in ROLE_USERS.items():
        uid = st.create_admin_user(conn, username, h, salt, role, created_by="test", active=True)
        st.mark_onboarded(conn, uid)
    st.create_admin_user(conn, "pending@test.local", "", "", "viewer", created_by="test", active=False)
    st.get_or_create_blhsd(conn)
    section = st.add_org_unit(conn, "Reference Section", "section", "BLHSD/REFERENCE")
    people = []
    for name in ("Test Internal One", "Test Internal Two", "Test Internal Three"):
        people.append(conn.execute("INSERT INTO resource_person(name,is_internal,org_unit_id) VALUES (?,1,?)",
                                  (name, section)).lastrowid)
    conn.commit()
    for days in (7, 42):
        day = (_TEST_NOW.date() - timedelta(days=days)).isoformat()
        for kind in (1, 2, 3):
            fid = st.create_form_instance(conn, kind, f"F{kind}", day,
                topic=f"Reference Learning {days}", venue=f"Reference Hall {days}",
                lead_org_id=section if kind == 2 else None,
                serving_staff_org_id=section if kind == 1 else None,
                rp_id=people[0] if kind == 3 else None)
            answers = ([(f"SQD{i}", 5) for i in range(9)] if kind == 1 else
                       [("A", 6), *[(f"B{i}", 6) for i in range(1, 10)], ("C", 4)])
            for n in range(12):
                st.record_response(conn, fid, answers, submitted_at=day+"T09:00:00",
                    remarks="Reference feedback: clear explanations",
                    served_by_rp_id=people[0] if kind == 1 else None)
    conn.commit()
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()
    return path


@pytest.fixture
def app_mod(reference_database, monkeypatch):
    import app as app_mod
    import storage as st, monitoring, browser_security
    with tempfile.TemporaryDirectory(prefix="office-test-") as directory:
        test_db = os.path.join(directory, "test.db")
        with sqlite3.connect(reference_database) as src, sqlite3.connect(test_db) as dst:
            src.backup(dst)
        # The travel admin review (spot feedback #174) is required in production; the many tests that walk a claim to
        # ready start with it off and the review tests switch it on.
        _c = st.connect(test_db)
        st.set_setting(_c, "travel.review_required", "0")
        _c.commit(); _c.close()
        monkeypatch.setattr(app_mod, "DB", test_db)
        # app may first be imported under another test's HTTPS deployment env.
        # Recompute this import-time setting for the current isolated test;
        # keep HTTPS hardening and explicit security-test overrides intact.
        monkeypatch.setattr(app_mod, "SECURE_COOKIES", browser_security.secure_cookies_enabled())
        monkeypatch.setattr(monitoring, "LOG_PATH", os.path.join(directory, "requests.log"))
        # Test-local snapshots prevent direct cache mutation leaking into later cases.
        monkeypatch.setattr(app_mod, "_atoms_state", dict(
            key=None, df=None, built=0.0, answer_maxid=0, force_full=True,
            rebuilding=False, rebuild_started=0.0, stale_since=0.0, bg_full=False, epoch=0))
        monkeypatch.setattr(app_mod, "_view_memo", {})
        monkeypatch.setattr(app_mod, "_view_prev", {})
        monkeypatch.setattr(app_mod, "_views_warming", False)
        monkeypatch.setattr(app_mod, "_views_warming_since", 0.0)
        # Restore even the few legacy tests that directly assign these wrappers.
        monkeypatch.setattr(app_mod, "_today_local", lambda: tz.today_local())
        monkeypatch.setattr(app_mod, "_now_local", lambda: tz.now_local())
        st.basic_status_clear_cache()
        yield app_mod
        st.basic_status_clear_cache()

@pytest.fixture(autouse=True)
def _reset_shared_state(request):
    """Reset cross-test global state before each test:

    * The rate limiter keeps a process-global hit log (ratelimit._HITS) keyed by
      (bucket, IP). Tests run from a single constant IP, so without a reset the
      register/check buckets accumulate across the whole session and later HTTP
      tests intermittently fail with 429 depending on wall-clock timing.
    * A client cookie jar can retain authentication, so a
      single successful login (e.g. test_login_success_sets_cookie) would
      silently authenticate every later "anonymous" request and make order-
      dependent assertions flap. Clear its jar so each test starts logged out.
    """
    import ratelimit
    ratelimit.reset()
    # Avoid creating an HTTP client for pure logic/storage tests.
    if "client" in getattr(request, "fixturenames", ()):
        request.getfixturevalue("client").cookies.clear()
    yield


@pytest.fixture
def client(app_mod):
    from starlette.testclient import TestClient
    # raise_server_exceptions=True surfaces 500s as test failures with tracebacks
    c = TestClient(app_mod.app, raise_server_exceptions=True)
    yield c
    c.close()

def session_token(user):
    """Use the application's registered-session path for authenticated fixtures."""
    import app
    token = app._issue_session(user)
    assert token is not None, "Fixture account must be active and eligible to sign in"
    return token


def _auth_client(app_mod, role):
    from starlette.testclient import TestClient
    import auth, storage as st
    conn = st.connect(app_mod.DB)
    u = st.get_admin_user(conn, ROLE_USERS[role]); conn.close()
    user = {"id": u["id"], "username": u["username"], "role": u["role"]}
    c = TestClient(app_mod.app, raise_server_exceptions=True)
    c.cookies.set(auth.COOKIE_NAME, session_token(user))
    return c

@contextlib.contextmanager
def in_the_directory(app_mod, *usernames, path="LFTEAM/D1/S1"):
    """Place these accounts in one directory unit for the duration of a test.

    The seeded role accounts carry no rp_id, and the DIRECTORY — not the app
    role — is what decides whose filings a page shows (storage.team_scope_for_user),
    so without this they have no team and the landing page renders the personal
    view. Everything is undone on the way out so callers can compare the
    linked and unlinked states in the same test."""
    import storage as st
    conn = st.connect(app_mod.DB)
    st.init_db(conn)
    unit = conn.execute(
        "INSERT INTO org_unit(name, short_name, level, path) VALUES (?,?,?,?)",
        ("LF Section", "LF-S1", "section", path)).lastrowid
    before, made = {}, []
    try:
        for username in usernames:
            u = st.get_admin_user(conn, username)
            before[u["id"]] = conn.execute(
                "SELECT rp_id FROM admin_user WHERE id=?", (u["id"],)).fetchone()[0]
            rp = conn.execute(
                "INSERT INTO resource_person(name, is_internal, org_unit_id)"
                " VALUES (?,1,?)", (f"LF-{username.split('@')[0]}", unit)).lastrowid
            made.append(rp)
            conn.execute("UPDATE admin_user SET rp_id=? WHERE id=?", (rp, u["id"]))
        conn.commit()
        yield
    finally:
        for uid, rp_id in before.items():
            conn.execute("UPDATE admin_user SET rp_id=? WHERE id=?", (rp_id, uid))
        for rp in made:
            conn.execute("DELETE FROM resource_person WHERE id=?", (rp,))
        conn.execute("DELETE FROM org_unit WHERE id=?", (unit,))
        conn.commit()
        conn.close()


@pytest.fixture
def viewer(app_mod):
    c = _auth_client(app_mod, "viewer")
    yield c
    c.close()
@pytest.fixture
def encoder(app_mod):
    c = _auth_client(app_mod, "encoder")
    yield c
    c.close()
@pytest.fixture
def manager(app_mod):
    c = _auth_client(app_mod, "section_manager")
    yield c
    c.close()
@pytest.fixture
def plain_user_four(request):
    """In the shared Documents and Work fixtures, account 4 is a Super Administrator. Since December 11, 2026 that role
    manages Documents and sees every record, so modules that use account 4 as "someone without access" opt in here
    (pytestmark) to make it plain staff for their own tests. Other modules keep the Super Administrator."""
    for name in ('registry', 'workspace'):
        if name in request.fixturenames:
            conn, users = request.getfixturevalue(name)[:2]
            conn.execute("UPDATE admin_user SET role='viewer' WHERE id=?", (users[4]['id'],)); conn.commit()
            users[4]['role'] = 'viewer'
    yield

@pytest.fixture
def outsider(app_mod):
    """Plain staff with no Documents role or seat: the account Documents must refuse. The Super Administrator can no
    longer play this part, because it manages Documents and sees every record (owner decision, December 11, 2026)."""
    c = _auth_client(app_mod, "encoder")
    yield c
    c.close()

@pytest.fixture
def admin(app_mod):
    c = _auth_client(app_mod, "admin")
    yield c
    c.close()

@pytest.fixture
def db_path(app_mod):
    return app_mod.DB


@pytest.fixture
def sample_ids(app_mod):
    """Real ids/tokens pulled from the test DB for path-param routes."""
    import storage as st
    conn = st.connect(app_mod.DB); st.init_db(conn)
    rp = conn.execute("SELECT id FROM resource_person ORDER BY id LIMIT 1").fetchone()
    unit = conn.execute("SELECT id FROM org_unit ORDER BY id LIMIT 1").fetchone()
    tok = conn.execute("SELECT qr_token FROM form_instance WHERE qr_token IS NOT NULL "
                       "ORDER BY id LIMIT 1").fetchone()
    inst = conn.execute("SELECT id FROM form_instance ORDER BY id LIMIT 1").fetchone()
    resp = conn.execute("SELECT id FROM response ORDER BY id LIMIT 1").fetchone()
    conn.close()
    return {
        "rp_id": rp[0] if rp else 0,
        "unit_id": unit[0] if unit else 0,
        "qr_token": tok[0] if tok else "missing",
        "form_instance_id": inst[0] if inst else 0,
        "response_id": resp[0] if resp else 0,
    }


@pytest.fixture
def future_weekday(monkeypatch):
    """A workday (Wednesday) inside the CURRENT ISO week, with the wall clock
    pinned to that week's Monday morning.

    Wellness breaks can only be filed within the current work week
    (storage.WELLNESS_WINDOW_WEEKS == 1), so "a day safely in the future"
    only exists on some real calendar days — on a Thu/Fri/Sat/Sun test run
    there's no later weekday left in-window, and falling back to today would
    couple every caller to the real wall-clock's time-of-day against
    WELLNESS_MIN_LEAD_MINUTES. Freezing 'now' to a fixed Monday sidesteps
    both: any weekday that week is fair game, deterministically, regardless
    of which real day the suite happens to run on."""
    import tzutil as tz
    from datetime import datetime, time, timedelta
    today = tz.today_local()
    monday = today - timedelta(days=today.weekday())
    fixed = datetime.combine(monday, time(6, 0))
    monkeypatch.setattr(tz, "now_local", lambda: fixed)
    monkeypatch.setattr(tz, "today_local", lambda: fixed.date())
    return (monday + timedelta(days=2)).isoformat()   # Wednesday


@pytest.fixture
def reference_form(app_mod):
    """Create explicit survey examples and remove their rows after the test."""
    import storage as st
    created = []

    def make(survey_type, day, answers, *, submitted_at=None, **context):
        conn = st.connect(app_mod.DB)
        try:
            fid = st.create_form_instance(conn, survey_type, f"F{survey_type}", day, **context)
            created.append(fid)
            st.record_response(conn, fid, answers, submitted_at=submitted_at)
        finally:
            conn.close()
        app_mod.invalidate_atoms()
        return fid

    yield make
    conn = st.connect(app_mod.DB)
    try:
        for fid in created:
            for table in ("answer", "item_remark"):
                conn.execute(f"DELETE FROM {table} WHERE response_id IN "
                             "(SELECT id FROM response WHERE form_instance_id=?)", (fid,))
            conn.execute("DELETE FROM response WHERE form_instance_id=?", (fid,))
            conn.execute("DELETE FROM form_instance WHERE id=?", (fid,))
        conn.commit()
    finally:
        conn.close()
        app_mod.invalidate_atoms()


@pytest.fixture
def unlimited_requests(monkeypatch):
    """Switch off the request-time quantity limit (rule R1) for tests whose subject is what happens
    after approval, e.g. shortages and backorders, which need demand above the stock on hand."""
    import supplies_requests
    monkeypatch.setattr(supplies_requests, '_within_requestable', lambda conn, lines, request_id: None)
