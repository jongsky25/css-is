"""Guided page tours — the SINGLE source for both the live coach-mark tour
(static/js/tour.js) and the written manual at /help.

Each key matches the `cur` page key derived in templates/dash_layout.html (which
itself comes from each route's `nav_active`). A tour is an ordered list of steps:

    {"target": "<css-selector>", "title": "<short>", "body": "<one or two plain sentences>"}

The matching element on the page must carry that selector (usually a
`data-tour="..."` attribute). A step whose target is absent for the current
user/role is skipped silently by tour.js — so manager-only steps never break a
staff member's tour. Keep tours short (3–6 steps) and write the body in plain
language, matching the CHANGELOG voice (no jargon).

`tour_for(key)` returns the list for a page (or [] when none) and is exposed as a
Jinja global so dash_layout.html can serve only the current page's tour. The full
TOURS dict is rendered, cap-filtered, by the /help manual.
"""

from __future__ import annotations

import tours_fil

# Keyed by the dash_layout `cur` page key. Public/survey pages get no tours.
# The order is the /help guide's order: everyday office features first, then
# the Customer Satisfaction Survey pages. tests/test_tours_browser.py opens every
# tour on its page, so a new tour needs its URL there too.
# Targets are plain CSS selectors resolved against the live page; most reuse an
# existing landmark class so no template markup was needed. A step whose target
# is absent (hidden by role, or no data yet) is skipped silently.
TOURS = {
    "home_page": [
        {"target": "[data-tour='search']",
         "title": "Search and ask in one box",
         "body": "Try “due this week”, a colleague’s name or a claim number. Use All results to choose a category, "
                 "then Full results to see more. If nothing matches, try a suggested word. For “who is in the office today?”, "
                 "choose Ask. Ctrl-K or the magnifier opens search anywhere."},
        {"target": "[data-tour='oc-tabs']",
         "title": "Team, Me or Calendar",
         "body": "Team shows your unit today. Me shows only your own breaks, filings and requests. "
                 "Calendar opens the full office calendar without leaving this page."},
        {"target": "[data-tour='oc-today']",
         "title": "Who is where today",
         "body": "How many of your team are in the office, working from home, in the field or on leave. "
                 "Tap a group for names, or Day by day for the whole week."},
        {"target": "[data-tour='oc-status']",
         "title": "Where you stand",
         "body": "Your wellness hours this week, your work arrangement, and where you will be. Tap a tile to open it."},
        {"target": "[data-tour='oc-todo']",
         "title": "Needs you",
         "body": "Things waiting on you: a break to check in, an arrangement to file, a request to approve. "
                 "Tap a line to do it. When the list is empty, you are up to date."},
        {"target": "[data-tour='oc-calendar']",
         "title": "Your week",
         "body": "The next seven days from the office calendar: meetings, trips, holidays and who is away. "
                 "On Me, tap a day to see its items. Open the calendar to add something."},
        {"target": "[data-tour='oc-trends']",
         "title": "Wellness and work arrangement",
         "body": "Open this for your team's charts: wellness hours used, work arrangements filed and "
                 "activities run. Each chart links to its full page."},
        {"target": "[data-tour='oc-shortcuts']",
         "title": "Shortcuts",
         "body": "One tap to request a wellness break, file your work arrangement, reserve a room, "
                 "file travel or ask for supplies."},
    ],
    "calendar": [
        {"target": "[data-tour='cal-views']",
         "title": "Choose a layout",
         "body": "List shows what is coming up. People shows who is where each day. Timeline, Week and Month "
                 "show the same items laid out by date. The page remembers your choice."},
        {"target": "[data-tour='cal-add']",
         "title": "Add an item",
         "body": "Add a meeting, training, trip, deadline or leave. Name the people involved so it shows on "
                 "their calendars too."},
        {"target": "[data-tour='cal-search']",
         "title": "Search and choose whose",
         "body": "Search titles, places and people. Use Whose to switch between your own items, your section, "
                 "your division or everything you can see."},
        {"target": "[data-tour='cal-filters']",
         "title": "Filter the calendar",
         "body": "Show only one type, status, tag or unit. Each filter you use appears as a chip; tap its ✕ to remove it."},
        {"target": "[data-tour='cal-more']",
         "title": "More",
         "body": "Quick add, reserve the conference room, see birthdays, and set up your calendar on your phone."},
    ],
    "work_arrangement": [
        {"target": "[data-tour='wa-current']", "title": "Your schedule today",
         "body": "This shows the arrangement in force for the current half-month: regular on-site, compressed workweek, or a work-from-home day. If nothing was filed, you are on the regular schedule."},
        {"target": "[data-tour='wa-periods']", "title": "File for the next period",
         "body": "Each open period shows its deadline. File for it, or ask for a change if one is already approved. Filing closes on the Friday before the period begins."},
        {"target": "[data-tour='wa-noawa']", "title": "No arrangement at all?",
         "body": "On leave or waiting for a decision from outside the bureau? Mark yourself here with a short reason so your row is not left blank. It needs no approval."},
        {"target": "[data-tour='wa-noawa-tag']", "title": "You are marked as having no arrangement",
         "body": "Your reason shows on ANNEX C and carries into every new period. Update the reason here, or remove the tag when you have an arrangement to file."},
        {"target": "[data-tour='wa-chief']", "title": "For chiefs and the Admin Officer",
         "body": "Open the approvals queue to decide your staff's requests, or the period schedule to see the whole team and download ANNEX C."},
    ],
    "work_arrangement_file": [
        {"target": "h1.page", "title": "File your work arrangement",
         "body": "One arrangement per half-month period. It goes to your approver, and your current arrangement stays in force until they decide."},
        {"target": "[data-tour='wa-file-period']", "title": "Pick the period",
         "body": "Choose which half-month you are filing for. Each choice shows its filing deadline."},
        {"target": "[data-tour='wa-file-type']", "title": "Pick your arrangement",
         "body": "Regular on-site, compressed workweek or a work-from-home day. For the last two, pick the weekday; you will be warned if few colleagues would be left on-site that day."},
        {"target": "[data-tour='wa-file-send']", "title": "Send it for approval",
         "body": "Add an optional note above, then send. Check the result on My work arrangement; you can withdraw it while it is still waiting."},
        {"target": "[data-tour='wa-file-form']", "title": "Nothing open?",
         "body": "If no period is open, filing has closed for now. Come back after the next cut-off, or ask an admin to reopen a period."},
    ],
    "work_arrangement_day": [
        {"target": "[data-tour='waday-views']", "title": "Day or week",
         "body": "Day shows one date. Week opens the week that includes this date."},
        {"target": "[data-tour='waday-pick']", "title": "Pick a day",
         "body": "Use the arrows to skip weekends, or pick a date and tap Go. Back to today returns to the current date."},
        {"target": "[data-tour='waday-counts']", "title": "The day at a glance",
         "body": "Choose a count to filter the list. Search by name, position or section. Clear filters restores the full list."},
        {"target": "[data-tour='waday-group']", "title": "Who is where",
         "body": "Each group shows a planned location or a day away. Pending approval means the filing still needs a decision."},
        {"target": "[data-tour='waday-legend']", "title": "What this shows",
         "body": "Open this guide to see how weekly reports, calendar trips and Annex C determine the plan. Office Connect does not track attendance."},
    ],
    "work_arrangement_schedule": [
        {"target": "[data-tour='wa-sched-upcoming']", "title": "Next period is being filed",
         "body": "Approvals made this week belong to the next period. Open it or download its ANNEX C here so you print the right sheet."},
        {"target": "[data-tour='wa-sched-summary']", "title": "One period at a glance",
         "body": "Use earlier and later to move between periods. The tiles show how many have filed, how many are approved or waiting, and the day with the fewest people on-site."},
        {"target": "[data-tour='wa-sched-download']", "title": "Download ANNEX C",
         "body": "Get the period's ANNEX C as Excel or PDF, or both halves of the month in one Excel file. Only approved arrangements print."},
        {"target": "[data-tour='wa-sched-coverage']", "title": "Who is on-site each day",
         "body": "Check each weekday for thin coverage. Names of people who have not filed yet are listed below the table so you can remind them before the deadline."},
        {"target": "[data-tour='wa-sched-roster']", "title": "The full roster",
         "body": "Everyone in your view with their arrangement and status. Admins can also mark someone who is not logging in, for example a person on leave."},
    ],
    "wellness": [
        {"target": "[data-tour='well-companion']",
         "title": "Your companion",
         "body": "Your companion grows as you earn points. Tap it to care for it. "
                 "Rename it or change its look on your profile."},
        {"target": "[data-tour='well-points']",
         "title": "Points and streak",
         "body": "Breaks taken and reflections earn points, and each week in a row adds to your streak. "
                 "From January 2027, filing your work arrangement on time and other tasks earn points too."},
        {"target": "[data-tour='well-week']",
         "title": "This week's 2 hours",
         "body": "You may take up to 2 hours of wellness break each week. The dots show hours already claimed. "
                 "Tap Request a break to book your time."},
        {"target": "[data-tour='well-requests']",
         "title": "My break requests",
         "body": "Track each request. After an approved break, tap Check in to record it and earn points. "
                 "Withdraw a request if your plans change."},
        {"target": "[data-tour='well-chief']",
         "title": "For section chiefs",
         "body": "Open your approvals, see how your section uses its hours, or file a break your staff "
                 "took but could not file in time."},
    ],
    "wellness_apply": [
        {"target": "[data-tour='wapply-left']",
         "title": "Hours left",
         "body": "How many of the week's 2 hours you can still request. A request waiting for approval already counts."},
        {"target": "[data-tour='wapply-date']",
         "title": "Pick a day",
         "body": "Choose a workday in the current week."},
        {"target": "[data-tour='wapply-length']",
         "title": "One or two hours",
         "body": "Take the 2 hours in one sitting or split them into two 1-hour breaks."},
        {"target": "[data-tour='wapply-time']",
         "title": "Start time",
         "body": "Only times you can still book are shown. Choose a slot, or type an exact time."},
        {"target": "[data-tour='wapply-activity']",
         "title": "What you plan to do",
         "body": "Pick a healthy activity, such as exercise or rest. Choose Others and describe it if it is not listed."},
        {"target": "[data-tour='wapply-send']",
         "title": "Send for approval",
         "body": "Your request goes to your approver, named on the button. You will be notified when they decide."},
    ],
    "wellness_leaderboard": [
        {"target": "[data-tour='lb-period']", "title": "Choose the period",
         "body": "See this month, this quarter or all time. A month or quarter counts only the points earned in it."},
        {"target": "[data-tour='lb-scope']", "title": "Choose who to compare with",
         "body": "Compare your companion with your section, your division or the whole bureau. It starts with the whole bureau."},
        {"target": "[data-tour='lb-me']", "title": "Where you stand",
         "body": "Your rank and points for the period and group you picked."},
        {"target": "[data-tour='lb-table']", "title": "Every companion",
         "body": "People appear by their companion's name only. Your row is highlighted. Points, breaks, streaks and badges are shown for each."},
        {"target": "[data-tour='lb-note']", "title": "How to move up",
         "body": "Take your weekly wellness break and care for your companion. Ties go to the longer care streak, then to more badges."},
    ],
    "wellness_approvals": [
        {"target": "h1.page",
         "title": "Your approvals",
         "body": "Everything waiting on your decision, in one place. The heading tells you how many requests are waiting."},
        {"target": "[data-tour='appr-jump']",
         "title": "Jump to a queue",
         "body": "Wellness breaks, work arrangements and conference room requests, with how many each has waiting. "
                 "Queues with requests are listed first."},
        {"target": "[data-tour='appr-wellness']",
         "title": "Wellness breaks",
         "body": "Search by employee or section. Check the time and weekly hours, then choose Approve or Deny. You can add a message to the employee before confirming."},
        {"target": "[data-tour='appr-awa']",
         "title": "Work arrangements",
         "body": "Choose a period or select Changes or Flagged. Compare the requested schedule with the current one and check any staffing warning."},
        {"target": "[data-tour='appr-rooms']",
         "title": "Conference room",
         "body": "Room requests. Competing requests for the same hours are shown so you can decline them."},
        {"target": ".aq-actions",
         "title": "Review your decision",
         "body": "Choose Approve or Deny to review the effect on the schedule. You can add a message to the employee before confirming."},
    ],
    "wellness_team": [
        {"target": "[data-tour='wteam-week']", "title": "Choose the week",
         "body": "Use the arrows to see other weeks. File a late break is here too."},
        {"target": "[data-tour='wteam-export']", "title": "Download the register",
         "body": "Pick the dates and download the Annex A register in Excel. Clear both dates to get the full register."},
        {"target": "[data-tour='wteam-tiles']", "title": "The week at a glance",
         "body": "How much of the weekly entitlement was used, how many requests are waiting, and how many breaks had a reflection."},
        {"target": "[data-tour='wteam-sections']", "title": "By section and person",
         "body": "See hours used against hours entitled for each section, then each person's pending, approved and completed breaks."},
        {"target": "[data-tour='wteam-queue']", "title": "Requests still waiting",
         "body": "Every request not yet decided, from any week. Ones waiting two days or more are marked."},
    ],
    "wellness_late": [
        {"target": "[data-tour='wlate-staff']", "title": "Choose the staff member",
         "body": "Pick the person who took a wellness break but could not file it in time."},
        {"target": "[data-tour='wlate-when']", "title": "When it was",
         "body": "Enter the date and start time. It must be a weekday, back to the first day of last month."},
        {"target": "[data-tour='wlate-length']", "title": "How long",
         "body": "Choose how many hours the break took."},
        {"target": "[data-tour='wlate-activity']", "title": "Activity and reason",
         "body": "Pick the activity, then say why it is filed late. The reason is shown to the approver and the staff member."},
        {"target": "[data-tour='wlate-submit']", "title": "File it",
         "body": "Filed by the section chief, the break is approved at once. Filed by an administrator, it goes to the chief to decide."},
    ],
    "rooms": [
        {"target": "[data-tour='rooms-tabs']", "title": "Conference room tabs",
         "body": "See availability, track your reservations, and check your meal requests. The Administrative Section also gets tabs for approvals, closures and the door display."},
        {"target": "[data-tour='rooms-week']", "title": "Move between weeks",
         "body": "Use the arrows to see other weeks, or Today to come back to this week."},
        {"target": "[data-tour='rooms-legend']", "title": "Read the board",
         "body": "This shows the earliest date you can request and what each mark means: free, requested, booked, yours or unavailable."},
        {"target": "[data-tour='rooms-board'] .rm-grid", "title": "Pick your hours",
         "body": "Tap a free hour, then another on the same day, to choose a range. Then fill in the meeting details in the request form and send it."},
        {"target": "[data-tour='rooms-request-open']", "title": "Open the request form",
         "body": "On a phone or smaller screen, tap + Request to fill in the date, hours and meeting details yourself."},
        {"target": "[data-tour='rooms-mine-upcoming']", "title": "Your reservations",
         "body": "Each request shows its status and the next step. Approved means the room is yours; Requested is still waiting on the Administrative Section."},
        {"target": "[data-tour='rooms-mine-withdraw']", "title": "Withdraw a reservation",
         "body": "No longer need the room? Tap Withdraw, add a reason if you like, and confirm. The hours become free for others."},
    ],
    "rooms_meals_mine": [
        {"target": "[data-tour='meals-tabs']", "title": "Meal requests",
         "body": "Request meals for any activity or venue, even without a room booking. My meal requests shows how each one is going."},
        {"target": "[data-tour='meals-form']", "title": "Describe the activity",
         "body": "Give the title, date, venue and number of people. Send it at least 2 calendar days before the activity."},
        {"target": "[data-tour='meals-times']", "title": "Choose the meals",
         "body": "Tick each meal you need and set its delivery time. Add dietary needs in the box above."},
        {"target": "[data-tour='meals-send']", "title": "Submit",
         "body": "There is no approval step. The Administrative Section orders the meals; follow progress under My meal requests."},
    ],
    "meals_mine": [
        {"target": "[data-tour='meals-tabs']", "title": "Your meal requests",
         "body": "Request new meals here, or come back to this tab to see where each request stands."},
        {"target": "[data-tour='meals-status-help']", "title": "How to tell it went through",
         "body": "Open this to learn what each status means. Ordered is your confirmation. You are not notified of changes, so check this page."},
        {"target": "[data-tour='meals-list']", "title": "Each request and its meals",
         "body": "Open a reference to see the details. The status of every meal is shown with the date it was last marked."},
    ],
    "travel_mine": [
        {"target": "[data-tour='travel-tabs']", "title": "Travel claim tabs",
         "body": "See your claims, open the claims table, file a new claim, or check the policy rates used for the forms."},
        {"target": "[data-tour='travel-warn']", "title": "Something needs liquidating",
         "body": "A cash advance was handed in but has no liquidation yet. Use the link to file it."},
        {"target": "[data-tour='travel-todo']", "title": "Activities that may need a claim",
         "body": "In-person and hybrid activities you are part of appear here. Choose File a claim to start, or No claim needed to hide one."},
        {"target": "[data-tour='travel-blank']", "title": "Not on the calendar?",
         "body": "Use this to file for travel that is not listed above."},
        {"target": "[data-tour='travel-filings']", "title": "Your filings",
         "body": "Every claim you started, with its status and due date. Open one to see its checklist, forms and next step."},
        {"target": ".tv-guidance", "title": "Who acts next",
         "body": "On a claim, this box tells you who needs to act and what to do next."},
    ],
    "travel_review": [
        {"target": "h1.page", "title": "Review travel papers",
         "body": "Travellers who chose you ask you to check their forms and attachments before they hand in the paper copies. Approving here does not approve or pay the claim."},
        {"target": "[data-tour='travel-review-queue']", "title": "Waiting for you",
         "body": "Each claim sent to you is listed here. Choose Review the papers to open it."},
        {"target": "[data-tour='travel-review-docs']", "title": "Check each document",
         "body": "Open every form and uploaded file and check it is complete and correct."},
        {"target": "[data-tour='travel-review-note']", "title": "Note what is wrong",
         "body": "Add a note for each missing or incorrect item, so the traveller knows exactly what to fix."},
        {"target": "[data-tour='travel-review-actions']", "title": "Send back or approve",
         "body": "Send your notes to return the claim to the traveller, or approve when everything is in order. Either way the traveller gets an email."},
    ],
    "travel_verify": [
        {"target": "h1.page + p.lede", "title": "What this page is for",
         "body": "Some travel claims need the Administrative Section to confirm a fare, route or role. You record the decision here; nothing on this page pays or approves a claim."},
        {"target": "[data-tour='tverify-queue']", "title": "Flags waiting for you",
         "body": "Each flag waiting for a decision, with the traveller and activity. Open the reference to see the full filing."},
        {"target": "[data-tour='tverify-decide']", "title": "Record your decision",
         "body": "Tap Verified, or add a note and tap Reject. This does not approve or pay the claim; the traveller then finishes the checklist."},
        {"target": "[data-tour='tverify-decided']", "title": "Recently decided",
         "body": "Your section's latest decisions, with the note and who decided."},
    ],
    "travel_receive": [
        {"target": "[data-tour='treceive-waiting']", "title": "Claims to receive",
         "body": "Claims the traveller marked as submitted. They stay here until the signed papers reach the Admin Unit."},
        {"target": "[data-tour='treceive-mark']", "title": "Mark it received",
         "body": "Tap Mark received when the papers arrive, so the traveller can see it."},
        {"target": "[data-tour='treceive-done']", "title": "Recently received",
         "body": "Claims already received. Tap Undo if one was marked by mistake."},
    ],
    "travel_preaudit": [
        {"target": "[data-tour='tpre-summary']", "title": "Claims ready to sign",
         "body": "How many claims are marked ready, and how many still have something to check before the papers go to FMS."},
        {"target": "[data-tour='tpre-meaning']", "title": "What the results mean",
         "body": "Nothing outstanding means the platform sees nothing missing. It does not check the papers themselves. Decide flags in Verify travel flags."},
        {"target": "[data-tour='tpre-claim']", "title": "Each claim, point by point",
         "body": "Each memo point shows as Nothing outstanding, Check or Not applicable, with what the platform sees."},
    ],
    "documents": [
        {"target": "[data-tour='documents-heading']",
         "title": "Documents",
         "body": "Track letters, memos and requests from the moment they arrive until they are answered "
                 "or sent out. Every screen in this section starts here."},
        {"target": "[data-tour='documents-tabs']",
         "title": "The four main screens",
         "body": "For me lists what you need to do. Inbox holds new mail to register, if you handle records. "
                 "Records lets you search every document, and Overview shows the workload."},
        {"target": "[data-tour='documents-tabs-phone']",
         "title": "Your shortcuts on a phone",
         "body": "On a phone the main screens sit at the bottom: For me, Inbox if you handle records, "
                 "Search, and New. Tap More for Records and Overview."},
        {"target": "[data-tour='documents-new']",
         "title": "Register a document",
         "body": "Tap New document to record an incoming or outgoing document. You can attach the file "
                 "and say who should act on it."},
        {"target": "[data-tour='documents-views']",
         "title": "Choose what to see",
         "body": "My next steps shows the documents waiting for you. Mentions shows where you were tagged. "
                 "Shared work lists your work tasks. Directors and division heads get their own lists here too."},
        {"target": "[data-tour='documents-filter']",
         "title": "Narrow the list",
         "body": "Show only steps that are ready for you, waiting on someone else or needing attention. "
                 "Choose Overdue only for late steps. In My next steps you can also choose today, tomorrow or this week. Tap Apply filters."},
        {"target": "[data-tour='documents-work-views']",
         "title": "Your shared work",
         "body": "Needs my action lists work tasks and decisions waiting for you. Waiting for review lists "
                 "what you handed in. Open a card to see the next step."},
    ],
    "work": [
        {"target": "[data-tour='work-nav']",
         "title": "Shared work",
         "body": "Shared work keeps a task's goal, its lead and its letters in one place. Use these links "
                 "to see your own tasks, every work item, your team's progress and the latest discussion."},
        {"target": "[data-tour='work-views']",
         "title": "What needs you",
         "body": "Needs my action lists the tasks and decisions waiting for you. Waiting for review lists "
                 "what you have handed in and is waiting for someone else."},
        {"target": "[data-tour='work-item']",
         "title": "One task per card",
         "body": "Each card shows the task, its next step and the target date. Tap the button on the card "
                 "to do the next step. Target dates are internal; official deadlines still apply."},
        {"target": "[data-tour='work-new']",
         "title": "Start a work item",
         "body": "Start a new work item when a task needs several people. Name the expected result, "
                 "the lead and the target date."},
    ],
    "supplies": [
        {"target": "[data-tour='supplies-nav']",
         "title": "Find your way in Supplies",
         "body": "These links open each part of Supplies. Staff see Home, Request supplies and My requests. "
                 "Approvers, custodians and administrators also see the screens for their job."},
        {"target": "[data-tour='supplies-request']",
         "title": "Request supplies",
         "body": "Tap Request supplies, pick the items and how many you need, add a purpose, then send. "
                 "Your request goes to your approver."},
        {"target": "[data-tour='supplies-needs']",
         "title": "Waiting on you",
         "body": "Requests that are waiting for you appear here, such as a draft to finish or a request "
                 "sent back for correction. Tap the button on the card to continue."},
        {"target": "[data-tour='supplies-latest']",
         "title": "Follow your requests",
         "body": "Your latest requests show where each one is, from approval to release. "
                 "When you receive the items, confirm it on the release."},
        {"target": "[data-tour='supplies-counts']",
         "title": "Work waiting for you",
         "body": "Each box counts records you can act on, such as approvals, items ready to issue or "
                 "stock warnings. Tap a box to open the list."},
    ],
    "advisories": [
        {"target": "[data-tour='advisories-heading']",
         "title": "Advisories",
         "body": "Prepare, approve and send office advisories. All signed-in staff can read the advisories listed here."},
        {"target": "[data-tour='advisories-new']",
         "title": "Start an advisory",
         "body": "Tap New advisory and say what it is for: an activity, a new activity or a general notice. "
                 "Issued advisories for you lists the ones sent to you."},
        {"target": "[data-tour='advisories-help']",
         "title": "The four steps",
         "body": "Open this for the short version: write it in Google Slides, the Division Chief and then "
                 "the Director approve it, and it is emailed to the people you chose."},
        {"target": "[data-tour='advisories-filter']",
         "title": "Find an advisory",
         "body": "Filter by division, status, month or audience, then tap Filter."},
        {"target": "[data-tour='advisories-counts']",
         "title": "See where each one stands",
         "body": "These counts show how many advisories are drafts, waiting for approval, issued or need "
                 "attention. Tap one to list them."},
    ],
    "office": [
        {"target": "[data-tour='office-floor']",
         "title": "The office floor",
         "body": "Everyone's companion, placed by today's status: Office, Café for working from home, Field, "
                 "or On leave. Tap a colleague to poke, wave or high-five. Tap your own to walk it around."},
        {"target": "[data-tour='office-view']",
         "title": "Map and views",
         "body": "Neighborhood map moves between the places. Full screen and Zoom give a closer look. "
                 "People list shows everyone as simple tiles, easier on a small screen."},
        {"target": "[data-tour='office-room']",
         "title": "Conference room",
         "body": "Shows whether the room is in use right now. Tap it to see bookings or reserve the room."},
        {"target": "[data-tour='office-say']",
         "title": "Say something",
         "body": "Type a short message or tap a quick reaction. It shows as a bubble for a few seconds to "
                 "people who have this page open, and is not saved."},
    ],
    "logbook": [
        {"target": "[data-tour='logbook-scanners']",
         "title": "Who scans",
         "body": "The people chosen here scan the office logbook each month. They get a reminder from "
                 "the 25th until someone marks the month scanned."},
        {"target": "[data-tour='logbook-how']",
         "title": "How to scan",
         "body": "Open the month's folder in the Google Drive app, scan the pages as one PDF, "
                 "then come back and press Mark scanned."},
        {"target": "[data-tour='logbook-months']",
         "title": "One folder per month",
         "body": "Each month shows whether it is scanned and links to its Drive folder. "
                 "Anyone with an office email can open the folders."},
    ],
    "home": [
        {"target": "[data-tour='search']",
         "title": "Find anything fast",
         "body": "Type an activity, a resource person, a report or a page here — or "
                 "press Ctrl-K (or tap the magnifier at the top) anywhere — to jump straight to it. "
                 "This box searches the CSS side only; the home page searches everything."},
        {"target": "[data-tour='period']",
         "title": "Pick a time window",
         "body": "These buttons set the period for the four summary figures below — "
                 "switch between all-time and the most recent windows."},
        {"target": "[data-tour='stats']",
         "title": "Your headline numbers",
         "body": "Responses received, people rated, overall satisfaction and how many "
                 "activities collected feedback — all for the window you chose above."},
        {"target": "[data-tour='modules']",
         "title": "Jump to your tools",
         "body": "Each card opens a part of the system — dashboards, reports, paper "
                 "entry and admin tools — showing only what your role can use."},
        {"target": "[data-tour='help']",
         "title": "Need a refresher?",
         "body": "Open this “?” any time to replay a page's tour, or open the full "
                 "written guide that collects every tour in one place."},
    ],
    "create": [
        {"target": "h1.page",
         "title": "New survey",
         "body": "Set an activity's context once here, then generate the QR codes people "
                 "scan to rate it."},
        {"target": "fieldset",
         "title": "One step at a time",
         "body": "Work down the numbered sections — event type, the activity details, "
                 "then the QR options."},
        {"target": "button[type='submit']",
         "title": "Generate & save",
         "body": "Once the sections are filled in, this creates the activity and its QR "
                 "codes in one go."},
    ],
    "arta": [
        {"target": "[data-tour='arta-intro']", "title": "One link for walk-in clients",
         "body": "This QR code and link stay open for the whole bureau. Post it at the desk or share it online; there is nothing to create per client."},
        {"target": "[data-tour='arta-qr']", "title": "The QR code",
         "body": "Clients scan this code or open the link below it to give feedback."},
        {"target": "[data-tour='arta-download']", "title": "Download it",
         "body": "Save the QR code as a picture to print or post."},
        {"target": "[data-tour='arta-counts']", "title": "How answers count",
         "body": "Each answer counts in the period the client sends it. Clients can name who served them, so the score goes to that section."},
        {"target": "[data-tour='arta-entries']", "title": "Fix a submitted slip",
         "body": "Open Manage entries to correct or archive a walk-in answer that was entered wrongly."},
    ],
    "shared": [
        {"target": "[data-tour='shared-intro']", "title": "Shared materials",
         "body": "Programmes, slides, recordings and certificates from concluded activities, once their organizers choose to share them."},
        {"target": "[data-tour='shared-item'], .swrap .empty-state", "title": "Open an activity",
         "body": "Tap an activity to see and download its materials. If the list is empty, nothing has been shared yet."},
        {"target": "[data-tour='shared-count']", "title": "How many files",
         "body": "The number of resources shared for each activity."},
    ],
    "monitor": [
        {"target": "h1.page",
         "title": "Monitor",
         "body": "Track who registered and who has answered the survey, activity by "
                 "activity."},
        {"target": ".mon-list",
         "title": "Your activities",
         "body": "Each activity in its lifecycle — upcoming, ongoing, then recently "
                 "wrapped."},
        {"target": ".mon-card",
         "title": "Open one to track it",
         "body": "See the live count of who registered and who has completed the CSS."},
    ],
    "encode": [
        {"target": "[data-tour='encode-intro']", "title": "Enter paper responses",
         "body": "Choose the survey form that matches the paper responses. Paper entry records submitted feedback; it does not create a new activity."},
        {"target": "[data-tour='encode-walkin']", "title": "Walk-in service feedback",
         "body": "Use the standing walk-in form for ARTA service feedback. Check that the paper uses this survey before entering it."},
        {"target": "[data-tour='encode-search']", "title": "Find the right activity",
         "body": "Search for the activity or resource person, check its date and form type, then choose Enter. Copy the paper answers carefully and save each response once."},
    ],
    "pulse": [
        {"target": ".scopebar",
         "title": "Set scope & period",
         "body": "Narrow everything on this page to a division or a time window — every "
                 "figure below updates to match."},
        {"target": ".winbar",
         "title": "Choose the window",
         "body": "Flip the vital signs between recent windows to see how the current "
                 "period compares with the one before."},
        {"target": ".pulse-grid",
         "title": "The three vital signs",
         "body": "Your headline service-quality measures, each with its status shown at "
                 "a glance so you can see what needs attention."},
        {"target": ".sum-grid",
         "title": "The supporting detail",
         "body": "A fuller breakdown sits below the vitals for when you need the numbers "
                 "behind the headline."},
    ],
    "people": [
        {"target": "h1.page",
         "title": "People",
         "body": "Everyone who has been rated — staff and resource persons — gathered in "
                 "one place."},
        {"target": ".scope-profile",
         "title": "The group's standing",
         "body": "A summary card for the current scope: the collective score and which "
                 "band it falls in."},
        {"target": ".searchbar",
         "title": "Find a person",
         "body": "Search by name to jump straight to someone's profile."},
        {"target": ".grid",
         "title": "Browse the cards",
         "body": "Each card is one person — open it for their full rating history and "
                 "coaching notes."},
    ],
    "teams": [
        {"target": "h1.page",
         "title": "Teams",
         "body": "How each organisational unit's activities are landing."},
        {"target": ".ucard",
         "title": "A unit at a glance",
         "body": "Each card shows a unit's score and how it's trending; open one to drill "
                 "into its sections."},
    ],
    "trends": [
        {"target": "h1.page",
         "title": "Trends",
         "body": "Movement over time — how the numbers are changing, not just where they "
                 "stand today."},
        {"target": ".tabs",
         "title": "Pick the survey type",
         "body": "Switch between walk-in, activity and resource-person trends."},
        {"target": ".panel.chart",
         "title": "Read the chart",
         "body": "Every chart has labelled axes and a note on how it's computed; hover "
                 "any point for the exact value and how it moved."},
    ],
    "participation": [
        {"target": "h1.page",
         "title": "Participation",
         "body": "Volume, coverage and blind spots — who is, and isn't, being reached."},
        {"target": ".vcards",
         "title": "Volume at a glance",
         "body": "Headline counts for responses and coverage within the current scope."},
        {"target": ".panel.chart",
         "title": "Response over time",
         "body": "See how participation rises and falls across periods."},
    ],
    "reports": [
        {"target": ".official",
         "title": "Official reports",
         "body": "These are the formal ARTA / SERVQUAL outputs you can read on screen or "
                 "download for submission."},
        {"target": ".rtabs",
         "title": "Switch report type",
         "body": "Move between the walk-in, activity and resource-person reports."},
        {"target": ".filters",
         "title": "Scope & period",
         "body": "Narrow the report to a unit and a date range before reading or "
                 "downloading it."},
    ],
    "verbatims": [
        {"target": "h1.page",
         "title": "Verbatims",
         "body": "What respondents actually wrote, in their own words."},
        {"target": ".pill-nav",
         "title": "Filter the source",
         "body": "Limit the comments to walk-in, activity or resource-person feedback."},
        {"target": ".vb-headline",
         "title": "The themes",
         "body": "A short summary of the recurring themes across all the comments."},
        {"target": ".vb-cols",
         "title": "Appreciated vs. to improve",
         "body": "Comments are sorted into what people valued and what they'd change — a "
                 "mixed comment appears under both."},
    ],
    "directory": [
        {"target": "h1.page",
         "title": "Directory",
         "body": "Your organisation's units, staff and resource persons — the backbone "
                 "the reports group everything by."},
        {"target": ".dcard",
         "title": "Work section by section",
         "body": "Set the bureau name, then build divisions, sections and people in order "
                 "down the page."},
    ],
}


