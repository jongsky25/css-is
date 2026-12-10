# Home page (Me, Team, Calendar): assessment and phased plan

December 10, 2026. Review branch `claude/inspiring-wright-qnppty`.
Status: Me layout C is released (PR #753). Team layout C is built on `claude/home-team-phase3` (PR #755, section 13), not yet released.

**Method:**
1. `/`, `/?view=me` and `/?view=calendar` were rendered at 390 px (phone) and 1280 px (desktop) with
   Chromium, against an isolated test database (test clock October 20, 2026). It held one synthetic
   10-person section with wellness requests, work-arrangement filings and 7 calendar items, and was
   viewed as a section manager and as a staff member.
2. Section positions, page heights and headings were measured on each view.
3. `app.py` (`choose`), `office_connect.py`, `templates/office_connect.html`, `office_calendar.py` and
   `docs/CALENDAR_UX_PLAN.md` were read so that settled decisions are kept.

No staff were observed. The numbers are structural, not timings.

## 1. Measured baseline

| View | Phone height | Desktop height | Where its own content starts (phone) |
|---|---|---|---|
| Me | 4,145 px (4.9 screens) | 2,589 px | Personal cards at 1,721 px |
| Team | 4,944 px (5.9 screens) | 3,045 px | Team cards at 1,733 px |
| Calendar | 2,451 px | 1,199 px | First day card at about 430 px |

On the phone, the greeting and companion take the first 375 px, and the tab switch sits below the
companion at about 435 px. Only one to-do card is above the fold.

## 2. Findings

### Me
1. Me is almost the Team page. Only the three module cards change (about 640 of 4,145 px). The greeting,
   to-do, "Coming up", companion growth, leaderboard and three doors are identical, so switching tabs
   changes nothing above the fold.
2. The same fact appears two to four times. Wellness hours appear in the to-do, the wellness card, the door
   and the growth card. Work arrangement status appears in the to-do, the card and the door. Today's
   calendar appears in the to-do and "Coming up".
3. "Your to-do" mixes actions with information: "0 in the office today" and "1 thing on the calendar
   today" need no action. "0 in the office today" is shown when nobody has filed for the period, which
   reads as "the office is empty".
4. The Activities card is a large empty state for anyone who has not spoken at an activity.
5. The companion growth card, leaderboard and three doors take 1,666 px, 40% of the phone page. The doors
   repeat the main menu. The leaderboard defaults to the whole bureau and shows six people "#1" with 0 pts.
6. The feedback button covers the second to-do card's link on the phone.

### Team
1. Team information starts two phone screens down (1,733 px), below "Coming up". "Who is in today" is the
   first slide of the work-arrangement deck, in the second card.
2. About 17 slides are hidden in three decks (work arrangement 8, wellness 5, activities 4). The
   work-arrangement card has about 400 px of blank space because the deck takes the height of its
   tallest slide. On desktop, all three cards stretch to the tallest, leaving blank bottoms. The pager
   dots wrap to a second line.
3. The face wall shows companion art, not names: ten similar plants. Who has not filed shows only as text
   on a later slide.
4. What a chief must act on is buried: "7 of 10 filed, due in 10 days" is slide 4 of the
   work-arrangement deck.
5. The scope line ("Showing HPS — 10 people") is small and sits after "Coming up".

### Calendar
Strengths: the calendar-only tab, links that stay on the tab, first item visible on a phone, and the
legend that never relies on colour alone.
1. Bug: within a day, "AM"/"PM" items sort before timed ones. On October 26, "PM Learning Exchange"
   appears above "08:00 HSDD planning workshop". The sort key is `start_time or ""`
   (`office_calendar.items_between`), so an item without a clock time comes first.
2. Five rows of controls (about 300 px) come before the first day on a phone. "Save as preferred view"
   is a full-width button with the same weight as "Add". The keyboard-shortcut legend shows on phones.
3. There are two controls for whose items to show: the Team/Me tabs and the "Whose" menu. Team/Me do not
   apply on the Calendar tab, which opens on "Everything I can see". "Coming up" on Team says
   "Your team".
4. Wellness breaks and work-arrangement days (WFH, CWW day off) are not calendar layers. Layers today are
   entries, activities, rooms, holidays, leave and birthdays. The calendar cannot answer "is she in on
   Thursday?".
5. A holiday-only day is a full card with a lone "+" button. On desktop, the two-column agenda leaves gaps
   beside taller days.
6. The feedback button covers the day "+" buttons.

## 3. Direction

1. **Me = my week.** One status line (wellness hours left, my arrangement now, where I am today), then
   actions only, then my next seven days. Everything else is compact or linked.
2. **Team = today and what needs me.** Who is in, home, off, travelling or on a break today, by name.
   Then what needs the chief (approvals, unfiled arrangements before the deadline). Trend decks become
   one summary line per module with a link.
3. **Calendar = one calendar for both.** The tab switch sets whose items show, and wellness and
   work-arrangement days become layers.
4. Each fact appears once per view.

## 4. Phases (one PR each, with tests and a `changes/` note)

1. **Phase 0: fixes.** Calendar sort (done: all-day items still lead the day, then AM/PM notes join the timeline); keyboard legend
   hidden below 600 px; feedback button clear of to-do links and "+" buttons (done: it sits at the end of the home page); "Nobody has filed yet"
   instead of "0 in the office"; shared ranks for leaderboard ties; holiday-only days as one line.
2. **Phase 1: the top of the page.** Compact hero with the companion beside the greeting and the tabs on
   the same row; to-do holds actions only; information items become one "Today" line. Target: the first
   to-do card starts within 300 px on a phone.
3. **Phase 2: Me.** Status line, my actions, my next seven days; growth and leaderboard fold into one
   compact companion card; the doors go or become a shortcut row (decision 2). Target: phone height at
   most 2,500 px.
4. **Phase 3: Team.** Today strip with names; "Needs you" list for chiefs; decks collapsed to summaries;
   cards no longer stretch. Target: team content starts on the first phone screen after the hero.
5. **Phase 4: Calendar.** Team/Me sets the calendar scope; "Save view" moves into More on phones;
   wellness and work-arrangement layers, with visibility per decision 4.
6. **Phase 5: measure.** Before and after from UX telemetry (to-do taps, scroll depth, dead clicks) and
   these screen measurements.

## 5. Owner's decisions needed

1. Companion growth and leaderboard: keep on the home page as one compact card, or move to Wellness?
2. The three doors: remove (the menu has them) or keep as a one-row shortcut strip?
3. Default tab: Team for everyone (today), or Me for staff and Team for chiefs?
4. Calendar layers: may colleagues see each other's wellness break times, or only "on a break", or only
   the person and their approver?

## 6. Me: every personal feature, and three alternative layouts (December 10, 2026)

The first assessment covered only what Me shows today. Every personal feature in the app:

| Feature | On Me today | In the bell today |
|---|---|---|
| Wellness: hours left, apply, check in, pending, decisions | Yes (to-do, card, door) | Decisions only |
| Work arrangement: in force, file, pending, decisions | Yes (to-do, card, door) | Decisions only |
| Whereabouts (`/work-arrangement/week`) | Only a mismatch with a trip | No |
| My work / documents For me (`work_inbox`) | Up to 3 items | Yes |
| Approvals: wellness, arrangement, document reviews | Yes | Wellness, arrangement, rooms |
| Calendar: my items and bureau-wide | Yes ("Coming up") | No |
| Travel claims: deadlines, papers owed | No | Yes |
| Room reservations and meal requests | No | Room updates only |
| Supply requests | No | No |
| Feedback replies (`/my/feedback`) | No | Yes |
| Logbook scanning reminder | No | Yes |
| Activities spoken at and ratings | Yes (card) | No |
| Birthday cards, companion, leaderboard | Yes | No |

The bell and Me's to-do are two "what needs me" lists built from different sources, so they disagree.

Three layouts were drawn at 390 px with sample data (mockups only, not in the app):
1. **A. Today feed:** one timeline (Now, Later today, This week, Coming up) mixing actions and events.
   About 970 px. Clear for a day; status of requests and longer deadlines get lost.
2. **B. Status tiles:** one tile per module with its state and one button. About 900 px. Scans
   fast, but every module gets equal space whether or not it needs anything.
3. **C. Personal hub (recommended):** a three-number status row (wellness, arrangement, where I'll
   be), "Needs you" built from the same sources as the bell, "My week" (7-day strip and the chosen
   day's items, including my wellness break and room), "My requests" with progress, and shortcuts. The
   companion is a small chip in the header. About 1,230 px, against 4,145 px today.

## 7. Me layout C as built (December 10, 2026)

The owner chose C "with changes". Built on the review branch, not yet released:
1. **Top:** the greeting, then the companion. On Christmas and New Year with artwork on, the
   companion stands inside the greeting banner, which Me draws itself (`pet_in_banner` in
   `app.choose`; the layout skips its copy). Otherwise it keeps its stage in the greeting, as on Team.
   The owner asked for this in place of C's small chip and of a room at the bottom of the page. A
   companion roaming the whole page was considered and not built: it would cover buttons on phones.
2. **Status row:** wellness hours left (and the next break), arrangement and period, where I'll be today
   (`office_connect.me_status`).
3. **Needs you:** the to-do's actionable rows plus the bell's rows, de-duplicated, urgent first
   (`office_connect.needs_you`).
4. **Coming up** (unchanged), activities I spoke at (only when there are some), and shortcuts. The
   shortcuts take the companion's growth and leaderboard links; the leaderboard, growth card and the
   two doors leave Me. Team is unchanged.
5. **Not yet built:** "My week" strip and "My requests" (next Me pull requests).

Measured without a companion: Me 4,145 → 1,915 px at 390 px and 2,589 → 1,289 px at 1280 px.

## 8. Phase 1 on Me (December 10, 2026)

Built on the review branch after Phase 0 (calendar order, feedback button). Me only; Team keeps its
greeting and Christmas room until Phase 3.
1. The companion is drawn at 84 px beside the greeting, with its sound button and no "Change
   companion" link ("Your profile →" leads there). On desktop its stage fills the space between the
   greeting and the tabs, so it can still roam and be dragged; on a phone the tabs move to the next row.
2. On a phone, "Ask the assistant" becomes a ✨ button beside the search box.
3. Christmas and New Year with artwork keep the companion in the banner (section 7).

Measured with a companion (manager account): Me is 1,683 px at 390 px and 1,148 px at 1280 px. The
first "Needs you" row starts at about 460 px on a phone, against about 720 px before; the status row
above it is part of layout C, so the 300 px target (written for Team's to-do) is not met on Me.

## 9. "My week" on Me (December 10, 2026)

On Me, the calendar card becomes "My week" (`office_connect.my_week`): seven day buttons from today,
each with up to three dots for its items, and the chosen day's list below. A day holds my own and
bureau-wide entries and activities (read through `office_calendar.items_between`, scope "blend"), my
room requests, my reported leave and my pending or approved wellness breaks; a holiday names the
day. Birthdays and colleagues away stay below. It is radio buttons and CSS: the page's CSP allows no
inline script, and it works with scripts off. Team keeps "Coming up". Me with a companion is now about
1,300 px at 390 px (1,683 px before this step).

## 10. "My requests" on Me (December 10, 2026)

Below "Needs you", Me lists what I asked for that is still under way (`office_connect.my_requests`):
wellness breaks (pending, or approved and still ahead), pending work arrangements, my upcoming room
requests, supply requests not yet received, and travel filings not yet submitted. Each row shows the
request's steps (for example Filed · Approval · Break) with the current one marked, in text for screen
readers as well. Requests that need me come first, then those waiting on someone, then approved ones;
at most six, with "+n more". Each source is read on its own, so one module failing leaves the others.
"Needs you" no longer repeats the "awaiting approval" lines that this list now shows. On phones the
tabs always sit on their own row, also when no companion is drawn.

## 11. Owner's decisions and Phase 3 brief (December 10, 2026)

Decisions (section 5):
1. Companion growth and leaderboard stay as two shortcut links on Me.
2. The three doors stay as a shortcut row for now.
3. Team stays the default tab for everyone.
4. Calendar layers: not yet decided (needed for Phase 4).

Phase 3 (Team) is on branch `claude/home-team-phase3`, started from PR #753's head. The work is done in
a new session, in two steps:
1. **Assess.** Open Team at 390 and 1280 px as staff and as a chief, with isolated data
   (`docs/CLOUD_WORKSPACE.md`). Recheck the Team findings in section 2 against the current page, list
   every Team feature (as section 6 did for Me), and offer layouts for the owner to choose from.
2. **Build** the chosen layout. Targets from section 4: team content starts on the first phone screen
   after the hero; "Who is in today" by name; one "Needs you" list for chiefs; decks collapsed to one
   summary line per module; cards no longer stretch. Keep "Each fact appears once per view" (section 3).
   Also in scope: "Nobody has filed yet" instead of "0 in the office", and shared ranks for leaderboard
   ties (Phase 0).

## 12. Team: assessment and three layouts (December 10, 2026)

**Method:** `/` was rendered with Chromium at 390 and 1280 px against an isolated test database (test
clock Tuesday, October 20, 2026): one synthetic 10-person section with arrangements in force, 7 of 10
filed for November 1-15 (2 pending), 5 wellness requests (2 pending) and 4 calendar items, viewed as
its section head and as a staff member. The first-visit tour covered part of the screenshots, so
positions were read from the page, not from the pictures. No staff were observed.

### Measured

| Viewer | Phone height | Desktop height | Team cards start (phone) | Me, same account (phone) |
|---|---|---|---|---|
| Section head | 5,107 px (6.1 screens) | 3,082 px | 1,681 px | 1,388 px |
| Staff | 4,934 px (5.8 screens) | 3,096 px | 1,475 px | 1,526 px |

Phone order for the section head: greeting and companion 81-456 px, search, to-do 583 px (5 cards,
563 px), "Coming up" 1,167 px, scope line 1,645 px, three team cards 1,681-3,278 px, growth 3,301 px,
leaderboard 3,809 px, doors 4,357 px.

### Findings (section 2 rechecked)

1. Still true: team content starts two screens down. The chief's own content is 1,597 of 5,107 px (31%).
2. Still true: 14 slides sit in two decks (wellness 5, arrangement 8) plus one for activities. Every
   slide takes the height of the tallest, so the arrangement deck's first slide has 125 px of blank
   space and its trend slides about 230 px. On desktop all three cards stretch to 754 px; the
   activities card holds 203 px of content and the wellness card about 300 px.
3. Still true: faces are companion art without names. Names show only on hover or focus, which a phone
   does not have. "Not in" names three people in small print; who is in is never named.
4. Still true: what the chief must act on is split. "4 requests waiting on you" is in the to-do, "7 of
   10 filed, 10 days left" is a subtitle of the arrangement card, the names still to file are on
   slide 5, and the two doors repeat "2 waiting on your decision".
5. Still true: the scope line is small and sits below "Coming up".
6. New: the page says "5 in the office today" three times (to-do, big number, legend) and the pending
   approvals three times (to-do, two doors).
7. New: half of Team is personal. The to-do rows for my own wellness hours and my own filing, the
   growth card, the leaderboard and the doors (1,632 px) are about me, and Me already has them.
8. New: staff and chief get the same page. Staff cannot act on "who has filed"; the chief has no list
   of who has not.
9. Still open from Phase 0: the leaderboard shows five people as "#1" with 0 pts and opens on the
   whole bureau, not the team.

### Every team feature

| Feature | On Team today | Elsewhere |
|---|---|---|
| Who is in, home or off today | Count and unnamed faces (deck slide 1) | `/work-arrangement/day` |
| Arrangements in force, coverage by weekday | Deck slides 2-4 | `/work-arrangement/schedule` |
| Filing for the next period, who has not filed | Subtitle and slide 5 | Schedule page |
| Wellness this week by person | Unnamed faces with rings | `/wellness/dashboard` |
| Wellness trends (when, what, mood, weeks) | Deck slides 2-5 | Wellness dashboard |
| Approvals: wellness, arrangement, document reviews | One to-do row, two doors | `/approvals`, bell (also rooms) |
| Filing a late break for a staff member | No | `/wellness/late` |
| Team calendar, birthdays, colleagues away | "Coming up" | Calendar tab |
| Activities the team ran or spoke at, ratings | Card | CSS pages |
| Team's rooms, travel, supplies, documents in progress | No | Their own pages |

### Three layouts (mockups at 390 px, sample data, not in the app)

1. **A. Today board:** who is in, home, off, on a break or not filed, by name; then "Coming up"; then
   one line per module. About 760 px. The same for everyone; approvals stay in the bell and on Me.
2. **B. Roster:** one row per person with today's place, this week's break and the next filing.
   About 850 px for 10 people. Answers "what about Ana?" fastest, but grows with the team: a
   division of 40 is four screens.
3. **C. Team hub (recommended):** three counts (in office, home or off, not filed); "Today" by name;
   "Needs you" for approvers only (breaks to decide, arrangements to decide, who has not filed and
   the deadline, each with names); "This week" with one line and one link per module; "Coming up".
   About 1,100 px against 5,107 px. Staff see the same page without "Needs you".

With C, the trend slides move behind the "Trends" and "Schedule" links (the wellness dashboard and
the schedule page), and the personal to-do rows, growth card, leaderboard and doors leave Team because
Me has them.

### Decisions needed before building

1. Layout: A, B, C, or C with changes.
2. May the trend slides leave the home page for the module pages, or stay as one collapsed
   "Trends" section at the bottom of Team?
3. In large scopes (a division, the Director's bureau view), group "Today" by section, or show counts
   with names one tap away?
4. May staff see colleagues' wellness break times on Team ("Sam, break 3 pm"), or only the approver?
   Today the rings show status without a time. This is the same question as section 5, decision 4.

## 13. Team layout C as built (December 10, 2026)

The owner chose C. Built in three steps on `claude/home-team-phase3`, each its own pull request:
1. **Today** (`office_connect.team_today`): three counts, then who is in the office, at home, in the
   field, on leave, off, tagged No AWA or not filed, by name. It reads the one-day roster of
   `/work-arrangement/day`, so it shows nobody that page would not. "Nobody has filed a work
   arrangement for this period yet" replaces "0 in the office". Team takes Me's compact greeting, with
   the scope ("HPS · 10 people") in it. While the Christmas or New Year artwork is on, Team keeps the
   full greeting with the companion's seasonal room, as before (`team_room` in `app.choose`).
2. **Needs you** (`office_connect.team_needs`), approvers only: breaks and arrangements to decide, by
   name, from the same queues as `/approvals`; document reviews and room requests; who has not filed
   for the open period, with the deadline. Everyone gets one line saying how much waits on Me. The
   personal to-do strip, growth card, leaderboard card and three doors left Team; the shortcut row Me
   has stands in for the doors.
3. **This week** (`office_connect.team_week`): one line and one link per module. Staff are linked only
   to pages they can open (`/wellness`, `/work-arrangement/day`); approvers get the dashboard and the
   schedule. The three chart cards are unchanged inside a closed "Trends and charts" section, where a
   short card no longer stretches to the tallest.

Order on the page: greeting, search, Today, Needs you, This week, Coming up, Trends and charts,
shortcuts.

Decisions 2 to 4 of section 12 were not answered, so the cautious choice was built for each:
1. The trend slides stay on the home page, folded away (nothing was removed; staff cannot open the
   module dashboards).
2. Scopes over 15 people show the counts with the names one tap away, not grouped by section.
3. Team shows no wellness break times. The rings in "Trends and charts" show status as before.

Measured with the synthetic 10-person section of section 12:

| Viewer | Phone before | Phone now | Desktop before | Desktop now | Team content starts (phone) |
|---|---|---|---|---|---|
| Section head | 5,107 px | 2,312 px | 3,082 px | 1,679 px | 313 px (was 1,681 px) |
| Staff | 4,934 px | 2,003 px | 3,096 px | 1,432 px | 313 px (was 1,475 px) |

Not done: the leaderboard's shared ranks for ties (Phase 0) already exist on
`/wellness/leaderboard` (`companion_leaderboard.board`), and the home card that showed them is gone.
`companion_leaderboard.home_card` is no longer called by the home page.
