# Documents staff study kit

This kit is for running item 5.2 of `docs/DOCUMENTS_SIMPLIFICATION_PLAN.md`, the
staff usability study planned in `docs/DOCUMENTS_NEXT_PHASE_HANDOFF.md`. It uses
the private preview only. Everything there is fake: names, email, letters and
addresses (`example.invalid`). The preview resets each time it restarts, sends
nothing outside, and runs no scheduler.

No staff have taken part yet. The owner has to do three things first:

1. Authorize the study.
2. Give each participant access to the private Hugging Face Space
   `equityinhealth/office-connect-preview`.
3. Get each participant's consent (statement below).

## What the preview holds

`documents_study_seed.py` loads the same data on every start. All study logins
use the preview password, which is kept in the Space secret
`OFFICE_PREVIEW_PASSWORD`. Give it to participants directly, never in a shared
document.

| Persona | Login | What waits for them |
| --- | --- | --- |
| Records staff | `records@example.invalid` (Rina Records) | 4 Inbox emails: a For-information caravan schedule, a request for inputs due 18 December 2026, a summit invitation, and an ambulance clarification |
| Director | `director@example.invalid` (Dario Director) | "Request for data on licensed dialysis centers", waiting for the first routing instruction |
| Contributor | `contributor@example.invalid` (Cora Contributor, Study Division) | "Follow-up on the clinic permit complaint", assigned and ready to acknowledge |

Restart the Space between participants so each one starts from the same state.

## Consent statement

Read this out before the session and note the answer on the record sheet.

> We are testing the Documents screens, not you. Everything you will see is made
> up. You can stop or take a break at any time, and you can skip any task. We
> will note what you tap and say. We will not record your screen or voice unless
> you agree. Notes are kept by [owner] with restricted access and deleted by
> [date]. Is that all right with you? Would you like the session recorded?

## Facilitator script

1. Check consent. Check the device, the browser and how the participant prefers
   to work: touch, keyboard, screen reader, zoom or high contrast.
2. Log in for them, or let them log in with the study login. Start on "For me".
3. Read one task card aloud and hand it over. Start the clock.
4. Do not coach. If they ask for help, give the smallest hint and write it down
   as assistance.
5. Stop the clock when the change is saved: a message such as "Registered", the
   new record page, or the card leaving the list. A page that only looks
   finished does not count.
6. Ask: "How sure were you that it worked, from 1 (not at all) to 5 (very)?"
7. After the last task ask: "What slowed you down?" and "What would you change?"

## Task cards

Give the cards in the order below. Alternate the order of 1 and 3 between
participants so learning does not favour one.

### Records staff

1. **Register a For-information email.** The caravan schedule email is only for
   information. Give it a number.
2. **Find an email.** Someone asks about the email on ambulance services. Find it
   and open it.
3. **Register an email that needs action.** The request for inputs on the draft
   licensing guidelines needs a reply. Check what it asks for and register it.
4. **Register a walk-in letter.** A letter on the rural health unit renovation
   came from Sample Municipality. Register it.

### Director

5. **Give the first instruction.** The request for data on licensed dialysis
   centers is waiting for you. Give it to Cora Contributor in the Study Division,
   with a short reason.

### Contributor

6. **Acknowledge your letter.** The follow-up on the clinic permit complaint has
   been given to you. Let the office know you have it.

## Designed path

`tests/test_documents_study_walkthrough.py` runs every task on the real preview
bundle at 390 px and checks that each one saved. These counts are the shortest
path. A participant will usually take more.

| Task | Taps | Typed fields | Screen changes |
| --- | --- | --- | --- |
| 1. Register a For-information email (one tap) | 2 | 0 | 2 |
| 2. Find an email | 4 | 1 | 4 |
| 3. Register an email that needs action | 7 | 0 | 4 |
| 4. Register a walk-in letter | 3 | 3 | 2 |
| 5. Director: give the first instruction | 4 | 1 | 2 |
| 6. Contributor: acknowledge | 1 | 0 | 1 |

The rehearsal first found that acknowledging needed a typed progress note, so a
tap on "Acknowledge" alone did nothing visible. The note is now optional for
acknowledging only; later updates still need one.

## What to measure

For each task, from start to saved outcome:

1. Taps or clicks, and screen changes.
2. Fields typed again that the app already knew.
3. Active seconds, leaving out interruptions.
4. Wrong turns, validation errors and repeated attempts.
5. Help given.
6. Completed, abandoned or skipped.
7. Confidence, 1 to 5.

Count deliberate safety confirmations (such as "I checked the source") apart from
avoidable navigation. Note the device, screen width, input mode and connection.

## Thresholds

These come from the handoff and are subject to the owner's review.

1. At least 90% of core tasks completed without help.
2. Median avoidable taps and screen changes down 20% from the baseline.
3. Fields typed again down 30%.
4. Median active time down 15%.
5. No rise in errors or help needed.
6. No unauthorized action, lost correction or duplicate registration. One of
   these blocks rollout whatever the speed.

With 2 or 3 people per persona the results guide the next changes; they do not
prove office-wide gains. Report each persona and input mode on its own.

## Accessibility options

Offer every participant:

1. Keyboard only.
2. A screen reader (the pages use labelled controls and headings).
3. Browser zoom to 200% or high contrast.
4. Breaks at any time.
5. A session with no recording.

## Session record sheet

Copy one row per task. Do not write passwords, real names of others, real
documents or hidden identifiers.

| Session / task | Build commit | Persona / device / input | Taps / screens / retyped fields | Active seconds | Errors / help / outcome | Confidence | What happened (consented quotes) | Follow-up |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | | |

Keep raw notes apart from conclusions. Store them with restricted access and
delete them on the agreed date.
