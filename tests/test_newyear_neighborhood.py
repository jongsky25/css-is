"""Responsive art, motion preferences and destinations on the New Year map."""
from playwright.sync_api import expect, sync_playwright

from tests.test_appearance import submit
from tests.test_office_floor_browser import office_server


def test_newyear_neighborhood(office_server, admin, tmp_path):
    origin, cookies, _ = office_server
    assert submit(admin, 'publish', theme='newyear', outfit='default', artwork_present='1',
                  artwork='1', effects='1').status_code == 303
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context()
        context.add_cookies([cookies[1]])
        context.add_init_script("localStorage.setItem('css_tour_optout','1')")
        page = context.new_page()
        page.goto(origin + '/office')
        overview = page.locator('#of-neighborhood')
        destinations = page.locator('#of-destinations')
        life = overview.locator('.of-map-life')
        for width, height, orientation in [(1440, 900, 'landscape'), (390, 844, 'portrait')]:
            page.set_viewport_size({'width': width, 'height': height})
            suffix = '-portrait' if orientation == 'portrait' else ''
            asset = f'/static/img/seasonal/newyear-neighborhood{suffix}.webp'
            assert asset in destinations.evaluate('el => getComputedStyle(el).backgroundImage')
            page.evaluate('async src => { const img = new Image(); img.src = src; await img.decode(); }', asset)
            harbor = overview.locator('.of-harbor-' + orientation)
            expect(harbor).to_be_visible()
            expect(harbor.locator('.of-berth')).to_be_hidden()
            assert harbor.locator('.of-ferry').evaluate('el => getComputedStyle(el).animationName') == 'of-ferry-crossing'
            assert life.evaluate("el => getComputedStyle(el,'::before').animationName") == 'of-sky-bloom'
            page.screenshot(path=tmp_path / f'newyear-map-{orientation}.png')
            for scene in ('office', 'field', 'leave', 'cafe'):
                overview.locator(f'button[data-scene="{scene}"]').click()
                expect(page.locator('#of-room')).to_have_attribute('data-scene', scene)
                if scene == 'leave':
                    show = page.locator('#of-viewer .beach-fireworks')
                    expect(show).to_be_visible()
                    shells = show.locator('.bay-fireworks').all()
                    assert len(shells) == 3
                    assert len({shell.bounding_box()['x'] for shell in shells}) == 3
                    launches = show.locator('.bay-launch').evaluate_all(
                        "els => els.map(el => [getComputedStyle(el).animationName, getComputedStyle(el).animationDelay])")
                    assert all(name == 'bay-rise' for name, _ in launches)
                    assert len({delay for _, delay in launches}) == 3
                    page.emulate_media(reduced_motion='reduce')
                    expect(show).to_be_hidden()
                    page.emulate_media(reduced_motion='no-preference')
                    page.evaluate("document.documentElement.dataset.seasonEffects='0'")
                    expect(show).to_be_hidden()
                    page.evaluate("document.documentElement.dataset.seasonEffects='1'")
                    if orientation == 'portrait':
                        page.locator('#of-viewer [data-scale="fit"]').click()
                        expect(page.locator('#of-viewer [data-scale="fit"]')).to_have_text('Fill screen')
                        # Capture an open shell at a repeatable point in the show.
                        show.evaluate("el => el.getAnimations({subtree:true}).forEach(a => { a.pause(); a.currentTime = 1650; })")
                        page.locator('#of-viewer').screenshot(path=tmp_path / 'newyear-beach-show.png')
                page.locator('#of-exit').click()
                expect(overview).to_be_visible()
        page.emulate_media(reduced_motion='reduce')
        assert life.evaluate("el => getComputedStyle(el,'::before').animationName") == 'none'
        assert harbor.locator('.of-ferry').evaluate('el => getComputedStyle(el).animationName') == 'none'
        page.emulate_media(reduced_motion='no-preference')
        page.evaluate("document.documentElement.dataset.seasonEffects='0'")
        assert life.evaluate("el => getComputedStyle(el,'::before').content") == 'none'
        page.evaluate("document.documentElement.dataset.seasonArtwork='0'")
        assert 'office-neighborhood-portrait.webp' in destinations.evaluate('el => getComputedStyle(el).backgroundImage')
        expect(harbor.locator('.of-berth')).to_be_visible()
        browser.close()