# The welcome tour: shown once per account on Home, the first time it opens after
# sign-in (storage.welcome_tour_due), and again from "?" → Welcome tour. Like the
# menu, each step may name a `cap` (app._cap_ok), so each role sees its own extra
# steps. A target may list several selectors: tour.js takes the first one visible,
# so a menu step points at the menu bar on a computer and the ☰ button on a phone.
WELCOME = [
    {"target": ".topnav .brand", "title": "Welcome to Office Connect",
     "body": "Your office in one place: wellness breaks, work arrangement, rooms, travel, supplies, "
             "documents and the calendar. This short tour shows where things are."},
    {"target": "[data-tour='search']", "title": "Search or ask",
     "body": "Type what you need, such as “request supplies” or “who is in today”. For a how-to question, "
             "choose the Help result: it shows the step and can take you there."},
    {"target": ".topnav .navgroups, .topnav .nav-toggle", "title": "The menu",
     "body": "Wellness, AWA, Office, Travel and Calendar hold the everyday pages. You only see what your "
             "role can use. On a phone, tap ☰ to open it."},
    {"target": "[data-tour='oc-todo']", "title": "What needs you",
     "body": "Breaks to check in, arrangements to file and requests to decide show here. Tap a line to "
             "do it. When the list is empty, you are up to date."},
    {"cap": "approver", "target": "[data-tour='nav-wellness'], .topnav .nav-toggle", "title": "Your approvals",
     "body": "Open Approvals, in the Wellness or AWA menu, to decide wellness breaks, work arrangements "
             "and room requests in one place. The person is told of your decision."},
    {"cap": "chief", "target": "[data-tour='nav-awa'], .topnav .nav-toggle", "title": "For chiefs",
     "body": "Team monitoring and late breaks are under Wellness; the team schedule and ANNEX C are "
             "under AWA. They cover the people you approve for."},
    {"cap": "room_admin", "target": "[data-tour='nav-travel'], .topnav .nav-toggle",
     "title": "For the Administrative Section",
     "body": "The Office menu has room requests, meal orders and closures. The Travel menu has the "
             "papers to review, flags to verify, claims to receive and the pre-audit."},
    {"cap": "operate", "target": "[data-tour='nav-administrator'], .topnav .nav-toggle", "title": "Administrator",
     "body": "Settings, accounts, backups, holidays and usage insights are in the Administrator menu."},
    {"target": "[data-tour='help'], .topnav .nav-toggle", "title": "Help on every page",
     "body": "Tap ? (on a phone, in the ☰ menu) for a tour of the page you are on, or open the Help Center "
             "for all of them. Welcome tour, in the same place, shows this tour again."},
]


