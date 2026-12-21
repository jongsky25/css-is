# Office floor routines

## Garden office

[Day view](evidence/floor/garden-day.webp) · [Evening view](evidence/floor/garden-night.webp) · [Pantry on a phone](evidence/floor/garden-pantry.webp) · [Christmas theme](evidence/floor/garden-seasonal.webp)

The new office uses two 1448 × 1086 paintings with the same floor plan. The glass meeting room opens toward the left desk island. The printer is beside that island. Enter through the central aisle to reach the reading lounge and gym on the left or the tiled pantry on the right. The water dispenser sits between the counter and fridge. The shots above use synthetic companions at scripted stations. Earlier recordings and performance samples below show the previous layout.

### Companion spacing

Across all four floors, standing and walking companions use 80% of the button width with a minimum of 29 CSS pixels. With 25 or more companions on a floor, those figures become 76% and 26 CSS pixels. The artwork scales around the feet, so the walking path and tap area stay in place. Furniture and equipment retain their own poses and sizes.

From four companions on maps up to 40rem wide and nine on wider maps, the map prioritizes your name, people you find or focus on, and greetings. The list still includes everyone. If more than eight companions would start at the desks, the floor distributes free companions among open areas. It preserves your starting spot, manual moves, breaks and scheduled activities. With 25 companions and all rooms available, 11 start around the desks, four in the lounge, four in the pantry, three in the gym and three in the conference room. A booked room is excluded from this distribution.

On narrow maps the signed-in person's label drops the “(you)” suffix to leave room for the name. The button's accessible name and the people list keep that detail. All four floors reserve one row for the toolbar above the painting.

For four or more people, the Office uses preferred starting cells in the aisles beside each zone. These are walking grid columns and rows in `office_terrain.js`. On the other three floors, groups of 25 or more use staggered starting cells. The first 25 positions spread across the available ground. The next 10 fill gaps. Each pair of starts has at least three grid steps of separation on one axis. Once those fill, additional companions use the usual open-ground placement. Placement does not reserve an activity. Changes to furniture or walkable areas should pass `tests/js/office_walk_routes.js` and the Chromium and WebKit four-floor spacing tests.

On floors with 25 or more companions, automatic walks and conversations take account of current positions, reserved destinations and seat positions. Walkers try wide and narrow curves on either side of nearby companions on long, straight stretches. They keep the original route if no curve offers more room without crossing the scenery. The route is chosen at departure, so walkers can still cross in motion or share a narrow doorway. Manual destinations, activity contact points and walking speeds are unchanged.

A companion returning from a break tries an available computer first. When all computers are occupied, the companion can return to its original standing area. These are local visual routines and have no effect on attendance or presence.

### Five visual phases

The screenshots use a scripted group of 18 synthetic companions. Each row shows the running interface at that phase. Later phases build on the earlier controls.

| Phase | What to try | Browser captures |
| --- | --- | --- |
| 1. Depth | Look through the meeting room glass. Walk past the back of a desk and the pantry island. | [Desk detail](evidence/floor/garden-p1-desks.webp) |
| 2. Navigation | Open Places, choose a destination or hide the toolbar. The menu button restores it. | [Places](evidence/floor/garden-p2-guide.webp) |
| 3. Lighting | In Places → Studio, switch between local time and five lighting presets. Toggle rain on the windows. | [Rain](evidence/floor/garden-p3-rain.webp) |
| 4. Companions | Print, get water or finish a set alongside a partner. Brief illustrated reactions follow those actions. | [Shared workout](evidence/floor/garden-p4-cheer.webp) |
| 5. Personalization | Choose Garden, May bloom or Fiesta and a desk accessory. Take a working computer seat to see the accessory. | [Studio](evidence/floor/garden-p5-studio.webp) · [May bloom](evidence/floor/garden-p5-bloomfull.webp) · [Fiesta](evidence/floor/garden-p5-fiestafull.webp) |

Studio stores choices under `office.garden.v1` in this browser. Anyone using the same browser profile sees those choices. If storage is unavailable, the changes last for the open page. Reset restores local time, dry windows, visible hunt markers, Garden and an empty desk. The light setting changes only the Office painting and effects. It leaves the actual clock, bookings and work routines alone. Rain is a visual option independent of weather services.

The foreground slices use the existing paintings. Their stacking order follows the Y coordinate of a walking companion's feet. Decorative layers ignore pointer events. The light layer's reduced-motion and slow-frame rules also govern rain and celebrations. Reactions generate no messages, points or account changes.

### Adding furniture

- Keep the same overhead angle, scale and footprint in both paintings. Match the warm wood, woven panels, green upholstery, rounded edges and contact shadows of nearby furniture.
- Put shared equipment where people use it. Keep desk supplies with the workstations and drinks on the tiled pantry floor. Leave the center aisle clear.
- Paint the stationary object once per scene. Draw only the changing parts, such as paper, a filling glass or a screen, in the interactive layer. Check both views at full size and phone width.

