# Everyone can view advisories: plan — December 1, 2026

Request: Spot Feedback #231 (the owner's verbal comment) says draft advisories should be
viewable to everyone. On December 1 the owner said "show everyone the draft and final advisories.
plan first then execute".

## Current behaviour

1. Opening an advisory, or seeing it in the register, needs Documents view access: the person
   who started it, their section, the reviewers, records officers and Directors, plus the
   Super Administrator (decision of November 25).
2. Issued advisories are listed and downloadable only for people with that access or people in
   the issued audience.

## Change (candidate 10.59)

1. Every signed-in account can open every advisory in the register, at every stage (draft, in
   review, approved, issued, cancelled), and can open its saved copies (PNG/PDF) and change history.
2. Every signed-in account sees every live issued advisory on "Issued advisories" and can open
   its files.
3. Viewing grants nothing more. Editing, sending, reviewing, approving, issuing, comments and
   access changes keep their current checks, which are separate from viewing. People who only
   view do not see the review discussion or the delivery details.
4. A draft that was never sent for review has no saved copy yet. People who only view see its
   details (title, dates, venue, message, attention, contact). The "Open in Google Slides" button
   is shown only to people the file is shared with. Without the button, others would land on
   Google's "request access" page.
5. No schema change. No public (signed-out) page.
6. Owner answers (Dec 1): agreed to replace the November 25 rule, and said yes to sharing the
   Google Slides file with all staff. Every active account with an office-domain address is now
   a viewer of the file, and the people preparing and reviewing it keep their stage-based edit or
   comment access. The file is shared as soon as it is made and again at every step. The relay
   already supports this (`advisory_access`, no notification emails, up to 200 people per list),
   so no Apps Script change is needed.

## Limits

1. Accounts without an office-domain address (for example Gmail) cannot be given Drive access by
   the relay; they read the advisory in Office Connect instead.
2. Advisories made before this release get the wider sharing at their next step (sent, returned,
   approved, issued). Until then their preparers see a "Share with everyone" button.
3. This reverses part of the November 25 decision ("the Super Administrator can view every
   advisory"). Every account can now view them.

## Verification

1. Tests: a staff account with no other access sees drafts and issued advisories in the register
   and on the advisory page, gets their files, and is still refused every action.
2. Existing advisory test files pass.
