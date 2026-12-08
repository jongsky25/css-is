"""Find a passing pull-request CI run that already tested the exact main commit's code.

The deploy workflow uses this to skip a second complete test suite. Evidence counts
only when all of these hold; otherwise the deploy runs the complete suite again:

1. A merge-queue CI run passed on this exact commit, or
2. a merged pull request's head commit has the same Git tree as this commit, the
   previous main commit is an ancestor of that head (so the PR's test merge equalled
   the head), and a same-repository pull-request CI run on that head passed, with its
   test jobs and "Required checks" job all successful.

Standard library only. Prints "verified=true|false" and "evidence=<url>" lines for
$GITHUB_OUTPUT. Any error means no evidence (fail closed to the complete suite).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request

CI_WORKFLOW = ".github/workflows/ci.yml"
REQUIRED_JOB = "verification / Required checks"
TEST_JOB_PREFIX = "verification / Python 3.11"
SHA = re.compile(r"[0-9a-f]{40}")


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def is_ancestor(ancestor: str, descendant: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, descendant]).returncode == 0


class GitHub:
    def __init__(self, repo: str, token: str, api: str = "https://api.github.com"):
        self.repo, self.token, self.base = repo, token, api.rstrip("/")

    def get(self, path: str):
        request = urllib.request.Request(f"{self.base}/repos/{self.repo}{path}", headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)


def passing_run(gh: GitHub, head_sha: str, event: str):
    """Return the URL of a passing same-repository CI run of this event on head_sha."""
    runs = gh.get(f"/actions/workflows/ci.yml/runs?head_sha={head_sha}&event={event}"
                  "&status=success&per_page=20")["workflow_runs"]
    for run in runs:
        if (run.get("head_sha") != head_sha or run.get("conclusion") != "success"
                or run.get("event") != event or not str(run.get("path", "")).startswith(CI_WORKFLOW)
                or (run.get("head_repository") or {}).get("full_name") != gh.repo):
            continue
        jobs = gh.get(f"/actions/runs/{int(run['id'])}/jobs?per_page=50")["jobs"]
        tests = [j for j in jobs if j["name"].startswith(TEST_JOB_PREFIX)]
        required = [j for j in jobs if j["name"] == REQUIRED_JOB]
        if (len(tests) >= 1 and len(required) == 1
                and all(j.get("conclusion") == "success" for j in tests + required)):
            return run["html_url"]
    return None


def find_evidence(gh: GitHub, sha: str, previous: str):
    if not SHA.fullmatch(sha) or not SHA.fullmatch(previous):
        return None
    url = passing_run(gh, sha, "merge_group")
    if url:
        return url
    tree = git("rev-parse", f"{sha}^{{tree}}")
    for pr in gh.get(f"/commits/{sha}/pulls"):
        head = pr["head"]["sha"]
        if not (pr.get("merged_at") and pr["base"]["ref"] == "main" and SHA.fullmatch(head)
                and pr["head"]["repo"] and pr["head"]["repo"]["full_name"] == gh.repo):
            continue
        git("fetch", "--quiet", "--no-tags", "origin", f"+refs/pull/{int(pr['number'])}/head")
        if git("rev-parse", f"{head}^{{tree}}") != tree or not is_ancestor(previous, head):
            continue
        url = passing_run(gh, head, "pull_request")
        if url:
            return url
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sha", required=True, help="Main commit being deployed")
    parser.add_argument("--previous", required=True, help="Main commit before this push")
    args = parser.parse_args()
    try:
        gh = GitHub(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"],
                    os.environ.get("GITHUB_API_URL", "https://api.github.com"))
        url = find_evidence(gh, args.sha, args.previous)
    except Exception as error:  # fail closed: run the complete suite
        print(f"No reusable evidence ({type(error).__name__}); running the complete suite.", file=sys.stderr)
        url = None
    print(f"verified={'true' if url else 'false'}")
    print(f"evidence={url or ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
