# Two painted sunflower forms at 700 wellness points

## Start the next session

> Design two selectable, hand-painted 700-point sunflower forms. Show both beside the actual 400-point sunflower at the same scale. Give me a bloom-turn and watering reel and a phone study where I can tap and hold on either side. Let me review the artwork and motion before implementation.

## Artwork for review

Render the existing stage-six sunflower with its plain terracotta pot and the accessories and regalia off. It has one large golden flower with a dark seed disc, a smaller bloom on the right branch and leaves alternating along the stalk. Try a tall form crowned by a single broad, nodding flower and a shorter, branching form with several copper-tipped blooms. Treat these as working directions. At 84 px, check that the tall form’s disc stays readable and that the clustered heads have distinct outlines. [Current sunflower renderer](../../templates/_avatar_species/sunflower.html) · [Painted bonsai references](../../static/avatars/bonsai/)

Put all three plants in identical 120 × 140 viewBoxes with the same pot and soil line. Show the 84 px home view, the 170 px wellness view and a close-up. Report the visible plant width from its outermost leaves or petals and the height from soil to highest petal. Exclude the pot, shadow and water drops. Display the comparison and link the full-resolution artwork.

## Motion and phone study

- **Reel.** Show the original bloom turn and stretch alongside both candidates. Paint a three-quarter view so the seed disc foreshortens, the far petals overlap and the green bracts become visible behind the head. Keep the stalk rooted and the flower attached as it turns. Show the watering reaction, with the heavy flower settling after the stalk. Check petal clearance at the highest stretch and widest turn. [Current reactions and plant gait](../../static/js/avatars.js) · [Bloom turn and watering effects](../../templates/_avatars.html)
- **Phone study.** Let the owner select any sunflower and replay its motion. On either candidate, tap a side to turn the flower toward it as if following sunlight. Hold to deepen the lean, then release to let the head settle. Keep the pot still. Reverse sides mid-turn to check that the flower follows from its current pose. Give the owner a phone link for artwork and motion approval before changing the application.

## After approval

Keep the six existing stages. Dispatch stage seven before the original renderer indexes its six stalk heights. Unlock both forms at 700 current wellness points and save the form independently of companion name, equipment and seasonal appearance. Carry the chosen artwork through home, wellness, the growth ladder and office floor, and use its stage name on the leaderboard. Preserve watering, the root-foot plod, pot and ornament placement, and the seasonal accessory that follows the main bloom. [Plant equipment placement](../../templates/_avatars_shared.html) · [Profile picker](../../templates/_companion_customizer.html) · [Bonsai owner tests](../../tests/test_bonsai_forms.py)

Verify 399, 400, 699, 700 and 701 points, administrator preview and the level-six wellness cap. Check both choices after reload, equipment through a turn, watering, touch and hold on both sides, keyboard play, drag, static previews and reduced motion. Add the implementation release note and run the repository checks.
