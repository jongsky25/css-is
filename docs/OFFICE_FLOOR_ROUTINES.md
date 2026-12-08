# Office floor routines

Online office companions follow a visual daily schedule using the viewer's local
clock. This is ambient animation, not a claim about a colleague's real activity.
Live presence, work arrangements, chat and manual room moves remain authoritative.
Offline companions do not act; field, leave and café companions stay in their assigned settings.

Each companion keeps a regular desk position. Coffee starts between 09:00 and
09:24; some companions share 18-minute morning meeting windows. Lunch departures
are staggered between 11:40 and 12:20 and last 35–50 minutes. Small cohorts take
8–12-minute social breaks between 13:45 and 14:49, then six-minute afternoon
coffee breaks between 15:00 and 15:44. Between activities they return to their
desk. Schedule selection is stable per companion; walking pace and departure
pauses vary. No simulated arrivals/departures change real online status.

Trips use the existing furniture-aware routes. Destination positions are reserved
before walking; full destinations retry after 15–30 seconds. At most a quarter of
visible online office companions begin autonomous walks concurrently (at least
one). Companions face a nearby colleague on reaching a shared break area, without
sending invented messages. The person card identifies the current visual routine.

Manual room choices take precedence for ten minutes. Hidden pages, the people
list and reduced-motion preference stop autonomous departures. Returning to the
map evaluates the current schedule rather than replaying missed activities.
Routines are local to each open page and make no network writes.

Verification: the Node schedule harness checks 80 complete working days, varied
lunch departures, all break types and a majority of time at desks. Browser tests
cover an automatic lunch trip, return to the same desk, manual override and
unchanged offline presence alongside existing live interactions and crowd views.

Reported WFH places the companion in the Neighborhood Café. Each person opens
their own setting and can use furniture there. The movement endpoint verifies
the current work arrangement. A manual furniture choice overrides the routine
until another move or the last floor connection closes. Coffee ends after 15 seconds.
The selected seasonal appearance controls map decorations.

### Scheduled activities and the wellness gym

The office gym is a separate walkable area with exercise mats. Its entrance
opens wellness filing and the user's existing claims. Only an approved break
within its scheduled interval places a companion there automatically. Café and
field companions take their breaks in their own settings. A pending request
is visible only to its owner. The floor does not collect wellness reflections.

The floor also groups named participants in confirmed calendar activities that
the viewer can open. In-person meeting participants use the conference room
during approved linked slots, while hybrid and online participants working from
home gather in the café. Selecting a participant opens the activity from their
card. An approved booking without a roster offers an explicit join action.
Leaving that meeting ends the manual join. Leave and off-duty scenes skip work
gatherings. A break takes precedence over a join, a join over a schedule, and a
schedule over ambient movement. Presence continues to reflect actual connections.

Open floors check the viewer's current assignments every 15 seconds and when
returning to a visible tab. Times come from the office clock. The map and people
list share the same companions, assignments, and actions.