# "What's new": short announcements of changes people will want to try, newest
# first. Not every release note belongs here, only news worth a tap. Each entry
# is shown once per account on Home, as a centred card whose "Show me" opens the
# matching page tour (`url`, usually a tour step). `id` never changes once
# released: the account remembers the newest id it has seen. An entry may name a
# `cap` (app._cap_ok) to reach only the people it concerns. Add new entries at
# the top.
WHATS_NEW = [
    {"id": "2026-12-23-pickleball-review", "title": "See how each rally ended",
     "body": "After live singles or doubles, open Shot coach and tap Rally review. Check the last shot, "
             "the call and the score. In doubles, see how many balls each partner received.",
     "url": "/office/gym"},
    {"id": "2026-12-23-pickleball-private", "title": "Find a time to play pickleball",
     "body": "Open Play time & records in Live Rivalries. Choose each other to see when you’re both free. "
             "You can also sync future singles and doubles results across your devices.",
     "url": "/office/gym"},
    {"id": "2026-12-23-pickleball-weekly", "title": "Play for a weekly pickleball goal",
     "body": "Open Live Rivalries to race a rival to three match wins or make three wide covers with a partner. "
             "If someone leaves doubles, tap Find a fourth to keep your seat.",
     "url": "/office/gym"},
    {"id": "2026-12-22-pickleball-partners", "title": "Play with your doubles partner again",
     "body": "In Live Doubles, tap Partners to see your record together. Earn stars for long rallies, "
             "wide covers and Sync Drives. Invite a partner who’s back in the gym.",
     "url": "/office/gym"},
    {"id": "2026-12-21-office-search", "title": "Find records and deadlines",
     "body": "Tap the magnifier for shortcuts like Due this week. Search by name or reference, "
             "choose a category or open Full results. If nothing matches, tap a word to try a shorter search.",
     "url": "/?tour=1&step=1"},
    {"id": "2026-12-20-pickleball-daily-gauntlet", "title": "Try today's Daily Gauntlet",
     "body": "Choose Daily Gauntlet in Training history under Mastery. Everyone gets the same seven shots. "
             "Finish a run each day to build a streak, then retry to beat your daily best.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-music", "title": "Hear your rally build",
     "body": "Tap the sliders on the Gym map and turn on Music. Drums join after five shots, "
             "a second melody comes in at ten and the beat starts early on match point.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-gauntlet", "title": "Take the Mastery Gauntlet",
     "body": "Open Training history, tap Mastery and choose Gauntlet. Face all seven shots in random order, "
             "beat your best and hit seven Perfect returns to earn the All-Rounder court crest.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-mastery", "title": "Earn a badge for each pickleball shot",
     "body": "Open Training history and tap Mastery. Hit four Perfect returns in one drill for Bronze, "
             "Silver or Gold. Hit all five at Fast pace to unlock a crest for your court.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-adaptive", "title": "Practice your toughest shot",
     "body": "Open Training history in Records. Try a five-shot check or train the shot you find hardest. "
             "Four Perfect hits speed up the next set. One or fewer slows it down.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-training-history", "title": "Track your pickleball training",
     "body": "Finish a 5-shot set and tap History to compare your Perfect rate, find tricky shots "
             "and see your personal bests. Revisit Training history in Records on this browser.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-smart-training", "title": "Train on your toughest returns",
     "body": "Open Coach after a pickleball match. Smart training picks five balls from your misses "
             "and hardest returns. Try them again to see how many you improve.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-practice-shot", "title": "Practice a return from your replay",
     "body": "Pause a pickleball replay and tap Practice shot. Return the same ball, compare your timing "
             "and aim with the original, then try again or go back to the replay.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-interactive-replays", "title": "Review a rally shot by shot",
     "body": "After a pickleball match, open Best rally. Tap the arrows to compare timing grades, "
             "or pause a winning shot to see where it landed.",
     "url": "/office/gym"},
    {"id": "2026-12-20-pickleball-live-kitchen", "title": "Play a Kitchen Battle with a friend",
     "body": "Open Challenge, pick Kitchen and invite a player. Switch corners to force a reach, "
             "then smash a pop-up. The first player to three points wins.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-live-clutch", "title": "One rally wins in Live Clutch",
     "body": "Open Challenge, pick Clutch and invite another player. Start tied at 4–4 with a glowing ball. "
             "Win the deciding rally, then tap Clutch rematch to go again.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-live-rivals", "title": "Track your live rivalries",
     "body": "Tap your level, then Rivals → Live rivals to see your record and last five matches "
             "against each player in this browser. Win after a loss to earn a revenge win.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-medals", "title": "Collect and feature your medals",
     "body": "Earn medals in live pickleball. Tap your level, then Medal Collection to see your totals "
             "and best MVP score. Choose up to two medals for your Player Card.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-match-awards", "title": "Who earned MVP?",
     "body": "Finish a live singles or doubles match, then tap Awards. See who made the most Perfect shots, "
             "defended the toughest returns and kept the longest combo going. Either side can earn an award.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-round-robin", "title": "Play a Round Robin",
     "body": "Open Challenge → Live Doubles and choose Round Robin. Play one game with each partner. "
             "Win the most games to take the title. Point difference breaks ties.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-shuffle", "title": "Keep your team or switch partners",
     "body": "After Live Doubles, tap Rematch. Check the new pairings and vote for Keep teams or Shuffle partners. "
             "You have 60 seconds to agree. When all four votes match, the next game or Showdown starts.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-doubles-showdowns", "title": "Play a Doubles Showdown",
     "body": "Open Challenge → Live Doubles and choose Best of 3 before joining a team. "
             "Keep your partner and win two games to five points. At 1–1, the scoreboard turns gold for the decider.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-chemistry", "title": "Charge a Sync Drive together",
     "body": "In Live Doubles, land two consecutive Perfect returns for your team, one per partner. "
             "When both bars light up, your next clean standard shot fires a faster Sync Drive.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-live-doubles", "title": "Team up for Live Doubles",
     "body": "Open Challenge → Live Doubles in the gym. Join Tide or Flare with a friend, then tap Ready. "
             "Watch for Your shot and return the ball for your team. First to five wins.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-tournament", "title": "Enter a live pickleball tournament",
     "body": "Open Challenge → Live Tournament in the gym. Four players compete in two semifinals and a final. "
             "Tap Ready when called, watch the other matches and win the final to earn the Court Crown.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-showdown", "title": "Play a best-of-three Showdown",
     "body": "Open Challenge in the gym, choose Best of 3 and pick another player. Win two games to five "
             "points to lift the trophy. A tied series turns the scoreboard gold for the deciding game.",
     "url": "/office/gym"},
    {"id": "2026-12-19-pickleball-cards", "title": "Make a pickleball Player Card",
     "body": "Tap your level in the gym and open Player Card under Records. Pick a color, an earned nickname "
             "and a trophy. Only the person you invite sees your card if you turn on sharing. Stats are optional.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-victory", "title": "Celebrate your pickleball wins",
     "body": "Win a match in the gym to see your companion’s victory move. Rally from two or more points "
             "behind for a comeback banner. Win a Cup or finish first in the League to lift the trophy.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-trophy-room", "title": "See your pickleball Trophy Room",
     "body": "Tap your level in the gym, then open Trophy Room under Records. Pick a trophy to see how "
             "to earn it or pin a favorite. Daily Boss and Weekly Championship medals follow your account. "
             "Other awards and pins stay in this browser.",
     "url": "/office/gym"},
    {"id": "2026-12-18-garden-office", "title": "Explore the new Office floor",
     "body": "Take a look around the garden office. Open Places and choose Water to find the dispenser "
             "beside the pantry fridge. Try Places → Studio to change the light, decorations and your desk. Open Reception to catch up on news and weekly scores.",
     "url": "/office"},
    {"id": "2026-12-18-pickleball-weekly", "title": "Join the Weekly Championships",
     "body": "Open Daily → Weekly Championships in the gym. Each day’s best Daily Boss score counts. "
             "Earn 20, 60 or 100 points in one week to unlock Dusk, Polar or Sunburst. Standings reset "
             "on Monday and earned courts stay on your account.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-daily-boss", "title": "Face the daily pickleball boss",
     "body": "Open Daily → Daily Boss Challenge in the gym. You get eight shots against the same boss as "
             "everyone else. Aim for the targets and time your returns to earn a medal. Your best score "
             "appears on the daily leaderboard under your companion’s name.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-coop-boss-rush", "title": "Take on three bosses with a partner",
     "body": "Open Challenge → Co-op Boss Rush in the gym. Share three lives across Ember, Pip and Astra. "
             "Beat all three to unlock the Trinity court for both players in their browsers.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-coop-boss", "title": "Take on Ember together",
     "body": "In the gym, open Challenge → Co-op Boss Battle. Take turns with a partner and share three lives. "
             "Perfect returns deal double damage. Watch for faster attacks as Ember loses health.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-coop-target-rush", "title": "Chase targets together in Co-op Target Rush",
     "body": "Open Challenge in the gym and invite a partner to Co-op Target Rush. You have 60 seconds to "
             "hit glowing targets, build a shared multiplier up to ×5 and beat your team’s best score.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-team-sync", "title": "Save the rally with Team Sync",
     "body": "In the gym’s Co-op Rally Challenge, land four Perfect returns in a row together. "
             "Your shared shield automatically saves the next miss and keeps the rally going.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-coop-rally", "title": "Keep the rally going together",
     "body": "In the gym, open Challenge and choose Co-op Rally Challenge. Invite a coworker, share three lives "
             "and try to beat the room record. Reach 20 returns in one rally for a rainbow trail.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-king-of-the-court", "title": "How long can you hold the court?",
     "body": "Open Challenge in the gym and choose King of the Court, or tap Queue while watching. "
             "Tap Ready within 20 seconds when called. First to five stays on to face the next challenger.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-boss-rush", "title": "Three bosses, three lives",
     "body": "In the gym, open Cup, then Bosses and Boss Rush. Score three points each against Ember, Pip "
             "and Astra in one run to unlock the Eclipse court.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-signature-lab", "title": "Master all three signature shots",
     "body": "Open Practice in the gym and pick Signature Lab. Attack with a full star, "
             "then defend Comet, Frost or Orbit. Earn a medal for each shot.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-signature-shots", "title": "Charge a signature shot",
     "body": "In gym singles, Perfect hits and long rallies fill the star. Tap it when ready and aim for Comet. "
             "Choose Dink for a Frost drop or Lob for a curving Orbit.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-doubles-cup", "title": "Win the Doubles Cup together",
     "body": "In the gym, tap the level above Play solo, then Doubles and Doubles Cup. "
             "Every third assist sends a team drive into the open corner. Win three matches in a row to lift the cup.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-league", "title": "Climb the Pickleball League",
     "body": "In the gym, choose Cup, then League. Play each of the eight opponents once per season. "
             "Finish in the top two to move up a division. Take first place to unlock a court theme.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-rally-retry", "title": "Take another swing at match point",
     "body": "After a solo loss in the gym, tap Retry rally. Face the same serve and try a different shot. "
             "See if you can get past the ball you missed or win the point. Your match record stays the same.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-kitchen-battles", "title": "Win a duel at the net",
     "body": "Choose Kitchen Battles under Practice in the gym. Dink to one corner, then the other. "
             "Smash the pop-up into the open corner. First to 3 points wins.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-spin-master", "title": "Can you beat Spin Master?",
     "body": "In the gym, tap the level above Play solo and choose Spin Master. "
             "Switch corners and vary your spin to keep your opponent guessing. "
             "After a loss, Shot Coach can take you to Spin Lab.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-spin-lab", "title": "Learn to return spin in the gym",
     "body": "Open Practice and choose Spin Lab. Try three guided returns and five mixed shots. "
             "Choose the right counter and aim at the marked corner with Good timing or better to earn up to 24 XP.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-spin", "title": "Put some spin on your next shot",
     "body": "In pickleball, tap Spin before you aim. Try Topspin for a fast bounce, Backspin for a soft dink "
             "or Sidespin to curve the ball. Perfect timing gives you the most spin.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-frenzy", "title": "Can you score 3,000 in Rally Frenzy?",
     "body": "Open Practice in the gym and try Rally Frenzy. Hit 12 targets in three waves. "
             "The targets shrink, the timing gets tighter and every fourth shot is worth double.",
     "url": "/office/gym"},
    {"id": "2026-12-18-travel-processing-videos", "cap": "room_admin",
     "title": "Videos for travel processing",
     "body": "One-minute videos, in English and Filipino, on reviewing travel papers, verifying flags, "
             "receiving papers and the pre-audit before FMS. Find them under ? on those pages, or in "
             "Help → Tutorial videos.",
     "url": "/help/videos#travel_review"},
    {"id": "2026-12-18-pickleball-doubles", "title": "Play pickleball with your companion",
     "body": "Open match setup and choose Doubles. Pick a side and take on Ember and Astra. "
             "Your partner covers the other side and can save one miss down the middle each point.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-workshop", "title": "Design your pickleball shots",
     "body": "Tap your level in the gym and open Paddle Workshop. Try the Volt paddle, preview ball trails "
             "and hit effects, and see which challenges unlock your favorites. Past records count too.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-bosses", "title": "Can you beat all three pickleball bosses?",
     "body": "Open Gym Cup and tap Bosses. Watch for Ember’s drive, Pip’s dink and Astra’s lob. "
             "Each boss gets faster at 2 and 4 points. Win to unlock a new court.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-survival", "title": "How long can you last in Survival?",
     "body": "Open Practice in the gym and tap Survival. Start with three lives. Your opponent gets faster "
             "with each return. Land five Perfect shots in a row to earn another life.",
     "url": "/office/gym"},
    {"id": "2026-12-18-target-rush", "title": "How many targets can you hit in 60 seconds?",
     "body": "Open Practice in the gym and tap Target Rush. Chain hits for up to five times the points. "
             "Gold targets pay double. Finish the minute to save your best score.",
     "url": "/office/gym"},
    {"id": "2026-12-18-pickleball-combos", "title": "How long can you keep a Perfect combo?",
     "body": "Land two Perfect returns in a row to start a combo. Watch the badge change as you keep "
             "the streak going. Finish the game and tap your level to see your best.",
     "url": "/office/gym"},
    {"id": "2026-12-17-pickleball-clutch", "title": "Can you come back from 0–4?",
     "body": "Tap Clutch in the gym. Play a deciding point or win up to five straight points "
             "to finish a comeback. Earn a star for each challenge and difficulty.",
     "url": "/office/gym"},
    {"id": "2026-12-17-pickleball-rivals", "title": "Challenge your pickleball rivals",
     "body": "Tap Rivals after a solo match or under your level. See your last five scores and "
             "try a revenge match against the same opponent on the same difficulty.",
     "url": "/office/gym"},
    {"id": "2026-12-17-pickleball-coach", "title": "Check your pickleball timing",
     "body": "Tap Coach after a match or drill. See where you aimed, inspect your last six returns "
             "and try a practice drill picked for you.",
     "url": "/office/gym"},
    {"id": "2026-12-17-pickleball-cup", "title": "Play for the Gym Cup",
     "body": "Tap Cup in the gym. Beat three opponents in a row to win a trophy. "
             "Try all four difficulties and come back between rounds in this browser.",
     "url": "/office/gym"},
    {"id": "2026-12-17-pickleball-daily", "title": "Daily pickleball challenges",
     "body": "Tap Daily on the gym map. Complete any goal to keep your streak or finish all three "
             "for 45 bonus XP. New goals arrive at midnight, office time.",
     "url": "/office/gym"},
    {"id": "2026-12-17-pickleball-progress", "title": "Level up in pickleball",
     "body": "Tap the trophy on the gym map to check your records and change courts. "
             "Beat all six opponents to unlock Gold. Progress stays in this browser.",
     "url": "/office/gym"},
    {"id": "2026-12-17-pickleball-opponents", "title": "Six new pickleball opponents",
     "body": "Tap the level above Play solo in the gym. Try the Banger’s drives, outlast the Wall "
             "or surprise the Dink Master with a lob. Choose any difficulty.",
     "url": "/office/gym"},
    {"id": "2026-12-17-supplies-video", "title": "Video: requesting supplies",
     "body": "A one-minute video, in English and Filipino, on requesting office supplies and following your "
             "requests. Find it under ? on the Supplies page, or in Help → Tutorial videos.",
     "url": "/help/videos#supplies"},
    {"id": "2026-12-17-more-videos", "title": "Videos: Home, Documents, Advisories and meals",
     "body": "Four more one-minute videos, in English and Filipino: finding your way around Home, "
             "Documents, office advisories and requesting meals. Find them under ? on those pages, or in "
             "Help → Tutorial videos.",
     "url": "/help/videos#home_page"},
    {"id": "2026-12-17-manager-videos", "cap": "chief", "title": "Videos for chiefs",
     "body": "One-minute videos, in English and Filipino, on Approvals, the team schedule and ANNEX C, and "
             "wellness team monitoring. Find them under ? on those pages, or in Help → Tutorial videos.",
     "url": "/help/videos#wellness_approvals"},
    {"id": "2026-12-17-room-travel-videos", "title": "Videos: conference room and travel claims",
     "body": "Two more one-minute videos, in English and Filipino: reserving the conference room and filing "
             "a travel claim. Find them under ? on those pages, or in Help → Tutorial videos.",
     "url": "/help/videos#rooms"},
    {"id": "2026-12-17-filipino-tours", "title": "Tours in Filipino, and a word list",
     "body": "Every tour and guide can now be read in Filipino: tap ? and choose Mga tour sa Filipino, or "
             "Filipino on the tour card. The Help Center also explains office words like ANNEX C and CWW.",
     "url": "/help#glossary"},
    {"id": "2026-12-16-tutorial-videos", "title": "Short videos, in English and Filipino",
     "body": "Watch a one-minute video on filing your work arrangement, requesting a wellness break or "
             "using the calendar. Find them under ? on those pages, or in Help → Tutorial videos.",
     "url": "/help/videos"},
    {"id": "2026-12-16-welcome-tour", "title": "A welcome tour, any time",
     "body": "A short tour of Home now greets new accounts. Replay it whenever you like: "
             "tap ? (on a phone, in the ☰ menu) and choose Welcome tour.",
     "url": "/?welcome=1"},
    {"id": "2026-12-16-search-show-me", "title": "Ask search how to do something",
     "body": "Type a question such as “how do I request supplies”. The Help result shows the step "
             "that answers it, and opens the page's tour right there.",
     "url": "/supplies?tour=1&step=2"},
    {"id": "2026-12-16-page-tours", "title": "A tour on every page",
     "body": "Calendar, work arrangement, wellness, rooms, meals, travel, documents, supplies and more "
             "now have a short tour. Tap ? at the top and choose Take a tour of this page.",
     "url": "/calendar?tour=1"},
]

