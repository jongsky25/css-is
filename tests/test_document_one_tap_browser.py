"""One tap from For me: mark an instruction read, and undo it, without leaving the feed (plan item 3.2)."""
from urllib.parse import urlsplit

import pytest

from tests.test_document_guidance_browser import browser
from tests.test_document_guidance_routes import detail_record
from tests.test_document_one_tap_routes import instruction


@pytest.mark.parametrize('width', [390, 1280])
def test_mark_read_from_the_feed_in_one_tap(browser, detail_record, viewer, width):
    c, user, doc, url = detail_record
    iid = instruction(c, user, doc, 'Check the annex before Friday')
    context = browser.new_context(viewport={'width': width, 'height': 844})
    page = context.new_page(); errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    def serve(route):
        request = route.request; parts = urlsplit(request.url)
        if parts.hostname != 'office.test': route.abort(); return
        target = parts.path + ('?' + parts.query if parts.query else '')
        if request.method == 'POST':
            response = viewer.post(target, content=request.post_data_buffer,
                                   headers={'content-type': request.headers['content-type']}, follow_redirects=False)
        else:
            response = viewer.get(target, follow_redirects=False)
        headers = {k: v for k, v in response.headers.items() if k.lower() not in ('content-length', 'content-encoding', 'set-cookie')}
        if response.status_code == 303:
            # Chromium does not follow a fulfilled redirect after a form POST, so
            # the harness stands in for the browser following the 303.
            location = response.headers['location']
            assert location.startswith('/')
            route.fulfill(status=200, content_type='text/html',
                          body=f'<meta http-equiv="refresh" content="0;url=http://office.test{location}">')
            return
        route.fulfill(status=response.status_code, body=response.content, headers=headers)
    page.route('**/*', serve)
    try:
        page.goto('http://office.test/documents/actions')
        card = page.locator('.doc-action-card', has_text='Check the annex').first
        if not card.locator('.doc-card-quick button', has_text='Mark read').is_visible():
            card.locator('.doc-card-more summary').click()
        button = card.get_by_role('button', name='Mark read', exact=True)
        button.scroll_into_view_if_needed()
        box = button.bounding_box()
        assert box['height'] >= 44
        hit = page.evaluate('([x, y]) => document.elementFromPoint(x, y).closest("button")?.textContent',
                            [box['x'] + box['width'] / 2, box['y'] + box['height'] / 2])
        assert hit == 'Mark read'
        button.click()
        page.wait_for_url('**/documents/actions?*done=read*')
        assert page.get_by_role('status').filter(has_text='Instruction marked read.').count() == 1
        assert page.locator(f'[id$="-instruction-{iid}"]').count() == 0
        assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
        assert c.execute('SELECT 1 FROM document_instruction_read WHERE directive_id=?', (iid,)).fetchone()
        # A mistaken tap is one more tap to undo.
        undo = page.locator('.doc-notice').get_by_role('button', name='Undo', exact=True)
        assert undo.bounding_box()['height'] >= 44
        undo.click()
        page.wait_for_url('**/documents/actions?*done=undone*')
        assert not c.execute('SELECT 1 FROM document_instruction_read WHERE directive_id=?', (iid,)).fetchone()
        assert page.locator(f'[id$="-instruction-{iid}"]').count() == 1
        assert errors == []
    finally:
        context.close()
