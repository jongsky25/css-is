# Owl at 700 wellness points

Start the next session with this request:

> Design two selectable 700-point owl forms. Show both beside the current 400-point owl at the same scale. Then show each owl taking off, flying, landing, blinking, and turning its face toward me. Let me review the artwork and motion before implementation.

## Artwork review

Render the actual [stage-six owl](../../templates/_avatar_species/owl.html) without a costume. Its brow tufts, pale facial disc, gold eyes, and talons on a forked branch give the new forms a recognizable starting point. Give each candidate a distinct silhouette that reads at 84 px. Show the three perched owls in identical viewports with their feet at the same height. Include the 84 px home hero, the 170 px wellness view, and a close-up. Measure visible bird height with the perch and shadow excluded.

For each candidate, show a short flight loop with a push from the perch, an upstroke, a downstroke, a glide, and talons reaching for the branch on landing. Show a separate close-up of a slow blink, the facial disc turning toward either side, a tap response, and a sustained hold followed by release. Leave the names and final designs open for review.

## After artwork approval

Use the [dog form picker](../../templates/_companion_customizer.html) and its [owner tests](../../tests/test_honey_farmdog.py) as the model. At 700 current wellness points, offer both approved forms, preview either on the profile, and save the owner's choice independently of name and accessories. Carry the selected form through home, wellness, the growth ladder, the leaderboard label, and the office floor. The dog work is in [PR #774](https://github.com/jongsky25/css-is/pull/774) and [PR #775](https://github.com/jongsky25/css-is/pull/775).

Use the [Vesper wing layers](../../templates/_avatar_species/bat_mature.html) as a flight reference. Preserve the owl's existing pointer-follow turn, slow blink, perch, care, and equipment anchors. Check both wing extremes for gaps and clipping. Exercise taps on both sides, hold and release, keyboard play, static previews, and reduced motion using the [shared interaction controls](../../static/js/avatars.js).

Test an existing owl owner at 399, 400, 699, 700, and above. The regular owner's form picker unlocks at stage seven, wellness level stays capped at six, and super administrators keep their existing mature preview. Save each form, reload, and verify its artwork and label. Include one release note and run the repository's required checks.
