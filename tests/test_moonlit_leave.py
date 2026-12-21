"""The New Year shore stays moonlit and its seasonal glow follows live preferences."""
from playwright.sync_api import expect, sync_playwright

from tests.test_appearance import submit
from tests.test_office_floor_browser import office_server, enter_home_scene


def test_moonlit_shore_and_live_fallback(office_server, admin, tmp_path):
    origin, cookies, _ = office_server

    def publish(**options):
        assert submit(admin, 'publish', theme='newyear', outfit='default', artwork_present='1',
                      **options).status_code == 303

    publish(artwork='1', effects='1')
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, reduced_motion='reduce')
        ctx.add_cookies([cookies[0]])
        ctx.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = ctx.new_page()
        page.clock.set_fixed_time('2026-12-09T04:00:00Z')
        page.goto(origin + '/office')
        enter_home_scene(page)
        page.locator('[data-scale="fit"]').tap()
        beach = page.locator('.of-scene-leave')
        sea = beach.locator('.beach-sea')
        expect(sea).to_have_attribute('data-sky-body', 'moon')
        # Santa's Christmas countdown also flies over the New Year bay.
        expect(sea).to_have_attribute('aria-label', 'Moonlit bay in Manila, with Santa towing a banner: 16 days until Christmas')
        expect(sea.locator('.beach-flight')).to_be_visible()
        expect(sea.locator('.beach-countdown-days')).to_have_text('16 days')
        # Once Christmas is over, the sleigh leaves the New Year sky.
        for instant, flying in (('2026-12-25T15:59:00Z', True), ('2026-12-25T16:00:00Z', False),
                                ('2027-01-01T04:00:00Z', False)):
            page.clock.set_fixed_time(instant)
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            if flying:
                expect(sea.locator('.beach-flight')).to_be_visible()
                expect(sea.locator('.beach-countdown-days')).to_have_text('Christmas')
            else:
                expect(sea.locator('.beach-flight')).to_be_hidden()
                expect(sea).to_have_attribute('aria-label', 'Moonlit bay in Manila')
        page.clock.set_fixed_time('2026-12-09T04:00:00Z')
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        terrain = beach.locator('.of-map')
        url = '/static/img/seasonal/moonlit-leave.webp'
        assert url in terrain.evaluate("el=>getComputedStyle(el,'::before').backgroundImage")
        page.evaluate('async src=>{const img=new Image();img.src=src;await img.decode()}', url)
        foam = beach.locator('.beach-surf')

        # A visibility refresh can still be in flight after the clock changes.
        # Publish the real settings and refocus until the page picks them up.
        def wait_for_switch_off(key):
            page.wait_for_function("""key => {
                if (document.documentElement.dataset[key] === '0') return true;
                window.dispatchEvent(new Event('focus'));
                return false;
            }""", arg=key, polling=250)

        expect(page.locator("html")).to_have_attribute("data-season-effects", "1")
        glowing = foam.evaluate('el=>el.toDataURL()')
        publish(artwork='1')
        wait_for_switch_off('seasonEffects')
        expect(page.locator('html')).to_have_attribute('data-season-artwork', '1')
        page.wait_for_function('previous=>document.querySelector(".beach-surf").toDataURL()!==previous', arg=glowing)
        beach.locator('[data-item="kayak"].beach-landmark').tap()
        expect(beach.locator('.of-mate.me .beach-paddle')).to_be_visible()
        beach.get_by_role('button', name='Return to shore', exact=True).tap()
        page.set_viewport_size({'width': 1080, 'height': 1000})
        beach.locator('.beach-frame').screenshot(path=tmp_path/'moonlit-beach.png')
        publish()
        wait_for_switch_off('seasonArtwork')
        expect(sea).to_have_attribute('data-sky-body', 'sun')
        assert 'map-leave.webp' in terrain.evaluate("el=>getComputedStyle(el,'::before').backgroundImage")
        browser.close()
