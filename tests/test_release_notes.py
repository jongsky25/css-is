"""Parallel pull requests add notes, never versions; main assigns versions (scripts/release_notes.py)."""
import subprocess

import pytest

from scripts import release_notes as rn
from scripts.check_release import metadata

VERSION = '''"""doc"""

APP_VERSION = "10.98"

CHANGELOG = [
    {
        "version": "10.98",
        "date": "December 7, 2026",
        "summary": "Older release.",
        "changes": [
            "Older change.",
        ],
    },
]
'''


def run(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def commit(repo, message, files=(), removes=()):
    for name, text in dict(files).items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    for name in removes:
        (repo / name).unlink()
    run(repo, "add", "-A")
    run(repo, "commit", "-qm", message)
    return run(repo, "rev-parse", "HEAD")


def merge_pr(repo, branch, files):
    """A pull request branched from main, then merged with a merge commit."""
    start = run(repo, "rev-parse", "main")
    run(repo, "checkout", "-q", "-b", branch, start)
    commit(repo, f"work on {branch}", files)
    return branch


@pytest.fixture
def repo(tmp_path, monkeypatch):
    run(tmp_path, "init", "-q", "-b", "main")
    run(tmp_path, "config", "user.email", "test@example.invalid")
    run(tmp_path, "config", "user.name", "Test")
    commit(tmp_path, "base", {
        "version.py": VERSION,
        "CHANGELOG.md": "# Changelog\n\n## 10.98 — December 7, 2026\n\n- Older change.\n",
        "static/js/sw.js": 'const x = 1;\nconst CACHE_VERSION = "v10.98-a";\n',
        "changes/README.md": "How to write notes.\n",
    })
    monkeypatch.setattr(rn, "ROOT", tmp_path)
    return tmp_path


NOTE_A = "The floor opens full screen.\n\n- Full screen fills the display.\n"
NOTE_B = "Survey answers are easier to find.\n\n- Ask about one activity.\n- Pick between same-named activities.\n"


def test_parallel_pull_requests_merge_without_clashes_and_get_consecutive_versions(repo):
    merge_pr(repo, "a", {"changes/floor.md": NOTE_A, "app_a.txt": "a"})
    merge_pr(repo, "b", {"changes/survey.md": NOTE_B, "app_b.txt": "b"})
    run(repo, "checkout", "-q", "main")
    run(repo, "merge", "-q", "--no-ff", "-m", "Merge a", "a")   # no conflict: separate files
    assert rn.releases()[1][-1]["version"] == "10.99"
    run(repo, "merge", "-q", "--no-ff", "-m", "Merge b", "b")
    base, entries = rn.releases()
    assert base == "10.98" and [e["version"] for e in entries] == ["10.99", "11.00"]
    assert entries[1]["changes"] == ["Ask about one activity.", "Pick between same-named activities."]


def test_stamp_writes_synchronized_version_changelogs_and_cache(repo):
    merge_pr(repo, "a", {"changes/floor.md": NOTE_A})
    run(repo, "checkout", "-q", "main")
    run(repo, "merge", "-q", "--no-ff", "-m", "Merge a", "a")
    assert rn.stamp(dry_run=True) == "10.99"
    assert metadata((repo / "version.py").read_text())["APP_VERSION"] == "10.98"  # dry run leaves files
    assert rn.stamp() == "10.99"
    data = metadata((repo / "version.py").read_text())
    assert data["APP_VERSION"] == "10.99" and data["CHANGELOG"][0]["summary"] == "The floor opens full screen."
    assert data["CHANGELOG"][1]["version"] == "10.98"
    assert (repo / "CHANGELOG.md").read_text().startswith("# Changelog\n\n## 10.99 — ")
    assert 'CACHE_VERSION = "v10.99-a"' in (repo / "static/js/sw.js").read_text()


def test_no_new_notes_ships_the_committed_version(repo):
    assert rn.stamp() == "10.98"


def test_minor_rolls_over_to_the_next_major():
    assert rn.step("10.99", 1) == "11.00" and rn.step("11.04", 3) == "11.07"


def test_pull_request_gate_requires_a_valid_new_note(repo):
    base = run(repo, "rev-parse", "HEAD")
    commit(repo, "code only", {"app.txt": "x"})
    with pytest.raises(ValueError, match="Add a release note"):
        rn.check(base)
    commit(repo, "bad note", {"changes/bad.md": "- bullet without summary\n"})
    with pytest.raises(ValueError, match="summary sentence"):
        rn.check(base)
    commit(repo, "fix note", {"changes/bad.md": NOTE_A})
    assert rn.check(base) == ["changes/bad.md"]


@pytest.mark.parametrize("path,text", [
    ("version.py", VERSION.replace('APP_VERSION = "10.98"', 'APP_VERSION = "10.99"')),
    ("static/js/sw.js", 'const x = 1;\nconst CACHE_VERSION = "v10.99-a";\n'),
    ("CHANGELOG.md", "# Changelog\n\n## 10.99 — December 8, 2026\n\n- New.\n"),
])
def test_manual_version_edits_are_rejected_with_instructions(repo, path, text):
    base = run(repo, "rev-parse", "HEAD")
    commit(repo, "manual bump", {path: text, "changes/x.md": NOTE_A})
    with pytest.raises(ValueError, match="version is assigned when the change reaches main"):
        rn.check(base)


def test_released_notes_cannot_be_rewritten(repo):
    commit(repo, "released", {"changes/old.md": NOTE_A})
    base = run(repo, "rev-parse", "HEAD")
    commit(repo, "rewrite", {"changes/old.md": NOTE_B, "changes/new.md": NOTE_B})
    with pytest.raises(ValueError, match="cannot change"):
        rn.check(base)


def test_unrelated_version_py_edits_keep_the_base(repo):
    merge_pr(repo, "a", {"changes/floor.md": NOTE_A})
    run(repo, "checkout", "-q", "main")
    run(repo, "merge", "-q", "--no-ff", "-m", "Merge a", "a")
    commit(repo, "docstring only", {"version.py": VERSION.replace('"""doc"""', '"""new doc"""'),
                                    "changes/doc.md": "Docs.\n\n- Clearer notes.\n"})
    assert [e["version"] for e in rn.releases()[1]] == ["10.99", "11.00"]