When moving a fixture, check its approach, final pose, tap target, walking obstacles, exit, seasonal lanterns and Places shortcut together. The route test takes its goals from the Python definitions. The minimap uses the active painting. Machine details, TV, workouts and desk screens are separate interactive layers.

## On Leave beach spacing

The beach paints the sand on the layer other floors use for a night tint. Its own Manila lighting shades the painting, so the shared night tint skips this scene.

On landscape screens with up to 500 CSS pixels of map height, **Fit floor** fits the 4:3 sand below the toolbar. **Zoom out** shows the whole bay. Boarding a kayak fits the bay and returning fits the sand again.

The viewer gets a spot first, then the other companions spread out on reachable sand. Automatic walks account for nearby companions, the viewer’s name and the activity buttons. These preferences only affect visual routines. They do not change a manual destination or a shared activity claim.

### Beach activities

On a stroll, companions give nearby open sand along the surf, by the
palms or beside the BBQ a small preference. The same walking mesh, clearance
checks and speed limits apply. Along the surf, layered portraits turn away
to watch the waves. Other artwork uses a profile or a slight lean. Near the
palm shadows, companions can pause for a short rest. A companion on the
western half of the beach can recline on the umbrella mat when its approach
and the mat are clear. A person's tap takes priority over this local visit.

Companions sometimes walk parallel to the water. Two nearby companions
with similar walking speeds can use two of the usual walking slots when
both routes are clear. They walk side by side on open sand or follow one
another along the surf. Each stops for about five to seven seconds to take
in the view. A tap or live claim can redirect either walker independently.
Reduced motion skips these strolls.

Each companion remembers the last three places they left on this page.
When space is tight, a walker can wait up to 30 seconds after arrival
before considering the same spot again. Leaving a seat takes priority.
Automatic visits to chairs, the umbrella mat and conversations also check
the route around nearby companions. A manual destination stays available.

Groups starting beside the grill have two or three participants. They
gather to the right or below the stall, leaving its button and the diner's
position open. Their short conversation stays local to the page.

The kayak still uses the shared walk-up point at (23, 32). The rider walks
to the painted boat at (16, 30), settles for 540 ms and paddles out. Tap
**Cancel launch** during the approach or **Return to shore** after boarding.
The boat returns to its starting position before the companion walks onto
the sand. Replaying an existing kayak claim after a reconnect preserves
the local paddle destination. Reduced motion skips the animated trip.
Quiet mode skips the boarding pause.

## Café and Field spacing

On the Café floor, Follow and Stop control the camera. In the Field, the watering target next to the survey table expands to the right on small maps so the two activities can be tapped separately.

Standing positions use the rectangular space occupied by each companion. The areas marked `keepClear` in `office_terrain.js` reserve space around activities for automatic placement. Walking paths and deliberate taps still use the full reachable terrain.

## Companion routines

Every map companion has a local visual routine, including offline companions.
The office clock windows use the viewer's local time. Coffee, lunch and meeting
windows draw people into the corresponding rooms. Between them, office companions
work at computers, stroll and take breaks. Field companions visit the survey
station, café companions use laptops and booths, and beach companions visit the
lookout and take longer pauses between walks.

With 25 or more companions on the beach, in the Café or in the Field, optional strolls compare up to 12 destinations across the available ground. They avoid routes blocked by scenery or close to a group. A companion leaving a seat can still take a detour. The Office keeps its room-based destination choices because walkers often need to round a desk or pass through a doorway. On crowded sand, one clear grid step is enough for a short walk. The same checks for space near other companions, landmarks and the viewer’s name still apply.

When a busy floor has no free seat for a planned visit, a companion who takes a stroll instead uses a shorter pause. The next activity normally comes due after 10–30 seconds on the beach or 25–45 seconds in the Café and Field. The first round of activities starts at staggered times. The Office schedule and actual seated visits keep their own timing.

Idle companions gather on nearby open tiles for a 24-second conversation.
They aim for three participants, welcome up to five when space permits, and
can chat as a pair. Companions in place can join without walking. Listeners
turn toward the speaker as short ambient phrases pass around the group.
A 35-second cooldown leaves time for other activities. At most four companions
start autonomous walks at once, with fewer in small scenes. The routines,
phrases and gestures stay local to each open page. Reduced motion uses a
static speaker. Real chat, notifications and presence use the live connection.

In the office, companions can use the meeting and desk chairs, read on individual
sofa cushions, browse the shelf, watch the wall TV or sit at the pantry table.
Coffee breaks also occur outside scheduled windows. At lunch an ambient visitor
picks up food at the counter and looks for a free pantry seat. Shelf browsers
look for an open sofa cushion. Tapping the calendar control on the TV opens the
office calendar.

Manual moves take precedence for ten minutes and claimed furniture stays reserved.
Hidden pages and list view pause the routine scheduler. Reduced motion uses
immediate pose changes and a static conversation indicator.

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

### Floor movement and visual feedback

