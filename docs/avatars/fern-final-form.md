# Two painted fern forms at 700 wellness points

## Start the next session

> Design two selectable, hand-painted 700-point fern forms. Show both beside the actual 400-point fern at the same scale. Give me a reel showing the fronds rippling and responding to watering, plus a phone study where I can tap and hold on either side. Let me review the artwork and motion before implementation.

## Artwork for review

Render the stage-six fern in its plain terracotta pot with accessories and regalia off. Six fronds rise from a single crown, each with paired leaflets and a pointed tip. Try an upright fan with broad, blue-green fronds and a softer green cascade with long outer fronds arching past the rim. Treat these as working directions. At 84 px, leave enough daylight between fronds to see where each one bends. Use a lighter midrib and a darker underside to give the leaflets depth. [Current fern renderer](../../templates/_avatar_species/fern.html) · [Painted bonsai references](../../static/avatars/bonsai/)

Place all three in identical 120 × 140 viewBoxes with the same pot and soil line. Show the 84 px home view, the 170 px wellness view and a close-up. Report the visible foliage span and height, including any fronds hanging below the rim. Exclude the pot, ground shadow and water drops. Display the comparison and link the full-resolution artwork.

## Motion and phone study

- **Reel.** Show the original staggered ripple beside both candidates. Animate a breeze crossing the fan, then a watering reaction in which a frond dips under a drop and springs back. Keep the crown planted. Let the bend travel along the midrib to the tip, with the smaller leaflets settling last. Check the outer tips at maximum bend and the overlap where near fronds cross far ones. [Current idle reactions and plant gait](../../static/js/avatars.js) · [Frond ripple and watering effects](../../templates/_avatars.html)
- **Phone study.** Let the owner select any fern and replay its movement. On each candidate, tap one side to start a ripple in the nearest fronds. Hold to sustain a gentle lean, then release to let the fronds settle. Keep the pot still and try reversing sides mid-lean to check continuity. Share a phone link for artwork and motion approval before editing the application.

## After approval

Keep the six existing stages. Route stage seven to its own renderer before the current macro indexes its six sets of frond lengths and angles. At 700 current wellness points, offer both forms in the profile picker and save the choice independently of the companion name, equipment and seasonal appearance. Carry the selected artwork through home, wellness, the growth ladder and office floor, and use its stage name on the leaderboard. Preserve watering, the root-foot plod and the pot and ornament anchors. [Plant equipment placement](../../templates/_avatars_shared.html) · [Profile picker](../../templates/_companion_customizer.html) · [Blossom plant owner tests](../../tests/test_blossom_forms.py)

Verify 399, 400, 699, 700 and 701 points, administrator preview and the level-six wellness cap. Check both choices after reload, pot wraps and ornaments, watering, two-sided touch, keyboard play, drag, static previews and reduced motion. Add the implementation release note and run the repository checks.
