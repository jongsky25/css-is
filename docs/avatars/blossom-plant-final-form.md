# Two painted Blossom plant forms at 700 wellness points

## Start the next session

> Design two selectable, hand-painted 700-point Blossom plant forms. Show both beside the actual 400-point Blossom plant at the same scale. Give me a flower-sway and watering reel and a phone study where I can tap and hold on either side. Let me review the artwork and motion before implementation.

## Artwork for review

Use the classic companion with the species key `plant`. At stage six, three pink, five-petaled flowers with golden centers sit at different heights above alternating green leaves. Render that stage directly in its terracotta pot with the equipment, seasonal bow and regalia off. For the two new silhouettes, try a compact bouquet with broad, cupped petals and an airy spray with a taller central bloom and arching side stems. Leave enough space between flower heads that both designs read at 84 px. Treat the silhouettes and names as working proposals. [Blossom plant renderer](../../templates/_avatar_species/plant.html) · [Painted succulent references](../../static/avatars/succulent/)

Place all three plants in identical 120 × 140 viewBoxes with the same pot and soil line. Show the 84 px home view, the 170 px wellness view and a close-up. Report the widest visible span of leaves or petals and the height from soil to highest petal. Exclude the pot, shadow and water drops. Display the comparison in the conversation and link the full-resolution artwork.

## Motion and phone study

- **Reel.** Show the original stretch and watering reaction alongside both candidates. Keep the stem base planted as the leaves lift and the main flower nods. Give the side blooms a slight delay as they settle. At the deepest lean, let a far petal slip behind the golden center so the flower reads as a cup turning in space. Check stem-to-flower contact, pot stability and petal clearance throughout. [Current idle reactions and root-foot plod](../../static/js/avatars.js) · [Stretch and watering effects](../../templates/_avatars.html)
- **Phone study.** Let the owner select any plant and replay its motion. On either candidate, tap a side to turn a blossom toward that side. Hold to draw the spray closer, then release to let it settle. Reverse direction halfway through a lean and check that the blooms follow from their current pose. Provide a phone link for artwork and motion approval before editing the application.

## After approval

Keep all six existing stages and dispatch stage seven before the original renderer indexes its six stem heights. At 700 current wellness points, offer both forms in the profile picker. Save the choice independently of companion name, equipment and seasonal appearance. Carry the artwork through home, wellness, the growth ladder and the office floor, and use the chosen stage name on the leaderboard. Exercise an existing account that has never selected a companion, since `plant` is the default. Preserve wet-soil feedback, the pot and ornament anchors, and the root-foot plod. [Progression and default species](../../storage.py) · [Profile picker](../../templates/_companion_customizer.html) · [Succulent owner tests](../../tests/test_succulent_forms.py)

Verify 399, 400, 699, 700 and 701 points, administrator preview and the level-six wellness cap. Check both saved choices after reload, pot wraps and ornaments, watering, touch and hold on both sides, keyboard play, drag, static previews and reduced motion. Add the implementation release note and run the repository checks.