[Watch a walk across the office](evidence/floor/walk.webp) in this cropped
390 × 844 Chromium phone capture with synthetic accounts. A green ring marks
your companion on foot. Tapping open ground sends a ripple from the
destination. Like the ball shadow on the pickleball court, a companion's
shadow shrinks and fades as it leaves the ground. Reduced motion keeps
the marker still and skips the trip.

Walks and kayak trips share one animation callback. Each frame advances
the current trip for each moving companion using the same timestamp.
A new trip replaces only that companion's pending step. The floor knows
which scene is visible, so it can skip measuring each button between
position updates. The map stays 4:3. The motion loop converts percentages
to lengths in container width units. WebKit 26.5 applied percentage division
to the button size when we did the conversion in CSS, displacing the tap
target. Browsers without container units continue to use percentage positions. Both use the same foot coordinates,
depth order and arrival logic.

#### Chromium check against 0bd71487

A local synthetic office had 20 companions and four simultaneous walks.
The test started each walker at y=22% and sent it toward y=76% at x=47%,
49%, 51% or 53%, with the routine timer disabled. On a 390 × 844 viewport
at device scale 2, the test counted animation frames and sampled Chromium
DevTools Performance metrics over 2.5 seconds. Medians of three alternating
runs per build were as follows.

| Metric | Previous floor | Shared motion loop |
| --- | ---: | ---: |
| Layout passes | 723 | 151 |
| Time spent recalculating styles | 941 ms | 255 ms |
| Animation frames | 145 | 152 |

Both builds ran near 60 fps here. These measurements show how much browser
work the update saves in this scene. Physical phone performance will vary.

A second series used the same setup with Chromium CPU throttling set to 4×
before starting the walks. The previous floor produced 43, 36 and 44 frames
in the 2.5-second samples. The updated floor produced 110, 122 and 117.
That works out to roughly 17 versus 47 frames per second at the median.

### Character animation

[Watch two companions greet each other](evidence/floor/companions.webp) in
a cropped 390 × 844 Chromium recording. Two synthetic accounts receive
scripted floor events. The rabbit sits at a computer, the cat waves, then
the rabbit gets up, walks over for a high-five and turns back.

The shared clock eases each trip into and out of cruising speed while
keeping the same route and travel time. When a companion changes direction,
it shifts its weight and switches sides 90 milliseconds into the turn. The seat
layer handles the movement so the tap target stays anchored to the map.
The SVG underneath keeps the companion’s own stride, wings, ears and tail.

After six seconds at rest, a companion can take a short turn that fits
the floor. On the beach, companions watch the waves, lean back or feel the
breeze. In the Office, they stretch, check notes or look around. In the Café,
they sip coffee, read or glance toward the window. In the Field, they inspect
a sprout, mark a survey sheet or cool off with a cloth. Some portraits have
separate heads, eyelids and ears. Others use the same gesture with a small
shift in posture.