# The most cards one "What's new" shows: after a long absence, only the latest news.
WHATS_NEW_MAX = 4


# Short narrated videos of a page's tour (scripts/tour_videos/README.md), kept in
# the "Office Connect tutorials" folder on Google Drive and played on the Tutorial
# videos page (/help/videos), which the page's "?" menu and the Help Center link to.
# Keyed like TOURS; one Drive link per language.
VIDEOS = {
    "calendar": {"en": "https://drive.google.com/file/d/1gb9gQpCGblHuVobvF5p3fdPpzZWvES_M/view",
                 "fil": "https://drive.google.com/file/d/16YZC0phfujxk0ozI0_d4wyHfG-2Gbovv/view"},
    "work_arrangement_file": {"en": "https://drive.google.com/file/d/1dgTUAUIA_fdso3POybliVDfX8MU5s4E7/view",
                              "fil": "https://drive.google.com/file/d/1AMTaPlarUP8VyOxoLzVGivwqv39WWVaJ/view"},
    "wellness_apply": {"en": "https://drive.google.com/file/d/1XQx7_6kK5KntwPshd7GZYWZMzE3NEkjq/view",
                       "fil": "https://drive.google.com/file/d/1kqeW-Lmvpt_0MF1Nfn1xgrf4ONv_TLOm/view"},
    "rooms": {"en": "https://drive.google.com/file/d/1z3_p8K1Tpvr56LY0fKcAVJCeaIt1dyyg/view",
              "fil": "https://drive.google.com/file/d/14fMstGwLm2xMPrkH6TUg8EDbwdSIb0Pl/view"},
    "travel_mine": {"en": "https://drive.google.com/file/d/1pYo9nZndpKnxpgo_WSUjbV64KccooMEF/view",
                    "fil": "https://drive.google.com/file/d/1rBanYwZvdJkmFe3jGJAM7ovboEnVkbMB/view"},
    # Manager pages: recorded as a section chief (approvals) or the administrator.
    "wellness_approvals": {"en": "https://drive.google.com/file/d/1oJvMJYT9kCDkkKZjNXzWu40FYHhJuGly/view",
                           "fil": "https://drive.google.com/file/d/1VefUY4Q-E-0Fujrn4LBGbpTxOh8O5b2S/view"},
    "work_arrangement_schedule": {"en": "https://drive.google.com/file/d/1y1cQWtvqmlXqfvxtHBjysAvd0AsRoN8d/view",
                                  "fil": "https://drive.google.com/file/d/1wy3FRR9vwobJdZeoO8DztCL8OkJa13CQ/view"},
    "wellness_team": {"en": "https://drive.google.com/file/d/1eZp30pIzCPOoSYVv1tNhcAMct16TNsTs/view",
                      "fil": "https://drive.google.com/file/d/1vwUw_pTG_rF2AlSv1GZNGNTYG3Wa_0k5/view"},
    # Home is recorded as the administrator, so its Team view and charts show.
    "home_page": {"en": "https://drive.google.com/file/d/1GEF6ZkxVLqphtidTue3MqdUMEe4TIW_B/view",
                  "fil": "https://drive.google.com/file/d/1Ptpcnztw6H1e2xgJlxK7mTZuQWsHnitF/view"},
    "documents": {"en": "https://drive.google.com/file/d/199uKiImAVuQDLhYnI5wXpH6zIqh0ORsJ/view",
                  "fil": "https://drive.google.com/file/d/1JpAC4k9oz6pEqf547sUwkuuDOvbnPkE1/view"},
    "advisories": {"en": "https://drive.google.com/file/d/14HR5p2gEWK08YDq_GPbTTbX63QjIXw_u/view",
                   "fil": "https://drive.google.com/file/d/1uGi0X07M6nRh-OWbZRzCcycVEPpOoSfc/view"},
    "rooms_meals_mine": {"en": "https://drive.google.com/file/d/1xqi6YS0D7oEDyAp03WCD2XJvIT8vdHK5/view",
                         "fil": "https://drive.google.com/file/d/1xyty5NXWh60Bv4xVrMbzW4oZjpKxeSmM/view"},
    # Recorded as the administrator with sample requests, so every step shows.
    "supplies": {"en": "https://drive.google.com/file/d/1_SzeNvw_5sZtRUyGycbD4muHowKbGEIw/view",
                 "fil": "https://drive.google.com/file/d/1eFM3_31LEXuzffw5iyPNJj-vnlnEIqeF/view"},
    # Travel processing (Administrative Section), recorded with sample claims at each stage.
    "travel_review": {"en": "https://drive.google.com/file/d/17tMVJ128EcrS8YU0T8DaUdUffq8B0Hhc/view",
                      "fil": "https://drive.google.com/file/d/10e8lCo1Jtg9KpbTVYPS1hm7lw4MWbDv5/view"},
    "travel_verify": {"en": "https://drive.google.com/file/d/1CjgG9PdbLH3krGo-HRtXSchOIbB7ni1F/view",
                      "fil": "https://drive.google.com/file/d/1zUwOZi0JN6xZkQjWjJT0DLOp7tC8vxc6/view"},
    "travel_receive": {"en": "https://drive.google.com/file/d/1KIdqPL-KRe-pTGc-JaAOEDk8TIcfh6oQ/view",
                       "fil": "https://drive.google.com/file/d/1JsxV90OOU0NAegWCofikF9Ejk5eaNrRy/view"},
    "travel_preaudit": {"en": "https://drive.google.com/file/d/1m5HnmQVCRw3jyMzDAripJdnRDbiSjPiJ/view",
                        "fil": "https://drive.google.com/file/d/1ZeWvkivb5-MSN4mURcxSXNG9Vwsfx653/view"},
}
VIDEO_LANGUAGES = {"en": "English", "fil": "Filipino"}


