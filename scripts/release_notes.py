"""Release notes as one file per pull request; the version is assigned on main.

Pull requests never edit APP_VERSION, the changelogs or the service-worker cache
version, so parallel pull requests cannot clash. Each adds one note under
changes/ (any name ending in .md, except README.md):

    One plain sentence for the sign-in screen's "What's new".

    - One plain sentence per change people will notice.

On main, every first-parent commit that adds notes is one release. The version of
a commit is the committed APP_VERSION plus one step (0.01, .99 -> next major) per
such release since APP_VERSION was last edited. `stamp` writes that version and
the generated entries into version.py, CHANGELOG.md and static/js/sw.js in the
working tree (the deploy job runs it just before uploading); nothing is pushed.

    python scripts/release_notes.py check --base <sha>   # pull-request gate
    python scripts/release_notes.py stamp [--dry-run]    # deploy; prints the version
    python scripts/release_notes.py current              # version main would ship
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_release import check_release, metadata  # noqa: E402

NOTES = "changes"
ZONE = ZoneInfo("Asia/Manila")
CACHE = re.compile(r'^const CACHE_VERSION = "([^"]+)";', re.MULTILINE)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def show(commit: str, path: str) -> str:
    """File content at a commit, byte for byte (no stripping)."""
    return subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=ROOT, text=True)


def is_note(path: str) -> bool:
    return (path.startswith(NOTES + "/") and path.endswith(".md") and path.count("/") == 1
            and Path(path).name.lower() != "readme.md")


def parse_note(text: str, name: str = "note") -> dict:
    """Return {"summary", "changes"}; raise ValueError with a fixable message."""
    lines = [line.rstrip() for line in text.strip().splitlines()]
    if not lines or not lines[0] or lines[0].startswith("-"):
        raise ValueError(f"{name}: start with one summary sentence, then a blank line and '- ' bullets")
    changes = [line[2:].strip() for line in lines[1:] if line.startswith("- ")]
    other = [line for line in lines[1:] if line and not line.startswith("- ")]
    if not changes or other or any(not c for c in changes):
        raise ValueError(f"{name}: after the summary, list each change as one '- ' bullet line")
    return {"summary": lines[0].strip(), "changes": changes}


def step(version: str, releases: int) -> str:
    major, minor = (int(part) for part in version.split("."))
    total = major * 100 + minor + releases
    return f"{total // 100}.{total % 100:02d}"


def app_version(commit: str) -> str:
    return metadata(show(commit, "version.py"))["APP_VERSION"]


def base_commit(head: str) -> str:
    """The latest first-parent commit that changed APP_VERSION (the committed base)."""
    for commit in git("rev-list", "--first-parent", head, "--", "version.py").splitlines():
        parents = git("rev-list", "--parents", "-n", "1", commit).split()[1:]
        if not parents or app_version(parents[0]) != app_version(commit):
            return commit
    raise ValueError("No commit sets APP_VERSION")


def added_notes(commit: str) -> list[str]:
    parent = git("rev-list", "--parents", "-n", "1", commit).split()[1]
    names = git("diff", "--name-only", "--diff-filter=A", parent, commit, "--", NOTES).splitlines()
    return sorted(name for name in names if is_note(name))


def releases(head: str = "HEAD") -> tuple[str, list[dict]]:
    """Committed base version and the note releases after it, oldest first."""
    base = base_commit(head)
    version = app_version(base)
    result = []
    for commit in git("rev-list", "--first-parent", "--reverse", f"{base}..{head}").splitlines():
        names = added_notes(commit)
        if not names:
            continue
        notes = [parse_note(show(commit, name), name) for name in names]
        when = datetime.fromtimestamp(int(git("show", "-s", "--format=%ct", commit)), ZONE)
        result.append({
            "version": step(version, len(result) + 1),
            "date": f"{when:%B} {when.day}, {when.year}",
            "summary": notes[0]["summary"],
            "changes": [change for note in notes for change in note["changes"]],
        })
    return version, result


def stamp(dry_run: bool = False) -> str:
    base_version, entries = releases()
    if not entries:
        return base_version
    version_py, changelog_md, sw_js = (ROOT / "version.py", ROOT / "CHANGELOG.md", ROOT / "static/js/sw.js")
    source = version_py.read_text()
    if metadata(source)["APP_VERSION"] != base_version:
        raise ValueError("version.py in the working tree differs from the committed base")
    newest = entries[-1]["version"]
    rendered = "".join("    " + json.dumps(entry, ensure_ascii=False) + ",\n" for entry in reversed(entries))
    stamped = re.sub(r'^APP_VERSION = "[^"]+"', f'APP_VERSION = "{newest}"', source, count=1, flags=re.MULTILINE)
    stamped = stamped.replace("CHANGELOG = [\n", "CHANGELOG = [\n" + rendered, 1)
    sections = "".join(f"## {e['version']} — {e['date']}\n\n" + "".join(f"- {c}\n" for c in e["changes"]) + "\n"
                       for e in reversed(entries))
    markdown = changelog_md.read_text()
    first = re.search(r"^## ", markdown, re.MULTILINE)
    markdown = markdown[:first.start()] + sections + markdown[first.start():]
    script = CACHE.sub(f'const CACHE_VERSION = "v{newest}-a";', sw_js.read_text(), count=1)
    if dry_run:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "static/js").mkdir(parents=True)
            (Path(tmp) / "version.py").write_text(stamped)
            (Path(tmp) / "CHANGELOG.md").write_text(markdown)
            (Path(tmp) / "static/js/sw.js").write_text(script)
            return check_release(Path(tmp), source)
    version_py.write_text(stamped)
    changelog_md.write_text(markdown)
    sw_js.write_text(script)
    return check_release(ROOT, source)


def check(base: str) -> list[str]:
    """Pull-request gate: one valid new note, no edits to versions or released notes."""
    base = git("rev-parse", "--verify", "--end-of-options", base + "^{commit}")
    for path, label in (("version.py", "APP_VERSION and CHANGELOG in version.py"),
                        ("CHANGELOG.md", "CHANGELOG.md"), ("static/js/sw.js", "the service-worker CACHE_VERSION")):
        before, after = show(base, path), (ROOT / path).read_text()
        if path == "version.py":
            changed = metadata(before) != metadata(after)
        elif path == "static/js/sw.js":
            changed = CACHE.findall(before) != CACHE.findall(after)
        else:
            changed = before != after
        if changed:
            raise ValueError(f"Do not edit {label}: the version is assigned when the change reaches main. "
                             f"Undo that edit and describe the change in a new {NOTES}/<topic>.md note.")
    status = git("diff", "--name-status", "--no-renames", base, "--", NOTES).splitlines()
    added, touched = [], []
    for line in status:
        kind, path = line.split("\t", 1)
        if not is_note(path):
            continue
        (added if kind == "A" else touched).append(path)
    if touched:
        raise ValueError(f"Released notes cannot change or be removed: {', '.join(sorted(touched))}")
    if not added:
        raise ValueError(f"Add a release note: {NOTES}/<topic>.md with a summary sentence and '- ' bullets")
    for path in added:
        parse_note((ROOT / path).read_text(), path)
    return sorted(added)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check").add_argument("--base", required=True)
    sub.add_parser("stamp").add_argument("--dry-run", action="store_true")
    sub.add_parser("current")
    args = parser.parse_args()
    try:
        if args.command == "check":
            print("Release note OK: " + ", ".join(check(args.base)))
        elif args.command == "stamp":
            print(stamp(args.dry_run))
        else:
            base_version, entries = releases()
            print(entries[-1]["version"] if entries else base_version)
    except (ValueError, KeyError, subprocess.CalledProcessError, OSError, SyntaxError) as error:
        parser.exit(1, f"Release notes failed: {error}\n")


if __name__ == "__main__":
    main()
