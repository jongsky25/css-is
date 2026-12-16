# Help, tours and tutorials plan

Owner request, December 16, 2026: make the click tutorials match the current features, find them from
search, add a video per feature, and make the system easier for everyone. One phase per pull request.

## Phases

1. **Tours for every main page** (this phase). `tours.py` holds the tours; `tests/test_tours_browser.py`
   opens each one on its page at 390px and 1280px and fails when a tour has no page listed, the page
   reports another key, or fewer than two steps show. Search already lists a matching tour under Help
   (`search_sources._help`), so new tours are searchable without other changes.
2. **Search answers "how do I…"**: phrases per tour step, open the tour at the matching step, and let the
   assistant point to it. Join the separate `*_guidance` panels (rooms, travel, calendar, documents) to the
   same help source.
3. **Short video per feature**: recorded from the app on synthetic data only, so it can be re-recorded
   when a screen changes; captions; shown in /help and the page's "?" menu.
4. **Easier for everyone**: a first-login tour by role, a "what's new" tour after a release, a Help Center
   page, "Was this helpful?" on tours, and phone layout of the tour card.

## Decisions in phase 1

1. Pages that only had the family key now have their own, so they get their own tour and menu highlight:
   `/work-arrangement/file`, `/work-arrangement/schedule`, `/wellness/apply` and `/approvals`.
2. `/documents/actions?view=work` stays keyed `documents`; the documents tour has a step for that view.
   The `work` tour lives on the `/work/*` pages.
3. The /help guide lists everyday office pages first, then the survey pages (the order of `TOURS`).

## Open questions for the owner

1. Which features staff use most, and which are for managers only (sets the order for later phases).
2. Videos: captions only or voiceover; English, Filipino or both; stored in the app or on YouTube/Drive.
3. Search: open the tour straight away, or show a short answer with a "Show me" button.
4. Which phase 4 items to do.
