"""Keyboard navigation to real document controls never submits an action."""
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from tests.test_document_guidance_routes import detail_record

pw=pytest.importorskip('playwright.sync_api')


@pytest.fixture(scope='module')
def browser():
    with pw.sync_playwright() as playwright:
        system=Path('/usr/bin/chromium')
        try:
            browser=playwright.chromium.launch(executable_path=str(system) if system.exists() else None)
        except pw.Error as exc:
            if "Executable doesn't exist" in str(exc):
                pytest.skip('Install Chromium with python -m playwright install chromium')
            raise
        yield browser
        browser.close()


@pytest.mark.parametrize('width,theme,action',[(390,'light','attach'),(1280,'dark','attach'),(390,'light','contribution')])
def test_guidance_keyboard_link_reveals_and_focuses_existing_form(browser,detail_record,viewer,width,theme,action):
    c,user,doc,url=detail_record
    if action=='contribution':
        c.execute("UPDATE document SET direction='IN',policy_json=? WHERE id=?",('{"closure":[]}',doc['id']));c.commit()
        aid=c.execute('SELECT id FROM document_assignment WHERE document_id=?',(doc['id'],)).fetchone()[0]
        selector='#document-contribution-'+str(aid)
        link_selector='#document-next a[href^="#document-contribution-"]'
        field='textarea[name=outcome]'
    else:
        selector='#document-action-attach'
        link_selector='#document-next a.doc-next-action'
        field='input[name=url]'
    context=browser.new_context(viewport={'width':width,'height':850},color_scheme=theme)
    page=context.new_page()
    posts=[];errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    def serve(route):
        request=route.request;parts=urlsplit(request.url)
        if parts.hostname!='office.test':route.abort();return
        if request.method!='GET':posts.append(request.url);route.abort();return
        response=viewer.get(parts.path+('?' + parts.query if parts.query else ''),follow_redirects=False)
        route.fulfill(status=response.status_code,body=response.content,
            headers={k:v for k,v in response.headers.items() if k.lower() not in ('content-length','content-encoding','set-cookie')})
    page.route('**/*',serve)
    try:
        page.goto('http://office.test'+url)
        target=page.locator(selector)
        if action == 'attach':
            assert target.evaluate('element => element.open && element.parentElement.id === "document-current-action"')
        link=page.locator(link_selector)
        link.focus();link.press('Enter')
        page.wait_for_function("selector => document.activeElement === document.querySelector(selector + ' > summary')", arg=selector)
        assert target.evaluate('element => element.open && (!element.closest(".doc-secondary") || element.closest(".doc-secondary").open)')
        assert target.locator(field).is_visible()
        assert not posts
        assert target.locator('summary').evaluate('element => element.tabIndex') == 0
        target.evaluate('element => element.open = false')
        link.click()
        page.wait_for_function("selector => document.querySelector(selector).open", arg=selector)
        # Arrival with a bookmarked action also opens the actual control.
        page.reload()
        page.wait_for_function("selector => document.activeElement === document.querySelector(selector + ' > summary')", arg=selector)
        # A malformed or missing fragment must not break the page script.
        page.evaluate("location.hash = '%E0%A4%A'")
        page.wait_for_timeout(50)
        page.evaluate("location.hash = 'missing-action'")
        page.wait_for_timeout(50)
        assert not errors
        assert not posts
        assert c.execute('SELECT revision FROM document WHERE id=?',(doc['id'],)).fetchone()[0]==doc['revision']
        panel=page.locator('#document-next')
        assert panel.evaluate('element => element.scrollWidth <= element.clientWidth')
    finally:
        context.close()


def test_person_picker_narrows_as_you_type_and_chooses_a_single_match(browser,detail_record,viewer):
    import storage as st
    c,user,doc,url=detail_record
    for name in ('alma','bert','carmen','dario','elena','fidel','gloria','hector','ines'):
        st.create_admin_user(c,f'{name}@test.local','x','x','admin')
    context=browser.new_context(viewport={'width':390,'height':850})
    page=context.new_page();errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    def serve(route):
        request=route.request;parts=urlsplit(request.url)
        if parts.hostname!='office.test' or request.method!='GET':route.abort();return
        response=viewer.get(parts.path+('?' + parts.query if parts.query else ''),follow_redirects=False)
        route.fulfill(status=response.status_code,body=response.content,
            headers={k:v for k,v in response.headers.items() if k.lower() not in ('content-length','content-encoding','set-cookie')})
    page.route('**/*',serve)
    try:
        page.goto('http://office.test'+url+'#document-action-assign')  # opens the form and its section
        form=page.locator('#document-action-assign')
        form.locator('input.doc-person-search').wait_for(state='visible')
        search=form.locator('input.doc-person-search')
        select=form.locator('select[name=user_id]')
        assert search.get_attribute('aria-label')=='Search Person'
        search.fill('glo')
        assert select.locator('option:not([hidden])').count()==2  # "Choose a person" and Gloria
        assert select.input_value()==str(c.execute("SELECT id FROM admin_user WHERE username='gloria@test.local'").fetchone()[0])
        search.fill('nobody')  # the chosen person no longer matches, so nothing stays chosen
        assert select.input_value()=='' and select.locator('option:not([hidden])').count()==1
        search.fill('')
        assert select.locator('option:not([hidden])').count()>9
        assert not errors
    finally:
        context.close()
