# Two fish forms at 700 wellness points

Start a new session with this request.

> Design two selectable 700-point fish forms in the soft, rounded style of Honeyruff and Pearlwing. Show both beside the actual 400-point goldfish at the same scale. Then show each fish pushing off, swimming, gliding, turning, settling into a hover, blinking and turning toward touch. Let me review the artwork and motion before implementation.

## Artwork and motion for review

Render the stage-six goldfish with accessories off. Its gold-orange body, pale belly stripe, forked tail, rosy cheek and small smile are family traits. Give each candidate a distinct outline that survives at 84 px. A deep-bodied fish with a short fan tail and a sleeker fish with flowing fins are possible directions. Use working names until the owner chooses. [Goldfish artwork](../../templates/_avatar_species/fish.html) · [Approved owl artwork](../../static/avatars/owl/) · [Approved bird forms](https://github.com/jongsky25/css-is/pull/780)

- **Same-scale image.** Place all three in identical 120 × 140 viewBoxes, facing the same way with their bodies centered on the same horizontal guide. Show the 84 px home view, the 170 px wellness view and a close-up. Report each fish’s visible width and height including fins, excluding water, bubbles and shadow.
- **Short motion reel.** Show all three starting from hover, pushing water with their tails, swimming through a turn, gliding and braking with their fins. Keep the tail base and fin roots attached throughout. Check both tail extremes in the actual avatar viewport and include a blink and bubbles.
- **Phone-friendly interactive study.** Let the reviewer select any of the three and replay its swim. Tap either side to turn, hold to draw the fish closer, then release to return to hover. Keep the resting water backdrop stationary as the fish moves. The current fish follows a figure-eight and can explore the page and return. [Shared interactions](../../static/js/avatars.js) · [Avatar viewport and water](../../templates/_avatars.html)

Give the owner the image, reel and interactive study. Ask for artwork and motion approval before integrating the two forms.

## After approval

Use the bird owner flow from PR #780. Add the stage-seven fish renderer alongside the six existing stages. At 700 current wellness points, offer both choices in the profile picker and save the owner’s choice independently of name, equipment and seasonal appearance. Carry the selected artwork through home, wellness, the growth ladder and the office floor, and use its stage name on the leaderboard. [Mature bird renderer](../../templates/_avatar_species/bird_mature.html) · [Picker](../../templates/_companion_customizer.html) · [Owner tests](../../tests/test_bird_forms.py)

Check 399, 400, 699, 700 and 701 points, the administrator preview and the level-six wellness cap. Verify both choices after reload, static previews, equipment and feeding anchors, touch and keyboard play, reduced motion, fin bounds, and swimming out of the card and returning home. Include a release note and run the repository checks.
