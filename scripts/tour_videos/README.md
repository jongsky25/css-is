# Tutorial videos

One-minute narrated videos of a page's tour, in English and Filipino, for staff on phones
(docs/HELP_AND_TOURS_PLAN.md, item 7). They live in the "Office Connect tutorials" folder on
Google Drive; `tours.VIDEOS` links them from the page's "?" menu and the Guide.

Each video is the page opened as a staff member on a 390x844 phone screen, with the test reference
database (synthetic people and data only). The intro plays over the page, the tour then moves to
each step as its narration line starts, and the outro plays over the page again. Captions sit in a
band below the screen.

## Re-make a video (after its page or tour changes)

1. Edit its lines in `narration.json`: `intro`, one line per tour step a staff member sees (in
   order), then `outro`. Keep the step count equal to the visible steps.
2. Generate the voiceover for each language with ElevenLabs (`eleven_v4`, the voices in
   `narration.json`), the lines joined by blank lines, one take. This spends ElevenLabs credits.
   Save it as `<video>_<lang>.mp3` in a folder, say `/tmp/videos`.
3. Put the start time of each line (its first word, from ElevenLabs' word timings) in
   `timings.json`. If a voiceover comes back without word timings, take each line's start from
   the end of the pause before it (`ffmpeg -af silencedetect`); lines end on the longest pauses.
   A video may name who records it (`"as"`: admin, chief or staff) and sample data its page
   needs (`"with": "supplies"` or `"travel"`), both added to the recorder's temporary database. A
   `url` may name a sample record, e.g. `/travel/review/{review_ref}`.
4. Record the screen, then build the video:

   ```bash
   TOUR_VIDEO_DIR=/tmp/videos .venv/bin/python -m pytest tests/test_record_tour_videos.py
   python scripts/tour_videos/build.py /tmp/videos
   ```

5. Upload `<video>_<lang>.mp4` to the Drive folder (replace the old file to keep its link), and
   update `tours.VIDEOS` if the link changed.
