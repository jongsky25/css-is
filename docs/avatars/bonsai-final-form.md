# Two painted bonsai forms at 700 wellness points

## Start the next session

> Design two selectable, hand-painted 700-point bonsai forms. Show both beside the actual 400-point bonsai at the same scale. Give me a branch-sway and watering reel and a phone study where I can tap and hold on either side. Let me review the artwork and motion before implementation.

## Artwork for review

Render the stage-six bonsai in its plain shallow pot with accessories and regalia off. Its curved trunk, roots at the soil line, tiered green foliage and small pink blossoms give it a recognizable outline. Try an informal upright with open spaces between its branches and a windswept form with a lower crown reaching to one side. Use working names. At 84 px the eye should be able to follow the trunk from root to crown in both paintings. Use warm bark highlights and cooler shadows under the foliage to show where one branch passes behind another. [Current bonsai renderer](../../templates/_avatar_species/bonsai.html) · [Painted companion references](../../static/avatars/owl/)

Use identical 120 × 140 viewBoxes, the same shallow pot and a common soil line for all three trees. Show the 84 px home view, the 170 px wellness view and a close-up. Report each tree’s widest visible span and height above the soil, including blossoms and excluding the pot and shadow. Display the comparison and link the full-resolution image.

## Motion and phone study

- **Reel.** Show the original stretch beside both new forms. Animate a light breeze, a watering reaction and a return to rest. Keep the root flare planted. Let the thicker limbs move only a little while their finer tips bend farther and the blossoms settle last. Check the open spaces between foliage tiers at maximum bend, particularly on the long windswept branch. [Current idle reactions and plant gait](../../static/js/avatars.js) · [Stretch and watering effects](../../templates/_avatars.html)
- **Phone study.** Let the owner select any tree and replay its motion. On either candidate, tap a side to stir the nearest foliage, hold to deepen the branch sway, and release to let it settle. Keep the pot stationary during the gesture. Reverse sides mid-sway to check that branches stay attached and pick up from their current position. Give the owner a phone link for artwork and motion approval before changing the application.

## After approval

Keep the original six stages. Route stage seven to its own renderer before the current macro indexes its six canopy heights. At 700 current wellness points, offer both forms in the profile picker and persist the selection independently of companion name, pot, ornaments and seasonal appearance. Carry the chosen artwork through home, wellness, the growth ladder and office floor, and use its stage name on the leaderboard. Preserve watering, the plant’s root-foot plod and the bonsai-specific shallow-pot equipment placement. [Plant equipment anchors](../../templates/_avatars_shared.html) · [Profile picker](../../templates/_companion_customizer.html) · [Owner selection tests](../../tests/test_fish_forms.py)

Verify 399, 400, 699, 700 and 701 points, administrator preview and the level-six wellness cap. Check both forms after reload, pot wraps and ornaments, watering, two-sided touch, keyboard play, drag, static previews and reduced motion. Add an implementation release note and run the repository checks.
