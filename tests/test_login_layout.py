"""Sign-in layout and controls, using an isolated app and browser."""
from datetime import datetime

import pytest
from playwright.sync_api import expect

from tests.test_appearance_browser import page_for, seasonal_browser


@pytest.mark.parametrize('width,height,theme,scale', [
    (320, 568, 'light', 'md'),
    (390, 844, 'contrast', 'lg'),
    (1280, 800, 'dark', 'lg'),
])
def test_staff_sign_in(seasonal_browser, client, width, height, theme, scale):
    context, page = page_for(seasonal_browser, client, viewport=dict(width=width, height=height))
    try:
        page.add_init_script(f"localStorage.theme='{theme}'; localStorage.textscale='{scale}'")
        page.goto('http://testserver/login?next=/me')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert page.locator(".login-scene img:first-child").evaluate("image => image.naturalWidth > 0")
        expect(page.locator('[name=next]')).to_have_value('/me')
        expect(page.locator('#password')).to_have_attribute('autocomplete', 'current-password')
        submit = page.get_by_role('button', name='Sign in', exact=True)
        expect(submit).to_be_in_viewport(ratio=1)
        for selector in ('.settings summary', '.pw-toggle', '.login-recover', '.ver-pop summary'):
            assert page.locator(selector).bounding_box()['height'] >= 44
        page.get_by_label('Email', exact=True).focus()
        page.keyboard.press('Tab')
        expect(page.locator('#password')).to_be_focused()
        page.keyboard.press('Tab')
        page.keyboard.press('Space')
        expect(page.locator('#password')).to_have_attribute('type', 'text')
        page.get_by_role('button', name='Hide password').click()
        expect(page.locator('#password')).to_have_attribute('type', 'password')
        expect(page.get_by_role('link', name='Forgot your password?')).to_have_attribute('href', '/forgot')
        page.locator('.ver-pop summary').click()
        expect(page.locator('.ver-menu')).to_be_in_viewport()
    finally:
        context.close()


def test_first_account_guidance(seasonal_browser, client, app_mod, monkeypatch):
    monkeypatch.setattr(app_mod.st, 'count_admin_users', lambda conn: 0)
    context, page = page_for(seasonal_browser, client, viewport=dict(width=320, height=650))
    try:
        page.goto('http://testserver/login')
        expect(page.get_by_role('heading', name='Set up the first account')).to_be_visible()
        password = page.locator('#password')
        expect(password).to_have_attribute('autocomplete', 'new-password')
        expect(password).to_have_accessible_description('Use at least 8 characters.')
        password.fill('short')
        assert password.evaluate('input => input.validity.tooShort')
        expect(page.locator('a[href="/forgot"]')).to_have_count(0)
    finally:
        context.close()


@pytest.mark.parametrize('month,day,hour,period,decoration', [
    (6, 15, 4, 'night', None),
    (6, 15, 5, 'day', None),
    (10, 31, 17, 'day', 'halloween-pumpkins'),
    (12, 1, 18, 'night', 'christmas-garland'),
    (12, 31, 12, 'day', 'newyear-bunting'),
    (1, 7, 19, 'night', 'newyear-bunting'),
    (1, 8, 10, 'day', None),
])
def test_public_login_artwork(client, app_mod, monkeypatch, month, day, hour, period, decoration):
    monkeypatch.setattr(app_mod._tz, 'now_local', lambda: datetime(2026, month, day, hour))
    response = client.get('/login')
    assert response.status_code == 200
    assert f'/static/img/login-{period}.webp' in response.text
    assert response.text.count('/static/img/login-') == 1
    if decoration:
        assert f'/static/img/seasonal/{decoration}.svg' in response.text
    else:
        assert '/static/img/seasonal/' not in response.text
