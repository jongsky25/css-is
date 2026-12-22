# Release gates — A10 step 4

## Checks implemented in code

`ci.yml` calls the shared `release-checks.yml` workflow for every pull request
and merge group. It uses read-only repository permissions and no production
secrets. It does not use `pull_request_target`.

The shared workflow checks:

- Current hashed dependency locks and vendored PDF.js integrity, plus a strict
  advisory scan of the built container's Python inventory, test/release tooling
  and deployment client. A Python CycloneDX SBOM is retained; the image's runtime
  package versions must match the locked test environment. See [dependency
  maintenance](DEPENDENCIES.md) for scope and artifact limitations.
  The [temporary Pillow review](dependencies/pillow-backport.md) requires
  the verified backported binary, unfiltered scans and upstream tests.
- Python 3.11, with complete test dependencies, Node.js 24, Chromium, and
  the production Tesseract OCR packages.
- The complete suite in normal order. Since 11.00 the shuffled order runs nightly
  instead (`nightly-shuffled.yml`): the whole suite in one shuffled process with a
  new seed each night (the run number, printed in the pytest header), plus metadata,
  the dependency audit and WebKit. A nightly failure does not block merges; fix it
  or reproduce it with `--shuffle-seed=<seed>`. Until 11.00 pull requests also ran
  the shuffled order (seed 311). Since 10.99
  each order runs in six disjoint shards split by test file (`--shard i/6`,
  `scripts/test_shards.py`, weights in `tests/shard_weights.json`); together the
  shards run every test. Shard 1 holds every AI evaluation case and writes the
  complete A22 report. Refresh weights from a CI JUnit report when balance drifts.
- Explicit Documents WebKit accessibility journeys, including keyboard, emulated
  touch and enlarged-text reflow, with standard WebKit/system installation.
- A nonempty JUnit report with no failures, errors, or skipped tests.
- Since 11.06: one new, valid release note `changes/<topic>.md`, and no edit to
  `APP_VERSION`, the changelogs, the service-worker cache version or an already
  released note (`scripts/release_notes.py check`). Parallel pull requests therefore
  never clash on versions. The check also stamps a copy to prove the version main
  would assign is greater than the committed base and that `APP_VERSION`, both
  changelogs and the cache version agree. The deploy job writes that version into
  the uploaded files (`stamp`); each merge adding notes is one release (0.01 step).
  Until 11.05 every pull request raised the version itself.

The final **Required checks** job runs even when prerequisites fail or are skipped
and succeeds only when metadata validation, the dependency audit, Documents WebKit accessibility and the entire
test matrix succeed. Cancelled workflows cannot produce a successful gate.
JUnit results and resolved dependencies are retained as workflow artifacts
for 14 days, including after test failure.

`deploy-hf.yml` runs the same verification on the exact main commit before
the deployment job. Since 10.98, a push to main reuses the pull request's passing
complete suite instead of running it a second time, but only when
`scripts/ci_evidence.py` proves that the main commit has the same Git tree as a
same-repository PR head built on the previous main (or a merge-queue run passed on
the exact commit), and that run's test jobs and **Required checks** succeeded.
Release metadata and the dependency audit still run on every deploy. Manual runs
and any push without that proof run the complete suite. Failed verification prevents the deployment job from
receiving production secrets or running the deployment script. Manual workflow
dispatch uses the same gates, is restricted to main, and compares versions to
the first parent. Push runs compare to the previous main commit.

The pre-deploy database backup, strict live-version guard, and post-deploy
live-version check remain enabled. The manual workflow's backup-bypass input
has been removed. The existing command-line deployment script is not a GitHub
authorization boundary; access to its production credentials must remain
restricted.

Since 11.01 the test session builds the database schema once with the real
`storage.init_db` and copies it into each new, empty test database (about 0.26 s
saved per test), refreshing the three per-database random tokens. Non-empty
databases, open transactions and patched `init_db` dependencies use the real
function; `CSS_TEST_REAL_INIT_DB=1` turns the template off.
`tests/test_schema_template.py` proves a copy equals a real build.

## Repository enforcement requires administrator configuration

Latest live inspection (2026-10-31, 14:37 UTC) confirms ruleset `26274179` is
active for main, with PRs and the correct GitHub Actions gate required, strict
up-to-date branches, no bypasses, resolved review threads, and deletion/force-push
protection. Step 3 is complete. See [live verification evidence](GITHUB_PROTECTION_SETUP.md).
The older implementation-era limitations below are historical; the current live
status is recorded in that document and `SETUP_STATUS.md`.

Workflow files alone cannot prohibit a user from merging a failing pull request.
The current GitHub connector cannot administer branch protection; its protection
read returned HTTP 403, and its ruleset listing was empty. The local GitHub CLI
credential was also unavailable. **Required checks before merge are not yet
enforced by this implementation.**

After this PR's checks have run, a repository administrator must configure
Settings → Rules → Rulesets (or branch protection) for `main`:

1. Require a pull request before merging.
2. Require the check **verification / Required checks** from GitHub Actions.
   Use the exact context displayed on this PR if GitHub presents a different
   reusable-workflow prefix.
3. Require the branch to be up to date before merging, or use a merge queue.
4. Keep the rule active, with no routine bypass, and block force pushes and
   deletion of main.

Do not remove this limitation from the progress record until the repository
rule is confirmed active. Workflow edits can change the deployment gates, so
they must receive the same review as application code.

## Local commands

```bash
python scripts/check_release.py release --base origin/main
python -m pytest tests/test_release_checks.py
python -m pytest --junitxml=results.xml
python scripts/check_release.py junit results.xml
```

The base ref must identify the previous release, not the release being checked.
The JUnit command intentionally fails if Chromium or Node is absent and tests
skip. The metadata checker parses version assignments without executing either
the base or candidate Python file.

## Verification record

- Local regression coverage: 24 gate tests passed; candidate 7.42 metadata passed.
- [PR #345](https://github.com/jongsky25/css-is/pull/345) carries the GitHub checks and their logs.
- The first runner execution exposed missing Tesseract prerequisites (9 OCR failures and 2 OCR skips in the shuffled run); Chromium tests ran successfully. The workflow now installs the production OCR packages before testing.
- CI intentionally rejects skipped tests; missing prerequisites are fixed rather than bypassed. Local Chromium download remains blocked by the workspace policy, so complete browser verification runs on GitHub.
