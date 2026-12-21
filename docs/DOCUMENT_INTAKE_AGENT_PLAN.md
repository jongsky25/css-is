# Intake sorting agent — master plan (draft, December 4, 2026)

Status: plan agreed. Stage 1 live in 10.73; stage 2 live in 10.76; stage 3 live in 10.78; stage 4 live in 10.79; stage 5 live in 10.83 (merged in 10.82); stage 6 live in 10.83. Evidence:
[intake review](DOCUMENT_INTAKE_REVIEW_2026_12_04.md) (551 items, none processed).

## Goal

Every email that reaches Documents intake arrives already sorted: noise set aside,
replies joined to their conversation, and type, action, references, due date and
division suggested with the source text that supports them. A person confirms in
seconds instead of reading every item.

## Ground rules

1. The agent suggests; a person decides. It never registers, numbers, assigns,
   sends or deletes anything by itself.
2. Every suggestion shows its evidence (the subject tag, sentence or date it came from)
   and a confidence level.
3. Rules first, AI second. Most sorting works from patterns already in the mail; AI is
   used only where rules are unsure, so the agent still works when AI is down or capped.
4. Everything it dismisses can be brought back in one step.
5. Every correction a person makes is recorded and used to improve the rules.

## Stages

### Stage 1 — Clean the stream (no AI) — built in 10.73

1. Noise filter. Dismissed automatically, with the matching rule as the reason: Office Connect's own emails
   (relay failure reports, approval emails), Google Drive/Docs/Calendar notices,
   system maintenance notices, auto-replies and promotions. The rule list is
   editable by workflow administrators.
2. Conversation grouping. A reply or forward joins the earlier item from the same
   conversation as an update, not a new item. Needs the Gmail importer to send the
   Gmail thread ID (Apps Script change); until then, match on the cleaned subject
   (Re:/Fwd: removed) within 30 days.
3. Repeated attachments. An attachment identical to one already in intake links to
   the first copy instead of making a new item.

Offline check (December 4, read-only copy of the live queue, counts only): of 465 emails,
54 would be dismissed (19 delivery failures or automatic replies, 18 Google notifications,
14 Office Connect messages, 2 system notices, 1 promotion) and 177 grouped as replies by
subject alone, leaving 234 queue items. The Google notifications are comment alerts on
the shared "2026 Incoming Communications" sheet.

### Stage 2 — Read and label (rules) — live in 10.76

Offline check (December 4, read-only copy, counts only) on the 413 emails left after noise:
348 typed, 294 with an action, 54 with references, 29 with a deadline, 33 invitations with an
event date, 22 urgent, 127 with request or focus suggestions from the email body. Labels fill
only empty review fields and show their source text; attachments are still read by OCR on request.

4. Type from subject tags and wording: Invitation/Notice of meeting, Memorandum,
   Advisory, Order/Circular, Request for inputs or comments, Report, FOI request,
   For information.
5. Action needed: for action, for comments, for attendance, for information.
6. References: DTRAK numbers, FOI request numbers, memo and order numbers.
7. Dates: deadline ("on or before", "not later than"), event date; due date suggested
   from the deadline. Priority raised for [URGENT] and deadlines within 3 working days.
8. Extend the existing request finder (Document understanding) to email bodies, so
   "please submit…" requests are suggested from the email itself, not only from PDFs.

### Stage 3 — Sorted queue — live in 10.78 (items 9–10); digest (item 11) built in 10.84

9. The queue opens in lanes: Due soon, For action, Invitations, For information;
   auto-dismissed items stay under Dismissed. Each card shows the suggested labels and evidence.
10. One tap confirms all suggestions on an item; "For information" items can be
    confirmed in bulk.
   Built: lanes Due soon (urgent or due within 7 days), For action (including comments),
   Invitations, For information and Other; "Confirm and register" uses the same checks as a
   full review; bulk confirm takes up to 10 ticked For information items. Offline check on a
   read-only copy (labels as on arrival): 247 open emails → 13 due soon, 45 for action,
   69 invitations, 12 for information, 108 other; 186 eligible for one-tap confirm.
11. Optional daily digest (bell, Telegram or email) of new action items and deadlines.
    Built (owner request Dec 6): bell line for records officers (due soon, for action, new in
    the last day; hidden per person) and an opt-in daily email with counts and a sign-in link
    only, at /documents/intake/digest. Telegram is not used (no scheduled Telegram delivery).

