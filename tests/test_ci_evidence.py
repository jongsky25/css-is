"""Deploy reuses PR test evidence only for the exact code that passed (scripts/ci_evidence.py)."""
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ci_evidence as ce  # noqa: E402

SHA, PREV, HEAD = "a" * 40, "b" * 40, "c" * 40
REPO = "owner/repo"


def run(**over):
    base = dict(id=1, head_sha=HEAD, conclusion="success", event="pull_request",
                path=".github/workflows/ci.yml", head_repository={"full_name": REPO},
                html_url="https://example.invalid/run/1")
    base.update(over)
    return base


def jobs(test="success", required="success"):
    return {"jobs": [
        {"name": "verification / Python 3.11 (normal)", "conclusion": test},
        {"name": "verification / Release metadata", "conclusion": "success"},
        {"name": "verification / Required checks", "conclusion": required}]}


class FakeGitHub(ce.GitHub):
    def __init__(self, runs, job_list=None, pulls=None, queue_runs=()):
        self.repo = REPO
        self.runs, self.jobs, self.queue_runs = runs, job_list or jobs(), list(queue_runs)
        self.pulls = pulls if pulls is not None else [{
            "number": 7, "merged_at": "2026-12-08T00:00:00Z", "base": {"ref": "main"},
            "head": {"sha": HEAD, "repo": {"full_name": REPO}}}]

    def get(self, path):
        if path.startswith("/actions/workflows/ci.yml/runs"):
            return {"workflow_runs": self.queue_runs if "event=merge_group" in path else self.runs}
        if path.startswith("/actions/runs/"):
            return self.jobs
        if path == f"/commits/{SHA}/pulls":
            return self.pulls
        raise AssertionError(path)


@pytest.fixture
def repo_state(monkeypatch):
    state = {"trees": {SHA: "t1", HEAD: "t1"}, "ancestor": True}

    def git(*args):
        if args[0] == "fetch":
            return ""
        assert args[0] == "rev-parse"
        return state["trees"][args[1].split("^")[0]]

    monkeypatch.setattr(ce, "git", git)
    monkeypatch.setattr(ce, "is_ancestor", lambda a, d: state["ancestor"])
    return state


def test_identical_tree_with_passing_pr_run_is_reused(repo_state):
    assert ce.find_evidence(FakeGitHub([run()]), SHA, PREV) == "https://example.invalid/run/1"


def test_passing_merge_queue_run_on_the_exact_commit_is_reused(repo_state):
    gh = FakeGitHub([], pulls=[], queue_runs=[run(head_sha=SHA, event="merge_group")])
    assert ce.find_evidence(gh, SHA, PREV) == "https://example.invalid/run/1"


@pytest.mark.parametrize("change", [
    lambda s, gh: s["trees"].update({HEAD: "different"}),        # code differs from what was tested
    lambda s, gh: s.update(ancestor=False),                     # PR was not built on the previous main
    lambda s, gh: setattr(gh, "runs", []),                      # no passing run
    lambda s, gh: setattr(gh, "runs", [run(conclusion="failure")]),
    lambda s, gh: setattr(gh, "runs", [run(head_repository={"full_name": "fork/repo"})]),
    lambda s, gh: setattr(gh, "runs", [run(path=".github/workflows/other.yml")]),
    lambda s, gh: setattr(gh, "runs", [run(event="push")]),
    lambda s, gh: setattr(gh, "jobs", jobs(test="skipped")),    # suite did not actually run
    lambda s, gh: setattr(gh, "jobs", jobs(required="failure")),
    lambda s, gh: setattr(gh, "jobs", {"jobs": jobs()["jobs"][1:]}),  # no test job at all
    lambda s, gh: gh.pulls[0].update(merged_at=None),
    lambda s, gh: gh.pulls[0]["base"].update(ref="other"),
    lambda s, gh: gh.pulls[0]["head"].update(repo={"full_name": "fork/repo"}),
])
def test_anything_unproven_runs_the_complete_suite(repo_state, change):
    gh = FakeGitHub([run()])
    change(repo_state, gh)
    assert ce.find_evidence(gh, SHA, PREV) is None


def test_malformed_commit_ids_are_refused(repo_state):
    assert ce.find_evidence(FakeGitHub([run()]), "HEAD", PREV) is None


def test_errors_fail_closed(monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_REPOSITORY", REPO)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setattr(sys, "argv", ["ci_evidence.py", "--sha", SHA, "--previous", PREV])
    assert ce.main() == 0
    assert capsys.readouterr().out.splitlines() == ["verified=false", "evidence="]


def test_workflows_reuse_only_on_main_pushes_and_always_keep_metadata_and_audit():
    deploy = yaml.safe_load((ROOT / ".github/workflows/deploy-hf.yml").read_text())
    checks = yaml.safe_load((ROOT / ".github/workflows/release-checks.yml").read_text())
    ci = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    assert deploy["jobs"]["verification"]["with"]["run_suite"] == "${{ needs.evidence.outputs.verified != 'true' }}"
    assert deploy["jobs"]["deploy"]["needs"] == "verification"
    assert 'if [ "$EVENT" = push ]' in deploy["jobs"]["evidence"]["steps"][-1]["run"]
    assert "run_suite" not in ci["jobs"]["verification"]["with"]  # pull requests always run everything
    assert checks[True]["workflow_call"]["inputs"]["run_suite"]["default"] is True
    for job in ("tests", "documents_webkit"):
        assert checks["jobs"][job]["if"] == "inputs.run_suite"
    for job in ("metadata", "dependencies"):
        assert "if" not in checks["jobs"][job]
