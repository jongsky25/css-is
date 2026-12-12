# Two painted turtle forms at 700 wellness points

## Start the next session

> Design two selectable 700-point turtle forms in the hand-painted style of the other mature companions. Show both beside the actual 400-point turtle at the same scale. Give me a walking, turning and shell-tuck reel, plus a phone study where I can tap or hold on either side. Let me review the artwork and motion before implementation.

## Artwork and motion to review

Render stage six with accessories off. Carry forward its green skin, domed shell with a pale rim, segmented shell plates, small tail and smiling face. Try two silhouettes that read at 84 px. One direction is a tall, amber-brown dome with broad shell plates and stout feet. Another is a lower, longer jade shell with a tapered rim and a curious outstretched neck. Use working names and painted light and shadow to give each shell volume. [Current turtle renderer](../../templates/_avatar_species/turtle.html) · [Painted owl references](../../static/avatars/owl/) · [Painted dolphin references](../../static/avatars/dolphin/)

1. **Same-scale comparison.** Put all three turtles in identical 120 × 140 viewBoxes, facing the same way with their feet on one ground line. Show the 84 px home view, the 170 px wellness view and a close-up. Report nose-to-tail width and shell-top-to-foot height in viewBox units, excluding the ground shadow. Display the comparison in the conversation and link the full-resolution image.
2. **Walking and turning reel.** Show the original plod, head stretch and tuck beside both candidates. For the new forms, let a forefoot plant before the shell shifts its weight. Turn through a painted three-quarter and head-on pose so the far feet disappear behind the shell and reappear in stride. Show the head withdrawing under the shell rim, a pause and a blink as it peeks out. Inspect the shell edge and neck at the extreme poses. [Current gait and reactions](../../static/js/avatars.js) · [Turtle hide and plod styles](../../templates/_avatars.html) · [Painted dog turn from PR #789](https://github.com/jongsky25/css-is/pull/789)
3. **Phone study.** Let the owner select any turtle and replay its movement. For each candidate, a tap should draw its gaze and turn it toward that side. A hold should draw its head closer, and release should ease it back to rest. Try reversing direction mid-turn. Provide a phone link so the owner can judge the feet, shell and head together before approving the artwork and motion.

## After approval

Follow the [dolphin owner flow in PR #784](https://github.com/jongsky25/css-is/pull/784). Keep the six existing stages. At 700 current wellness points, unlock both turtle forms in the profile picker and save the choice independently of name, equipment and seasonal appearance. Route stage seven to its own renderer before the current turtle macro indexes its six shell heights. Carry the selected artwork through home, wellness, the growth ladder and the office floor, and use the selected stage name on the leaderboard. [Picker](../../templates/_companion_customizer.html) · [Shared swimmer owner tests](../../tests/test_fish_forms.py)

Verify 399, 400, 699, 700 and 701 points, the administrator preview and the level-six wellness cap. Check both saved choices after reload, head and neck equipment during a tuck, feeding, keyboard play, two-sided touch, drag, static previews and reduced motion. Add the implementation release note and run the repository checks.
