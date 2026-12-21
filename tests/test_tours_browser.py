"""Every page tour matches its live page.

Each tour in tours.py is opened on its real page as an administrator, in the test
reference database, at desktop and phone widths. The page must announce the
tour's key (dash_layout's `cur`), and the tour must still have something to
show: the steps whose target is visible are counted, as tour.js counts them.
A step whose target depends on data or role may be absent, but at least two
steps (or every step of a shorter tour) must render. This is
what keeps a tour from quietly going stale when a page is redesigned.
"""
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect

import storage as st
import tours
from conftest import ROLE_USERS, join_admin_section
from tests.test_document_guidance_browser import browser

# Where each tour lives. A new tour must be added here too (the coverage test
# below fails otherwise), so it is checked on its page.
TOUR_PAGES = {
    "home_page": "/",
    "home": "/css",
    "encode": "/encode",
    "pulse": "/dashboard",
    "people": "/dashboard/people",
    "teams": "/dashboard/teams",
    "trends": "/dashboard/trends",
    "participation": "/dashboard/participation",
    "reports": "/reports",
    "verbatims": "/reports/verbatims",
    "monitor": "/monitor",
    "directory": "/directory",
    "create": "/create",
    "calendar": "/calendar",
    "office": "/office",
    "logbook": "/logbook",
    "wellness": "/wellness",
    "wellness_apply": "/wellness/apply",
    "wellness_approvals": "/approvals",
    "work_arrangement": "/work-arrangement",
    "work_arrangement_file": "/work-arrangement/file",
    "work_arrangement_schedule": "/work-arrangement/schedule",
    "rooms": "/rooms",
    "rooms_meals_mine": "/meals/new",
    "meals_mine": "/meals/mine",
    "travel_mine": "/travel",
    "travel_review": "/travel/review",
    "documents": "/documents/actions",
    "work": "/work/mine",
    "supplies": "/supplies",
    "advisories": "/advisories",
    "wellness_leaderboard": "/wellness/leaderboard",
    "work_arrangement_day": "/work-arrangement/day",
    "shared": "/shared",
    "arta": "/arta",
    "wellness_team": "/wellness/dashboard",
    "wellness_late": "/wellness/late",
    "travel_verify": "/travel/verify",
    "travel_receive": "/travel/receive",
    "travel_preaudit": "/travel/preaudit",
}

# Pages that share another page's tour: its steps for that page must show there too.
SHARED_TOUR_PAGES = {"/rooms/mine": "rooms"}

# Tours whose later targets are cards that exist only once activities are
# running: the reference database shows just their heading. Every other tour
# needs at least two visible steps.
DATA_ONLY = {"monitor"}


def test_every_tour_has_a_page_to_check():
    assert set(tours.TOURS) == set(TOUR_PAGES)


