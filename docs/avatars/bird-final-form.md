# Two bird forms at 700 wellness points

Start a new session with this request:

> Design two selectable 700-point bird forms. Use the soft, rounded companions and expressive faces I liked in Honeyruff and Pearlwing. Show both beside the actual 400-point bird at the same scale. Then show each bird taking off, flying, landing, blinking, and turning toward touch. Let me review the artwork and motion before implementation.

## Artwork to review

Render the existing bird at stage six with seasonal and personal accessories off. Its teal plumage, pale breast, double crest, golden beak, tapered tail and pink cheek give the new designs a starting point. Give the two candidates distinct resting silhouettes that read at home-screen size. Shape the crest, cheeks, wing tips and tail so each looks like a grown form of this bird. Use working names until the owner chooses. [Current bird artwork](../../templates/_avatar_species/bird.html) · [Approved owl artwork](../../static/avatars/owl/)

- **Perched comparison.** Put all three in identical viewports with their feet on the same baseline. Include the 84 px home view, 170 px wellness view and a close-up. Report the visible height of each bird, excluding shadow and any perch.
- **Flight study.** Show all three pushing off, raising and lowering their wings, gliding, reaching with their feet and settling. Keep the wing roots attached through each stroke. Check both wing extremes in the actual avatar viewport.
- **Expression study.** In a close-up, show a slow blink and let the reviewer tap on either side, hold to draw the bird closer, then release. Keep the bird’s existing curious head tilt and hop recognizable. Its idle blink, hop, flap, tilt and pointer tracking are in the [shared interaction code](../../static/js/avatars.js).

Deliver a same-scale image, a short motion reel and a phone-friendly interactive study where the reviewer can select each bird. Ask for artwork approval before wiring the chosen designs into the app.

## After artwork approval

Follow the owl implementation in [PR #777](https://github.com/jongsky25/css-is/pull/777). Add a stage-seven bird renderer before the current renderer indexes its six wing sizes. Keep stages one through six intact. At 700 current wellness points, offer both forms in the profile picker. Preview and save the owner's choice independently of name, equipment and seasonal appearance. Carry the art and label through home, wellness, the growth ladder, leaderboard label and office floor. [Owl renderer](../../templates/_avatar_species/owl_mature.html) · [Picker](../../templates/_companion_customizer.html) · [Owner tests](../../tests/test_owl_forms.py)

Check an existing bird owner at 399, 400, 699, 700 and above. The regular picker unlocks at stage seven, wellness level caps at six and super administrators retain their mature preview. Save and reload both choices. Verify care and equipment anchors, static previews, keyboard play, both touch directions, hold and release, reduced motion and wing bounds. Include the implementation release note and run the repository checks.
