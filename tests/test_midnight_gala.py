"""Midnight Gala renders on seasonal companions and follows the editor selection."""
import xml.etree.ElementTree as ET

import appearance
import companion_wardrobe as wardrobe


def test_gala_fits_every_species_and_growth_stage(app_mod):
    avatar = app_mod.templates.env.get_template('_avatars.html').module.avatar_svg
    month = appearance.accessory_month('newyear_gala')
    for kind in wardrobe.ANIMALS | wardrobe.PLANTS:
        color = 'ivory' if kind in wardrobe.PLANTS else 'navy'
        for stage in range(1, 7):
            svg = ET.fromstring(str(avatar(kind, stage, month, 'newyear_gala')))
            assert len(svg.findall(f'.//g[@data-gala-bow="{color}"]')) == 1
        for mode in ('none', 'personal'):
            svg = ET.fromstring(str(avatar(kind, 3, month, 'newyear_gala',
                                           preferences={'mode': mode, 'items': []})))
            assert svg.find('.//g[@data-gala-bow]') is None
