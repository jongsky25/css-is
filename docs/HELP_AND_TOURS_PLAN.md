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

## Owner answers (December 16, 2026)

1. Usage: find out. Who can see each page comes from the menu's capabilities in `app.py` (`NAV_GROUPS`).
   How often each page is used comes from the live UX insights (`/admin/ux-insights`, masked handoff
   file); the owner downloads it, since sessions do not sign in to the live app or read production data.
2. Videos: with voiceover, in English and Filipino, kept on Google Drive and linked from the app (not
   stored in it). Voice generation spends ElevenLabs credits: confirm before generating.
3. Search: show the matching steps as a short answer with a "Show me" button that starts the tour at that
   step. A tour that starts by itself surprises people and cannot be skimmed; text also works for screen
   readers and slow phones.
4. All phase 4 items approved. Order left to us.

## Order

1. Phase 1, tours for every main page (PR #832).
2. Phase 2, search answers with "Show me", and tours for the pages listed below.
3. Welcome tour by role on first sign-in.
4. "What's new" tour after each release.
5. "Was this helpful?" at the end of each tour, to the feedback inbox.
6. Phone layout of the tour card.
7. Videos per feature (English and Filipino voiceover, on Google Drive).
8. Help Center page gathering tours, videos and one-page printable guides.
9. Simpler wording on hard screens, and Filipino text, guided by the usage data and tour feedback.

## Phase 2, done on the same branch (PR #832)

1. `tours.content_terms` drops filler ("how do I"); `tours.match_step` picks the step that answers; search's
   Help rows show that step as the hint and link to `?tour=1&step=N`; `tour.js` opens there, with Back to
   the earlier steps. The assistant's help answers (`app._help_answer`) do the same and say "Show me".
2. Tours added for the leaderboard, Who's in the office, shared materials, walk-in QR, wellness team and
   late breaks, travel verify, receive and pre-audit, and steps for My room reservations in the rooms tour.
   Those pages now pass their own menu key.
3. Browser tests start with tours turned off (`tests/conftest.py`), as a person who dismissed them would;
   a test about the first-visit tour is marked `tour_autostart`.
4. Still without a tour: the room door display and the survey Activities and Resource Persons reports,
   which share the Reports page's tour.

## Welcome tour (plan order item 3)

`tours.WELCOME`, cap-filtered per step like the menu (`app._welcome_tour_for`), replaces Home's own tour
until the account finishes or skips it (`admin_user.welcome_tour_seen`, `POST /tour/welcome/seen`). It is
shown once to every account, existing ones included, as the introduction to the tours. "?" and the phone
menu offer Welcome tour (`/?welcome=1`). A step's target may list several selectors; `tour.js` takes the
first one on screen, so menu steps point at the menu bar on a computer and ☰ on a phone.

## "What's new" tour (plan order item 4)

`tours.WHATS_NEW` holds announcements, newest first, each with a stable `id`, plain text, an optional
`cap` and a "Show me" `url` (a page tour step). Home shows those newer than the account's
`admin_user.whats_new_seen`, at most `WHATS_NEW_MAX`, as centred cards (a step with no `target`), only after
the welcome tour; finishing, skipping or "Show me" posts `/tour/whats-new/seen` with the newest id. Finishing
the welcome tour also marks the current news seen. "?" and the phone menu offer What's new
(`/?whatsnew=1`). Only news worth trying goes in the list (`changes/README.md`), not every release note.

## "Was this helpful?" (plan order item 5)

The last step of every tour asks Yes / No (`POST /tour/rating`, table `tour_rating`, one answer per person
per tour, the latest kept). "No" may add a note, which becomes a Spot Feedback item ("The <page> tour was not
helpful: …"). People who triage feedback see each tour's Yes / No counts in the Guide (/help).

## Phone layout of the tour card (plan order item 6)

At 640px and below, `tour.js` docks the card full width to the edge away from the target (top or bottom),
and `app.css` enlarges text and makes the buttons at least 44px tall. `tests/test_tours_browser.py` checks
at 390px that the card spans the screen and does not cover a target that fits beside it.

## Videos per feature (plan order item 7)

First three: calendar, work arrangement filing and wellness break, each in English (ElevenLabs voice
Matilda) and Filipino (Maria Clara), about a minute, captions in a band below a 390x844 phone screen.
Recorded from the test reference database (synthetic data) by `tests/test_record_tour_videos.py`, built
by `scripts/tour_videos/build.py`, kept in the "Office Connect tutorials" folder on the owner's Google
Drive (`tours.VIDEOS`) and played inside Office Connect on the Tutorial videos page (`/help/videos`,
embedded Drive players; the page's "?" menu and the Guide link there), as the owner asked. How to re-make
one: `scripts/tour_videos/README.md`. The players work for staff only once the Drive files can be viewed by
them: on the owner's instruction (December 16, 2026) the Drive folder and its six videos are shared as
"anyone with the link can view".

## Help Center (plan order item 8)

`/help` is the Help Center: quick links (welcome tour, what's new, tutorial videos, ask a question, print the
guides, and "Still stuck?", which opens Send feedback), then the guides grouped like the menu
(`app.help_groups_for`, cap-filtered), each with its tour, video and print links. `/help/print/<key>` prints one
guide on one page with the page's address and video; `/help/print` prints every guide the person can open.

## Simpler wording and Filipino (plan order item 9)

Without the owner's usage export, the first pass covers the help layer, not the screens:
1. `tours_fil.py` holds every tour, the welcome tour and What's new in Filipino, step for step (button and page
   names stay in English, as on screen); `tests/test_tours.py` checks the step counts. `tours.tour_for(key, lang)`
   picks the language; the `help_lang` cookie set by `/help/language` holds the choice ("?" → Mga tour sa Filipino,
   or Filipino on the tour card, which reopens the same step).
2. Search and the assistant match Filipino questions too ("paano mag-request ng supplies") and answer in Filipino.
3. `tours.GLOSSARY` explains office words (AWA, ANNEX C, CWW, liquidation, pre-audit and more) in plain English and
   Filipino at the end of the Help Center (`/help#glossary`).
4. Not done yet: rewording the screens themselves and Filipino screen text. Pick the screens from the UX insights
   export and the tours' "Not helpful" notes, then change them one at a time.

## More videos (December 17, 2026)

On the owner's instruction: conference room (`rooms`) and travel claims (`travel_mine`), English and Filipino.
The recorder now switches the tour to the video's language, so Filipino videos show Filipino tour cards; the
three earlier Filipino videos were recorded again that way (no new voiceover) and `tours.VIDEOS` links the new
files. The earlier Filipino files stay in the Drive folder, unlinked. Four voiceovers: 1,417 ElevenLabs credits.

## Manager videos (December 17, 2026)

On the owner's instruction: Approvals (`wellness_approvals`, recorded as a synthetic section chief with one
pending break and one pending work arrangement), team schedule and ANNEX C (`work_arrangement_schedule`) and
wellness team monitoring (`wellness_team`), both recorded as the administrator. `narration.json` names who records
each video (`"as"`: chief or admin; staff by default). Six voiceovers: 2,062 ElevenLabs credits. The travel
processing pages (review, verify, receive, pre-audit) show only two steps on empty data, so they were left out.

## Home, Documents, Advisories and meals videos (December 17, 2026)

On the owner's instruction ("more videos"): Home (`home_page`, recorded as the administrator so the Team view and
charts show), Documents, Advisories and Request meals (`rooms_meals_mine`), English and Filipino. The recorder turns
Documents on in its temporary database, so the page shows no "not enabled" notice. Eight voiceovers: 3,053
ElevenLabs credits. Home's voiceovers came back without word timings; its line starts were taken from the longest
pauses in the audio. Supplies was left out: on a phone its tour shows only two or three steps. The three superseded
Filipino files from the earlier batch were moved to the Drive trash.

