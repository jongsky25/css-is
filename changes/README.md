# Release notes

Every pull request adds one note here, `changes/<topic>.md` (pick a short, unique
name such as `floor-fullscreen.md`). Do not edit `APP_VERSION`, `CHANGELOG` in
`version.py`, `CHANGELOG.md` or `CACHE_VERSION` in `static/js/sw.js`: the deploy job
assigns the next version when the change reaches main, so parallel pull requests
never clash.

Format — a summary sentence for the sign-in screen, a blank line, then one `- `
line per change, in plain language for the people who use the system:

```
The Office floor opens edge to edge in full screen.

- The full-screen Office floor fills your screen, with zoom and close on the artwork.
```

Notes are permanent once released; correct a released note with a new one.
`python scripts/release_notes.py current` prints the version main would ship.

When a change is worth trying (a new feature people will look for), also add an entry at the top of
`WHATS_NEW` in `tours.py`: Home shows it once to each account as "What's new", with a "Show me" link to
the page's tour. Leave fixes and small changes out of it.