### Stage 4 — Route — live in 10.79 (topic keywords and FOI; sender, DTRAK and past registrations not yet used)

12. Suggested division and lead from the sender, topic (focus areas), DTRAK record
    and past registrations of similar mail. Director-first items follow existing rules.
    FOI requests are suggested to the FOI focal person first, plus the topic's section.
13. Routing keywords page (owner request, December 4): workflow administrators add,
    remove and move keywords per unit and set the FOI focal person, seeded from the
    draft list. It shows how often each keyword matched and how often people changed
    the suggestion, and lets them try a subject line to see where it would go. Every
    change is audited and can be undone.
    Built: suggestions on Inbox rows, the review page and the Director's instruction form
    (unit and lead preselected); `/documents/intake/routing` for workflow administrators.
    Offline check on a read-only copy: 248 open emails, 87 with a suggested unit (68 high
    confidence), 11 FOI requests. The rest carry their content in attachments (stage 5).

### Stage 5 — AI layer — live in 10.83 (email text only; attachments still use OCR)

14. Uses the existing AI service (Gemini, Groq fallback, daily budget caps, graceful
    fallback). For items the rules could not label confidently: a two-line summary,
    type, action, division and requests, each with a quoted source passage.
15. Volume is about 14 emails a working day, well within free-tier limits.
    Built: quick reading (`intake_label`) for summary, type, action and unit from the first 4,000
    characters; full reading (`intake_read`, Gemini only) for long emails and unsure routing,
    adding requests. Both use the existing Gemini key (owner decision Dec 5: reuse it, no
    separate paid key). Both opt-in at /admin/ai; every value must quote the email.
    Offline check on a read-only copy: 197 of 248 open emails would be read, 171 fully.
    Attachment text (candidate 10.85, owner request Dec 6): with `intake_attach` on (opt-in at
    /admin/ai, Gemini only), reading an attachment by OCR also sends the email's first 4,000
    characters plus the OCR text for a full reading with quotes. The OCR text is not stored; the
    reading is reused for the same file content unless read again.

### Stage 6 — Learn and measure — live in 10.83

16. Record each suggestion and the person's final value. A monthly report shows
    accuracy by label and the rules that are most often corrected.
17. Measures: share of items correctly dismissed or labelled, time from arrival to
    registration, queue size at day end.
18. Each stage is tested offline against a read-only copy of the live queue before
    release; only counts are recorded.
    Built: `/documents/intake/learning` (records or workflow administrators), monthly. The
    routing suggestion is now kept at registration (`routing_json`); the day-end queue is
    recorded from release (`document_intake_daily`). Offline check (Dec 6, counts only): 55
    emails sorted out in December, none returned; no email-registered documents yet.

## Owner decisions (December 4, 2026)

1. Noise goes straight to Dismissed, with the rule that matched as the reason, and can
   be returned to the queue.
2. "For information" mail is registered with a number like any other document.
3. AI: the free tier is acceptable for simple work (labels, short summaries); harder
   work (long documents, request extraction, routing when unsure) uses a paid tier.
   Stage 5 (Dec 5): the owner chose to reuse the existing Gemini key for both.
4. Routing: owner approved drafting the topic list from the interim structure. Draft:
   [intake_routing_draft_2026.json](org/intake_routing_draft_2026.json) (keywords per section,
   MSU and AU), awaiting owner corrections. Tried on the 465 live emails (counts only):
   about half matched a unit, mostly Sections 3–5 and the AU; the rest were noise or had
   their content only in attachments, which stages 2 and 5 will read. "attendance" was
   dropped as a keyword because invitations use it.
   Owner corrections: FOI requests go first to the FOI focal person (set in the app, not
   named in tracked files), then to the section whose topic matches the data asked for;
   personnel orders (DPO) and JOAS go to the AU. The list is accepted for now.
5. Gmail thread ID: approved. The importer script change ships with stage 1; the owner
   pastes it into Apps Script.

## Build order

One release per step, each with tests and an offline check against the queue copy:

1. Stage 1 (noise filter, conversation grouping by subject, repeated attachments).
2. Stage 2 (type, action, references, dates).
3. Stage 3 (lanes and one-tap confirm).
4. Stage 4 (routing and the routing keywords page).
5. Stage 5 (AI), after the paid provider is chosen.
6. Stage 6 (learning report) alongside stages 2–5.
