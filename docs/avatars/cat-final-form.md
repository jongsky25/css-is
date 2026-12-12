# Two painted cat forms at 700 wellness points

## Start the next session

> Design two selectable, hand-painted 700-point cat forms. Show both beside the actual 400-point cat at the same scale. Give me a walking, turning and stretching reel and a phone study where I can tap and hold on either side. Let me review the artwork and motion before implementation.

## Artwork for review

Start with the seated, front-facing stage-six cat. Its forehead stripes, cream muzzle and paws, tufted ears and curled striped tail make it recognizable at home-screen size. Try a compact shorthair with upright ears and a close-curled tail, and a longhair with a fuller cheek ruff and a sweeping plume. These are starting points for the artist. Use working names and give each silhouette a distinct outline at 84 px. [Current cat renderer](../../templates/_avatar_species/cat.html) · [Painted dog references](../../static/avatars/dog/) · [Painted owl references](../../static/avatars/owl/)

Render the actual 400-point cat with equipment, seasonal accessories and regalia off. Place the three resting cats in identical 120 × 140 viewBoxes, facing forward with their paws on one ground line. Show the 84 px home view, the 170 px wellness view and a close-up. Report visible body width and height in viewBox units, including whiskers, ears and tail. Exclude the shadow and floating star from the measurements. Show the comparison in the conversation and link the full-resolution artwork.

## Motion and phone study

- **Reel.** Show all three cats. For the candidates, animate the transition from sitting to standing, a short walk, a turn, a front-paw stretch and a return to rest. Let the ears and gaze find the cue first, the shoulders and hips follow, and the tail settle last. Plant the paws as weight shifts. Paint the three-quarter views so the far cheek, ear and paws disappear naturally through the turn. [Current gait and idle reactions](../../static/js/avatars.js) · [Painted dog turn](../../templates/_avatar_species/dog_mature.html)
- **Phone study.** Include the original cat as a reference and let the owner select and replay either candidate. Tap left or right to draw its gaze and turn its head. Hold to invite a cheek rub, then release to let it settle. Reverse sides mid-turn and check that the eyes, neck and collar follow continuously. Provide a phone link for review before editing the application.

## After artwork and motion approval

Keep the original six stages. At 700 current wellness points, offer both new forms in the profile picker and persist the choice independently of name, equipment and seasonal appearance. Use the selected artwork on home, wellness, the growth ladder and office floor, and its stage name on the leaderboard. Preserve the cat’s meow and feeding interaction. [Picker](../../templates/_companion_customizer.html) · [Owner flow](../../tests/test_honey_farmdog.py) · [Turn tests](../../tests/test_dog_turn.py)

Check 399, 400, 699, 700 and 701 points, the administrator preview and the level-six wellness cap. Verify both saved forms after reload, head and neck equipment through the stretch and turn, touch and keyboard play, drag, feeding, reduced motion and static previews. Add the implementation release note and run the repository checks.