def videos_for(key):
    """[(language label, link)] to a page's tutorial video on the Tutorial videos
    page (/help/videos), where it plays inside Office Connect; [] when it has none."""
    return [(VIDEO_LANGUAGES[lang], f"/help/videos#{key}-{lang}") for lang in VIDEOS.get(key or "", {})]


def video_player(url):
    """The Drive player for a video's link, to embed on /help/videos."""
    return url.replace("/view", "/preview")



# Words used in Office Connect, in plain English and Filipino, at the end of the
# Help Center. Keep each to one short sentence a new staff member understands.
GLOSSARY = [
    {"term": "AWA (work arrangement)",
     "en": "Where you work each half-month: regular on-site, compressed workweek, or a work-from-home day.",
     "fil": "Kung saan ka magtatrabaho bawat kalahating buwan: regular on-site, compressed workweek, o isang work-from-home day."},
    {"term": "Period",
     "en": "Half a month (the 1st to the 15th, or the 16th to the end). Filing closes on the Friday before it starts.",
     "fil": "Kalahating buwan (1 hanggang 15, o 16 hanggang katapusan). Sarado na ang filing sa Biyernes bago ito magsimula."},
    {"term": "REG",
     "en": "Regular schedule: on-site five days a week.",
     "fil": "Regular na schedule: nasa opisina limang araw bawat linggo."},
    {"term": "CWW",
     "en": "Compressed workweek: longer workdays so that one weekday is off.",
     "fil": "Compressed workweek: mas mahabang oras bawat araw para may isang weekday na day off."},
    {"term": "WFH",
     "en": "Work from home on one chosen weekday.",
     "fil": "Magtrabaho sa bahay sa isang napiling weekday."},
    {"term": "ANNEX C",
     "en": "The official list of everyone's work arrangement for a period, printed for signing. Only approved arrangements appear on it.",
     "fil": "Ang opisyal na listahan ng work arrangement ng lahat para sa isang period, na ipini-print para pirmahan. Ang mga approved lang ang lumalabas dito."},
    {"term": "Approver",
     "en": "The person who decides your requests, usually your section chief.",
     "fil": "Ang taong nagdedesisyon sa mga request mo, kadalasan ang section chief mo."},
    {"term": "Wellness break",
     "en": "Up to 2 hours a week for a healthy activity, approved by your approver.",
     "fil": "Hanggang 2 oras bawat linggo para sa isang malusog na gawain, na inaaprubahan ng approver mo."},
    {"term": "Check in (wellness)",
     "en": "After an approved break, recording that you took it. It earns your companion points.",
     "fil": "Pagkatapos ng approved na break, ang pag-record na ginawa mo ito. May points ito para sa companion mo."},
    {"term": "Cash advance",
     "en": "Money given to you before an official trip.",
     "fil": "Perang ibinibigay sa iyo bago ang isang official na biyahe."},
    {"term": "Liquidation",
     "en": "Accounting for a cash advance after the trip, with your receipts and forms.",
     "fil": "Ang pag-account sa cash advance pagkatapos ng biyahe, kasama ang mga resibo at form mo."},
    {"term": "Pre-audit",
     "en": "The Administrative Section's check of a travel claim before the papers go to FMS.",
     "fil": "Ang pagsusuri ng Administrative Section sa isang travel claim bago ipadala ang mga papel sa FMS."},
    {"term": "CSS",
     "en": "Client Satisfaction Survey: the feedback forms people answer after an activity or a visit.",
     "fil": "Client Satisfaction Survey: ang mga feedback form na sinasagutan pagkatapos ng isang activity o pagbisita."},
    {"term": "ARTA walk-in form",
     "en": "The feedback form for clients who visit the office, which stays open all year with one QR code.",
     "fil": "Ang feedback form para sa mga client na bumibisita sa opisina; bukas ito buong taon gamit ang iisang QR code."},
    {"term": "DM (Department Memorandum)",
     "en": "An official order from the Department of Health. Some rules here, like wellness breaks, follow one.",
     "fil": "Isang opisyal na kautusan mula sa Department of Health. May ilang patakaran dito, gaya ng wellness break, na sumusunod dito."},
    {"term": "Standby request (conference room)",
     "en": "A room request for hours someone else already booked. Nothing is held, but the Administrative Section can still give you the room if the hours free up, or in an emergency.",
     "fil": "Request sa conference room para sa oras na naka-book na ng iba. Walang naka-reserve para sa iyo, pero puwede pa ring ibigay ng Administrative Section ang room kung mabakante ang oras, o kung emergency."},
    {"term": "Spot Feedback",
     "en": "What you send with the Send feedback button. The team reads it and replies under My feedback.",
     "fil": "Ang ipinapadala mo gamit ang Send feedback button. Binabasa ito ng team at sinasagot sa My feedback."},
]

