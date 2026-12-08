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
