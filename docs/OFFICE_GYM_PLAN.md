# Office gym room — plan

From spot feedback #239 ("have a different card games, pickleball game and gym"). Owner decisions, December 16, 2026:

1. A gym room anyone can enter from the Office floor at any time. During an approved wellness break the floor
   invites you in.
2. Two activities: a **tap-along workout** and **pickleball**. No card game.
3. Pickleball is **two players live**; everyone else in the room watches the rally and the score. Alone, you play
   against your own companion.
4. **No growth points** from anything in the gym room; wellness breaks already earn them.

## How it works

- `/office/gym` is its own page with its own live channel (`/office/gym/stream`), so gym events reach only the people
  in the gym and the floor script is unchanged. Like the floor, the room lives in this process's memory. A restart
  empties it (one uvicorn worker, as `realtime.py` requires). Personal progress stays in the browser except for weekly scores and championship rewards.
- `office_gym.py` keeps who is in the room, what each person is doing, open challenges, the one live match and the
  day's longest rally.
- **Pickleball (live):** one person challenges another in the room; the other accepts. Each return is judged on the
  returning player's own device (tap while the ball is in the hit window), which keeps the timing fair on slow
  connections. The server checks the match, turn, shot number, rally and lane before relaying the hit. A miss
  gives the point to the other player; first to 5 wins. Leaving the room forfeits the match.
- **Pickleball (solo):** against your companion, entirely in the browser. Your companion misses more as the rally
  gets faster.
- **Workout** rounds last 30 seconds. Others in the room can see which exercise you chose. Only you
  see your results.
- Shown by companion name and species, like the leaderboard. Motion follows the reduced-motion setting.

## Entry points

- "Gym room" button on the Office floor.
- During an approved wellness break that is in progress: a "You're on your wellness break — go to the gym" invite on
  the floor.

## Illustrated gym and pickleball controls (phases 1 and 2)

The Office equipment panel links to the gym and still offers the wellness request form. The gym uses a
dedicated portrait game view with its own way back to the Office. The room count and Challenge link open
the roster below the scene on phones. Up to two available companions sit on the bleachers and can be
challenged there. The workout stations show one active visitor each and open the corresponding game.

The map and court use separate painted backgrounds under real controls. The two original game character
sheets contain ready and forehand poses. In solo play, the near-side tabby represents the player and the
far side uses their companion. Cats and rabbits have illustrated sports poses. Other species keep their
existing avatar art with a paddle. The locally bundled Fredoka Latin variable font comes from
`@fontsource-variable/fredoka` 5.3.1 under the SIL Open Font License in `static/fonts/fredoka/LICENSE.txt`.

- `static/js/office_court.js` renders the flight and judges input on the receiving device. Left and Right
  aim at corners. Hit or Space returns to the center. A dashed ring marks the target before it lights up.
  An early swing needs recovery. Court sounds start enabled. Vibration is opt-in.
- `static/js/office_gym.js` switches activities, manages the room stream and runs solo matches. A well-timed
  shot speeds up the outgoing ball in solo play. Corners invite faster countershots. Placing a shot farther from the companion increases its
  chance of missing. The best solo rally lasts until the page closes or reloads.
- A live return sends a lane of -1, 0 or 1 relative to the hitter. A missing lane defaults to center.
  `office_gym.py` validates the lane, turn and rally. Each hit and snapshot carries the shot's origin
  and destination. The next hitter faces the opposite direction, so their origin is the previous lane
  with its sign reversed. The court mirrors the pair when the hitter is at the far baseline.
- The live play changes are described below. Gym play still awards no growth points.

### Phone captures

The [gym map](evidence/gym/gym-map.webp) and [solo court](evidence/gym/gym-play.webp) were captured in
Chromium at 390 × 844 CSS pixels with a synthetic rabbit companion.

## Live multiplayer (phase 3)

- A live match now numbers every shot, including each new serve. This prevents a duplicate miss from
  scoring twice when the next point also starts with the same receiver and a rally count of zero.
  Forfeits must identify the current match. Each snapshot carries the elapsed time since launch in
  milliseconds, negative while a serve is pending. Spectators joining late or returning from the map
  catch up to the ball. Receivers keep their full local timing window.
- Each turn has an eight-second server fallback after launch if the receiving browser stops responding.
  An expired turn counts as a miss. The multiplayer follow-up below adds a reconnect window.
  New shots and match completion cancel the previous timer. The callback checks the match and shot.
- The spectator controls show the receiver, longest rally, watching count and cheers. The count uses
  companion identities, so multiple tabs do not count as extra people. A spectator can send one fixed
  heart reaction per three seconds. Reactions cannot affect the score.
- Players and spectators see results, including the reason for an early finish. A rematch uses the
  existing challenge and acceptance flow. Only the two players get the shortcut. A rematch starts
  with a new ID, 0–0 scores and reset match statistics. No match history is stored.
- Browser captures with three synthetic sessions show the [spectator court](evidence/gym/live.webp),
  [player results](evidence/gym/victory.webp) and [rematch invitation](evidence/gym/rematch.webp).

## Workout games (phase 4)

Each station opens its own illustrated scene. Play as the tabby while your companion cheers.
The timing cue, character pose and score follow the same clock in `static/js/office_workouts.js`.

- [Treadmill](evidence/gym/treadmill.webp) gives 40 steps, one every 750 ms. Tap as the blue step
  reaches the gold ring. A second tap on the same step cannot add to the score.
- [Weights](evidence/gym/weights.webp) alternates lifting and lowering at the gold diamond. Time both
  movements to earn one of 15 reps. Timing on the weaker movement determines the rating.
- [Stretch](evidence/gym/stretch.webp) switches sides every five seconds. Hold and release in the
  gold zone. Each pair of holds gets longer, from 1.7 to 2.1 to 2.4 seconds. The two-tap option
  lets players tap once to start and again to release.

Results show successful actions, perfect timing, longest streak and the best score for this exercise
since the page loaded. Players can retry or switch games. Scores stay in browser memory.

## Controls and phone checks (phase 5)

Touch, mouse, Space and Enter control the workouts. A hidden tab or a new challenge pauses the clock.
Resuming a stretch interrupted mid-hold restarts that interval. Reduced motion replaces the moving
timing markers with text and a highlighted target. Workout cues have their own switch. Vibration is shared across activities.
Each scene loads its own background and pose sheet when selected.

The gym tests cover scoring, missed actions, pause, replay, keyboard input and the two-tap option.
The shared phone test checks portrait and landscape controls, artwork decoding and a return to solo
pickleball. It runs in Chromium and in the existing WebKit job. The captures above use synthetic accounts.

## Pickleball follow-up, phases 1 and 2