## Supplies video (December 17, 2026)

On the owner's instruction. Recorded as the administrator with sample data the recorder adds to its temporary
database (`narration.json` `"with": "supplies"`: Supplies on, two catalog items in stock, one sent request and one
draft), so all five tour steps show on a phone. Two voiceovers: 940 ElevenLabs credits; they came back without word
timings, so line starts were taken from the pauses.

## Travel processing videos (December 17, 2026)

On the owner's instruction: reviewing travel papers (`travel_review`, recorded on one claim's review page, so four
of its five steps show), verifying flags, receiving papers and the pre-audit before FMS, English and Filipino.
Recorded as the administrator in the Administrative Section with sample claims the recorder adds to its temporary
database (`"with": "travel"`: four synthetic travellers, one claim complete and waiting for review, one ready with an
open and a decided flag, one submitted, one submitted and received). Eight voiceovers: 2,373 ElevenLabs credits.
What's new tells only the Administrative Section (`cap: room_admin`), the people who can open those pages.

## Videos re-recorded with the new tour card (December 18, 2026)

On the owner's instruction, after the tour footer alignment change (PR #852) moved Back and Next onto their own row:
the 13 videos made before it (26 files) were recorded again from the same voiceovers and timings, so no ElevenLabs
credits were spent. Drive cannot replace a file's content through this connector, so each is a new file, shared
"anyone with the link"; `tours.VIDEOS` links the new files and the old ones go to the Drive trash after the merge.
