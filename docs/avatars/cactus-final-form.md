# Two painted cactus forms at 700 wellness points

## Start the next session

> Design two selectable, hand-painted 700-point cactus forms. Show both beside the actual 400-point cactus at the same scale. Give me a stretch and watering reel and a phone study where I can tap and hold on either side. Let me review the artwork and motion before implementation.

## Artwork for review

Render the stage-six cactus with its plain terracotta pot and accessories and regalia off. Its ribbed column, two upturned arms, pale spine clusters, pink crown flower and smaller flower on the taller arm make it recognizable at phone size. Try a tall candelabra form with clear gaps between its arms and a compact barrel cluster with an off-center crown of flowers. These are starting points for the artist. Give each a working name and let painted highlights describe the ribs. Check that the spines and petals remain legible in the 84 px home view. [Current cactus renderer](../../templates/_avatar_species/cactus.html) · [Painted succulent references](../../static/avatars/succulent/)

Place all three in identical 120 × 140 viewBoxes with the same pot and soil line. Show the 84 px home view, the 170 px wellness view and a close-up. Report plant width from outermost spine to outermost spine and height from soil to highest tip or petal. Exclude the pot, shadow and water drops. Display the comparison and link the full-resolution artwork.

## Motion and phone study

- **Reel.** Show the original stretch beside both candidates. Give each new cactus a gentle stretch and a watering response. Keep the base planted and the pot still as the ribs subtly fill out. Let the petals nod after the heavier body settles. Check that spine clusters stay on their ribs, the flowers stay attached, and the full silhouette fits the frame at maximum lean. [Current idle reactions and plant gait](../../static/js/avatars.js) · [Stretch and watering effects](../../templates/_avatars.html)
- **Phone study.** Let the owner select any cactus and replay its motion. On either candidate, tap a side to turn the crown slightly toward it, hold to deepen the lean, and release to ease upright. Reverse sides mid-lean and inspect how the far ribs and petals pass behind the near ones. Give the owner a phone link for artwork and motion approval before editing the application.

## After approval

Keep the original six stages. Route stage seven to its own renderer before the current macro indexes its six crown heights. At 700 current wellness points, offer both forms in the profile picker. Persist the choice independently of the companion name, equipment and seasonal appearance. Carry the chosen artwork through home, wellness, the growth ladder and office floor, and use its stage name on the leaderboard. Preserve watering, the root-foot plod and the pot and ornament anchors. [Plant equipment placement](../../templates/_avatars_shared.html) · [Profile picker](../../templates/_companion_customizer.html) · [Succulent owner tests](../../tests/test_succulent_forms.py)

Verify 399, 400, 699, 700 and 701 points, administrator preview and the level-six wellness cap. Check both saved choices after reload, pot wraps and ornaments, watering, two-sided touch, keyboard play, drag, static previews and reduced motion. Add the implementation release note and run the repository checks.
