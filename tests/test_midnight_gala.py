"""Midnight Gala renders on seasonal companions and follows the editor selection."""
import xml.etree.ElementTree as ET

import appearance
import companion_wardrobe as wardrobe
from tests.test_appearance_browser import page_for, pw, seasonal_browser


def test_gala_fits_every_species_and_growth_stage(app_mod):
    avatar = app_mod.templates.env.get_template('_avatars.html').module.avatar_svg
    month = appearance.accessory_month('newyear')
    for kind in wardrobe.ANIMALS | wardrobe.PLANTS:
        color = 'ivory' if kind in wardrobe.PLANTS else 'navy'
        for stage in range(1, 7):
            svg = ET.fromstring(str(avatar(kind, stage, month, 'newyear')))
            assert len(svg.findall(f'.//g[@data-gala-bow="{color}"]')) == 1
        for mode in ('none', 'personal'):
            svg = ET.fromstring(str(avatar(kind, 3, month, 'newyear',
                                           preferences={'mode': mode, 'items': []})))
            assert svg.find('.//g[@data-gala-bow]') is None


def test_gala_matching_outfit_and_preview(admin, seasonal_browser):
    context, page = page_for(seasonal_browser, admin, viewport={'width': 390, 'height': 844})
    try:
        page.goto('http://testserver/admin/appearance')
        editor = page.locator('#appearance-editor')
        editor.locator('[name=theme][value=newyear]').check()
        editor.locator('[data-match-outfit]').click()
        pw.expect(editor.locator('[name=outfit]')).to_have_value('newyear')
        gallery = page.locator('[data-outfit-group=newyear]')
        pw.expect(gallery.locator('[data-pick-outfit=newyear]')).to_be_visible()
        assert gallery.locator('[data-gala-bow]').count() == 2
        page.get_by_role('button', name='Update preview', exact=True).click()
        pw.expect(page.frame_locator('#appearance-preview').locator('html')).to_have_attribute('data-season', 'newyear')
        assert admin.get('/appearance/current').json()['theme'] == 'default'
    finally:
        context.close()
