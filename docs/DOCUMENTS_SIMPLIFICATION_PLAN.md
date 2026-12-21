# Documents module: simplicity assessment and phased plan

December 9, 2026. Review branch `claude/exciting-heisenberg-io825r`. This is analysis only; no code changed.

**Trigger:** the owner compared Documents with a Facebook feed. That feed has one stream, one card shape, three
or four icon actions, a fixed bottom bar, and no instructions printed on screen. Documents currently does
the opposite.

**Method:**
1. Every Documents screen was rendered at 390 px (phone) and 1280 px (desktop) with Chromium. It ran
   against an isolated test database holding 8 synthetic records and 2 synthetic scans, signed in as an
   administrator with records and workflow-admin roles.
2. Visible controls, page heights and headings were counted on each screen.
3. Routes, templates and the 30 earlier Documents design notes in `docs/` were read so that settled
   decisions are kept (see "Decisions this plan keeps").

No staff were observed. The numbers below are structural, not timings.

## 1. Measured baseline (phone, 390 px)

| Screen | URL | Page height | Visible controls* | Notes |
|---|---|---|---|---|
| My desk | `/documents/actions` | 5,667 px (6.7 screens) | 37 links | 8 documents shown as 13 cards |
| Register | `/documents` | 2,368 px | 18 links | Table wider than the phone; columns cut off |
| Inbox | `/documents/intake` | 1,874 px | 29 links, 6 buttons | 3 rows of filter chips plus 5 settings links before the list |
| Inbox item | `/documents/intake/{id}` | 3,535 px | 18 fields, 13 buttons | Action bar overlaps the help text |
| New correspondence | `/documents/new` | 3,465 px | 21 fields, 8 buttons | All fields on one page |
| Record | `/documents/{id}` | 2,408 px | 61 fields, 28 buttons, 52 disclosures | Most are hidden inside disclosures |
| Overview | `/documents/dashboard` | 3,797 px | 18 links | 12 workflow states charted, 10 of them zero |

\* Counted when visible on screen. About 19 disclosures on every page belong to the app shell, not to Documents.

Screens per everyday job:

| Job | Screens and steps today |
|---|---|
| Register a scanned letter | Menu → Documents (lands on My desk) → Inbox → item → "Start or resume review" → read/fill → 18 fields plus 3 confirmation checkboxes → Register |
| Act on something assigned to me | Menu → Documents → My desk (scroll up to 6.7 screens) → record → find the form, often inside "Record details and additional actions" |
| Find an old letter | Documents → Register → choose a view → type → Search → tap the number in a squeezed table column |

## 2. Process-flow findings

1. **There is no single "what needs me" stream.** My desk counts workflow *steps*, not documents, so one
   letter can appear two or three times. For example, one letter showed both a "Contribution: Acknowledge"
   card and a "Lead follow-up: Confirm the closure requirements" card. A separate **My work** (`/work/mine`)
   in the global menu and a "My shared work" link inside My desk add two more places to look.
2. **The user can't act on a card.** Every desk card ends in a text link ("Update contribution", "View next
   step", "Confirm the lead") that opens the full record. The commonest steps, such as acknowledging,
   confirming a lead or marking an item done, take two screens instead of one tap.
3. **System gaps look like the user's to-do items.** Half the desk cards read "Needs attention: a workflow
   administrator must configure closure evidence for this document type." That is a setup gap, but it
   appears in every staff member's queue and in the "What happens next?" box on every record.
4. **Registration is a form, not a flow.** New correspondence and Inbox review both put 18–21 fields,
   requests, focus area and 2–3 "I checked…" boxes on one page. Only direction, subject, type, sender and
   received date are needed to issue a number. Reading and the agent's suggestions are already in place
   (intake lanes since 10.78), so most fields could arrive prefilled for the person to confirm.
5. **Settings and diagnostics sit in daily paths.** The Inbox opens with intake settings, "Clear the queue",
   routing keywords, learning report, daily digest, Drive-check timings and "Check Drive now". Records staff
   need these occasionally; everyone else never needs them.
6. **There are three filter systems on one Inbox.** Status chips (Waiting / Needs attention / Registered /
   Dismissed), lane chips (All / Due soon / For action / Invitations / For information / Other) and review
   chips (All / Ready / My reviews / With others) stack before the first row.