The routine clock rotates through companions and gestures, allowing a new
floor gesture at most every nine seconds and at most once every 24 seconds
for the same companion. Office [interests](#companion-interests) have their
own timing. A walk, conversation or message can interrupt a gesture.
Companions skip these turns while using equipment, sitting or carrying
refreshments. The local animations leave activity, presence, tray contents,
walking speeds, spacing and tap targets unchanged.

Reduced motion skips all idle gestures. In quiet mode the Office keeps a
simple stretch with at least 55 seconds between turns for one companion.
Opening the people list or neighborhood map stops the gestures.

A live greeting shows its bubble immediately. Where space permits, the
companions approach side by side and shift their names apart. A wave gets
a sway, a poke gets a startled blink and a high-five brings both companions
up together. A new destination cancels the sender’s pending return. A
companion with a manually selected seat keeps it. Reduced motion skips the
approach and body animations while keeping the message visible.

#### Performance check against Phase 1

Using the same four-walker test above against 60632672, the median frame
count in 2.5 seconds was 147 before and 149 with character animation.
At 4× CPU throttling it was 93 before and 89 with character animation.
These alternating runs measure walking on a shared cloud computer.
They do not establish a frame rate for a particular phone.

### Office lighting

[Watch the office from dawn to dusk](evidence/floor/office-light.webp).
This eight-second Chromium recording advances the local clock from 5 am
to 7 pm in 15-minute steps. Two synthetic companions stay at the computer
and coffee machine so their activity is visible throughout.

On the live floor the light updates once a minute and when you return to
the tab. The local clock selects the evening painting from 6 pm to 5 am.
Light from the windows changes direction as the day passes. The reading
lamp brightens when the sofa is occupied.
The lighting sits behind companions and controls. The computer glow
and coffee steam follow actual equipment use, including local routines.

Reduced motion keeps the clouds, vines, typing indicator and steam still.
The same simplification applies when the browser reports data saver, at
most two logical processors or at most 2 GB of device memory. On other
devices, the existing walk loop checks groups of 18 frame intervals in
the Office. If the mean exceeds 25 ms, optional movement stops for the
rest of the page visit. Intervals above 250 ms reset the sample and
each remaining interval contributes at most 50 ms. The time of day,
equipment indicators and companion controls keep working.

#### Performance check against Phase 2

The four-walker Chromium test above ran at 8 am local time. The comparison
used the JavaScript and CSS from 869e23af with the new layer hidden, then
the updated assets with lighting enabled. Each row shows three alternating
2.5-second runs on a shared cloud machine.

| CPU setting | Previous frame counts | With lighting | Median change |
| --- | --- | --- | --- |
| Normal | 156, 155, 157 | 155, 156, 155 | 156 to 155 |
| 4× throttling | 89, 90, 96 | 87, 85, 84 | 90 to 85 |

The fallback activated in all three throttled runs and stayed off in
all three normal runs. Under throttling, the median fell from about 36
to 34 frames per second. Actual phone speed and battery use remain untested.

### Conversations and passing greetings

[Watch a conversation about pickleball](evidence/floor/conversation.webp)
or [two companions waving in the aisle](evidence/floor/passing.webp).
Both clips use synthetic accounts and a cropped 390 × 844 Chromium view.

When a group gathers, one companion starts a short exchange. The others
face the speaker. The next speaker nods or chuckles before responding.
Each turn lasts about three seconds, with extra time for longer lines.
The routine updates the poses when the speaker changes. Reduced motion
keeps one line visible. A real message or a manual move ends the sender’s
ambient conversation immediately.

In the Office, the routine checks for passing companions every 600 ms
while someone is walking. A walker can greet another approaching walker
or someone standing nearby on open ground. The second wave follows about
half a second later. Names stagger during close horizontal crossings.
Paths and tap targets stay in place. A new trip, arrival or incoming
message clears the gesture for both companions.

Only one pair waves at a time. The floor waits at least 5.5 seconds between
exchanges. Each participant waits 25 to 38 seconds before waving again,
depending on their companion’s interest.
Reduced motion and the automatic performance fallback skip passing waves.
These local routines never send chat messages, pokes or notifications.

### Group meetings

[Watch six companions arrive, present and leave](evidence/floor/meeting.webp)
in a cropped 390 × 844 Chromium recording. The [wide view](evidence/floor/meeting-tv.webp)
shows eight companions, the presentation screen and its calendar button.
Both captures use synthetic accounts and a simulated booking.

The room uses the conference assignments already visible to the viewer.
Scheduled participants and people who join the booking manually use the
same six chair approaches as a tap on the furniture. A participant keeps
their seat through roster updates when possible. An individual chair
claim takes priority, and extra companions stand in open space nearby.
The people list and participant cards retain the full activity label.

Once two people arrive, the highlighted companion takes a six-second
presenting turn. Others face the presenter, nod, take notes or raise
a hand. The TV cycles through three sample charts and still opens the
calendar. A break or the end of the assignment releases the seat and
the companion walks to its next destination. The last departure clears
the screen.

The animation runs locally on the existing routine timer. It uses no
meeting audio, real slides or speaker information. It sends no messages
or seat claims. Reduced motion and the automatic performance fallback
keep a static presentation. Remote participants keep their existing
work settings.

### Coffee and lunch breaks

Watch the [coffee queue and first sips](evidence/floor/coffee.webp) and
[lunch pickup and table conversation](evidence/floor/lunch.webp). These
crops come from a 390 × 844 Chromium viewport with two synthetic accounts
and a simulated clock.

Office companions wait for the machine or lunch counter, then look for
a free pantry chair. When both chairs are busy they use open space.
Nearby companions can exchange a few lines while they eat or drink.
Plants get water. A live furniture claim takes priority. A companion
giving up a chair keeps its cup or meal.

After about 22 seconds of coffee time, companions carry their cups back
to work. The cups stay at the desk for about 35 seconds. Lunch trays
empty after 45 seconds and clear three seconds later. Automatic breaks
end with a trip to a free computer or an open spot in the desk area.
A manually chosen seat stays reserved until the person moves or leaves.

Breaks use the existing 600 ms routine timer and movement limit. They
send no furniture claims or messages. The live coffee queue still uses
the shared 15-second handoff. Reduced motion and the automatic performance
fallback keep the cup and tray visible while skipping the new gestures.

### Desk work

[Watch two companions at work](evidence/floor/desk-work.webp) in a cropped
390 × 844 Chromium recording. Both accounts are synthetic. The monitors
show an illustrated document, spreadsheet and chart. The phone, checkmark
and celebration are also local illustrations. They never read or change
anyone’s real tasks, messages or productivity records.

A companion starts work on arrival at one of the four Office computers.
Each desk starts at a different point in the routine. The companion’s pace
varies the pauses between bursts of typing, scrolling, clicking to switch
windows, thinking, checking a phone and stretching. Companions returning
with coffee take a sip while the cup is still on the desk. Plants keep
their water.

The existing 600 ms routine timer checks only occupied desks for these
changes. The monitor and companion change together. Leaving the station
clears both, including on a manual move, a seat handoff or a meeting.
Reduced motion and the slow-frame fallback keep a static window and
resting hands. The work routine leaves the furniture controls, chair
claims, presence and café laptops unchanged.

#### Desk animation performance

In Chromium at 390 × 844 and 2× pixel density, four synthetic companions
occupied the computers while two others walked. The test counted animation
frame callbacks over three seconds. It alternated the previous floor CSS
and JavaScript at `dd545237` with the new assets, using the new page
template throughout. Each row gives the median of three runs per version.

| Simulated CPU | Previous frames | New frames |
| --- | ---: | ---: |
| Normal | 174 | 178 |
| 4× slowdown | 154 | 152 |

The existing fallback activated with desk work in two of the three throttled runs. Other
tests ran on the same cloud machine. These short samples can catch a
large slowdown. A physical phone check is still needed.

### Companion interests

[Watch all four pastimes](evidence/floor/interests.webp) or see the
[companion card](evidence/floor/interest-card.webp). The recording uses four
synthetic companions placed in the same aisle in a 390 × 844 Chromium
viewport. The idle timer chooses when each one takes a turn.

Tap a companion in the Office or its people list to see its favorite
pastime. The existing numeric ID selects one of four fictional interests
consistently across viewers and reloads. Two companions of the same species
can differ. No profile is stored and the choice uses no personal activity,
messages or performance data.

| Interest | Idle gesture | Favorite break | Finishing desk work |
| --- | --- | --- | --- |
| Bookworm | Turns a page | Browsing the bookshelf | A nod |
| Music lover | Sways with floating notes | Relaxing on a sofa | A short dance |
| Social butterfly | Shows a heart | Visiting the pantry | A heart and a small cheer |
| Pickleball fan | Bounces a ball | Watching TV | Two quick hops |

The interest also changes walking distance, desk rhythm, the distance a
companion looks for a conversation partner and the wait between passing
waves. Conversation starters alternate between favorite topics and
general small talk. Half of spontaneous break choices go straight to the
favorite. The other half draw from all four activities. Scheduled breaks,
meetings and manual choices keep their existing priority.

After three seconds at rest a companion can start a 2.8-second gesture.
The existing routine timer rotates through the roster. Starts are at least
4.8 seconds apart across the Office and 60 seconds apart for one companion.
A walk, greeting or real message interrupts the gesture. Reduced motion
and the automatic slow-frame fallback skip these gestures. The card stays
available. The animations send no messages or notifications.

### Interactive office furniture

[Watch the printer and rolling chair](evidence/floor/printer.webp) or
[watch a water break](evidence/floor/dispenser.webp). Both clips show a
synthetic companion in a 390 × 844 Chromium viewport. Scripted moves take
the companion from a desk to a machine and back.

Tap the printer on the left to collect a sample page. The page appears
on the desk if you return to a computer. Tap the dispenser by the pantry fridge
to fill a glass and take a drink. The Office never reads or prints a
real document. Each machine serves one visitor at a time. A tap reserves
it across viewers for up to 15 seconds, including the walk. Tapping
elsewhere frees it immediately. The old timer cannot release a new seat.

Between scheduled activities, companions sometimes use the nearer machine
and try to return to their previous desk. The desk stays available to
others. If it is taken, the companion looks for another computer or an
open spot. These automatic visits stay local and yield to manual taps.

The existing routine timer checks only active machines. The page or glass
is ready about three seconds after arrival. Automatic visitors leave after
about five seconds at the printer or seven seconds at the dispenser when
the floor has room for another walker. Reduced motion and the slow-frame
fallback keep the objects visible and skip the rolling, feeding and drinking
animations. The eight desk chairs reuse small sections of the floor art.

A Chromium sample used a 390 × 844 viewport at 2× pixel density, centered
on the left desks. Two of six synthetic companions left their computers
for the machines, two kept working and two walked across the room. Each
run counted animation frame callbacks for eight seconds from departure.
Both machines finished serving in all six runs.

| CPU setting | Three frame counts | Median per second | Slow-frame fallback |
| --- | --- | ---: | --- |
| Normal | 474, 480, 477 | 59.6 | 0 of 3 runs |
| 4× slowdown | 432, 423, 433 | 54.0 | 3 of 3 runs |

These short cloud samples measure browser callbacks. Actual display
smoothness and tap response still need a physical phone check.

### Reading in the lounge

[Watch a companion choose a book and read on the sofa](evidence/floor/reading.webp).
This clip follows one synthetic companion in a 390 × 844 Chromium viewport
with scripted moves to the shelf and sofa.

Tap the bookshelf beside the curved sofa, then tap a free sofa cushion.
The companion carries a closed book with a star on the cover. Each interest
has its own cover color. When the companion sits, the book opens and the
pages start turning. The lamp brightens for the first reader and returns
to its usual time-of-day setting when the last reader leaves. A direct
tap on the sofa still starts a reading break.

After at least six seconds at the shelf, an automatic visitor looks for
a free cushion on the next routine tick with room for another walker.
This handoff waits while the people list is open, another scene is in
view or the page is hidden. A new destination interrupts the trip. The
book and lamp reuse the existing prop and lighting layers. Reduced motion
and the slow-frame fallback show the closed and open books without movement
and switch the extra light on and off without fading.

### Pickleball on the Office TV

[Watch two companions catch a rally](evidence/floor/tv-rally.webp). The clip
uses two synthetic companions and scripted moves in a 390 × 844 Chromium
viewport.

Tap the left or right side of the TV to watch from that spot. Automatic
visits use the same two places. The first arrival starts a silent six-second
highlight. The cat and rabbit trade shots and a star marks the winning
point. Companions watching together cheer on the same point, even if they
arrive at different times. A message or gesture takes precedence.

The calendar button beside the screen opens the Office calendar. Meeting
slides replace the rally and the match resumes with a new point if
someone is still watching afterward. The TV returns to its usual picture
when the last viewer leaves. The rally stops in the people list, on the
neighborhood map and in other scenes. Reduced motion and the slow-frame
fallback show a still court and skip the cheers.

The court is a small inline SVG. The ball's animation marks each point
without adding a polling timer. No match data, game progress, messages
or notifications are sent by the animation.

In a 390 × 844 Chromium viewport at 2× pixel density, two companions
watched the TV, two worked at desks and two walked across the floor.
The camera faced the TV. Each run counted animation frame callbacks for
six seconds. No TV animations remained when the two viewers left.

| CPU setting | Three frame counts | Median per second |
| --- | --- | ---: |
| Normal | 361, 359, 360 | 60.0 |
| 4× slowdown | 343, 340, 334 | 56.7 |

The slow-frame fallback stayed off throughout these short cloud samples.
A separate browser test checked the static frame with the fallback enabled.
A physical phone check is still needed.

### Exercise mats

[Watch a jump-rope set and dumbbell curls](evidence/floor/exercise.webp).
The recording shows a cropped, zoomed view of two synthetic companions
in a 390 × 844 Chromium viewport with scripted moves.

Tap the green mat to jump rope or the coral mat to lift weights. Each mat
has room for one companion. The six-second set starts on arrival. A checkmark
appears when the set ends. Walking away frees the mat immediately. Otherwise
the companion steps aside 15 seconds after claiming it. A scheduled break
takes priority over the manual visit and does not start an exercise.

The floor shares the furniture choice with other viewers. The animation
runs locally and does not file a wellness request, save workout history
or change game progress. Tap the gym equipment above the mats for wellness
requests. Reduced motion and the slow-frame fallback show a still pose
followed by the same checkmark.

Only occupied mats need animated equipment. The existing floor routine
checks for completed sets. Each companion leaves the equipment behind
when the set ends or another activity takes over.

For the timing check, the camera faced the mats in a 390 × 844 Chromium
viewport at 2× pixel density. Two companions exercised, two worked at desks
and two walked. Each run counted animation frame callbacks for six seconds.

| CPU setting | Three callback counts | Median per second |
| --- | --- | ---: |
| Normal | 356, 355, 359 | 59.3 |
| 4× slowdown | 318, 343, 324 | 54.0 |

The slow-frame fallback stayed off. A separate test exercised the fallback
and reduced-motion settings. These cloud samples measure callback frequency.
A physical phone check is still needed to assess how smooth the motion looks.

### Wildlife at the center window

[Watch the feeder by day and after dark](evidence/floor/window.webp).
This cropped recording uses a synthetic companion, a scripted walk and
a clock change in a zoomed 390 × 844 Chromium viewport.

Tap the seed tray on the center windowsill. Your companion walks over
and turns to face the window. A bird lands, hops along the tray, pecks
twice and sings before taking off. The notes are visual only. From 6 p.m.
until 5 a.m. on the viewer's clock, fireflies drift past a crescent moon
instead. The window follows changes in the Office lighting during a visit.

One companion can use the window at a time. Choosing another destination
frees the spot. Otherwise the companion steps aside 15 seconds after
claiming it. A visit uses the same shared movement as the other furniture.
It does not reserve the conference room or send a message.

The Office controls sit above the map so the window stays in reach at
different zoom levels. The name below the companion leaves space for the
room booking button. Changing to the people list or leaving the Office
stops the animation. Reduced motion and the slow-frame fallback show
a still bird or fireflies. The window uses inline SVG and CSS with the
existing Office clock.

For the timing check, one companion watched the bird, three sat at desks
and two walked. The camera faced the feeder in a 390 × 844 Chromium viewport
at 2× pixel density. Each run counted animation frame callbacks for six
seconds. No window animations remained after the watcher walked away.

| CPU setting | Three callback counts | Median per second |
| --- | --- | ---: |
| Normal | 358, 359, 359 | 59.8 |
| 4× slowdown | 334, 337, 335 | 55.8 |

The slow-frame fallback switched to the still scene in the first throttled
run. These cloud measurements count callbacks. A physical phone check
is still needed to assess display smoothness.

### Office places and camera follow

[Watch the guide and a walk to the TV](evidence/floor/places.webp).
The recording uses two synthetic companions and scripted movements in
a 390 × 844 Chromium viewport.

Open **Places** in the full-screen Office toolbar. The outline on the
floor plan shows the current view. The green dot marks your companion.
Tap the plan or choose Meeting, Window, TV, Printer, Desks, Water,
Lounge, Gym or Pantry to look closer. The camera moves without sending
a movement request or releasing furniture. A visitor whose companion
is in another setting can browse the same views.

Choose **Follow companion** to bring your companion back into view and
track its walks. Panning, pinching, scrolling with the mouse wheel,
choosing a place, fitting the floor or leaving the viewer ends tracking.
The zoom buttons keep following. Open Places again to stop following
without changing the view. The dot and follow control appear only when
the Office is your home scene.

The guide reuses the existing floor painting. Camera tracking reads the
same foot coordinates as the walking animation and caches map dimensions
when the zoom or viewport changes. The plan updates only while open.
Reduced motion skips the walk and centers the camera on arrival.

In a 390 × 844 Chromium viewport at 2× pixel density, the camera followed
one companion from the west desk toward the TV. Three others worked
at desks and two crossed the floor. Each run counted animation frame
callbacks for six seconds.

| CPU setting | Three callback counts | Median per second |
| --- | --- | ---: |
| Normal | 359, 361, 354 | 59.8 |
| 4× slowdown | 301, 311, 291 | 50.2 |

The slow-frame fallback activated in all three throttled runs. The camera
continued tracking in all six runs. These cloud samples measure callback
frequency. Physical phone smoothness still needs review.

### Finding companions

[Watch a search for Ben and open his card](evidence/floor/people.webp).
The recording uses 25 synthetic companions in a 390 × 844 Chromium viewport.

Open **Places → People** in the full-screen Office. Search by name or
team, with or without accents. The list stays in name order as presence
and room assignments change. Room names refer to the companion's area
in this viewer's simulation. A companion walking to a new room can
already have that room's label. Visitors see only the Office roster.

Tap a result or press Enter on it. The camera stops following and centers
on the companion's current position. A gold ring and name stay visible
for five seconds, even on a crowded floor. Tap the companion to open
their usual card. Looking someone up leaves seats, walks and messages
alone. Closing the guide clears the search, list and observers.

The list references existing SVG artwork only for rows in or near view.
When the floor has detected slow frames or a constrained device, the
list uses initials. Both this mode and reduced motion keep the ring still.

With the same roster and viewport at 2× pixel density, Chromium attached
seven portraits on opening People and one after filtering for “tomas”.
The table gives median milliseconds over seven runs per setting, from
a synthetic click or input event to the second animation frame callback.
Reduced motion was on. The throttled runs forced each rendering mode.

| CPU setting and list | Open People | Filter to one result |
| --- | ---: | ---: |
| Normal, portraits | 53 | 46 |
| 4× slowdown, portraits | 265 | 187 |
| 4× slowdown, initials | 225 | 217 |

Initials avoided rendering extra SVGs and opened sooner in this sample.
Filtering was slower with initials. These cloud measurements include
frame scheduling and can vary with load. They do not measure physical
phone tap latency.

### People search on a phone

[Watch Here now update as a third person arrives](evidence/floor/here-now.webp).
This 390 × 844 Chromium recording uses 25 synthetic companions, scripted
presence changes and a keyboard Enter event. It shows how to find Ben
and open his card.

Choose **Places → People → Here now** to limit the list to Office
companions whose owners have the Office page open. The filter uses the
same presence signal as the existing Here now badge. Someone signed in
elsewhere with only an Online badge is excluded. The list updates as
people come and go. The search text and filter reset when you leave People.

Type a name or team. With one match, **Search** or **Enter** brings that
companion into view. With several matches, the first result receives
keyboard focus so you can choose. With no matches, the field keeps focus.

The guide uses the browser's visual viewport while People is open.
It responds to both changes in height and vertical scrolling when a
keyboard appears. In a short window, the guide hides the extra instructions
and then the Places and People buttons to keep the search field, filter,
close button and results within reach. The list scrolls independently.

These captures show the available screen area with simulated keyboard
dimensions in WebKit. They exclude the keyboard itself.

- [Portrait with 320 × 250 pixels available](evidence/floor/search-portrait.png)
- [Landscape with 844 × 154 pixels available](evidence/floor/search-landscape.png)

### Returning to your companion

[Watch Ana find Ben and return to her desk](evidence/floor/me.webp).
This 390 × 844 Chromium recording uses 25 synthetic companions and scripted
desk assignments.

In the full-screen Office, tap **Me** to center the camera on your
companion. The button shows a target while your companion is in view.
When their feet pass outside the view, it shows an arrow pointing toward
the edge or corner they are beyond. The button stays in the toolbar so it
leaves the floor clear. Visitors whose companions are in a different
scene only see the usual navigation controls.

**Me** keeps a close zoom and switches from a wider overview to Fill
screen. It gives the companion keyboard focus and the same five-second
highlight as a People search. Your companion stays in their seat or
continues the current walk. To keep the camera moving with your companion,
use **Places → Follow companion**. Tapping **Me** preserves that setting.

The indicator uses the existing camera center and map dimensions. A walk
compares the companion's current coordinates with those bounds without
reading layout or starting another animation loop. The button changes
only when the direction changes.

In a 390 × 844 viewport with 25 synthetic companions, a walk from the
west computer to the window computer crossed the right edge of the
view. Observers recorded one change to the toolbar direction in each
of Chromium and WebKit. Tapping **Me** after arrival brought the seated
companion back into view. This check counts indicator changes and does
not measure frame rate on a physical phone.

### Camera movement between views

[Watch the camera move to Ben and back to Ana](evidence/floor/glide.webp).
The recording uses 25 synthetic companions and scripted desk assignments
in a 390 × 844 Chromium viewport. Unrelated walks are paused for the recording.

Select a place, a person or **Me** to see the camera glide to the
destination in up to 320 milliseconds. Starting Follow in the Office uses
the same transition. Reduced motion and the floor's slow-device mode
keep the change instant. A drag, pinch or wheel gesture takes over at
the current view. A new request replaces the previous one.

The camera sets the final size and scroll position once. The browser
animates the live map from its previous screen rectangle. This keeps the
existing walking clock running without resizing the artwork on every
frame. From Fit floor, the map stays centered on each axis until that
axis can scroll. Interrupting this zoom at 20, 60 and 120 milliseconds
shifted the map by less than one CSS pixel in 390 × 844 and 844 × 390
Chromium checks.

Rotating a phone during a glide ends the animation and frames the
selected destination using the new screen dimensions. The original
screen center can differ from that destination near the edge of the
floor. A portrait-to-landscape regression test checks that the TV stays
visible in Chromium and WebKit.

On smaller screens the toolbar uses **Fit** and **Fill**. Both labels
occupy the same width, so switching between them leaves the camera
height unchanged. Screen readers retain the full control names.

### Pinch zoom on phones

[See the desk before a pinch, while holding it and after release](evidence/floor/pinch.webp).
The captured view uses 25 synthetic companions in a 390 × 844 Chromium
viewport. A 2.2× pinch keeps the desk under the fingers. Labels scale with
the map during the gesture and return to their usual text size on release.

During an Office pinch the browser transforms the live map. It resizes
the floor once when a finger lifts or the gesture is cancelled. The
midpoint can move, and each axis stays centered when it fits on screen.
A one-finger drag scrolls directly. The larger + and − signs retain
44 × 44 CSS pixel buttons.

For the timing check, Chromium alternated between the previous camera
(3863170c) and this one three times at 2× pixel density with reduced
motion enabled. Each run used 25 synthetic companions, two touch points
120 CSS pixels apart and 24 moves out to 264 pixels and back. Counts
cover the gesture through the first frame after release.

| Measurement | Previous | Updated |
| --- | ---: | ---: |
| Map width writes per gesture | 48 | 1 |
| Fit button label replacements | 48 | 0 |
| Median browser layout count | 53 | 3 |
| Median time recalculating styles | 2,386 ms | 122 ms |

These are browser measurements under emulation. Physical phone timing
and the feel of gestures with a native keyboard still need review.

## Phases 6 to 10

The walkthrough uses isolated accounts. The sample names and scores in these captures are fictional.

### Garden office phase 6 — Frame rooms and offer actions at each stop

Portrait Fit offers shortcuts when there is space around the map. Places frames a room or a station without a move. The action bar uses the original station buttons and booking control.

[Phone view](evidence/floor/garden-p6-fit.webp)

### Garden office phase 7 — Clear busy labels and fit Studio on small phones

Small maps prioritize your name and the person you find or focus. The status sign is at the meeting room and Studio can hide hunt markers locally without changing collection state.

[Phone view](evidence/floor/garden-p7-small.webp)

### Garden office phase 8 — Respond to rain and occupied stations

Overcast light softens the painted highlights. Birds, butterfly and vines follow daylight, weather and motion preferences. Task lights follow local activity and do not indicate meeting bookings.

[Phone view](evidence/floor/garden-p8-wet.webp)

### Garden office phase 9 — Give companions favorite desks and shared celebrations

The local morning greeting and first desk arrival, interest-specific idle moments, break conversations and celebrations reuse existing movement and privacy rules. Desk preferences only apply to free seats during automatic routines. The room status is offset left so phone taps reach both aisle seats.

[Phone view](evidence/floor/garden-p9-party.webp)

### Garden office phase 10 — Open Office Connect reception from the BLHSD entrance

The entrance mat, Places and portrait Fit open the same board. Announcements follow the existing language and access filters. Opening the board loads the gym’s weekly companion scores. The calendar and booking actions use the existing panels. Studio adds three local desk miniatures. [Full floor](evidence/floor/garden-p10-office.webp)

[Phone view](evidence/floor/garden-p10-board.webp)