# Tours are written in English here; tours_fil.py holds the same steps in Filipino,
# step for step. A person chooses the language with "?" → Filipino / English (the
# `help_lang` cookie); a step without a Filipino text keeps its English one.
LANGUAGES = ("en", "fil")


def _localize(steps, texts):
    """The steps with each title and body replaced by `texts` [(title, body)], when
    it has exactly one text per step; otherwise the steps unchanged."""
    if not texts or len(texts) != len(steps):
        return steps
    return [dict(step, title=title, body=body) for step, (title, body) in zip(steps, texts)]


def tour_for(key, lang="en"):
    """The ordered steps for a page key in `lang`, or [] when the page has no tour."""
    steps = TOURS.get(key or "", [])
    return _localize(steps, tours_fil.TOURS.get(key)) if lang == "fil" else steps


def welcome_steps(lang="en"):
    """The welcome tour's steps (with their `cap`) in `lang`."""
    return _localize(WELCOME, tours_fil.WELCOME) if lang == "fil" else WELCOME


def whats_new_text(entry, lang="en"):
    """(title, body) of a "What's new" entry in `lang`."""
    if lang == "fil" and entry["id"] in tours_fil.WHATS_NEW:
        return tours_fil.WHATS_NEW[entry["id"]]
    return entry["title"], entry["body"]


