# Document intake review — December 4, 2026

Read-only look at the live intake queue, taken from the 12:53 UTC backup snapshot
(copied to temporary storage, never run by the app, deleted afterwards). Counts only;
no message content is recorded here.

## What is in the queue

1. 551 items from 465 Gmail messages (blhsd mailbox), October 19 – December 4.
   About 14 messages a working day.
2. All 551 are still **waiting**. None has been registered, dismissed or flagged.
   The 7 documents in the registry are outgoing memos/advisories made in the app,
   not intake items.
3. 244 messages are body-only; 221 carry attachments (PDF 245, images 40,
   Excel 15, PowerPoint 6, Word 1). 52 attachments are exact repeats of another item.
4. 228 messages (49%) are replies or forwards; 93 conversations account for 304
   messages. One conversation can appear up to several times.
5. 59% come from doh.gov.ph, then regional offices, Gmail accounts and Google
   notifications (172 distinct senders).

## What kinds of mail arrive (subject keywords, approximate)

1. Meeting and event invitations: about 160 (including calendar invites).
2. Requests for inputs, reports, comments or data: about 125.
3. Memos, orders, advisories, circulars: about 60.
4. Noise: about 80 — Office Connect's own mail (relay failure summaries, wellness
   approval emails), Google Drive/Docs share and comment notices, system maintenance
   notices, promotional mail.
5. FOI requests: 15. DTRAK numbers: 7. Deadline phrases ("on or before", "deadline"): 65.

Senders tag subjects consistently: [MEMO], [NOTICE OF MEETING], [SAVE THE DATE],
[eFOI], [ADVISORY], [INVITATION], [FYI], [ADVANCE COPY], [URGENT], [REQUEST FOR COMMENTS].

## What the platform does today

1. Every draft is typed **Unclassified** (550 of 551); only direction, subject, sender
   and received date are filled.
2. Field suggestions exist on 3 items only.
3. 25 items carry "Check all attachments before registering."
4. There is no bulk action and no reset. An item can only be dismissed one at a time,
   with a written reason, by someone with intake access. Changing the watched folders
   is blocked while scans are queued.
5. The Gmail importer takes only same-day mail, so clearing the queue in the app does
   not re-import older mail. Drive files are not touched by the app's queue.

## Lessons

1. The queue is too large to work by hand: sorting has to happen before a person looks.
2. Conversations should be one item, not one per reply.
3. Noise is recognisable from sender and subject and should never reach the queue,
   starting with the app's own emails.
4. Subject tags, DTRAK and FOI numbers and deadline phrases give type, references and
   due date for many items without AI.
5. Repeated attachments should be linked to the first copy.

## Proposed next steps (owner to choose)

1. Testing reset: a Super-Administrator action that dismisses every waiting item
   (or those before a chosen date) with the reason "Test reset", keeping history and
   allowing return to the queue. A full purge is possible but cannot be undone except
   from backup.
2. Sorting agent, in stages: (a) noise filter and thread grouping; (b) rule-based type,
   reference and deadline suggestions from the patterns above; (c) AI suggestion of type,
   division and action, shown as unverified for a person to confirm.
