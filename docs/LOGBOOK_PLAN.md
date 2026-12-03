# Monthly scanned logbook: plan — December 3, 2026

Request: Spot Feedback #230 (Dec 1): "A logbook section or feature that everyone can have a copy of
Scanned Logbook for every month. Every month have a assigned employee to take the scanned logbook via
Preview App in iPhone." The owner said "ok" to a plan first (Dec 3).

## Proposal

1. **A Logbook page** (Office menu) listing one entry per month, newest first. Each entry shows the month,
   who is assigned, and the scanned copy once it is in, with a View button.
2. **One person assigned per month.** An Administrator picks the person for each month on the Logbook
   page. They can fill several months ahead, so the duty rotates.
3. **Reminder.** On the last working day of the month the assigned person gets an email and a bell note
   ("Scan this month's logbook"). Reminders repeat on the next two working days until the scan is in.
4. **Upload from a phone.** The assigned person scans the pages with the iPhone's document scanner (Notes,
   Files or Preview), saves one PDF and uploads it from the Logbook page. Up to 25 MB, PDF only. An
   Administrator can also upload or replace a month's scan.
5. **Everyone can view.** All signed-in staff can open any month's PDF. Viewing needs no Google
   account. Every upload, replacement and deletion is recorded in the audit log.
6. **Storage.** The PDFs are kept in the office's Google Drive through the existing documents relay, in
   a Logbook folder, not in the app's database. This keeps backups small. No Apps Script change: the
   relay's upload action already exists.

## Decisions needed from the owner

1. Which logbook: the office attendance logbook, the visitors' logbook, or both? Both is one more list on
   the same page.
2. Who assigns the person each month: any Administrator, or a named person (for example the
   Administrative Officer)?
3. How long should scans be kept (for example 3 years), or kept indefinitely?

## Size

About one release. It needs one small table (month, kind, assignee, file id, uploaded by and when).
