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
  in the gym and the floor script is unchanged. Like the floor, the room lives in this process's memory: nothing is
  stored, logged or audited, and a restart empties it (one uvicorn worker, as `realtime.py` requires).
- `office_gym.py` keeps who is in the room, what each person is doing, open challenges, the one live match and the
  day's longest rally.
- **Pickleball (live):** one person challenges another in the room; the other accepts. Each return is judged on the
  returning player's own device (tap while the ball is in the hit window), which keeps the timing fair on slow
  connections; the server only checks it is that player's turn and the rally number, then relays the hit. A miss
  gives the point to the other player; first to 5 wins. Leaving the room forfeits the match.
- **Pickleball (solo):** against your companion, entirely in the browser. Your companion misses more as the rally
  gets faster.
- **Workout:** choose stretch, treadmill or weights; tap on the beat for 30 seconds while your companion moves with
  you. Others in the room see what you are doing.
- Shown by companion name and species, like the leaderboard. Motion follows the reduced-motion setting.

## Entry points

- "Gym room" button on the Office floor.
- During an approved wellness break that is in progress: a "You're on your wellness break — go to the gym" invite on
  the floor.
