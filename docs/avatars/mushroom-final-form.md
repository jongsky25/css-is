# Two painted mushroom forms at 700 wellness points

## Start the next session

> Design two selectable, hand-painted 700-point mushroom forms. Show both beside the actual 400-point mushroom at the same scale. Give me a cap-wobble and spore-puff reel and a phone study where I can tap and hold on either side. Let me review the artwork and motion before implementation.

## Artwork for review

The stage-six mushroom has a peach cap with cream spots, gills visible under the rim, a smiling face on the pale stalk and two smaller mushrooms at the soil line. Keep the face readable at 84 px. Try a broad, low canopy with a curled rim for one candidate, and a taller bell-shaped cap with two smaller offset caps for the other. Give the caps volume with painted light and shadow. Treat these silhouettes and their names as working proposals. [Current mushroom renderer](../../templates/_avatar_species/mushroom.html) · [Painted companion references](../../static/avatars/owl/)

Render the actual stage-six mushroom with the plain pot and accessories off. Use the same pot and soil line for all three forms in identical 120 × 140 viewBoxes. Show the 84 px home view, the 170 px wellness view and a close-up. Report the visible cluster’s width and its height above the soil, excluding the pot, shadow and airborne spores. Display the comparison and link the full-resolution image.

## Motion and phone study

- **Reel.** Show all three at rest, then show the original blink, cap wobble and spore puff alongside the candidates. On each new form, let the stalk bend from the soil, the cap lag and the far rim lift just enough to reveal the gills. Give the smaller caps their own settling rhythm. Keep the pot steady during the lean. Include a short root-foot plod to check how the cap carries its weight in motion. [Current reactions and gait](../../static/js/avatars.js) · [Plant movement and effects](../../templates/_avatars.html)
- **Phone study.** Let the owner select any of the three mushrooms and replay its motion. For each candidate, a tap on either side should draw the face and cap toward that side. A hold should deepen the lean, and release should ease it upright with a small spore puff. Test switching sides mid-lean, cap-to-stalk contact, and clearance above the tallest pose. Share a phone link and ask for artwork and motion approval before changing the application.

## After approval

Keep the six existing stages. Add a separate stage-seven renderer before the original macro indexes its six growth sizes. Unlock both forms at 700 current wellness points and save the choice independently of companion name, pot, ornaments and seasonal appearance. Show the chosen form on home, wellness, the growth ladder and the office floor, and use its stage name on the leaderboard. Preserve watering and plant equipment placement. [Plant finishing and equipment anchors](../../templates/_avatars_shared.html) · [Profile picker](../../templates/_companion_customizer.html) · [Owner selection tests](../../tests/test_fish_forms.py)

Verify 399, 400, 699, 700 and 701 points, administrator preview and the level-six wellness cap. Check both selections after reload, including pot wraps and ornaments. Exercise tap, hold, release, keyboard play, watering, drag, static previews and reduced motion. Add the implementation release note and run the repository checks.