# Words that say nothing about which step is meant ("how do I …"), so a question
# matches on its content words. Shared with search and the assistant's help answers.
_FILLER = frozenset((
    "a", "an", "the", "is", "are", "am", "do", "does", "did", "to", "of", "for", "in", "on",
    "at", "and", "or", "my", "our", "me", "we", "i", "you", "it", "this", "that", "with",
    "how", "what", "where", "which", "who", "can", "could", "would", "should", "please",
    "show", "see", "get", "find", "give", "tell", "want", "need", "there", "here", "any",
    "some", "when", "why", "where's", "how's", "i'm", "use", "using", "make",
    # Filipino: "paano ko i-file ang AWA?" matches on "i-file" and "awa"
    "paano", "ano", "saan", "sino", "kailan", "bakit", "ang", "ng", "nang", "sa", "si", "ni", "na", "ko",
    "ako", "mo", "ba", "po", "ho", "yung", "iyong", "ito", "dito", "mga", "at", "o", "para", "puwede",
    "pwede", "gusto", "kailangan", "magagawa", "gagawin", "gawin",
))


def content_terms(terms):
    """The words of a search that can pick a step: lowercased, filler dropped.
    Falls back to every word when the search is only filler."""
    words = [t.lower().strip("?.,!:;\"'") for t in terms]
    words = [w for w in words if w]
    kept = [w for w in words if w not in _FILLER]
    return kept or words


def match_step(steps, terms):
    """(index, score) of the step that best answers these content terms: most terms
    in its title and body, title hits counting double, the whole phrase counting
    extra. (None, 0) when no step has any. Ties go to the earlier step."""
    phrase = " ".join(terms)
    best, best_score = None, 0
    for i, s in enumerate(steps):
        title, body = (s.get("title") or "").lower(), (s.get("body") or "").lower()
        score = sum(2 if t in title else 1 if t in body else 0 for t in terms)
        if score and len(terms) > 1:          # the words together, as asked
            score += 3 if phrase in title else 1 if phrase in body else 0
        if score > best_score:
            best, best_score = i, score
    return best, best_score


def best_step(steps, terms):
    """Index of the best-matching step (see match_step), or None."""
    return match_step(steps, terms)[0]


def step_url(replay_url, index):
    """The tour link that opens at one step (tour.js reads `step`, counted from 1).
    The first step needs no `step`: the tour starts there anyway."""
    if not index:
        return replay_url
    return f"{replay_url}&step={index + 1}" if "?" in replay_url else f"{replay_url}?step={index + 1}"