@pytest.fixture
def serve_as(browser):
    """Open pages in a real browser as the account behind a TestClient."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread
    errors, servers, contexts = [], [], []

    def open_as(client, tours_off=True):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_request(self):
                if self.command == 'POST':
                    raw = self.rfile.read(int(self.headers.get('Content-Length', '0')))
                    response = client.post(self.path, content=raw, follow_redirects=False,
                        headers={'Content-Type': self.headers.get('Content-Type', 'application/octet-stream')})
                else:
                    response = client.get(self.path, follow_redirects=False)
                self.send_response(response.status_code)
                for key, value in response.headers.items():
                    if key.lower() not in ('content-length', 'content-encoding', 'set-cookie', 'connection', 'transfer-encoding'):
                        self.send_header(key, value)
                self.send_header('Content-Length', str(len(response.content)))
                self.end_headers()
                try:
                    self.wfile.write(response.content)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            do_GET = do_POST = handle_request

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        server.daemon_threads = False
        worker = Thread(target=server.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
        worker.start()
        servers.append((server, worker))
        context = browser.new_context(base_url='http://127.0.0.1:' + str(server.server_port),
                                      reduced_motion='reduce', service_workers='block')
        contexts.append(context)
        if not tours_off:
            # conftest turns tours off in every new context; this person has never dismissed one.
            context.add_init_script("try{localStorage.removeItem('css_tour_optout')}catch(e){}")
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        # Live streams (the office floor) never end, so the in-process client would wait forever; tours do not need them.
        page.route('**/*', lambda route: route.continue_()
                   if urlsplit(route.request.url).hostname == '127.0.0.1' and not urlsplit(route.request.url).path.endswith('/stream')
                   else route.abort())
        return page

    try:
        yield open_as
    finally:
        for context in contexts:
            context.close()
        for server, worker in servers:
            server.shutdown(); server.server_close(); worker.join(timeout=2)
    assert not errors


@pytest.fixture
def admin_page(admin, app_mod, serve_as):     # serve_as last: its browser closes before the client
    # In the Administrative Section, the administrator also handles room
    # requests (so /approvals opens) and reviews travel papers. The welcome tour
    # and the news are behind them, so Home shows its own tour.
    conn = st.connect(app_mod.DB)
    user_id = st.get_admin_user(conn, ROLE_USERS["admin"])["id"]
    join_admin_section(conn, user_id)
    st.mark_welcome_tour_seen(conn, user_id)
    st.mark_whats_new_seen(conn, user_id, tours.WHATS_NEW[0]["id"])
    conn.close()
    return serve_as(admin)


# As tour.js decides: the first element matching the target that is on screen.
VISIBLE_STEPS = """() => (window.PAGE_TOUR || []).map(s => {
  for (const el of document.querySelectorAll(s.target)) {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return s.target;
  }
  return null;
})"""


@pytest.mark.parametrize('width', [390, 1280])
def test_each_tour_shows_on_its_page(admin_page, width):
    page = admin_page
    page.set_viewport_size({'width': width, 'height': 900})
    page.set_default_timeout(20000)
    problems = []
    for url, key in [(u, k) for k, u in TOUR_PAGES.items()] + list(SHARED_TOUR_PAGES.items()):
        response = page.goto(url)
        if response.status != 200:
            problems.append(f"{key}: {url} answered {response.status}")
            continue
        if page.evaluate("window.PAGE_KEY") != key:
            problems.append(f"{key}: {url} is keyed {page.evaluate('window.PAGE_KEY')!r}")
            continue
        steps = tours.tour_for(key)
        shown = [t for t in page.evaluate(VISIBLE_STEPS) if t]
        need = 1 if key in DATA_ONLY else min(2, len(steps))
        if len(shown) < need:
            missing = [s["target"] for s in steps if s["target"] not in shown]
            problems.append(f"{key}: {len(shown)} of {len(steps)} steps visible at {width}px; missing {missing}")
    assert not problems, "\n".join(problems)


def test_show_me_opens_the_tour_at_its_step(admin_page):
    page = admin_page
    page.set_viewport_size({'width': 390, 'height': 900})
    page.goto('/work-arrangement/schedule?tour=1&step=3')
    card = page.locator('.tour-card')
    expect(card.locator('.tour-h')).to_have_text('Download ANNEX C')
    expect(card.locator('.tour-back')).to_be_visible()        # the earlier steps are still there
    card.locator('.tour-back').click()
    expect(card.locator('.tour-h')).not_to_have_text('Download ANNEX C')


@pytest.mark.parametrize('url', ['/calendar?tour=1', '/work-arrangement/file?tour=1', '/supplies?tour=1'])
def test_on_a_phone_the_card_spans_the_screen_and_leaves_the_target_in_view(admin_page, url):
    page = admin_page
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto(url)
    card = page.locator('.tour-card')
    expect(card).to_be_visible()
    while True:
        page.wait_for_timeout(80)                     # the card is placed again after layout
        box, spot = card.bounding_box(), page.locator('.tour-spot').bounding_box()
        assert box['width'] >= 370 and box['x'] >= 0 and box['x'] + box['width'] <= 390
        assert 44 <= card.locator('.tour-next').bounding_box()['height']
        if spot['height'] < 844 * 0.4:                # a target that fits beside the card stays uncovered
            overlap = min(box['y'] + box['height'], spot['y'] + spot['height']) - max(box['y'], spot['y'])
            assert overlap <= 0, (url, card.locator('.tour-h').text_content())
        if card.locator('.tour-next').text_content() == 'Done':
            break
        card.locator('.tour-next').click()


def test_the_tour_card_switches_language_on_the_same_step(admin_page):
    page = admin_page
    page.set_viewport_size({'width': 390, 'height': 900})
    page.goto('/work-arrangement/schedule?tour=1&step=3')
    card = page.locator('.tour-card')
    expect(card.locator('.tour-h')).to_have_text('Download ANNEX C')
    card.locator('.tour-lang').click()                         # "Filipino"
    expect(card.locator('.tour-h')).to_have_text(tours.tour_for('work_arrangement_schedule', 'fil')[2]['title'])
    expect(card.locator('.tour-lang')).to_have_text('English')
    card.locator('.tour-lang').click()
    expect(card.locator('.tour-h')).to_have_text('Download ANNEX C')