7. **Different screens use different names for the same things.**
   1. The button says "New correspondence", the page says "Receive or prepare correspondence", and the tab
      that lists records is "Register".
   2. "Inbox" means scanned mail, "My desk" means my steps, and "My work" means shared outcomes.
   3. A person reaches Documents through "Office" in the top bar.
   The same sprawl appears inside records:
   1. Deadline / Due date / Internal target / Internal deadline / Action due.
   2. Lead / Document lead / Responsible / Lead person.
   3. Assignment / contribution / task / shared work / work item.
8. **Every screen is explained in long paragraphs.** Most screens open with 3–6 sentences explaining
   counting rules, permissions or what search covers (for example "Counts describe documents, not
   contributions. Missing dates are not treated as overdue."). These are correct, but they push the content
   down and are text people skip.
9. **The record page offers every action at once.** For an officer, "Record details and additional actions"
   opens about 22 action forms together, and some do not fit the record's state. For example, "Reopen a
   closed record" appears on open records (`templates/documents/detail.html:82`). Person pickers list every
   active user.
10. **There is no Reply.** To answer a letter, a person registers a new outgoing document, returns to the
    original, and types the reply's **numeric database ID** into "Link a reply or related record"
    (`detail.html:78`).
11. **Two registration paths behave differently.** An Inbox registration is marked verified and goes to
    the Director for instruction. A manual "New correspondence" registration stays unverified and skips the
    Director, so it needs a separate Verify step. "What is needed?" (up to 51 controls) is embedded in both
    paths.
12. **Too many routes to the same lists.** Instructions for me can be reached 5 ways and documents for
    review 4 ways. Register offers 11–13 "views" in one dropdown. The My desk sub-tabs "Mentions" and "For my
    instruction" open Register URLs, so the highlighted tab jumps from My desk to Register.

## 3. Visual findings

1. **Document cards have no visual hierarchy.** Desk cards are all the same bordered box with five lines of
   equal-weight text. Status ("Ready for you", "Needs attention") is small grey text, not a colour chip or
   icon. Nothing shows at a glance who sent the letter or how urgent it is.
2. **Raw system values are shown to people.**
   1. Lower-case state codes ("registered", "in action", "awaiting acknowledgment").
   2. ISO timestamps ("2026-10-20T06:00:00", "Received 2026-12-09T12:08:53").
   3. Login names where a person's name is expected. This happens only for accounts that aren't linked to
      a directory person (`documents_routes.py:58` falls back to the username). Check this against live
      data before fixing it.
   4. 20-character numbers ("BLHSD-IN-2026-000004") as the main link text, broken across 2–3 lines on a phone.
3. **Navigation is a row of underlined text links.** The Documents tabs are plain underlined links that wrap
   onto two lines on a phone ("Settings" alone on line 2). There is no bottom bar, icons or badge counts,
   and the active tab is marked only by a faint background. The record page adds a second link row
   ("Next action · Source · Requests & work · Files · History").
4. **Tables are used on phones.** Register and Inbox use desktop tables at 390 px. Register columns are cut
   off (Verification, Workflow, then a clipped fourth column) and the subject wraps to 5–6 lines.
5. **Several overlap bugs are visible.**
   1. The floating chat button covers the Inbox "Search Inbox" button and the Register "Export" link.
   2. On the Inbox item, the sticky action bar covers the end of the help sentence ("…registering.").
6. **Colours do not follow the app theme.** `static/css/documents.css` uses `--border`, `--primary`,
   `--text` and `--danger`, and no stylesheet defines them. It also hard-codes `#aaa`, `#0077bb` and
   `#a36b00`, so Documents does not fully follow the dark and high-contrast themes or the app's accent
   colour.
7. **Overview charts are mostly empty.** The workflow chart lists all 12 states, 10 of them at zero, and
   each chart is followed by a full table of the same numbers. The phone page is 4.5 screens long before
   the second chart ends.
8. **The desktop layout is lopsided.** On the record page at 1280 px, the "Document" column is empty ("No
   source file is attached yet") while the useful content is squeezed into the right column.

## 4. Target experience ("feed, card, one tap")

1. **One stream.** Documents opens on a single "For me" feed. It has one card per *document* (not per
   step), sorted by urgency, and merges My desk, My work and the steps in My shared work.
2. **One card shape everywhere.** Each card shows:
   1. Sender and short subject in bold.
   2. A coloured status chip with an icon.
   3. The due date in words ("Due Friday", "2 days overdue").
   4. The person or role responsible, shown by name and avatar.
   5. **One primary button** for the next step (Acknowledge, Confirm lead, Register, Mark done).
   6. Tapping elsewhere on the card opens the record.
3. **A fixed bottom bar on phones** with four icons and badges: For me · Inbox · Search · New. It replaces
   the wrapping link row. Overview and Settings move to a "More" menu or the record keeper's view.
4. **Short registration in steps.** Step 1 is "What is it?", with direction and type prefilled. Step 2 is
   "From whom and about what?", prefilled and confirmed in place. Everything else (references, requests,
   focus area, evidence) becomes optional "Add details" after the number is issued.
5. **Help on demand.** Explanatory paragraphs move behind a single "ⓘ How this works" disclosure on each
   screen, and system gaps go to administrators only.

## 5. Phased plan

Each phase is a set of independent pull requests, each shippable and reversible on its own. Each one keeps
no-JavaScript fallbacks, 44 px targets, the 390/1280 px and 320 px reflow checks, and the pinned browser
tests (updated where wording changes, never skipped).

### Phase 0: fix what is broken (1–2 small PRs, low risk)

1. Define or replace the four undefined CSS variables and three hard-coded colours with app tokens. Check
   light, dark and high-contrast themes.
2. Stop the floating chat button covering controls on Documents pages; at minimum, add bottom padding.
3. Fix the Inbox item action bar overlapping the help text.
4. Show dates as "20 Oct 2026, 2:00 pm" and statuses as "Registered", "In action" instead of raw values.

**Done when:** no overlap or overflow at 390 px; same tests pass; theme screenshots match.

### Phase 1: tidy the screens without changing any flow (2–3 PRs, low risk)

1. Move every explanatory paragraph into one collapsed "How this works" disclosure per screen.
2. Move intake settings, routing keywords, learning report, digest and Drive-check controls out of the
   Inbox into Settings ▸ Intake. Leave one small "Last checked 3 min ago" line.
3. Collapse the Inbox's three chip rows into one lane row plus a "Filter" disclosure for status and reviewer.
4. On phones, show Register and Inbox rows as stacked cards (subject first, number small) instead of tables.
5. Overview: hide zero-count states behind "Show all states" and move the count tables behind "Show table".
   The always-available table rule stays met.
6. Show "Needs workflow setup" items only to workflow administrators, as one banner rather than per card.

**Done when:** each daily screen shows its first real item within the first phone screen (today none does).

### Phase 2: one card design and phone navigation (2–3 PRs, medium risk)

1. Build one shared `doc_card` macro: status chip and icon, plain-language due date, responsible person,
   one primary action, card body opening the record. Use it on My desk, Register phone view and Inbox.
2. Replace the wrapping tab links with a phone bottom bar (For me · Inbox · Search · New, with badges).
   Desktop keeps a proper segmented tab bar.
3. On the record page, make the "Next action" panel the first thing on phones and give the source a
   full-width collapsed preview on desktop. This removes the empty left column.
4. Unify labels: "New document" (button and page), "Records" (instead of Register), "For me" (instead of
   My desk), "Inbox" unchanged. Old URLs stay; only the labels change.

**Done when:** a first-time user can name where to go for "my items", "new mail" and "find a letter".
Check this with three synthetic tasks in the browser suite.

### Phase 3: one tap from the feed (3–4 PRs, medium–higher risk)

1. Group My desk by document: one card that shows "+1 more step" when a document has several steps.
2. Inline primary actions on cards for the simple steps: acknowledge, confirm lead, mark contribution done,
   and "Confirm and register" for For-information mail. Each is a small POST form with the same CSRF,
   revision and permission checks, with undo where the action is reversible.
3. Merge **My work** and **My shared work** into the For me feed as a filter. `/work/mine` stays as a link.
4. Add a **Reply** action on incoming records. It opens New document as Outgoing, prefilled and
   already linked to the original, which replaces typing a numeric ID.
5. On the record page, show only the actions that fit the current state and role (no "Reopen" on open
   records). Put the person pickers in a search-as-you-type field. `documents_guidance.build` already knows
   the state, so no new decision tree is needed.

**Done when:** the commonest four actions take 1 tap from the feed instead of 2 screens; no duplicate cards
for one document.

### Phase 4: two-step registration (2–3 PRs, higher risk; owner decision needed)

1. Split New / Inbox review into Step 1 (the essentials that issue a number, prefilled from reading) and
   Step 2 (optional details after registration). Fewer "I checked…" boxes: one confirmation at Step 1.
2. Requests and focus area move to the record page's "Add details", which the agent can prefill.

3. Make manual and Inbox registration share one set of verification and Director-routing rules.

**Owner's decisions (December 9, 2026):**
1. A number may be issued before requests and focus area are reviewed **only for For-information mail**.
   Those Inbox cards get a "Confirm and register" button that shows the sender, subject and date read
   from the letter and issues the number in one tap. Mail that needs action keeps the review before
   the number.
2. Manually registered incoming mail **goes to the Director**, like Inbox mail.

### Phase 5: measure (ongoing)

Use the existing `/admin/ux-insights` and the Phase 3 study plan in `DOCUMENTS_NEXT_PHASE_HANDOFF.md`.
Track taps per job, time to register, and Inbox items still waiting at the end of the day. The baseline is
the table above.

**Measures in the app (December 10, 2026).** `/admin/ux-insights` has a "Documents measures" card
(`documents_measures.py`). It counts registrations by route (Inbox one tap, Inbox full review, New document),
the median and 90th-percentile hours from arrival in the Inbox to registration, and the Inbox items still
waiting at the end of each of the last 14 days. It uses only registration history and Inbox states, as
office totals. One-tap registrations are labelled from this release onwards (`one_tap` in the
`intake_confirmed` event); earlier ones count as full review. Dismissal time is taken from the item's last
update. Taps per job still need the staff study, which requires the owner's authorization and staff consent.

**Screens after Phases 0–4 (phone, 390 px, measured with `tests/ux_capture_documents.py` on its synthetic records):**

| Screen | Baseline height | After | Change |
|---|---|---|---|
| For me (was My desk) | 5,667 px | 4,844 px | −15% |
| Register | 2,368 px | 2,588 px | +9%: rows became cards that fit the phone instead of a cut-off table |
| Inbox | 1,874 px | 1,357 px | −28% |
| Inbox item | 3,535 px | 3,237 px | −8% |
| New document | 3,465 px | 2,441 px | −30% |
| Record | 2,408 px | 2,270 px | −6% |
| Overview | 3,797 px | 2,018 px | −47% |

No screen overflows the phone width or hides content behind the bottom bar.

**Steps per everyday job after Phases 0–4 (designed path, not yet observed with staff):**

| Job | Steps now |
|---|---|
| Register a For-information email | Documents → Inbox → "Confirm and register" on the card (one tap) |
| Register mail that needs action | Documents → Inbox → item → "Start or resume review" → read/fill → one confirmation box → Register |
| Register a walk-in letter | New document → five essentials → one confirmation box → Register; requests and focus area later from "Add details" |
| Act on something assigned to me | Documents (opens on For me, one card per document) → the card's button |
| Reply to a letter | Record → Reply → outgoing draft, linked on registration |
| Find an old letter | Documents → Search → type → tap the card |

## Decisions this plan keeps

1. `/documents` and `/documents/actions` URLs, bookmarks, exports and saved views are unchanged.
2. `documents_guidance.build` remains the only source of "what happens next".
3. Opening a page never claims, acknowledges or calls a provider. Reading never overwrites typed values.
4. The agent suggests and a person decides. The number is issued only after a person confirms.
5. Everything works without JavaScript. Charts keep a table.
6. Approval, signature, dispatch, acknowledgment and closure stay separate steps.

## Suggested order and effort

Phases 0 and 1 give the largest visible gain for the least risk; ship them first, one PR at a time. Phase 2
is where the module starts to *feel* like a feed. Phases 3–4 change behaviour and need the owner's
go-ahead on each PR.

## Implementation guide for each new session

Use this section to run the plan one PR at a time, including in a lower-effort session. Every path below
was checked on December 9, 2026. Re-read a file before changing it; lines move.

### Starting a session

1. Read `AGENTS.md`, `docs/SETUP_STATUS.md` and this file. Pick the **first unchecked item** in the
   progress list below, unless the owner names one.
2. Create a new branch from current `main`, for example `feature/documents-p0-theme`. Make **one PR per
   numbered item**, unless items are marked "together".
3. Set up: `bash scripts/cloud_setup.sh`. If browser tests skip with "Executable doesn't exist", apply the
   Chromium link workaround in `docs/CLOUD_WORKSPACE.md`. A skipped browser test is not a pass.
4. Take **before** screenshots:
   `.venv/bin/python scripts/cloud_workspace.py test tests/ux_capture_documents.py -p no:randomly`.
   It writes PNGs and `metrics.json` to `/tmp/ux-documents/`; copy the folder before the "after" run. It
   uses synthetic data only and sends nothing.
5. Make the change. Keep no-JavaScript fallbacks, 44 px targets and visible focus; don't hide page-level
   overflow. Never create a second "what happens next" logic outside `documents_guidance.build`.
6. Run the affected tests below with `scripts/cloud_workspace.py test …`. Update a test only where the
   wording or layout is meant to change, and say so in the PR. Never skip or delete a test.
7. Take **after** screenshots and put the before/after `metrics.json` figures (page height, first-screen
   controls) in the PR.
8. Add `changes/<topic>.md` (see `changes/README.md`); never edit versions or changelogs. Tick the item
   below, update `docs/SETUP_STATUS.md`, push, and open a draft PR. Merging deploys to production, so it
   needs the owner's explicit instruction.

### Suggested model and effort

| Phase | Model and effort | Why |
|---|---|---|
| 0, 1 | Sonnet, medium | CSS, templates and copy; the tests are pinned and the scope is small |
| 2 | Sonnet, high (or Opus, medium) | One shared card used on three screens; many browser tests touch navigation |
| 3 | Opus, high | New one-tap POST actions: permissions, CSRF, revision and undo must stay correct |
| 4 | Opus, high | Changes registration rules; the owner's two decisions are recorded under Phase 4 |

### Where each item lives, and the tests to run

**Run for every item:** `tests/test_documents_navigation.py`, `tests/test_document_workspace_navigation.py`
and `tests/test_documents_presentation.py`. CI also runs `tests/browser_documents_webkit.py` as a required
gate (`.github/workflows/release-checks.yml`, job `documents_webkit`).

| Item | Files | Also run |
|---|---|---|
| 0.1 Theme colours | `static/css/documents.css`: replace `var(--border,…)`, `var(--primary,…)`, `var(--text,…)`, `var(--danger,…)` and the literal `#aaa`, `#0077bb`, `#a36b00` with tokens from `static/css/app.css` (`--line`, `--accent`, `--ink`, `--red`, …). Bump the `documents.css?v=` query in `templates/documents/base.html`. | Screenshot light, dark and contrast themes |
| 0.2 Chat button overlap | `.sf-float` in `static/css/app.css:859-867`; add bottom space on `.documents` pages (or hide the button there on phones) | `test_document_intake_friction_browser.py` |
| 0.3 Inbox action bar overlap | `.doc-review-actions` in `static/css/documents.css` (sticky bar, lines 38, 75-76, 116-120); `templates/documents/intake_review.html` | `test_document_intake_friction_browser.py` |
| 0.4 Readable dates and states | Use the existing `humandate` / `humandt` filters (`app.py:1426-1427`). Raw values: `detail.html:5`, `workspace.html:15`, the "Added to queue" column in `intake_queue.html`, and the status/workflow cells in `static/js/document-registry.js` | `test_document_registry_grid_browser.py`, `test_documents_routes.py` |
| 1.1 Help behind "How this works" | Paragraphs in `index.html`, `actions.html`, `dashboard.html`, `intake_queue.html`, `new.html`, `intake_review.html` (all `templates/documents/`). Use one `<details>` per screen. | All browser tests that assert the help text |
| 1.2 Settings out of Inbox | Top links and the Drive-check block of `intake_queue.html` move to `intake_settings.html`. Keep one "Last checked …" line. | `test_documents_intake_lanes.py`, `test_document_intake_friction.py` |
| 1.3 One filter row in Inbox | `intake_queue.html` chip rows; filtering logic stays in `documents_intake_routes.py:62-65` | `test_documents_intake_lanes.py`, `test_document_inbox_search.py` |
| 1.4 Cards on phones | Phone CSS for the tables in `index.html` and `intake_queue.html`; the interactive table is `static/js/document-registry.js` | `test_document_registry_grid_browser.py` |
| 1.5 Quieter Overview | `templates/documents/dashboard.html`, `static/js/document-dashboard.js`, `documents_dashboard.py`. Count tables stay available (accessibility rule). | `test_documents_dashboard_browser.py` |
| 1.6 Setup gaps to admins only | Closure-policy stage in `documents_guidance.py` and desk cards in `documents_actions.py` | `test_document_guidance_browser.py`, `test_document_action_browser.py` |
| 2.1 Shared card | New macro beside `templates/documents/forms.html`; use it in `actions.html` first, then the Register and Inbox phone views | `test_document_action_browser.py`, `test_document_step_filters_browser.py` |
| 2.2 Phone bottom bar | The primary nav is `templates/documents/base.html:8-14`. `test_document_workspace_navigation.py` pins the link texts. | All navigation tests |
| 2.3 Record page layout | `templates/documents/detail.html`, `workspace.html`, the `#document-current-action` CSS | `test_document_guidance_browser.py`, `test_document_workspace_navigation.py` |
| 2.4 Labels (together with 2.2) | `base.html`, page headings, the launcher entry `app.py:696`. URLs don't change. | Every test that asserts the old labels |
| 3.1 One card per document | Desk card building in `documents_actions.py` | `test_document_action_browser.py`, `test_document_step_filters_browser.py` |
| 3.2 One-tap actions | Card forms post to the existing `POST /documents/{id}/{action}` (`documents_routes.py:961`) with CSRF and `revision`; no new endpoint is needed | Add route tests for permission, stale revision and CSRF |
| 3.3 Merge My work | `/work/mine` launcher entry `app.py:690`; the desk link in `actions.html` | Work tests that reference `/work/mine` |
| 3.4 Reply | Add a Reply link on incoming records that opens `/documents/new` (`documents_routes.py:443`) as Outgoing with a reply-to id, and create the `relate` link on registration (today `detail.html:78` asks for a typed numeric ID) | `test_document_registration_browser.py` and a new route test |
| 3.5 State-fit actions | Action list in `detail.html` (for example `reopen` at line 82 shows on open records) | `test_document_guidance_routes.py` |
| 4 Two-step registration | `new.html`, `intake_review.html`, `documents_intake.py:561-595`, `work_intake.py` | All intake and registration tests. The owner's decisions are recorded under Phase 4. |

### Progress

- [x] 0.1 Theme colours
- [x] 0.2 Chat button overlap
- [x] 0.3 Inbox action bar overlap
- [x] 0.4 Readable dates and states
- [x] 1.1 Help behind "How this works"
- [x] 1.2 Settings out of Inbox (as a collapsed "Inbox tools" section: Settings ▸ Intake is administrators-only, but reviewers use the digest, learning report and Drive check)
- [x] 1.3 One filter row in Inbox
- [x] 1.4 Cards on phones (standard tables; the optional interactive grid is unchanged)
- [x] 1.5 Quieter Overview
- [x] 1.6 Setup gaps to admins only (the banner counts open records by type across the administrator's units, not only those on their own desk)
- [x] 2.1 Shared card (the full card on My desk; the Register and Inbox phone cards keep their table markup from 1.4 and share the status chip)
- [x] 2.2 and 2.4 Phone bottom bar and labels (the For me badge reads only the step index that For me builds, so other pages never pay for a scan)
- [x] 2.3 Record page layout (the source preview is collapsed at every width, not only on desktop; following "Source" opens it)
- [x] 3.1 One card per document
- [x] 3.2 One-tap actions (instructions and contributions; confirming a lead and registering mail keep their own pages, see `docs/SETUP_STATUS.md`)
- [x] 3.3 Merge My work
- [x] 3.4 Reply
- [x] 3.5 State-fit actions
- [x] 4 Two-step registration (owner decisions recorded under Phase 4)
  - [x] 4.1 One verification and Director rule for manual and Inbox registration (owner's decision 2)
  - [x] 4.2 "Confirm and register" for For-information Inbox mail (owner's decision 1)
  - [x] 4.3 Short registration: Step 1 issues the number, requests and focus area move to "Add details" (New document only; Inbox review keeps requests before the number for action mail, per decision 1, and For-information mail already registers in one tap)
- [ ] 5 Measure (ongoing)
  - [x] 5.1 Documents measures card on UX Insights and the after-measurement above
  - [ ] 5.2 Staff usability study (needs the owner's authorization, an approved preview and staff consent)
    - Study kit ready: `docs/DOCUMENTS_STAFF_STUDY.md`, seeded by `documents_study_seed.py` on the private preview. Sessions with staff have not run.
  - [x] 5.3 Acknowledge without a note (found by the study rehearsal: the required note made a tap on Acknowledge do nothing visible)
