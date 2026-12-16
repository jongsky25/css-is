# Companion growth points — plan

Owner request (December 16, 2026, from spot feedback #238): connect companion growth to other features, starting
with filing the AWA on time, and lower wellness-break points so the ways of earning are comparable.

## Decisions (owner)

1. New rules apply from the first AWA period of 2027: **January 1, 2027** (`growth_points.START`).
2. Points earned before that keep their old values, so no companion shrinks at the change.
3. AWA on time earns 10 per period, counted when filed by the period's Friday deadline; approval is not needed.
4. CSS counts, to motivate collection. Respondents stay anonymous: points go to the staff who run the activity.

## Points from January 1, 2027

| Action | Points | Notes |
|---|---|---|
| AWA filed by its Friday deadline | 10 per period | First filing for the period; a cancelled one does not count |
| Weekly whereabouts report submitted by the Monday of its week | 2 per week | |
| Travel claim submitted by its deadline | 10 each | Only filings with a deadline |
| Companion cared for | 1 per day | One counted care a day |
| Spot Feedback marked Done | 5 each | Not for items marked as duplicates |
| Birthday card sent | 2 each | At most 10 points a month |
| CSS responses collected for an activity | 5 at 10 responses, 5 more at 30 | To the activity's creator and the staff on its calendar item |
| Wellness break | 5 (was 10) | |
| Reflection after a break | 3 (was 5) | |
| Full 2 hours used in a week | 3 (was 5) | |
| Each week of the current unbroken streak | 1 (was 2) | Streak weeks before 2027 keep 2 |

Before 2027 only wellness earned points, at the old rates. A broken streak still drops its streak points, as before.

## Where it is used

`growth_points.py` is the one calculation. `storage.wellness_stats` (profile, home, wellness, office floor stage)
and `companion_leaderboard.py` (all-time and period boards) both read it. The profile's "How your companion
grows" lists every way to earn. Daily care is logged in a new table, `avatar_care_day`.

## Not included

People covered by a "No AWA" interval earn no AWA points (they file nothing). CSS answers are never linked to a
respondent.
