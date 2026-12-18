# Office floor assessment and next improvements

**Recommendation** — Make “Who's here?” trustworthy and “What can I do here?” easy to answer on a phone. Then pilot one shared activity using the furniture already on the floor.

## What shipped

Reviewed December 18, 2026 against main at `bc411251`. The [12.62 deployment](https://github.com/jongsky25/css-is/actions/runs/50262333167) delivered [the floor update](https://github.com/jongsky25/css-is/pull/865). The [12.64 deployment](https://github.com/jongsky25/css-is/actions/runs/50269603140/job/155049906699) verified the live version after [the turtle stride fix](https://github.com/jongsky25/css-is/pull/886). The subsequent [Co-op Rally change](https://github.com/jongsky25/css-is/pull/887) concerns the separate [gym room](OFFICE_GYM_PLAN.md).

| Experience | Keep | Gap |
| --- | --- | --- |
| Finding someone | Nine Places shortcuts, search by name or team, Here now, Me, Follow and live pinch zoom. Looking around preserves a seat. | Search in the full-screen guide covers the Office scene. A colleague in the Café can look like a failed search. |
| A living office | Four fictional interests, desk work, conversations, breaks, lighting and interactive furniture from printer to feeder. | Even offline companions can appear busy. The card labels visual routines, but a passerby can easily miss that distinction. |
| Real coordination | Live presence, fleeting messages, shared furniture claims, authorized meetings and approved breaks. | Online can age out silently. The break invitation can lag behind a changed assignment. |
| Phone use | Reduced motion, automatic fallback, people list and faster pinch handling. | Small targets overlap in crowded scenes. Previous fixes cover specific collisions. Real phone gestures, keyboard behavior and sustained smoothness still need review. |

[Recorded phone tests](OFFICE_FLOOR_ROUTINES.md#pinch-zoom-on-phones) with 25 synthetic companions reduced median layouts per pinch from 53 to 3 and width writes from 48 to 1. These are emulated Chromium measurements. [The Follow test](OFFICE_FLOOR_ROUTINES.md#office-places-and-camera-follow) still triggered the motion fallback in all three throttled runs. Preserve that fallback. No production usage data or physical phone observations informed this assessment.

## Proposed delivery order

### 1. Keep presence accurate on an open floor

**First change.** A Python 3.11 check using the [presence module](../office_floor.py) and a simulated clock reproduced a gap in two cases. A colleague used another page, or closed the last of two Office tabs. After draining the initial events, a watcher saw Online at 299 seconds. At 301 seconds a fresh presence lookup omitted the colleague, but the watcher's queue contained zero updates. The [current test](../tests/test_office_floor.py) checks the lookup. The [stream](../office_floor_routes.py) sends a snapshot on connection and the [client](../static/js/office_floor.js) relies on subsequent events. The user-visible risk is a stale Online count or badge until reconnection.

- Add a failing watcher test first. Expire inactive users once per process on a bounded cadence, with one offline event per expiry. Recheck last activity and open streams before publishing. Keep the existing five-minute window.
- On connection loss show “Reconnecting” and qualify stale status until a fresh snapshot arrives. Refresh the visible card, count, map and People together. Keep automatic reconnection and never replay chat.
- **Accept** when all views agree within 30 seconds of expiry, renewed activity cancels expiry, one remaining tab keeps Here now, and returning from background restores the correct roster without duplicate events. Test a quiet and a busy stream with two browsers.

### 2. Make the three gym actions clear

The [guide](../templates/_office_places.html) centers the camera on Gym. The floor door opens wellness filing. Gym room goes to workouts and pickleball. The [invitation](../templates/office_floor.html) renders on page load, while assignments refresh every 15 seconds. Code inspection found no corresponding invitation update. Confirm with a synthetic break crossing both boundaries.

- Use “View mats”, “Wellness requests” and “Enter gym room” where each action occurs. Keep the room available to everyone. Add an explicit link near the mats without covering a walking target.
- Return the viewer's current invite eligibility with the existing context refresh, using the same rule as initial rendering. Avoid a second timer or matching translated labels.
- **Accept** when a visible page shows and removes the invite on the first successful refresh after each boundary. Pending, cancelled and another person's break produce no invite. Viewing mats sends no move, and entering the gym requires an explicit tap.

### 3. Help people find a colleague and discover activities

- Update the [Office tour](../tours.py) and [Filipino copy](../tours_fil.py). Explain “Here now · Office open”, “Online · recently active in the app” and “Companions can move while people are offline.” Avoid implying attendance, availability or productivity.
- Start with “Search this Office” and offer “Search all places” on no match. Reuse the existing authorized roster and [guide](../static/js/office_camera.js). Show the destination on each result. Open the selected scene in viewing mode, with a way back. Retain the simple list for keyboard users.
- Let Places optionally highlight usable objects in the selected area, with a short label such as “Printer · collect a sample page”. Show “In use” only for actual shared claims. Provide the same choices as text. Keep the default scene uncluttered.
- **Accept** when a tester finds a Café colleague and discovers the printer without help, without moving either companion, losing a seat or sending a reaction. Visitors can view other settings without gaining restricted movement or meeting details.

### 4. Pilot a shared coffee break

Build on the existing Coffee? reaction and pantry seats. Offer a private, opt-in invitation to one eligible Here now colleague in the same Office. Preview the move before each person agrees. Use the existing furniture rules and check both seats again on acceptance. If a seat is taken, either person leaves, or an assignment intervenes, cancel without moving either person. Never auto-file a wellness break.

**Accept** when both browsers agree on the seats after acceptance, decline and timeout leave both companions in place, and a third viewer sees occupied seats without invitation content. Rate-limit requests. Keep invitations in memory, with no history, growth points or external notifications. Defer this pilot until the first three changes pass phone review.

## Review before expanding the floor

Use synthetic accounts on a private preview. Test each change in Chromium and WebKit, then on iPhone Safari and a midrange Android phone. Record device, orientation, motion setting and observed failures.

1. With 25 companions, pinch around a desk, interrupt a glide, tap Fit floor → Me and search above the keyboard in both orientations. Keep the toolbar on one row with 44 px minimum controls.
2. Tap the feeder, watcher and passing companion separately. Watch a grown turtle walk past a desk for two loops. Repeat with reduced motion. Confirm no accidental moves or inaccessible controls.
3. Background one phone, change connectivity, reopen it and compare both rosters. Cross an approved break boundary and repeat while the meeting room is booked.
4. Ask five first-time testers to find someone, distinguish a routine from live presence and open the intended gym action. The proposed target is that at least four finish each task unaided, with zero unintended moves or messages. Compare the same pinch benchmark before and after each change.

Keep chat and movement ephemeral, preserve permission checks and the single-worker requirement, and avoid new continuous animation loops. Revisit additional scenery after the phone checks show where people still get stuck.
