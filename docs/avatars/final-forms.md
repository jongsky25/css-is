# Rabbit final form and the next species

The rabbit keeps its original six stages at 0, 30, 75, 150, 250 and 400 points. At 700 current wellness points it displays stage seven. Wellness level still caps at six. The artwork follows the same derived points as the existing stages. The profile coat preference works independently of equipment and seasonal outfits.

Both mature rabbit coats use 25 views with the paws and neck planted. The registered paint sheets in `scripts/avatar_release/rabbit_paint/` hold the two coats in rows. The head columns are the front, three-quarter, and right profile. The closed-eye sheet supplies the lids, and the body sheet supplies the seated form and two ears. Rebuild with `python3 scripts/avatar_release/rabbit_turn_views.py` using Python 3.11+, Pillow, NumPy and SciPy. If facial features move in a source painting, update the corresponding landmarks in that script. Inspect the three-quarter views as well as the endpoints. The far eye should disappear behind the muzzle, the ear roots should stay under the head, and closed lids should cover only the visible eyes. Static previews use the small resting portrait. [View the before-and-after coat paintings](rabbit-painted-coats.webp). [Compare the previous turn with both illustrated coats](rabbit-profile-comparison.webp).

## Repeating the process for the bat

1. Start from current main and inspect the bat at its actual HUD and hero sizes. Agree on a resting silhouette, two or three key flight poses and a tap/hold study before cutting assets.
2. Use the rabbit in `templates/_avatar_species/rabbit_mature.html` as the integration example. Its transparent WebP parts share one canvas and their paths live under `static/avatars/rabbit/`. Give both wings a fixed root on the torso, leave painted overlap underneath, and check the extreme poses for gaps and clipping. Keep the bat's flight, roosting, care and costume anchors.
3. Extend the species thresholds in `storage.avatar_thresholds` and give the new stage a name. The growth ladder, leaderboard, wellness progress, profile previews and owner views use this progression. Preserve every earlier stage and the shared wellness levels.
4. Scope new actions to the species and final stage in `static/js/avatars.js` and its template CSS. Reuse the existing tap, hold, drag, reduced-motion and visibility handling. The rabbit reference turns toward a tap, performs a twist-hop on a second tap within 400 ms, and leans into a 450 ms hold.
5. Exercise 699, 700 and above, including an existing account, another species, static previews, both touch sides, keyboard activation, hold release, reduced motion and outfits. Add a release note and merge through the required PR checks.

## Next species

The [owl artwork handoff](owl-final-form.md) covers two selectable forms, a same-scale comparison with the 400-point owl, and flight and facial studies for review.
