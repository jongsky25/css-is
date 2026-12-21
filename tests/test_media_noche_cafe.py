"""The seasonal café uses the same room artwork for furniture and seated companions."""
from playwright.sync_api import expect, sync_playwright

from tests.test_appearance import submit
from tests.test_office_floor_browser import office_server


def test_media_noche_cafe(office_server, admin, tmp_path):
    origin, cookies, _ = office_server
    assert submit(admin, 'publish', theme='newyear', outfit='default', artwork_present='1',
                  artwork='1', effects='1').status_code == 303
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True)
        context.add_cookies([cookies[0]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + '/office')
        page.locator('#of-destinations [data-scene=cafe]').tap()
        room = page.locator('#of-scene-cafe .of-map')
        asset = '/static/img/seasonal/media-noche-cafe.webp'
        for layer in (room, room.locator('.cafe-foreground').first):
            assert asset in layer.evaluate('el => getComputedStyle(el).backgroundImage')
        assert page.evaluate('async url => {const im=new Image(); im.src=url; await im.decode(); return im.width/im.height}', asset) == 4/3
        steam = room.locator('.cafe-midnight-steam')
        spark = room.locator('.cafe-window-spark')
        expect(steam).to_have_css('animation-name', 'cafe-midnight-steam')
        expect(spark).to_have_css('animation-name', 'of-sky-bloom')
        room.get_by_role('button', name='Get coffee').tap()
        expect(page.locator('#of-viewer-status')).to_have_text('Your coffee is ready.')
        room.get_by_role('button', name='Take a pastry').tap()
        page.get_by_role('button', name='Butter croissant').tap()
        expect(page.locator('#of-viewer-status')).to_contain_text('croissant')
        page.set_viewport_size({'width': 1200, 'height': 900})
        page.get_by_role('button', name='Fit floor').click()
        room.screenshot(path=tmp_path/'media-noche-cafe.png')
        page.emulate_media(reduced_motion='reduce')
        for effect in (steam, spark):
            expect(effect).to_have_css('animation-name', 'none')
        page.emulate_media(reduced_motion='no-preference')
        page.evaluate("document.documentElement.dataset.seasonEffects='0'")
        expect(spark).to_have_css('animation-name', 'none')
        page.evaluate("document.documentElement.dataset.seasonArtwork='0'")
        assert 'map-cafe.webp' in room.evaluate('el => getComputedStyle(el).backgroundImage')
        browser.close()