The gym redesign shipped in [PR #840](https://github.com/jongsky25/css-is/pull/840).
The following changes build on that release.

### Timing and flight

- Primary pointer presses register immediately. The click handler accepts keyboard and assistive
  clicks without replaying a pointer release. Left, Space and Right remain keyboard shortcuts.
- The ring lights up 14% of a flight before contact, bounded to 150–245 ms. Players can tap up to 55 ms
  before that cue or hit up to 180 ms after contact. A perfect return is within 88 ms of contact.
  Earlier presses trigger a swing with at most 155 ms of recovery. Repeated presses during
  recovery cannot extend it. The player can always retry at the start of the perfect window.
- The floor projection, ball, shadow and bounce share the same flight clock. Wide returns take
  slightly longer. Faster shots use a lower arc and bounce later. The short timing prompts
  temporarily replace the rally count to keep the net clear.
- In live play the receiver judges contact locally, as before. The server checks the turn, shot,
  rally and lane and accepts only a boolean speed flag. Omission means ordinary speed. The server
  includes speed in the shot and snapshot, then resets it on each serve. It does not independently
  measure the player's timing. The hitter sees and hears contact locally, once, before the room
  echoes the shot. Spectators and the next player receive the same speed and mirrored aim.

### Sound and vibration

Use the sliders icon on the map for [Sound settings](evidence/gym/sound-settings.webp).
On a fresh visit only pickleball sounds start enabled. Workout cues, music and vibration
are opt-in. The in-game Sound button controls just the current activity. The switches and volume levels
live in `office.gym.audio.v1` in this browser. A saved value for the previous shared effects
switch applies to both pickleball and workouts until the player sets them separately.
If storage is blocked, settings last for this page.

Choose a preset or adjust each slider, then tap **Test mix** to hear a smash, a bounce
and the crowd. Changing levels leaves the four switches alone. Music plays only if enabled.
A custom mix is saved automatically. Selecting a preset restores its three levels.

| Preset | Effects | Crowd | Music |
| --- | ---: | ---: | ---: |
| Immersive (default) | 100% | 100% | 100% |
| Competitive | 100% | 15% | 20% |
| Casual | 65% | 45% | 55% |

Effects controls paddle hits, bounces, footwork and game cues. Crowd controls the stands,
heartbeat and court ambience. The pickleball switch mutes both together. On contact,
the crowd and music briefly dip together, then return to their chosen levels. Smashes
get a deeper, longer dip. Workout tones and vibration are independent of these sliders.

A click, key press or court swipe can unlock Web Audio. Returning to the page
also tries to resume an existing session. **Test mix** waits up to 1.5 seconds
for playback. Closing settings, hiding the page or muting effects cancels the
pending sample. Missed hits do not queue while suspended.

While the page is visible and sound is enabled, the gym checks the audio clock
every 1.2 seconds. If the browser pauses audio or the clock stops advancing,
[Retry sound](evidence/gym/retry-sound.webp) replaces Sound on. A tap or game
gesture can replace a frozen session or one still waiting to resume after
1.5 seconds. In settings, retry also plays the sample when Test mix is enabled.

The browser cannot verify the phone speaker. If **Test mix** stays silent
without a retry prompt, check media volume, Silent Mode and Bluetooth output.
Music plays softly on court and stops during workouts. Playback is muted
while the tab is hidden.

`static/js/office_gym_audio.js` synthesizes the sounds locally. It reuses short audio buffers
and its own noise generator, so enabling sound does not change the opponent's random choices.
Paddle hits have a hollow pop with a short plastic snap. The hit follows the ball
while the gym echo spreads across both speakers and fades over about two seconds.
Dinks have a softer echo and a lob has a rising rush of air. Drives and smashes
add a lower knock. A smash also has stronger reflections. The Effects slider
controls both the hit and its echo. Try it with **Test mix** in Sound settings.
Floor bounces keep their shorter reflections. A Perfect return adds a short snap.
Only the local returning player gets vibration, with stronger pulses for smashes and Perfect hits.

### Impact and match-point lighting

A [Perfect smash at match point](evidence/gym/pickleball-impact.webp) combines the gold
smash burst with white glints for a Perfect hit. They fire at the same paddle contact
as sound and optional vibration. A smash moves the court by up to three pixels for
150 ms. The controls and scoreboard stay still. A local hit gets immediate feedback
and its live echo does not repeat it.

The ball trail grows from 24% to 39% of the court width over the five rally tiers.
Light at the edges matches the ball glow. At match point the surroundings darken
and the edges pulse twice per heartbeat. The visual cue continues with sound muted.
Pausing solo play hides it until play resumes.

The slow part of the winning replay adds a bright outline around the ball and dims
the edges. Players who overcome a deficit of at least two points see the podium dip
and rise into a shower of confetti. None of these effects changes the rally clock
or hit windows. Reduced motion keeps the match-point shading and rally colors static,
suppresses bursts, shake and confetti, and skips the automatic replay.

### Rally sound

The court sends the same `pickleHeat` value to the audio engine and the ball glow.
Both loops follow the court Sound switch independently of music. They change level
and speed in place so that a new shot does not restart the heartbeat.

| Rally | Sound |
| --- | --- |
| 0–4 | Court sounds, with a gasp on a smash and a rising cheer on a save |
| 5–9 · Gold | A low crowd murmur |
| 10–14 · Orange | A double heartbeat at 80 beats per minute |
| 15–19 · Fire | Deeper contact on firm shots, gasps on Perfect returns and a faster pulse |
| 20–29 · Blue | A louder crowd and a pulse at 116 beats per minute |
| 30+ · Electric | The fullest crowd and a pulse at 134 beats per minute |

The loops fade on pause, mute, interruption, leaving the court and the end of a point.
The score cue uses the last rally level for a cheer or groan. A bonus during Survival or
Rally Frenzy can play a chime without ending either loop. Replays and single-shot
practice keep their contact sounds without starting the loops.

### Adaptive rally music

On the Gym map tap the sliders, turn on [Music in Sound settings](evidence/gym/rally-music.webp)
and set **Music level**. Music starts off for new players. The setting and volume stay
independent of pickleball effects and the crowd.

The map melody continues on court at a lower volume. At five shots a kick drum,
backbeat and shaker join in. A second melody answers the first at ten shots.
The mix builds through the Fire, Blue and Electric rally tiers. On match point
both parts start at the ten-shot level before the serve. After each point
the arrangement returns to the original melody.

All three parts share a 120 BPM clock. When you enter the court partway through
the map tune, each new loop starts at the corresponding beat. The audio engine
changes their volumes without restarting the tune or scheduling gameplay events.
Solo pause fades the music out. Leaving the court drops the two additional parts.
Workouts, hiding the tab, turning Music off and setting its level to zero stop
all three parts.

### Crowd reactions

A clutch save gets its own rising cheer even if the crowd just gasped at a smash.
In solo and live games, once both sides have at least two points, a tie brings
two waves of cheering and a one-point lead brings out a stronger response
even after a short rally.

The third straight point for either side gets three claps. This takes priority
over a tie. Spectators follow the same scoring side as the players. Only points
seen in sequence count toward a run. Starting a game or skipping scores breaks
the count. Match wins keep their own celebration.

The Crowd slider controls these reactions independently of paddle sounds.
Pausing, muting or leaving the court cancels scheduled applause.

### Match sounds

A short entrance cue introduces each solo or live match. The live countdown
adds a low double beat under each number. On match point the heartbeat starts
at 70 beats per minute before the serve, even when the rally count is zero.
The crowd plays more quietly and the same heartbeat picks up speed at Orange.
Pausing before the serve also silences the heartbeat.

Arming a signature shot plays a rising cue. Comet descends quickly, Frost rings
high and Orbit rises and falls more slowly. The release follows paddle contact.
The doubles player hears Sync Drive when the local prediction spends the team
charge. A matching server confirmation never repeats it.

A winning smash gives the crowd a 180 ms pause before it cheers. The game clock,
controls and score display continue during this gap. The match celebration starts
when the result appears, including after skipping the winning replay. A comeback
from two or more points down adds a rising phrase. A championship adds a second
melody and a longer ovation. A manual replay plays the shots without repeating
the prize music. Muting sound or leaving the court cancels scheduled cues.

### Court ambience and movement

The moving ball uses the same horizontal position and depth as its shadow,
including the curve from spin. Air noise moves across the stereo field,
gets brighter as the ball approaches and softens after the bounce.
Distant paddle hits and floor contacts lose some high frequencies. The
distance and speed cues also work without stereo panning.

The receiver makes two footfalls on a long reach or a run to or from the
net. The second step adds a short shoe squeak when the player plants a foot.
A late join or a paused replay skips steps the viewer missed. A Perfect
smash gives the local player a second short vibration on supported devices
when vibration is on.

The equipped court supplies one quiet background loop during play. It follows
the court Sound switch, independently of music. It softens on match point
and stops at the end of a point, on pause or mute, when the tab is hidden,
and when leaving the court. Manual replays and individual shots from
Shot Coach keep movement sounds without starting a background loop.

| Court themes | Background |
| --- | --- |
| Classic | Indoor air and a low hum |
| Gold, Trinity | Distant stands |
| Lagoon, Reef | Water washing in and out |
| Orchid, Sunset, Sunburst | Birds over rustling air |
| Midnight, Dusk | Insects at night |
| Blaze, Volcano | Crackles and a low rumble |
| Glacier, Polar | Wind and high ringing tones |
| Eclipse, Cosmos, Aurora, Solstice | Slowly shifting tones |

## Pickleball shots and movement (phase 3)

The three gold buttons still aim a return. A player can leave both shot options off throughout
a game. In [portrait](evidence/gym/pickleball-tactics.webp) the two pairs of selectors sit above
the aim buttons. On [short landscape screens](evidence/gym/pickleball-landscape.webp) they flank the court.

- **Lob** or **Dink** queues one shot. Select the same button again to cancel. Swiping up or down
  at least 30 pixels on the court also queues a lob or dink. The up and down arrow keys work too.
  Press Left, Hit or Right to time and direct the shot as usual.
- **Net** (W) and **Back** (S) choose where to recover after the next contact. The choice stays
  selected until changed or the point ends. Lateral movement is assisted. Players move toward
  center after a hit. Each point starts at the baseline.
- A well-timed ordinary return becomes a **drive**. A **dink** bounces short and draws a player
  forward. A **lob** over a net player forces a retreat. A player scrambling to cover either shot
  can still return it but cannot power a drive.
- The serve and first return must bounce. After that, a player at the net can intercept a
  regular return, drive or smash as a volley. A player covering the baseline can take a high
  lob overhead. The center button changes to **Smash**. Time any aim button during the normal
  hit window to smash, or queue a different shot. An overhead produces a steeper, faster flight,
  a jump, an orange trail and a louder hit with a short swish.

The same choices work in solo and live games. The companion sometimes plays short or high balls,
moves up after a dink and is more likely to miss when caught out of position. The live endpoint
accepts only auto, lob or dink as the requested style and a boolean recovery position. The server
derives the outgoing shot, source and receiving depth from the previous shot and positions. Timing
remains local. The snapshot carries those values for both players and spectators. No match history
or new points are stored.

## Pickleball opponents and practice (phase 4)

Tap the [level on the gym map](evidence/gym/pickleball-levels.webp) to choose a companion.
**Play solo** and the court shortcut use the last level started in this browser. Intermediate
is the default. Each level keeps its own best rally for this visit.

- Beginner serves down the middle, follows a predictable pattern and gives an extra 90 ms
  for late contact. Incoming shots take 24% longer.
- Intermediate aims for open space and mixes drives, lobs and dinks at the usual pace.
- Advanced takes 6% off incoming flight time. It shades toward a corner after two returns
  there and counters a player at the net with lobs or a deep player with dinks.
- Champion takes 13% off incoming flight time, commits further to likely corners and
  moves up more often. Repeating a stance invites a counter. Switch corners to wrong-foot it.

For each return, the companion needs time to react, cover the distance from its recovery
position and prepare for contact. It slows as a rally gets longer. If the ball arrives first,
the player wins the point. The companion remembers patterns for one match.

[Practice](evidence/gym/pickleball-practice.webp) gives eight independent feeds per drill.
Time contact, aim for [alternating corners](evidence/gym/pickleball-target.webp), alternate
lobs and dinks, or smash high balls. Each attempt gets immediate feedback. The summary shows
hits and longest streak, with options to repeat or choose a different drill. Practice uses
the usual controls with slower feeds and a wider timing window. Results stay separate from
matches and the room record. Solo level and practice settings never affect live play.

## Live pickleball follow-up (phase 5)

- The [serve countdown](evidence/gym/live-start.webp) names the server. It follows the launch
  time in the room snapshot, with three beats over 1.8 seconds. With effects on, the beats
  rise in pitch. [Match point](evidence/gym/live-decider.webp) gets a gold label and higher
  tones when either player is one point from winning.
- The hitter sees the ball leave the paddle on contact using the same shot rules as solo.
  When the room confirms that flight, it continues uninterrupted. A different shot from the
  server takes precedence. Scoring still comes from the room. A network failure on a hit or
  miss triggers one retry after 150 ms if the same turn is still active. The match and shot
  numbers prevent duplicate scoring.
- If a player's last stream closes, the room [pauses play](evidence/gym/live-pause.webp)
  for up to six seconds. No hits or misses count during the pause. When both players are
  connected again, the room repeats the interrupted flight after a countdown, keeping the
  score, rally, positions and shot totals. A new shot number invalidates the interrupted turn.
  An expired reconnect window awards the match to the other player. Choosing Leave still
  forfeits immediately. Closing a spectator tab never pauses play.
- The [result screen](evidence/gym/live-finish.webp) compares returns, drives, lobs, dinks and
  smashes for both players. Returns include ordinary hits. Unused shot types stay hidden.
  Spectators see the same comparison. A rematch starts with empty counts. The room keeps no
  match history or personal leaderboard.

## Pickleball tuning and checks (phase 6)

- The [outer ring](evidence/gym/contact-ring.webp) closes on the paddle during the last
  550 ms. Its motion is disabled with reduced motion. The inner ring and buttons still light
  up. A queued aim turns cyan until the shot leaves the paddle.
- Tap the pause icon by the rally or [drill progress](evidence/gym/drill-progress.webp),
  or press P. Solo matches and practice also pause on a hidden tab or incoming challenge.
  Resume keeps the score, queued hits and the time left before the next feed. An incoming
  ball without a queued hit gives at least 550 ms to react on return. Live games continue
  on the room clock.
- Drill markers show hits as lime dots, misses as pink squares and the current ball as a
  white dot with a blue outline. In Perfect timing, a playable shot outside the perfect
  window reports how many milliseconds early or late it was. Solo summaries include the
  player's perfect hits out of all returns.
- Paddle and bounce sounds follow their position across the court on stereo devices. The
  sound works without stereo panning support. Dinks are softer and lower, smashes sharper.
- The Beginner opponent steps forward sooner on a first short return. A local simulation
  used 2,500 seeded points for each of six strategies at each level. With a corner dink
  on every first return, Beginner missed 90.72% before tuning and 18.4% after. The other
  strategies and levels gave the same results as before. These are simulated first-shot
  outcomes, not estimates of player win rates.
- The gym closes a disconnected event stream even if cancellation interrupts a send.
  Active players get an idle keepalive every second. The six-second reconnect window
  begins when the server detects the last stream closing.

## Shot timing and rally glow (phase 7)

Tap an aim button when the [ring turns gold](evidence/gym/goldcue.webp). The press
time determines the grade even if the ball takes a few more frames to arrive.
The gold window lasts from 88 ms before contact to 88 ms after on standard settings.
Beginner adds 45 ms on either side and practice adds 30 ms.

| Feedback | What changes |
| --- | --- |
| Perfect | Gold impact, higher pitch and fastest flight. A balanced automatic return can become a drive. |
| Great | The next 40 ms on either side. The same shot takes 40 ms longer than Perfect at normal pace. |
| Good | An ordinary return takes 85 ms longer than Perfect at normal pace. |
| Early or Late | A playable tap before the ready cue or in the last 30 ms of the late window can leave a high ball. |

The serve and first return still bounce. After that, a weak ordinary return
becomes a [pop-up](evidence/gym/setupsmash.webp). Press any aim button to smash it,
or queue a lob or dink. A solo companion with less than 80 ms to spare on the chase
makes a weak automatic return. Hitting to open space can force this situation.
During live play the server checks that the grade agrees with the original perfect
flag, derives the shot and includes the grade in the snapshot for spectators and reconnects.

The ball keeps its yellow center. Its glow changes after [5](evidence/gym/heat5.webp),
[10](evidence/gym/heat10.webp), [15](evidence/gym/heat15.webp), [20](evidence/gym/heat20.webp)
and [30](evidence/gym/heat30.webp) returns. Reduced motion keeps the glow and hides
the trail. The next point starts with the ordinary ball.

| Perfect window | Smash opportunity | Rally 30 |
| --- | --- | --- |
| ![Ring at contact](evidence/gym/goldcue.webp) | ![Pop-up on court](evidence/gym/setupsmash.webp) | ![Purple lightning](evidence/gym/heat30.webp) |

## Clutch saves and match replays (phase 8)

A smash, a dink when you stayed back, or a lob when you moved forward gives you
one last chance. Tap an aim button during **Save!** to reach for the ball.
The extra 100 ms starts after the ordinary late window, including the Beginner
allowance. A save clears any queued tactic. It floats high and gives the opponent
a chance to smash. The live server checks the incoming shot and position before
accepting a save. It counts as a regular return.

| Clutch save | Winning shot | Finish |
| --- | --- | --- |
| ![Defensive reach](evidence/gym/replay-reach.webp) | ![Slow motion](evidence/gym/replay-winning.webp) | ![Game](evidence/gym/replay-game.webp) |

The winning return plays again after scoring. The last part runs at half speed.
Tap **Skip** or press Escape for the [results](evidence/gym/replay-result.webp).
Choose **Best rally** for the longest completed exchange this tab saw or
**Winning shot** to see the final return again. Both controls also work in
[landscape](evidence/gym/replay-landresult.webp). An unreturned serve has no
winning return to replay. Practice, forfeits and disconnects skip highlights.
Reduced motion leaves replays optional and uses normal speed.

Each tab keeps up to 64 flights per clip in memory. A late join or a longer
rally may show just the final shots. Starting another game or returning to the
map clears the clips. Playback uses the recorded lanes, shot types, positions
and chase times. It never posts a hit or miss. Switching tabs or receiving a
challenge ends playback so the tab can respond immediately.

## Solo opponent styles (phase 9)

On the [gym map](evidence/gym/opponent-counter-map.webp), tap the level or style
above **Play solo**. Use the arrows to browse styles or tap the current name to
open the full list. Pick any of the four difficulties and start a match.
Your companion keeps its usual appearance. A style changes the choices it makes
on court. The default, Balanced, keeps the tactics from version 12.35.

| Style | What to watch for | What to try |
| --- | --- | --- |
| The Banger | Drives from deep in the court | Draw it forward with a dink. |
| The Wall | Recovers quickly and favors safe returns down the middle | Switch corners to make it cover more ground. |
| The Trickster | Switches between short and deep shots, sometimes driving instead | Watch the shot label before choosing your next position. |
| Dink Master | Comes to the net and plays soft shots | Lob over it as it moves in. |
| The Sniper | Aims for the corners, often away from your paddle | Redirect the ball to the opposite corner. |
| Counterpuncher | Anticipates a repeated lane and attacks drives | Repeat a lane, then switch when it leans that way. |
| Spin Master | Mixes spins and covers repeated shots | Change spin, then aim for the opposite corner. |

The selection takes effect when you start a match. The browser remembers the
last style and difficulty. **Play again** keeps them and **Match setup** lets
you switch. Each pairing has its own best rally until the page reloads. Every
style still has to reach the ball, can give up a pop-up and can smash high balls.
Practice drills and live matches keep their own rules.

| Style picker | Small phone |
| --- | --- |
| ![Dink Master on a 390 px screen](evidence/gym/opponent-dinker.webp) | ![Counterpuncher at 320 px](evidence/gym/opponent-styles320.webp) |

[Landscape controls at 740 × 320](evidence/gym/opponent-styles740.webp)

## Pickleball progression (phase 10)

Tap the [trophy on the gym map](evidence/gym/progression-map740.webp) or your
XP on the result sheet to see your records. You start at Rookie. The progress
bar shows how close you are to the next level. Equip an unlocked court to use
it in solo, practice and live play. Court colors only change your own view.
Everyone plays with the same timing windows and movement rules at every rank.

| Activity | Pickleball XP |
| --- | --- |
| Finish a solo or live match with at least one return | 15, plus 15 for winning |
| Finish Live Doubles on points without a receiving turn | 15 once per match, including a series or Round Robin |
| Return the ball in that match | 1 per return, up to 20 |
| Hit with perfect timing in that match | 2 extra per perfect hit, up to 20 |
| Complete an eight-ball drill | 3 per successful ball |

For example, a 5–0 win with five perfect returns earns 45 XP and unlocks
Lagoon. Match records include all qualifying returns for the best rally and
all perfect hits, even beyond the XP caps. Drills with at least one success
count toward drills played and best score out of eight. Watching, replays,
abandoned games, forfeits and disconnections earn no XP.

| Level | Title | Total XP | Court unlocked |
| --- | --- | ---: | --- |
| 1 | Rookie | 0 | Classic |
| 2 | Rising star | 40 | Lagoon |
| 3 | Rally regular | 100 | |
| 4 | Challenger | 180 | Sunset |
| 5 | Contender | 300 | |
| 6 | All-star | 460 | |
| 7 | Ace | 660 | Orchid |
| 8 | Pro | 900 | |
| 9 | Champion | 1,200 | |
| 10 | Legend | 1,560 | Midnight |

Pick a name under **Opponent tour** to open its solo setup. Beat each of
the six styles once on any difficulty to unlock Gold. You can switch difficulty
between matches. Balanced and Spin Master also earn XP and count
toward records.

The browser stores totals, beaten styles, court choice and the most recent live
result ID under `office.gym.progress.v1.<account ID>`. Clearing site data
resets progress. With storage blocked, progress lasts until the page reloads.
There is no device sync, shared ranking or companion growth reward. The room
tracks perfect hits per player during the live match and sends a unique result
ID at the end so a second tab can recognize the same finish.

| Level up | Records and court selection |
| --- | --- |
| ![Results with 45 XP](evidence/gym/progression-result.webp) | ![Level 2 with Lagoon equipped](evidence/gym/progression-records.webp) |
| ![Playing on Lagoon](evidence/gym/progression-lagoon.webp) | ![Example completed tour with Gold equipped](evidence/gym/progression-gold.webp) |

Phone captures use synthetic accounts. The completed tour example starts with
five seeded victories and uses a one-point test match for the sixth.

## Daily pickleball challenges (phase 11)

Tap **Daily** on the gym map or in **Pickleball progress**. The counter shows
how many of today's three goals you have completed. Select a card to open
the matching setup. You can change the difficulty or cancel without changing
your saved selection. Regular games and drills count too.

| Daily goal | How to earn the bonus | XP |
| --- | --- | ---: |
| Practice | Finish the featured eight-ball drill. Accumulate 4 perfect hits, 6 corner targets, 5 lobs and dinks or 6 smashes, depending on the drill. | 10 |
| Match | Play solo or live. The goal rotates between 12 returns, 2 wins, a single rally of 8 returns, 6 perfect shots and 3 completed matches. | 15 |
| Opponent | Win a solo match against today's featured opponent on any difficulty. | 20 |

Each card pays once per day. A win can finish both match and opponent cards.
The result shows the total XP and how much came from the daily bonus. The
usual [progression rules](#pickleball-progression-phase-10) apply, including
at least one return in a completed match. A rally goal uses the longest rally
in one match. Other counts add up across completed games or drills.

Complete any one goal each day to extend your streak. Missing a full day resets
the current streak and preserves your best. The four drills, five match goals
and six styles rotate independently through 60 combinations. Goals refresh at
midnight by the office clock, which defaults to Philippine time. A game
counts on the day its result arrives. Progress is saved per account in this
browser along with your level. No server records or companion points are added.

| [Gym map](evidence/gym/daily-map.webp) | [Landscape map](evidence/gym/daily-landscape.webp) |
| --- | --- |
| ![Daily progress after a drill](evidence/gym/daily-goals.webp) | ![21 drill XP plus 10 daily XP](evidence/gym/daily-reward.webp) |

These Chromium phone captures use a synthetic player and a fixed office date.

## Solo Gym Cup (phase 12)

Tap **Cup** on the [gym map](evidence/gym/cup-map.webp). Choose a difficulty
to see the three opponents, the next round and a tip for that matchup. Each
draw uses three different styles from the six on the opponent tour. Your
companion keeps its appearance. Regular solo settings stay as you left them.

| Difficulty | Trophy |
| --- | --- |
| Beginner | Bronze |
| Intermediate | Silver |
| Advanced | Gold |
| Champion | Diamond |

Each round is first to five. Win the quarterfinal, semifinal and final in
a row to earn a title. Tap **View cup** after a match to see the scores and
continue. A completed loss ends the run. After a win in the final or a loss
in any round, **New draw** sets up a different opening opponent. Stars mark
difficulties you have won. Winning again adds a title to that difficulty.

Each difficulty keeps a separate draw, scores and title count for this account
in this browser. You can switch between cups or reload between rounds. Pausing
keeps a match in memory. Stopping a match before it finishes leaves the same
round available to play again from 0–0. If browser storage is blocked,
reloading resets the cup. Clearing site data removes saved cups.

The existing [XP rules](#pickleball-progression-phase-10), opponent tour and
[daily challenges](#daily-pickleball-challenges-phase-11) apply. Watching a
replay cannot advance a round. The draw ID and round number prevent a late
result from another tab changing an already completed round.

| [Opening draw](evidence/gym/cup-draw.webp) | [Landscape draw](evidence/gym/cup-landscape.webp) |
| --- | --- |
| ![Semifinal after reloading](evidence/gym/cup-semifinal.webp) | ![Bronze Cup champion](evidence/gym/cup-winner.webp) |

Phone captures use Chromium emulation, a synthetic player and a deterministic
draw with three full first-to-five matches.

## Shot coach (phase 13)

Tap **Coach** on the results screen after a solo match, Gym Cup round, drill
or completed live match. Pick a numbered return to see its direction, shot
type, grade and how many milliseconds before or after contact you tapped.
The report keeps the last six returns and counts timing and direction across
the whole game.

The coach uses the same gold window as the court, including the extra time
on Beginner and in practice. Early and late describe which side of that
window a tap fell on. A tap can be early and still earn a Great shot.
Clutch saves have their own count. A return to the wrong corner counts as
a return even when it misses the drill target.

The coach suggests one adjustment and opens practice with a drill selected.
For example, five perfect dinks to the right earn a suggestion to switch
corners. In a timing drill, consistently late contact gets a cue to aim
before the bounce. You can change the drill or close setup to keep reviewing.

In live play only the player sees their own report. The coach counts local
taps after the room confirms them. If the tab has fewer contacts than the
final scorecard, the report shows how many it recorded. Spectators, forfeits
and disconnect finishes have no report. Replays add no contacts. The report
stays in memory in this tab until you leave results or start a new game.

| [Solo results](evidence/gym/coach-result.webp) | [Where you aimed](evidence/gym/coach-solo.webp) |
| --- | --- |
| ![The Coach button beside the match score](evidence/gym/coach-result.webp) | ![Five perfect dinks to the right and a suggestion to switch corners](evidence/gym/coach-solo.webp) |
| [Corner targets](evidence/gym/coach-drill-result.webp) | [Timing breakdown](evidence/gym/coach-drill.webp) |
| ![Seven of eight returns on target](evidence/gym/coach-drill-result.webp) | ![Return three went to the center 150 milliseconds before contact](evidence/gym/coach-drill.webp) |

Captures use a synthetic player and Chromium phone emulation at 390 × 844.
The [landscape example](evidence/gym/coach-landscape.webp) uses a simulated
timing drill with six perfect taps and two late ones at 915 × 412.

## Solo rivalries (phase 14)

Tap **Rivals** after a solo match or Gym Cup round to see the series against
that opponent. From the gym map, tap your level and choose **Rivals**. Use
the difficulty picker and eight opponent cards to find a matchup. The card
shows your wins on the left, the opponent’s wins on the right, the current
streak and up to five recent scores. Each score lists your points first.

After a loss, tap **Revenge match** on solo results for an immediate rematch.
You can also choose **Set up revenge match** from Rivals later. Match setup
opens with that opponent and difficulty selected. Winning your next meeting
earns a **Revenge win!** A win on another difficulty leaves that challenge
open. A Cup round can settle a rivalry too. The Cup result keeps its round
title and **View cup** action. Rematches from Rivals are regular solo matches.

All completed solo matches count, including shutouts. As before, earning XP
and adding a match to the progression totals requires at least one return.
Replays, stopped games, drills and live games leave these series alone.
There are no extra XP or stat bonuses for revenge wins.

Records start with the first game played after the feature arrives. Earlier
opponent tour badges do not contain scores. Progress stays in this browser
per account. If storage is blocked, a reload clears the records.

| [Tied series](evidence/gym/rivals-series.webp) | [Revenge win](evidence/gym/rivals-revenge.webp) |
| --- | --- |
| ![The Wall leads the latest streak after two close losses](evidence/gym/rivals-series.webp) | ![A 5–0 rematch win levels the series](evidence/gym/rivals-revenge.webp) |

[See the rematch history](evidence/gym/rivals-record.webp) or
[the landscape layout](evidence/gym/rivals-landscape.webp). Chromium phone
emulation used synthetic players. The Banger captures follow a full 0–5 loss,
reload and 5–0 win. The Wall example uses six simulated match results.

## Clutch mode (phase 15)

Tap **Clutch** on the gym map and pick a difficulty. Each challenge starts
one point away from defeat. The menu shows your score first. The scoreboard
on court keeps your score beside **You**.

| Challenge | Start | Opponent style | Goal |
| --- | --- | --- | --- |
| Decider | 4–4 | Balanced | Win the deciding point |
| Fight back | 3–4 | The Banger | Win twice in a row |
| Full comeback | 0–4 | Counterpuncher | Win five straight |

The marks under the score fill as you save match points. At 4–4 the board
turns gold and a higher note plays if sound is on. A win earns a winged star.
Reduced motion keeps the medal, skips the confetti and leaves replays optional.
Replay the winning shot, review your timing with **Coach** or move on to the
next challenge at the same difficulty. After a loss you can retry immediately.

Each of the four difficulties has three stars. Repeat wins keep the same
star. The browser saves these 12 stars per account. When storage is blocked,
stars last until you reload. Stopping a challenge leaves earned stars intact.

Starting scores do not count as missed shots. Clutch games leave the usual
solo settings, session best, XP, daily goals, opponent tour, rivalries and
Cup progress unchanged.

| [Four points left](evidence/gym/clutch-chase.webp) | [Deciding point](evidence/gym/clutch-decider.webp) |
| --- | --- |
| ![One match point saved, four to go](evidence/gym/clutch-chase.webp) | ![Gold scoreboard at 4–4](evidence/gym/clutch-decider.webp) |
| [Winning celebration](evidence/gym/clutch-medal.webp) | [Challenge menu](evidence/gym/clutch-stars.webp) |
| ![A full comeback earns a star](evidence/gym/clutch-medal.webp) | ![All three Beginner challenges won](evidence/gym/clutch-stars.webp) |

Captures use a synthetic player and deterministic Beginner play in Chromium
phone emulation. The [landscape menu](evidence/gym/clutch-landscape.webp)
shows the controls at 568 × 320.

## Perfect shot combos (phase 16)

Time two returns in a row perfectly to start a combo. Your next Perfect
return adds one, even across a point you win. A miss or lower timing grade
ends the run. Opponent shots do not count. In practice, timing and target
accuracy are scored separately.

| Consecutive Perfect returns | Badge and paddle flash | Chime |
| --- | --- | --- |
| 2 | Cyan | One note |
| 3–4 | Gold | Two notes |
| 5–7 | Coral | Three notes |
| 8 and up | Violet | Four notes |

The count keeps climbing past eight. Sound follows the gym mute switch.
Reduced motion keeps the badge still. Combos leave scoring, XP, shot speed
and the ball's rally glow unchanged.

A solo pause preserves your run. Live play counts only returns confirmed
by the room for this player in this tab. A connection pause breaks the run
but keeps the best combo so far. Spectating and replays cannot earn combos.

Finish a drill or play a game to the winning score to save a personal best.
Leaving early or ending a live game by forfeit skips the save. Tap your
level and open **Records** to see your best in Solo & Cup, Live, Practice
and Clutch. Each Cup round counts as one solo match. Records stay with
your account in this browser. When storage is blocked, new records last
until you reload.

| [Two Perfect returns](evidence/gym/combos-two.webp) | [Eight in a row](evidence/gym/combos-eight.webp) |
| --- | --- |
| ![Cyan badge and paddle flash](evidence/gym/combos-two.webp) | ![Violet badge with all four bars lit](evidence/gym/combos-eight.webp) |
| [Drill results](evidence/gym/combos-result.webp) | [Personal bests](evidence/gym/combos-records.webp) |
| ![Clean sweep and new combo record](evidence/gym/combos-result.webp) | ![Practice record under the level meter](evidence/gym/combos-records.webp) |

These Chromium phone captures use synthetic accounts. The
[landscape drill](evidence/gym/combos-landscape.webp) shows the controls
at 568 × 320. The [live rally](evidence/gym/combos-live.webp) uses a
one-point game with two players and a spectator.
The [Cup result](evidence/gym/combos-cup.webp) shows a tied personal best
after two shortened rounds on a 568 × 320 screen.

## Target Rush (phase 17)

Open **Practice** and tap **Target Rush · 60s**. A target slides to a new
lane on each feed and stays there for the return. Aim **Left**, **Hit**
(center) or **Right** when the ring lights up. The points beside the target
show what that shot is worth. With reduced motion, the target changes
lanes instantly.

Each hit raises the multiplier for the next ball. A miss or a return to
another lane resets it. Every fifth ball has a gold star and pays double,
even if the last shot missed.

| Consecutive targets hit | 1 | 2 | 3 | 4 | 5 or more |
| --- | --- | --- | --- | --- | --- |
| Regular target | 100 | 200 | 300 | 400 | 500 |
| Gold target | 200 | 400 | 600 | 800 | 1,000 |

The pace picks up for the last 20 seconds. The clock turns red at 10
seconds and plays a countdown for the final three if sound is enabled.
The game scores a return at paddle contact, so a shot in flight at zero
still counts. Pausing or leaving the tab freezes the clock. Resume to
finish the minute. Stopping early discards the attempt.

**Play again** starts a fresh minute. **Practice** returns to the drill
picker, where the Target Rush button shows your high score. Scores stay
with the account in this browser. When storage is blocked, new scores last
until reload. Shot Coach and Practice Perfect combos track timing as usual.
A perfectly timed return to the wrong lane can extend a Perfect combo but
resets the target multiplier. Rush scores are separate from XP, daily goals
and eight-ball drill records.

| [Practice menu](evidence/gym/rush-practice.webp) | [First target](evidence/gym/rush-serve.webp) |
| --- | --- |
| ![Target Rush with a saved score above the drills](evidence/gym/rush-practice.webp) | ![Aim right for 100 points](evidence/gym/rush-serve.webp) |
| [Gold target](evidence/gym/rush-gold.webp) | [Last ten seconds](evidence/gym/rush-countdown.webp) |
| ![The fifth target pays 1,000 points at ×5](evidence/gym/rush-gold.webp) | ![The red clock, target multiplier and Perfect combo](evidence/gym/rush-countdown.webp) |

The [landscape court](evidence/gym/rush-landscape.webp) shows the controls at
568 × 320. All captures use synthetic accounts in Chromium phone emulation.
The menu uses a seeded five-digit record to check spacing. In a separate
[full-minute run](evidence/gym/rush-score.webp), automated input hit all
25 targets for 14,000 points including five gold bonuses.

## Survival (phase 18)

Open **Practice** and tap **Survival**. You start with three lives. The
companion always returns the ball, so keep the rally going for as long
as you can. Aim with Left, Hit or Right. Lobs, dinks and changes of court
position work during the rally.

- Each return adds one to your score and speeds up the next incoming ball.
  The opening flight takes 1.65 seconds. At ten returns the pace is 1.45×.
  It tops out at 2.50×, giving you at least 660 ms of incoming flight time.
- Each Perfect shot fills one segment beside the pause button. Every five
  consecutive Perfect shots earn one heart, up to four. The Perfect combo
  can keep growing while all four hearts are full.
- A lower timing grade still counts as a return but breaks the combo.
  A miss costs one heart and restarts the rally. Your score and the
  companion's pace carry over. The scoreboard turns red on your last life.

After the last miss, check the number of returns, lives used and lives
earned. **Coach** shows your timing and shot history. **Play again**
starts a fresh run. **Practice** shows your most returns in a completed
run alongside your separate Target Rush score. Stopping early leaves
records unchanged.

Records stay with your account in this browser. If storage is blocked,
new records last until reload. The best Perfect combo counts toward
Practice. Survival leaves XP, daily goals, match and drill totals unchanged.

| [Practice](evidence/gym/survival-practice.webp) | [One away from a heart](evidence/gym/survival-charge.webp) |
| --- | --- |
| ![The two quick games and four drills](evidence/gym/survival-practice.webp) | ![Four of five segments filled](evidence/gym/survival-charge.webp) |
| [Extra life](evidence/gym/survival-heart.webp) | [Final heart](evidence/gym/survival-last.webp) |
| ![A fifth Perfect hit earns a fourth heart](evidence/gym/survival-heart.webp) | ![One life left at 1.45× speed](evidence/gym/survival-last.webp) |

Chromium phone emulation used synthetic accounts and seeded menu scores.
See the [landscape court](evidence/gym/survival-landscape.webp) at 568 × 320.
In a separate real-time automated run, the player reached a
[17-shot combo](evidence/gym/survival-rally.webp) and finished with
[28 returns and three extra lives](evidence/gym/survival-result.webp).

## Boss Battles (phase 19)

Open **Gym Cup → Bosses** or tap your level and choose **Boss Battles**
beside Court themes. Pick any opponent and read the tip before you play.
The first player to five points wins. Each boss speeds up and uses its
signature shot more often when either player reaches two and four points.

| Boss | Signature shot | Try this | Court reward |
| --- | --- | --- | --- |
| Ember | Flare Drive | Move Ember wide and drive to the other corner. | Volcano |
| Pip | Ripple Dink | Move to Net before your return to cover the short drop. | Reef |
| Astra | Moon Lob | Stay Back and smash the lob. | Cosmos |

The introduction shows the boss and its signature shot. The phase number
sits beside Pause. Standard contact timing, rally heat, Perfect combos,
Shot Coach and replays work during boss battles. You can pick **Rematch**
or **Bosses** after the game. Losing gives you a tip for the next attempt.

Beat a boss to unlock its court. Equip it on the results screen or later
from Court themes. Each court changes the colors and leaves gameplay
unchanged. Unlocks stay with your account in this browser. If storage is
blocked, they last until reload. Perfect combos count toward Solo & Cup.
Boss battles leave your Cup run, XP, daily goals, match totals, rival
records and opponent tour unchanged.

| [Choose a boss](evidence/gym/boss-picker.webp) | [Introduction](evidence/gym/boss-intro.webp) |
| --- | --- |
| ![Ember, Pip and Astra with a tip and prize](evidence/gym/boss-picker.webp) | ![Ember enters with Flare Drive](evidence/gym/boss-intro.webp) |
| [Cover the net](evidence/gym/boss-drop.webp) | [Smash the lob](evidence/gym/boss-lob.webp) |
| ![Pip plays a Ripple Dink on Volcano](evidence/gym/boss-drop.webp) | ![Astra plays a Moon Lob on Reef](evidence/gym/boss-lob.webp) |
| [First win](evidence/gym/boss-reward.webp) | [All three victories](evidence/gym/boss-cleared.webp) |
| ![Equip Volcano after beating Ember](evidence/gym/boss-reward.webp) | ![Each defeated boss has a check mark](evidence/gym/boss-cleared.webp) |

Captures use synthetic accounts in Chromium phone emulation. See the
[chooser](evidence/gym/boss-landscape.webp) and
[results](evidence/gym/boss-finish.webp) at 568 × 320. A real-time
automated game ended 5–0 against Ember, followed by a
[rematch on Volcano](evidence/gym/boss-rematch.webp).

## Paddle Workshop (phase 20)

In the gym, tap **your level → Records → Paddle Workshop**. Select
**Paddles**, **Trails** or **Hit effects**. Tap any item, including a
locked one, to see a sample shot with your other two equipped choices.
Tap **Replay** to watch again. With reduced motion, the preview stays
still. Tap **Equip** to save the selected item. Choose Classic in a
category to restore its original look.

The workshop starts with four choices and has eight rewards. Completed
games from before the workshop count. A **New** badge on your level
points to gear earned during this session.

| Category | Item | How to unlock |
| --- | --- | --- |
| Paddles | Classic and Volt | Available immediately |
| Paddles | Blaze | Win a solo, Cup or live match |
| Paddles | Royal | Beat Ember, Pip and Astra |
| Trails | Classic | Available immediately |
| Trails | Tide | Score at least 4 out of 8 in a drill |
| Trails | Prism | Reach 10 shots in a solo, Cup or live rally |
| Trails | Pulse | Chain 5 Perfect hits in any mode |
| Hit effects | Classic | Available immediately |
| Hit effects | Bloom | Chain 2 Perfect hits in any mode |
| Hit effects | Frost | Collect 10 Perfect hits in solo, Cup or live matches |
| Hit effects | Nova | Score 8 out of 8 in one drill |

Only your own paddle and shots change on your screen. Timing, power,
rally glow, XP and match rules stay the same. The spectator view uses
the original art. Equipment stays with your account in this browser.
If storage is unavailable, new choices last until reload.

| [Progress](evidence/gym/workshop-records.webp) | [Preview a locked paddle](evidence/gym/workshop-royal.webp) |
| --- | --- |
| ![Four new items after an eight-shot drill](evidence/gym/workshop-records.webp) | ![Royal requires all three bosses](evidence/gym/workshop-royal.webp) |
| [Tide trail](evidence/gym/workshop-tide.webp) | [Nova hit effect](evidence/gym/workshop-nova.webp) |
| ![Equip the newly earned Tide trail](evidence/gym/workshop-tide.webp) | ![Preview with Volt, Tide and Nova equipped](evidence/gym/workshop-nova.webp) |
| [Contact](evidence/gym/workshop-contact.webp) | [Ball flight](evidence/gym/workshop-flight.webp) |
| ![Nova stars at contact](evidence/gym/workshop-contact.webp) | ![Tide trail on an outgoing drive](evidence/gym/workshop-flight.webp) |

Chromium phone captures use synthetic accounts. The drill ran in real time
with automated input. See the [landscape picker](evidence/gym/workshop-landscape.webp)
at 568 × 320 and the [live match](evidence/gym/workshop-live.webp) with Volt equipped.

A separate [31-shot rally](evidence/gym/workshop-heat.webp) used seeded
records to equip Blaze, Prism and Frost. The electric glow around the ball
stays visible above the custom trail and the Perfect combo reached ×15.

## Doubles (phase 21)

Tap the difficulty button above Play solo and choose **Doubles**. Pick
the left or right side and a difficulty. You and your companion face
Ember and Astra in a local game to five. Either team can win a point
on each rally.

- Watch the call on the net. Play your side and the middle. Your companion
  handles the opposite side automatically. The shot buttons light up
  when the ball is yours. When [both players are cats](evidence/gym/doubles-cats.webp),
  the yellow arrow marks the one you control.
- Expect drives from Ember on the left and lobs from Astra on the right.
  Both move toward your last shot. Switch corners to catch them on the move.
- Alternate returns with your companion to build a team combo. A repeat
  hitter starts a new chain. Your partner can rescue one middle miss
  per point, breaking the chain and leaving a high ball for the opponents.
- The results show partner hits, saves and the best team combo. Shot coach
  and your personal Perfect streak count only your inputs. Doubles shares
  the Solo & Cup combo record and gives no XP, Tour wins or boss rewards.

| [Choose sides](evidence/gym/doubles-picker.webp) | [Partner turn](evidence/gym/doubles-partner.webp) |
| --- | --- |
| ![Doubles setup with the left side selected](evidence/gym/doubles-picker.webp) | ![Clover covers the right while the shot buttons are disabled](evidence/gym/doubles-partner.webp) |
| [Team combo](evidence/gym/doubles-combo.webp) | [Middle ball](evidence/gym/doubles-middle.webp) |
| ![Clover returns the ball to start a team combo](evidence/gym/doubles-combo.webp) | ![The center return belongs to the player](evidence/gym/doubles-middle.webp) |
| [Partner save](evidence/gym/doubles-save.webp) | [Match results](evidence/gym/doubles-result.webp) |
| ![Clover reaches across for the save](evidence/gym/doubles-save.webp) | ![Team score, partner contributions and rematch](evidence/gym/doubles-result.webp) |

These Chromium phone captures use synthetic accounts. See also the
[landscape setup](evidence/gym/doubles-landscape.webp) at 568 × 320.
The left-side sequence used a controlled clock to show the save. The
result and [winning shot replay](evidence/gym/doubles-replay.webp) came
from a separate real-time match on the right with automated input.

## Rally Frenzy (phase 22)

Open **Practice → Rally Frenzy** and tap **Play 12 shots**. The top bar
shows the shot number, the button to press and your score. Aim Left, Hit
(center) or Right as the ring reaches your paddle. The target stays in
one lane for the whole shot. Its size and the rule on the net tell you
how precise your timing needs to be.

| Wave | Shots | Timing needed in the marked lane | Regular | Last shot |
| --- | --- | --- | ---: | ---: |
| 1 · Aqua | 1–4 | Any contact | 100 | 200 |
| 2 · Gold | 5–8 | Great or Perfect | 200 | 400 |
| 3 · Pink | 9–12 | Perfect | 300 | 600 |

The second and fourth balls of each wave come in fast. Watch for
**Fast · 2×** on shots 4, 8 and 12. The incoming flight time ranges from
1.65 seconds on the opener to 0.8 seconds on the last shot.

Each ball uses one attempt. A return to the wrong lane or below the timing
requirement scores zero and keeps the rally going. A missed ball resets the
rally glow. The next ball still follows the wave schedule. Scoring on all
12 shots earns 3,000 points.

Finish the run to save a personal best for your account in this browser.
If storage is blocked, the best lasts until reload. Stopping early discards
the run. Shot Coach and Practice combos count your returns as usual.
Rally Frenzy awards no XP and leaves daily challenges and drill totals alone.

| [Practice](evidence/gym/frenzy-practice.webp) | [How to play](evidence/gym/frenzy-guide.webp) |
| --- | --- |
| ![Saved Rally Frenzy best beside Target Rush and Survival](evidence/gym/frenzy-practice.webp) | ![Three targets with timing requirements and points](evidence/gym/frenzy-guide.webp) |
| [First shot](evidence/gym/frenzy-first.webp) | [Wave two bonus](evidence/gym/frenzy-fast.webp) |
| ![Aqua target on the right accepts any hit](evidence/gym/frenzy-first.webp) | ![Fast ball with a gold target on the left worth 400 points](evidence/gym/frenzy-fast.webp) |
| [Final shot](evidence/gym/frenzy-final.webp) | [Results](evidence/gym/frenzy-score.webp) |
| ![Perfect timing on the center target earns 600 points](evidence/gym/frenzy-final.webp) | ![A 3,000-point run with all three bonuses and a Perfect combo of 12](evidence/gym/frenzy-score.webp) |

These Chromium captures use synthetic accounts. The court views, including
[landscape at 568 × 320](evidence/gym/frenzy-landscape.webp), use a controlled
clock. The results and saved score come from a real-time run with automated
input at 390 × 844.

## Spin shots (phase 23)

[Watch the four drives side by side at normal and half speed](evidence/gym/spin-comparison.webp).

Tap **Spin** before you aim. The four spin options take the place of the
shot and recovery controls while Left, Hit and Right stay within reach.
Tap a spin to return to those controls. You can combine it with Lob or
Dink and still choose where to recover. Aim as usual when the ring lights up.

| Choice | Key | When to use it |
| --- | --- | --- |
| Topspin | T | Rush a slow opponent. The ball dips early and kicks forward after the bounce. |
| Backspin | B | Draw a deep opponent forward with a dink. The ball floats longer and slows sharply off the floor. |
| Sidespin | C | Make a defender change direction. The ball bends into your chosen lane. A center shot breaks to your right. |
| Flat | F | Clear the selection and use the familiar bounce. |

Spin lasts for one return. Perfect contact gives full strength, Great
gives three quarters, Good gives half and weak contact gives a quarter.
Clutch saves and serves always go flat. The same reaction time limits
apply on fast shots. High shots and volleys curve without bouncing.

The ball and its shadow follow one path. The colored ring and shot label
identify the spin even with reduced motion. Solo defenders need extra
time to cover a sideways break or a short backspin dink. In live play,
the room validates the spin and includes it in the shot and reconnect
snapshot. Each end of the court sees the same break from its own side.
Replays keep the path and Shot Coach lists spin on your recent returns.

| [Spin options](evidence/gym/spin-picker.webp) | [Backspin with Dink](evidence/gym/spin-dink.webp) |
| --- | --- |
| ![Spin options above the three aim buttons](evidence/gym/spin-picker.webp) | ![Dink and Backspin selected together](evidence/gym/spin-dink.webp) |
| [Flat](evidence/gym/spin-flat.webp) | [Sidespin](evidence/gym/spin-sidespin.webp) |
| ![Straight drive on the right](evidence/gym/spin-flat.webp) | ![Drive bowing toward the middle before breaking right](evidence/gym/spin-sidespin.webp) |
| [Topspin](evidence/gym/spin-topspin.webp) | [Backspin](evidence/gym/spin-backspin.webp) |
| ![Drive dipping at the net](evidence/gym/spin-topspin.webp) | ![Drive floating above the net](evidence/gym/spin-backspin.webp) |

The four drives show the same Perfect return to the right 540 ms after
contact. These Chromium captures use a controlled clock and synthetic
accounts at 390 × 844. See also the selector on a [small phone](evidence/gym/spin-small.webp)
and in [landscape](evidence/gym/spin-landscape.webp).

## Spin Lab (phase 24)

In the gym, choose **Practice → Spin Lab → Start drill**. Each of the
first three balls has a lesson with a sketch and a suggested return.
Take as much time as you need. You can pick your spin before pressing
**Send ball**. Aim at the marked corner as the ring lights up.

| Incoming ball | What to watch | Counter for this drill |
| --- | --- | --- |
| Topspin | The ball dips early and kicks forward. | Select Backspin (B) to slow the return. |
| Backspin | The ball loses speed on the bounce. | Wait for contact and use Topspin (T) to pick up the pace. |
| Sidespin | The ball curves out to one side. | Stay Flat (F) and send it to the opposite corner. |

**Start the mix** sends five balls in succession. The first two still
show the counter. On the last three, read the incoming spin label and
choose the counter yourself. Each spin appears once in these last three,
in random order. The opponent uses the same flight and bounce rules
as live play, with extra time to react in practice.

Match the spin response and lane with Good, Great or Perfect timing to
score. After a miss or wrong choice, the prompt gives the expected spin
and lane. A weak hit with the right counter gets an early or late tip.
Perfect combos measure timing separately from the drill score.

Finish the eight balls for 3 pickleball XP per correct counter, up to 24.
Stopping early earns no drill XP. Results go to the existing drill
records and Shot Coach. Daily goals keep their existing rotation. A live
invitation pauses the drill. Decline and continue to resume the lesson
or shot. Accept to leave practice and join the live match.

| [Practice](evidence/gym/lab-practice.webp) | [Topspin](evidence/gym/lab-top.webp) |
| --- | --- |
| ![Spin Lab selected in Practice](evidence/gym/lab-practice.webp) | ![First lesson shows how topspin kicks off the court](evidence/gym/lab-top.webp) |
| [Backspin](evidence/gym/lab-back.webp) | [Sidespin](evidence/gym/lab-side.webp) |
| ![Wait for the slower bounce and choose topspin](evidence/gym/lab-back.webp) | ![Aim a flat shot across the court](evidence/gym/lab-side.webp) |
| [Guided return](evidence/gym/lab-counter.webp) | [Mixed shots](evidence/gym/lab-mix.webp) |
| ![Backspin selected against a topspin ball](evidence/gym/lab-counter.webp) | ![On ball seven the target is marked and the counter is hidden](evidence/gym/lab-mix.webp) |

These 390 × 844 Chromium captures use synthetic accounts and real-time
play with automated input. The [results](evidence/gym/lab-results.webp)
show eight correct counters, a Perfect combo of eight and 24 XP. The
[landscape menu](evidence/gym/lab-landscape.webp) uses a controlled
clock at 568 × 320.

## Spin Master (phase 25)

Tap the level or style above **Play solo**. Choose **Spin Master** on any
difficulty. From Balanced, tap the left arrow once. Serves start flat.
Look for the spin label beside the court as your companion returns the ball.

- Topspin kicks forward. Sidespin curves toward a corner. For backspin,
  expect a short dink if you stay back or a lob if you rush the net.
- Repeat a corner and Spin Master starts covering it. Try sending the
  next ball to the other side. Repeat topspin and your companion favors
  backspin. Repeat backspin or sidespin and it favors topspin.
- Between points, watch for a tip about your last pattern. Your companion
  remembers shots across points and starts fresh each match.

Spin Master uses all three spins in any four controlled replies and never
uses the same one twice in a row. Scrambles and overhead smashes keep
their usual flight. A loss opens a shortcut in **Shot Coach** to **Spin Lab**.
Track the series at each difficulty in **Rivals**. The original six tour
opponents still unlock Gold. Cup draws and daily goals keep their rotations.

| [Match setup](evidence/gym/master-picker.webp) | [Topspin](evidence/gym/master-top.webp) |
| --- | --- |
| ![Spin Master on Intermediate](evidence/gym/master-picker.webp) | ![A topspin drive on the second shot](evidence/gym/master-top.webp) |
| [Backspin](evidence/gym/master-back.webp) | [Sidespin](evidence/gym/master-side.webp) |
| ![A short backspin dink follows two topspin returns](evidence/gym/master-back.webp) | ![The sidespin drive bends toward the right corner](evidence/gym/master-side.webp) |
| [Shot Coach](evidence/gym/master-coach.webp) | [Rivals](evidence/gym/master-rivals.webp) |
| ![After a loss the coach offers Spin Lab](evidence/gym/master-coach.webp) | ![Spin Master in the roster with a revenge match available](evidence/gym/master-rivals.webp) |

These Chromium captures use synthetic accounts and emulated phones.
The picker, three returns and [between-point tip](evidence/gym/master-tip.webp)
use a controlled clock at 390 × 844. The [landscape picker](evidence/gym/master-landscape.webp)
and [court](evidence/gym/master-court.webp) use 568 × 320. Shot Coach and
Rivals show a real-time first-to-five match with automated input at 390 × 844.

## Kitchen Battles (phase 26)

Open **Practice → Kitchen Battles → Play to 3**. Both players start at
the kitchen line. The first to win three points takes the match. You
choose the direction and timing. Your player picks the stroke based on
the incoming ball. Tap Left, Center or Right when the ring turns gold.
On a keyboard, use the left arrow, space bar or right arrow.

1. Dink to either corner. A return with Good timing or better lights
   the first segment. The teal button shows where to aim next.
2. Switch corners with another well-timed dink. Your opponent reaches
   for it and pops the ball up. Both segments turn gold.
3. Smash into the open corner with Good timing or better to score.
   Hit back at your opponent or down the middle and they can block it.

Dinking down the middle or repeating the same corner invites a drive.
A weak shot floats up for an overhead smash. Block either attack with
any aim button. A clean block lets you start building the point again.
Dinks speed up as the rally and match progress. After pausing or declining
an invitation, tap **Resume** to continue the same exchange.

After the match, use **Best rally**, **Winning shot** or **Play again**.
Your longest rally appears on the Practice card for this account in
this browser. Stopping early leaves it unchanged. Perfect combos count
toward practice records. Solo XP, Rivals and Cup standings stay separate.

| [Practice](evidence/gym/kitchen-practice.webp) | [How to play](evidence/gym/kitchen-rules.webp) |
| --- | --- |
| ![Kitchen Battles beside Rally Frenzy in Practice](evidence/gym/kitchen-practice.webp) | ![Three illustrated instructions and Play to 3](evidence/gym/kitchen-rules.webp) |
| [Switch corners](evidence/gym/kitchen-switch.webp) | [Block a drive](evidence/gym/kitchen-drive.webp) |
| ![One segment lit and the right button highlighted](evidence/gym/kitchen-switch.webp) | ![A repeated corner draws a fast drive](evidence/gym/kitchen-drive.webp) |
| [Pop-up](evidence/gym/kitchen-smash.webp) | [Results](evidence/gym/kitchen-win.webp) |
| ![Two segments lit with the open corner marked for the smash](evidence/gym/kitchen-smash.webp) | ![A 3–0 win with an eleven-shot rally and replay controls](evidence/gym/kitchen-win.webp) |

These 390 × 844 Chromium captures use synthetic accounts, real-time play
and automated input. A controlled clock shows the [defensive block](evidence/gym/kitchen-block.webp)
after a weak shot and the [landscape layout](evidence/gym/kitchen-landscape.webp)
at 568 × 320.

## Rally Retry (phase 27)

After a loss in **Play solo**, tap **Retry rally** on the results
screen. You play the final point from the serve. Try returning the
same way to practice timing, or change the spin, direction or recovery
position to see how your companion responds. You can even practice a
missed serve when there is no highlight to watch.

- **Missed here** marks the return number that ended your match.
  **Past the miss!** means you made that return. Win the point at any
  time, including with an earlier shot.
- Compare the number of returns in the original rally with your retry
  and see how many Perfect hits you made this time. After a miss, read
  the tip and tap **Try again**.
- Tap **Match results** after an attempt or **‹ Results** on court to
  return to the original score. From there you can still watch a replay,
  open Shot Coach or start a revenge match.

Retries work at all four difficulties against all eight regular solo
opponents, including revenge matches. Cup rounds, Clutch, bosses,
doubles, practice games and live matches keep their existing rules.
An incoming invitation pauses practice. Decline and tap **Resume** to
continue, or accept to leave the retry and join the live match.

The game keeps the opponent's history at the start of the point and
reuses its random choices in order. Identical returns reproduce the
rally. A changed shot can produce a different reply. Each try starts
fresh from the same point. This state lasts only while the current
results are available in the tab. Attempts leave XP, records, daily
goals, rivalries, Shot Coach and match highlights unchanged.

| [Solo loss](evidence/gym/retry-loss.webp) | [Original miss](evidence/gym/retry-mark.webp) |
| --- | --- |
| ![Retry rally alongside the two replay buttons after a loss](evidence/gym/retry-loss.webp) | ![The third incoming ball is a sidespin shot marked Missed here](evidence/gym/retry-mark.webp) |
| [First try](evidence/gym/retry-same.webp) | [Second try](evidence/gym/retry-past.webp) |
| ![A timing tip after missing at the same spot](evidence/gym/retry-same.webp) | ![A third successful return takes the player past the original miss](evidence/gym/retry-past.webp) |
| [Longer rally](evidence/gym/retry-longer.webp) | [Point won](evidence/gym/retry-win.webp) |
| ![Three returns compared with the original two](evidence/gym/retry-longer.webp) | ![A first-shot dink wins the practice point](evidence/gym/retry-win.webp) |

These Chromium phone captures show real-time play with synthetic
accounts, automated input and repeatable opponent choices. The
[paused retry](evidence/gym/retry-paused.webp) and match above use
390 × 844. The [landscape results](evidence/gym/retry-compact.webp)
use 568 × 320.

## Pickleball League (phase 28)

Open **Cup → League**. Play all eight opponents once, including Balanced
and Spin Master. The first player to five wins each match. Stop early
to leave the same opponent up next. After a result, tap **View league**
to check the table or play the next match. A loss counts and the season
continues. Rally Retry remains available in regular solo play.

Standings use wins, point difference, points scored and finally a draw
made at the start of the season. Each player sits out one of nine rounds.
After each match the game simulates three other results. After your last
match it also settles the four games in your rest round. Everyone finishes
with eight results. The saved draw determines the simulated scores, so
reloading keeps the same table.

First and second move up one division. Eighth and ninth move down one.
Bronze is the floor and Diamond is the ceiling. Finish first to earn a
title and equip a court under **Rewards** or **Records**.

| Division | Difficulty | Championship court |
| --- | --- | --- |
| Bronze | Beginner | Blaze |
| Silver | Intermediate | Glacier |
| Gold | Advanced | Solstice |
| Diamond | Champion | Aurora |

Starting the next season keeps titles and court themes even after
relegation. The draw, results and titles are saved for the account in
this browser. When storage is blocked they last for the tab session until
reload. The Cup draw and ordinary solo setup stay separate. Your matches
use regular solo rules for XP, daily goals, combos, Rivals and Shot Coach.
Simulated matches give no player credit.

| [Cup menu](evidence/gym/league-cup.webp) | [Standings](evidence/gym/league-table.webp) |
| --- | --- |
| ![League and Bosses beside Gym Cup](evidence/gym/league-cup.webp) | ![Leading Bronze with six wins and one loss](evidence/gym/league-table.webp) |
| [Schedule](evidence/gym/league-schedule.webp) | [Final match](evidence/gym/league-win.webp) |
| ![Seven scores and Spin Master up next](evidence/gym/league-schedule.webp) | ![Five Perfect hits in a five to zero title win](evidence/gym/league-win.webp) |
| [Final table](evidence/gym/league-champions.webp) | [Rewards](evidence/gym/league-rewards.webp) |
| ![First place and promotion to Silver](evidence/gym/league-champions.webp) | ![Blaze equipped after the first Bronze title](evidence/gym/league-rewards.webp) |
| [Next season](evidence/gym/league-promotion.webp) | [Blaze](evidence/gym/league-blaze.webp) |
| ![Season two starts in Silver](evidence/gym/league-promotion.webp) | ![Playing on the red and pink Blaze court](evidence/gym/league-blaze.webp) |

Chromium captured these views at 390 × 844 and the [landscape table](evidence/gym/league-landscape.webp)
at 568 × 320 with synthetic accounts. The season starts from seven
sample scores. The final match and its table use real-time play with
automated input. The other captures use a controlled clock.

With four sample titles, the [Records screen](evidence/gym/league-records.webp)
shows all four themes. These additional court views show
[Glacier](evidence/gym/league-glacier.webp),
[Solstice](evidence/gym/league-solstice.webp) and
[Aurora](evidence/gym/league-aurora.webp) after equipping each one
and reloading the gym.

## Doubles Cup (phase 29)

Tap the level above **Play solo**, choose **Doubles**, then tap
**Doubles Cup**. Cover the left or right side plus the middle. Your
companion plays the other side and can save one missed middle ball
per point. Pick either side again before each match.

| Round | Pair | How they play |
| --- | --- | --- |
| Quarterfinal | Ripples · Pip and Astra | Beginner pace. Pip dinks on the left and Astra lobs on the right. |
| Semifinal | Sparks · Ember and Pip | Intermediate pace. Watch for Ember’s drives and Pip’s short returns. |
| Final | Crowns · Ember and Astra | Champion pace. The pair recovers quickly after each drive or lob. |

The first team to five wins each match. A loss ends the run. Win all
three matches to earn a title. Tap **View doubles cup** after a match
for scores and the next round. **New cup** starts a fresh bracket and
keeps your titles. Switch to **Single match** to play regular Doubles.

### Chemistry

Each clean assist after your shot adds one charge to the lightning
meter on the net. At 2/3, aim wide to draw both opponents across.
On the next assist your companion fires a topspin drive toward the
opposite corner. The meter shows 3/3 during the drive, then resets.
The defenders can still return the shot. A rescue breaks the team
combo but leaves chemistry unchanged.

Chemistry carries between points and rounds. This browser saves
completed scores, chemistry and titles per account. With storage
blocked, progress lasts until reload. Stopping early leaves the last
completed round intact. A result already recorded by another tab
counts once. As in single-match Doubles, Shot Coach and Perfect combos
track the player’s shots. The cup awards no solo XP.

| [Doubles menu](evidence/gym/duo-cup-menu.webp) | [Bracket](evidence/gym/duo-cup-bracket.webp) |
| --- | --- |
| ![Doubles Cup beside the Doubles heading](evidence/gym/duo-cup-menu.webp) | ![The three pairs and side picker on a small phone](evidence/gym/duo-cup-bracket.webp) |
| [Quarterfinal](evidence/gym/duo-cup-drive.webp) | [Saved round](evidence/gym/duo-cup-saved.webp) |
| ![A topspin team drive toward Pip at full chemistry](evidence/gym/duo-cup-drive.webp) | ![Two charges remain after beating the Ripples](evidence/gym/duo-cup-saved.webp) |
| [Final result](evidence/gym/duo-cup-result.webp) | [Champions](evidence/gym/duo-cup-title.webp) |
| ![Team drive and partner hit counts after the final](evidence/gym/duo-cup-result.webp) | ![The finished bracket and first title](evidence/gym/duo-cup-title.webp) |

These Chromium captures use synthetic accounts and automated input.
The [landscape bracket](evidence/gym/duo-cup-landscape.webp) uses
568 × 320 and the small phone uses 320 × 568. The other views use
390 × 844. The menus and [first-round loss](evidence/gym/duo-cup-loss.webp)
use a controlled clock. The team drive, saved round, final result and
championship bracket use real-time play.

## Signature Shots (phase 30)

Look for the star beside Spin in regular solo, Gym Cup, League and live
singles. A Perfect return adds two charges. From the fifth hit in a rally
onward, each controlled return earns one extra charge, even if the timing
was imperfect. A miss or emergency save keeps the meter as it was. Energy
carries between points and resets at the start of a new match.

At six charges, tap **Ready** or press **E**. Choose a shot, then aim
with Left, Hit or Right as usual. Swipe up for Lob or down for Dink if
you prefer. The star shows the shot name and Spin shows its fixed rotation.
Tap the star again to cancel. The next successful swing spends the charge.
A signature shot cannot charge itself.

| Choice | Shot | How to defend |
| --- | --- | --- |
| Default | Comet sends a topspin drive with a fiery trail. | Recover to Net to block the drive. |
| Dink | Frost drops short with backspin and an icy trail. | Recover to Net to reach the low bounce. |
| Lob | Orbit curves overhead with sidespin and a violet ring. | Stay Back to smash the high ball after the opening exchange. |

Set your recovery position on your preceding shot. Timing still matters.
Better contact makes the attack stronger. The existing minimum flight
time, timing grades and opening bounce rules still apply.

In live matches the room keeps each player's energy, checks the turn and
charge and derives the signature and spin from the shot choice. Rejoins
receive the meters and current flight in the match snapshot. Both players,
spectators and replays use the same trajectory. Shot Coach names the
signature alongside its spin. Rally Retry restores the energy available
at the start of the missed point for every attempt. Practice drills,
arcade modes, Clutch, Boss Battles and Doubles keep their own controls.

| [Building energy](evidence/gym/signature-charge.webp) | [Ready](evidence/gym/signature-ready.webp) |
| --- | --- |
| ![Two Perfect returns have filled four of six charges](evidence/gym/signature-charge.webp) | ![The gold Ready button beside Spin on a small phone](evidence/gym/signature-ready.webp) |
| [Frost selected](evidence/gym/signature-armed.webp) | [Frost in play](evidence/gym/signature-frost.webp) |
| ![Dink and Backspin with Frost armed](evidence/gym/signature-armed.webp) | ![Frost travels over the net with an icy trail](evidence/gym/signature-frost.webp) |
| [Orbit](evidence/gym/signature-orbit.webp) | [Comet](evidence/gym/signature-comet.webp) |
| ![A curving lob with a violet ring](evidence/gym/signature-orbit.webp) | ![A topspin drive on the thirteenth hit](evidence/gym/signature-comet.webp) |
| [Shot Coach](evidence/gym/signature-coach.webp) | [Winning shot](evidence/gym/signature-replay.webp) |
| ![The final Comet return with aim and timing](evidence/gym/signature-coach.webp) | ![The same fiery trail during playback](evidence/gym/signature-replay.webp) |

The 390 × 844 live captures show a first-to-one match with automated
input, two synthetic players and a [spectator](evidence/gym/signature-watch.webp).
The solo meter views, [landscape controls](evidence/gym/signature-landscape.webp)
and [Rally Retry](evidence/gym/signature-retry.webp) use a controlled clock.
Chromium emulated 320 × 568 for the small phone and 568 × 320 for landscape.

A separate [reconnect test](evidence/gym/signature-defend.webp) shows
the receiving player back on court with a full star and a Smash available
against Orbit. The player stayed back and used the regular smash.

## Signature Lab (phase 31)

Open **Practice → Signature Lab** and pick Comet, Frost or Orbit. Each
lesson alternates between attacking and defending. Set up your controls
while the instructions are visible, then tap **Send ball**. The first
pair plays more slowly. The second pair switches sides and uses regular
speed. A missed attack still gives you the next defense.

| Shot | Attack with a full star | Defend on the next turn |
| --- | --- | --- |
| Comet | Tap the star or press E, then aim | Choose Net before the setup hit and block the topspin drive |
| Frost | Arm the star, choose Dink and aim | Choose Net before the setup hit and lift the short drop |
| Orbit | Arm the star, choose Lob and aim | Choose Back before the setup hit and smash the high lob |

Aim left on the first attack and right on the second. On defense, hit
the setup ball, then return the actual signature. Your position locks
in at setup contact. Scoring requires Good or better on the finish.
Shot Coach and Practice combos include setup contacts. Only the four
finishes count toward medals.

- Bronze requires at least one successful attack and one defense.
- Silver takes three successes, or four with fewer than two Perfect finishes.
- Gold takes four successes with at least two Perfect finishes.

The best medal for each shot stays in this browser for the current account.
If storage fails, a notice explains that new medals last until reload.
Stopping early leaves medals unchanged. Lessons award no XP and leave
match, daily and eight-ball drill records unchanged.

| [Practice](evidence/gym/signature-lab-practice.webp) | [Choose a shot](evidence/gym/signature-lab-medals.webp) |
| --- | --- |
| ![Signature Lab in the Practice header](evidence/gym/signature-lab-practice.webp) | ![Three Gold medals and the medal requirements](evidence/gym/signature-lab-medals.webp) |
| [Frost attack](evidence/gym/signature-lab-frost.webp) | [Defending Frost](evidence/gym/signature-lab-net.webp) |
| ![A backspin drop aimed at the left target](evidence/gym/signature-lab-frost.webp) | ![Playing at the net to reach the short return](evidence/gym/signature-lab-net.webp) |
| [Orbit lesson](evidence/gym/signature-lab-orbit.webp) | [Medal](evidence/gym/signature-lab-gold.webp) |
| ![Arm the star and choose Lob before aiming left](evidence/gym/signature-lab-orbit.webp) | ![Two attacks and two defenses earn Gold for Frost](evidence/gym/signature-lab-gold.webp) |

The real-time Frost run used automated input with two synthetic accounts
in Chromium at 390 × 844. Declining a live invitation left the incoming
shot [paused](evidence/gym/signature-lab-pause.webp). After resuming,
[Shot Coach](evidence/gym/signature-lab-coach.webp) recorded all six
contacts. The controlled-clock checks include the 320 × 568 portrait
layout and the 568 × 320 [picker](evidence/gym/signature-lab-landscape.webp)
and [Orbit defense](evidence/gym/signature-lab-defense.webp).

In the [short landscape result](evidence/gym/signature-lab-compact.webp),
the player made two Perfect finishes and two Good finishes. The same
four targets with [one Perfect finish](evidence/gym/signature-lab-silver.webp)
earned Silver, even with two Perfect setup hits.

## Boss Rush (phase 32)

Choose **Cup → Bosses → Boss Rush**. Score three points against each
opponent in order. Every lost point costs a heart. Three lost points
end the run, including losses carried over from earlier opponents.
The top bar shows the points against the current boss and remaining
hearts. Pause to see the total out of nine.

| Round | Signature | How to play it |
| --- | --- | --- |
| 1 · Ember | Flare Drive | Switch corners after the drive. |
| 2 · Pip | Ripple Dink | Choose Net before returning the serve. |
| 3 · Astra | Moon Lob | Stay Back for the overhead and smash to the other side. |

The bosses use phases one, two and three of the existing opponent logic,
respectively. Serves speed up, reaction times shorten and signature shots
become more frequent. The star starts empty. Its charge and your Perfect
combo carry over between bosses. Shot Coach covers the full run.
Best rally can replay an earlier opponent, then return to the final one.

A clear unlocks the **Eclipse** court. Equip it on results or under
your level. The best score out of nine stays with the account in this
browser. Only completed runs update it. If storage is blocked the score
lasts until reload. A restart resets hearts, opponents and charge.
Solo combo records still count. XP, Cup runs, individual boss courts,
the Royal paddle challenge and match totals stay separate.

| [Choose Boss Rush](evidence/gym/boss-rush-menu.webp) | [One heart left](evidence/gym/boss-rush-last-life.webp) |
| --- | --- |
| ![Three numbered opponents and the Eclipse reward](evidence/gym/boss-rush-menu.webp) | ![One full heart after dropping two points](evidence/gym/boss-rush-last-life.webp) |
| [Ember](evidence/gym/boss-rush-ember.webp) | [Pip](evidence/gym/boss-rush-pip.webp) |
| ![Ember drives into the left corner](evidence/gym/boss-rush-ember.webp) | ![A full star and six Perfect hits at the switch to Pip](evidence/gym/boss-rush-pip.webp) |
| [Comet](evidence/gym/boss-rush-comet.webp) | [Astra](evidence/gym/boss-rush-astra.webp) |
| ![Comet counter from the net against Pip](evidence/gym/boss-rush-comet.webp) | ![Astra sends up a Moon Lob for a smash](evidence/gym/boss-rush-astra.webp) |
| [Victory](evidence/gym/boss-rush-clear.webp) | [Eclipse](evidence/gym/boss-rush-eclipse.webp) |
| ![Nine points and all three lives remaining](evidence/gym/boss-rush-clear.webp) | ![The unlocked violet and orange Eclipse court in a new run](evidence/gym/boss-rush-eclipse.webp) |

The 390 × 844 Chromium run used real time and automated input with two
synthetic accounts. A live invitation [paused the second round](evidence/gym/boss-rush-pause.webp).
After the clear, the [best rally](evidence/gym/boss-rush-replay.webp)
showed Ember and the [menu](evidence/gym/boss-rush-record.webp) showed
9/9. Controlled-clock checks covered the 320 × 568 picker, the last
life warning, and 568 × 320 [setup](evidence/gym/boss-rush-landscape.webp),
[controls](evidence/gym/boss-rush-controls.webp) and
[loss with storage blocked](evidence/gym/boss-rush-loss.webp).

## King of the Court (phase 33)

Choose **Challenge → King of the Court** on the gym map, or tap
**Queue** beside Cheer during a live match. You can close the queue
and watch. **My queue** on the map or your number beside Cheer opens it
again. Each account has one place across tabs.

When the court is free, the first two players have 20 seconds to tap
**Ready to play**. Both must confirm the same pairing. If time runs out,
only the players who missed the call lose their places. A new opponent
always needs a fresh confirmation. A direct challenge can use the court
while one person waits. It cannot interrupt a game or a ready check.

The first player to five stays at the front. The other player can rejoin
at the back. A crown marks the defender on the scoreboard. A forfeit or
disconnect gives the remaining player the court without adding a win.
The usual reconnect grace period still applies during play. Stepping
down, starting a solo game or workout, or leaving the room ends a defense.
The room keeps the longest streak and companion name in memory until
everyone leaves or the server restarts. Completed games use the existing
live match progress rules.

| [Room](evidence/gym/king-room.webp) | [Ready check](evidence/gym/king-ready.webp) |
| --- | --- |
| ![The queue above the list of companions](evidence/gym/king-room.webp) | ![Sprig has confirmed and Clover has 20 seconds to respond](evidence/gym/king-ready.webp) |
| [Spectator](evidence/gym/king-spectator.webp) | [Waiting](evidence/gym/king-waiting.webp) |
| ![Queue and Cheer below the live court](evidence/gym/king-spectator.webp) | ![First in line while the opening game is in progress](evidence/gym/king-waiting.webp) |
| [Next challenger](evidence/gym/king-next.webp) | [Defending](evidence/gym/king-defender.webp) |
| ![Clover faces Mingming after the first win](evidence/gym/king-next.webp) | ![A crown beside the defending player on court](evidence/gym/king-defender.webp) |
| [Rejoin](evidence/gym/king-rejoin.webp) | [Room record](evidence/gym/king-record.webp) |
| ![The losing player can rejoin the line](evidence/gym/king-rejoin.webp) | ![Clover holds the room record with two wins](evidence/gym/king-record.webp) |

Three synthetic accounts played two first-to-five games in real time
with automated input in Chromium. The challengers let the serves pass
to check the handoff and [second win](evidence/gym/king-won.webp).
Layout checks covered nine emulated phone sizes, including the
[landscape ready check](evidence/gym/king-landscape.webp) at 568 × 320.

In a separate run, one player [missed the call](evidence/gym/king-timeout.webp).
The next challenger returned the serve, won the game and opened Best
rally from the [results](evidence/gym/king-rally.webp). The next call
stopped the replay. The opponent forfeited and the record stayed at one.
The [landscape results](evidence/gym/king-result-landscape.webp) keep
the queue and map buttons below the replay controls.

## Co-op Rally Challenge (phase 34)

In the gym, choose **Challenge → Co-op Rally Challenge** and invite
a partner. They can tap **Team up** or decline. Both players share
three lives. Each return adds one to the rally. A miss costs one life
and switches the server. The longest rally sets the team score.
Spectators can cheer or queue for King of the Court.

At five consecutive returns the ball glows mint. At ten it turns sky
blue. At twenty it gets a pink halo and a rainbow trail. The glow resets
on the next serve. Reduced motion keeps the color and hides the trail.
The live bar shows both partners, lives left and the record to beat.

The room keeps the longest confirmed co-op rally and the two companion
names until everyone leaves or the process restarts. Ties keep the first
pair. The record can stand even if a partner leaves early. The normal
six-second reconnect window preserves the current rally and lives.
There is no individual winner. Co-op leaves XP, singles records and
King of the Court streaks unchanged.

After play, **Best rally** replays the longest exchange seen on that
device. **Team up again** asks the same partner to start another run.
The recap separates the best rally from each player's total returns
across all three rallies.

| [Choose a partner](evidence/gym/coop-pick.webp) | [Invitation](evidence/gym/coop-invite.webp) |
| --- | --- |
| ![Co-op rules, record and companion list](evidence/gym/coop-pick.webp) | ![Clover invites Mingming to team up](evidence/gym/coop-invite.webp) |
| [Five returns](evidence/gym/coop-mint.webp) | [Ten returns](evidence/gym/coop-sky.webp) |
| ![Mint glow on the fifth return](evidence/gym/coop-mint.webp) | ![Blue glow on the tenth return](evidence/gym/coop-sky.webp) |
| [Twenty returns](evidence/gym/coop-prism.webp) | [Spectator view](evidence/gym/coop-spectator.webp) |
| ![A rainbow trail at twenty returns](evidence/gym/coop-prism.webp) | ![Spectator sees the same rally and can cheer or queue](evidence/gym/coop-spectator.webp) |
| [Last life](evidence/gym/coop-last-life.webp) | [Team recap](evidence/gym/coop-results.webp) |
| ![One heart left and a new serve](evidence/gym/coop-last-life.webp) | ![A best rally of 21 and 23 total returns](evidence/gym/coop-results.webp) |
| [Next run](evidence/gym/coop-again.webp) | [Room record](evidence/gym/coop-record.webp) |
| ![Three lives restored with 21 to beat](evidence/gym/coop-again.webp) | ![Clover and Mingming share the record](evidence/gym/coop-record.webp) |

Real-time Chromium checks used three synthetic accounts and automated
input. Nine emulated phone sizes covered the [room entry](evidence/gym/coop-room.webp),
partner picker, invitations, live bar and recap, including 568 × 320
[setup](evidence/gym/coop-pick-landscape.webp) and
[results](evidence/gym/coop-results-landscape.webp). A reduced-motion
run [paused at five returns](evidence/gym/coop-pause.webp),
[resumed the same rally](evidence/gym/coop-resumed.webp), reached six,
then let a disconnect time out. The waiting spectator went on to play
King of the Court.

## Team Sync (phase 35)

Open **Challenge → Co-op Rally Challenge** and invite a partner. Make
four consecutive Perfect returns between you, two each, to light up
the shared shield. Everyone watching sees the same meter. A miss or a
lower timing grade clears a partial charge. Once the shield says
**Save ready**, it stays ready until either partner misses.

The shield automatically floats the missed ball back through the
middle for the other partner to smash. No button is needed. A team
save preserves the rally, the team's lives and both star meters.
It adds no return to the room record or to either player's totals.
The next real return advances the rally. Only one save can be held at
a time. Start another four-shot streak to recharge in the same rally.

The server checks the match, shot and turn before using a shield.
Reconnecting preserves the charge. Leaving or forfeiting still ends
the run. **Team up again** starts with an empty meter. Singles, King
of the Court and solo games keep their own rules.

| [Co-op guide](evidence/gym/team-sync-guide.webp) | [Charging](evidence/gym/team-sync-half.webp) |
| --- | --- |
| ![The four Perfect returns needed for a shield](evidence/gym/team-sync-guide.webp) | ![A spectator sees two charged segments](evidence/gym/team-sync-half.webp) |
| [Ready](evidence/gym/team-sync-ready.webp) | [Automatic save](evidence/gym/team-sync-save.webp) |
| ![Both partners have landed two Perfect shots](evidence/gym/team-sync-ready.webp) | ![The ball floats back for a smash with three lives intact](evidence/gym/team-sync-save.webp) |
| [Best rally replay](evidence/gym/team-sync-replay.webp) | [Recap](evidence/gym/team-sync-results.webp) |
| ![The save follows the missed shot at the same rally count](evidence/gym/team-sync-replay.webp) | ![Nine player returns and two team saves](evidence/gym/team-sync-results.webp) |

Real-time Chromium checks used three synthetic accounts and automated
input. The pair earned two saves in one rally, replayed it and started
a new run. Layout checks covered nine emulated phone sizes, including
568 × 320 [setup](evidence/gym/team-sync-guide-wide.webp),
[charged play](evidence/gym/team-sync-ready-wide.webp) and
[results](evidence/gym/team-sync-results-wide.webp). A second run
[resumed with a full shield](evidence/gym/team-sync-resume.webp)
and [used it with reduced motion](evidence/gym/team-sync-reduced.webp).

## Co-op Target Rush (phase 36)

Open **Challenge → Co-op Target Rush** and invite a partner. Take turns
returning the ball for 60 seconds. When the ball comes to you, the top
bar shows the lane to aim for. Tap Left, Hit or Right as the ball
arrives. While your partner plays, the bar shows their name and you
see their target from the other side of the net.

Each target is worth 100 points. Consecutive hits by either partner
raise the shared multiplier from ×1 to ×5. Every fifth target is gold
and pays double. A perfect opening sequence earns 100, 200, 300, 400
and 1,000 points. Timing still affects the shot, but hitting the target
only requires the right lane. An off-target return keeps the ball in
play and resets the multiplier. Missing the ball resets the multiplier
and changes the server. The clock keeps running between serves.

The room starts its clock after the first countdown. It scores each
numbered turn once and accepts returns until the deadline. A brief
disconnect freezes play, including the timer and target. Reconnecting
reissues that flight after a free countdown. A timeout or early exit
ends the game without changing the pair's best. Each pair's best
completed score lasts until the room empties or the server restarts.
**Team up again** keeps the mode and shows the score to beat.

This mode uses a clock. Lives and Team Sync stay in Co-op Rally
Challenge. Solo Target Rush, room rally records, King streaks and XP
are separate.

| [Choose a partner](evidence/gym/coop-rush-guide.webp) | [Fifth target](evidence/gym/coop-rush-gold.webp) |
| --- | --- |
| ![Co-op Target Rush rules and invitation buttons](evidence/gym/coop-rush-guide.webp) | ![A gold target at ×5 is worth 1,000 points](evidence/gym/coop-rush-gold.webp) |
| [Spectator](evidence/gym/coop-rush-watch.webp) | [Rematch](evidence/gym/coop-rush-again.webp) |
| ![The spectator sees the team's 2,000 points and next target](evidence/gym/coop-rush-watch.webp) | ![The next run starts at zero with 2,600 points to beat](evidence/gym/coop-rush-again.webp) |
| [Small phone](evidence/gym/coop-rush-live.webp) | [Results](evidence/gym/coop-rush-results.webp) |
| ![Timer and shared multiplier during the rally](evidence/gym/coop-rush-live.webp) | ![The team hit seven targets with a best streak of six](evidence/gym/coop-rush-results.webp) |

Chromium checks used automated input and three synthetic accounts.
A full minute of play included a [pause](evidence/gym/coop-rush-pause.webp),
a reconnect, a best rally replay and a rematch. Layout checks covered
nine emulated phone sizes, including 568 × 320
[setup](evidence/gym/coop-rush-guide-wide.webp),
[play](evidence/gym/coop-rush-live-wide.webp) and
[results](evidence/gym/coop-rush-results-wide.webp). With reduced motion,
an [off-target shot](evidence/gym/coop-rush-off.webp) reset the multiplier.
A [returning spectator](evidence/gym/coop-rush-watch-wide.webp) saw the
same score. A [disconnect timeout](evidence/gym/coop-rush-disconnect.webp)
left the pair's record unchanged.

## Co-op Boss Battle (phase 37)

Open **Challenge → Co-op Boss Battle** to invite a partner. You both
face Ember from the near side. The host plays left and the invited
player takes the first shot on the right. The active player glows.
Watch for **Your shot** and time your return as the ball reaches the
ring. After each return, Ember plays to the other partner.

Reduce Ember's 18 HP to zero before losing three shared lives. Each
return deals 1 damage. Perfect timing adds 1. A smash or a charged star
shot adds 1 more. The first partner can aim left and the second right
to stretch Ember across the court, or vice versa. A clean switch
forces a high ball for the first partner to smash. A weak shot, a
last-second save or another smash cannot force this setup.

| Ember's health | What to watch for |
| --- | --- |
| 18–13 HP | Flare Drive sends topspin toward your side. A pop-up invites a Meteor Smash. |
| 12–7 HP | The pace picks up. Spark Drop falls short if you stay back. Move forward and Ember can send a Sun Lob over you. |
| 6–1 HP | Solar Curve bends toward the middle. Follow the turn indicator even when the ball is between you. |

A miss costs one shared life. The other partner receives the next
serve. Damage carries across rallies. The room handles the boss's
shots and timing. A reconnect replays the interrupted flight without
applying damage twice. Losing the connection for too long ends the
battle. Team up again to restart with all three lives and a fresh
boss. Co-op battles leave singles XP, solo boss rewards, room rally
records and King streaks unchanged.

| [Choose a partner](evidence/gym/coop-boss-guide.webp) | [Flare Drive](evidence/gym/coop-boss-drive.webp) |
| --- | --- |
| ![Ember's health and co-op rules](evidence/gym/coop-boss-guide.webp) | ![The active partner receives a topspin drive](evidence/gym/coop-boss-drive.webp) |
| [Spark Drop](evidence/gym/coop-boss-drop.webp) | [Solar Curve](evidence/gym/coop-boss-curve.webp) |
| ![A short drop in the second phase](evidence/gym/coop-boss-drop.webp) | ![The spectator sees a sidespin shot down the middle](evidence/gym/coop-boss-curve.webp) |
| [Smash setup](evidence/gym/coop-boss-setup.webp) | [Victory](evidence/gym/coop-boss-win.webp) |
| ![A high ball after two opposite corners](evidence/gym/coop-boss-setup.webp) | ![Nine Perfect returns and three lives left](evidence/gym/coop-boss-win.webp) |

Three synthetic accounts played in Chromium with automated input.
The [best rally replay](evidence/gym/coop-boss-replay.webp) included all
18 flights. A [rematch](evidence/gym/coop-boss-rematch.webp) ended
after [three misses](evidence/gym/coop-boss-loss.webp). Layout checks
covered nine emulated phone sizes, including 568 × 320
[setup](evidence/gym/coop-boss-guide-wide.webp) and
[results](evidence/gym/coop-boss-win-wide.webp). In a reduced-motion
run, a [reconnect](evidence/gym/coop-boss-resume.webp) preserved the
score. The pair used a smash and a [Comet](evidence/gym/coop-boss-star.webp)
to win in [eight returns](evidence/gym/coop-boss-eight.webp).

## Co-op Boss Rush (phase 38)

Open **Challenge → Co-op Boss Rush** and invite a partner. The pair
takes turns against Ember (10 HP), Pip (12 HP) and Astra (14 HP).
Each miss costs one of three shared lives. Each hit deals 1 damage,
plus 1 for Perfect timing and 1 for a smash or star shot. Aim at
opposite corners to set up a smash for your partner. The server
speeds up each boss as its health falls.

- Ember opens with drives and mixes in drops and curves.
- Pip draws the receiver forward with short shots. Watch for a
  Tide Lob behind a player who came to the net.
- Astra alternates Moon Lobs and Orbit Drives. Stay back for a smash
  chance on the lob and watch for sidespin down the middle.

A knockout starts a new rally with the next partner receiving.
Lives, star energy and damage totals carry over. A rematch starts
at Ember with three lives. Only the two players who clear Astra
unlock Trinity. Each browser saves the court in that player's local
records. If storage is blocked the reward lasts for the tab session.
Watching, quitting and losing grant no reward. The run leaves singles
XP, solo Boss Rush, room records and King streaks unchanged.

| [Choose a partner](evidence/gym/coop-series-guide.webp) | [Ember](evidence/gym/coop-series-ember.webp) |
| --- | --- |
| ![Three opponents, HP and the reward](evidence/gym/coop-series-guide.webp) | ![Ember hits a topspin Flare Drive](evidence/gym/coop-series-ember.webp) |
| [Pip](evidence/gym/coop-series-pip.webp) | [Astra](evidence/gym/coop-series-astra.webp) |
| ![Pip draws the receiver forward with a Ripple Dink](evidence/gym/coop-series-pip.webp) | ![Astra sends a Moon Lob into smash range](evidence/gym/coop-series-astra.webp) |
| [Victory](evidence/gym/coop-series-win.webp) | [Trinity](evidence/gym/coop-series-trinity.webp) |
| ![Both partners contributed to the win](evidence/gym/coop-series-win.webp) | ![A rematch on the unlocked court](evidence/gym/coop-series-trinity.webp) |

With three synthetic accounts and automated Chromium input, the team
cleared all three in 17 returns. The [stage change](evidence/gym/coop-series-change.webp)
kept all three lives. The [best rally](evidence/gym/coop-series-replay.webp)
replayed Pip and returned to Astra. The [spectator](evidence/gym/coop-series-watch.webp)
saw both damage totals. Trinity stayed equipped after a reload.
Layout checks covered nine emulated phone sizes, including 568 × 320
[setup](evidence/gym/coop-series-guide-wide.webp) and
[results](evidence/gym/coop-series-win-wide.webp).
In a reduced-motion run, the match [paused](evidence/gym/coop-series-pause.webp)
and [resumed](evidence/gym/coop-series-resume.webp) at Pip with the
returning player's energy intact. [Three misses](evidence/gym/coop-series-loss.webp)
ended the run with Trinity locked.

## Daily Boss Challenge (phase 39)

Open **Daily → Daily Boss Challenge**. Everyone gets the same eight
shots and corner targets that office day. Ember drives, Pip drops
and Astra lobs. The three bosses and four rules cycle independently
so every combination appears once in twelve days.

| Rule | What changes |
| --- | --- |
| Turbo | Every ball arrives 260 ms sooner. |
| Side spin | Every shot curves sideways. Watch the landing ring. |
| Speed up | Each shot arrives 60 ms sooner than the last. |
| Crosscourt | The target is opposite the incoming ball. |

Each return earns a point. Hit the target for another and time a
Perfect for one more. The eight marks show misses in red, one point
in blue, two in green and three in gold. Bronze starts at 8, Silver at
14 and Gold at 20 out of 24. Results separate aim from timing. Try
again from the leaderboard to improve your best. The challenge is
separate from the three daily XP goals, the streak, unlocks and
companion growth.

The board shows five leaders by companion name and your own rank
even outside the top five. Tied scores share a rank. The server keeps
one best per account and one active attempt per account in memory.
A new attempt replaces any unfinished one. The office day changes
at midnight (Manila by default). A new day or server restart clears
both attempts and scores. Open boards refresh at midnight and
reopening fetches the latest standings.

The phone measures shot timing locally. The server checks the
account, day, single-use run token, minimum flight time and eight
lane and timing reports, then computes the score. The leaderboard
relies on honest device input. The server discards shot reports
after scoring and writes no game history to the database.

| [Today's challenge](evidence/gym/daily-boss-start.webp) | [Ember's Turbo drives](evidence/gym/daily-boss-ember.webp) |
| --- | --- |
| ![Ember, scoring rules and empty board](evidence/gym/daily-boss-start.webp) | ![Ninth point earned after three Perfect returns](evidence/gym/daily-boss-ember.webp) |
| [Pip with side spin](evidence/gym/daily-boss-pip.webp) | [Astra at increasing speed](evidence/gym/daily-boss-astra.webp) |
| ![A Ripple Dink curves toward the net](evidence/gym/daily-boss-pip.webp) | ![A Moon Lob sets up a smash](evidence/gym/daily-boss-astra.webp) |
| [Gold](evidence/gym/daily-boss-gold.webp) | [Daily leaderboard](evidence/gym/daily-boss-board.webp) |
| ![Eight Perfect returns on target](evidence/gym/daily-boss-gold.webp) | ![Two players with 24 and 16 points](evidence/gym/daily-boss-board.webp) |

Two synthetic accounts played with automated Chromium input.
Eight Perfect center returns earned [Silver](evidence/gym/daily-boss-silver.webp).
Four Perfect returns and four misses earned [Bronze](evidence/gym/daily-boss-bronze.webp).
A [zero-point retry](evidence/gym/daily-boss-retry.webp) preserved Bronze.
A [failed request](evidence/gym/daily-boss-offline.webp) recovered on reload.
Phone checks covered pause and resume, stale starts, a midnight
change and [Crosscourt](evidence/gym/daily-boss-cross.webp). Full boards
with synthetic scores and long names were checked at nine emulated
phone sizes for all twelve combinations. See the [320 × 568 board](evidence/gym/daily-boss-full.webp),
[568 × 320 board](evidence/gym/daily-boss-wide.webp) and
[landscape results](evidence/gym/daily-boss-win-wide.webp).

## Weekly Championships (phase 40)

Open **Daily → Weekly Championships** to check the seven-day scorecard,
see your rank and equip a court. Play Daily Boss from this screen or
the Daily menu. Each completed run contributes only the improvement
over your best for that day. For example, if you score 12, 19 and 15,
the week gains 19 points. Seven perfect days give 168 points.

| Weekly medal | Points in one week | Court |
| --- | ---: | --- |
| Bronze | 20 | [Dusk](evidence/gym/weekly-dusk.webp) |
| Silver | 60 | [Polar](evidence/gym/weekly-polar.webp) |
| Gold | 100 | [Sunburst](evidence/gym/weekly-sunburst.webp) |

The five leaders appear by companion name. Your rank is visible
even below fifth place. Ties share a rank. Medals depend on points,
so a rival passing you cannot take away a court. The current week
starts Monday at midnight office time (Manila by default). A dash
means unplayed. A zero means you finished without scoring.

Weekly scores and unlocks stay on your account across restarts
and devices. Equipped court choice stays in the browser. Play
earns no companion growth and leaves daily XP missions unchanged.
The separate daily leaderboard still clears on a server restart.

### Scoring and storage

- Only a validated Daily Boss finish reaches the weekly writer.
  As in phase 39, the phone measures contact timing. The server
  derives the total from the attempt. The weekly endpoint is read-only.
- SQLite keeps one row per player in `office_gym_week`. It contains
  the Monday date, seven daily bests for the latest week played
  and the highest weekly total ever reached. The first finish in a
  new week replaces the old card. Deleting an account cascades.
  The table stores no shots, names or full match history.
- A short transaction serializes retries from different devices.
  The server ignores late writes from a past week. The standings
  use active accounts and current companion names. Only the owner
  sees the seven scores and all-time peak. Database work runs off
  the live room event loop.

| [Before Friday’s run](evidence/gym/weekly-board.webp) | [Daily result](evidence/gym/weekly-result.webp) |
| --- | --- |
| ![Second place with 80 points and two courts](evidence/gym/weekly-board.webp) | ![A 24-point run unlocks Sunburst](evidence/gym/weekly-result.webp) |
| [After the run](evidence/gym/weekly-gold.webp) | [New week](evidence/gym/weekly-monday.webp) |
| ![First place at 104 with all three courts](evidence/gym/weekly-gold.webp) | ![Score reset and Sunburst still equipped](evidence/gym/weekly-monday.webp) |

Chromium used synthetic accounts and seeded previous daily scores.
The full run started at [Daily](evidence/gym/weekly-entry.webp),
checked the [empty board](evidence/gym/weekly-empty.webp) and
[equipped Sunburst](evidence/gym/weekly-equipped.webp) after the win.
Layout checks covered nine emulated phone sizes, including
[568 × 320 standings](evidence/gym/weekly-wide.webp) and
[landscape results](evidence/gym/weekly-result-wide.webp).
A fresh browser context retained the unlocks after the Monday
reset and started with its own equipped court.

## Trophy Room (phase 41)

Tap your level in the gym and choose **Records → Trophy Room**.
Select an award to see its goal and open the game that earns it.
Pin any earned trophy to [Records](evidence/gym/trophy-records.webp).
The room opens on that trophy until you change or remove the pin.
The four numbers above the shelves show match wins, total titles,
longest rally and best Perfect combo across modes.

| Shelf | What counts |
| --- | --- |
| Titles | Four Gym Cups, one Doubles Cup and four League shields. A repeat win adds to the title count. Each trophy takes one slot. |
| Medals | Weekly Bronze, Silver and Gold at 20, 60 and 100 points. Daily Boss medals at 8, 14 and 20. Comet, Frost and Orbit each display your highest Signature Lab medal. |
| Rare | A 20-shot rally, eight Perfect returns in a row, 100 Perfect returns in matches, all tour opponents, an 8/8 drill, all Clutch stars, all three single bosses, a solo Boss Rush clear and a co-op Boss Rush clear. |

### Where the awards come from

- The cabinet reads each mode's existing records. Opening it awards
  no XP and starts no games. Browser records and the pin are local
  to the current account on this browser. With storage blocked,
  a new pin lasts until reload.
- Daily and weekly medals follow the account. The gym reads the two
  peaks on page load and updates them after a validated Daily Boss
  finish. A new week can replace the scorecard without losing either
  peak. The daily leaderboard still resets as before.
- The new column `office_gym_week.daily_peak` starts from the highest
  daily score on the last saved card. Earlier cards that were already
  replaced cannot be reconstructed. No extra match history is stored.

| [Titles](evidence/gym/trophy-titles.webp) | [Rare achievements](evidence/gym/trophy-rare.webp) |
| --- | --- |
| ![Nine trophies and 19 titles](evidence/gym/trophy-titles.webp) | ![Trinity pinned after a co-op clear](evidence/gym/trophy-rare.webp) |
| [Medals](evidence/gym/trophy-medals.webp) | [Next goal](evidence/gym/trophy-goal.webp) |
| ![Daily Gold earned at 24 points](evidence/gym/trophy-medals.webp) | ![Frost locked with a shortcut to Signature Lab](evidence/gym/trophy-goal.webp) |

Chromium used synthetic accounts and seeded records to check every
selection in empty and full collections on nine emulated phone sizes.
See the [empty cabinet](evidence/gym/trophy-empty.webp) at 320 × 568,
[landscape titles](evidence/gym/trophy-wide.webp) and
[landscape pin](evidence/gym/trophy-pin-wide.webp) at 568 × 320.
A separate playthrough earned weekly Gold and checked both Gold
medals in a fresh browser after the Monday reset.

WebKit also passed the nine-size check. The [small portrait medals](evidence/gym/trophy-webkit-medals.webp)
and [landscape titles](evidence/gym/trophy-webkit-wide.webp) show
the WebKit rendering. Physical phones still need a hands-on check.

## Victory Celebrations (phase 42)

[Watch Clover lift the Cup](evidence/gym/victory-lift.webp) or see
the [final pose](evidence/gym/victory-still.webp). Each of the 16
companions has a short move, from a rabbit's double hop to a
bonsai's bow. The game uses the player's companion at its current
growth stage, with the artwork fitted to the podium.

| Result | Celebration |
| --- | --- |
| Match win | The companion takes the podium after the winning shot. Skipping the replay goes straight to the same result. |
| Comeback | The ribbon shows the biggest deficit overcome, starting at two points. Clutch counts its starting score. Boss Rush lives do not count as points. |
| Championship | Winning the Gym Cup, Doubles Cup or a League division adds confetti and a trophy lift. A title and comeback can appear together. |
| Live play | The winner sees their companion. In a co-op boss victory both partners celebrate. Spectators, forfeits and disconnects get no new podium. |

The game tracks each player's largest deficit during the match.
Live snapshots carry that number through a reconnect. The next
match starts from zero. Title celebrations use the accepted result
from each tournament, including a first-place League finish after
a loss in the final fixture. Replays never add titles, XP or
another animation. Daily and weekly medals keep their own results.

The controls are available throughout the celebration. Reduced
motion shows the final pose immediately. Leaving the results,
hiding the tab or enabling reduced motion stops the effects.

| [Gym Cup](evidence/gym/victory-cup.webp) | [Clutch](evidence/gym/victory-clutch.webp) |
| --- | --- |
| ![Clover celebrates a Bronze Cup title](evidence/gym/victory-cup.webp) | ![A four-point comeback in Clutch](evidence/gym/victory-clutch.webp) |
| [Live match](evidence/gym/victory-live.webp) | [Doubles Cup](evidence/gym/victory-doubles.webp) |
| ![A three-point comeback after trailing 0–3](evidence/gym/victory-live.webp) | ![Doubles Cup champions with reduced motion](evidence/gym/victory-doubles.webp) |

Chromium checks used synthetic accounts on nine phone sizes.
The Cup and League checks shortened matches to one point.
The live comeback used a scripted sequence of points through the
room rules. See [League](evidence/gym/victory-league.webp),
[King of the Court](evidence/gym/victory-king.webp),
[Boss Battles](evidence/gym/victory-boss.webp) and
[Co-op Boss Rush](evidence/gym/victory-team.webp) in landscape.
WebKit also covered [Cup](evidence/gym/victory-webkit-cup.webp),
[Clutch](evidence/gym/victory-webkit-clutch.webp) and
[live comeback](evidence/gym/victory-webkit-live.webp) layouts.

## Player Cards (phase 43)

Tap your level → Records → Player Card. Choose Lagoon, Sunset or
Cosmos, pick a court nickname and preview your current companion.
**Pin a trophy** opens the Trophy Room. Pin an earned item or unpin
it there, then close the cabinet to see the change on your card.

| Nickname | How to unlock it |
| --- | --- |
| Rookie | Available immediately |
| First Spark | Win a match |
| Rally Rider | Reach a 10-shot rally |
| Sharpshooter | Make 25 Perfect hits |
| Court Ace | Win 10 matches |
| Marathon Star | Reach a 30-shot rally |

**Attach to my invites** and **Include career stats** start off.
The second option adds wins, longest rally and Perfect hits.
Switching off the first clears the second. Preferences follow the
account in this browser. A storage warning means changes last
until reload. If a nickname or pin no longer qualifies, the card
falls back to Rookie or drops the missing trophy.

Only streams belonging to the invited player receive the challenge.
This covers singles, co-op and rematches. The server filters the
optional card to known choices and bounded counts before delivery.
The receiver uses the existing room companion and local artwork.
No card is stored in the room snapshot, match, leaderboard or
database. Browser records are cosmetic and self-reported. They
never grant XP, unlocks or a competitive advantage to the recipient.

| [Edit a card](evidence/gym/card-design.webp) | [Receive a challenge](evidence/gym/card-invite.webp) |
| --- | --- |
| ![Clover with the Diamond Cup and three career stats](evidence/gym/card-design.webp) | ![The recipient can play or decline](evidence/gym/card-invite.webp) |
| [Private by default](evidence/gym/card-private.webp) | [Co-op invitation](evidence/gym/card-coop.webp) |
| ![Rookie with both sharing options off](evidence/gym/card-private.webp) | ![Teammate invitation in Cosmos colors](evidence/gym/card-coop.webp) |

Chromium and WebKit checks used synthetic players on nine emulated
phone sizes from 320 × 568 through 844 × 390. See the
[Records shortcut](evidence/gym/card-records.webp),
[small landscape editor](evidence/gym/card-landscape.webp),
[WebKit nickname picker](evidence/gym/card-webkit.webp) and
[landscape team invitation](evidence/gym/card-team.webp).

## Best-of-Three Showdowns (phase 44)

Open **Challenge**, choose **Best of 3** under **Challenge a player**
and tap the button beside a companion. One game is the default.
The invitation names the format and uses the same optional Player
Card settings as other challenges. The recipient must accept the
format they saw. This invitation is for singles. For teams, see
[Doubles Showdowns](#doubles-showdowns-phase-48).

| During play | What happens |
| --- | --- |
| Each game | First to five points wins. The scorer serves next within a game. The challenger opens games one and three. The invited player opens game two. |
| Between games | The court stays reserved. A brief score banner precedes the usual countdown. Points, combo streak, signature energy and comeback deficit reset. |
| At 1–1 | The scoreboard turns gold, the live label changes to Decider and the countdown pulses unless reduced motion is on. Series Point means a player can win the entire series on this rally. |
| At two wins | Everyone sees the series tally and each game score in the same order as the two names. Your game wins are highlighted. The champion lifts the trophy after the automatic replay or skip. |
| New series | A fresh best-of-three invitation requires acceptance. The series starts at 0–0. |

Each series has one match ID, one increasing shot sequence and one
result. The server snapshots completed scores for both players
and spectators. Reconnects preserve the tally and invalidate old
shot requests. A forfeit or expired reconnect ends the series and
marks the interrupted game as stopped. Neither awards a trophy or XP.

A completed series uses the usual live progression rules once,
including the return requirement for XP. Shot Coach counts misses
across all games. Returns, Perfect hits, cheers and longest rally
span the series. The trophy lift is a celebration and adds no
permanent title. No match history is stored on the server.

| [Best of 3](evidence/gym/showdown-room.webp) | [Invitation](evidence/gym/showdown-invite.webp) |
| --- | --- |
| ![Choose the format and a companion](evidence/gym/showdown-room.webp) | ![Clover sends a Showdown invitation with a Player Card](evidence/gym/showdown-invite.webp) |
| [Deciding game](evidence/gym/showdown-decider.webp) | [Series result](evidence/gym/showdown-winner.webp) |
| ![A gold scoreboard and tied series before a serve](evidence/gym/showdown-decider.webp) | ![Clover lifts the trophy after a comeback](evidence/gym/showdown-winner.webp) |

Chromium and WebKit checks used synthetic accounts on nine phone
sizes. Two players and a spectator used one-point games to check
live timing, scoring and rematches. The captures
show a scripted series through the five-point rules, including
the [game break](evidence/gym/showdown-break.webp),
[series point](evidence/gym/showdown-live.webp),
[small screen](evidence/gym/showdown-small.webp) and landscape
results for [Clover](evidence/gym/showdown-compact.webp) and
[Mingming](evidence/gym/showdown-recap.webp).

## Live Tournaments (phase 45)

Open **Challenge → Live Tournament** and tap **Join tournament**.
Four players share one court. The first two arrivals play the first
semifinal and the next two play the second. The winners meet in the
final. Each game goes to five points. Waiting players and spectators
can watch, cheer and open **Bracket** to check live scores.

The fourth entry reserves the court. Each pair has 30 seconds to tap
**Ready** before its game. Each call applies only to that pair and
round. An account gets one spot across tabs. Closing the bracket
keeps that spot. **Leave** gives it up. If a waiting player disconnects,
they can reconnect and confirm again before their clock runs out.
During play the usual six-second reconnect window applies.

A lone ready semifinalist advances by walkover. If neither player
confirms, the tournament ends. A forfeit can decide a semifinal,
but the final must finish on points to award the **Court Crown**.
The winner can pin it to their Player Card from the Trophy Room.
Like other local titles, it stays in this browser for the current
account. XP still requires a return. Starting a fresh bracket,
emptying the room or restarting the server clears the old draw.

| [Ready check](evidence/gym/tournament-ready.webp) | [Finalists](evidence/gym/tournament-final.webp) |
| --- | --- |
| ![First pair called to play](evidence/gym/tournament-ready.webp) | ![Both semifinal scores and the two winners](evidence/gym/tournament-final.webp) |
| [Live scores](evidence/gym/tournament-live.webp) | [Court Crown](evidence/gym/tournament-winner.webp) |
| ![A spectator follows the final at 4–3](evidence/gym/tournament-live.webp) | ![The winner lifts the Court Crown](evidence/gym/tournament-winner.webp) |

Four synthetic accounts played scripted five-point games in Chromium
and WebKit at nine emulated phone sizes each. See the
[lobby](evidence/gym/tournament-lobby.webp),
[sidelines](evidence/gym/tournament-watch.webp),
[completed bracket](evidence/gym/tournament-bracket.webp),
[landscape result](evidence/gym/tournament-compact.webp),
[Trophy Room](evidence/gym/tournament-trophy.webp) and
[Player Card](evidence/gym/tournament-card.webp).

## Live Doubles (phase 46)

Open **Challenge → Live Doubles** and choose **Tide** or **Flare**.
Join the same team as a friend to play together. The first player
covers the left and the second covers the right. You can switch to
an open spot before the lineup fills. When all four spots fill,
everyone gets 30 seconds to tap **Ready**. If the clock runs out,
only players who confirmed keep their spots. A changed lineup needs
fresh confirmation.

In the default one-game format, the first team to five points wins.
Your team plays at the bottom
of the screen. Look for the glow around the receiver and the
**Your shot** or **Partner** cue. Only the receiver can hit the ball.

| Play | Effect |
| --- | --- |
| Left or Right | Aim toward that sideline. Its usual defender takes the ball unless their partner covers. |
| Hit down the middle | Switch defenders unless a partner is due to cover. |
| Score a point | Your team serves. Both teams switch between their left and right players for the next serve and return. |
| Net or Back | Choose your own recovery position. Your partner keeps theirs. |

After one player takes two consecutive receiving turns for their team,
their partner covers the next rally ball, even across the court.
Hits and misses count across points. Serves keep their regular rotation.
Coverage resets each game. The room sends the next receiver for each
aim direction so the local animation, replay and spectator view agree.

On a points finish, players who returned the ball earn normal match XP.
If you never had a receiving turn, the match and its outcome count
in your record and you earn 15 completion XP. No win bonus, daily goal
credit or best rally comes from this award. Missing every opportunity
earns no XP. The rule applies once across a full series or Round Robin.

Choose [Rematch](#rematch-and-partner-shuffle-phase-49) to play again. Spectators can watch, cheer and replay
the best rally. The room holds the teams in memory. A disconnect
pauses the game for up to six seconds. Leaving or failing to reconnect
forfeits the game without match XP.

| [Choose a team](evidence/gym/pairs-lobby.webp) | [Confirm the lineup](evidence/gym/pairs-ready.webp) |
| --- | --- |
| ![Two Tide players and open spots on Flare](evidence/gym/pairs-lobby.webp) | ![Three players ready for Live Doubles](evidence/gym/pairs-ready.webp) |
| [Your shot](evidence/gym/pairs-shot.webp) | [Match result](evidence/gym/pairs-win.webp) |
| ![The receiver glows as the ball crosses the net](evidence/gym/pairs-shot.webp) | ![Team shot totals and a comeback win](evidence/gym/pairs-win.webp) |

The phone test uses four players and a spectator with synthetic
accounts and a one-point game for live timing. Scripted five-point
games cover nine emulated sizes each in Chromium and WebKit.
See the [room](evidence/gym/pairs-room.webp),
[landscape lineup](evidence/gym/pairs-wide.webp),
[partner cue](evidence/gym/pairs-partner.webp),
[spectator view](evidence/gym/pairs-watch.webp),
[small phone](evidence/gym/pairs-small.webp) and
[landscape result](evidence/gym/pairs-result.webp).

## Team Chemistry (phase 47)

In **Challenge → Live Doubles**, watch the two bars under each
team name. Land a Perfect return, then have your partner land
a Perfect on your team's next turn. Both bars light up and the
lightning bolt turns gold. Either partner can use the **Sync Drive**.

| Situation | What happens |
| --- | --- |
| The same player lands two Perfect returns | One bar stays lit. The partner can complete the pair on the next team turn. |
| A teammate returns below Perfect or the point ends | A partial charge clears. A full charge stays ready. |
| The center button says **Sync** | Aim left, right or center. Good, Great or Perfect contact fires the drive automatically. |
| A lob, dink, smash, personal signature, weak contact or save | A full meter stays ready. A personal signature uses its own energy. |
| A player reconnects | The room restores both meters and the current flight. A repeated shot cannot use another charge. |

The Sync Drive keeps the hitter's aim, spin and recovery position.
Both partners swing together. The ball flies flatter and retains
more speed after the bounce. Moving up to the net reduces the
speed bonus. The usual minimum reaction window still applies.
Reduced motion keeps the bright ball outline and shot label
without the moving trail or extra swing.

Shot Coach identifies the Sync Drive. Results show each team's
Sync drives within its drive total. One shot counts as one return.
Each match starts with empty meters.

| [Charging](evidence/gym/chemistry-link.webp) | [Ready](evidence/gym/chemistry-ready.webp) |
| --- | --- |
| ![One bar lit under the team name](evidence/gym/chemistry-link.webp) | ![Both meters full and three highlighted aiming buttons](evidence/gym/chemistry-ready.webp) |
| [Sync Drive](evidence/gym/chemistry-drive.webp) | [Team results](evidence/gym/chemistry-result.webp) |
| ![A Sync Drive crossing the court](evidence/gym/chemistry-drive.webp) | ![Sync drives included in the team statistics](evidence/gym/chemistry-result.webp) |

Four synthetic players and a spectator played scripted five-point
games on nine emulated phone sizes each in Chromium and WebKit.
See the [lineup](evidence/gym/chemistry-lobby.webp),
[landscape controls](evidence/gym/chemistry-wide.webp),
[spectator view](evidence/gym/chemistry-watch.webp),
[reduced motion](evidence/gym/chemistry-calm.webp),
[winning shot replay](evidence/gym/chemistry-replay.webp) and
[compact results](evidence/gym/chemistry-small.webp).

## Doubles Showdowns (phase 48)

Open **Challenge → Live Doubles**. Before anyone joins, choose **Best of 3**
and join Tide or Flare. Play with the same partner for the whole series.
The first team to win two games takes the trophy.

- The first player to take a seat sets the format. **One game** is the
  default. The selector unlocks when the lineup empties.
- All four players confirm the same format and lineup. If the ready
  check expires, confirmed players keep their seats and the format.
  Everyone confirms again when the lineup fills.
- Each game goes to five points. Tide opens games one and three.
  Flare opens game two. Within a game, the scoring team serves and
  both teams rotate their server and receiver.
- The break shows the winning team and game score. Both Team Chemistry
  meters, all four signature meters and the point score reset. A full
  Sync Drive charge lasts across points within the same game.
- At 1–1 the scoreboard turns gold. Watch for **Your shot** and **Partner**
  when your side receives. **Series point** means a team can win it all
  on this rally.

Both partners see their team on the right of the scorecard and their
game wins highlighted. Team shot totals, Sync Drives, personal returns
and the best rally cover the whole series. The usual live match rewards
apply once. Spectators can cheer and watch replays.

The court stays reserved between games. Rejoining during the reconnect
window restores the series and current game. A forfeit or expired
reconnect ends the series without XP or trophies and marks the
unfinished game **Stopped**. Tap **Teams** after a stopped game or
[Rematch](#rematch-and-partner-shuffle-phase-49) after a completed series.

| [Choose the format](evidence/gym/doubles-series-open.webp) | [Confirm both teams](evidence/gym/doubles-series-ready.webp) |
| --- | --- |
| ![The empty court with Best of 3 selected](evidence/gym/doubles-series-open.webp) | ![The fourth player can confirm the series](evidence/gym/doubles-series-ready.webp) |
| [Gold decider](evidence/gym/doubles-series-split.webp) | [Series scores and team totals](evidence/gym/doubles-series-win.webp) |
| ![Flare wins game two and ties the series](evidence/gym/doubles-series-split.webp) | ![Tide wins two games after a three-point comeback](evidence/gym/doubles-series-win.webp) |

Four synthetic players and a spectator played scripted series in
Chromium and WebKit at nine emulated phone sizes per engine.
See the [game break](evidence/gym/doubles-series-break.webp),
[opening serve](evidence/gym/doubles-series-serve.webp),
[small phone](evidence/gym/doubles-series-small.webp),
[landscape controls](evidence/gym/doubles-series-wide.webp),
[spectator view](evidence/gym/doubles-series-watch.webp)
and [compact scorecard](evidence/gym/doubles-series-compact.webp).

## Rematch and Partner Shuffle (phase 49)

After a completed Live Doubles game or Showdown, tap **Rematch**.
The button shows **Vote** and the number of players who have voted
once the first vote comes in. All four players have 60 seconds from
the end of the match to agree.

| Choice | What happens |
| --- | --- |
| Keep teams | Keep the same four players, partners and positions. |
| Shuffle partners | See a proposed lineup where everyone gets a different partner. Everyone votes on the same pairings. |
| Either lineup | Accept either preview. If all four choose Either, the teams stay together. |
| Tap your choice again | Remove your vote. Tap another option to switch your vote. |
| Withdraw or close the vote | Remove your vote and return to the results. You can vote again while time remains. |
| New lineup | End the vote and open the usual team picker. |
| Gym map | Leave the results and end the vote for the group. |

Keep and Shuffle votes together leave the vote open, even when the
other players pick Either. Four compatible votes start a fresh match in the same format, with scores, energy and Team
Chemistry reset. A new Showdown starts at game one. No second
Ready check is needed.

The vote leaves the court available to the room. It closes if a
player disconnects, starts a different activity or joins a queue,
if a new doubles lineup forms, or if another match takes the court.
When one player leaves the vote, the others can tap **Rejoin** on
the results to join their previous side if there is space in the same
format. This never reserves a seat. Everyone must confirm the new lineup.
When the timer runs out, the **Teams** button opens the regular
lineup. Forfeits and interrupted matches skip the vote. Spectators
can watch the rematch but cannot vote.

| [Completed Showdown](evidence/gym/shuffle-result.webp) | [Compare lineups](evidence/gym/shuffle-open.webp) |
| --- | --- |
| ![Rematch on the series scorecard](evidence/gym/shuffle-result.webp) | ![Both proposed lineups before voting](evidence/gym/shuffle-open.webp) |
| [Split vote](evidence/gym/shuffle-split.webp) | [Next Showdown](evidence/gym/shuffle-new.webp) |
| ![Two votes for each lineup](evidence/gym/shuffle-split.webp) | ![Fresh series with a new partner at the bottom right](evidence/gym/shuffle-new.webp) |

Four synthetic players and a spectator completed a series and
started a shuffled rematch in Chromium and WebKit. Vote checks
covered nine emulated phone sizes per browser. See the
[other partner's view](evidence/gym/shuffle-other.webp),
[three votes cast](evidence/gym/shuffle-pending.webp),
[small phone](evidence/gym/shuffle-small.webp),
[landscape](evidence/gym/shuffle-wide.webp),
[spectator result](evidence/gym/shuffle-watch.webp) and
[sideline](evidence/gym/shuffle-sideline.webp).

## Round Robin Challenge (phase 50)

Choose **Challenge → Live Doubles → Round Robin** before taking
the first seat. Pick a starting partner. All four players confirm
once and play three games, each first to five. Everyone partners
with each of the other players once.

| Game | Tide | Flare | Opening serve |
| --- | --- | --- | --- |
| 1 | A and B | C and D | A |
| 2 | A and C | D and B | D |
| 3 | C and B | A and D | C |

The court stays booked between games. The break shows the previous
score and names your new partner. Points, energy and Team Chemistry
reset. Your shot totals and best rally carry over. A replay shows
the partners and court positions from the original rally.

### How to win

Each player on the winning team gets one win. The player with
the most wins takes first place. Ties go to the higher point difference (points scored minus
points conceded across all three games). For example, winning 5–2,
losing 4–5 and winning 5–1 gives two wins and a difference of +6.
Players still tied for first share the title. Each champion gets
the trophy. Live Doubles XP rules apply across all three games as one result.

A reconnect restores the current partners and completed scores.
Leaving or losing the connection beyond the grace period ends the
challenge without a title, XP or rematch vote. After a full finish,
**Keep teams** opens a fresh Round Robin with the final pairings.
**Shuffle partners** proposes different opening teams. All four
players must agree. Spectators can follow each game and the final
standings.

| [Choose the format](evidence/gym/rotation-open.webp) | [New partner](evidence/gym/rotation-change.webp) |
| --- | --- |
| ![Round Robin rules in Live Doubles](evidence/gym/rotation-open.webp) | ![The first game ends 5–2 and Pip becomes your partner](evidence/gym/rotation-change.webp) |
| [Final standings](evidence/gym/rotation-win.webp) | [Rematch vote](evidence/gym/rotation-vote.webp) |
| ![Three players win twice and the leader finishes at +6](evidence/gym/rotation-win.webp) | ![Choose the opening pairs for the next three games](evidence/gym/rotation-vote.webp) |

Four synthetic players and a spectator completed three games in
Chromium and WebKit. Layout checks covered nine emulated phone
sizes per browser. See the [ready check](evidence/gym/rotation-ready.webp),
[third game](evidence/gym/rotation-serve.webp),
[sideline](evidence/gym/rotation-watch.webp),
[spectator result](evidence/gym/rotation-spectator.webp),
[small phone](evidence/gym/rotation-small.webp) and
[landscape](evidence/gym/rotation-wide.webp).

Additional checks covered a [three-way shared title](evidence/gym/rotation-tie.webp)
and a [forfeit after game one](evidence/gym/rotation-stopped.webp).

## Match Awards (phase 51)

Tap **Awards** beside the recap after a live singles or doubles match.
The gold button means you earned at least one award. Players on
either side can earn any award. Spectators see the same leaders.
Equal scores share the award, even if all four players tie.

| Award | How to earn it |
| --- | --- |
| MVP | Get the highest total of returns, Perfect hits and defenses. A Perfect defense earns three MVP points. |
| Perfect Shot Master | Make the most Perfect returns. |
| Best Defender | Return the most smashes, dinks from deep or lobs while at the net. Each successful defense counts once, including a last-second save. |
| Longest Combo | Make the longest run of consecutive Perfect returns, starting at two. |

Only accepted returns count. A teammate's shot leaves your combo
alone. Winning a point keeps it going. Lower timing grades, losing
a point, a reconnect pause or the next game break the run. Your
best run and totals carry through a Showdown or Round Robin.

A player can lose the match and still earn MVP. In the singles
example below, three returns, two Perfect hits and two defenses
earn seven MVP points. These points apply only to this scorecard.
Awards leave the score, championship, career records and XP alone.

The room sends the leaders once at the end. Replays keep the
same awards and a rematch starts fresh. A category stays hidden
until someone qualifies. Games with no returns, forfeits, abandoned
matches, solo and co-op play skip the awards panel.

| [Result](evidence/gym/awards-result.webp) | [Shared combo](evidence/gym/awards-shared.webp) |
| --- | --- |
| ![Gold Awards button beside Coach on the Round Robin scorecard](evidence/gym/awards-result.webp) | ![All four players share Longest Combo](evidence/gym/awards-shared.webp) |
| [Singles result](evidence/gym/awards-singles.webp) | [Losing MVP](evidence/gym/awards-mvp.webp) |
| ![The runner-up gets the gold Awards button](evidence/gym/awards-singles.webp) | ![The runner-up earned all four awards](evidence/gym/awards-mvp.webp) |

Chromium and WebKit checks used synthetic players and a spectator
at nine emulated phone sizes per browser. See the
[small phone](evidence/gym/awards-small.webp),
[landscape awards](evidence/gym/awards-wide.webp),
[landscape controls](evidence/gym/awards-controls.webp),
[match winner](evidence/gym/awards-winner.webp),
[spectator](evidence/gym/awards-watch.webp) and
[spectator awards](evidence/gym/awards-fans.webp).

## Medal Collection (phase 52)

Open **Your level → Records → Medal Collection** or tap **Medals**
on the Match Awards screen or in the Player Card editor. Locked
medals show what to aim for. Each earned medal shows how often
you've received it.

- Each [Match Award](#match-awards-phase-51) adds one medal, including
  shared awards. A Showdown or Round Robin gives one set of awards
  for the whole match. The same finish in two tabs counts once.
- **Best MVP score** is the highest score with which you earned
  MVP. For example, a shared MVP at six points followed by a solo
  MVP at four points gives two MVP medals and a best score of six.
- Spectating, watching a replay and opening the collection leave
  totals alone. Medals have no effect on XP or gameplay.
- Your collection starts with the first awards you earn after this
  update. Like career records, it stays with your account in this
  browser. Clearing site data clears it. If storage fails, the
  collection warns that changes will last until reload.

### Feature medals on your Player Card

Tap an earned medal to feature it. Tap it again to remove it.
Choose up to two in the order you want them shown. You can keep
a pinned trophy alongside them. Close the collection to return
to the card editor and see your choices.

Card sharing starts off. With **Attach to my invites** on, the
invitee sees the selected medals. Their counts and your MVP score
stay private even with career stats enabled. The server accepts
at most two distinct, known medal names. Like the rest of the card,
these are cosmetic, self-reported choices.

| [Match Awards](evidence/gym/medals-earned.webp) | [Feature two medals](evidence/gym/medals-featured.webp) |
| --- | --- |
| ![Open Medals after earning four awards](evidence/gym/medals-earned.webp) | ![Perfect Shot Master and Best Defender selected](evidence/gym/medals-featured.webp) |
| [Player Card](evidence/gym/medals-editor.webp) | [Received invitation](evidence/gym/medals-invite.webp) |
| ![Two medals and a pinned trophy on the Cosmos card](evidence/gym/medals-editor.webp) | ![The invitee sees the medals without the private totals](evidence/gym/medals-invite.webp) |

Checks in Chromium and WebKit used two synthetic players and a
spectator at nine emulated phone sizes per browser. See
[Records](evidence/gym/medals-records.webp),
[locked medals](evidence/gym/medals-empty.webp),
[earned medals](evidence/gym/medals-full.webp),
[small phone](evidence/gym/medals-small.webp),
[landscape selection](evidence/gym/medals-wide.webp) and
[landscape invitation](evidence/gym/medals-invite-wide.webp).

In a separate Round Robin check, all four players shared
[Longest Combo](evidence/gym/medals-shared.webp). The room
credited the medal once at the end of game three. A player who
earned only that award could [feature it](evidence/gym/medals-partial.webp)
while the other choices stayed locked. The spectator earned none.

## Live Rivalries (phase 53)

Tap your level, then **Rivals → Live rivals**. Choose an opponent to
see your head-to-head record, current streak and last five results.
Your score is always on the left, even when you played on the other
side of the court. The most recent match comes first. You can also
tap the record on a match result or check the totals under each
opponent's name in **Challenge**.

- Beat someone who won your last meeting to earn a **Revenge win**.
  Matches against other players leave that streak alone.
- Singles, King of the Court and individual tournament matches count
  when someone wins on points. A completed Showdown counts once with
  the series score. Watching, replaying, forfeiting, playing doubles
  or teaming up in co-op leaves the record unchanged.
- From a singles result, invite the same player to a rematch. From a
  Showdown, invite them to a new series. From the gym map you can
  challenge an available rival to one game. You can still check the
  scores when your opponent has left.
- Records start with your first match after this update. They stay
  with your account in this browser and use the opponent's account
  to identify them, even if their companion changes. Clearing site
  data clears your history. If the browser can't save a result,
  the panel warns that changes last until reload.

| [After a win](evidence/gym/live-rivals-win.webp) | [Recent matches](evidence/gym/live-rivals-revenge.webp) |
| --- | --- |
| ![A comeback win with a shortcut to the rivalry](evidence/gym/live-rivals-win.webp) | ![A 5–3 revenge win ties the rivalry at three wins each](evidence/gym/live-rivals-revenge.webp) |
| [Other player's view](evidence/gym/live-rivals-loss.webp) | [Before the win](evidence/gym/live-rivals-streak.webp) |
| ![The other player sees a 3–5 loss and can ask for a rematch](evidence/gym/live-rivals-loss.webp) | ![Two straight losses against Clover](evidence/gym/live-rivals-streak.webp) |

Chromium and WebKit checks used two synthetic players and a spectator
at nine emulated phone sizes per browser. See the [Rivals tab](evidence/gym/live-rivals-open.webp),
[Challenge list](evidence/gym/live-rivals-room.webp),
[Showdown result](evidence/gym/live-rivals-show.webp),
[absent opponent](evidence/gym/live-rivals-offline.webp),
[small phone](evidence/gym/live-rivals-small.webp) and
[landscape view](evidence/gym/live-rivals-wide.webp).

## Live Clutch (phase 54)

Open **Challenge**, pick **Clutch** under **Challenge a player** and
tap a player's Clutch button. Both players start at 4–4. The invitation
says who receives. The challenger serves after the countdown and one
rally decides the match. Tap **Clutch rematch** to invite the same
player back for another deciding point. Whoever sends the invitation
serves, even when the previous receiver asks for a rematch.

- The server checks that the accepted format matches the invitation.
  The first miss ends play at 5–4. A reconnect preserves the tie and
  the rally. Leaving or forfeiting ends play without a Clutch win.
- The scoreboard turns gold, the court lights up and the ball glows
  from the serve. Longer rallies still change its color. Spectators
  can follow the match and cheer. The winner's companion celebrates
  under a winged star. Reduced motion keeps the medal and skips the
  automatic replay and confetti.
- Shot Coach counts actual returns and misses. A completed game adds
  one score to Live Rivalries, even on a missed serve. Players can
  earn match awards and set live combo records. One-point games
  leave career match totals, XP, daily goals and solo Clutch stars
  unchanged.

| [Choose a player](evidence/gym/live-clutch-pick.webp) | [Invitation](evidence/gym/live-clutch-invite.webp) |
| --- | --- |
| ![Clutch selected beside One game and Best of 3](evidence/gym/live-clutch-pick.webp) | ![The receiver sees the starting score and one-rally rule](evidence/gym/live-clutch-invite.webp) |
| [Opening serve](evidence/gym/live-clutch-serve.webp) | [Winning the point](evidence/gym/live-clutch-win.webp) |
| ![A glowing ball approaches the net at 4–4](evidence/gym/live-clutch-serve.webp) | ![Winged medal and confetti above Clover after a winning return](evidence/gym/live-clutch-win.webp) |

Checks used two synthetic players and a spectator in Chromium and
WebKit. The layout checks covered nine emulated sizes in each
browser. See the [countdown](evidence/gym/live-clutch-countdown.webp),
[spectator view](evidence/gym/live-clutch-watch.webp),
[rally replay](evidence/gym/live-clutch-replay.webp),
[Live Rivalries rematch](evidence/gym/live-clutch-rival.webp),
[small phone](evidence/gym/live-clutch-small.webp) and
[landscape result](evidence/gym/live-clutch-wide.webp).

## Live Kitchen Battles (phase 55)

Open **Challenge**, choose **Kitchen** under **Challenge a player**
and tap a player's Kitchen button. Both players start at the kitchen
line. Each point begins with a short feed. First to three wins.

- Tap a corner with Good timing or better. On your next dink, follow
  **Switch** to the opposite corner. Your opponent has to reach.
  A repeated corner or a dink up the middle gives them a drive.
- When you see **Reach!**, time a Great or Perfect return to keep
  the ball low. A Good reach pops the ball up. Weak and Save shots
  also give the other player a smash.
- Aim a smash at the highlighted open corner for a faster shot.
  Block a drive or smash with any aim button. A clean block resets
  the exchange. The game picks the stroke so you can focus on
  placement and timing.
- Reconnecting preserves the setup. Spectators can watch, and
  players can replay the rally, review Shot Coach or ask for a
  Kitchen rematch from the result or Live Rivalries.
- Completed games count toward Live Rivalries, match awards and
  live combo records. Career match totals, XP, daily goals and
  solo Kitchen progress stay unchanged.

| [Switch corners](evidence/gym/live-kitchen-switch.webp) | [Defend the switch](evidence/gym/live-kitchen-reach.webp) |
| --- | --- |
| ![The right corner lights up after a left dink](evidence/gym/live-kitchen-switch.webp) | ![Reach calls for Great or Perfect timing](evidence/gym/live-kitchen-reach.webp) |
| [Attack](evidence/gym/live-kitchen-smash.webp) | [Block](evidence/gym/live-kitchen-block.webp) |
| ![Smash to the open left corner](evidence/gym/live-kitchen-smash.webp) | ![All three buttons can block the smash](evidence/gym/live-kitchen-block.webp) |

Checks used two synthetic players and a spectator in Chromium and
WebKit at nine emulated phone sizes per browser. See the
[format picker](evidence/gym/live-kitchen-pick.webp),
[invitation](evidence/gym/live-kitchen-invite.webp),
[spectator view](evidence/gym/live-kitchen-watch.webp),
[drive](evidence/gym/live-kitchen-drive.webp),
[replay](evidence/gym/live-kitchen-replay.webp),
[rivalry rematch](evidence/gym/live-kitchen-rival.webp),
[small phone](evidence/gym/live-kitchen-small.webp) and
[landscape result](evidence/gym/live-kitchen-wide.webp).

## Interactive Replays (phase 56)

Choose **Best rally** on the results screen. Tap **Pause** to freeze
the ball in flight. The arrows take you to the previous or next paddle
contact and keep the replay paused. **Play** continues from that spot.
**Winning shot** shows just the final shot, with Pause and Play.

- Compare the grades under the shot count. For example, in the Kitchen
  Battle below, a **Good** reach pops up and gives the opponent a
  **Perfect** smash. The labels come from the recorded shots. A serve
  or practice feed has no timing grade.
- The counter includes the opening ball. A team save has its own step
  even when the rally count stays the same. Long highlights retain the
  last 64 shots. The first and last steps disable the corresponding
  arrow.
- On a keyboard, use the left and right arrows to step through shots.
  Press Space on the playback toggle to pause or play. **Skip** or
  Escape returns to the results. Reduced motion keeps replays optional.
- Players and spectators can review locally. Stepping through a replay
  never sends another hit, changes Shot Coach, or earns rewards.

| [A reach that popped up](evidence/gym/review-popup.webp) | [The next shot](evidence/gym/review-smash.webp) |
| --- | --- |
| ![Shot 5 of 9 shows a Good return and a pop-up](evidence/gym/review-popup.webp) | ![Shot 6 of 9 shows a Perfect smash at contact](evidence/gym/review-smash.webp) |
| [Playing the smash](evidence/gym/review-playing.webp) | [Last shot](evidence/gym/review-last.webp) |
| ![The ball crosses the court with the yellow Pause button available](evidence/gym/review-playing.webp) | ![The next arrow is disabled at shot 9 of 9](evidence/gym/review-last.webp) |

Chromium and WebKit checks used two synthetic players and a spectator
at nine emulated phone sizes per browser. See the [opening feed](evidence/gym/review-feed.webp),
[Great return](evidence/gym/review-great.webp),
[doubles Sync Drive](evidence/gym/review-sync.webp),
[paused winning shot on a small phone](evidence/gym/review-small.webp)
and [landscape controls](evidence/gym/review-wide.webp).

## Practice This Shot (phase 57)

Pause **Best rally** or **Winning shot** and tap **Practice shot**.
You control the near side of the court. On an incoming ball, try
returning it yourself. On a near-side return, the game sends you the
ball that led to that return. You can even practice a ball that ended
the point when nobody reached it.

1. Watch the ring and tap Left, Center or Right. Each attempt starts
   with the recorded feed at game speed, including its spin, angle
   and bounce. The game chooses the stroke so you can work on timing
   and aim.
2. Compare **Original** and **This try**. The feedback shows your grade,
   aim and how early or late you tapped. For example, the return below
   changed from Good down the middle to Perfect on the right.
3. Tap **Try again** for the same ball. The Perfect count covers your
   attempts in this drill. **Back to replay** or Escape restores the
   paused shot. You can leave during the countdown or mid-flight.

The button appears when the incoming ball is in the recorded rally.
An opening serve from the near side has no previous feed. The same
limit applies to a return at the start of a partial recording.
Practice is local, including for spectators. The match result, XP,
Shot Coach and rivalry history stay unchanged.

| [Pick a return](evidence/gym/practice-shot-pause.webp) | [Face the same ball](evidence/gym/practice-shot-return.webp) |
| --- | --- |
| ![Pause on a Good return and tap Practice shot](evidence/gym/practice-shot-pause.webp) | ![The original dink approaches the timing ring](evidence/gym/practice-shot-return.webp) |
| [Change the placement](evidence/gym/practice-shot-perfect.webp) | [Compare the timing](evidence/gym/practice-shot-late.webp) |
| ![Perfect to the right on the first attempt](evidence/gym/practice-shot-perfect.webp) | ![Aiming left with a tap 140 milliseconds late](evidence/gym/practice-shot-late.webp) |

Chromium and WebKit checks used synthetic players and a spectator at
nine emulated phone sizes per browser. See a [miss](evidence/gym/practice-shot-miss.webp),
[smash to block](evidence/gym/practice-shot-smash.webp),
[doubles return](evidence/gym/practice-shot-doubles.webp),
[return to the replay](evidence/gym/practice-shot-back.webp),
[small phone](evidence/gym/practice-shot-small.webp) and
[landscape controls](evidence/gym/practice-shot-wide.webp).

## Smart Training Coach (phase 58)

After a match, open **Coach** and tap **Start 5-shot session**.
In this Kitchen match, the winner tapped a dink 140 ms late.
The other player missed an opening feed. Each starts with their
own shot, at its original speed and spin.

1. Watch for the timing cue, then aim left, center or right.
   Compare the grade and placement with your original return.
2. Tap **Next shot** to continue. The five marks track your results.
   A higher grade counts as an improvement, including returning a
   ball you missed. A different aim alone does not count.
3. After five attempts, check the totals for returns, improvements
   and Perfect hits. Tap **Train again** for the same set, or
   **‹ Coach** or Escape to leave at any time.

The coach keeps up to five incoming balls from this match in
this tab. It prioritizes misses, saves, Weak, Good and Great
returns in that order. A larger timing error breaks ties, then
the most recent shot goes first. Short sets repeat the selected
balls. Perfect returns appear only if every recorded return was
Perfect. Without a recorded ball for you, the coach skips the
session. Training leaves the score, XP and match history unchanged.

| [Winner's first shot](evidence/gym/smart-training-coach.webp) | [Other player's first shot](evidence/gym/smart-training-missed.webp) |
| --- | --- |
| ![The coach identifies a dink hit 140 ms late](evidence/gym/smart-training-coach.webp) | ![The coach starts with a missed feed](evidence/gym/smart-training-missed.webp) |
| [Time the dink](evidence/gym/smart-training-hit.webp) | [Review the set](evidence/gym/smart-training-complete.webp) |
| ![A dink approaches the timing ring](evidence/gym/smart-training-hit.webp) | ![Four returns with two improved grades](evidence/gym/smart-training-complete.webp) |

Chromium and WebKit checks covered nine emulated phone sizes per
browser. See a [Good return improved to Perfect](evidence/gym/smart-training-better.webp),
[a missed feed returned](evidence/gym/smart-training-fix.webp),
[a miss in practice](evidence/gym/smart-training-miss.webp),
[small phone controls](evidence/gym/smart-training-small.webp),
[landscape coach](evidence/gym/smart-training-landscape.webp)
and [landscape results](evidence/gym/smart-training-wide.webp).

## Training History (phase 59)

After the fifth shot, tap **History** beside **Train again**.
You can also open **History** in Shot Coach or tap your level
in the gym and choose **Records → Training history**.

1. Check your Perfect rate across all completed sets. A miss
   counts as an attempt. **Improved** counts returns graded
   higher than in the original match, including a successful
   return of a ball you missed. The two personal bests can come
   from different sets.
2. Tap any of the last five bars to see that set's date, returns
   and improvements. In the example, the player went from 40%
   Perfect in set three to 80% in set five.
3. Check **Incoming shots** for the lowest Perfect rate. The
   example player hit all five drives perfectly but missed the
   Perfect window on all five smashes. The coach suggests picking
   a lane early to prepare for the fast block.

Each completed five-shot set counts once, including a repeat.
Leaving early and practicing one shot from a replay have no
effect. Training history keeps totals by shot type, personal
bests and the last five set summaries for this account in this
browser. Clearing site data clears the history. If saving fails,
the screen warns that new sets last only until reload. Match
scores, XP and shared player cards stay unchanged.

| [Finish a set](evidence/gym/training-history-set.webp) | [Review the first set](evidence/gym/training-history-first.webp) |
| --- | --- |
| ![History and Train again after five shots](evidence/gym/training-history-set.webp) | ![Two Perfect dinks in five attempts](evidence/gym/training-history-first.webp) |
| [Compare recent sets](evidence/gym/training-history-trend.webp) | [Select set three](evidence/gym/training-history-third.webp) |
| ![The latest set reached 80 percent Perfect](evidence/gym/training-history-trend.webp) | ![The third set reached 40 percent Perfect](evidence/gym/training-history-third.webp) |

Chromium and WebKit checks covered nine emulated phone sizes per
browser. See [Records](evidence/gym/training-history-records.webp),
[Shot Coach](evidence/gym/training-history-coach.webp),
[before the first set](evidence/gym/training-history-empty.webp),
[a small phone](evidence/gym/training-history-small.webp),
[landscape results](evidence/gym/training-history-finish.webp)
and [the landscape chart](evidence/gym/training-history-wide.webp).

## Adaptive Training (phase 60)

Open **Records → Training history** in the gym. You can also tap
**History** in Shot Coach or after a five-shot set.

1. If you're new, tap **Start 5-shot check**. You'll face a serve,
   drive, dink, lob and smash. Aim when the ring turns gold.
   If you already have a record, you can start the recommended
   drill straight away.
2. The coach picks the incoming shot with the lowest Perfect rate.
   A tie goes to the type you've faced more often. In this example
   the player returned four balls perfectly and missed the smash,
   so the next button says **Train smashes · Easy**.
3. Play five balls of the same type from different angles. The
   header shows your pace and Perfect count. The result button
   repeats this shot type at the new pace. Open **History** for
   a fresh recommendation across all shot types.

| Perfect hits in a set | Next set of the same shot |
| --- | --- |
| 4 or 5 | Move up one step, up to Fast |
| 2 or 3 | Keep the current pace |
| 0 or 1 | Move down one step, down to Easy |

Each shot type starts at Easy below 40% Perfect, Match from 40%
to below 80%, or Fast at 80% and above. Easy gives you 260 ms
more flight time and a wider timing window. Fast drops 180 ms
from Match pace. The game remembers the pace separately for each
shot type for your account in this browser.

Completed sets count toward your training chart and Perfect rates.
Only retries of original match shots can add to **Improved**.
Stopping early leaves your record untouched. These drills do not
award XP or change match scores or combo records.

| [First check](evidence/gym/adaptive-check.webp) | [Focus on smashes](evidence/gym/adaptive-focus.webp) |
| --- | --- |
| ![Five different incoming shots for a new player](evidence/gym/adaptive-check.webp) | ![Easy smash drill after missing a smash](evidence/gym/adaptive-focus.webp) |
| [Block a smash](evidence/gym/adaptive-smash.webp) | [Move to Match pace](evidence/gym/adaptive-up.webp) |
| ![Incoming smash approaching the ring](evidence/gym/adaptive-smash.webp) | ![Four Perfect blocks move the next set to Match](evidence/gym/adaptive-up.webp) |

Chromium and WebKit checks used nine emulated phone sizes per
browser. See [Fast pace](evidence/gym/adaptive-fast.webp),
[a slower set](evidence/gym/adaptive-down.webp),
[the saved pace](evidence/gym/adaptive-saved.webp),
[landscape play](evidence/gym/adaptive-wide.webp),
[a dink drill after a Kitchen match](evidence/gym/adaptive-dink.webp)
and [the updated history](evidence/gym/adaptive-progress.webp).

## Shot Mastery (phase 61)

Open **Records → Training history → Mastery**. Pick the incoming ball
you want to practice. You can start any of the seven drills, even
before your first five-shot check. A new type starts at Easy. If
you've faced it before, the drill uses its current adaptive pace.

| Perfect returns in one five-ball drill | Reward |
| --- | --- |
| 4 or 5 at Easy | Bronze |
| 4 or 5 at Match | Silver |
| 4 at Fast | Gold |
| 5 at Fast | Gold and a court crest for that shot |

The pace you **played** determines the award. For example, four
Perfect drives at Easy earn Bronze even though the next set is at
Match pace. Starting at a faster pace lets you earn the higher badge
directly. The best badge stays earned even if your pace drops.

Tap a new award on the result screen to see the next goal. After
a perfect Fast set, tap **Equip crest** to place the shot's emblem
on your side of the court. Select another unlocked crest to switch
or tap **Remove crest**. The emblem is cosmetic and visible locally
when you play. It disappears when you watch other players.

Only completed single-type adaptive drills earn badges. The mixed
check and replay sets still count in training history. Existing
training records keep their scores and pace. Badges start with
new drills because older records lack the pace played in each set.
The collection and chosen crest belong to this account in this
browser. A warning appears if saving fails.

| [Choose a shot](evidence/gym/mastery-collection.webp) | [Earn Bronze](evidence/gym/mastery-bronze.webp) |
| --- | --- |
| ![Seven incoming shot types and two unlocked crests](evidence/gym/mastery-collection.webp) | ![Four Perfect drives at Easy earn Bronze](evidence/gym/mastery-bronze.webp) |
| [Equip a crest](evidence/gym/mastery-equip.webp) | [See it in play](evidence/gym/mastery-court.webp) |
| ![Gold drive badge and the Equip crest button](evidence/gym/mastery-equip.webp) | ![Lightning bolt on the near side of the court](evidence/gym/mastery-court.webp) |

Chromium and WebKit checks covered nine emulated phone sizes per
browser. See the [first visit](evidence/gym/mastery-empty.webp),
[Silver result](evidence/gym/mastery-silver.webp),
[Gold goal](evidence/gym/mastery-gold.webp),
[crest unlock](evidence/gym/mastery-unlock.webp),
[small phone](evidence/gym/mastery-small.webp)
and [landscape controls](evidence/gym/mastery-wide.webp).

## Mastery Gauntlet (phase 62)

Open **Records → Training history → Mastery → Gauntlet** and tap
**Start Gauntlet**. You face one serve, drive, dink, lob, smash,
return and kitchen feed in random order. Every ball comes at
Match pace. Watch the shot name and time your tap to the ring.

Each Perfect return earns one point. The recap shows all seven
shots in the order you faced them. A **✓** means Perfect, a **•**
means another successful return and a **×** means a miss. Tap
**Shuffle & retry** for a fresh order or **Mastery** to practice
a specific shot.

Hit **7/7 Perfect** to unlock the **All-Rounder** crest. Tap the
award and choose **Equip crest** to put a gold crown on your side
of the court. You can switch crests or remove it in Mastery.

Your best completed run stays with your account in this browser.
Stopping early leaves the record alone. The Gauntlet awards no XP
and keeps five-ball training totals, adaptive paces and the seven
individual shot crests separate. If saving fails, new records
last until reload.

| [Start a run](evidence/gym/gauntlet-choose.webp) | [Review your shots](evidence/gym/gauntlet-best.webp) |
| --- | --- |
| ![Gauntlet selected in Shot mastery](evidence/gym/gauntlet-choose.webp) | ![Five Perfect returns, one other return and one miss](evidence/gym/gauntlet-best.webp) |
| [Unlock All-Rounder](evidence/gym/gauntlet-unlock.webp) | [Equip the crown](evidence/gym/gauntlet-reward.webp) |
| ![Seven Perfect returns unlock a new court crest](evidence/gym/gauntlet-unlock.webp) | ![Gold crown and the Equip crest button](evidence/gym/gauntlet-reward.webp) |

Chromium and WebKit checks covered nine emulated phone sizes per
browser. See the [small phone](evidence/gym/gauntlet-smaller.webp),
[landscape controls](evidence/gym/gauntlet-wide.webp),
[crown on court](evidence/gym/gauntlet-court.webp),
[repeat perfect run](evidence/gym/gauntlet-repeat.webp),
[lower score](evidence/gym/gauntlet-lower.webp)
and [saved crest](evidence/gym/gauntlet-saved.webp).

## Daily Gauntlet (phase 63)

Open **Records → Training history → Mastery**. Select **Daily
Gauntlet** below the shot badges and tap **Play today’s run**.
Everyone faces the same seven shots at Match pace, in the same
order and lanes. The sequence changes at midnight, office time.

Every Perfect return earns one point. Check the recap to see which
shots you missed. Tap **Retry today’s run** to practice the same
sequence. Only your highest score out of seven counts for that day.

Finish all seven balls to start a streak, whatever your score.
Complete another run the next day to extend it. Retries on the
same day keep the streak unchanged. If you miss a day, your next
finish starts a new streak. Stopping early leaves your record alone.

A run that crosses midnight counts toward the date you started it.
The next tap plays the new day’s sequence. A run expires if it
spans two midnights or you already finished a newer day in another
tab.

Daily results stay with this account in this browser. If saving
fails, they last until reload. This mode leaves XP, daily goals,
five-shot training and badges unchanged. Choose the shuffled
**Gauntlet** to earn the All-Rounder crest.

| [Choose the daily run](evidence/gym/daily-gauntlet-choose.webp) | [Review the seven shots](evidence/gym/daily-gauntlet-first.webp) |
| --- | --- |
| ![Calendar card and Play today’s run button](evidence/gym/daily-gauntlet-choose.webp) | ![Four Perfect hits start a one-day streak](evidence/gym/daily-gauntlet-first.webp) |
| [Improve your best](evidence/gym/daily-gauntlet-better.webp) | [Extend the streak](evidence/gym/daily-gauntlet-two.webp) |
| ![Six Perfect hits on the same sequence keep the streak at one day](evidence/gym/daily-gauntlet-better.webp) | ![A different sequence on the next day and a two-day streak](evidence/gym/daily-gauntlet-two.webp) |

Chromium and WebKit checks covered nine emulated phone sizes per
browser. See the [saved score](evidence/gym/daily-gauntlet-saved.webp),
[lower retry](evidence/gym/daily-gauntlet-lower.webp),
[perfect run](evidence/gym/daily-gauntlet-perfect.webp),
[next day](evidence/gym/daily-gauntlet-next.webp),
[small phone](evidence/gym/daily-gauntlet-small.webp)
and [landscape controls](evidence/gym/daily-gauntlet-wide.webp).

## Live footwork and ball flight

Full-court live singles and doubles keep rally scoring. The automatic
singles serve crosses from the server’s right on an even score and from
the left on an odd score. Both opening shots bounce. Doubles keeps its
existing service rotation and partner coverage. Solo, co-op and Kitchen
use their own movement and timing rules.

| Situation | What to try |
| --- | --- |
| A singles opponent just hit from the sideline | Drive toward the other side before they recover. A dink, lob or soft reset gives them time to cover the middle again. |
| The doubles receiver must cross over for a partner | A fast ball into the other lane can force a stretch. Follow the glow to see who takes it. |
| On the stretch | Aim as usual. Perfect timing on a standard return produces a soft reset with full Perfect credit. A last-second save floats high. |
| The rally is getting too fast | A dink takes five steps off the pace counter. A lob or soft reset takes three. Rally count, combo rules and energy stay independent. |

The room sends the exposed lanes for the next hitter, measured from
that hitter’s side. A drive, smash, ordinary volley or ordinary ball at
pace eight or above can force a lateral reach. High balls and soft
resets never force one. The room decides shot quality effects from the
confirmed contact. Special shots and a charged Sync Drive keep their
existing rules. A stretch allows the same extra 100 ms rescue window
as a difficult depth change. Misses still depend on the receiving device.

The pace counter starts at zero each point and caps at 16. Live flight
uses gentle air drag, spin-dependent speed loss at impact and a curved
rebound that ends at paddle height. Replay and reconnect use the same
shot fields. Reduced motion removes the split step and body lean. If a
player misses two wide reaches, Shot Coach suggests a slower return.

### One exchange on a phone

These captures use simulated players in Chromium at 390 × 844.
The drive pulls the receiver left. A Perfect center return keeps the
combo going and gives the receiver time to recover.

| Incoming drive | Perfect return |
| --- | --- |
| ![Left arrow and On the stretch beside the incoming drive](evidence/gym/live-stretch.webp) | ![Soft reset and a two-hit Perfect combo](evidence/gym/live-reset.webp) |

## Live rivalries and doubles partners

Open **Live Doubles → Partners** or tap **Together** on a completed
match. The same records are in **Rivals → Live rivals**. Switch between
singles rivals and doubles partners, even when a player is away.

| Singles rivals | Doubles partners |
| --- | --- |
| Each opponent has a separate record, streak, and five recent results. | Each partner has a separate record and five recent results, including the opposing pair and best rally. |
| Earn one star each for reaching 5, 10 and 20 returns in a rally against that rival. | Earn one star each for a 10-return rally, 3 successful wide covers and 5 Sync Drives with that partner. |
| Challenge an available rival or replay the previous format from the result. | Review the proposed rematch lineup, join a waiting partner or invite them to an open side. |

Stars are cosmetic. Taking a break leaves them intact. XP, shot power
and the in-match chemistry meter keep their existing rules.

### How a pair builds its record

- A completed game counts once. A completed Showdown counts once using
  the series score and the pair's best rally and totals across all games.
  A completed Round Robin adds one game for each partner, using each
  lineup's own stats and score. Overall standings remain separate.
- A wide cover counts when the player assigned to cross over returns
  the ball on the other side. A missed ball, a middle return or a
  repeated input adds nothing. A Sync Drive counts when it fires.
- In the recent list, repeated meetings with the most recent opposing
  pair show a head-to-head score for that list. Switching left and
  right keeps the same pairing.
- Spectating, replays, forfeits and unfinished rotations leave the
  record alone. By default each browser builds its own record from
  completed results that it receives. The account identifies the player
  even if their pet changes. No prior matches are backfilled.
- Clearing site data removes local history. A warning appears if saving
  fails. Changes then last until reload. Optional account records are
  separate from local history. See [private records](#private-play-time-and-account-records).

### Play together again

With a rematch vote open, review the option that keeps the chosen pair
together. Opening the vote casts no ballot. All four must agree.
From an empty lobby, inviting someone joins you to one side of a
single game. An existing lobby keeps its format. The other player sees
an invitation in the gym and can join or close it. Seats stay open.
The server checks the chosen partner and side again before joining.
All four players must confirm the lineup before the serve.

These phone captures use synthetic accounts in Chromium at 390 × 844.

| Pair record after a 5–3 win | Invitation on the other phone |
| --- | --- |
| ![The pair earned a rally star and made one cover and one Sync Drive](evidence/gym/live-partners.webp) | ![The invited player can join Tide or close the invitation](evidence/gym/live-partner-invite.webp) |

## Live tactical play (phases 4A and 4B)

### While your partner receives

The three aim buttons turn into coverage calls on the non-receiving
partner’s phone. Choose one or leave the controls alone. The current
receiver always keeps the ball. The call applies to one opposing reply.

| Call | What happens next | Risk |
| --- | --- | --- |
| Middle | Move in to intercept a middle ball at the net after the opening bounces. | A fast drive down your line forces a reach. A lob can go over you. |
| Line | Stay back on your side. Your partner takes the middle. | A short ball makes you run forward. |
| Switch | Trade responsibility for the sidelines for one exchange. | An immediate wide drive can catch the pair crossing. |
| No call | Keep your individual Net or Back setting. The usual lane and middle rules decide the next receiver. | The other team can predict who takes the middle. |

When the current hitter is taking their second consecutive turn for the
team, the next rally ball already belongs to their partner. The call
buttons stay off for that exchange. A call alone earns no XP, cover
credit or chemistry. It never reserves another turn or changes a serve.

### The opening three shots

1. **Serve.** Choose Wide to pull the receiver toward the sideline, Body for
   a quicker ball, or Down the T for a central bounce in the diagonal box.
   The room closes selection 250 ms before launch. Skip it for the usual
   automatic serve. The countdown, score and doubles rotation are unchanged.
2. **Return.** The return still bounces. A return from near the T leaves
   less open court than a return from the sideline.
3. **Drop.** When the return comes deep, Dink becomes Drop for the receiving
   player. Tap Drop or swipe down, then aim. Great and Perfect touches
   land short and slow the exchange. Good and Weak float up for a smash.
   Choose Net to advance behind it or stay Back. A powered shot keeps
   its signature behavior. A drop cannot spend a banked Sync Drive.

The room validates calls against the participant, match and current shot.
A reconnect reissues the flight with its saved placement and coverage.
The court records confirmed placement, drop outcome and positioning for
replay. Solo, co-op and the separate Kitchen game keep their controls.

| Serve placement | Partner coverage | Third-shot option |
| --- | --- | --- |
| ![Down the T selected during the countdown](evidence/gym/tactical-serve.webp) | ![The receiver’s partner calls Middle](evidence/gym/tactical-partner.webp) | ![Drop in place of Dink on a deep return](evidence/gym/tactical-drop.webp) |

Chromium captures use synthetic players at 390 × 844. On phones, compare
a point with no calls to one using Switch. Confirm the same receiver glows
on both screens and try the wide reply before swapping partners.

## Classic 11 and match presentation (phases 5A and 5B)

Choose **Classic 11** under Challenge a player or Live Doubles. One game
still defaults to five points with rally scoring. The person accepting
a singles invitation or confirming a doubles lineup agrees to that exact
format. A rematch keeps it.

### Serving and shot selection

The top score stays in player order. The highlighted score belongs to
the serving side. The Classic call below it reads
serving score, receiving score and, in doubles, server number. Score only
while serving. At 10–10 keep going until a side leads by two. Serves
remain automatic with optional placement and the opening two bounces.

- In singles, lose a rally on serve and your opponent serves next.
- Doubles starts at **0–0–2** with the right player serving. After a side
  out, the incoming team's right player serves first. Lose that rally and
  their partner serves second. Lose on second serve and the other team
  gets the ball. On a point, both serving partners swap halves and the
  same person serves diagonally again. The receiving pair stays put.
- A **Weak** normal hit toward a sideline goes out. A Weak dink or drop
  hits the net. When late, aim a normal hit down the middle for safety.
  A **Good** dink against a drive or smash clips the tape and drops short.
  Play on. These calls come from the room's current shot and timing grade.
  There is no random miss. A fault counts as a miss and earns no return,
  chemistry or energy credit. A powered shot or emergency save keeps its
  existing behavior.

### Reading the rally

Full-court PvP uses the incoming side and height for forehands, backhands,
blocks, overheads and reaches. Wide runs brake into contact. Landing marks
follow the bounce, including spin. Sound settings control paddle accents,
crowd reactions and tape sounds. During a winning replay, a dashed arrow
shows the distance from the receiver's starting lane to a distant ball.
A fault replay shows the failed return and its call instead. Fixed pairs
share a paddle tap on their winning podium. Reduced motion keeps the
final pose and leaves replay under manual control.

Open **Coach** for your wide returns and left/right misses, excluding
serves. The room keeps counters for each participant through reconnects
and sends them with the completed result. The timing history and practice
feeds still come from this tab. Practice and replays cannot affect scores.

| Live doubles | Winning drive | Shot Coach | Winning partners |
| --- | --- | --- | --- |
| ![A Good dink clips the tape and stays playable](evidence/gym/classic-cord.webp) | ![Dashed arrow showing the gap on a drive](evidence/gym/classic-gap.webp) | ![Two wide returns and a timing practice option](evidence/gym/classic-coach.webp) | ![The winning pair on the podium](evidence/gym/classic-finish.webp) |

These Chromium captures use synthetic players at 390 × 844. The doubles
example uses reduced motion. Physical phone play and audio balance still
need human review.

## Weekly pickleball goals and finding a fourth

Open **Live Rivalries** to see weekly progress alongside your existing
history. Only completed matches decided by points count. Leaving a match,
watching and replaying a finish earn no progress.

- **1v1** — Each opponent has a separate race to three match wins.
  Showdown counts as one match. At 2–2, **Play the decider** sends a
  challenge. From the result screen it keeps the previous format.
  The weekly score stops at three wins while lifetime totals keep growing.
- **2v2** — Make three wide covers together with each partner. Either
  player's covers count. A completed Round Robin credits each partnership
  for its own game. Tap the result shortcut to review your progress.
  Reviewing a lineup leaves the four-person vote in your hands.

Weekly goals reset at midnight on Monday on the office clock. By default,
records stay private to this account in this browser. Switching devices
can show a different history. If local storage fails, changes last until reload.
There are no streak penalties, XP bonuses or gameplay advantages.

### Finding a fourth

When a player leaves during a doubles game or passes on a rematch,
the remaining three can choose **Find a fourth** for 60 seconds.
**Keep my seat** keeps your side and position in the proposed lineup.
After one player opts in, another person can choose **Open seat** in
Live Doubles and join. You can close the window while waiting or withdraw.

The proposal leaves the court available. A new match or normal team
signup can take it. A second departure from the original three closes
the proposal. If the replacement leaves while waiting, the seat reopens.
Once four players join, everyone gets a fresh 30-second **Ready** check
for the displayed lineup and format. Votes from the old lineup do not
carry over. The new match starts from scratch.

| Singles decider | Partner goal | Open doubles seat |
| --- | --- | --- |
| ![A tied weekly rivalry with Mint](evidence/gym/weekly-race.webp) | ![Two of three wide covers with Clover](evidence/gym/weekly-covers.webp) | ![A left seat open in Classic 11](evidence/gym/find-fourth.webp) |

These 390 × 844 Chromium captures use synthetic accounts and a simulated
partner history. Physical phone testing is still pending.

## Private play time and account records

In **Pickleball progress → Rivals → Live rivals**, choose **1v1 · Rivals**
or **2v2 · Partners**. Select a companion, then open **Play time & records**.
The same controls are available from your match history after a game.

### Find a time together

Pick **Start now** or a half-hour start in the next 24 hours. Times use
the Philippine clock regardless of phone settings. Save one 30-minute
window at a time. You can replace or remove it. The other player must
be in the gym or in your synced records for that mode when you save it.

- Your choice stays private until you both pick each other in the same
  mode with overlapping times. Only the overlap is shown to both of you.
  Check this panel again when you come back. While open it checks every
  30 seconds unless the time selector has focus.
- A shared time sends no messages, reserves no court and starts no match.
  Challenge your rival or invite your partner as usual. Doubles still
  requires all four players to agree.
- A window disappears at its end. The next window check or update removes
  expired entries. Removing a window leaves your game records alone.

### Decide where to keep your results

Records stay in the browser by default. **Turn on account sync** starts a
fresh private history for future matches. Earlier browser records stay on
that device and can be viewed with **View local records**. You can switch
back to the account view or close Live Rivalries to return to it. Weekly
goals use the selected history. Local progress is never uploaded or added
to account totals.

The account keeps the 100 most recent rivals and 100 most recent partners.
Each has totals, weekly progress and up to five recent results. These
include companion names, scores, modes and rally stats. Only the signed-in
owner receives that history. A full Showdown adds one result. A completed
Round Robin credits each partner separately. Spectating, co-op, forfeits
and unfinished games add nothing. There is no change to XP or public ranks.

- **Turn off sync & delete records** asks for confirmation, removes both
  account histories and returns connected devices to local records.
  Enabling again starts fresh.
- **Clear local game records** asks separately before removing this
  account's singles and partner records in this browser. It leaves saved
  account records, solo progress, XP, and other accounts alone.
- Play times have their own removal button. Deleting your records does
  not remove another player's own results.

### Storage and verification

The authenticated room stream appends only server-produced finishes for
an opted-in participant. A transaction checks the current subscription
and result ID so duplicate tabs cannot add the same result twice. The
two settings endpoints use the session account and accept no scores.
SQLite stores the opt-in record in `office_gym_records` and the independent
window in `office_gym_window`. Both are removed when the owner account is
deleted. Standard database backup retention applies. If a finish cannot
be saved, the game still finishes and the player sees a warning.

| Singles on another device | Doubles on another device | Matching play times |
| --- | --- | --- |
| ![A Clutch win synced across browsers](evidence/gym/private-rival.webp) | ![A 5–0 doubles result with Clover](evidence/gym/private-partner.webp) | ![Both partners free for the same 30 minutes](evidence/gym/private-time.webp) |

Captures use synthetic accounts and isolated Chromium sessions at
390 × 844. The settings panel was also checked at 320 × 568 and
568 × 320. Real phone usability remains to be verified.

## Rally review and a private playtest

After a live match that ends on points, tap **Coach → Rally review**.
Use the numbered rallies, arrows or left and right arrow keys. The
review opens on the final rally. Your score comes first and your
side is at the bottom of the court.

- The dashed line shows the incoming ball. A coral line and cross
  mark a failed return into the net or beyond a sideline. The drawing
  uses shot lanes and depth categories, so treat it as a guide to
  position rather than an exact measurement of the bounce.
- Check who received the ball, the call and the score after that rally.
  Classic 11 distinguishes a point, a second server and a side out.
  Each rally offers a short tip to try next time.
- The **Game total** panel covers the game containing that rally.
  In singles, check returns and opening balls. In doubles, the bars
  show how the team split receiving turns. The numbers show how many
  each partner returned successfully. The longest wait counts consecutive
  turns that went to your partner, including misses. Automatic serves
  are not receiving turns.
- Showdown and Round Robin start a new count each game. Each rotation
  shows its own partner. The room keeps the most recent 32 rally endings
  plus full game totals. Only participants receive the review at the
  finish. It is available on the result screen until you move on.
  Spectators, solo play, co-op and unfinished games have no rally review.

### My seven-day playtest

Open **My seven-day playtest** from the review, or from **Live Rivalries →
Play time & records** before a match. Tap **Start seven-day playtest**.
The first eligible result after opting in starts the counts. Recording
ends seven days after opting in. Use **Stop and clear my playtest** and
confirm to remove the totals. Clearing never changes XP or game history.

| Measure | What counts |
| --- | --- |
| Finishes | Live singles and doubles matches decided by points. A series or full rotation counts once. Games cut short are separate. |
| Days played | Office calendar days with a finish. Two or more days means you returned on another day during the test. |
| Active rally time | Approximate server time from launch to a resolved turn, capped at the turn timeout. Excludes the lobby, breaks, countdowns and pauses. |
| Next finish within 10 minutes | A completed match followed by another completed match within ten minutes, regardless of mode or opponent. |
| Back within 90 seconds | A new start in the same tab with the same rival, same teams, shuffled teams or three returning players and one replacement. Compares the last lineup to the next opening lineup. Excludes automatic bracket and King of the Court games. |
| Receiving | Successful returns over assigned turns, misses on opening balls, doubles finishes with zero turns and the longest run of partner turns in a single game. |

Playtest totals are off by default and stay under the current account in
this browser. They do not sync with account records. The browser stores
counters, time boundaries, days played and the five latest result references
to avoid double counting. It compares lineups in memory. Reloading or
changing tabs can lose a pending rematch comparison. No player names, court
paths or feedback are saved in this log. The totals remain until cleared.
No reward, reminder or automatic invitation is attached.

### Four-player phone check

Use synthetic accounts. Compare matches with and without opening the
review, alternating which comes first. Play singles, then doubles with
the same four, swap partners and try replacing one player. Include a
slower connection. Let each person decide whether to rematch. Ask privately
who had the last ball, why the rally ended and what they would try next.
Check missed opening balls, zero-turn games and early exits alongside repeat
finishes. Use only voluntarily shared anonymous totals. Small samples can
surface usability problems but cannot establish a retention improvement.

| Singles fault | Partner participation | Optional playtest |
| --- | --- | --- |
| ![Sideline fault after a Classic serve](evidence/gym/rally-review-singles.webp) | ![Five receiving turns and three for the partner](evidence/gym/rally-review-doubles.webp) | ![Example local totals from simulated results](evidence/gym/playtest-totals.webp) |

These 390 × 844 Chromium captures use synthetic data. The review was also
checked at 320 × 568 and 568 × 320. Physical phone play and player feedback
are pending.
