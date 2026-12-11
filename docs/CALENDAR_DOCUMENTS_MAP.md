# Calendar documents and the Documents module

Prepared December 11, 2026. What a calendar item produces, how it relates to the Documents module, and what was
changed to connect them.

## 1. What a calendar item produces

| Document | How it is made | What the app keeps |
|---|---|---|
| Notice of meeting (Google Doc) | Relay draft from the item's date, time, venue, link and invitees (`activity_docs._notice_of_meeting`) | Link in `calendar_entry_doc` |
| Notice of meeting (email) | Same facts plus a typed agenda, sent to the people on the item (`calendar_notice.py`) | `calendar_entry_notice`, `calendar_entry_notice_to` |
| DPO, invitation memo, external letter, concept note, program flow, executive briefer, minutes | Relay drafts, suggested from the item's kind (`activity_docs.DOCS`) | Link in `calendar_entry_doc` |
| Other office's invitation letter | Uploaded to Drive | Link in `calendar_entry_outside` |
| `.ics` file | `calendar_ics.entry_event` | Nothing |
| Room request and meal form PDF | Rooms module, when a room is booked | Rooms tables |

Draft content is never stored; only the latest link is.

## 2. Relationship with Documents, before this change

1. No calendar draft was ever registered: no number, routing, review, release or search.
2. `documents_calendar.confirm` linked a record to a calendar item (`document_calendar`), but only the Documents
   module read that table. The calendar item never showed its records.
3. The Inbox reads an event date from incoming invitations and notices of meeting, but the calendar follow-up
   started blank.

## 3. What changed

1. **Register in Documents** under each drafted document on the calendar item. It opens
   `/documents/new?calendar_entry=<id>&calendar_doc=<key>`, filled in as an Outgoing draft with the draft's link.
   The person checks and saves it; registering is never automatic, because it uses a permanent annual number and
   starts routing. Saving links the record to the item in the same transaction (`documents_calendar.link_registered`).
2. The calendar item shows, per document, the registered number linked to the record. A person who may not see the
   record sees only "Someone has registered this draft in Documents", with no number or subject. Other records
   linked to the item are listed under "Linked records in Documents", again only when visible
   (`documents_calendar.for_entry`).
3. The record page names its calendar item instead of offering a second link.
4. "Suggest a calendar follow-up" starts on the Inbox's event date, with a reminder to check it against the letter.

A record matches a draft by Drive file id, or else by type equal to the document's label. "Draft again" makes a new
Google Doc. The item then says the record holds an earlier draft, and the person attaches the new one on the record.

Tests: `tests/test_documents_calendar_drafts.py`.

## 4. E-signature on the notice of meeting (second change)

1. The notice template carries one `{{OFFICE_CONNECT_SIGNATURE}}` line above the Director's name, and the file-copy page
   leaves it out (setup steps in [ACTIVITY_DOCS_SETUP.md](ACTIVITY_DOCS_SETUP.md)).
2. Registering a calendar draft now also attaches it as the record's draft version, after Drive confirms the exact file
   (`documents_calendar.attach_draft`). Only a draft version can be approved and signed. If Drive cannot confirm it, the
   registration still stands, and the record says so and fills the draft into "Attach an exact draft version".
3. The path is then the module's own: verify, send to review, the Director approves, previews and signs (a separate signed
   PDF in Drive), release.

## 5. Not done

1. The emailed notice is not registered. It is a message, and its send record stays on the calendar item.
2. A follow-up made from an incoming notice of meeting is still a generic private reminder. It does not create a
   calendar item with the meeting's title, because document content must not enter calendar audiences.
