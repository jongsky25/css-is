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

## Owner decisions (December 4, 2026)

1. Any member of the Admin Unit (Administrative Section) can be assigned. One logbook.
2. It is a Google Drive folder per month in the existing Google Workspace, not an upload into the app.
3. A page lists all the months.

## As built (10.70)

1. `/logbook` (Office menu) for every signed-in account: each month, who is assigned, its status and an
   Open folder link. The current month and the next two are always listed.
2. Admin Unit members and Administrators assign a member to a month. The relay then makes
   ROOT/Logbook/`YYYY-MM Month` (relay script version 5, `logbook_folder`): every office account can view
   the Logbook folder; the assignee and the Admin Unit can add files to the month's folder. Access is only
   added, never removed. Google sends no sharing emails.
3. The assignee scans with the phone (Google Drive app: + then Scan) straight into the month's folder,
   then presses Mark scanned. The bell reminds them from the 25th, and about earlier months not marked.
4. Retention: the scans stay in Drive and the app never deletes them; the office manages the folder.
5. Until script version 5 is pasted, assignments save and the page says the folders are waiting.

## Change (10.79, owner request December 5, 2026)

The owner did not want a person per month. One standing list, "Who scans the logbook", replaces it:
the Admin Unit ticks one or more members and the list holds for every month. Any of them can add scans,
mark a month scanned and gets the reminder until someone marks it. Folders are made when the list is
saved (current month) or with Make folder on any listed month. The old per-month assignee carries over
until the list is first saved.

## Size

About one release. It needs one small table (month, kind, assignee, file id, uploaded by and when).
