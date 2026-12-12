# Two painted dolphin forms at 700 wellness points

## Start the new session

> Use this handoff to design two selectable 700-point dolphin forms in the soft, hand-painted style of Honeyruff, Pearlwing, Marigold Fan and Moonveil. Show me the artwork directly, beside the actual 400-point dolphin at the same scale. Give me a swimming and leaping reel and a phone study where I can tap or hold either side. Let me review the artwork and motion before implementation.

## Artwork and motion for review

Render the stage-six dolphin with accessories off. Carry its rounded forehead, long smiling beak, blue back and pale underside into both designs. Give each a silhouette that reads at 84 px. One possible pair is a compact dolphin with broad flippers and a taller curved dorsal fin, and a longer dolphin with swept-back flippers and a low dorsal fin. Use working names. Give the smooth skin volume with painted light and shadow and keep the eyes expressive at home-screen size. [Original dolphin](../../templates/_avatar_species/dolphin.html) · [Honeyruff and Pearlwing](../../static/avatars/owl/) · [Painted fish from PR #782](../../static/avatars/fish/)

1. **Same-scale image.** Place the 400-point dolphin and both candidates in identical 120 × 140 viewBoxes. Face them the same way and align their bodies on one horizontal guide. Show the 84 px home view, the 170 px wellness view and a close-up. Report visible width and height from beak to flukes, including fins and excluding water, bubbles and shadow. Display the image in the conversation and link the full-resolution file.
2. **Swimming reel.** Use the same three designs. Show a gentle hover, an up-and-down fluke stroke to push off, a banked turn, a glide, a short arcing leap and a soft re-entry. Include a blink and bubbles. Keep the flukes and flippers attached through the turn and check the extreme poses inside the avatar viewport.
3. **Phone study.** Let the owner select any of the three dolphins and replay its swim. Tap either side to turn toward it, hold to draw it closer, and release to settle. Keep the water stationary. Give the owner a link that opens on a phone. The current dolphin swims a figure-eight and can explore the page, leap and return. [Water and viewport](../../templates/_avatars.html) · [Shared movement and touch](../../static/js/avatars.js)

Ask for approval of the painted artwork and motion before changing the application.

## After approval

Follow the owner flow in [fish PR #782](https://github.com/jongsky25/css-is/pull/782). Keep the original six dolphin stages. At 700 current wellness points, offer both stage-seven forms in the profile picker and persist the choice independently of the companion name, equipment and seasonal appearance. Carry it through home, wellness, the growth ladder and office floor, and use its stage name on the leaderboard. [Mature swimmer renderer](../../templates/_avatar_species/fish_mature.html) · [Picker](../../templates/_companion_customizer.html) · [Owner tests](../../tests/test_fish_forms.py)

Check 399, 400, 699, 700 and 701 points, the administrator preview and the level-six wellness cap. Verify both selections after reload, static previews, head and neck equipment, feeding, touch and keyboard play, reduced motion, fin clearance, and exploring out of the card and returning home. Add a release note for the implementation and run the repository checks.
