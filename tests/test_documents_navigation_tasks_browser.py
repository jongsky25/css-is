"""Three first-visit tasks: my items, new mail, find a letter (plan item 2.2/2.4)."""
from urllib.parse import urlsplit

import pytest

from tests.test_document_guidance_browser import browser
from tests.test_document_guidance_routes import detail_record


def open_page(browser, viewer, width):
    context = browser.new_context(viewport={'width': width, 'height': 844})
    page = context.new_page(); posts = []
    def serve(route):
        request = route.request; parts = urlsplit(request.url)
        if parts.hostname != 'office.test': route.abort(); return
        if request.method != 'GET': posts.append(request.url); route.abort(); return
        response = viewer.get(parts.path + ('?' + parts.query if parts.query else ''), follow_redirects=False)
        route.fulfill(status=response.status_code, body=response.content,
                      headers={k: v for k, v in response.headers.items()
                               if k.lower() not in ('content-length', 'content-encoding', 'set-cookie')})
    page.route('**/*', serve)
    return context, page, posts


@pytest.mark.parametrize('width', [390, 1280])
def test_first_visit_tasks_find_their_place(browser, detail_record, viewer, width):
    conn, user, doc, url = detail_record
    context, page, posts = open_page(browser, viewer, width)
    phone = width < 600
    nav_name = 'Documents shortcuts' if phone else 'Documents'
    try:
        # Documents opens on For me (the launcher link), which builds the step index
        # that the badge reads on every other Documents page.
        page.goto('http://office.test/documents/actions')
        page.goto('http://office.test/documents/dashboard')
        nav = page.get_by_role('navigation', name=nav_name, exact=True)
        # 1. "Where are my items?" -> For me, with a count badge.
        for_me = nav.get_by_role('link', name='For me', exact=False)
        assert for_me.locator('.doc-badge').count() == 1
        for_me.click(); page.wait_for_url('**/documents/actions')
        assert page.get_by_role('heading', name='For me', exact=True).is_visible()
        # 2. "Where is new mail?" -> Inbox.
        page.get_by_role('navigation', name=nav_name, exact=True).get_by_role('link', name='Inbox').click()
        page.wait_for_url('**/documents/intake')
        # 3. "Find a letter" -> Search on phones, Records on desktop.
        nav = page.get_by_role('navigation', name=nav_name, exact=True)
        nav.get_by_role('link', name='Search' if phone else 'Records', exact=True).click()
        page.wait_for_url(lambda current: urlsplit(current).path == '/documents')
        search = page.locator('#records-search')
        assert search.is_visible()
        search.fill(doc['subject'][:12]); search.press('Enter')
        page.wait_for_url('**/documents?*q=*')
        assert page.locator(f'#document-row-{doc["id"]}').is_visible()
        if phone:
            # Overview and Settings sit under More; the bar never hides the last row.
            bar = page.locator('.doc-bottom-bar')
            bar.get_by_text('More', exact=True).click()
            assert bar.get_by_role('link', name='Overview', exact=True).is_visible()
            top = bar.bounding_box()['y']
            float_box = page.locator('.sf-float').bounding_box()
            assert float_box is None or float_box['y'] + float_box['height'] <= top
            for target in bar.locator('a,summary').all():
                box = target.bounding_box()
                if box: assert box['height'] >= 44 and box['width'] >= 44
        else:
            assert page.locator('.doc-bottom-bar').is_hidden()
        assert not posts
    finally:
        context.close()
