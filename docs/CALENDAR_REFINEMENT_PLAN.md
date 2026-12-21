# Calendar refinement plan (December 2026)

**Status:** the section colour scheme and phases 1–4 merged as PR #754 (December 10, 2026). Phases 5 and 6 are built on `claude/pensive-johnson-ppp5y6`. Left for the owner: the Monday start for Month, 12-hour or 24-hour times, and a look at the cards on the preview.
**Builds on:** [the calendar UX plan](CALENDAR_UX_PLAN.md) (all phases shipped to 5.0), [Schedule](CALENDAR_SCHEDULE.md) and [guidance](CALENDAR_GUIDANCE.md).

The owner asked on December 10, 2026 for an assessment of the calendar's flow, fill-up and visual design, then a plan. The calendar was read end to end and run on synthetic data at 390 px and 1440 px. Nothing overflowed sideways. The findings below are what the phases answer.

## Findings

**Flow**
1. On a phone the first item starts at 554 px of an 844 px screen. "Save as preferred view" and a two-line "+ Add" take a whole row.
2. Five views with overlapping names: "Week" is a who-is-where grid for your own team (Monday to Friday), "Schedule" is the week by hour. On a phone, Week shows about a day and a half.
3. The item page shows paperwork first: 5,334 px tall on a phone, with when, where, the Join link and the people below eight document cards.
4. The agenda repeats a multi-day item as a full card every day. Two weeks of modest data is 4,688 px.

**Fill-up**
1. "+ Add" opens the full form (2,909 px on a phone, about 20 fields, all open). Quick add sits under "More" and the "+" on each day.
2. Units and people are walls of checkboxes, and the people picked are not summarised.
3. A wrong date said "end_date cannot be before start_date". *(fixed in phase 1)*
4. Time overlaps appear only after saving, on the item page.
5. The sticky Save bar wrapped to two lines above an empty band. *(fixed in phase 1)*

**Visual design**
1. The item sheet opened from the calendar had no stylesheet. *(fixed in phase 1)*
2. Nine calendar pages loaded assets pinned at version 7.87. *(fixed in phase 1)*
3. The item showed "2026-10-20" where the agenda says "Tue, Oct 20". *(fixed in phase 1)* Times are 24-hour in the calendar and "7 AM" in the room picker. *(open)*
4. Toolbar targets are 38 px, against the 44 px rule.
5. The feedback button covers item content on a phone.
6. Month starts on Sunday; Week and Schedule start on Monday.
7. The legend takes about 200 px under every phone view.
8. Month, Week, Timeline and the home week list drew only six of the eleven colours; the rest fell back to grey. *(fixed with the colour scheme)*

## Owner decisions (December 10, 2026)

1. **View names:** List, People (now Week), Timeline, Week (now Schedule), Month. Phase 4.
2. **"+ Add" on a phone** opens Quick add, with the full form one tap away. Phase 5.
3. **Preferred view:** remember the last view automatically and drop the Save button. Phase 3.
4. **Section colours:** a distinct colour for every section and unit, without waiting for each to choose. Built now.

## Section colour scheme

`calendar_tones.py` holds the palette (14 colours; every pair at least 20 apart, CIE76, in light and dark) and `DEFAULT_SCHEME`. The two sections of a division get colours from opposite sides of the wheel.

| Unit | Colour | Word mark |
|---|---|---|
| BLHSD (bureau) | Green | Bright Green highlight |
| Section 1 | Blue | Blue highlight |
| Section 2 | Orange | shading |
| Section 3 | Purple | Violet highlight |
| Section 4 | Yellow | Yellow highlight |
| Section 5 | Cyan | Turquoise highlight |
| Section 6 | Red | Red highlight |
| Section 7 | Magenta | Pink highlight |
| Section 8 | Teal | Teal highlight |
| Section 9 | Maroon | Dark Red highlight |
| Section 10 | Navy | Dark Blue highlight |
| Management Support Unit | Pink | shading |
| Administrative Unit | Olive | Dark Yellow highlight |
| spare | Lime | shading |

Rules:
1. A colour someone already chose always wins; the scheme fills in everyone else. Nothing is written to settings, so removing the scheme changes no data.
2. A unit whose default was chosen by another unit moves to a free colour. No two units share one.
3. A section head may swap to a free colour. An administrator may reassign any colour that was not chosen. A chosen colour is never taken away.
4. The Word import reads a colour as the unit shown for it on `/calendar/colours`, defaults included. Dark Blue, Dark Yellow and Teal highlights now name a unit; before, they were treated as decoration.
5. Divisions and the Directors' offices have no colour (grey). Units are matched by short name (`S7`, `MSU`, `AU`), the last part of the path, or a name beginning "Section N".

## Phases

Each phase is one pull request with tests, checked at 390 px and 1440 px in light and dark.

1. **Fix what is broken.** *(built)* Item sheet styled; refusals in plain words; one asset version on every calendar page; phone Save bar in one row; friendly dates on the item; the feedback button is in the page flow on the calendar (phase 6). Not done: times are still 24-hour beside the room picker's AM/PM, which needs the owner's choice.
2. **Item page: facts first.** *(built)* A summary card on top (friendly date, place, Join, people, Edit); documents under one "Documents (n recommended)" line; the sheet shows the summary and actions only.
3. **Phone toolbar.** *(built, as three rows)* One scrollable view switch beside Add and More; "‹ Today ›" with the range and Filters; search beside Whose. Choosing a view or whose calendar remembers it (decision 3; `calendar_routes.remember_view`), so the "Save as preferred view" button is gone. 44 px targets. The first day starts at about 281 px on a 390 px phone (it was 554).
4. **Clearer views.** *(built, except the Monday start)* Renamed per decision 1 (the `view=` values are unchanged, so `view=week` is People and `view=schedule` is Week); People is a day-by-day list on phones; later days of a multi-day item are slim rows. Month still starts on Sunday: the code keeps it that way on purpose to match the office's Word calendar, so that change waits for the owner's word.
5. **Faster adding.** *(built)* On a phone "+ Add" opens Quick add (decision 2), which has a place field and hands everything to the full form through "More options…". The end time follows the start by an hour until it is set by hand (`static/js/calendar_times.js`). `GET /calendar/overlaps` tells both forms when a person being added is already booked then; it reads through `items_between`, so it names only items the asker may see, and it never blocks saving. The full form shows ticked people as chips and folds "Repeats, or a time note" and "Other sections involved". The form keeps its What, When, Where, Who order, which already leads with the title, date, time and place.
6. **Visual polish.** *(partly built)* The colour and icon key folds to one line (open on wide screens). Not done: lighter cards and one icon set, which are matters of taste to settle with the owner on the preview.

## Verification so far

Synthetic data only. 1,014 calendar, import, birthday, MCP and Telegram calendar tests and 59 calendar, rooms and appearance browser tests passed locally on the phase 1 and colour changes. After phases 2–4 the calendar, home and release-note tests and the calendar browser tests passed locally again, and CI passed in full before the merge. After phases 5 and 6 the calendar, home, rooms and release-note tests and the calendar browser tests passed locally. No real phone, Safari, production data or preview publish was involved.
