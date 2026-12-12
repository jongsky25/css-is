# Two painted succulent forms at 700 wellness points

## Start the next session

> Design two selectable, hand-painted 700-point succulent forms. Show both beside the actual 400-point succulent at the same scale. Give me a leaf-plumping and flower-sway reel and a phone study where I can tap and hold on either side. Let me review the artwork and motion before implementation.

## Artwork for review

Render the existing stage-six succulent in its shallow pot with accessories and regalia off. Look for the pink-tipped rosette, the small offset rosette near the soil, and the two pink flowers at different heights. Try a low, broad rosette with rounded blue-green leaves for one candidate, and a taller rosette with upright, rose-edged leaves for the other. Use working names. At 84 px, the outline and spacing of the leaves should distinguish the two even before color does. Paint the waxy highlights and the shadows where each leaf overlaps the one below it. [Current succulent renderer](../../templates/_avatar_species/succulent.html) · [Painted artwork references](../../static/avatars/owl/)

Place all three in identical 120 × 140 viewBoxes with the same shallow pot and soil line. Show the 84 px home view, the 170 px wellness view and a close-up. Report the visible plant width, including the offset, and the height from the soil to the highest leaf or bloom. Exclude the pot and ground shadow from those measurements. Display the comparison and link the full-resolution artwork.

## Motion and phone study

- **Reel.** Show the original plump reaction alongside both candidates. For each new form, show watering, the fleshy leaves swelling and easing back, and the bloom stalk bending with the weight of its flowers. Keep the rosette rooted and the pot steady. Let the flower heads settle a beat after the leaves. Check that the far leaves stay behind the center and the tallest bloom clears the frame. [Current motion and watering effects](../../templates/_avatars.html) · [Shared interactions](../../static/js/avatars.js)
- **Phone study.** Let the owner select any succulent and replay its motion. For both candidates, tap either side to draw the rosette slightly toward it, hold to deepen the lean, and release to settle. Try reversing sides mid-lean. Provide a phone link so the owner can judge the leaf overlap, pot stability and flower motion before approving the artwork.

## After approval

Keep all six existing stages. Dispatch stage seven before the original renderer indexes its six growth sizes. Unlock both forms at 700 current wellness points and persist the selection independently of the companion name, pot, ornaments and seasonal appearance. Show the chosen form on home, wellness, the growth ladder and office floor, and use its stage name on the leaderboard. Preserve watering and the plant’s root-foot plod. [Plant equipment anchors](../../templates/_avatars_shared.html) · [Profile picker](../../templates/_companion_customizer.html) · [Owner selection tests](../../tests/test_fish_forms.py)

Verify 399, 400, 699, 700 and 701 points, administrator preview and the level-six wellness cap. Check both choices after reload, pot and ornament placement, watering, touch and hold on both sides, keyboard play, drag, static previews and reduced motion. Add the implementation release note and run the repository checks.
