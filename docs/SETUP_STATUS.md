## Combined review batches — December 24, 2026

The 35 open UX and search reviews were combined into three pull requests, each
keeping the original commits and release notes. The owner asked for all three
to be released, one at a time, in this order:

1. [#1006](https://github.com/jongsky25/css-is/pull/1006), search, wellness and
   work arrangements (#990 to #1000). Merged at `3e95e320`;
   [deployed](https://github.com/jongsky25/css-is/actions/runs/51510860440) as 13.29
   after a verified backup.
2. [#1005](https://github.com/jongsky25/css-is/pull/1005), conference room and
   meals (#970 to #994 except #990). Merged at `0ce56197`;
   [deployment](https://github.com/jongsky25/css-is/actions/runs/51517112003) started.
3. [#1004](https://github.com/jongsky25/css-is/pull/1004), home, navigation and
   calendar (#939 to #968). Merge once its checks pass and batch 2 is live.

Batch 3 also fixes layouts that broke with wider system fonts or enlarged text:
the calendar subscription heading, the phone header beside the larger bell, and
the nickname Save button beside Feedback. Next, confirm the live version after
each deployment. No physical phone review is recorded for these batches.

## Live pickleball rally review and playtesting — December 23, 2026

[PR #998](https://github.com/jongsky25/css-is/pull/998) merged at
`6793ee39`. The [automatic deployment](https://github.com/jongsky25/css-is/actions/runs/51370778418)
verified a fresh backup and 13.20 on the sign-in page. The public service
and database health checks both passed.

The next phase is on `review/pickleball-rally-review` at implementation
`4826b02e`. See [the review, phone captures and four-player checklist](OFFICE_GYM_PLAN.md#rally-review-and-a-private-playtest).
Shot coach now shows recent rally endings and game-level receiving
opportunities to participants. A separate seven-day playtest is opt-in,
browser-only and removable. It has no effect on scoring, XP or invitations.

All ten new cases passed locally with isolated data. Checks cover both
phone modes, Classic calls, partner rotations, zero turns, reconnects,
time limits, duplicate events and clearing. JavaScript syntax, Python
compilation, vendor files, lock inputs, whitespace and release note checks
passed. The version dry run showed 13.21. See the branch PR for wider test
results and CI. Next, run a voluntary phone playtest with four people.
No shared preview, production release or real player feedback for this
phase. Synthetic results cannot establish a change in retention.

## Private pickleball play times and account records — December 23, 2026

[PR #996](https://github.com/jongsky25/css-is/pull/996) merged at
`afe28eb9`. Its [automatic deployment](https://github.com/jongsky25/css-is/actions/runs/51354986083)
verified a fresh backup and the live 13.19 sign-in version. Public health
checks confirmed the service and database were healthy.

The next PvP phase is on `review/pickleball-private-play`, implementation
`91c5a427`. See [the guide and captures](OFFICE_GYM_PLAN.md#private-play-time-and-account-records).
Private time windows show an overlap only when both players choose each
other in the same mode. Optional account records start with future results.
Local history, account records and play times have separate deletion controls.

All 134 selected tests passed in an isolated run. These include 1v1 and 2v2
on separate browser sessions, expiry, deletion, reconnects, deployment
packaging, database initialization and both languages. Lock inputs, vendor
files, JS syntax, Python compilation, whitespace and the release note passed.
The dry run showed 13.20. See the branch PR for CI on the review head.
Next, try overlapping times and check sync and deletion on physical phones.
No physical phone review, shared preview or production release for this phase.

## Weekly pickleball goals and finding a fourth — December 23, 2026

[PR #993](https://github.com/jongsky25/css-is/pull/993) merged at
`39774c94`. The [automatic deployment](https://github.com/jongsky25/css-is/actions/runs/51340440347)
passed its backup gate and verified 13.18. The public sign-in version
and service and database health checks agreed.

Phase 6 is on `review/pickleball-return-visits` at `e90979d6`.
See the [rules and phone captures](OFFICE_GYM_PLAN.md#weekly-pickleball-goals-and-finding-a-fourth).
Weekly rivalry scores and partner covers live in existing browser records.
Finding a replacement keeps the proposed positions, leaves the court
available while waiting and asks everyone to confirm again.

Across isolated development runs, 78 pickleball tests passed, including
the Clutch decider, Monday rollover, fourth-seat timeout and Classic
lineup on simulated phones. CI caught a missing Filipino announcement.
After adding it, all 24 tour and announcement tests passed locally.
JavaScript syntax, Python compilation, vendor files, lock inputs,
whitespace and the release note passed. The dry run showed 13.19.
See [PR #996](https://github.com/jongsky25/css-is/pull/996) for CI.
Next, try a weekly decider and a replacement on physical phones.
No shared preview or production release for phase 6. Availability windows
and cross-device records with deletion controls remain separate follow-ups.

## Live pickleball phases 5A and 5B — December 23, 2026

[PR #988](https://github.com/jongsky25/css-is/pull/988) landed on main
at `7304ee7d`. The new review branch `review/pickleball-match-realism`
holds implementation `696eddc9`. See the [Classic rules and phone
captures](OFFICE_GYM_PLAN.md#classic-11-and-match-presentation-phases-5a-and-5b).
Classic 11 is optional for both singles and doubles. Quick matches keep
rally scoring. Net and out faults apply only to Classic.

Across isolated development runs, 124 distinct focused tests passed.
Three existing timing-sensitive browser cases missed a return on the
first runs. All three passed alongside the nine new cases in the final
sequential run without changing their timing windows. The release note,
lock fingerprints, vendor files, Python compilation, JavaScript syntax
and whitespace checks passed. The version dry run showed 13.18.

Next, check CI on the review head and try a doubles side out, a close
singles finish and a replay on phones. No physical-device review, shared
preview, production data or production release for these phases.

## Live pickleball tactical play — December 23, 2026

The first three PvP phases landed in [13.15](https://github.com/jongsky25/css-is/actions/runs/51228587682).
The next review is `review/pickleball-tactical-play`, implementation
`8aed7482` based on `b15ce301`. It adds optional serve placement,
third-shot drops and one-exchange doubles calls. See the
[controls and phone captures](OFFICE_GYM_PLAN.md#live-tactical-play-phases-4a-and-4b).

During development 101 distinct focused checks passed across isolated
runs, including 22 new cases. The first phone test stopped its clock
before contact. Advancing it through contact fixed the test. No live
accounts were used. The release note, lock fingerprints, Python compilation,
JavaScript syntax and whitespace checks passed. Full CI runs on the PR.

Next, try one automatic and one called rally with four people on phones.
Check whether everyone understands the switch before the opponent hits.
No physical-device acceptance, shared preview or production release yet.

## Office Search wording and preview bundle — December 23, 2026

[PR #990](https://github.com/jongsky25/css-is/pull/990) on
`feat/search-review-recovery` recognizes more English, Filipino and
Taglish requests. Unknown words still prevent a shortcut. The runtime
bundle now includes `search_lookups.py`, which was missing in preview
and import checks. All 18 setup and preview checks and four bundle tests
passed locally.

In the [known-query retest](../evaluations/search/README.md#retest-of-49-navigation-misses)
all 49 selected searches ranked first on mobile, desktop and Full results.
Both 300-query sets scored 293 on each interface. After the targeted
replays, the latest set reached 295. The older set stayed at 293.
The initial search suite passed 99 checks. A later deadline change failed
an ambiguity check. After narrowing it, all 59 checks in the final
focused run passed, including the replays and restricted records.

Next, check PR validation and use an independent set to measure the
98% goal. These results used isolated synthetic fixtures and Chromium.
No physical phone acceptance, merge or deployment in this round.

## Office Search independent evaluation — December 23, 2026

[PR #990](https://github.com/jongsky25/css-is/pull/990) remains open on
`feat/search-review-recovery`. The [independent comparison](../evaluations/search/README.md#independent-comparison)
used 300 new synthetic phrases, separate from a 300-case retest. First
links improved from 79 to 196 on both mobile and desktop and from 81 to 198
on Full results. The target remains 294. The retest scored 293/300.
No staff data or AI answer service was used.

Implementation `1230d241` added conversational matching, scoped record
lookups, spelling suggestions and personal claim deadlines. A follow-up
at `a895f0bb` restored a supplies shortcut. All 49 follow-up checks
passed, including permissions, ambiguous requests and calendar boundaries.
The targeted replay scored 23/24 per interface. The first-run scores
above include the original regression.

Next, review the remaining wording gaps. Consider labeled suggestions
for near matches that preserve ownership, date and other qualifiers.
Use another independent set for the next first-run estimate. Check CI
before merging. No production release or physical phone test in this round.

## Office Search review and recovery — December 23, 2026

[PR #985](https://github.com/jongsky25/css-is/pull/985) merged as `b15ce301`
and [deployed 13.16](https://github.com/jongsky25/css-is/actions/runs/51243746800).
[PR #990](https://github.com/jongsky25/css-is/pull/990) on
`feat/search-review-recovery` adds dated personal document
steps, a weekday schedule, spelling tie handling, empty search recovery and
a category-only download in Admin → UX Insights. The three known misses
now rank first, including the newly filtered destination for review today.

The [300-query comparison](../evaluations/search/README.md#round-12-with-300-new-queries)
scored 250/300 on mobile and 251/300 in Full results before the follow-up
in `36730bc7`. Neither met the 98% goal. This was a seeded synthetic sample.
Preserve the first attempts separately from regression results. Local
checks covered phone navigation, permissions, date boundaries, individual
step deadlines, the half-month schedule boundary and the admin download. The 300 familiar
requests scored 298/300 after fixes on both interfaces. A desktop Chromium
Control+K retest matched every mobile first link and target rank. Two
Linux WebKit checks passed. The old overdue browser journey now uses the
deadline menu and still checks the legacy return URL and keyboard path.

Closed 16 superseded search drafts while retaining the branches. [PR #934](https://github.com/jongsky25/css-is/pull/934)
explicitly replaced #929–933. The commits for #938, #940, #942, #944, #946,
#948, #950, #952, #954, #957 and #958 are in main through
[PR #963](https://github.com/jongsky25/css-is/pull/963).

Next, verify CI on the current branch and review before any release.
An independently authored staff sample, a physical phone check and the
aggregate staff results are outstanding. No staff export was available.
Use the category counts for a dated version window to prioritize common
empty searches. Keep individual queries and identifiers out of Git.
## Live pickleball phase 3 — December 22, 2026

Branch `review/pickleball-partner-history` at implementation `94b84e07`
builds on [Phase 2](https://github.com/jongsky25/css-is/pull/969)
and [Phase 1](https://github.com/jongsky25/css-is/pull/966).
[Rules and phone captures](OFFICE_GYM_PLAN.md#live-rivalries-and-doubles-partners)
cover singles rally stars, local partner records, team milestones and
opt-in invitations. No XP or power changes.

67 distinct targeted tests passed in isolated runs. These included
Chromium phone layouts, partner invitations, account isolation, data
persistence, doubles with a spectator, Round Robin, the room rules and
English and Filipino news checks. Python compilation, JavaScript syntax,
release note and whitespace checks passed. No physical phone playtest,
full release suite, shared preview, merge or deployment.

Next, review the three phases together with four players. Try switching
partners and returning to a previous pair, then check whether the record
and stars make another voluntary game more appealing. Retarget this
branch after Phase 2 lands.

## Office Search follow-up — December 23, 2026

[PR #981](https://github.com/jongsky25/css-is/pull/981) merged as `ca35dbb1`
and [deployed 13.14](https://github.com/jongsky25/css-is/actions/runs/51216707044).
[PR #985](https://github.com/jongsky25/css-is/pull/985) on
`feat/office-search-round-ten` uses that release as the search baseline.
The three earlier misses now rank first. [Two new synthetic sets](../evaluations/search/README.md#two-comparisons-on-200-new-queries-each)
scored 189/200 and 187/200 on both interfaces before follow-up changes.
Both fell short of 98%. After fixes, the same sets scored 200/200 and
199/200. These retests measure known cases. Local tests covered both
interfaces, 12 ambiguous queries, restricted links, deadlines, telemetry
and Linux WebKit. Physical phone testing is outstanding.

The latest matcher at `c3d41e82` leaves requests for paperwork needing
review today in ordinary search because My next steps has no such filter.
Check CI on the review branch before a merge decision. No production
release is authorized for this round. The next evaluation needs independent
phrasing and aggregate category counts from Admin → UX Insights. No staff
export was available during development. Keep private queries out of Git.

## Office Search accuracy review — December 22, 2026

[Release #976](https://github.com/jongsky25/css-is/pull/976) merged as
`06aba4ac` and [deployed 13.11](https://github.com/jongsky25/css-is/actions/runs/51125577913).
That commit is the fixed baseline for the search comparison. The subsequent
Office Gym merges through `9ebe4f69` left search unchanged.

[Search PR #981](https://github.com/jongsky25/css-is/pull/981) on
`feat/search-round-seven` resolves the ten earlier misses. The
[three fresh evaluations](../evaluations/search/README.md#seventh-through-ninth-comparisons-with-fresh-phrases)
scored 90, 93 and 97 first choices per 100 phrases on both interfaces.
The final implementation at `b46337a6` preceded the final 100 queries in
`6d043e10`. The earlier 300 queries from rounds six through eight all rank
first on retest. Preserve the original measurements. Future work can use
the three remaining wellness, document review and roster phrases for
development, with a new set for validation.

Local checks covered the touch-enabled Chromium palette, Full results,
profile choices, navigation, access probes and WebKit. A WebKit profile
navigation timed out during concurrent tests and passed on rerun with
the original timeout. The examples are synthetic. Check GitHub CI on the
review head before merging. Production and shared preview deployment
require separate instructions. The Pillow retirement plan is unchanged.

The first PR run reported a new pypdf advisory. The [dependency
repair](DEPENDENCIES.md#pypdf-audit-repair-december-22-2026) updates only
pypdf to 7.4.2. Validate the complete workflow on the updated commit.

## Live pickleball phase 2 — December 22, 2026

Branch `review/pickleball-live-footwork` builds on
[Phase 1](https://github.com/jongsky25/css-is/pull/966) at `432f40c1`.
Implementation `fa58389e` adds diagonal singles serves, recovery after
wide shots, a separate rally pace, soft resets and replay and coaching cues.
See the [phone captures and rules](OFFICE_GYM_PLAN.md#live-footwork-and-ball-flight).

78 distinct Office Gym tests passed across isolated runs, including 80
scripted exchanges inside the prediction test. Chromium timing checks
needed reruns. The single-game doubles test steps each receiver's clock
to check partner coverage, spectator cues and the next return. Showdown
and Round Robin exercise multiple courts concurrently. JavaScript syntax,
release note and whitespace checks passed. No physical phone playtest,
published preview, full release suite, merge or deployment.

Next, review both phases together on phones. Compare a balanced drive
with a wide stretch, try a dink to recover and check the four-player
rematch. Retarget Phase 2 to main after Phase 1 lands.

## Office Search follow-up — December 22, 2026

[Release #963](https://github.com/jongsky25/css-is/pull/963) merged as
`73403bc1` and [deployed 13.10](https://github.com/jongsky25/css-is/actions/runs/51106413447)
with a verified backup, the expected login version and healthy application
and database checks. The daily Pillow monitor is active again. Replace
the backport when the fixed stable wheel arrives, following the
[retirement checklist](dependencies/pillow-backport.md). Its temporary
release policy expires January 9, 2027 UTC.

Branch `feat/search-round-five` is a separate review against that release.
[Two fresh comparisons](../evaluations/search/README.md#sixth-comparison-with-fresh-phrases)
used the same baseline. Both interfaces improved from 68 to 84 on round
five and 70 to 90 on round six. The 18 previous misses and the 16
round-five follow-ups now all rank first. Preserve the original scores.
The next evaluation should use new wording after investigating the nine
missing links and the profile that ranked second in round six.

Local checks cover the actual mobile palette, Full results, WebKit quick
selection, scope restrictions, authorization probes, spelling and navigation.
Check GitHub CI on the exact PR head. Leave production and the shared
preview unchanged pending an explicit release or preview request.

## Expedited Pillow backport review — December 22, 2026

[Combined release #963](https://github.com/jongsky25/css-is/pull/963),
`release/office-search`. The owner requested a security backport and policy
review to release before January 2. The [decision and retirement checklist](dependencies/pillow-backport.md)
supersede the earlier wait for a PyPI release. The stock wheel failed the
new check. The pinned Docker builder and local compiler produced identical
patched ImageMath bytes and all 26 upstream tests passed. Local strict
audits retained one matching finding for runtime and test, verified all
72 shared packages and found no advisories in the 32 tools or 18 deploy
packages. The metadata dry run assigned 13.10.

Use the exact candidate's GitHub checks to determine readiness. Require
verified backport evidence, all tests and the normal protected merge.
Do not merge component PRs separately. Verify main's independent audit,
backup, deployment, live version and health. Keep the shared preview
unchanged. Replace the backport with the official fixed release promptly.

## Fourth search comparison and release investigation — December 22, 2026

[PR #963](https://github.com/jongsky25/css-is/pull/963) on
`release/office-search` is the combined release. The owner wants to
update production as soon as it passes the existing checks.

[Round four](../evaluations/search/README.md#fourth-comparison-with-fresh-phrases)
recovered all 14 third-round misses. On 100 new queries each interface
improved from 66 to 82 first choices. No query lost rank or failed an
access probe. The previous 577 cases now have 575 first choices on each
interface. Keep the fresh score separate from these development results.

Commit `d95cfc7a` corrects the deployment list. The previous release
candidate imported `search_intents.py` but omitted it from the files
staged for both production and private preview. Check the staged bundle
and runtime imports on every future change adding a module.

The runtime import check passed. The repeat run with seed 928 reproduced
all 200 fourth-round ranks and first choices. See the PR for staged login,
browser tests and the dependency audit on the latest commit. The shared
preview and production were not updated.

### Earlier release options

The [Pillow maintainer](https://github.com/python-pillow/Pillow/issues/10276#issuecomment-7944031911)
confirmed that the ImageMath fix is included in the upcoming 13.1.0.
No earlier fixed release was on PyPI on December 22. Two isolated
experiments used the tests from the [verified upstream patch](https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08).

- Applied the patch to the PyPI 13.0.0 source and rebuilt only the
  affected module in an isolated copy. All 26 upstream ImageMath tests
  passed. The unmodified strict audit still flagged the installed
  13.0.0 version for CVE-2026-137940.
- Verified the December 20 Python 3.11 Linux x86-64 development wheel
  against the SHA-256 published by the maintainer-linked
  [nightly channel](https://anaconda.org/channels/scientific-python-nightly-wheels/packages/pillow/overview).
  All 26 tests passed. Strict pip-audit rejected 13.1.0.dev0 because
  that version had no PyPI audit coverage.

Neither experiment changed the app's dependencies, CI workflow or
production. If a patch ships early, follow the [locked update procedure](DEPENDENCIES.md#install-and-update)
immediately. Verify the clean installed inventories and all required
checks for #963 before merging. Verify the backup, live version, deployment
and health afterward. Do not merge earlier component PRs separately.
Keep the shared preview unchanged unless the owner requests a refresh.

## Search concepts and release readiness — December 22, 2026

[PR #963](https://github.com/jongsky25/css-is/pull/963) on
`release/office-search` remains the combined release for main. Commit
`6d80bcdf` adds [deterministic shortcuts](TYPO_TOLERANT_SEARCH.md#combining-actions-and-subjects)
for 21 authorized pages. Mobile and Full results use the same vocabulary.
The new rules act only on recognized concepts. No AI calls are needed.

In the [third comparison](../evaluations/search/README.md#third-comparison-with-new-wording),
`dc31805a` froze 100 new synthetic queries before scoring. First choices
increased from 22 to 86 on mobile and 25 to 86 on Full results. The
natural-language subset scored 76/90. No rank dropped or access probe
failed. These examples were authored after implementation with knowledge
of the app. There was no staff panel or physical phone test.

The previous 100 improved to 98 first choices on both interfaces. The
other 377 examples remained first. Keep the 14 new misses visible. Review
ways to recognize different verb forms, connecting words and ownership
without dropping names, dates or other qualifiers. Use new independent
phrases to assess further changes.

The isolated accuracy tests passed with seed 311. All 150 quick selection
examples passed in touch-enabled Chromium. See the PR for the latest
browser checks, repeat run and CI results. The shared preview and
production are unchanged.

### Pillow release check

The [audit on 1823dfd0](https://github.com/jongsky25/css-is/actions/runs/51053945850/job/157632835557)
reported [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
in Pillow 13.0.0. As of December 22, the advisory covers versions through
13.0.0 and lists no fixed version. [PyPI](https://pypi.org/project/pillow/)
still offers 13.0.0 as the latest release. The
[upstream fix](https://github.com/python-pillow/Pillow/pull/10641) has been
merged. The [13.1.0 milestone](https://github.com/python-pillow/Pillow/milestone/67)
is dated January 2, 2027. Verify the actual release and audit before relying
on that date or version.

OCR, document images and reports use Pillow directly. Matplotlib,
python-pptx and ReportLab also require it. Removing the direct pin leaves
a transitive dependency. Older releases remain affected. A local build from
source lacks the published distribution and strict PyPI audit coverage used
by this repository.

When a patched stable Python 3.11 wheel is available, follow the
[locked update procedure](DEPENDENCIES.md#install-and-update), review both
runtime and test locks, and rerun the installed-inventory audit and required
checks on the combined PR. If the advisory is withdrawn, verify with a fresh
audit. Merge only the reviewed head into current main after checks pass.
Verify backup, deployment, version and health. Keep component PRs separate
from the release process and leave the shared preview unchanged.

## Daily work search and a second independent evaluation — December 22, 2026

[PR #963](https://github.com/jongsky25/css-is/pull/963) on
`release/office-search` remains the combined release for main. Commit
`1eb0b6d3` covers daily work questions, compound surnames and spelling
suggestions. All 377 earlier examples now rank first on both interfaces.
These are regression checks.

For the [second independent comparison](../evaluations/search/README.md#second-independent-comparison),
`93a9225e` fixed 100 new queries and targets. On these queries mobile
improved from 21 to 30 first choices and Full results from 23 to 32.
Neither met 85. No rank dropped. Both missed the same 67 destinations,
and mobile offered Ask first for 59 of them. The access probes passed.
No AI calls, production data or physical phones were used.

All 69 distinct targeted checks passed locally with seed 311, including
the four Linux WebKit journeys on rerun. The first WebKit invocation
needed the workspace browser path. One profile lookup then timed out
during concurrent testing and passed on rerun with the same timeout.
Release note, version dry run, lock inputs, vendor integrity and AI
evaluation contract checks passed. Full CI is separate.

For further search work, prioritize finding pages from varied wording
before changing sort order. Evaluate any new approach on another unseen
set. Keep the 100 observed cases as regression evidence.

The required [dependency audit](https://github.com/jongsky25/css-is/actions/runs/51048682442/job/157615240010)
on the preceding PR head flagged Pillow 13.0.0, still the latest release
when checked. Follow the [locked dependency procedure](DEPENDENCIES.md)
once a fixed release is available. Verify current main, the PR head and
all required checks before the authorized merge. Verify automatic backup,
deployment, version and health afterward. Do not merge component PRs
separately or change the shared preview.

## Document and expense search follow-up — December 22, 2026

[PR #963](https://github.com/jongsky25/css-is/pull/963) targets main from
`release/office-search`. The user requested the combined search release
once checks pass. This includes the previous mobile candidate #937 and
analytics work. Do not separately merge the older component PRs.

Commit `2efc28fa` covers the 14 missed [document and expense searches](TYPO_TOLERANT_SEARCH.md#questions-about-documents-and-expenses).
The [follow-up](../evaluations/search/README.md#document-and-expense-follow-up)
recovered all 14 in Full results without changing the frozen evaluation
or its original scores. Commit `5e4e9766` adds 12 more navigation examples
and exercises the original Ask option and qualified searches. Both
targeted WebKit journeys passed. No physical phone test. Release metadata,
dependency fingerprints, vendor integrity and AI evaluation contract passed.

The [initial PR audit](https://github.com/jongsky25/css-is/actions/runs/51046850521/job/157608690871)
flagged Pillow 13.0.0. The [upstream advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
references a source fix, but PyPI has no patched distribution yet.
Use the [locked dependency procedure](DEPENDENCIES.md) once a fixed
wheel ships. Verify the latest PR head, checks and main base before merging.
Keep audit and deployment safeguards in place, then verify the backup,
deployment, live version and health. Leave the shared preview unchanged.

## Fresh search evaluation and main release request — December 22, 2026

The user requested an independent evaluation and a merge into main.
Branch `release/office-search` combines the search work through
[#958](https://github.com/jongsky25/css-is/pull/958) (`4c16cec7`, including
[#961](https://github.com/jongsky25/css-is/pull/961)) with the new evaluation.
The first parent is main at `079ba9d4`. The application matches the tested
candidate. The earlier draft handoffs below are historical.

[Fresh results](../evaluations/search/README.md#fresh-comparison-against-main)
show 17 → 65 first-place links out of 104 on each interface. There were
35 missing targets, four lower ranks and no regressions. The queries and
links were frozen in `1be5def4` before testing. Both versions passed the
five isolated checks, including access probes. No physical phone or staff
panel was used. These synthetic results do not estimate live usage.

The deployment gate remains in force. The local scan of the 72-package
runtime inventory still finds [Pillow 13.0.0](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
(CVE-2026-137940). PyPI and the advisory listed no fixed release. No
dependency, audit or deployment safeguard was changed. Check the combined
PR against the current main before merging. If still blocked, follow the
[locked dependency procedure](DEPENDENCIES.md) when a fixed wheel ships,
rerun all required checks, merge the combined release once and verify
backup, deployment, version and health. Avoid releasing the older component
PRs again. Keep the shared preview unchanged.

Next search work should address the 14 missed document and expense
requests and test compound surnames. Preserve this set as a regression
check and use separate phrases for the next independent evaluation.

## Profile photos, announcements and staff search — December 22, 2026

Branch `feat/search-office-and-directory` builds on [#958](https://github.com/jongsky25/css-is/pull/958)
at `23fd23b3`. Commit `1a2828b1` adds [photo and announcement requests](TYPO_TOLERANT_SEARCH.md#profile-photos-and-office-announcements)
and [surname searches](TYPO_TOLERANT_SEARCH.md#choosing-a-profile). When
both visible links show the same full name, Staff profile comes before CSS
ratings. The surname shortcut uses the last word of the name. Access,
status privacy and AI routing stay unchanged.

In the [comparison](../evaluations/search/README.md#profile-photos-announcements-and-staff-search),
both interfaces gained nine first-place results (95 → 104 out of 104).
All 273 synthetic queries across four sets now rank the expected link
first. The examples guided development and do not measure live success.

Commit `ea4a0dc6` covers additional phrases, hidden reports, different names
sharing a surname, document references and both profile destinations.
All 11 benchmark tests, 39 profile, navigation, rule and category checks
and two Linux WebKit tests passed without skips. Checked the report at
320, 390 and 1280 pixels, documentation links, whitespace, release note
and AI evaluation contract. No physical phone test.

Next, collect fresh phrases and fix intended links before measuring search
again. Include compound surnames, ambiguous names and competing record
and page matches. Keep this branch in draft until #958 lands and recheck
against main. Shared preview remains on #937. No production release authorized.

## Document tracking, travel claims and work schedules — December 22, 2026

Branch `feat/search-tracking-travel-schedules` builds on [#957](https://github.com/jongsky25/css-is/pull/957)
at `68a40f16`. Commit `0704915a` recognizes [complete requests for four pages](TYPO_TOLERANT_SEARCH.md#document-tracking-travel-claims-and-work-schedules).
Document searches open the register, travel expenses lead to personal
claims, and schedule searches distinguish viewing an arrangement from
filing one. Existing permissions, record matching and AI routing stay intact.

In the [comparison](../evaluations/search/README.md#document-tracking-travel-claims-and-work-schedules),
both interfaces gained 14 first-place links (81 → 95 out of 104).
They recovered all 13 targeted misses and put the register ahead of a tour
for “Search ng dokumento”. No target lost rank across 273 synthetic queries.
These examples helped shape the matcher. They do not measure live usage.

Commit `4450409c` adds 12 navigation examples, scope and qualifier checks,
and a phone journey. All 11 benchmark tests, 31 navigation, category and
rule tests and two Linux WebKit tests passed without skips. Checked the
comparison at 320, 390 and 1280 pixels, documentation links, whitespace,
release note and AI evaluation contract. No physical phone test.

Next, address the six remaining misses for profile pictures and office
announcements. Three colleague lookups still rank the directory link
second. Use fresh wording for an independent assessment. Keep this branch
in draft until #957 lands and recheck against main. The shared preview
stays on #937. No production release authorized.

## Reports, attendance and booking search — December 22, 2026

Branch `feat/search-reports-attendance-bookings` builds on [#954](https://github.com/jongsky25/css-is/pull/954)
at `46a9a1db`. Commit `c0be9655` recognizes [requests for eleven destinations](TYPO_TOLERANT_SEARCH.md#reports-attendance-and-bookings)
in English, Filipino and Taglish. Full results favors page titles when
match strength is equal. No changes to AI routing, access or record lookup.

In the [comparison](../evaluations/search/README.md#eleven-page-comparison),
both interfaces went from 48 to 81 first-place results out of 104. All 39
in the three areas ranked first. All 112 original examples and 24 everyday
page requests stayed first. The 33 additional examples went from three to
33 first-place links. These synthetic examples guided development.

All 11 benchmark tests and 30 navigation, category and rule tests passed.
WebKit initially captured a previous response. A Chromium rerun tapped
Search before the dialog initialized and opened the native search form.
Commits `3717dc02` and `88b9d06b` make the tests wait for the exact query
and dialog readiness. All four affected journeys passed on both Chromium
and Linux WebKit after these changes. No physical phone test.
Checked the comparison at 320, 390 and 1280 pixels, documentation links,
whitespace, release note and AI evaluation contract.

Next, address the document register, travel claims and work arrangements
(13 of the 19 remaining misses). Use new examples for independent testing.
Keep the branch in draft until #954 lands and recheck against main. The
shared preview stays on #937. No production release authorized.

## Multilingual search for four pages — December 22, 2026

Branch `feat/search-multilingual-pages` builds on [#952](https://github.com/jongsky25/css-is/pull/952)
at `b64583db`. Commit `4ca5ce4f` adds [complete phrase patterns](TYPO_TOLERANT_SEARCH.md#finding-everyday-pages)
for document actions, shared work, the calendar and supplies. Personal
records retain literal matching, and spelling suggestions stay labeled.
No AI routing, access or telemetry changes.

The [comparison](../evaluations/search/README.md#four-page-comparison) shows
24 → 48 first-place links out of 104 on mobile and Full results. Each page
gained six. The 112 development examples stayed first. The additional 24
requests saved in `5d270da8` before implementation improved from zero to
24 first-place links. These examples guided development. No measured rank
fell.

All nine benchmark tests, 43 navigation, category and spelling checks,
and two Linux WebKit journeys passed. The report was checked at 320, 390
and 1280 pixels. No physical phone test. JavaScript syntax, documentation
links, release note, whitespace and AI evaluation contract checks passed.

Next, address the remaining 12 Reports misses, then Attendance and Bookings.
Use new phrases for an independent evaluation. Keep this branch in draft
until #952 lands and recheck against main. The shared preview stays on
#937. No production release authorized.

## Unfamiliar search phrases — December 22, 2026

Branch `test/search-unseen-phrases` from [#950](https://github.com/jongsky25/css-is/pull/950)
at `f81fd18f`. Commit `15a1b942` froze the [104 new examples](../evaluations/search/holdout.csv)
and their target links before testing. Commit `eb3912d0` added observed ranks,
separate reports and regression checks. No application code or original
benchmark cases changed.

On the [new phrases](../evaluations/search/README.md#independent-phrase-check)
each interface ranked 24 targets first and six second. The same 74 were
absent from both. Only 11 of the 84 matched English, Filipino and Taglish
phrases surfaced the target. All 13 claim and name lookups found it. The
original 112 still ranked first on both interfaces. The sets differ in
difficulty. Actual staff search frequency is unknown.

The repeated run reproduced all 208 new ranks and first choices. The control
matched the 224 results from #950. All seven distinct tests passed across
the isolated runs with no skips. Checked the interactive comparison in
Chromium at 320, 390 and 1280 pixels. No physical phone test. Diff, links,
release note and AI evaluation contract checks passed.

Next, improve multilingual page matching for document actions, shared work,
calendar and supplies. Those four targets accounted for 24 misses. Preserve
record matching and access checks, and use a fresh set for future independent
testing. Keep the evaluation in draft until #950 lands, then recheck against
main. The shared preview stays on #937. No production release authorized.

## Roster and conference room search — December 22, 2026

Branch `fix/search-question-pages` builds on [#948](https://github.com/jongsky25/css-is/pull/948)
at `1a4dda0d`. Commit `6f0c55da` adds [exact question phrases](TYPO_TOLERANT_SEARCH.md#roster-and-conference-room-questions)
for the daily roster and conference room schedule. Ask stays available with
the original text. Questions specifying tomorrow or a time keep Ask first.
No AI routing, permission, booking or telemetry changes.

The [fixed benchmark](../evaluations/search/README.md#roster-and-room-questions)
improved from 110 to 112 first results on mobile and held at 112 in Full
results. All 30 selected checks passed without skips. These included three
accuracy tests, 25 navigation, rule and assistant tests, and two Linux
WebKit journeys. Chromium and WebKit covered 55 immediate selections and
the new keyboard flow. Verified the comparison at 320, 390 and 1280 pixels.
No physical phone test. Diff, release note, link and AI contract checks passed.

Next, evaluate unfamiliar synthetic phrasings separately from the 112
development examples. Keep this branch in draft until #948 lands and
recheck against main. The shared preview is reserved for #937. No
production release authorized for this change.

## To-do list search — December 22, 2026

Branch `fix/search-todo-list` builds on [#946](https://github.com/jongsky25/css-is/pull/946)
at `7ecb602a`. Commit `9c37a31c` reuses the existing page spelling rules
for [My work](TYPO_TOLERANT_SEARCH.md#opening-a-page-by-name). “My to-do list”,
“my to do list” and “my todo list” open Shared work → Needs my action.
Record matching, permissions, Ask and telemetry are unchanged.

On the [112 fixed queries](../evaluations/search/README.md#to-do-list-comparison),
mobile improved from 109 to 110 first results and Full results from 111 to
112. All targets appeared in the top two. Only the to-do list changed rank.
The three accuracy checks and 15 navigation and category checks passed.
The phone test passed again in Chromium and Linux WebKit with an explicit
check for the active work tab. All 50 navigation phrases passed. Verified
the comparison at widths of 320, 390 and 1280 pixels. No physical phone
test. Release note, AI contract, documentation links and diff checks passed.

Next, review whether the two mobile questions that lead with Ask should
offer the relevant page first. Keep this fix in draft until #946 lands,
then recheck against main. The shared preview remains reserved for #937.
No production release authorized for this change.

## Staff profiles and CSS ratings — December 22, 2026

Branch `feat/search-profile-choices` builds on [#944](https://github.com/jongsky25/css-is/pull/944)
at `c2840911`. Commit `86f2fb62` adds [Choose a profile](TYPO_TOLERANT_SEARCH.md#choosing-a-profile)
to the search button and Full results. Exact name matches show the staff
directory link before CSS ratings. The links stay separate for people who
share a name. The report permission check now runs before pagination.
A visible report without ratings explains the empty result. No changes to
telemetry fields, AI integration or directory status permissions.

The [same 112 synthetic queries](../evaluations/search/README.md#exact-name-comparison)
put the intended destination first 109 times on mobile, up from 107, and
111 times in Full results, up from 109. Only the two exact staff names
changed rank. Both interfaces still miss “my to-do list”. Two questions
still put Ask first on mobile.

The shuffled search, colleague status and reporting run passed 173 tests
(seed 246). All nine Linux WebKit journeys passed. The 390 × 844 browser
test opened both destinations for a rated colleague. The benchmark matched
the earlier run across all 224 ranks and first links. Verified the comparison
report at widths from 320 to 1280 pixels. No physical phone test. JavaScript
syntax, release note, documentation links, whitespace and AI evaluation
contract checks passed.

Next, address the remaining “my to-do list” miss with a navigation test.
Review question handling separately. Keep this branch in draft until #944
lands and recheck against main. The shared preview remains reserved for
#937. This change has no production approval.

## Filipino and Taglish search — December 22, 2026

Branch `feat/search-filipino` from [#942](https://github.com/jongsky25/css-is/pull/942)
at `3c135dcd`. Commit `85b0053e` adds [page phrases and polite commands](TYPO_TOLERANT_SEARCH.md#filipino-and-taglish-commands)
within the existing scope and permission filters. Date and balance queries
open relevant pages. The general calendar link does not preselect tomorrow.
No AI, record access or telemetry changes.

The [benchmark comparison](../evaluations/search/README.md#filipino-and-taglish-navigation-comparison)
uses the original 112 queries and expected destinations. Mobile first place
increased from 96 to 107, and Full results from 98 to 109. All 37 Filipino
and mixed examples now select the intended page first. No measured rank
fell. This is a curated regression set that guided the changes.

The final benchmark, navigation and Home run passed 16 tests. Both selected
WebKit journeys passed, including all 44 immediate Enter examples. The
shuffled regression run passed 55 tests. All 224 benchmark ranks and first
choices were identical after adding extra booking, meal, wellness and AWA
spellings. Verified the interactive comparison on Chromium from 320 to
1280 pixels. No physical phone test. Syntax, release note, whitespace and
AI evaluation contract checks passed.

Next, review the new phrases with staff. Keep this change in draft and
verify it against main after #942 lands. The mobile release #937 is the
only approved search release. Its Pillow dependency blocker remains open.
The shared preview is reserved for mobile review. No production change.

## Search accuracy baseline — December 22, 2026

Branch `test/search-accuracy` from [#940](https://github.com/jongsky25/css-is/pull/940)
at `f56043a6`. Commit `cff7209f` adds the [112-query benchmark](../evaluations/search/README.md)
and a per-query regression check. It uses a synthetic staff viewer and does
not change production search, telemetry or AI behavior.

Mobile put the intended destination first for 96 queries and Full results
for 98. Both put 100 in the top three. The same 12 targets were absent on
both interfaces. Mixed English and Filipino accounted for nine of those
misses. These examples are deliberately selected and have no usage weights.

The first run and the shuffled run reproduced all 224 ranks. Seven focused
tests passed with shuffle seed 311, including four additional access probes
per interface. No AI requests were made. The report command, release note,
AI evaluation contract and whitespace checks passed. No physical phone review
or deployment. The shared preview remains reserved for mobile review.

Next, improve direct phrasing such as “pending docs ko” and “mag request ng
supplies” on a review branch and measure changes against this baseline.
Treat date and balance questions separately. Keep #937 as the only authorized
search release. Its dependency blocker still applies. After #940 lands,
retarget this benchmark draft and verify checks against the updated base.

## Search release checks and page navigation — December 22, 2026

Both [mobile CI](https://github.com/jongsky25/css-is/actions/runs/50953101834)
and [analytics CI](https://github.com/jongsky25/css-is/actions/runs/50953541030)
passed metadata, six Python shards and WebKit. The dependency audit failed,
which also failed Required checks. A fresh local audit used the actual #937
image inventory. All 72 runtime package versions matched the test environment.
Pillow 13.0.0 was the only finding in the runtime and 88-package test inventories.
The 18 deployment and 32 tool packages passed. Lock fingerprints and the vendored
libraries passed. No patched wheel was available on PyPI. No lock or gate changed.

[Mobile #937](https://github.com/jongsky25/css-is/pull/937) retains release approval.
Check for a fixed Pillow release, update locks and rerun all gates before merging.
Verify backup, deployment, version and health. Then retarget
[analytics #938](https://github.com/jongsky25/css-is/pull/938) to main for separate review.
Keep the shared preview on the earlier mobile commit until that review is complete.

On `feat/search-page-intent` from #938 at `cc0e6eab`, commit `603da5fa`
recognizes [complete page commands](TYPO_TOLERANT_SEARCH.md#opening-a-page-by-name).
Of twelve deliberately chosen navigation phrases, quick Enter selected the
expected page in one case before the change and all twelve afterward.
Full results improved from two to twelve Best matches. These are synthetic
regression examples. They do not measure staff behavior. No AI service,
permission change, production data or new telemetry is involved.

The initial search run passed 152 of 153 cases. After fixing the Ask ordering,
all 24 cases in a shuffled navigation run passed, including that failure and
a new check for a record tied with a page title. Seven Linux WebKit journeys
passed. There were 161 distinct passing cases across runs. JavaScript syntax,
diff, release-note and AI evaluation contract checks passed. No physical
phone was used.

Keep this change in draft. After #938 lands, retarget it to main and check
the updated base. On a phone, try “Who is onsite?” and “Open my tasks”.
Check that Enter opens the intended screen and that Ask remains available
for the question. The draft has no production release approval.

## Mobile search release blocked by the dependency audit — December 22, 2026

The user authorized merging [#937](https://github.com/jongsky25/css-is/pull/937).
It is ready for review at `d4d16315` after integrating Home #936 from
`079ba9d4`. Release metadata passed. The [candidate audit](https://github.com/jongsky25/css-is/actions/runs/50953101834/job/157297077401),
[main deployment audit](https://github.com/jongsky25/css-is/actions/runs/50952985416/job/157296926436)
and [analytics audit](https://github.com/jongsky25/css-is/actions/runs/50948330930/job/157281243299)
each found the same advisory in Pillow 13.0.0. GitHub blocks the mobile merge.
Production was healthy at 13.08 (`2789f87b`) with database health OK.

[Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
covers versions through 13.0.0. PyPI had no newer release at verification.
When a fixed distribution is available, follow the [locked update procedure](DEPENDENCIES.md),
check runtime and test parity, and rerun the full release gates. After they pass,
merge #937 and verify backup, deployment, live version and health. Keep
[analytics #938](https://github.com/jongsky25/css-is/pull/938) separate.
Retarget that draft to main after #937 merges and verify its own checks.
The private preview remains on the earlier mobile commit for phone review.

## Office Connect search review — December 22, 2026

Production remains at 13.08 from #934. [Mobile search #937](https://github.com/jongsky25/css-is/pull/937)
on `fix/search-mobile-results` at `676075a2` passed all ten [CI jobs](https://github.com/jongsky25/css-is/actions/runs/50858023884).
The [private preview](https://huggingface.co/spaces/equityinhealth/office-connect-preview)
now serves that commit with synthetic data. Verified the source commit, private
visibility, running state, readiness, preview header and banner. Anonymous
requests to the login and health pages returned 404.

The separate `feat/search-outcomes` branch builds on #937. Commit `e88e5c76`
adds [search outcome counts](TYPO_TOLERANT_SEARCH.md#measuring-search-outcomes)
to Admin → UX Insights and the JSON and Markdown handoffs. It counts empty
views by category and selections by result type. Search words and result
identifiers are excluded from these new metrics. Ordinary telemetry account,
session and retention rules still apply. The shared preview stays on #937.

The focused run passed 242 cases. Its one skipped opt-in Home test then
passed separately at mobile and desktop sizes with the browser fixture
enabled. All six Linux WebKit journeys passed with shuffle seed 311.
Chromium and WebKit recorded the same three choices and two empty views
in the synthetic test. JavaScript syntax, release-note validation, a dry
run of version stamping and the AI evaluation contract passed. Check
GitHub CI on the actual draft head before release.
## UX review 3 — Home → Team, December 22, 2026

Branch `ux/home-team` from `079ba9d4`, implementation `69b5c679`.
[Phone and desktop comparison](design/home-team.pdf) uses synthetic people,
requests and events. Page 6 shows Christmas, New Year and Halloween.

Today shows the existing day schedule. On a wide screen, approvers see
decisions and a separate filing reminder beside it. Staff see This week
beside the roster. Small teams still show names immediately. Larger teams
have keyboard and touch controls for each group. The scope, approval
permissions and schedule links are unchanged. Me and Team share the same
compact greeting, tabs, shortcuts and companion window. Seasonal artwork
and high contrast override the window. The Calendar tab keeps its own layout.

Local checks covered 165 Home, calendar, appearance, wellness and arrangement
cases plus 31 tour checks. The first run passed 164 of 165. The profile
costume refresh test timed out twice in the workspace, at different outfit
changes. The unchanged test then passed in clean temporary copies of both
main and Team. All 31 tour checks passed. Chromium screenshots covered
320–1366 pixels, including all three seasonal themes. No physical phone test.
Release note, lock fingerprint and whitespace checks passed.

Review Team before merging. The dependency gate below also applies to Team.
Next proposed feature is navigation, taking the merged search changes into account.

## UX review 2 — Home → Me, December 21, 2026

Review branch `ux/home-me` from `9b0c0730`. Implementation `ddeccd61`.
[Phone and desktop comparison](design/home-me.pdf) uses synthetic staff data.
The Me tab separates actions from updates and waiting rows. Team's personal
count excludes pending requests and updates, and still leaves out team approvals.
Me retains the existing status links, companion, request steps, shortcuts and
keyboard-operated week. Wide screens show the planner beside the inbox.

158 isolated Home, navigation, calendar, wellness and arrangement checks passed,
including Chromium at widths from 320 to 1366 pixels. Release note and whitespace
checks passed. Local WebKit could not start due to missing system libraries.
No physical phone test. The owner requested merge. [PR #936](https://github.com/jongsky25/css-is/pull/936)
passed all ten checks and merged at `079ba9d4` on December 22. The subsequent
[deployment audit](https://github.com/jongsky25/css-is/actions/runs/50952985416/job/157296926436)
blocked the release. The public sign-in page still served v13.08. The locked
audit tool reproduced one finding in the installed test environment, Pillow
13.0.0 [CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9).
At review time PyPI had no newer version and the advisory listed no fix.
When a fixed build is available, update the input, regenerate the hashed
locks per [DEPENDENCIES.md](DEPENDENCIES.md) and run the full gates before
release. No dependency exceptions were added.

## UX review 4 — Navigation, December 22, 2026

Branch `ux/navigation` from `079ba9d4`, implementation `e10e57db`.
[Phone and desktop comparison](design/navigation.pdf) uses synthetic staff
and administrator accounts. This review is independent of
[Home → Team](https://github.com/jongsky25/css-is/pull/939) and
[mobile search results](https://github.com/jongsky25/css-is/pull/937).
The existing Pillow advisory still blocks the release gate.

The drawer now covers widths through 1024 pixels. Home and Calendar open
directly. CSS and AWA have expanded names. Help and tours and Display settings
open in the scrolling area, with the profile and logout controls pinned below.
At 390 pixels the original menu needed 684 pixels for its 342-pixel panel.
The new panel fits in 358 pixels with no sideways scrolling. Desktop groups
with seven or more visible links use two columns. The admin header fit one
row at 1280 pixels. Group permissions, search and the More tools rules
are unchanged.

Local isolated runs passed 41 search, tour and menu checks, 78 Home,
accessibility, tour and capture checks, and eight checks after the final
narrow layout adjustment. These runs overlap. Four browser checks also
passed with Team and navigation together in a temporary checkout. Chromium
covered widths from 320 to 1600 pixels. No physical phone test or release.
JavaScript syntax, whitespace, release note and lock fingerprint checks passed.
Next, review the comparison and refine navigation before merging.
The next proposed feature is the notification bell and its list of updates.

## UX review 1 — Staff sign-in, December 21, 2026

Branch `ux/staff-sign-in` from `afbf1dd1`. See the [before and after mockups](design/staff-sign-in.pdf).
The `/login` template uses the shared public settings and theme tokens, with
a shared office illustration of the cream rabbit, tabby cat and golden owl.
The user chose the Office Connect world direction. The public page selects one
WebP on render using office time (day from 05:00 until 18:00). It uses public
holiday decorations for October 31, December 1–30 and December 31–January 7.
These are calendar defaults independent of signed-in appearance schedules.
The first administrator sees the eight-character rule before submitting.
Authentication, permissions, redirects and survey forms are unchanged.

The isolated cloud test command covered `test_login_layout`, `test_auth_rbac`,
`test_shared_accessibility` and `test_browser_security_ux` (112 checks), plus
a temporary screenshot capture (one check). Chromium used synthetic data.
[PR #935](https://github.com/jongsky25/css-is/pull/935) passed the full
[required CI checks](https://github.com/jongsky25/css-is/actions/runs/50843288660)
and [avatar acceptance](https://github.com/jongsky25/css-is/actions/runs/50843288671).
The owner requested merge. Merged at `9b0c0730`. The guarded
[13.07 deployment](https://github.com/jongsky25/css-is/actions/runs/50847917965)
passed through diagnostics. No physical phone test.

## Office Connect search 13.08 and phone follow-up — December 21, 2026

[Search #934](https://github.com/jongsky25/css-is/pull/934) merged on the
owner's instruction at `2789f87b`. This incorporates all six phases. Keep
drafts #929–#933 as history and avoid releasing their changes again.
[Final CI](https://github.com/jongsky25/css-is/actions/runs/50848714307)
passed all ten jobs on `8deb20d5`, including 12,251 tests and 52 WebKit
checks with no skips. The local shuffle passed 255 cases with seed 311.

The [13.08 deployment](https://github.com/jongsky25/css-is/actions/runs/50856444556)
reused the matching Git tree, verified a fresh snapshot and deployed code
only. The Space reported RUNNING. The build manifest identified the full
merge commit. The login version, release note, Search script and public
app/database health checks passed. A bounded startup log sample showed
restore and snapshot service startup. All three worker diagnostic observations
reported 13.08 and the expected commit. No manual data or configuration
changes were made.

### Mobile full results

An isolated touch walkthrough on the merged tree passed in three emulated
profiles (iPhone SE, iPhone 13 and Pixel 5). It covered opening a claim,
going back, changing category and recovering from a miss without an AI
request. At 320 × 568 the category links pushed the first claim below the
initial viewport. On another phone the feedback button covered its label.

`fix/search-mobile-results` at `5ca184e3` moves the choices into a Category
disclosure on phones and places Send feedback after results. Desktop keeps
the category links visible. The [search guide](TYPO_TOLERANT_SEARCH.md)
describes the expected behavior. See the branch's draft for verification.

Next, check the first result and category changes on a physical phone.
Emulation does not cover the real soft keyboard or VoiceOver. The mobile
follow-up awaits review and separate release approval. The shared preview
was left unchanged.

## UX review 5 — Notification bell, December 22, 2026

Branch `ux/notifications` from `079ba9d4`, implementation `da81bf26`.
[Phone and desktop comparison](design/notifications.pdf) uses synthetic
approver and staff data. The shared bell on Home and signed-in survey pages
groups existing links under To review and Updates by destination. Counts
are sums supplied by the existing providers. Zero-count shortcuts stay
available separately. Opening or closing the panel leaves read state intact.
No changes to permissions, notification delivery or data queries.

On a 390 px phone the panel now uses 374 px across, up from 250 px. Long
lists scroll below a fixed heading and 44 px close button. The native
disclosure and links still work without JavaScript. At large text sizes
the current desktop navigation can wrap to two lines. The panel accounts
for the actual header height. Navigation is a separate review in
[PR #941](https://github.com/jongsky25/css-is/pull/941).

Four notification tests and 159 related regression checks passed locally.
Eight overlapping browser and grouping checks passed in a temporary checkout
combining Notifications, Navigation and Team. The first combined run flagged
a passive telemetry request. The test now permits only that endpoint for
writes. Chromium covered phone, desktop, contrast, dark mode and large type.
No physical phone test. JavaScript syntax, lock fingerprints, release note
and whitespace checks passed.

Next, review the comparison and refine the bell before merging. The Pillow
advisory blocking the Team and Navigation branches remains open. The
next proposed feature is the Calendar tab on Home.

## Release history and Telegram verification — December 21, 2026

[Documents #752](https://github.com/jongsky25/css-is/pull/752) merged at
`431b009e` after all ten checks passed. The [13.05 deployment](https://github.com/jongsky25/css-is/actions/runs/50740624711)
passed through diagnostics. The staff study still needs participant consent.

The maintenance branch `docs/telegram-t4-4-pilot` carries the updated
[hosted acceptance guide](TELEGRAM_HOSTED_PILOT.md) and historical corrections
from #646, #650, #653, #672 and #687. The November 4 decision cancelled the
isolated pilot. Keep T4.4 open until the agreed hosted cases have evidence.
No messaging, configuration change or staff session is part of this release.

## UX review 6 — Home → Calendar, December 22, 2026

[Draft #945](https://github.com/jongsky25/css-is/pull/945) on `ux/home-calendar`
from `079ba9d4`. Implementation `56b83a01`, test expectations `38749189`.
[Phone and desktop comparison](design/home-calendar.pdf) uses a synthetic
staff account. The five layouts share one visible row on phones. Date arrows
sit beside Add and More. The date range precedes search, scope and filters.
“All visible” is the existing default scope on Home. The standalone calendar
keeps its original labels and toolbar. Agenda times open linked events and
travel claim links still open the filing form. No permission or query changes.

Chromium captures cover all five layouts and empty search at 320 px with
large text and high contrast, 390 px in light and dark, and 1366 px in light.
The first isolated suite passed 273 checks and failed four assertions about
the renamed scope and the operation ID in the travel form redirect. After
updating those expectations all 53 focused checks, including those four,
passed on the branch and again with the pending Team,
Navigation and Notifications branches combined locally. Release note,
dependency lock and whitespace checks passed. [CI for 38749189](https://github.com/jongsky25/css-is/actions/runs/50976680759)
failed the runtime dependency audit and timed out clicking in the separate
WebKit garden reception test (`tests/browser_beach_webkit.py`). Pillow 13.0.0 remains pinned with no listed fix for
[GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9).
No physical phone check, shared preview update, merge or deployment.
Next, review Calendar and consider event creation and Quick add together.

## Documents 5.3 — December 21, 2026

[Daily Gauntlet #923](https://github.com/jongsky25/css-is/pull/923) merged
at `52c4d5b9`. Its [13.04 deployment](https://github.com/jongsky25/css-is/actions/runs/50736625583)
passed, including diagnostics. [#909](https://github.com/jongsky25/css-is/pull/909)
already includes #899 and #906.

[Documents #752](https://github.com/jongsky25/css-is/pull/752) on
`claude/epic-feynman-6xp4dj` makes the note optional only when acknowledging
an assigned contribution. A blank note preserves the previous text. The
For me card and record page still require notes for later updates.
All 12 focused route and walkthrough checks passed locally. The [staff study](DOCUMENTS_STAFF_STUDY.md) remains a rehearsal only.
Check the release and deployment before continuing with the remaining queue.

## UX review 7 — Calendar event creation and Quick Add, December 22, 2026

Review branch `ux/calendar-create` from `079ba9d4`. Implementation `d02c15b8`
with focus refinements `89505a44` and `a3817efb`. The [phone and desktop
comparison](design/calendar-create.pdf) uses a synthetic staff account.
Quick Add keeps its header and actions in view as the fields scroll. The
audience has a full line. A people-only draft with no participants opens
the full form at people search. Cancelling clears the previous end-time
override and any outstanding overlap checks. The shared add/edit form
groups event details, schedule, location and people. No permission changes.

Chromium captures cover 320, 390, 768 and 1366 px, with dark and high
contrast examples. Layout probes on rendered forms passed at 19 widths
in two text sizes. The first 200-test run passed 198. Two focus checks
failed for a validation error and concurrent changes. Both passed after
adding native focus to the messages. Four browser checks passed with
pending Team, Navigation, Notifications and Home Calendar changes combined
locally. Release note, dependency lock, JavaScript syntax and diff checks
passed. No physical phone test, shared preview update, merge or deployment.
Next, review event creation. The proposed following feature is the event
details sheet and full event page.

## Daily Gauntlet — December 20, 2026

[Mastery Gauntlet #922](https://github.com/jongsky25/css-is/pull/922)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50587193310)
on 8ec28586 and merged as a35422a6 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50589044765)
verified a fresh live backup and version 12.96. Post-deployment
diagnostics passed.

Branch `review/pickleball-daily-gauntlet` adds
[Daily Gauntlet and phone screenshots](OFFICE_GYM_PLAN.md#daily-gauntlet-phase-63)
in 2801b589. In Shot mastery, choose Daily Gauntlet to face
the same seven shots and lanes as everyone else. The order
changes at office midnight. Finishing all seven balls extends
the streak once per day. Retries can improve the day's best
score. The account stores both in this browser. The shuffled
Gauntlet retains its best and exclusive All-Rounder crest.
Includes one release note and English and Filipino announcements.

All 118 selected regression tests, 26 related gameplay checks
and 85 shuffled tests (seed 922) passed without skips. Selections
overlap. Starlette reported a test client deprecation warning.
Eight additional Chromium and WebKit checks covered both
Gauntlets at nine emulated phone sizes each, day changes and
competing tabs. Verified all 5,040 shot orders, identical retries,
year rollover, skipped days, account switching, invalid records
and blocked storage. JUnit, release metadata, dependency locks,
vendor, AI contract, four JavaScript syntax checks, ten screenshot
links and diff checks passed.

The owner authorized implementing and merging the remaining work one
item at a time. [Daily Gauntlet #923](https://github.com/jongsky25/css-is/pull/923)
now includes main through `1ac838f0`, including the iPhone silent mode fix.
Check CI and the guarded deployment before continuing. Physical iPhone
audio and control verification remains outstanding.

## UX review 8 — Calendar event details and preview, December 22, 2026

Review branch `ux/calendar-details` from `079ba9d4`, implementation
`64b7d832`. The [before and after comparison](design/calendar-details.pdf)
covers phone and desktop with synthetic events. Both views put the title,
time, location and meeting actions together. On a wide page, people,
visibility and notes sit beside the schedule. The preview retains its
accessible name and link to the full page. Copy uses the browser clipboard
when available. The meeting URL stays visible for manual copying.

203 isolated calendar and meeting tests passed, plus a new Chromium check
for narrow screens, long meeting URLs and simulated clipboard success and
denial. The rendered summary, long title and full page passed layout checks
at 19 widths with normal and large text after the panel finished opening.
The sample meeting's Join action moved from 1039 to 347 px from the top at
320 px with large text. Release note, dependency lock, JavaScript syntax
and whitespace checks passed.

Three browser checks passed with pending Team, Navigation, Notifications,
Home Calendar and event creation changes combined locally. The suites
reported the existing Starlette TestClient deprecation warning. No physical
phone test, shared preview change, merge or deployment. Team CI still
reports failure. Review this draft before merging. The next proposed
feature is Calendar documents and meeting notices.

## Gym audio recovery — December 20, 2026

Branch `review/pickleball-audio-recovery`, implementation `69fb8b95`, based
on `11a8092c`. Simulated delayed audio startup dropped Test mix, and a
frozen Web Audio clock left Sound on visible. The [gym audio guide](OFFICE_GYM_PLAN.md)
describes the bounded preview, foreground resume and recovery on a gesture.

All 16 selected gym tests passed across runs. One repeat caught a timing
assumption in the mixer test. A short smash can finish between automated
taps, so the overlap assertion now starts two previews in one JavaScript
task. The final three targeted checks passed. JavaScript syntax, release
note and diff checks passed. Isolated Chromium and WebKit 26.5 tests
measured the mixed signal after a delayed start and frozen clock recovery,
and through ten suspend/resume cycles per engine using Competitive with
music on. Both discarded an expired sample and recovered a stuck resume.

Next, check Test mix and paddle hits on a physical iPhone after locking
and unlocking, switching apps and changing audio outputs. Tests cannot
verify the physical speaker or identify the phone's actual cause. The owner authorized merging #927. The integration with #926 retains
the indoor echo and clears it on preview restart or dismissal.

## UX review 9 — Calendar documents and meeting notices, December 22, 2026

Review branch `ux/calendar-documents` from `079ba9d4`, implementation
`3ba23a66`. The [before and after comparison](design/calendar-documents.pdf)
uses synthetic meetings. The shortcut goes to the meeting email when the
notice is needed and the viewer can send. Unused document suggestions fold
under Other documents. Explicit choices and registered records stay visible.
Review excludes extra addresses already listed as participants and blocks
empty recipient lists. Editing an address or agenda invalidates the review.
The server routes, permissions and final send action are unchanged.

The first isolated suite passed 227 of 228 checks. The missing Suggested
label was restored and its test passed in a 12-check follow-up, including
the notice and calendar workspace browser tests. The review and expanded
forms passed Chromium layout probes at 23 widths in two text sizes. The
390 px sample Documents section went from 3,143 to 1,752 px tall with
unused suggestions folded. Release note, dependency lock, JavaScript
syntax and whitespace checks passed.

Four browser checks passed with all six pending UX branches combined
locally, including the missing organizer name check. The suites reported
a Starlette TestClient deprecation warning. No live notices, physical
phone test, shared preview change, merge or deployment. The Event Details
PR passed all Python groups and WebKit on GitHub but failed the dependency
audit. Review this draft before merging. The next proposed feature is the
standalone Office calendar toolbar, date navigation and list view.

## Indoor pickleball sound

Branch `feature/pickleball-indoor-pop` adds the hollow paddle pop and
stereo gym echo in `6110d471`. [PR #926](https://github.com/jongsky25/css-is/pull/926)
targets main at `11a8092c`. The owner requested implementation and merge.
Use **Sound settings → Test mix** to compare the smash with the short
bounce. The [gym sound guide](OFFICE_GYM_PLAN.md#sound-and-vibration) describes the mix.

An eight-shot Chromium render peaked at 0.57. A new browser test checks
stereo decay, bounces, pause, mute and leaving the court. The phone mixer
test now restarts playback twice in one browser task because the emulated
second tap arrived after the hit and bounce ended. All 14 targeted tests
passed across the two runs, including the corrected phone test.
Local WebKit lacks system libraries. Check the required CI results before
merging and verify the guarded deployment afterwards.

## UX review 10 — Office calendar toolbar, dates and list, December 22, 2026

Branch `ux/office-calendar` from `079ba9d4`, implementation `c78f2924`.
The [phone and desktop comparison](design/office-calendar.pdf) uses
synthetic events. All five layouts share a phone row. A native date or
month picker preserves active filters. List search still covers a year,
and clearing it returns to the selected date. Full titles wrap, event
times open the linked item and travel claims keep their own links.
The design is scoped to the standalone calendar. Home retains its
existing controls and scope rules.

Chromium checks covered 27 widths with normal and large text, plus light,
dark and high contrast captures. The first day started at 284 px on a
390 px phone, down from 309 px. The original suite passed 222 checks.
One setup error due to temporary disk space passed in a fresh run. Five
of six browser checks passed initially. The remaining test passed after
targeting the visible status dropdown and waiting for automatic filtering
to be enabled. It verified that a date survives filtering, searching and
clearing the search. The month picker also worked with scripting disabled.

The same test passed on rerun with seven pending UX branches combined,
bringing the combined browser total to four passes. The tests reported
a Starlette TestClient deprecation warning. Release note, lock inputs,
JavaScript syntax and whitespace checks passed. No physical phone test,
shared preview update, merge or deployment. The prior Calendar documents
PR failed its GitHub dependency audit. Review the comparison before
merging. Next proposed feature is Calendar People and Timeline.

## Pickleball crowd reactions — December 20, 2026

[Adaptive music #924](https://github.com/jongsky25/css-is/pull/924)
passed all ten [CI checks](https://github.com/jongsky25/css-is/actions/runs/50596033515)
on `512bde3e` and merged as `aa2110c7` on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50598124777)
reused the tested tree, verified a fresh backup and confirmed live version
12.98. Post-deployment diagnostics passed.

Branch `feature/pickleball-crowd-reactions` adds [crowd reactions](OFFICE_GYM_PLAN.md#crowd-reactions)
in `fa85b28a`. Listen for a rising cheer on a clutch save, two swells
at 2–2 and three claps on the third straight point. A score jump or a
change of game interrupts the run. The Crowd slider can silence all
three while keeping paddle sounds.

All 29 distinct tests across overlapping runs of 23, 10 and 4 passed
without skips. Two additional live match checks on emulated phones
in Chromium and WebKit confirmed that each player and the spectator
heard one streak cue, pitched lower for the losing side. Both browsers
rendered the 15-second sample without clipping. JUnit, JavaScript
syntax, release note, version dry run and diff checks passed.
The full suite was not run locally for this change.

Next, review draft CI and listen on phone speakers and headphones.
The crowd change remains separate from the live release.

## UX review 11 — Calendar People and Timeline, December 22, 2026

Branch `ux/calendar-people` from `079ba9d4`. Implementation `95135240`.
The [before and after comparison](design/calendar-people.pdf) shows synthetic
accounts and events at phone and desktop sizes. The Home tab and Office calendar
use the same person selector. Shared items stay visible. People gives locations
a separate line above events and labels planned locations. Timeline defaults to
By week through 960 pixels and Grid on wider screens. The choice and person
filter apply to the current page. Grid keeps per-person Quick Add and remains
available without JavaScript. Both layouts place overflow on the correct date.

179 targeted calendar checks and two Chromium journeys passed with isolated data.
Screenshots cover 320, 390, 768 and 1366 pixels, including dark mode, high contrast
and large text. Release note, lock inputs, JavaScript syntax and whitespace passed.
The earlier UX branches from Team through Office calendar combined cleanly in
a temporary checkout. All three combined browser checks passed.
No physical phone test or hosted preview. No merge or deployment for this feature.
Next, review the comparison. The next proposed feature is Calendar Week and Month.

## Adaptive pickleball music — December 20, 2026

[Pickleball sound and impact #919](https://github.com/jongsky25/css-is/pull/919)
merged as `baa5abec` on the owner's instruction. The first CI run
timed out in the seasonal beach check. That check and eleven gym
tests passed locally after integrating main through `a35422a6` and
refreshing the game script URL. All ten [CI checks](https://github.com/jongsky25/css-is/actions/runs/50593655684)
passed on `b798ca99`. The [deployment](https://github.com/jongsky25/css-is/actions/runs/50595392430)
reused the same tested tree, verified a fresh live backup and
confirmed version 12.97. Post-deployment diagnostics passed.

Branch `feature/pickleball-adaptive-music` adds [adaptive rally music](OFFICE_GYM_PLAN.md#adaptive-rally-music)
in `491e09a1`. Turn on Music in Sound settings. Drums join at five shots
and a second melody at ten. Both enter before a match-point serve.
Includes a release note and English and Filipino announcements.

All 42 distinct tests across two overlapping runs (18 and 30) passed
without skips. Two further browser checks in Chromium and WebKit
covered the volume slider, match point with effects muted, pause,
resume, tab visibility and leaving play. The mixer fit six emulated
screen sizes per browser. Both browsers rendered a 32-second rally
and music-only sample without clipping. JUnit, JavaScript syntax,
release note, version dry run, screenshot links and diff checks passed.
The full suite was not run locally for the music change.

The adaptive music release is recorded above.

## UX review 12 — Calendar Week and Month, December 22, 2026

Branch `ux/calendar-week-month` from `079ba9d4`. Implementation `1c4a50ee`.
The [before and after comparison](design/calendar-week-month.pdf) shows the
shared Week and Month views with synthetic staff data. Week has day shortcuts
on phones and switches between the hour grid and full list. Month previews all
filtered events for the selected day below the compact grid. Date links still
open List without scripts. The desktop month retains its Quick Add links.
Selecting a date updates Add, Quick Add and the date in the filter form.

153 targeted calendar tests passed, plus a new visibility test and 14 Chromium
checks. The holiday label test passed again after the accessibility refinement.
The nine pending UX branches from Team through People and Timeline combined
cleanly in an isolated checkout. All six combined checks passed.
JavaScript syntax, dependency lock inputs, release note and whitespace passed.
The comparison covers light, dark, high contrast and larger text. No physical
phone testing, hosted preview, merge or deployment. Review the comparison next.
The next proposed feature is Calendar Birthdays.

## Mastery Gauntlet — December 20, 2026

[Shot Mastery #921](https://github.com/jongsky25/css-is/pull/921)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50584381116)
on 1a5c46c4 and merged as 093a8e73 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50586176241)
verified a fresh live backup and version 12.95. Post-deployment
diagnostics passed.

Branch `review/pickleball-mastery-gauntlet` adds
[Mastery Gauntlet and phone screenshots](OFFICE_GYM_PLAN.md#mastery-gauntlet-phase-62)
in 5045e618. Choose Gauntlet in Shot mastery for one of each
shot in shuffled order at Match pace. Review all seven grades
and retry to beat your personal best. A perfect run unlocks the
All-Rounder court crest. The record stays with this account in
this browser. Runs leave XP, five-shot training totals, adaptive
paces and individual shot crests unchanged. Includes one release
note and English and Filipino announcements.

All 108 selected regression tests, 26 related gameplay checks
and 75 shuffled tests (seed 921) passed without skips. Selections
overlap. Starlette reported a test client deprecation warning.
Two additional checks covered nine emulated phone sizes per
browser in Chromium and WebKit. Verified scoring, reshuffling,
first and repeat wins, pause, stop, storage fallback, reload and
account switching. JUnit, release metadata, dependency locks,
vendor, AI contract, three JavaScript syntax checks, ten
screenshot links and diff checks passed.

Next, review draft CI and try the controls on physical phones.
The shared preview is unchanged. Merging the Gauntlet needs
separate authorization.

## Shot Mastery — December 20, 2026

[Adaptive Training #920](https://github.com/jongsky25/css-is/pull/920)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50577749079)
on 4e2b9714 and merged as 4ee40dc1 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50583269568)
verified a fresh live backup and version 12.94. Post-deployment
diagnostics passed.

Branch `review/pickleball-shot-mastery` adds
[Shot Mastery and phone screenshots](OFFICE_GYM_PLAN.md#shot-mastery-phase-61)
in b5b0e163. In Training history, tap Mastery to select any
of seven shot types. Four Perfect hits in one focused five-ball
set earn Bronze at Easy, Silver at Match or Gold at Fast. All
five at Fast also unlock that shot's court crest. The highest
badge and equipped crest stay with this account in this browser.
Existing records keep their scores and paces. Awards start with
new drills because past summaries lack the pace played. Includes
one release note and English and Filipino announcements.

All 106 selected regression tests, 26 related checks and 73
shuffled tests (seed 920) passed without skips. Runs overlap.
Starlette reported a test client deprecation warning. Two
additional checks covered nine emulated phone sizes per browser
in Chromium and WebKit. Verified badge thresholds, duplicate
wins, all seven crests, equipment changes, reload, account
isolation and storage fallback. JUnit, release metadata,
dependency locks, vendor, AI contract, two JavaScript syntax
checks, ten screenshot links and diff checks passed.

Next, review draft CI and try the controls on physical phones.
The shared preview is unchanged. Merging Shot Mastery needs
separate authorization.

## UX review 13 — Calendar Birthdays, December 22, 2026

Branch `ux/calendar-birthdays` from `079ba9d4`. Implementation `341b12e1`.
The [before and after comparison](design/calendar-birthdays.pdf) uses synthetic
staff and birthdays. The list keeps section groups by default and offers
date order. The current month highlights everyone celebrating today or on
the next shared date. Both views use the existing visibility rules. Month
navigation and birthday links carry the calendar year. The printout includes
the selected month, year and total and omits controls and feedback.

206 targeted tests passed. A Chromium interaction test and a temporary
screenshot check also passed. The ten pending branches from Team through
Week and Month combined cleanly in an isolated checkout. All 38 overlapping
birthday checks passed there. Starlette reported a test client deprecation
warning. Release note, dependency lock inputs and whitespace checks passed.
Reviewed light, dark, high contrast, larger text and A4 output. No physical
phone testing, hosted preview, merge or deployment. Review the comparison
and draft checks next. The next proposed feature is Calendar subscription
and sync help at `/me#calendar-feed`.

## Adaptive Training — December 20, 2026

[Training History #918](https://github.com/jongsky25/css-is/pull/918)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50574797623)
on d2b0ca1b and merged as cdaf6325 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50576691945)
verified a fresh live backup and version 12.93. Post-deployment
diagnostics passed.

Branch `review/pickleball-adaptive-training` adds
[Adaptive Training and phone screenshots](OFFICE_GYM_PLAN.md#adaptive-training-phase-60)
in 3a620ba3. Open Training history in Records or tap History
after a five-shot set. New players can try five different balls.
The coach recommends the shot with the lowest Perfect rate.
Each type keeps its own Easy, Match or Fast pace on this browser.
Four or five Perfect hits move the next set up one step. Zero or
one move it down. Completed sets update training history without
affecting XP, match scores or combo records. Includes a release
note and English and Filipino announcements.

All 104 selected regression tests, 24 related checks and 71
shuffled tests (seed 918) passed without skips. Runs overlap.
Starlette reported a test client deprecation warning. Four
additional checks covered nine emulated phone sizes per browser
and the transition from a Kitchen match into adaptive dink
training in Chromium and WebKit. Centering the celebration
stars resolved a five-pixel overflow at 568 × 320. JUnit,
release metadata, dependency locks, vendor, AI contract, three
JavaScript syntax checks, ten screenshot links and diff checks
passed.

Next, review draft CI and check timing on physical phones.
The shared preview is unchanged. Merging Adaptive Training
needs separate authorization.

## UX review 14 — Calendar subscription and sync, December 22, 2026

Branch `ux/calendar-sync` from `079ba9d4`. Implementation `17a46dc9`.
The [before and after comparison](design/calendar-sync.pdf) uses a synthetic
staff account and an example URL. The shortcut to `/me#calendar-feed` lands
below the sticky navigation. The link is hidden by default, with copy and
manual selection, a webcal shortcut, saved choices, inline feedback,
app-specific help and separate controls for replacement and shutdown.
The existing sharing rules and subscription endpoints are unchanged.

74 targeted profile, companion, calendar and browser checks passed.
After refinement, 28 overlapping checks passed in an isolated checkout
combining the eleven pending branches from Team through Calendar Birthdays.
Starlette reported a test client deprecation warning. The screenshot check
covered 320 to 1366 pixels, light, dark, high contrast and large text.
Comparison controls, JavaScript syntax, release note, lock inputs and
whitespace checks passed. No physical phone, external calendar provider
or hosted preview testing. No merge or deployment. Review the comparison
and draft checks next. The next proposed feature is Calendar Updates.

## Training History — December 20, 2026

[Smart Training Coach #917](https://github.com/jongsky25/css-is/pull/917)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50571862324)
on 9fa67547 and merged as a526813f on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50573638270)
verified a fresh live backup and version 12.92. Post-deployment
diagnostics passed.

Branch `review/pickleball-training-history` adds
[Training History and phone screenshots](OFFICE_GYM_PLAN.md#training-history-phase-59)
in 0e012b92. Open History from a completed set or Coach,
or find Training history in Records. Tap one of the five recent
bars to review a set. Personal bests, totals and Perfect rates
by incoming shot type cover all completed sets for this account
in this browser. A warning explains when storage is unavailable.
Includes a release note and English and Filipino announcements.

All 102 selected regression tests, 21 related checks and 69
shuffled tests (seed 917) passed without skips. Runs overlap.
Starlette reported a test client deprecation warning. Four
additional checks covered a live match and training history at
nine emulated phone sizes per browser in Chromium and WebKit.
Tighter spacing kept the chart buttons in view at 568 × 320.
Reruns included the Records dialog setup in the storage test
and corrected expectations for spacing in shot labels. JUnit,
release metadata, dependency locks, vendor, AI contract, four
JavaScript syntax checks, ten screenshot links and diff checks
passed.

Next, review draft CI and check the controls on physical phones.
The shared preview is unchanged. Merging Training History needs
separate authorization.

## UX review 15 — Calendar Updates, December 22, 2026

Branch `ux/calendar-updates` from `079ba9d4`. Implementation `67f6cc55`.
The [before and after comparison](design/calendar-updates.pdf) uses synthetic
staff and events. The page shows changes by schedule with event times and
the previous schedule for one-time events when history supports it.
Repeating events link to the next available date. Local filters let readers
review the list without reloading. Opening the page clears its bell row and
marks only the versions shown. Later edits remain unread.

185 targeted calendar tests passed. Two Chromium journeys covered keyboard
filtering, reload and no-script access. All 99 overlapping checks passed
with the twelve pending UX branches from Team through Calendar subscription
combined in an isolated checkout. Starlette reported a test client deprecation
warning. Reviewed 320 to 1366 pixels, including larger text, high contrast and
dark mode. Comparison controls, JavaScript syntax, release note, lock inputs
and whitespace checks passed. No physical phone test, hosted preview, merge
or deployment. Review the comparison and draft checks next. The next proposed
feature is Calendar → Import from Word.

## Pickleball rally audio review

Branch `feature/pickleball-rally-audio` at `c6df7041` adds
[shot effects, vibration and rally sound](OFFICE_GYM_PLAN.md#rally-sound)
on top of Training History #918. The crowd follows the ball glow
from five shots and the heartbeat starts at ten. All layers use
the existing court Sound setting. Vibration remains optional.

All 19 selected gym tests passed without skips, including the 30-shot
rally, pause, mute, live play, doubles, replays and arcade modes.
The JUnit check, five JavaScript syntax checks, release note, version
dry run, dependency locks, vendor and diff checks passed. A scripted
32-shot audio render stayed below clipping in Chromium and WebKit.
Separate browser checks covered pulse speed, visibility, bonus cues,
view changes and simulated vibration.

Phase 3 in `2688490e` adds [match sounds](OFFICE_GYM_PLAN.md#match-sounds)
to [draft #919](https://github.com/jongsky25/css-is/pull/919). Includes
a match entrance, countdown, early heartbeat on match point, signature
shot cues, a short pause after a winning smash, and distinct comeback
and title celebrations.

The two Phase 3 runs covered 30 distinct tests (19 and 14 with overlap).
Both passed the JUnit gate without skips. Chromium and WebKit rendered
a scripted 27-second sequence without clipping. Countdown, pressure,
pause, charge cancellation and audio interruption checks passed in both.

Phase 4 in `363668cd` adds [court ambience and movement](OFFICE_GYM_PLAN.md#court-ambience-and-movement).
The ball follows its on-screen path in stereo. Distant impacts are
softer, long reaches have footfalls and a Perfect smash has a second
optional vibration pulse.

Across two runs (18 and 12 with overlap), all 21 distinct tests
passed without skips. Chromium and WebKit played separate loops for
all 18 courts and rendered a 24-second stereo comparison of Lagoon,
Orchid and Volcano without clipping. The mono fallback and simulated
vibration were tested in Chromium. Both JUnit checks, JavaScript syntax,
release note and diff checks passed.

Phase 5 in `165d0495` adds [sound presets and volume controls](OFFICE_GYM_PLAN.md#sound-and-vibration).
Immersive keeps the original levels. Competitive emphasizes paddle
contact and Casual softens the whole mix. Test mix plays a smash,
bounce and crowd response. Music and crowd briefly dip on contact.

All 17 distinct tests across two runs (15 and 6 with overlap) passed
without skips. Chromium and WebKit verified the mixer at six screen
sizes, saved a custom mix and restored its levels after a smash.
Both rendered the same rally with each preset over 24 seconds without
clipping. JUnit, JavaScript syntax, evidence links, release note and
diff checks passed. The full regression suite was not run locally.

Phase 6 in `c2bd68f7` and `9d35c60f` adds [visual feedback](OFFICE_GYM_PLAN.md#impact-and-match-point-lighting)
to the same draft. The court shakes briefly on a smash, Perfect
hits sparkle and the trail and court lighting build with the rally.
The match-point pulse tracks the heartbeat. The winning replay
highlights the last shot and comeback wins lift the podium.

All 23 distinct targeted tests passed without skips across three runs
(18, 11 and 7 with overlap). Chromium and WebKit also checked a
scripted Perfect smash at three phone sizes, the highest pulse rate
and reduced motion. The browser check used a controlled clock to
keep a scheduled serve from replacing the scripted smash. An initial
template overlap with the Mastery crest was resolved on this branch.
A dry run against `a35422a6` found no conflicts. JUnit, JavaScript
syntax, release note, screenshot links and diff checks passed.
The full suite was not run locally.

The owner subsequently authorized the merge. PR #919 shipped in
12.97. See the adaptive music entry for the checks and deployment.

## UX review 16 — Calendar Import from Word, December 22, 2026

Review branch `ux/calendar-import` from `079ba9d4`. Implementation `9c8a1dce`.
The [phone and desktop comparison](design/calendar-import.pdf) uses a synthetic
Word calendar and administrator. Upload, review, summary and name matching now
share progress and navigation. Review prioritises colours used in the file,
reveals conflicting assignments, separates duplicates and counts selected
activities that will remain bureau-wide when unit visibility is chosen.
The administrator permission, parser, visibility rules and undo safeguards
are unchanged.

All 289 existing targeted checks passed. The follow-up run passed 137 import
page and name checks, including two new regressions. Seven focused validation
checks passed after refining the owner labels. The Chromium phone journey passed
on the review branch and on a local combination with the 13 pending UX branches.
It covers a synthetic .docx, colour conflicts, bulk changes, visibility, holidays,
import, name review and undo.
Captured in Chromium at 320, 390, 768 and 1366 pixels, including dark mode and
larger high-contrast text. Release note, dependency lock inputs, JavaScript syntax
and whitespace checked. No physical phone, hosted preview, merge or deployment.
Review the comparison before release. Next proposed feature is Calendar colours.

## Smart Training Coach — December 20, 2026

[Practice This Shot #916](https://github.com/jongsky25/css-is/pull/916)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50569097029)
on 703d6acd and merged as daabd64d on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50571181583)
verified a fresh live backup and version 12.91. Post-deployment
diagnostics passed.

Branch `review/pickleball-smart-training-coach` adds
[Smart Training Coach and phone screenshots](OFFICE_GYM_PLAN.md#smart-training-coach-phase-58)
in 22d37057. From Coach, start a five-shot session
using your own missed balls and lowest graded returns from the
match. Short sets repeat shots. Compare grades, timing and aim,
review the totals, then repeat or return to Coach. Training stays
in this tab and leaves the score, XP and history unchanged.
Includes a release note and English and Filipino announcements.

All 100 selected regression tests, 17 related gameplay checks,
67 shuffled tests (seed 916) and five focused coach tests passed
without skips. Runs overlap. Starlette reported a test client
deprecation warning. Two additional checks passed in Chromium
and WebKit at nine emulated phone sizes per browser. They covered
individual sets for two players, improved and missed attempts,
early exit, repeating the set and unchanged results. JUnit,
release metadata, dependency locks, vendor, AI contract,
four JavaScript syntax checks, ten screenshot links and diff
checks passed.

Next, review draft CI and check training on physical phones.
The shared preview is unchanged. Merging Smart Training Coach
requires separate authorization.

## UX review 17 — Calendar colours, December 22, 2026

Review branch `ux/calendar-colours` from `079ba9d4`. Implementation `5d81d4f6`.
[Phone and desktop comparison](design/calendar-colours.pdf) uses synthetic
units and accounts. The directory pairs swatches with colour names and assignment
status. A section head or acting OIC sees their editable sections first.
Administrators can see which unit would lose a default before saving. The Word
guide shows the highlight names and shading codes used by the existing importer.
Colour rules, access checks, the palette and the import logic remain unchanged.

176 targeted checks passed, plus two Chromium journeys for filtering, preview,
reassignment, release and the form with JavaScript disabled.
19 colour and browser checks also passed on a temporary local combination
with the 14 pending UX branches.
Reviewed 320, 390, 768 and 1366 pixel layouts including light, dark and high
contrast with larger text. Release note, dependency lock inputs, JavaScript
syntax and whitespace checked. No physical phone or hosted preview. The branch
is for review with no merge or deployment. Next proposed feature is Calendar
nicknames.

## Practice This Shot — December 20, 2026

[Interactive Replays #914](https://github.com/jongsky25/css-is/pull/914)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50563311559)
on 27f287cc and merged as c09ccd3a on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50568000167)
verified a fresh backup and live version 12.90. Post-deployment
diagnostics passed.

Branch `review/pickleball-practice-shot` adds
[Practice This Shot and phone screenshots](OFFICE_GYM_PLAN.md#practice-this-shot-phase-57)
in 4d314cfb. Pause a replay and select Practice shot to face the
incoming ball at game speed. Compare your timing and aim with
the original return. Repeat the shot or go back to the paused
frame. A return needs its incoming flight in the recording.
Practice is local and leaves results, rewards and Shot Coach
unchanged. Includes a release note and English and Filipino
announcements.

All 100 selected regression tests, 14 related gameplay checks
and 67 shuffled tests (seed 914) passed without skips. Starlette
reported a test client deprecation warning. Four additional checks
covered nine phone sizes per browser in Chromium and WebKit and
timed Kitchen and doubles attempts in WebKit. The initial spectator
test expected the opposite perspective. Tests now cover both sides.
The phone checks also caught a right aim tap carrying through to
Try again. Requiring a fresh press fixed it in both engines.
JUnit, release metadata, dependency locks, vendor, AI contract,
four JavaScript syntax checks, ten screenshot links and diff
checks passed.

Next, review draft CI and try the drill on physical phones.
The shared preview is unchanged. Merging Practice This Shot
requires separate authorization.

## UX review 18 — Calendar nicknames, December 22, 2026

Review branch `ux/calendar-nicknames` from `079ba9d4`. Implementation `56374bcd`.
[Phone and desktop comparison](design/calendar-nicknames.pdf) uses synthetic
names and accounts. The review groups new names, optional replacements,
unmatched suggestions and completed matches. It explains the Home greeting,
shows a running selection count and limits bulk changes to new names.
The updated form skips a profile if its nickname has changed since review.
Administrator access, the bureau list, name matching and default selections
remain unchanged.

256 people and Word import checks passed, plus two Chromium journeys with
and without JavaScript. All 11 focused nickname checks passed on a temporary
local combination with the 15 pending UX branches.
Reviewed 320, 390, 768 and 1366 pixel layouts, including dark mode and
high contrast with larger text. Checked the release note, dependency lock
inputs, JavaScript syntax and whitespace. No physical phone test, hosted
preview, merge or deployment. Next proposed feature is the Calendar
cancellation review.

## Interactive Replays — December 20, 2026

[Live Kitchen Battles #913](https://github.com/jongsky25/css-is/pull/913)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50560411518)
on 18f34d0b and merged as e6b9f990 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50562407808)
verified a fresh live backup and version 12.89. Post-deployment
diagnostics passed.

Branch `review/pickleball-interactive-replays` adds
[Interactive Replays and phone screenshots](OFFICE_GYM_PLAN.md#interactive-replays-phase-56)
in ef945c08. Pause a winning shot or a rally. In Best rally, use
the arrows to stop at a paddle contact and compare timing grades.
The replay restores player positions, including doubles partners.
Team saves have their own step. Playback stays on the device and
leaves scores, rewards and Shot Coach unchanged. Includes a release
note and English and Filipino announcements.

All 100 selected regression tests, 13 additional gameplay checks
and 67 shuffled tests (seed 913) passed without skips. Starlette
reported a test client deprecation warning. Four additional browser
checks covered nine phone sizes in Chromium and WebKit, timed
Kitchen returns and doubles playback. The first landscape check
found four pixels of overflow in the replay bar. Both engines
passed after the bar was resized and the rally counter moved.
JUnit, release metadata, dependency locks, vendor, AI contract,
two JavaScript syntax checks, nine screenshot links and diff checks
passed.

Next, review draft CI and try the playback controls on physical
phones. The shared preview is unchanged. Merging Interactive
Replays requires separate authorization.

## UX review 19 — Calendar cancellation review, December 22, 2026

Review branch `ux/calendar-cancellation` from `079ba9d4`. Implementation `b5035d6e`.
The [phone and desktop comparison](design/calendar-cancellation.pdf) uses
synthetic events and accounts. The review keeps the selected occurrence
in view and links back to the controls for skipping one date. It flags
whole-series cancellation, active room requests and separate CSS activity
controls. The restore guidance follows the existing cancellation window.

The native form checks the reviewed revision in the cancellation transaction.
If the entry changed, the reviewer sees the current details before trying
again. Existing callers without a revision retain the previous POST behavior.
Entry visibility, room and travel workflows and notification rules are unchanged.

157 focused tests passed, plus four Chromium journeys including the
JavaScript-disabled path. The dark desktop preview timed out before
cancellation on the parallel run and passed unchanged in isolation.
All 19 checks on a temporary combination with the 16 pending UX branches
passed. After the final feedback button sizing adjustment the three
cancellation tests, narrow browser journey and screenshot check passed.
Reviewed 320, 390, 768 and 1366 pixel layouts, including dark mode and
high contrast with larger text. Checked the release note, dependency lock
inputs and whitespace. No physical phone test, hosted preview, merge or
deployment. Next proposed feature is Calendar conference room booking details.

## Live Kitchen Battles — December 20, 2026

[Live Clutch #912](https://github.com/jongsky25/css-is/pull/912)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50497668155)
on 22c26d2e and merged as 3506474c on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50559344603)
verified a fresh backup and live version 12.88. Post-deployment
diagnostics passed.

Branch `review/pickleball-live-kitchen` adds
[Live Kitchen Battles and phone screenshots](OFFICE_GYM_PLAN.md#live-kitchen-battles-phase-55)
in 6aac846e. Choose Challenge → Kitchen for a race to three
points at the net. Switch corners to force a reach, smash a pop-up
or block the attack to reset play. Reconnects preserve the setup.
Completed games count toward Live Rivalries, awards and live combo
records. Career match totals, XP, daily goals and solo progress
stay unchanged. Includes a release note and English and Filipino
announcements.

All 149 selected regression tests, eight additional singles and
co-op checks and 83 shuffled tests (seed 912) passed without skips.
Starlette reported a test client deprecation warning. Timed taps
with synthetic players and a spectator covered an eight-shot rally,
Shot Coach, a rematch and a forfeit in Chromium and WebKit. Layout
checks covered nine emulated phone sizes per browser. JUnit, release
metadata, dependency locks, vendor, AI contract, four JavaScript
syntax checks, twelve screenshot links and diff checks passed.

Next, review draft CI and try the switch, smash and block on physical
phones. The shared preview is unchanged. Merging Kitchen Battles
requires separate authorization.

## UX review 20 — Calendar conference room bookings, December 22, 2026

Review branch `ux/calendar-room-booking` from `079ba9d4`. Implementation
`69355d1a`. The [phone and desktop comparison](design/calendar-room-booking.pdf)
uses synthetic bookings and accounts. The page puts the reservation status,
reference, date and hours together. Members of the Administrative Section
can follow a pending request to its highlighted row in Approvals. The meal
deadline uses the existing room service rule. Existing meal forms remain
available after the deadline. Bookers can expand the withdrawal review
before confirming. The native form works with JavaScript disabled.

Access rules and redirects to existing calendar items and CSS activities
are unchanged. Opening your own unlinked booking still creates the meeting
and takes you to it. The room board opens on the booking week.

157 focused checks passed, including two Chromium journeys. The initial
deadline assertions also matched the global meal link. The final run checks
the booking-specific link. A temporary combination with all 17 pending UX
branches passed 21 booking checks.
Reviewed 320, 390, 768 and 1366 pixel layouts with light, dark and
high contrast themes, including larger text. Checked the six-page PDF,
comparison controls, release note, dependency lock inputs and whitespace.
No physical phone test, hosted preview, merge or deployment. Next proposed
feature is the conference room availability board and request panel.

## Live Clutch — December 19, 2026

[Live Rivalries #911](https://github.com/jongsky25/css-is/pull/911)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50464675882)
on 34ccd8b3 and merged as f39300b3 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50496699848)
verified a fresh backup and live version 12.87. Post-deployment
diagnostics passed.

Branch `review/pickleball-live-clutch` adds
[Live Clutch and phone screenshots](OFFICE_GYM_PLAN.md#live-clutch-phase-54)
in 94f9dc3e. Choose Challenge → Clutch to play one rally at 4–4.
Both players must agree to the format. Rematches preserve the mode.
Completed games update Live Rivalries and can earn shot awards and
live combo records. Quick games leave career match totals, XP, daily
goals and solo stars unchanged. Includes a release note and English
and Filipino announcements.

All 143 selected regression tests, 15 additional singles and co-op
checks and 67 shuffled tests (seed 911) passed without skips.
Starlette reported a test client deprecation warning. Four additional
checks with synthetic players in Chromium and WebKit covered nine
emulated phone sizes per browser and timed returns with motion on.
A first WebKit run missed the automatic replay check. Both engines
passed with the receiver in front and the screenshot taken outside
the shot window. JUnit, release metadata, dependency locks, vendor,
AI contract, three JavaScript syntax checks, ten screenshot links
and diff checks passed.

Next, review draft CI and try the 4–4 serve and rematch on physical
phones. The shared preview is unchanged. Live Clutch awaits separate
merge authorization.

## UX review 21 — Conference room availability and requests, December 22, 2026

Review branch `ux/room-board` from `079ba9d4`. Implementation `8a04eec2`.
The [phone and desktop comparison](design/room-board.pdf) uses synthetic
bookings and accounts. The board counts free hours separately from pending
requests. The phone view keeps the linked day in view. The request panel
shows the selected hours, availability and meal deadline. For conflicts
and pending hours, staff can try a free range of the same length on the
same day. Only the existing submit actions send a request or booking.
Approval rules, standby, access to staff booking tools and the visibility
of meeting titles are unchanged.

118 isolated room and tour checks passed, plus 14 Chromium checks covering
the narrow grid, suggestions, repeat and meal guidance, conflicts, focus,
desktop dragging and submission without JavaScript. A temporary local
combination with the 18 pending UX branches passed 20 checks.
Reviewed phone, tablet and desktop layouts from 320 to 1680 pixels in
Chromium, including dark mode and larger high contrast text. Checked the
six-page PDF, interactive comparison, release note, dependency lock inputs,
JavaScript syntax and whitespace. No physical phone test, hosted preview,
merge or deployment. Next proposed feature is Conference room → My reservations.

## Live Rivalries — December 19, 2026

[Medal Collection #910](https://github.com/jongsky25/css-is/pull/910)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50455247575)
on 7bc60541 and merged as 19d14494 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50463373289)
verified a fresh backup and live version 12.86. Post-deployment
diagnostics passed.

Branch `review/pickleball-live-rivalries` adds
[Live Rivalries and phone screenshots](OFFICE_GYM_PLAN.md#live-rivalries-phase-53)
in 02d09208. Records appear in the Challenge list and on the
results screen. Tap your level and choose Rivals → Live rivals for
the last five scores, current streak and a rematch. A win after a
loss to the same opponent earns a revenge win. Completed singles
count once per match or Showdown series. Records start with new
matches and stay with this account in this browser. Includes a
release note and English and Filipino announcements.

All 135 selected regression tests and 59 focused tests in shuffled
order (seed 910) passed without skips. Coverage includes replay,
forfeit, series rematch, multiple tabs, account isolation and storage
failure. Starlette reported a test client deprecation warning. Two
additional browser checks covered both players and a spectator
through a Showdown and five singles at nine emulated phone sizes in
Chromium and WebKit. JUnit, release metadata, dependency locks, vendor,
AI contract, two JavaScript syntax checks, ten screenshot links and
diff checks passed.

Next, review draft CI and try rematches on physical phones. The shared
preview is unchanged. Live Rivalries awaits separate merge authorization.

## Medal Collection — December 19, 2026

[Match Awards #908](https://github.com/jongsky25/css-is/pull/908)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50440874970)
on e06ab320 and merged as 63abf10e on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50454354409)
verified a fresh backup and live version 12.85. Post-deployment
diagnostics passed.

Branch `review/pickleball-medal-collection` adds
[Medal Collection and phone screenshots](OFFICE_GYM_PLAN.md#medal-collection-phase-52)
in 2b6967c8. New awards count once per result. The best MVP
score and counts stay with the account in this browser. They
start with the first awards earned after the update. Players
can feature up to two earned medals alongside a trophy. Invites
include the picks only when the player shares the card. Includes
a release note and English and Filipino announcements.

All 133 selected regression tests and 59 focused tests in shuffled
order (seed 908) passed without skips. These included shared awards,
multiple tabs, account isolation, failed storage and card filtering.
Starlette reported a test client deprecation warning. Four additional
browser checks covered singles and Round Robin with synthetic players
and spectators at nine emulated sizes each in Chromium and WebKit.
JUnit, release metadata, dependency locks, vendor, AI contract, three
JavaScript syntax checks, twelve screenshot links and diff checks passed.

Next, review draft CI and try featuring and sharing medals on physical
phones. The shared preview is unchanged. Medal Collection awaits
separate merge authorization.

## Match Awards — December 19, 2026

[Round Robin #907](https://github.com/jongsky25/css-is/pull/907)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50438215054)
on c092ed96 and merged as d0e20d73 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50440021612)
verified a fresh backup and live version 12.84. Post-deployment
diagnostics passed.

Branch `review/pickleball-match-awards` adds
[Match Awards and phone screenshots](OFFICE_GYM_PLAN.md#match-awards-phase-51)
in f51b603b. Completed competitive live singles and doubles
recognize MVP, Perfect Shot Master, Best Defender and Longest
Combo. Players on either side can earn and share awards. The
scorecard leaves points, XP and career records unchanged. Includes
a release note and English and Filipino announcements.

All 132 selected regression tests and 55 focused tests in shuffled
order (seed 907) passed without skips. A final 10-test rerun checked
the new landscape assertions, live awards and Round Robin. Starlette
reported a test client deprecation warning. Four additional browser
checks covered singles and Round Robin with synthetic players and
a spectator at nine emulated sizes each in Chromium and WebKit.
The first singles layout run exposed clipped buttons. The revised
layout passed in both browsers. JUnit, release metadata, dependency
locks, vendor, AI contract, two JavaScript syntax checks, ten
screenshot links and diff checks passed.

Next, review draft CI and try Awards and Rematch on physical
phones. The shared preview is unchanged. Match Awards awaits
separate merge authorization.

## Round Robin Challenge — December 19, 2026

[Partner Shuffle #905](https://github.com/jongsky25/css-is/pull/905)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50434905945)
on 93de9796 and merged as bc5c690e on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50437138009)
verified a fresh backup and live version 12.83. Post-deployment
diagnostics passed.

Branch `review/pickleball-round-robin` adds
[Round Robin Challenge and phone screenshots](OFFICE_GYM_PLAN.md#round-robin-challenge-phase-50)
in 51cddb49. Four players rotate through all three doubles pairings.
Individual wins determine the title, then point difference. Players
still tied share first place. A rematch vote sets the opening teams.
Includes a release note and English and Filipino announcements.

All 119 selected regression tests and 45 focused tests in shuffled
order (seed 905) passed without skips. Starlette reported a test
client deprecation warning. The shuffled run includes the final
check that a forfeit sends no winner. Chromium and WebKit each
covered nine emulated sizes with four synthetic players and a
spectator. Additional browser checks confirmed a shared title,
the existing return requirement for XP and a stopped match.
JUnit, release metadata, dependency locks, vendor, AI contract,
four JavaScript syntax checks, twelve screenshot links and diff
checks passed.

Next, review draft CI and try partner changes and standings on
physical phones. The shared preview is unchanged. Round Robin
awaits separate merge authorization.

## Rematch and Partner Shuffle — December 19, 2026

[Doubles Showdowns #904](https://github.com/jongsky25/css-is/pull/904)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50432318197)
on fc14956f and merged as 8450eaaa on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50434194227)
verified a fresh backup and live version 12.82. Post-deployment
diagnostics passed.

Branch `review/pickleball-partner-shuffle` adds
[Rematch and Partner Shuffle with phone screenshots](OFFICE_GYM_PLAN.md#rematch-and-partner-shuffle-phase-49)
in 442cbf02. After a completed game or Showdown, the four players
have 60 seconds to agree on the previous teams or a single proposed
shuffle. Four matching votes start a fresh match in the same format.
The vote leaves the court available. Includes a release note and
English and Filipino announcements.

All 108 selected regression tests and 39 focused tests in shuffled
order (seed 904) passed without skips. Starlette reported a test
client deprecation warning. Chromium and WebKit each covered nine
emulated sizes. Four synthetic players and a spectator completed a
Showdown and started another series with new partners. The final
checks covered both lineups, split votes and three matching votes.
JUnit, release metadata, dependency locks, vendor, AI contract,
two JavaScript syntax checks, ten screenshot links and diff checks passed.

Next, review draft CI and try the split vote and switch to new
partners on physical phones. The shared preview is unchanged.
Partner Shuffle awaits separate merge authorization.

## Doubles Showdowns — December 19, 2026

[Team Chemistry #903](https://github.com/jongsky25/css-is/pull/903)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50429408614)
on 032bf753 and merged as d891b27a on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50431595801)
reused the suite, verified a fresh backup and confirmed live
version 12.81. Post-deployment diagnostics passed.

Branch `review/pickleball-doubles-showdowns` adds
[Doubles Showdowns and phone screenshots](OFFICE_GYM_PLAN.md#doubles-showdowns-phase-48)
in 60fd02be. In Challenge → Live Doubles, choose Best of 3
before joining. One game remains the default. The lineup stays
together through two or three games to five. Opening serve
alternates, the decider turns gold and team stats span the series.
Energy and chemistry reset each game. One series gives one result.
Includes English and Filipino announcements.

All 124 selected isolated tests and 29 focused tests in shuffled
order (seed 903) passed without skips. Starlette reported a test
client deprecation warning. Scripted three-game matches with four
synthetic players and a spectator passed on nine emulated phone
sizes each in Chromium and WebKit. The final checks covered receiver
cues, six stat rows and small-screen scorecard fit. JUnit, release
metadata, dependency lock, vendor, AI contract, three JavaScript
syntax checks, ten screenshot links and diff checks passed.

Next, review draft CI and verify the ready check, turn cues and
game transitions on physical phones. The shared preview is unchanged.
Doubles Showdowns awaits separate merge authorization.

## Team Chemistry — December 19, 2026

[Live Doubles #902](https://github.com/jongsky25/css-is/pull/902)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50425940739)
on 8359085b and merged as b2ab9d26 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50428193307)
verified a fresh backup and live version 12.80. Post-deployment
diagnostics passed.

Branch `review/pickleball-team-chemistry` adds
[Team Chemistry and phone screenshots](OFFICE_GYM_PLAN.md#team-chemistry-phase-47)
in 25cf8ded. In Live Doubles, two consecutive Perfect team returns,
one per partner, charge a Sync Drive. Both players see when it's
ready and either can fire it with a clean standard return. A full
charge lasts across points. Includes Shot Coach feedback, replay
effects, team stats and English and Filipino announcements.

All 111 selected tests and 18 focused tests in shuffled order
(seed 902) passed without skips. Starlette reported a test client
deprecation warning. Four synthetic players and a spectator
completed scripted five-point games at nine emulated sizes each in
Chromium and WebKit. The final runs set motion preferences before
joining and checked the trail during the shot. JUnit, release metadata,
dependency lock, vendor, AI contract, four JavaScript syntax checks,
ten screenshot links and diff checks passed.

Next, review draft CI and check timing and trail visibility on
physical phones. The shared preview is unchanged. Team Chemistry
awaits separate merge authorization.

## UX review 22 — Conference room → My reservations, December 22, 2026

Review branch `ux/room-reservations` from `079ba9d4`. Implementation
`a99dca45`. The [before and after comparison](design/room-reservations.pdf)
uses synthetic bookings. Cards group meetings that need a new time, upcoming
reservations and earlier records. Search appears at four records. History and
withdrawal reviews open on demand. A series review lists every affected date
and status. Replacement buttons distinguish immediate booking after displacement
from a new request for approval. The existing submission routes and rules apply.

The list checks calendar visibility before showing a linked title. It respects
activity creation permissions and the deadline for starting a meal request,
while keeping existing meal forms accessible.

123 room and calendar tests and 14 Chromium tests passed. A temporary local
combination with the other 19 pending UX branches passed 21 checks. The test
client emitted a Starlette deprecation warning.
Chromium showed no horizontal overflow in 25 captures at widths from
320 to 1366 pixels, including dark mode and larger high contrast text. Checked
the interactive comparison, six-page PDF, release note, dependency lock inputs,
JavaScript syntax and whitespace. No physical phone test, hosted preview, merge
or deployment. Next proposed feature is Conference room → Meal request form.

## Live Doubles — December 19, 2026

[Live Tournaments #901](https://github.com/jongsky25/css-is/pull/901)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50421751460)
on 8e5fea1f and merged as 88c87191 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50424893104)
verified a fresh backup and live version 12.79. Post-deployment
diagnostics passed.

Branch `review/pickleball-live-doubles` adds
[Live Doubles and phone screenshots](OFFICE_GYM_PLAN.md#live-doubles-phase-46)
in a5bd2cd1. Open Challenge → Live Doubles. Join Tide or Flare
and tap Ready within 30 seconds once all four spots fill.
The server controls the lineup, receiver, alternating service
positions and team score. Personal timing, shot meters and
coaching stay separate. Includes English and Filipino announcements.

All 136 selected isolated tests and 16 focused tests in shuffled
order (seed 901) passed without skips. Starlette reported a test
client deprecation warning. Four players and a spectator tested
the turn cues, a shared win and the next lineup. Scripted five-point
games in Chromium and WebKit covered nine emulated phone sizes each.
JUnit, release metadata, dependency lock, vendor, AI evaluation
contract, JavaScript syntax, ten screenshot links and diff checks passed.

Next, review draft CI and verify the ready check, shot cues and
reconnects on physical phones. The shared preview is unchanged.
Live Doubles awaits separate merge authorization.

## UX review 23 — Conference room → Meal request form, December 22, 2026

Review branch `ux/room-meal-form` from `079ba9d4`. Implementation `349bfaff`.
The [before and after comparison](design/room-meal-form.pdf) uses synthetic
bookings and accounts. The staff and guest pages show the meeting, room status
and meal deadline before the fields. With JavaScript, selected meals reveal
their delivery times and update the summary by Save. Without JavaScript the
form shows all times and the server checks the selected ones.

On a validation error, editable forms show the submitted values in that
response. The PDF and progress checklist still use the saved form. Locked
requests show the saved quantities, dietary notes, times and meal statuses.
Access rules, booking approval, supplier ordering and PDF generation are
unchanged.

91 meal tests and three Chromium tests passed, including keyboard selection,
error recovery and submission without JavaScript. A local combination with
the 20 pending UX branches passed 29 checks. The test client emitted a
Starlette deprecation warning.
Chromium covered 30 layouts from 320 to 1366 pixels, including dark
mode and larger high contrast text. Checked the six-page PDF, interactive
comparison, release note, dependency lock inputs, JavaScript syntax and
whitespace. No physical phone test, hosted preview, merge or deployment.
Next proposed feature is Meals → My meal requests, including room bookings.

## Live Tournaments — December 19, 2026

[Best-of-Three Showdowns #900](https://github.com/jongsky25/css-is/pull/900)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50418548838)
on 7b46c53d and merged as 657fa9f3 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50421023479)
verified a fresh backup and live version 12.78. Post-deployment
diagnostics passed.

Branch `review/pickleball-live-tournaments` adds
[Live Tournaments and phone screenshots](OFFICE_GYM_PLAN.md#live-tournaments-phase-45)
in 38cc22d0. Four players join in order and confirm each game within
30 seconds. Spectators can follow both semifinals and the final
on the bracket. Winning the final on points earns a Court Crown
in this browser. Players can pin it to their Player Card.
English and Filipino announcements are included.

The isolated selection passed 126 of 127 tests with no skips.
A live signature shot test ended its rally early while phone
checks ran concurrently. It passed in the 16-test shuffled run
(seed 900) and again on its own. The shuffled run included a new
reconnect and withdrawal test. All 128 distinct tests passed
across these runs. Starlette reported a test client deprecation
warning. Four synthetic sessions played through five-point games
on nine emulated phone sizes each in Chromium and WebKit.
Checks covered scores from the map, results, trophy storage and
pinning. The focused, individual and layout JUnit checks passed,
along with release metadata, dependency locks, vendor checks,
the AI evaluation contract, five JavaScript syntax checks, ten
screenshot links and diff checks.

Next, review draft CI and verify the ready clock, live scores
and final on physical phones. The shared preview is unchanged.
Live Tournaments awaits separate merge authorization.

## UX review 24 — Meals → My meal requests, December 22, 2026

Review branch `ux/my-meal-requests` from `73403bc1`. Implementation `cb6f351f`.
The [phone and desktop comparison](design/my-meal-requests.pdf) uses
synthetic requests. The personal list combines standalone and room-linked
meals. Upcoming activities appear first, with each meal’s delivery time,
order status and date of the last update. Filters work without JavaScript.

Completed requires every selected meal to have a recorded delivery.
Withdrawn reflects the request or room withdrawal. Other keeps cancelled,
missed and overdue unresolved requests visible. Upcoming standalone requests
have a separate withdrawal confirmation. Room forms respect the existing
edit deadline and ordering lock. The Administrative Section’s queue and all
write routes stay unchanged.

91 meal checks passed. After refinement, 20 focused checks passed including
two Chromium journeys. 13 checks passed with the 21 pending UX branches.
Starlette reported a test client deprecation warning. The local combination retained both sets of setup notes where
the search release and Team review overlapped. No source conflicts.
Reviewed 35 Chromium layouts from 320 to 1366 pixels in light, dark and
high contrast themes. Checked the interactive comparison, six-page PDF,
release note, dependency lock inputs and whitespace. No physical phone test,
hosted preview, merge or deployment. Next proposed feature is Meals →
New meal request (`/meals/new`).

## Best-of-Three Showdowns — December 19, 2026

[Player Cards #898](https://github.com/jongsky25/css-is/pull/898)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50413037000)
on f9c89c31 and merged as 5f704049 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50417228304)
verified a fresh backup and live version 12.77. Post-deployment
diagnostics passed.

Branch `review/pickleball-showdowns` adds
[Best-of-Three Showdowns and phone screenshots](OFFICE_GYM_PLAN.md#best-of-three-showdowns-phase-44)
in 3a0bc4e6. Open Challenge → Best of 3 and choose a player.
First to two five-point games wins. The opening serve alternates.
The scoreboard turns gold at 1–1. The series stays on one court
and grants one live result. A trophy lift celebrates the win
without adding a permanent title. English and Filipino announcements
are included.

All 121 selected isolated tests passed with no skips and one
Starlette test client deprecation warning. Seventeen focused checks
passed in shuffled order with seed 898. Rules tests covered sweeps,
deciding games, invitation mismatch, reconnect and stale requests.
The phone test covered two players and a spectator, a fresh series
and a forfeit. Chromium and WebKit checks on nine emulated phone
sizes each covered five-point games, all shot stats and compact
result buttons. JUnit, release metadata, lock and vendor checks,
the AI evaluation contract, two JavaScript syntax checks, nine
screenshot links and diff checks passed.

Next, review draft CI and verify the game transition, deciding
serve and results on physical phones. The shared preview is unchanged.
Showdowns awaits separate merge authorization.

## UX review 25 — Meals → New meal request, December 22, 2026

Review branch `ux/new-meal-request` from `73403bc1`. Implementation `89bd1730`.
The [phone and desktop comparison](design/new-meal-request.pdf) uses
synthetic data. Activity details and delivery choices fit side by side
on desktop and stack on phones. The form shows the first eligible date,
the delivery window and links from errors to fields. The standalone deadline
message no longer suggests a room reservation.

The browser shows delivery times for selected meals and a summary before
submission. With JavaScript disabled, all time fields remain available.
The server still checks each selected meal and uses the existing submission
and tracking routes. No scheduling, permission or ordering rules changed.

82 meal, integration and search checks passed. After refinement 27 focused
checks passed, including keyboard submission, date correction and retry
without JavaScript. 21 checks passed with the 22 earlier UX branches.
The test client emitted a Starlette deprecation warning.
The local combination retained both sets of setup notes where Team and
the search release overlapped. No application code conflicts. Checked 25
Chromium layouts from 320 to 1366 pixels, including dark mode and high
contrast with larger text. Checked the interactive comparison, six-page PDF,
release note, dependency lock inputs, JavaScript syntax and whitespace.
No physical phone test, hosted preview, merge or deployment. Next proposed
feature is Meals → Meal request details (`/meals/{rid}`).

## Player Cards — December 19, 2026

[Victory Celebrations #897](https://github.com/jongsky25/css-is/pull/897)
merged as ffebac87 on the owner's instruction. After bringing in
Garden avatar spacing #896, 60 local tests and all ten
[CI checks](https://github.com/jongsky25/css-is/actions/runs/50409354798)
passed at 6c734d85. The [deployment](https://github.com/jongsky25/css-is/actions/runs/50411999441)
verified a fresh backup and live version 12.76. Post-deployment
diagnostics passed.

Branch `review/pickleball-player-cards` adds
[Player Cards and phone screenshots](OFFICE_GYM_PLAN.md#player-cards-phase-43)
in 5067aa07. Tap your level → Records → Player Card. Pick a
theme and nickname, then pin an earned trophy. Sharing and stats
start off. With sharing enabled, only the invited player's streams
receive the card, including on rematches and co-op invitations.
Settings are per account in the browser. Browser records are
cosmetic and unverified. English and Filipino announcements are included.

The isolated suite passed 183 tests with no skips and one Starlette
test client deprecation warning. Eleven focused tests passed with
shuffle seed 897, including account changes, blocked writes,
recipient privacy and rematches. Extra Chromium and WebKit checks
covered nine emulated phone sizes each. Rechecked the short
landscape editor, young companion portraits and nickname contrast.
JUnit, release metadata, dependency locks, vendor files, AI
evaluation contract, three JavaScript syntax checks, eight
screenshots and diff checks passed.

Next, review draft CI and check the card on physical phones.
The shared preview is unchanged. Player Cards awaits a separate
merge instruction.

## UX review 26 — Meals → Meal request details, December 22, 2026

Review branch `ux/meal-request-details` from `73403bc1`. Implementation
`1671a85f`. The [phone and desktop comparison](design/meal-request-details.pdf)
uses synthetic accounts. Standalone requests at `/meals/{rid}` show
outcome counts and the delivery schedule before the dietary and requester
details on phones. The withdrawal review lists affected meals and identifies
when the Administrative Section needs to contact the supplier.

Staff update one meal at a time. A rejected update reopens that meal with
the unsaved note and any still-available choice. Withdrawn requests remain
read-only. No changes to permissions, delivery dates or status rules.

The initial meal, integration and search run passed 66 checks. The refined
page passed 19 focused checks including keyboard editing and withdrawal
without JavaScript. A local combination with 23 pending UX branches found
an import conflict with My meal requests. Moving the import into the
detail helper resolved it. The existing Team and search overlap in setup
notes was handled in the test copy by retaining both entries.
All five new tests passed on the committed implementation. The combined
run passed 19 tests. The test client emitted a Starlette deprecation warning.

Checked 30 Chromium layouts from 320 to 1366 pixels across six scenarios,
including dark mode and high contrast with larger text. Verified the
interactive comparison at five widths, six-page PDF, release note,
dependency lock inputs and whitespace. No physical phone test, hosted
preview, merge or deployment. Next proposed feature is Meals → Manage
meal requests (`/meals`).

## Victory Celebrations — December 18, 2026

[Trophy Room #895](https://github.com/jongsky25/css-is/pull/895)
merged as 31aec851 on the owner's instruction. Resolving conflicts
with Garden Office #892 preserved both announcements in English
and Filipino and both handoff entries. All 27 focused local tests
and all ten [CI checks](https://github.com/jongsky25/css-is/actions/runs/50328464053)
passed on the resolved branch at 15163590.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50332259682)
verified a fresh backup and live version 12.74. Post-deployment
diagnostics passed.

Branch `review/pickleball-victory-celebrations` adds
[Victory Celebrations and a phone preview](OFFICE_GYM_PLAN.md#victory-celebrations-phase-42)
in 37229c83. Each of the 16 companions has a victory move.
The ribbon shows the largest deficit overcome, starting at two
points. Gym Cup, Doubles Cup and League champions lift the trophy.
Reduced motion shows the final pose. Scoring and XP are unchanged.

All 180 isolated tests passed with no skips and one Starlette
test client deprecation warning. Eleven focused tests passed with
shuffle seed 895. Extra Chromium and WebKit checks covered nine
emulated phone sizes with synthetic results, including a live
comeback from 0–3. Rechecked the compact layout after adjusting
the podium and Boss Battles controls. JUnit, release metadata,
dependency locks, vendor assets, the AI evaluation contract, six
JavaScript syntax checks, 13 captures and the diff passed.

Next, check draft CI and verify the podium on physical phones.
The shared preview is unchanged. Victory Celebrations awaits
separate merge authorization.

## UX review 27 — Meals → Manage meal requests, December 22, 2026

Review branch `ux/manage-meal-requests` from `06aba4ac`. Implementation
`61bae42b`. The [before and after comparison](design/manage-meal-requests.pdf)
uses synthetic accounts. The Administrative Section queue at `/meals` now
shows standalone requests alongside room forms. Search covers activity,
venue, requester, reference and ISO date. The counts follow the search.

Each request can count in more than one filter. To order covers pending
meals today or later. Delivery due covers ordered meals today or earlier.
Only approved rooms qualify for these two filters. Withdrawn standalone
requests identify meals ordered before withdrawal from the existing
cancellation note. Withdrawn room forms show a general supplier reminder
because the stored cancellation reason does not distinguish ordered meals.
Access, room approval and status rules are unchanged.

67 meal, integration and search checks passed. The refined page passed
20 focused tests, including keyboard search with scripts off and the
direct link to an approved room order. 23 tests passed in a temporary
combination with the 24 earlier UX branches. Application code combined
cleanly. The test copy kept both sets of setup notes where Team overlapped
the search release. The test client emitted a Starlette deprecation warning.

Checked 30 synthetic Chromium layouts from 320 to 1366 pixels, including
dark mode and high contrast with larger text. Verified the interactive
comparison at five widths, six-page PDF, release note, dependency lock
inputs and whitespace. No physical phone test, shared preview change,
merge or deployment. Next proposed feature is Conference room meals
(`/rooms/meals`), where staff order and record delivery for room bookings.

## Trophy Room — December 18, 2026

[Weekly Championships #894](https://github.com/jongsky25/css-is/pull/894)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50316980519)
at 8daf21af. It merged as e1b59f47 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50320299864)
verified a fresh backup and live version 12.72. Post-deployment
diagnostics passed.

Branch `review/pickleball-trophy-room` adds the
[Trophy Room and phone captures](OFFICE_GYM_PLAN.md#trophy-room-phase-41)
in 31cf0474. Tap your level → Records → Trophy Room. Select
one of 27 titles, medals and rare feats for its goal and game,
or pin an earned trophy to Records. Home has English and Filipino
announcements.

Daily Boss and weekly medals follow the account. The additive
`office_gym_week.daily_peak` column starts from the best daily
score on the last retained card. Earlier overwritten cards cannot
be recovered. All other records and pins stay in the browser
under the player's account.

All 178 isolated tests passed in a standalone rerun with no skips
and one Starlette test client deprecation warning. The first run
had one live signature test show 5/6 charge instead of Ready.
All eight signature tests passed separately. The 47-test shuffled
run (seed 894) and three focused tests passed on the same code.
JUnit, release metadata, dependency locks, vendor assets, the AI
evaluation contract, 12 JavaScript syntax checks, ten screenshot
links and the diff passed.

Chromium and WebKit checked all 27 selections with empty and full
collections on nine emulated phone sizes. Browser tests covered
11 game shortcuts, pinning, blocked writes, account changes and
medals on a fresh device after the Monday reset. Corrupt browser
records left account medals intact.

Next, check draft CI and verify the cabinet on physical phones.
The shared preview is unchanged. Trophy Room awaits separate
release authorization.

## UX review 28 — Conference room meals, December 22, 2026

Review branch `ux/room-meal-orders` from `06aba4ac`. Implementation
`007071d1`. The [phone and desktop comparison](design/room-meal-orders.pdf)
uses synthetic bookings. At `/rooms/meals`, the Administrative Section
can see meal times, headcount, dietary notes and status together. Staff
can open the filters or room navigation, record an individual update or
review the pending meals for a booking before confirming a group order.

The group review includes the form revision and pending meal keys. A
changed selection or revised form triggers a fresh review on submission.
The record still describes an order placed separately with a supplier.
The waiting filter now shows unapproved bookings in Needs action without
allowing staff to mark them ordered. Closed bookings display history
without editing controls. The form, PDF and booking links are preserved.

101 broader checks passed. In Chromium the original label wrapped the
dropdown, so the test reported the dropdown state for disabled options.
After linking the label explicitly, 25 focused checks passed, including
keyboard navigation past disabled delivery choices and group review
without scripts. A test client deprecation warning remains.
35 tests passed in combination with the 25 earlier UX branches.
The local test copy retained both sets of setup notes where Team and
the search release overlapped. Application code combined cleanly.

Checked 35 layouts across seven synthetic Chromium scenarios from 320
to 1366 pixels, including dark mode and high contrast with larger text.
Verified the interactive comparison at five widths, seven-page PDF,
release note, dependency lock inputs and whitespace. No physical phone
test, shared preview change, merge or deployment. Next proposed feature
is Conference room → Closures (`/rooms/blocks`).

## Office release authorization — December 18, 2026

The owner authorized merging [PR #892](https://github.com/jongsky25/css-is/pull/892)
through the normal release checks. This supersedes the earlier draft hold.
WebKit found that the compact layout hid one name during a high-five.
Both labels now stay visible while the greeting positions them apart.
The original motion test passed on WebKit and Chromium, and the compact
map target test passed. The private preview below predates this CSS fix.
Check the PR and its deployment workflow for the final release state.

## UX review 42 — Weekly roster, December 23, 2026

[Daily roster PR #1001](https://github.com/jongsky25/css-is/pull/1001)
merged at `3cce46e4` after all required checks passed.
The [automatic deployment](https://github.com/jongsky25/css-is/actions/runs/51378053206)
secured and verified a fresh live snapshot, then verified 13.21.
The public sign-in version matched. The service and database both
returned healthy status.

Weekly roster branch `ux/weekly-roster` starts at that merge.
Implementation `9648acdc` includes the [six-page comparison](design/weekly-roster.pdf)
with synthetic data. At `/work-arrangement/roster`, all five on-site
totals fit across a phone. Selecting a day shows full names grouped
by plan. All days shows the entire week. Name search spans the week
and keeps the original on-site totals. Without JavaScript, the five
days remain visible and the totals link to the relevant headings.

Switching scope keeps the selected date. Day and Schedule follow it,
even across the middle of the month. Schedule viewers can distinguish
a single missing day from no submissions all week. Outside the team,
the bureau view omits field locations and reporting details. Leave
reasons stay private.

292 targeted tests passed. Another 269 passed alongside 38 prior UX
branches in a temporary checkout. Application changes combined cleanly.
Thirteen overlapping status entries were retained locally. The browser
test for switching scope now waits for the roster to finish loading.
The Starlette test client deprecation warning remains.

Checked 30 Chromium capture pairs at 320, 390, 768 and 1366 pixels
including dark mode and high contrast with large text. Verified the
comparison controls at five widths, six PDF pages, workspace doctor,
Python compilation, JavaScript syntax, release note, lock inputs and
whitespace. No physical phone acceptance, full local release suite,
shared preview change, merge or deployment for the weekly roster.
Next proposed feature is Report my week at `/work-arrangement/week`.

## UX review 41 — Who’s in the office, December 23, 2026

Branch `ux/work-arrangement-day` from `6793ee39`, implementation
`3702d9aa`. The [six-page comparison](design/work-arrangement-day.pdf)
uses synthetic schedules. At `/work-arrangement/day`, choosing a count
filters the day’s plans. Search matches names, positions and sections
within the roster the viewer can already see. Each person’s plan and
reporting status fit on a phone. Only schedule viewers can see who
has yet to report. The page explains weekly reports, calendar trips
and filings. No attendance tracking or changes to scheduling rules.

The date picker, weekday arrows and roster work without JavaScript.
Week, personal report and period links follow the selected date.
English and Filipino tours describe the controls. The narrow layout
allows room for the shared date formatter and the native date field.

273 targeted tests passed. Another 263 tests passed with 38 earlier
UX branches in a temporary checkout. Application changes combined
cleanly. Twelve overlapping status entries were retained locally.
The Starlette test client deprecation warning remains.

Checked 30 before and after pairs in Chromium at 320, 390, 768 and
1366 pixels, including dark mode and high contrast with large text.
Verified the comparison controls at five widths, PDF page count,
workspace doctor, Python compilation, JavaScript syntax, release
note, lock inputs and whitespace. No physical phone acceptance, full
release suite, shared preview change, merge or deployment.
Next proposed feature is the weekly roster at `/work-arrangement/roster`.
## UX review 29 — Conference room closures, December 23, 2026

Branch `ux/room-closures` from `ca35dbb1`. Implementation `60f7366c`.
The [six-page comparison](design/room-closures.pdf) uses synthetic data.
At `/rooms/blocks`, administrators choose a whole day or specific hours.
A reversed range keeps the entries for correction. The separate review
shows full meeting times, alternative slots and how many approved bookings
will be cancelled. Confirmation rechecks the booking IDs under a write lock.
Staff can edit or discard the closure without cancelling anything.

Separate intervals with the same reason keep their own Reopen actions.
Confirmation checks that the selected closure still matches the list.
Removing a closure leaves other closures and earlier cancellations in place.

142 tests passed, including keyboard recovery at 320 pixels and the full
review with JavaScript disabled. A width assertion originally measured
before styles loaded. It now checks after load with large text and high
contrast retained across redirects. One Starlette test client deprecation
warning remains. Before the rebase onto the search and pypdf update,
45 tests passed in a temporary copy with the 26 earlier UX branches.
The local copy retained both sets of notes where the Team branch overlapped
with existing status updates. Application code combined cleanly.

Checked 30 Chromium layouts from 320 to 1366 pixels including dark mode
and high contrast. Verified the interactive comparison at five widths,
PDF page count, release note, dependency locks and whitespace.
No physical phone test, shared preview change, merge or deployment.
Next proposed feature is Conference room → Door display setup
(`/rooms/display-setup`).
## UX review 30 — Conference room door display setup, December 23, 2026

Branch `ux/room-display-setup` from `ca35dbb1`. Implementation
`0a3ccbe9`. The [six-page comparison](design/room-display-setup.pdf)
uses fictional meetings and inactive addresses. At `/rooms/display-setup`
a sample shows what passers-by will read before staff save the privacy
setting. The signed-in preview still shows the saved display. This change
leaves the TV layout and one-minute refresh interval in place.

The address and QR code start collapsed on the section-only setup page.
The authorized page still contains both and sends a no-store header.
Copying falls back to selecting the text. Replacing an address requires
opening the warning and confirming. The server checks the original
address in the update so an older page cannot replace a newer address.

105 room tests passed. The first browser run used a different origin
for its synthetic address and the app rejected the save. The revised test
uses the isolated server origin and simulates both clipboard outcomes.
A second journey saves privacy and replaces the address with JavaScript
disabled. A Starlette test client deprecation warning remains.
44 tests passed in a local checkout with the 27 preceding UX branches.
Application code combined cleanly. The local copy retained both sets of
notes where the Team branch overlapped with existing status updates.

Verified 30 Chromium layouts from 320 to 1366 pixels, dark mode and
large text in high contrast. Checked the interactive comparison at five
widths, PDF page count, JavaScript syntax, release note, dependency lock
inputs and whitespace. No physical TV, camera or phone test, shared
preview change, merge or deployment. Next proposed feature is
Conference room → QR poster (`/rooms/poster`).
## UX review 31 — Conference room QR poster, December 23, 2026

Branch `ux/room-qr-poster` from `5c9d4f7d`. Implementation `abe9af19`.
The [six-page comparison](design/room-qr-poster.pdf) uses inactive sample
addresses. Section members can print or save the A4 sheet from
`/rooms/poster`, open the public guest form or copy its permanent `/room`
address. The QR and visible address use the same URL. Guests see the
approval step and the meal deadline from the room rules.

The original poster ran to a second sheet with large text. All 15 revised
Chromium PDFs fit A4 and their rasterized codes decoded to the expected
guest addresses in ZBar. Checked three address lengths across five layouts
from 320 to 1366 pixels including dark mode and high contrast. The browser
test also exercises seasonal decorations and a long host name. Manual print
instructions now appear by default after the no-script test missed them.

76 tests passed. Another 48 passed with the 28 earlier UX branches in
a local checkout. Application code combined cleanly. The local copy kept
both sets of notes during overlaps with Team and Door display setup.
One Starlette test client deprecation warning remains. Verified the
interactive comparison at five widths, PDF page count, JavaScript syntax,
release note, lock inputs and whitespace. No physical printer, camera or
phone check, shared preview change, merge or deployment. Next proposed
feature is the public conference room request form (`/room`).
## UX review 32 — Guest conference room requests, December 23, 2026

Branch `ux/room-guest-request` from `b15ce301`. Implementation
`4e0aeac4`. The [six-page comparison](design/room-guest-request.pdf)
uses synthetic bookings and contact details. Guests at the permanent
`/room` address can see six upcoming workdays, expand later dates by
month and choose a continuous time. Pending hours remain requestable.
The page shows availability without meeting titles or closure reasons.

Changing dates sends form entries in the POST body, resets the hours
and uses the view limit without filing a request. The server rejects
reversed or unavailable ranges. Contact corrections focus the relevant
field. The form accepts a phone number without an email. The existing
consent, retention, request limits and tracking redirect remain in place.

100 tests passed including phone-only error recovery, a no-script date
change and submission, and stale availability. A Starlette test client
deprecation warning remains. Another 68 checks passed with 29 prior UX
branches in a temporary checkout. Application code combined cleanly.
The local checkout retained both sets of overlapping status notes for
Team, Door display setup and QR poster.

Reviewed 30 Chromium layouts at 320 to 1366 pixels, including dark mode
and high contrast with large text. Verified the comparison at five widths,
the PDF page count, JavaScript syntax, workspace doctor, release note,
lock inputs and whitespace. No physical phone test, shared preview change,
merge or deployment. Next proposed feature is guest request tracking
and withdrawal at `/room/t/{token}`.
## UX review 33 — Guest room request tracking, December 23, 2026

Branch `ux/room-guest-tracking` from `b15ce301`. Implementation
`70ee4a11`. The [six-page comparison](design/room-guest-tracking.pdf)
uses synthetic bookings and contacts. The private guest link now shows
the decision, hours and reference together. Guests can copy the code
without sharing the link. Tracking pages omit the survey install shortcut
to keep the private address out of the app launch settings.

Guests review alternative hours before sending another request or
immediately rebooking a displaced reservation. The withdrawal form explains
the impact on hours and meals. The server checks status, date, slots and
whether meals are included under the same write lock as the withdrawal.
History separates an earlier approval from the guest's withdrawal.

190 targeted tests passed, including keyboard controls, clipboard fallback,
a no-script alternative request, stale withdrawals, meal cancellation and
survey shortcuts. 42 checks passed with the 30 earlier UX branches
in a temporary checkout. Application code combined cleanly. The temporary
checkout kept both sets of overlapping status notes for Team, Door display
setup, QR poster and Guest room requests. A Starlette test client
deprecation warning remains.

Checked 35 Chromium layouts at 320 to 1366 pixels, including dark mode
and high contrast with larger text. Verified the comparison at five widths,
PDF page count, Python compilation, JavaScript syntax, workspace doctor,
release note, lock inputs and whitespace. No physical phone test, full
release suite, shared preview change, merge or deployment. Next proposed
feature is the conference room approval queue at `/approvals#rooms`.
## UX review 34 — Conference room approval queue, December 23, 2026

Branch `ux/room-approval-queue` from `7304ee7d`. Implementation
`170c07be`. The [six-page comparison](design/room-approval-queue.pdf)
uses synthetic requests. At `/approvals#rooms`, staff can filter by
readiness, find a meeting by title, requester or reference, and follow
competing requests. Each decision opens for review. Feedback returns
to the room section. Decisions still work without JavaScript.

The option to decline competitors starts clear. Series approval leaves
other requests open. Staff can review all waiting dates before a series
decision. The standby review lists every booking it would cancel. The
server compares affected IDs inside the write transaction for standby
confirmation and approval with competing declines. An outdated list
requires a fresh review. Ordinary requests cannot displace bookings.

229 targeted tests passed. 67 checks also passed with 31 earlier UX
branches in a temporary checkout. Application code combined cleanly.
The checkout kept both sets of overlapping status notes for Team,
Door display setup, QR poster, Guest room requests and Guest tracking.
A Starlette test client deprecation warning remains.

Checked 30 Chromium layouts at 320 to 1366 pixels, including dark mode
and high contrast with larger text. Verified keyboard controls, no-script
decline, the comparison at five widths, six PDF pages, Python compilation,
JavaScript syntax, workspace doctor, release note, lock inputs and
whitespace. No physical phone test, full release suite, shared preview
change, merge or deployment. Next proposed feature is the conference
room decision page opened from email at `/rooms/decide/{rid}`.
## UX review 35 — Conference room decisions by email, December 23, 2026

Branch `ux/room-email-decision` from `7304ee7d`. Implementation
`a4d27e5c`. The [six-page comparison](design/room-email-decision.pdf)
uses synthetic meetings and accounts. The page at `/rooms/decide/{rid}`
shows the reference, meeting, hours, approver and what the choice will do.
It flags overlapping requests, decisions for a single date in a series and
moves that would release the original booking. Approval is unavailable for
past, closed or booked hours. An approver can still decline with a reason.

Opening an email link never makes a decision. The POST rechecks the
signed link and approver and compares the reviewed request under a write
lock before saving. A changed meeting requires a fresh choice. Conflicts
omit the other booking's title and reference. Private decision pages
opt out of caching, indexing, referrer sharing and the survey app's
launch settings.

159 targeted tests passed including keyboard and no-script use, stale
decisions, moves, privacy, notifications and survey install settings.
61 checks also passed with 32 prior UX branches in a temporary checkout.
Application code combined cleanly. The checkout retained both versions
of overlapping status notes for Team, Door display setup, QR poster,
Guest requests, Guest tracking and the Conference room approval queue.
A Starlette test client deprecation warning remains.

Checked 40 Chromium layouts at 320 to 1366 pixels including dark mode
and high contrast with larger text. Verified comparison controls at five
widths, PDF page count, Python compilation, JavaScript syntax, workspace
doctor, release note, lock inputs and whitespace. No physical phone test,
real email delivery, full release suite, shared preview change, merge or
deployment. Next proposed feature is the live conference room door display
at `/rooms/display` and `/rooms/display/{token}`.
## UX review 36 — Live conference room door display, December 23, 2026

Branch `ux/room-door-display` from `7304ee7d`. Implementation
`b5ad6716`. The [six-page comparison](design/room-door-display.pdf)
uses synthetic meetings and a local test QR code. Both `/rooms/display`
and the private TV address now show office time, availability, the next
change, a chronological agenda and the public request code. The display
keeps its dark background and respects the title privacy setting.

Contiguous hourly closures now form one interval. They stop free time
and appear as closed while in effect. The live page refreshes at the
office minute boundary. It hides stale information on a failed refresh,
retries and clears the schedule when access ends. Without JavaScript,
the page retains its 60-second refresh.

82 targeted tests passed including a 12-slot day with long titles, a
network failure, recovery, privacy changes and address replacement.
48 checks passed with 33 previous UX branches in a temporary checkout.
Application code combined cleanly. The checkout kept both sets of status
notes for Team, Door display setup, QR poster, Guest requests, Guest
tracking, Room approvals and Room decisions by email. A Starlette test
client deprecation warning remains.

Checked 48 Chromium views at six sizes from 320 to 1920 pixels. All 32
landscape TV and portrait tablet views fit without scrolling, compared
with 13 before. Dense schedules shorten long titles and omit secondary
unit labels. Phones can scroll through the full schedule. Verified the
comparison controls, PDF page count, workspace doctor, Python compilation,
JavaScript syntax, release note, lock inputs and whitespace. No physical
TV or QR scan test, full release suite, shared preview change, merge or
deployment. Next proposed feature is the Wellness breaks approval queue
at `/approvals#wellness`.
## UX review 37 — Wellness break approvals, December 23, 2026

Branch `ux/wellness-approval-queue` from `39774c94`, implementation
`fde92b71`. The [six-page comparison](design/wellness-approval-queue.pdf)
uses synthetic requests. At `/approvals#wellness`, chiefs can search by
employee or section, filter today's breaks and late filings, and check
the full time range and weekly total including pending requests. Both
decisions have a review step with an optional message to the employee.
The server checks that the request is still pending when it writes the
decision. Confirmation and error messages appear in the wellness queue.

110 targeted tests passed on the original base `7304ee7d`. In a temporary
checkout with 34 earlier UX branches, 68 tests passed. Application changes
combined cleanly. Eight overlapping status updates were retained locally.
All four new tests passed again after rebasing onto the latest pickleball
merge. The test client still reports a Starlette deprecation warning.

Checked 30 pairs of Chromium captures across 320, 390, 768 and 1366 pixels,
including dark mode and larger high-contrast text. The feedback shortcut
moves below the content while confirming. Verified the comparison controls,
PDF page count, workspace doctor, Python compilation, JavaScript syntax,
release note, lock inputs and whitespace. No physical phone acceptance,
full release suite, shared preview update, merge or deployment. Next
proposed feature is the wellness decision page opened from email at
`/wellness/decide/{claim_id}`.
## UX review 38 — Wellness decisions by email, December 23, 2026

Branch `ux/wellness-email-decision` from `afe28eb9`, implementation
`b9ad77ad`. The [six-page comparison](design/wellness-email-decision.pdf)
uses synthetic employees and requests. Opening `/wellness/decide/{claim_id}`
still only previews the decision. The page identifies the approver, shows
the full break time and pairs the selected action with its confirmation
button. The employee message is optional and supports line breaks.
Confirmation works without JavaScript. The receipt confirms the saved
decision without asserting that the follow-up email was delivered.

A concurrent decision or withdrawal prevents the update. Expired links
and former approvers see no claim details. The signed page opts out of
caching, indexing, referrer sharing and installation as a start URL.
The manifest block matches room email decisions. The conditional update
matches the Wellness approvals branch.

208 targeted tests passed on the original base `39774c94`. A temporary
checkout combining 35 earlier UX branches passed 42 checks. Application
changes combined cleanly. Nine overlapping status entries were retained
locally. After rebasing on the latest pickleball merge, 30 tests passed
covering the email page and notifications. Starlette still reports a
test client deprecation warning.

Checked 30 before-and-after pairs in Chromium across 320, 390, 768 and
1366 pixels. Verified the comparison controls at five widths, PDF page
count, workspace doctor, Python compilation, release note, lock inputs
and whitespace. No physical phone acceptance, live email delivery test,
full release suite, shared preview update, merge or deployment. Next
proposed feature is Work arrangements at `/approvals#awa`.
## UX review 39 — Work arrangement approvals, December 23, 2026

Branch `ux/work-arrangement-approvals` from `afe28eb9`, implementation
`71598c76`. The [six-page comparison](design/work-arrangement-approvals.pdf)
uses synthetic requests. At `/approvals#awa`, chiefs can search for an
employee or section and filter by period, changes or staffing warnings.
The queue compares the approved and requested schedules, shows the
employee’s note once and links to each period. Coverage warnings remain
advisory. The review explains whether the decision keeps or replaces a
schedule and accepts an optional message to the employee. Confirming a
decision works without JavaScript. Schedule and Annex C links follow
the receipt for the period just decided.

Both decisions and withdrawals now check that the request is still
pending when saving. A failed approval rolls back any attempt to retire
the existing schedule. The English and Filipino tours cover the new
controls.

265 targeted tests passed. In a temporary checkout with 36 earlier UX
branches, 188 tests passed. Application changes combined cleanly.
Ten overlapping status entries were retained locally. The Starlette
test client deprecation warning remains.

Checked 30 Chromium capture pairs at 320, 390, 768 and 1366 pixels,
including dark mode and high contrast with larger text. Verified
the comparison controls at five widths, PDF page count, workspace
doctor, Python compilation, JavaScript syntax, release note, lock
inputs and whitespace. No physical phone acceptance, full release
suite, shared preview change, merge or deployment. Next proposed
feature is the period schedule and Annex C downloads at
`/work-arrangement/schedule`.
## UX review 40 — Period schedule and Annex C, December 23, 2026

Branch `ux/work-arrangement-schedule` from `afe28eb9`, implementation
`f1e6dbf4`. The [six-page comparison](design/work-arrangement-schedule.pdf)
uses synthetic staff and filings. At `/work-arrangement/schedule`, the
selected period leads. The page groups PDF and Excel downloads by date
and explains the bureau-wide scope of Annex C. The files use the existing
exporters. Coverage estimates include pending changes. Search and filing
status filters affect only the roster. The English and Filipino tours
explain the new controls.

Admin No AWA forms show the effective period and the reason printed on
Annex C. Historical rosters link to the current period. Success and
validation feedback return to the selected roster. The approvals link
follows the same eligibility check as the queue.

214 targeted tests passed, including checks of the exported workbook
and PDF. Another 199 passed in a temporary checkout with 37 prior UX
branches. Application changes combined cleanly. Eleven overlapping
status entries were retained locally. The Starlette test client
deprecation warning remains. All five schedule tests passed again
after refining the narrow chart.

Checked 30 Chromium capture pairs at 320, 390, 768 and 1366 pixels,
including dark mode and high contrast with large text. Verified the
comparison controls at five widths, PDF page count, workspace doctor,
Python compilation, JavaScript syntax, release note, lock inputs and
whitespace. No physical phone acceptance, full release suite, shared
preview change, merge or deployment. Next proposed feature is
Who’s in the office today at `/work-arrangement/day`.

## Garden office through phase 10 — December 18, 2026

[Draft #892](https://github.com/jongsky25/css-is/pull/892) stays on
`review/office-garden-studio`. It includes main at e1b59f47. The
[walkthrough and captures](OFFICE_FLOOR_ROUTINES.md#phases-6-to-10) cover
the camera (bc99073f), labels and Studio (92765309), weather (ac294ef9),
companion life (dfea3a0d) and reception (08d0fe29).

The [private preview](https://huggingface.co/spaces/equityinhealth/office-connect-preview)
reported source 08d0fe29 at revision 4c35557a, RUNNING on CPU Basic.
Verified health, preview label, login redirect, anonymous denial, incorrect
password rejection and nine hosted assets against the committed source.
The subsequent handoff commit changes documentation only.

61 focused floor, tour and preview checks passed, along with 17 selected
WebKit journeys and four new guide and reception checks across Chromium
and WebKit. Groups overlap. A Starlette test client deprecation warning
remains. The meeting sign initially blocked aisle taps. All 22 furniture
taps and the two-person handoff passed after moving it. The reception
test now checks the rank badge and literal text after a markup change.
JavaScript syntax, 80 daily schedules, release note and evidence links passed.

The isolated 390 × 844 staged bundle passed a three-check rerun with
login, empty standings, a simulated outage and recovery, Get water, Fiesta,
Night, Jeepney and visits to Printer, Water and Gym. The extra phone harness
disabled service workers for error injection and narrowed the furniture
selector to avoid matching the companion drinking at the dispenser.

Next, check CI on the latest head and review on a physical phone using the
saved preview login. Hosted sign-in and physical Safari remain unverified.
The scores in the walkthrough are samples. Rain still leaves faint sun
patches in the daytime painting. Keep the PR in draft. No production merge
or deployment was authorized.

## Office studio and five visual phases — December 18, 2026

[Draft #892](https://github.com/jongsky25/css-is/pull/892) on
`review/office-garden-studio` includes the latest gym work from d986a14d.
The [five phase walkthrough](OFFICE_FLOOR_ROUTINES.md#five-visual-phases)
covers depth (4bce20a9), camera controls (7c82e303), lighting (fb335973),
companion responses (c6d04f59) and decor (8835164a). The Studio reset
fix is in a581c20a. The follow-up commit only updates documentation.

The [private preview](https://huggingface.co/spaces/equityinhealth/office-connect-preview)
reported source a581c20a at Space revision 47384763, RUNNING on CPU Basic.
Health, login label, anonymous denial, rejection of a wrong preview password
and all eight checked hosted assets passed. A local 390 × 844 walkthrough of
the staged bundle signed in, enabled Fiesta, Night and Lantern, then visited
Printer, Water and Gym. All three bundle checks passed.

The focused final groups passed 61 floor, tour, preview and mobile checks,
15 selected WebKit journeys and 26 Studio and tour checks including reset
on Chromium and WebKit. These groups overlap. A Starlette test client
deprecation warning remains. During development, fixes addressed narrow
feeder taps, invalid template decimals and applying settings before reset
finished. The corresponding tests passed on rerun.

Next, check GitHub CI on the latest head and review Studio and the interactive
floor on a physical phone. The saved preview password is remote only.
Production is unchanged. Keep the PR in draft pending the owner's review
and explicit release instruction.

## Initial garden office preview — December 18, 2026

Branch `review/office-garden-studio` starts at 8803f8f3 after #890.
Commit 3998aebc adds the [garden office and browser captures](OFFICE_FLOOR_ROUTINES.md#garden-office).
The day and night views share one layout. Places, desk breaks and walking routes
use the print cabinet by the left desks and the water dispenser inside the pantry.
The design notes cover future furniture placement, lighting and scale.

The initial 92-test selection had four failures. All four passed on focused
reruns after fixing the doorway test point, delayed movement and overlapping
taps. The final focused groups passed 32 floor and seasonal tests, 29 Chromium
and tour tests and 18 selected WebKit tests with no skips. The test client
emitted a Starlette deprecation warning. The phone captures use Chromium
with synthetic companions. WebKit ran with local browser libraries.
Commit 073d5a99 aligns the Christmas textiles. Three follow-up checks passed,
including a local capture with 18 scripted companions, the seasonal hunt and
the compact tap test at 320, 390 and 430 pixels. The release note, JavaScript
syntax, four screenshot links and diff checks passed.

[Draft #892](https://github.com/jongsky25/css-is/pull/892) is available on the
[private preview](https://huggingface.co/spaces/equityinhealth/office-connect-preview).
The Space at fce3ca24 reported source 456e8963 and RUNNING on CPU Basic.
The health check and login banner passed. Anonymous requests returned 404.
An incorrect synthetic password returned 401. Both paintings, the stylesheet,
movement and terrain scripts and seasonal overlay matched local bytes.
The Hub web page requires a signed-in browser and can show 404 otherwise.

All three preview setup tests passed. A local 390 × 844 Chromium walkthrough
of the staged preview signed in and opened Places → Printer, Water and Gym.
The saved Space password is remote only. Successful hosted sign-in and
physical Safari review remain open. The follow-up to 456e8963 only records
this handoff. Check CI at the latest PR head and review scrolling, furniture
taps and companion movement on the phone. Production remains unchanged.
A release needs the owner's instruction.
## Weekly Championships — December 18, 2026

[Daily Boss Challenge #893](https://github.com/jongsky25/css-is/pull/893)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50311120067)
at 675894ad. It merged as d9596e72 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50314550499)
verified a fresh backup and live version 12.71. Post-deployment
diagnostics passed.

Branch `review/pickleball-weekly-championships` adds
[Weekly Championships and phone captures](OFFICE_GYM_PLAN.md#weekly-championships-phase-40)
in 76abbd17. Open Daily → Weekly Championships. Sum each
day's best Daily Boss score from Monday through Sunday. Earn Dusk,
Polar and Sunburst at 20, 60 and 100 points. The board shows the
five leaders and your rank. Weekly unlocks follow the account.
The selected court stays local. Home has English and Filipino
announcements.

The additive SQLite table `office_gym_week` keeps one row per
account with seven bests for the last week played and the all-time
weekly peak. Only validated Daily Boss finishes can add points.
The separate daily board remains in memory. The deployment package
includes the new server module.

All 176 isolated tests passed on the rebased commit, with no skips
and one Starlette test client deprecation warning. The first run
overlapped the rebase and one browser request could not find the
new template during checkout. The test passed alone, in the
26-test shuffled run (seed 893) and in the full rerun. Six focused
championship tests passed. JUnit, release metadata, dependency locks,
vendor assets, the AI evaluation contract, four JavaScript files,
12 screenshot links and the diff passed.

Synthetic Chromium play covered all three courts and nine phone
sizes. A player went from 80 to 104 points, took first place and
unlocked Sunburst. A new week cleared standings and retained rewards
in a fresh browser. A shorter explanation in landscape keeps the
buttons visible on 320-pixel-high screens.

Next, check draft CI and verify the weekly flow on physical phones.
The shared preview is unchanged. Weekly Championships awaits
separate release authorization.

## Daily Boss Challenge — December 18, 2026

[Co-op Boss Rush #891](https://github.com/jongsky25/css-is/pull/891)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50304114802)
at 9ca53c66. One field map browser test missed the destination
marker on the first attempt. All three map cases passed locally
and the failed GitHub job passed on rerun with the same commit.
The PR merged as d986a14d on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50309880284)
verified a fresh backup and live version 12.70. Post-deployment
diagnostics passed.

Branch `review/pickleball-daily-boss` adds
[Daily Boss Challenge and phone captures](OFFICE_GYM_PLAN.md#daily-boss-challenge-phase-39)
in 615d6ec8. Open Daily → Daily Boss Challenge. Players face
the same eight shots with rotating bosses and rules. Returns,
aim and Perfect timing each earn a point. Bronze, Silver and
Gold start at 8, 14 and 20 out of 24. The companion leaderboard
shows the top five and your own best. Like the room it uses
server memory. Scores reset at office midnight or on restart.
The server scores client timing and lane reports. The three
daily XP goals and personal progress remain separate. Home has
English and Filipino announcements.

All 166 isolated gym, Office floor, tour and What's New tests
passed with no skips and one Starlette test client deprecation
warning. All five focused tests passed. After rebasing, all
20 selected tests passed with shuffle seed 891. JUnit, dependency
locks, vendor assets, release metadata, the AI evaluation contract,
two JavaScript files, 14 screenshot links and the diff passed.

Two synthetic Chromium sessions earned Gold and Silver. A separate
Bronze run kept its best after a scoreless retry and a simulated
network failure. The retry check waited for the old result to
close before reading the new one. Nine emulated phone sizes covered
all twelve boss and rule combinations with a full board and long
names. Tests included stale starts and a midnight refresh.

Next, check CI at the draft head and check shot timing on physical
phones. The shared preview is unchanged. Daily Boss Challenge awaits
release authorization.

## Co-op Boss Rush — December 18, 2026

[Co-op Boss Battle #890](https://github.com/jongsky25/css-is/pull/890)
included the #873 update from main and passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50300092571)
at 4267ff6d. It merged as 8803f8f3 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50302970120)
verified a fresh backup and live version 12.69. Post-deployment
diagnostics passed.

Branch `review/pickleball-coop-boss-rush` adds
[Co-op Boss Rush and phone captures](OFFICE_GYM_PLAN.md#co-op-boss-rush-phase-38)
in 86d0215f. Open Challenge → Co-op Boss Rush to invite a partner.
The team shares three lives against Ember, Pip and Astra. Star energy
carries over. Only partners who beat all three unlock Trinity in
their own browsers. Blocked storage limits the reward to that tab.
Home has English and Filipino announcements.

All 161 isolated gym, Office floor, tours and What's New tests
passed with no skips and one Starlette test client deprecation
warning. Three focused Boss Rush tests passed. All 35 selected
multiplayer and boss tests passed with shuffle seed 890 after the
rebase. JUnit, release metadata, dependency locks, vendor assets,
the AI evaluation contract, four JavaScript files, 14 screenshot
links and the diff passed.

Automated Chromium play used three synthetic accounts. A full
17-return clear unlocked Trinity for both players. The spectator
remained locked out of the reward. Best rally replay showed Pip
and restored Astra. Nine emulated phone sizes passed layout checks
after the equip and replay buttons were placed side by side in
landscape. A reduced-motion reconnect at Pip preserved lives and
energy. Three subsequent misses left Trinity locked.

Next, check CI at the draft head and test the handoffs between
bosses on physical phones. The shared preview is unchanged.
Co-op Boss Rush awaits release authorization.

## Co-op Boss Battle — December 18, 2026

[Co-op Target Rush #889](https://github.com/jongsky25/css-is/pull/889)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50280488564)
at db853733. It merged as 50dce0a9 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50284459259)
verified a fresh backup and live version 12.67. Post-deployment
diagnostics passed.

Branch `review/pickleball-coop-boss` adds
[Co-op Boss Battle and phone captures](OFFICE_GYM_PLAN.md#co-op-boss-battle-phase-37)
in 0a38f3dc. Open Challenge → Co-op Boss Battle to invite a partner.
Face Ember together with three shared lives. The receiver glows.
Perfect timing, smashes and star shots deal extra damage. Alternating
corners sets up a smash for the other partner. The server controls
Ember's attacks and three phases. Co-op battles leave XP, solo court
rewards and other room records unchanged. Home has English and Filipino
announcements.

All 158 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning. Six
focused tests passed during development. All 33 selected live, co-op,
Team Sync, King queue and Target Rush tests passed with shuffle seed 889.
JUnit, release metadata, dependency locks, vendor assets, the AI
evaluation contract, four JavaScript files, 14 screenshot links and
the diff passed.

Chromium used three synthetic accounts and nine emulated phone sizes.
Capturing several screens during fast shots interrupted two automated
rallies. Separating captures from the timing check verified nine Perfect
returns with three lives intact, all 18 replay flights, a rematch and
a loss. A reduced-motion run reconnected during a return, set up a
smash and used a star shot to win in eight returns.

Next, check CI at the draft head and test the corner setup on physical
phones. The shared preview is unchanged. Co-op Boss Battle awaits
release authorization.

## Co-op Target Rush — December 18, 2026

[Team Sync #888](https://github.com/jongsky25/css-is/pull/888)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50276912969)
at 29bcb297. It merged as 2c50c793 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50279296131)
verified a fresh backup and live version 12.66. Post-deployment
diagnostics passed.

Branch `review/pickleball-coop-target-rush` adds
[Co-op Target Rush and phone captures](OFFICE_GYM_PLAN.md#co-op-target-rush-phase-36)
in e68a44d1. Open Challenge → Co-op Target Rush to invite a partner.
Aim at glowing targets for 60 seconds. Share a multiplier up to ×5.
Every fifth target pays double. The server tracks each pair's best
completed score until the room empties or restarts. Solo records,
Co-op Rally Challenge, King streaks and XP stay separate.
Home has English and Filipino announcements.

All 154 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning. Five
focused tests passed. Rebasing preserved the implementation tree.
All 29 selected live, co-op, Team Sync, King queue and Target Rush
tests passed in shuffled order on the rebased commit with seed 888.
JUnit, release metadata, dependency locks, vendor assets, the AI
evaluation contract, three JavaScript files, 13 screenshot links and
the diff passed.

Chromium used three synthetic accounts and nine emulated phone sizes.
The full-minute test included gold targets, reconnecting, replay and
a rematch with 2,600 points to beat. A reduced-motion run checked
an off-target return, spectator re-entry and a disconnect timeout.
The landscape spectator clock was enlarged and retested.

Next, check CI at the draft head and try the timed game on two physical
phones. The shared preview is unchanged. Co-op Target Rush awaits
release authorization.

## Team Sync — December 18, 2026

[Co-op Rally Challenge #887](https://github.com/jongsky25/css-is/pull/887)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50272621777)
at 36200af9 after reconciling this file with the turtle stride release
in #886. It merged as bc411251 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50275502094)
verified a fresh backup and live version 12.65. Post-deployment
diagnostics passed.

Branch `review/pickleball-team-sync` adds
[Team Sync and phone captures](OFFICE_GYM_PLAN.md#team-sync-phase-35)
in fc08e71b. In Co-op Rally Challenge, four consecutive Perfect returns
charge a shield. A lower grade clears partial progress. The full shield
catches the next miss by either player and returns the ball through
the middle. The team keeps its life and rally count. Only player returns
count toward records and shot totals. The recap and best rally replay
include saves. Home has English and Filipino announcements.

All 151 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning. Three
focused tests passed. The tested branch tree matched the rebased
implementation. All 24 selected live, co-op, Team Sync and King queue
tests passed in shuffled order on the rebased commit with seed 887.
JUnit, release metadata, dependency locks, vendor assets, the AI
evaluation contract, four JavaScript files, 11 screenshot links and
the diff passed.

Chromium checks used three synthetic accounts and nine emulated phone
sizes. The pair earned two saves in one nine-return rally, replayed it
and started another run. A reduced-motion run kept the shield through
a reconnect, used it and continued to six returns before testing timeout
and spectator handoff to King of the Court.

Next, check CI at the draft head and try a save on two physical phones.
The shared preview is unchanged. Team Sync awaits release authorization.

## Co-op Rally Challenge — December 18, 2026

[King of the Court #885](https://github.com/jongsky25/css-is/pull/885)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50264148638)
at 37dfd1e1 after the status document was reconciled with the Office
floor release. It merged as 670c5ca7 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50266846289)
verified a fresh backup and live version 12.63. Post-deployment
diagnostics passed.

Branch `review/pickleball-coop-rally` adds
[Co-op Rally Challenge and phone captures](OFFICE_GYM_PLAN.md#co-op-rally-challenge-phase-34)
in bd1b8028. Open Challenge → Co-op Rally Challenge to invite a partner.
Share three lives, take turns serving after a miss and try to beat the
room record. Mint, sky and rainbow effects start at 5, 10 and 20 returns.
The pair's record lasts until the room empties or the server restarts.
XP, singles and King of the Court records stay separate. Home has
English and Filipino announcements.

All 147 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning. Six
focused tests passed after the reconnect counter fix. The tested
branch tree matched the rebased implementation. All 22 shuffled live,
co-op and King queue tests passed on the rebased commit with seed 885.
JUnit, release metadata, dependency locks, vendor assets, the AI
evaluation contract, three JavaScript files, 15 screenshot links and
the diff passed.

Real-time Chromium runs used three synthetic accounts and nine emulated
phone sizes. A 21-return rally reached all three effects. A separate
reduced-motion run covered pausing, reconnecting, timeout and the
spectator moving into King of the Court.

Next, check CI at the draft head and try a shared rally on physical phones.
The shared preview is unchanged. Co-op Rally Challenge awaits release
authorization.

## King of the Court — December 18, 2026

[Boss Rush #884](https://github.com/jongsky25/css-is/pull/884) passed
all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50248932392)
at 7f76d918 and merged as d0973c55 on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50254649351)
verified a fresh backup and live version 12.61. Post-deployment diagnostics
passed.

Branch `review/pickleball-king-of-the-court` adds
[King of the Court and phone captures](OFFICE_GYM_PLAN.md#king-of-the-court-phase-33)
in 2c2a266b. Open Challenge → King of the Court or tap Queue
while watching. Players have 20 seconds to confirm. First to five
defends against the next challenger. Only wins on points extend the
streak. The room record resets when everyone leaves. English and
Filipino Home announcements link to the gym.

The isolated gym, Office floor, tours and What's new suite passed
138 tests with no skips and one Starlette test client deprecation
warning. Five focused tests passed with the final landscape layout
and the new check for a spectator taking the crown. Real-time Chromium
runs used three synthetic accounts and nine emulated phone sizes.
They covered two wins, a missed call, a new defender, interruption of
a replay and a forfeit. JUnit, release metadata, dependency locks,
vendor checks, the AI evaluation contract, two JavaScript files,
13 screenshot links and the diff passed.

Next, check CI at the draft head and try a handoff on physical phones.
The shared preview is unchanged. King of the Court awaits release
authorization.
## Office floor turtle stride

Branch `fix/office-floor-turtle` follows the merge of #865 on 4d094f9b.
The painted turtle's extra body rotation used the moving strip of 16 frames
as its pivot. At 390 × 844 the ground line jumped 27.46 CSS pixels per loop.
The floor and neighborhood now use the painted stride alone for fully grown
turtles. The browser regression failed before the fix and passed for both
forms afterward. All 35 targeted turtle, floor and movement checks passed
with no skips. A synthetic Chromium walk played all 16 frames with no
vertical shift of the stride layer.
All ten [initial checks](https://github.com/jongsky25/css-is/actions/runs/50264732872)
passed on f9ce9b11. The owner authorized merge and deployment of
[the turtle fix](https://github.com/jongsky25/css-is/pull/886) after all
checks pass. Recheck after integrating #885 at 670c5ca7, then verify the
guarded deployment. Physical phone review remains open.

## Office floor next after Boss Rush — December 18, 2026

[Boss Rush #884](https://github.com/jongsky25/css-is/pull/884) merged
as d0973c55. Its [deployment](https://github.com/jongsky25/css-is/actions/runs/50254649351)
verified a fresh backup and live version 12.61. Diagnostics passed.

The owner requested [Office floor #865](https://github.com/jongsky25/css-is/pull/865)
next after #884. The review branch `review/floor-character-motion`
now includes d0973c55. All ten [previous checks](https://github.com/jongsky25/css-is/actions/runs/50246566984)
passed on bc1cc593. The combined tree kept the same 52 Office files in
the PR diff. The release note, JavaScript syntax, walking routes, routines
and whitespace checks passed.

On 1b730b2c, 145 combined local checks passed. The [GitHub phone
journey](https://github.com/jongsky25/css-is/actions/runs/50255759828/job/155001780496)
found a companion blocking the feeder before anyone arrived at the
window. A young companion at the violet lantern reproduced the problem
at 390 × 844. The upper window now accepts taps above the passing
artwork. The lower sill stays behind companions so the head below
remains tappable. Chromium and WebKit share the regression test.
The phone furniture journey, lantern check and 11-width sweep passed
locally. The PR is ready for review.

Use the manual release order. GitHub has no native merge queue or
auto-merge enabled here. Check the refreshed CI on this PR and confirm
the base is still current before any authorized production merge.
See [phone review notes](OFFICE_FLOOR_ROUTINES.md#pinch-zoom-on-phones).
Physical phone review remains open.

## Boss Rush — December 18, 2026

[Signature Lab #883](https://github.com/jongsky25/css-is/pull/883)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50245786369)
at 051034d0 and merged as 28f7744e on the owner's instruction.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/50248047749)
verified a fresh backup and live version 12.60. Post-deployment
diagnostics passed.

Branch `review/pickleball-boss-rush` adds
[Boss Rush and phone captures](OFFICE_GYM_PLAN.md#boss-rush-phase-32)
in bb783d27. Cup → Bosses → Boss Rush starts a run against Ember, Pip
and Astra with three lives and a three-point target per opponent.
Star charge carries over. Clearing all nine points unlocks the Eclipse
court. Individual boss wins, Cup progress and XP stay separate.
English and Filipino Home announcements link to the gym.

All 134 isolated gym, Office floor, tours and What's new tests passed
without skips and with one Starlette test client deprecation warning.
The tested base and #883 merge had identical trees. A real-time Chromium
run with automated input and two synthetic accounts verified an invitation
during play, resume, all three bosses, a Comet counter, the correct
opponent in a replay and equipping Eclipse. Additional checks covered
nine emulated phone sizes, loss, restart, account isolation, blocked
storage and malformed progress. JUnit, release metadata, dependency locks,
vendor checks, the AI evaluation contract, four JavaScript files,
14 screenshot links and the diff passed.

Next, check CI at the draft head and try Boss Rush on a physical phone.
The shared preview is unchanged. Boss Rush awaits release authorization.

## Signature Lab — December 18, 2026

[Signature Shots #882](https://github.com/jongsky25/css-is/pull/882) passed
all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50241962515)
at 06fb086c and merged as 2dfb261c on the owner's instruction. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50244140502)
verified a fresh backup and live version 12.59. Post-deployment
diagnostics passed.

Branch `review/pickleball-signature-lab` adds
[Signature Lab and phone captures](OFFICE_GYM_PLAN.md#signature-lab-phase-31)
in 75b521b1. In Practice, pick Comet, Frost or Orbit. Two attacks and
two defenses use the singles shot controls and flight rules. The best
medal per shot stays in this browser for the current account. The lab
awards no XP. English and Filipino Home announcements link to the gym.

All 131 existing gym, Office floor, tours and What's new tests passed.
Both new Signature Lab browser tests passed separately. Neither run had
skips. Each reported the Starlette test client deprecation warning.
Additional checks covered nine emulated phone sizes, reduced motion,
weak and Good contact, medal thresholds and a real-time Frost run
interrupted by an invitation from a second synthetic account. JUnit,
release metadata, dependency locks, vendor files, the AI evaluation
contract, three JavaScript syntax checks, 12 screenshot links and the
diff passed.

Next, check CI for the draft head and try Signature Lab on a physical
phone. The shared preview is unchanged. Signature Lab awaits release
authorization.

## Signature Shots — December 18, 2026

[Doubles Cup #881](https://github.com/jongsky25/css-is/pull/881)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50238329700)
at 5beb9aea and merged as f941ad85 on the owner's instruction. The
[deployment and live-version check](https://github.com/jongsky25/css-is/actions/runs/50240227624)
runs the full suite because main also received #874 after the PR branched.

Branch `review/pickleball-signature-shots` adds
[Signature Shots and phone captures](OFFICE_GYM_PLAN.md#signature-shots-phase-30)
in 097f28f7. Perfect hits and longer rallies charge a star in solo, Cup,
League and live singles. Tap it at six charges and aim for Comet, select
Dink for Frost or Lob for Orbit. The live room checks each player's
energy and derives shot type and spin. Shot Coach, highlights, spectating,
reconnects and Rally Retry preserve the relevant shot state. English and
Filipino Home announcements link to the gym.

All 131 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning. The
expanded counterplay and retry checks passed separately. A real-time
13-hit rally with automated input and three synthetic accounts verified
all three shots, both players, a spectator, Shot Coach and replay.
A second run waited for the server to confirm the sixth hit before
disconnecting and verified a full meter and an incoming Orbit across
two reconnects. Checks also covered nine emulated phone sizes, reduced
motion, JUnit, release metadata, six JavaScript files, 12 screenshot
links and the diff.

Next, check CI at the draft head and try the star on a physical phone.
The shared preview is unchanged. Signature Shots awaits release authorization.

## Doubles Cup — December 18, 2026

[League #880](https://github.com/jongsky25/css-is/pull/880)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50234938018)
at 57e59a55 and merged as c2d116e1 on the owner's instruction. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50236857443)
verified a fresh backup and live version 12.56. Post-deployment
diagnostics passed.

Branch `review/pickleball-doubles-cup` adds
[Doubles Cup and phone captures](OFFICE_GYM_PLAN.md#doubles-cup-phase-29)
in f6afcc5d. Open the level above Play solo, then Doubles → Doubles Cup.
Face three faster pairs in turn. Each third clean assist sends a topspin
drive toward the open corner. Saves leave chemistry unchanged. Completed
rounds, chemistry and titles are saved per account in this browser.
English and Filipino Home announcements link to the gym.

All 125 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning. All
four Doubles tests passed separately after clearing a stale drive
indicator and checking the team pause label and single-match rematches.
Additional checks covered 9,000 simulated points, nine emulated phone
sizes, wins, elimination, blocked storage and stale results. Two synthetic
accounts and automated input verified invitations before and during play
and a real-time three-match title run. JUnit, release metadata, three
JavaScript syntax checks, eight screenshot links and diff checks passed.

Next, check CI at the draft head and try a cup on a physical phone.
The shared preview is unchanged. Doubles Cup awaits release authorization.

## Pickleball League — December 18, 2026

[Rally Retry #879](https://github.com/jongsky25/css-is/pull/879)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50231303643)
at 27873e69 and merged as c7179590 on the owner's instruction. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50233091308)
verified a fresh backup and live version 12.55. Post-deployment
diagnostics passed.

Branch `review/pickleball-league` adds
[Pickleball League and phone captures](OFFICE_GYM_PLAN.md#pickleball-league-phase-28)
in 117c74cb. Choose Cup → League for eight matches per season, standings,
promotion and relegation across four divisions. First place unlocks a
court for that division. The browser saves season results and titles
per account. English and Filipino Home announcements link to the gym.

All 123 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning.
Additional checks covered 10,000 simulated seasons, nine emulated phone
sizes and a real-time title match with automated input, two synthetic
accounts and invitations. A separate check found blank League court
previews in Records. After fixing them, both League tests and the
four-theme equip and reload check passed. JUnit, release metadata,
JavaScript syntax, 13 screenshot links and diff checks passed.

Next, check CI on the draft head and try the League on a physical phone.
The shared preview is unchanged. League awaits release authorization.

## Rally Retry — December 18, 2026

[Kitchen Battles #878](https://github.com/jongsky25/css-is/pull/878)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50224562581)
at 59a17d0b and merged as 328e660a on the owner's instruction. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50229519494)
verified a fresh backup and live version 12.54. Post-deployment
diagnostics passed.

Branch `review/pickleball-rally-retry` adds
[Rally Retry and phone captures](OFFICE_GYM_PLAN.md#rally-retry-phase-27)
in b68d5a96. Choose Retry rally after a regular solo loss to play the
final point from the same serve. The opponent remembers earlier points
and reacts to changed returns. Attempts leave the original results,
records, coach and replays intact. English and Filipino Home announcements
link to the gym.

After updating the missed-serve check for the new playable option, all
121 isolated gym, Office floor, tours and What's new tests passed on
rerun with no skips and one Starlette test client deprecation warning.
Checks covered all 32 opponent and difficulty pairings, seven emulated
phone sizes and a separate simulation of 3,200 points. A real-time
match with automated input and two synthetic accounts checked three
tries, unchanged records, highlights and invitations. All eight styles
also passed a separate missed-serve check with storage blocked. JUnit,
release note, three JavaScript syntax checks, eight screenshot links
and diff checks passed.

Next, review CI at the branch head and try a long rally on a physical
phone. The shared preview is unchanged. Rally Retry awaits release
authorization.

## Kitchen Battles — December 18, 2026

[Spin Master #877](https://github.com/jongsky25/css-is/pull/877)
passed all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50221255965)
at bf7a73f3 and merged as 845b4a07 on the owner's instruction. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50223115657)
verified a fresh backup and live version 12.53. Post-deployment
diagnostics passed.

Branch `review/pickleball-kitchen-battles` adds
[Kitchen Battles and phone captures](OFFICE_GYM_PLAN.md#kitchen-battles-phase-26)
in fde4fc16. Choose Practice → Kitchen Battles → Play to 3. Dink to
opposite corners with Good timing or better, then smash into the opening.
Block a drive or overhead with any aim button. Completed matches save
the best rally per account in this browser and count toward practice
combos. English and Filipino Home announcements link to the gym.

All 120 isolated gym, Office floor, tours and What's new tests passed
without skips. One Starlette test client deprecation warning remains.
Chromium phone emulation covered eleven menu sizes, touch and keyboard
input, reduced motion, paused flights, blocks, replay, a rematch and
returning to solo. A real-time match with two synthetic accounts and
automated input checked invitations during setup and play. A separate
run tested early exit and blocked storage. Of 3,375 simulated sequences
of three returns, exactly the 54 valid sequences won. JUnit, release note,
three JavaScript syntax checks, eight screenshot links and diff checks passed.

Next, review CI on the branch head and try the block timing on a physical
phone. The shared preview is unchanged. Kitchen Battles awaits release
authorization.

## Spin Master — December 18, 2026

[Spin Lab #876](https://github.com/jongsky25/css-is/pull/876) passed
all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50216573313)
at c9343202 and merged as 169b16ba on the owner's instruction. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50219634144)
verified a fresh backup and live version 12.52. Post-deployment
diagnostics passed.

Branch `review/pickleball-spin-master` adds
[Spin Master and phone captures](OFFICE_GYM_PLAN.md#spin-master-phase-25)
in 842b6790. Tap the level above Play solo and select Spin Master at any
difficulty. The opponent changes spin and pace, anticipates repeated
shots and gives tips between points. Rivals tracks each difficulty.
After a loss, Shot Coach offers Spin Lab. The six tour opponents,
Gold requirements, Cup draws and daily rotation are unchanged.
English and Filipino Home announcements link to the gym.

All 119 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning.
Four focused tests passed again after clearing stale tips on winners
and switching the phone test to touch controls. Chromium emulation
checked the picker at 16 sizes and opening rallies on all four levels.
A real-time first-to-five match with synthetic accounts and automated
input verified replay spin, Shot Coach, Spin Lab and Rivals. A separate
simulation checked 40,000 controlled replies. JUnit, release note,
five JavaScript syntax checks, nine screenshot links and diff checks passed.

Next, review CI on the branch head and try switching corners against
Spin Master on a physical phone. The shared preview is unchanged.
Spin Master awaits release authorization.

## Spin Lab — December 18, 2026

[Spin Shots #875](https://github.com/jongsky25/css-is/pull/875) passed
all ten [checks](https://github.com/jongsky25/css-is/actions/runs/50207606836)
at b0515714 and merged as e8b4846a on the owner's instruction. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50215012141)
verified a fresh backup and live version 12.51. Post-deployment
diagnostics passed.

Branch `review/pickleball-spin-lab` adds
[Spin Lab and phone captures](OFFICE_GYM_PLAN.md#spin-lab-phase-24)
in fa90b2c6. Choose Spin Lab under Practice and tap Start drill.
Three illustrated lessons lead into five mixed shots. The last three
hide the counter and test each spin once. Match the counter and target
with Good timing or better. Finish all eight to earn up to 24 pickleball
XP. The daily rotation is unchanged. English and Filipino Home
announcements link to the gym.

All 118 isolated gym, Office floor, tours and What's new tests passed
with no skips and one Starlette test client deprecation warning.
Chromium phone emulation covered ten screen sizes, touch, keyboard,
reduced motion, pause, retry, Coach and scoring. Two controlled runs
scored 8/8 and 4/8. A real-time run with synthetic accounts and automated
input earned 24 XP and checked live invitations during a lesson and
a flight. A separate simulation verified 8,000 outcomes across all six
final spin orders. JUnit, release note, six JavaScript syntax checks,
eight screenshot links and diff checks passed.

Next, review CI at the branch head and try the last three balls on a
physical phone. The shared preview is unchanged. Spin Lab awaits
release authorization.

## Spin shots — December 18, 2026

[Rally Frenzy #872](https://github.com/jongsky25/css-is/pull/872) merged
on the owner's instruction as b3b6dd81. The branch incorporated the travel
processing release and kept both announcements in English and Filipino.
All ten [checks](https://github.com/jongsky25/css-is/actions/runs/50204500293)
passed at c85a7f74. The [deployment](https://github.com/jongsky25/css-is/actions/runs/50206768801)
verified a fresh backup and live version 12.50. Post-deployment diagnostics passed.

Branch `review/pickleball-spin` adds
[Spin shots and phone captures](OFFICE_GYM_PLAN.md#spin-shots-phase-23)
in ab89749a. Tap Spin before aiming or use T, B, C or F. Perfect timing
maximizes spin. A new serve or clutch save stays flat. Live opponents,
spectators, replays and Shot Coach share the confirmed choice. English
and Filipino Home announcements link to the gym.

All 116 isolated gym, Office floor, tours and What's new tests passed
with zero skips and one Starlette test client deprecation warning.
Chromium phone emulation covered portrait and landscape layouts, touch,
keyboard, reduced motion and a three-browser match. A separate live
test used synthetic accounts to check a delayed backspin lob, reconnect
and a retried topspin shot. JUnit, release note, JavaScript syntax,
eight screenshots, the [drive comparison](evidence/gym/spin-comparison.webp)
and diff checks passed.

Next, review CI at the branch head and check spin selection in a fast
rally on a physical phone. The shared preview is unchanged. Spin Shots
awaits release authorization.

## Rally Frenzy — December 18, 2026

[PR #871](https://github.com/jongsky25/css-is/pull/871) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50196211735)
at 02d424c8. It merged as 97b74d50 on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50198474093)
verified a fresh backup and live version 12.48. Doubles is live.
Post-deployment diagnostics passed.

Branch `review/pickleball-frenzy` adds
[Rally Frenzy and phone captures](OFFICE_GYM_PLAN.md#rally-frenzy-phase-22)
in b90eac4e. Choose Rally Frenzy from Practice. Aim for 12 targets in
three waves with tighter timing and faster balls. Every fourth shot pays
double. The best score stays with the account in this browser. English
and Filipino Home announcements link to the gym.

Chromium phone emulation covered ten viewport sizes, reduced motion,
keyboard and touch input, pausing, live invitations, account isolation
and blocked storage. A real-time run with automated input earned 3,000
points and a Perfect combo of 12. A controlled run earned 2,300 points
with eight scoring shots. The isolated gym, Office floor, tours and
What's new suite passed 112 tests with zero skips and one Starlette
test client deprecation warning. JUnit, release note, JavaScript syntax,
seven screenshot links and diff checks passed.

Next, review CI at the branch head and check the fastest bonus shot on
a physical phone. No shared preview or production deployment for Rally
Frenzy. Release awaits authorization.

## Travel processing videos — December 17, 2026

PR #853 (Supplies video) merged on the owner's instruction and deployed. Owner then asked for the travel processing
videos: review, verify, receive and pre-audit, English and Filipino (2,373 ElevenLabs credits), recorded with sample
claims, shared "anyone with the link", linked in `tours.VIDEOS`; What's new tells the Administrative Section only.
Next: CI; merge on owner instruction.

## Pickleball Doubles — December 18, 2026

[PR #870](https://github.com/jongsky25/css-is/pull/870) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50192577693)
at 0155aea3. It merged as 4a13936f on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50194984251)
verified a fresh backup and live version 12.47. Paddle Workshop is live.
Post-deployment diagnostics passed.

Branch `review/pickleball-doubles` adds
[Doubles and phone captures](OFFICE_GYM_PLAN.md#doubles-phase-21)
in c6ddebbd. Open the difficulty menu, choose Doubles and play either
side with your companion against Ember and Astra. Alternate returns for
a team combo. The partner can rescue one middle miss per point. Team
results are separate from XP and Tour progress. English and Filipino
Home announcements link to the gym.

Chromium phone emulation covered both sides, all difficulties, three
companion types, portrait and landscape, reduced motion, pausing, replay,
rematch and returning to singles. A real-time match with automated input
finished 5–0 with 11 player returns, nine partner hits and a ×4 team combo.
The isolated gym, Office floor, tours and What's new suite passed 110 tests
with zero skips and one Starlette test client deprecation warning. JUnit,
release note, JavaScript syntax, screenshot links and diff checks passed.

Both phone cases passed again after adding opponent callout and rescue
control assertions to [PR #871](https://github.com/jongsky25/css-is/pull/871).

Next, review CI on the branch head and verify partner visibility and touch
timing on a physical phone. No shared preview or production deployment
for Doubles. Release awaits authorization.

## Paddle Workshop — December 18, 2026

[PR #869](https://github.com/jongsky25/css-is/pull/869) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50189201351)
at 3bef93f2. It merged as fafd6ed7 on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50191558487)
verified a fresh backup and live version 12.46. Post-deployment diagnostics
passed. Boss Battles is live.

Branch `review/pickleball-workshop` adds
[Paddle Workshop and phone captures](OFFICE_GYM_PLAN.md#paddle-workshop-phase-20)
in 8531c13c. Tap your level and open Paddle Workshop from Records. Mix
one paddle, one trail and one hit effect. Four choices are available at
the start and eight unlock from existing records. Equipment changes
only your own view and stays with your account in this browser. English
and Filipino Home announcements link to the gym.

Chromium phone checks covered portrait and landscape, reduced motion,
locked previews, account isolation, reloads, invalid and blocked storage,
two tabs, a live match with a spectator and an automated eight-shot drill
in real time. A 31-shot rally confirmed the electric glow with Prism.
The isolated gym, Office floor, tours and What's new suite passed 108
tests with zero skips and one Starlette test client deprecation warning.
JUnit, release note, JavaScript syntax, SVG, capture links and diff checks
passed.

Next, review CI at the branch head and check the preview and paddle
visibility on a physical phone. No shared preview or production deployment
for Paddle Workshop. Release awaits authorization.

## Pickleball Boss Battles — December 18, 2026

[PR #868](https://github.com/jongsky25/css-is/pull/868) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50185026204)
at 785db5f9. It merged as 91ac4fdb on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50187611709)
verified a fresh backup and live version 12.45. Post-deployment diagnostics
passed. Survival is live.

Branch `review/pickleball-bosses` adds
[Boss Battles and phone captures](OFFICE_GYM_PLAN.md#boss-battles-phase-19)
in feea2889. Open Gym Cup → Bosses or use the Court themes shortcut.
Ember, Pip and Astra have signature shots, three phases and a court
reward each. Unlocks stay with your account in this browser. Perfect
combos count toward Solo & Cup. Boss matches leave Cup runs, XP,
daily goals and rival records unchanged. Home links to the gym in
English and Filipino.

Chromium phone tests covered all three victories, a loss, replays,
rematches, account isolation and equipping courts across reloads.
Two real-time automated matches ended 5–0 against Ember. The second
confirmed the landscape results fix. Separate checks covered damaged
and blocked storage and updates between tabs. The isolated gym, Office
floor, tours and What's new suite passed 106 tests with zero skips
and one Starlette test client deprecation warning. JUnit, release note,
JavaScript syntax, capture links and diff checks passed.

Next, review CI at the branch head and try each counter on a physical phone.
Boss Battles has no shared preview or production deployment. Release
awaits authorization.

## Pickleball Survival — December 18, 2026

[PR #867](https://github.com/jongsky25/css-is/pull/867) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50176604548)
at f7439917. It merged as 889bb283 on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50183697892)
verified a fresh backup and live version 12.44. Post-deployment diagnostics
passed. Target Rush is live.

Branch `review/pickleball-survival` adds [Survival and phone captures](OFFICE_GYM_PLAN.md#survival-phase-18)
in 721e3b12. Start with three lives and earn a heart every five consecutive
Perfect shots, up to four lives. A miss costs one life while the pace and
return count carry over. The fastest incoming ball takes 660 ms. Practice
shows a personal best for each game per account in this browser. Shot Coach
and Practice Perfect combos work in Survival. XP and daily goals are
unchanged. English and Filipino Home announcements link to the gym.

In a real-time automated game, 28 returns earned three extra lives and
reached 2.09× speed. Two misses at 18 returns preserved the pace and the
player regained both hearts. A 500-return simulation checked the speed cap.
Other checks covered six phone sizes in Chromium, blocked and damaged
storage, account isolation, two-tab updates, stopping early and retries.
The isolated gym, Office floor, tours and What's new suite passed 105
tests with zero skips and one Starlette test client deprecation warning.
JUnit, release note, JavaScript syntax, capture links and diff checks passed.

Next, review CI at the branch head and try the faster rallies on a physical
phone. No shared preview or production deployment for Survival. Release
awaits authorization.

## Target Rush — December 18, 2026

[PR #866](https://github.com/jongsky25/css-is/pull/866) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50168914332)
at 020bc6ca. It merged as afbc29e4 on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50174978005)
verified a fresh backup and live version 12.43. Post-deployment diagnostics
passed. Perfect shot combos are live.

Branch `review/pickleball-target-rush` adds [Target Rush and phone captures](OFFICE_GYM_PLAN.md#target-rush-phase-17)
in 59fba081. Practice offers a 60-second game with moving targets, a
multiplier up to ×5 and a double-value gold target every fifth feed.
Completed runs save a high score per account in the current browser.
Shot Coach and Practice Perfect combos work here. XP, daily goals and
eight-ball drill records are unchanged. English and Filipino Home
announcements link to the gym.

An automated full minute in Chromium phone emulation hit 25 targets for
14,000 points. The check compared every displayed target position and
reward to the score. Additional checks covered six phone sizes, two-tab
updates, damaged and blocked storage, hidden-tab pauses, retries, account
isolation, reduced motion and a shot in flight at the buzzer.
The isolated gym, Office floor, tours and What's new suite passed 103
tests with zero skips and one Starlette test client deprecation warning.
Three focused checks passed after the final high-score layout adjustment.
JUnit, release note, JavaScript syntax, capture links and diff checks passed.

Next, review CI at the branch head and try the faster feeds on a physical
phone. No shared preview or production deployment for Target Rush.
Release awaits authorization.

## Perfect shot combos — December 18, 2026

[PR #864](https://github.com/jongsky25/css-is/pull/864) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50098541143)
at 560b892f. It merged as a456116f on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50166298598)
verified a fresh backup and live version 12.42. Post-deployment diagnostics
passed. Clutch mode is live.

Branch `review/pickleball-combos` adds [Perfect shot combos and phone captures](OFFICE_GYM_PLAN.md#perfect-shot-combos-phase-16)
in 810f278f. Each player's consecutive Perfect returns build a badge,
paddle effects and chimes at 2, 3, 5 and 8. Completed games save personal
bests per browser and account for Solo & Cup, Live, Practice and Clutch.
Scoring and XP are unchanged. English and Filipino Home announcements
link to the gym.

The isolated gym, Office floor, tours and What's new suite passed 101
tests with zero skips and one Starlette test client deprecation warning.
Chromium phone emulation covered all tiers, muting, reduced motion,
account isolation and a live game with two players and a spectator.
A two-tab check covered damaged records, blocked storage and recovery.
After the suite, the landscape results layout was adjusted and both
rounds of a shortened Cup fit without scrolling at 568 × 320 and 320 × 568.
Four focused browser tests passed again after the layout change. JUnit,
release note, JavaScript syntax, capture links and diff checks passed.

Next, review CI at the branch head and try a combo on a physical phone.
No shared preview or production deployment for combos. Release awaits
authorization.

## Pickleball Clutch mode — December 17, 2026

[PR #863](https://github.com/jongsky25/css-is/pull/863) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50093143810)
at 3cf18a40. It merged as b5029ddf on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50096272153)
verified a fresh backup and live version 12.41. Post-deployment diagnostics
passed. Solo rivalries are live.

Branch `review/pickleball-clutch` adds [Clutch mode and phone captures](OFFICE_GYM_PLAN.md#clutch-mode-phase-15)
in 5e5008c4. Three starting scores and four difficulties offer 12 stars
per account in the current browser. These short games leave XP, daily
goals, Cup and rivalry records unchanged. English and Filipino Home
announcements link to the gym.

Chromium play covered all three Beginner scenarios including a comeback
from 0–4, a paused loss, retries, replays, Shot Coach and reduced motion.
Retry keeps the original difficulty after browsing another one. A separate
phone check covered seven emulated sizes. A simulation verified all 12
awards. Tests also covered repeat wins, account isolation, damaged records
and blocked storage. The isolated gym, Office floor, tours and What's new
suite passed 99 cases with zero skips and one Starlette test client
deprecation warning. JUnit, release note, JavaScript syntax, screenshot
link and diff checks passed.

Next, review CI for the branch head and try a comeback on a physical
phone. No shared preview or production deployment for Clutch mode.
Release awaits authorization.

## Office floor performance and visual review — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` has a [pinch comparison and screenshots](OFFICE_FLOOR_ROUTINES.md#pinch-zoom-on-phones).
A two-finger gesture transforms the live Office floor and commits its
size on release. In three Chromium comparisons with 25 synthetic
companions, map width writes fell from 48 to one per gesture. Median
layout count fell from 53 to three. Zoom symbols are larger and Places
and Tools use spare toolbar space. A fixed spacing increase wrapped the
toolbar at 375 px during development, so the buttons now expand flexibly.

The [Chromium machine visit check](https://github.com/jongsky25/css-is/actions/runs/50242433170/job/154958199638)
at 3863170c found a stale rolling chair after reduced motion was enabled.
Without CSS completion events, two chairs kept the marker locally.
The floor now clears rolling markers when motion stops, including on a
skipped walking frame. Relying on the preference event alone missed fast
changes. With animation events blocked in WebKit, all five repetitions
cleared both chairs. The machine test now checks the state immediately
after the switch. The Chromium pinch test waits for the displayed scale
before checking midpoint movement, release, cancellation and zoom buttons.

During this pass, 70 selected local checks passed across two groups,
including phone search, gestures, walks and conversations. Touch checks
used nine viewport sizes per browser in Chromium and WebKit. The toolbar
remained one row with 44 px minimum targets. The Starlette test client
emitted a deprecation warning. Tests used isolated data.

On a further run at f5fa12cd, an enlarged companion in the aisle
intercepted a tap on the window watcher in Fit floor at 320 × 568.
The watcher now sits slightly closer to the feeder and above passing
companions, including on hover. In Chromium, ten nearby positions at
each of 11 widths from 320 to 1,200 px left both centers tappable.
The shared Chromium and WebKit window test exercises the feeder and
both companions. The furniture phone journey passed on rerun.

Next, review CI on the PR head and try the crowded floor on a physical
phone. Check pinch and drag, Fit → Me, search above the native keyboard
in both orientations and walking past a conversation. No phone was
attached to the workspace. No merge, shared preview or deployment.

## Office camera transitions — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [interruptible camera movement and a phone recording](OFFICE_FLOOR_ROUTINES.md#camera-movement-between-views)
in de532702. In the Office, Places, People, Me and starting Follow
move the view in at most 320 milliseconds. Dragging or pinching takes
over from the visible position. Slow-device mode and reduced motion
skip the glide. In a further rotation check, the TV went out of view
when the phone turned during the glide. The camera now uses the selected
destination again after the screen dimensions change. Chromium and
WebKit passed the rotation, motion preference and exit checks. A
two-finger Chromium pinch also took over without a visible jump.

The [Me check](https://github.com/jongsky25/css-is/actions/runs/50238649794/job/154945634202)
on 727c585d found the companion off-screen after Fit floor → Me.
The [glide check](https://github.com/jongsky25/css-is/actions/runs/50239875007/job/154949860712)
also failed on 5df27fcf. Using the Ubuntu 26.04 WebKit build alone
did not reproduce either issue. The [camera coordinates](https://github.com/jongsky25/css-is/actions/runs/50241026075/job/154953596857)
from 5180a0ac matched a second toolbar row. Adding 1 px letter spacing
at 390 × 844 reproduced both the change from 56 to 103 px and the
off-screen position. The wider Fill screen label caused a resize as
the camera moved. Fit and Fill now share a fixed width. A regression
test checks toolbar height and visibility across three cycles. The
experimental scroll anchoring change was removed.

All 63 selected tests passed locally. Separate Chromium and WebKit touch
checks covered nine screen sizes each with 25 synthetic companions.
Interrupting a zoom from Fit floor originally shifted the map by up to
91 CSS pixels. After adjusting the motion, the largest shift in six
Chromium samples was below one pixel. WebKit used the workspace Linux
libraries. JUnit reported no skips or failures. The Starlette test client
issued a deprecation warning. JavaScript syntax, route, routine, recording,
link, release note and diff checks passed.

Next, check the new GitHub run, especially WebKit. Try Fit floor → Me,
interrupting a glide and searching with the keyboard open on a physical
phone. No merge, shared preview or deployment.

## Office camera return — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [the Me button and phone recording](OFFICE_FLOOR_ROUTINES.md#returning-to-your-companion)
in 8b621cfe. The button points toward an off-screen Office companion.
One tap recenters and highlights the companion while preserving the
current walk, seat and Follow setting. It keeps close zoom levels and
brings a wider overview up to Fill screen.

[All ten checks](https://github.com/jongsky25/css-is/actions/runs/50236087137)
passed for the preceding phone search update, 27570f2b. Local verification
passed 61 selected cases including visitors, camera gestures, zoom,
direction changes and keyboard use. Additional Chromium and WebKit touch
checks used 25 synthetic companions and nine viewport sizes per engine
from 320 × 568 to 1366 × 768. All seven toolbar controls stayed in a
single row with targets at least 44 × 44 CSS pixels. A separate animated
walk in each engine changed the arrow once when crossing the right edge.
WebKit used workspace Linux libraries. JUnit reported no failures or
skips. The Starlette test client issued a deprecation warning. Route,
routine, syntax, release note, recording, link and diff checks passed.

Next, review CI for the new head. On a physical phone, try searching
with the keyboard open, tapping a result, then returning with Me in both
orientations. No merge, shared preview or deployment.

## Office People on phones — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [Here now, keyboard controls and phone captures](OFFICE_FLOOR_ROUTINES.md#people-search-on-a-phone)
in df9013ff. People uses the visible screen area above the keyboard.
Here now filters by the existing Office page presence signal. Pressing
Search selects a single match or focuses the first of several choices.

[All ten checks](https://github.com/jongsky25/css-is/actions/runs/50234128672)
passed at the previous People commit, b6d36ca5. Local verification passed
59 selected cases, including live arrivals and departures, text composition,
camera gestures, room changes and visits from other scenes. Separate
Chromium and WebKit touch checks used 25 synthetic companions at six
sizes each with simulated keyboard dimensions. WebKit used the workspace
Linux libraries. JUnit reported no failures or skips. The Starlette test
client emitted a deprecation warning. Route, routine, JavaScript syntax,
release note, recording, screenshot, link and diff checks passed.

Next, review CI for the new head and verify search, keyboard dismissal
and tapping a result on a physical phone in both orientations. The cloud
checks simulated the visual viewport. No merge, shared preview or deployment.

## Office companion search — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [People search and a phone recording](OFFICE_FLOOR_ROUTINES.md#finding-companions)
in f4e70286. Open Places → People to find an Office companion by name
or team. Selecting a result moves the camera and highlights the companion
for five seconds. The roster uses existing presence and room information.
It loads nearby portraits only and shows initials in the slow-frame fallback.

[All ten checks](https://github.com/jongsky25/css-is/actions/runs/50230931688)
passed at the preceding Places update, 18fc8123. Local checks passed for
57 selected cases, including search, room changes, reduced motion, keyboard
focus, visitors, camera gestures and crowded rooms. Chromium and WebKit
also passed separate touch checks with 25 synthetic companions at six
sizes each, from 320 × 568 to 1366 × 768. WebKit used workspace Linux
libraries. JUnit reported no failures or skips. The Starlette test client
issued a deprecation warning. JavaScript syntax, route, routine, release
note, recording, link and diff checks passed.

The throttled Chromium comparison showed quicker opening with initials
but slower filtering. Next, review CI for the new head and check search
with the keyboard open, scrolling and camera gestures on a physical
phone. No merge, shared preview or deployment.

## Office places and camera follow — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [the floor plan, nine shortcuts and a phone recording](OFFICE_FLOOR_ROUTINES.md#office-places-and-camera-follow)
in 42e3edcc. Places changes the view without sending a move or leaving
a seat. Visitors can browse while their companion stays in another scene.
Office companions have a live marker and an optional follow camera.

[All ten checks](https://github.com/jongsky25/css-is/actions/runs/50224055261)
passed at the preceding window update, 3c5b59a5. The initial local run
exposed a visitor test using an in-office account and an intermittent
occupied desk in the light test. The visitor check now covers both
accounts. The desk check uses only its two scripted companions. All 54
selected tests passed on rerun, including phone camera gestures, the café
follow control, other settings, and the new guide in Chromium and WebKit.
Both engines also passed separate touch checks of all nine views at
320 × 568, 375 × 667, 390 × 844, 430 × 932, 844 × 390 and 1366 × 768.
WebKit used workspace Linux libraries. The final JUnit reports had no skips
or failures. The Starlette test client issued a deprecation warning. Route,
routine, JavaScript syntax, SVG, recording, release note and diff checks passed.

Next, review CI on the new head and check Places, following, dragging
and pinching on a physical phone. No merge, shared preview or deployment.

## Office window wildlife — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [the center window and a day and night recording](OFFICE_FLOOR_ROUTINES.md#wildlife-at-the-center-window)
in e793d0ff. Tap the feeder to watch a bird visit for seeds or fireflies
after dark. The Office toolbar sits above the map to keep the feeder
accessible. The name stays clear of the booking sign.

[All ten previous checks](https://github.com/jongsky25/css-is/actions/runs/50221186493)
passed at ff510fda. The first local run exposed a blocked tap on a companion
standing at the violet lantern. The window now sits behind passing companions.
All 52 selected checks passed on rerun. At 320 pixels wide, the edge of a
young companion's enlarged artwork could intercept a tap on the feeder in
Fit floor mode. After a93d36ed, four focused checks passed, including a
regression test for both tap targets. Chromium and WebKit covered arrival,
the lighting change, reduced motion, the slow-frame fallback, list view and
departure. Both engines also passed touch checks at 320 × 568, 390 × 844,
430 × 932, 844 × 390 and 1366 × 768, including the window, lantern, TV,
exercise mats and wellness form. WebKit used workspace Linux libraries.
The final JUnit reports had no skips or failures. The Starlette test client
issued a deprecation warning. JavaScript syntax, route, routine, SVG,
recording, release note and diff checks passed.

Next, review CI on the new head and try the window and zoom controls on a
physical phone. No merge, shared preview or deployment.

## Office exercise mats — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [exercise mats and a phone recording](OFFICE_FLOOR_ROUTINES.md#exercise-mats)
in 94a2a298. Tap a mat to start a short set on arrival. Each mat serves one
companion at a time. Opening the wellness form from the gym keeps the current
mat in 6f5a6d45. Approved breaks remain separate from the animations.

The [previous ten GitHub checks](https://github.com/jongsky25/css-is/actions/runs/50216098261/attempts/2)
passed at aab28116. All 46 selected Office checks passed locally. The
four focused checks after the wellness form change covered the mat routine
in Chromium and WebKit, furniture taps and scheduled breaks. Both engines
passed additional touch checks at 320 × 568, 390 × 844, 430 × 932, 844 × 390
and 1366 × 768. Each size covered both mats and opening and closing the
wellness form. WebKit used workspace Linux libraries. JUnit reports had no
failures or skips. The Starlette test client issued a deprecation warning.
JavaScript syntax, route, routine, evidence link, release note and diff
checks passed.

Next, review CI on the new head and check the mats, gym entrance and TV on
a physical phone. No merge, shared preview or deployment.

## Office TV rally — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds a [pickleball highlight and phone recording](OFFICE_FLOOR_ROUTINES.md#pickleball-on-the-office-tv)
in 7582b2b7. The first viewer starts the rally. Current viewers cheer
together when the point ends. Meeting slides take priority. The calendar
button sits beside the screen. The TV and the bookshelf lantern now check
for companions in place so an empty station cannot trigger an effect.

The [previous ten GitHub checks](https://github.com/jongsky25/css-is/actions/runs/50211866366)
passed at 07193031. For the TV update, all 43 selected checks passed
locally. Chromium and WebKit covered two viewers, the cheer, automatic
visits, the meeting handoff, list view, the neighborhood map, reduced
motion and the slow-frame fallback. Both engines also passed touch checks
at 320 × 568, 390 × 844, 430 × 932, 844 × 390 and 1366 × 768. Each size
covered both viewing spots and opening the calendar. WebKit used workspace
Linux libraries. Both JUnit reports passed with no skips. The Starlette
test client issued a deprecation warning per run. JavaScript syntax, route,
routine, SVG, evidence link, release note and diff checks passed.

Next, review CI on the updated branch and check the TV and its calendar
button on a physical phone. No merge, shared preview or deployment.

## Office lounge reading — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [book selection, a reading lamp and a recording](OFFICE_FLOOR_ROUTINES.md#reading-in-the-lounge)
in cb32b7f7. A companion carries a book from the shelf to the sofa. The
lamp brightens until the last reader leaves. The sapphire lantern stays
clear of the reader. These effects reuse existing movement and lighting.

The [previous WebKit check](https://github.com/jongsky25/css-is/actions/runs/50206180374/job/154839104636)
timed out waiting for a turn before sitting. Starting the companion
facing the desk reproduced the missing turn. Commit 7629d387 sets the
initial direction with a dispenser visit so the test requires a real
turn. Both the Chromium and WebKit motion tests then passed.

All 42 selected floor and Chromium tests and all 12 tests from
`browser_beach_webkit.py` passed locally. Two extra touch checks tapped
all eight desk seats, both machines, the shelf and a sofa on 360 × 800
WebKit and 430 × 932 Chromium viewports. WebKit used workspace Linux
libraries. The JUnit checks passed without skips. The Starlette test
client issued a deprecation warning per run. Evidence links, the release
note and diff checks passed.

The [run at 964783d4](https://github.com/jongsky25/css-is/actions/runs/50208270708)
passed every Office WebKit case. A separate Documents return-link
assertion failed in WebKit and passed locally in isolation. Two Chromium
cases failed on a covered companion and a changing list selection.
Commit fcc4cea7 moves automatic shelf departures onto the routine clock
so they pause while the list is open. The tap test scrolls into view and
checks for a clear point after movement. Ten related browser checks passed
including a list pause in both engines. Five additional repeats of the two
Chromium cases passed. Both JUnit reports had no skips.

The [next WebKit job](https://github.com/jongsky25/css-is/actions/runs/50211086504/job/154855514571)
passed all the Office cases. The Documents phone test again checked its
return link before the simulated redirect had finished. The test now waits
for the original work path to load without the suggestion parameter.
The link, layout and write assertions remain in place. All eight phone
and desktop variants passed locally in Chromium and WebKit with scripts
on and off. The JUnit report had no skips. Documents behavior is unchanged.

Next, review the new CI run and try the lounge and desk rows on a
physical phone. No shared preview, merge or production deployment.

## Office furniture — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [interactive furniture and two recordings](OFFICE_FLOOR_ROUTINES.md#interactive-office-furniture)
in 87478f48. Companions collect a sample page or fill a glass of water.
Desk chairs roll back as they stand. Manual visits reserve a machine
across viewers for up to 15 seconds. Local routines use free machines
and give way to taps.

All 51 selected tests passed with no skips. The JUnit check passed.
The Starlette test client emitted one deprecation warning. The machine
journey ran in Chromium and WebKit at 390 × 844, including reduced motion,
automatic returns and manual interruptions. WebKit used workspace Linux
libraries. Chromium phone taps also exercised live movement requests.
The Node checks covered routes, 80 schedules and four interests. JavaScript
syntax, recording links, release note and diff checks passed.

In a separate eight-second Chromium sample with six companions, the median
was 477 animation frames at normal speed and 432 at 4× CPU slowdown. The
slow-frame fallback activated in all three throttled runs.

Next, review CI for the latest draft head and try both machines and both
rows of desk chairs on a physical phone. No shared preview, merge or
production deployment.

## Office companion interests — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [four interests, a recording and a card](OFFICE_FLOOR_ROUTINES.md#companion-interests)
in 4f9d37ef. The Office uses the existing ID to assign each companion a
fictional interest. These local routines use no personal activity data
and send no messages.

The 44 selected floor tests passed during development. Seven focused
browser tests passed after rotating idle turns and varying desk celebrations.
The interest checks ran in Chromium and WebKit at 390 × 844, including
the card, reduced motion, real message priority and manual interruptions.
WebKit used workspace Linux libraries. Both JUnit checks passed with no
skips. The Starlette test client issued one deprecation warning per run.
The Node checks covered 80 schedules, all four break preferences and
alternating conversation topics. JavaScript syntax, SVG parsing, evidence
links, the release note and diff checks passed.

Next, review CI and check the idle gestures and companion card on a physical
phone. The owner requested no merge. No shared preview or deployment.

## Office desk work — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [desk work and a phone recording](OFFICE_FLOOR_ROUTINES.md#desk-work)
in 257a172a. Four computers show sample windows. Local gestures include
typing, clicking, scrolling, thinking, coffee, phone checks, stretching
and a small celebration. The illustrations use no real task data.

All 44 selected floor tests passed. Both focused desk checks passed in
Chromium and WebKit at 390 × 844, covering interruptions, window changes,
reduced motion and slow frames. WebKit used workspace Linux libraries.
Both JUnit checks found no failures or skips. The Starlette test client
issued one deprecation warning per run. JavaScript syntax, SVG parsing,
evidence links, the release note and diff checks passed.

[Frame counts](OFFICE_FLOOR_ROUTINES.md#desk-animation-performance)
were close to the previous draft at normal speed and 4× CPU slowdown.
Next, review CI and check the screens and tap targets on a physical
phone. The owner requested no merge. No shared preview or deployment.

## Office coffee and lunch breaks — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [pantry routines and phone recordings](OFFICE_FLOOR_ROUTINES.md#coffee-and-lunch-breaks)
in f5d01072. Companions wait for the counter, find open chairs, chat and
return to work. Automatic routines stay local. Manual moves and shared
furniture claims take priority.

Thirty-nine selected Office floor checks passed. Six focused checks passed
after the final changes to seat handoffs, dialogue and animation tests.
They covered Chromium and WebKit at 390 × 844, reduced motion, the quiet
fallback, manual moves, furniture taps and the live two-viewer coffee
queue. WebKit used workspace Linux libraries. Both JUnit checks passed
with zero skips. Each run emitted a Starlette client deprecation warning.
JavaScript syntax, evidence links, release note and diff checks passed.

Next, review CI and try the counter, cups and tray placement on a
physical phone. The owner requested no merge. No shared preview or
production deployment.

## Office group meetings — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [group meetings and captures](OFFICE_FLOOR_ROUTINES.md#group-meetings)
in 044e126e. Companions use six conference chairs and open standing
space. The illustrated turns, notes, hand raises and TV slides run locally.

Forty-one selected floor checks passed during development. Four focused
checks passed after moving the work setting check ahead of seat placement.
They covered group meetings in Chromium and WebKit, hybrid assignments
with a wellness break, and a participant returning from the café.
Local WebKit used workspace Linux libraries. JUnit reported no failures
or skips. Each run emitted a Starlette client deprecation warning.
JavaScript syntax, evidence links, release note and diff checks passed.

Next, review CI and check seating, name labels and participant cards
on a physical phone. The owner requested no merge. No shared preview
or production deployment.

## Office conversations and passing greetings — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds [conversations and passing waves](OFFICE_FLOOR_ROUTINES.md#conversations-and-passing-greetings)
in 6f524490. The two phone recordings use synthetic accounts. Dialogues
and acknowledgments stay local. Live messages and manual moves take priority.

Forty selected floor checks passed. Two expanded Chromium and WebKit checks
passed again with coverage for repeat encounters and name placement.
Both JUnit reports had zero skips and each run emitted a Starlette client
deprecation warning. Local WebKit used workspace Linux libraries. JavaScript
syntax, release note, link and diff checks passed.

Next, review CI and check the gestures, labels and camera on a physical
phone. The owner requested no merge. No shared preview or production
deployment.

## Office floor lighting — December 18, 2026

[Draft PR #865](https://github.com/jongsky25/css-is/pull/865) on
`review/floor-character-motion` adds time-of-day lighting in 522d4b3a.
The [time-lapse and measurements](OFFICE_FLOOR_ROUTINES.md#office-lighting)
cover the window light, shadows and evening lamps. The monitor and brewer
respond to equipment use. Optional animation scales back during slow walks.

Forty selected floor tests passed with no skips during development.
After tuning the fallback, three checks passed with no skips. These
covered Chromium and WebKit at 390 × 844 plus a local Chromium check
simulating a 1 GB device. WebKit used local Linux libraries. Each run
had one Starlette test client deprecation warning. JUnit, JavaScript,
link, release note and diff checks passed. The four-walker median went
from 90 to 85 frames in 2.5 seconds at 4× CPU throttling.

Next, check CI and try walking, typing and using the coffee machine on a
physical phone. The owner requested no merge. No shared preview or production
deployment.

## Office floor character animation — December 17, 2026

Branch `review/floor-character-motion` starts at a456116f. Commit 868fc991
includes the Phase 1 work from `review/floor-rendering` at 60632672 and
adds weighted turns, smoother acceleration and braking, seat transitions,
idle stretches and distinct greetings. The original review branch remains
intact. See the [phone recording and measurements](OFFICE_FLOOR_ROUTINES.md#character-animation).

On the Phase 1 base, all 67 existing Office floor tests passed during
development. Six focused checks then passed across Chromium and WebKit,
including movement, redirection, seat transitions, live greetings and reduced
motion. The final label timing was also captured with synthetic accounts.
Local WebKit used workspace copies of its Linux libraries.

On a456116f with the floor changes, all three follow-up checks passed.
They covered character animation in Chromium and WebKit plus redirection
in WebKit. JUnit reported no skips. The Starlette client emitted one
deprecation warning per run. JavaScript syntax, diff, link and release
note checks passed.

Next, review CI and test the animation on a physical phone. Check a second
tap mid-walk, leaving a chair and receiving a high-five near another person.
The owner requested no merge. No shared preview or production deployment.

## Solo pickleball rivalries — December 17, 2026

[PR #862](https://github.com/jongsky25/css-is/pull/862) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50088107921)
at a7603f2e. It merged as 0bd71487 on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50091222341)
verified a fresh backup and live version 12.40. Post-deployment diagnostics
passed. Shot Coach is live.

Branch `review/pickleball-rivals` adds [solo rivalries and phone captures](OFFICE_GYM_PLAN.md#solo-rivalries-phase-14)
in 63b3b155. Solo and Cup results track wins, losses, streaks and the last
five scores per opponent and difficulty in the existing browser record.
A win after a loss in that series earns a revenge win. Earlier tour badges
have no scores to import. English and Filipino Home announcements link to
the gym.

The first landscape check found the rematch button clipped at 568 × 320.
After layout changes, a Chromium check covered all seven opponents at seven
emulated sizes, a full 0–5 loss, a reload and a 5–0 revenge win. A separate
simulation covered all 28 series and invalid data. The isolated gym, Office
floor, tours and What's new tests passed 97 cases with zero skips and one
Starlette test client deprecation warning. JUnit, release note, JavaScript
syntax, screenshot link and diff checks passed.

Next, review CI for the branch head and try the rematch flow on a physical
phone. No shared preview or production deployment for Rivalries. Release
awaits authorization.

## Pickleball Shot Coach — December 17, 2026

[PR #861](https://github.com/jongsky25/css-is/pull/861) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50082883502)
at 8150814d. It merged as c02586a1 on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50086140551)
verified a fresh backup and live version 12.39. Post-deployment diagnostics
passed. Gym Cup is live.

Branch `review/pickleball-coach` adds [Shot Coach and phone captures](OFFICE_GYM_PLAN.md#shot-coach-phase-13)
in e329cc83. Completed games and drills show timing, aim and a suggested
practice drill. Players can inspect their last six returns. The report stays
in the current tab. Live reports use server-confirmed returns and flag partial
records. English and Filipino Home announcements point to the gym.

The isolated gym, Office floor, tours and What's new suite passed 95 tests
with zero skips and one Starlette test client deprecation warning. JUnit,
JavaScript syntax, screenshot links, diff and release note checks passed.
Two additional Chromium checks covered six coaching scenarios at seven
emulated phone sizes and a second drill started from the report. After
eight misses the new report had zero contacts and suggested Perfect timing.

Next, review CI for the branch head and try the report on a physical phone.
Shot Coach has no shared preview or production deployment. Release awaits
authorization.

## Solo Gym Cup — December 17, 2026

[PR #860](https://github.com/jongsky25/css-is/pull/860) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50077727454)
at 3663e948. It merged as 29b1855c on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50081002291)
verified a fresh backup and the live version 12.38. Post-deployment diagnostics
passed. Daily pickleball challenges and streaks are live.

Branch `review/pickleball-cup` adds a three-round knockout tournament in
0946089b. Each of the four difficulties keeps its own draw, scores and
trophy count in browser storage per account. Regular XP, opponent tour and
daily goals apply. See the [rules and captures](OFFICE_GYM_PLAN.md#solo-gym-cup-phase-12).
English and Filipino Home announcements point to the gym.

The first phone run found a clipped play button at 740 × 320. After adjusting
the landscape layout, the map controls and play button fit seven emulated
sizes, including 568 × 320. A full first-to-five test played three rounds,
reloaded at the semifinal, replayed the final and checked that a new loss
kept the trophy. Separate module checks covered four trophies, stale results
from a second tab, account isolation and blocked storage.

The isolated gym, Office floor, tours and What's new tests passed 94 cases
with zero skips and one Starlette test client deprecation warning. JUnit,
JavaScript syntax, screenshot links, diff and release note checks passed.
Next, review CI and try Cup on a physical phone. No shared preview or
production deployment for the Gym Cup. Release awaits authorization.

## Daily pickleball challenges — December 17, 2026

[PR #859](https://github.com/jongsky25/css-is/pull/859) passed all ten
[checks](https://github.com/jongsky25/css-is/actions/runs/50072688538)
at a355ac7e. It merged as aa597466 on the owner's instruction. The guarded
[deployment](https://github.com/jongsky25/css-is/actions/runs/50075938962)
verified a fresh backup and the live version 12.37. Post-deployment diagnostics
passed. Levels, records and court unlocks are live.

Branch `review/pickleball-daily` adds a daily drill, match goal and featured
opponent in 724b03e6. See [scoring and phone captures](OFFICE_GYM_PLAN.md#daily-pickleball-challenges-phase-11).
Completing any goal extends the streak. All three together award 45 bonus XP.
The server supplies the office clock. The browser keeps daily progress and
streaks in the existing account-specific pickleball record. English and Filipino
Home announcements link to the gym.

The separate Chromium simulation covered 60 different daily combinations,
a 60-day streak and repeated wins and drills. Each day paid 45 bonus XP.
The clock test used a New York browser to check rollover at office midnight.
Phone checks used synthetic accounts in portrait and landscape emulation.

The isolated gym, floor, tours and What's new suite passed 92 tests with no
skips and one Starlette test client deprecation warning. JUnit, JavaScript
syntax, diff, screenshot links and release note checks passed. Next, review CI
and try Daily on a physical phone. No hosted preview or production deployment
for the daily challenges. Release awaits authorization.

## Pickleball progression — December 17, 2026

[PR #857](https://github.com/jongsky25/css-is/pull/857) passed the required
checks at 5401c78c and merged on the owner's instruction as 3f25eb0b. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50070078258)
verified a fresh snapshot and the live version 12.36. Post-deployment
diagnostics passed. The six solo opponents are live.

Branch `review/pickleball-progression` adds ten levels, personal match and drill
records, a six-opponent tour and five unlockable court themes in 3447cdf3.
See [XP rules and phone captures](OFFICE_GYM_PLAN.md#pickleball-progression-phase-10).
Progress stays in local browser storage per account. It resets when site data
is cleared, or on reload if storage is blocked. It never awards growth points.
The English and Filipino Home announcements link to the gym.

The landscape check caught Play solo covering the header when the map first
loaded at 740 × 320. Hiding the shot controls until play starts fixed it.
Phone checks used Chromium emulation with synthetic data. A separate browser
check covered XP totals from 0 through 1,600, all court locks, a double
unlock and a storage write failure.

The isolated gym, floor, tours and What's new run passed 90 tests with no
skips and one Starlette test client deprecation warning. The JUnit gate,
JavaScript syntax, diff, release note and screenshot links passed. Next,
review branch CI and try the trophy, XP and court selection on a physical phone.
No shared preview was published. Progression awaits release authorization.

## Solo pickleball opponents — December 17, 2026

[PR #855](https://github.com/jongsky25/css-is/pull/855) passed
[CI](https://github.com/jongsky25/css-is/actions/runs/50060556010) on 1fa50a85
and merged on the owner's instruction as 834ebba7. The
[deployment](https://github.com/jongsky25/css-is/actions/runs/50063492097)
verified a fresh backup and live version 12.35. Post-deployment diagnostics passed.

The next review branch, `review/pickleball-opponents`, adds six solo opponent
styles alongside Balanced in 99bb4ff6. See [rules and phone captures](OFFICE_GYM_PLAN.md#solo-opponent-styles-phase-9).
The browser remembers the style and level after starting a match. English and
Filipino Home announcements point to the gym. Live play and practice are unchanged.

The isolated gym, floor, tours and What's new run passed 88 tests with no skips.
The picker fits five emulated phone sizes including 320 × 568 and 740 × 320.
A seeded comparison of 336,000 decisions across 28 style and level combinations
included 48,000 Balanced chases and replies identical to 12.35. JavaScript syntax,
diff, screenshot links, JUnit and release note checks passed. Next, review PR CI
and try the matchups on a phone. The new opponents have no production release authorization.

The owner authorized merging PR #855. Main advanced to 0167a343 with the Supplies video.
Both status entries are preserved. Check the new CI run before merging and verify the guarded deployment.

## Pickleball saves and highlights — December 17, 2026

Implementation `3d439980` continues [PR #855](https://github.com/jongsky25/css-is/pull/855)
on `review/pickleball-rally-timing`. A defensive reach gives 100 ms extra against
smashes and shots that catch the player out of position. Match results include
a skippable slow-motion finish and replay buttons. Replay data stays in the
tab and is limited to the last 64 flights per clip. See the
[gym rules and phone captures](OFFICE_GYM_PLAN.md#clutch-saves-and-match-replays-phase-8).

The first combined test run caught a serve-only match offering a Best rally
button. Reset now creates separate buffers for each clip. The isolated rerun
passed 63 gym and floor tests with zero skips, including a live match with a
spectator, a reduced-motion client, a rematch interrupting playback, and phone
portrait and landscape. A separate simulation verified the clip limit, duplicate
flight handling and playback isolation. JavaScript syntax, diff, release-note
and screenshot link checks passed. No hosted preview or deployment. Next, check
review CI and try the save window and replay pacing on a physical phone.

## Pickleball timing, pop-ups and rally glow — December 17, 2026

Branch `review/pickleball-rally-timing` at `9bdc8071` from `69e62c7d` adds contact grades, distinct
impact feedback, smashable weak returns and five glow stages. See the
[gym plan and phone captures](OFFICE_GYM_PLAN.md#shot-timing-and-rally-glow-phase-7).
The live server still derives shot types and accepts earlier clients.

The isolated gym and floor run passed 60 tests with no skips, including live play,
reconnects, a 30-return solo rally, reduced motion and two smash recovery scenarios.
Chromium checks sampled 1,000 times per swing and smash after fixing sprite frame
interpolation. JavaScript syntax, release note, screenshot links and diff checks passed.
Next, review phone timing and sound on a physical device and check PR CI before
any separately authorized release. No hosted preview or deployment.

## Supplies video — December 17, 2026

PR #849 (Home, Documents, Advisories and meals videos) merged on the owner's instruction and deployed. Owner then
asked for the Supplies video: recorded as the administrator with sample requests so all five steps show, English and
Filipino (940 ElevenLabs credits), shared "anyone with the link", linked in `tours.VIDEOS`, with a What's new entry.
Next: CI; merge on owner instruction.

## Home AI search visibility and routing timeout — December 17, 2026

PR #851 deployed successfully in run 50000763446; its monitor is disabled.
The owner confirmed a successful live Cloudflare JSON test. OpenRouter still
reports an upstream model-provider rate limit; it is excluded from the owner's
Cloudflare-only priority. The later nl_router log moved from no_config to
Cloudflare fallback_timeout, so live routing was attempted but did not succeed.

Branch `fix/ai-search-visibility` fixes the empty home dropdown left when the
assistant hid its Ask row after a fallback. Pending requests now show Thinking,
and fallback leaves a message and a full-search link. Long Ask labels wrap on
phones; /start gains a visible Ask button. Free-policy routing gets a 20-second
window instead of 8, with both browser clients allowing 35 seconds (including
room for an optional subsequent 8-second fact lookup). Provider HTTP timeouts
remain per-phase, not a strict total deadline. No retry or paid fallback is added.
Admin no_config logs distinguish mode, feature, policy and provider selection.

Initial isolated verification passed 89 tests including mobile/desktop browser
journeys, provider gates and routing. A final 36-test run passed timeout-contract, mobile/desktop browser and search
regressions, with no failures or skips. The mobile fallback screenshot was
visually inspected; JS syntax, diff and release-note checks passed. No production settings or credentials changed;
no successful live nl_router result is claimed. The owner authorized merging
PR #854. Original full CI and avatar acceptance passed on 06ff4840. Main advanced
with #852 to 38f94a2d; reconciliation preserved both status entries and the tour
CSS update. Next: require fresh full CI, merge the verified head normally,
verify guarded deployment, then rerun the same live query.

## Tour footer alignment — December 17, 2026

Fix `100de5bc` is saved on `fix/tour-footer-alignment`, based on main `e4c44be6`.
Separated Skip/language/Show me from Back/Next/Done; the primary navigation
button now aligns inside the card's right edge and option controls can wrap.
Headless Chromium reproduced the original overflow. All 36 combinations of
320–1280px viewport widths, 16/18/24px root text, and Show me present/absent
passed containment, right alignment, and Back/Next/Done navigation checks.
The single-step news popup, JavaScript syntax, and diff checks also passed.
Checks used actual static assets and synthetic tour content; full application
and release suites were not run locally. The owner subsequently authorized merge.
Next: require passing release CI and resolved reviews, merge the verified head,
and verify the automatic guarded deployment. A release note is included.

## Free AI live-error repair — December 17, 2026

Branch `fix/free-ai-provider-diagnostics` replaces the unavailable Cloudflare
Llama 3.1 8B default with the currently listed
`@cf/meta/llama-3.3-70b-instruct-fp8-fast`, retains the free-plan/model guards,
and adds a retirement hint for HTTP 410. Only synthetic admin JSON tests get a
20-second timeout window; normal feature timeouts remain unchanged. The owner
reported Cloudflare timeout/410 and OpenRouter cooldown/429 after saving keys.
OpenRouter's zero-dollar key cap can independently block requests, but its 429
cannot establish a budget cause. The [migration guide](AI_FREE_PROVIDERS.md)
records provider references and distinguishes dollar budgets from request quotas.
The owner then confirmed empty generation logs. OpenRouter 429 responses now
map provider-reported evidence to fixed daily, per-minute or upstream-limit hints;
unrecognized responses explicitly leave the source unidentified. No raw provider
error contents or credentials are displayed or logged.

153 focused provider/core/admin/Groq tests passed, with no failures or skips;
release-note, evaluation-contract and diff checks passed. No live key was read
or used and no production settings changed. The owner authorized merging
[PR #851](https://github.com/jongsky25/css-is/pull/851). Main advanced with #849
at `43b10a1a`; only this status document conflicted, and both entries were
preserved. Next: require fresh complete CI and current reviews/protection,
merge normally against the verified head, and verify the guarded deployment.
Leave AI mode off; rerun the two live JSON tests after deployment.
If Cloudflare's retired model was explicitly configured in hosting, remove the
model override or update it to the replacement. Existing successful #848 release
and the user's confirmed Workers Free subscription are not undone by this fix.

## Home, Documents, Advisories and meals videos — December 17, 2026

PR #847 (manager videos) merged on the owner's instruction. Owner then asked to trash the three unlinked Filipino
files in Drive (done) and make more videos: Home (as the administrator), Documents, Advisories and Request meals,
English and Filipino (3,053 ElevenLabs credits), shared "anyone with the link", linked in `tours.VIDEOS`, with a
What's new entry. Supplies skipped (too few steps on a phone). Next: CI; merge on owner instruction.

## Pickleball audio follow-up, December 17, 2026

PR #846 merged into main at `7a49ed5a` and shipped as 12.27. The follow-up is on
`review/pickleball-audio`. New players hear court effects on the first rally. Saved mute
choices carry over. Workout cues now have a separate switch. [Sound settings and recovery](OFFICE_GYM_PLAN.md#sound-and-vibration)
cover the retry control and distinct shot sounds.

The isolated run passed 85 checks with no skips. Separate Chromium, WebKit and Firefox
checks measured nonzero effects with music initially silent, then confirmed music and recovery
after suspension. Firefox used a virtual audio output. The controls were checked at 320 × 568,
390 × 844 and 844 × 390. Node syntax, JUnit, local links, release notes and diff checks passed.

The owner authorized [PR #850](https://github.com/jongsky25/css-is/pull/850) for release
when ready. [CI on 9adf3427](https://github.com/jongsky25/css-is/actions/runs/49981810989)
passed. Main advanced with #848 at `88948444`. The only conflict was in this status file.
Both entries are preserved. Next, verify fresh CI on the combined branch, merge and verify
the automatic deployment. Physical phone speakers and app switching remain untested.

## Free-only AI provider migration — December 17, 2026

Review [PR #848](https://github.com/jongsky25/css-is/pull/848), branch
`feat/free-ai-provider-routing`, reconciled with main `7a49ed5a`. The owner
asked to start replacing the retired paid Gemini setup, check Groq and add free
providers. [The migration guide](AI_FREE_PROVIDERS.md) records configuration,
activation, diagnosis and deferred capabilities. This increment adds an explicit
free-only policy with Cloudflare/OpenRouter/Groq priority, free-model/account
configuration guards, per-attempt budgets, bounded failover, metadata-only logs
and admin JSON diagnostics. Existing installations retain legacy routing until
an administrator activates free-only mode; activation excludes the old Gemini
key and blocks both legacy connection-test endpoints.

Validation: 782 non-browser AI and intake regression tests passed; the final
provider-specific run passed 50 tests after tightening malformed token metadata
and diagnostic boolean validation. No failures/skips in either report. Release
note, evaluation-contract, dependency-lock input, Python compilation and diff
checks passed. These local results do not replace complete CI or live inference.
The owner subsequently authorized merging when ready. All checks on `27621eed`
passed (CI 49973261173 and avatar acceptance 49973261419). Main then advanced
with #847; the only merge conflict was this status document, resolved by
preserving both entries. All checks on the reconciled `e9057054` also passed
(CI 49975717973 and avatar acceptance 49975718129). Main subsequently advanced
with #846; again only this status document conflicted. Preserve both entries
and require fresh complete CI on the latest reconciled head.
No API keys were available and no production settings/data changed.

Next: check fresh CI, reviews and current main, merge normally with the verified
head SHA, then verify the guarded deployment. The existing hourly automation
continues this authorized release. Provider activation remains separate: configure
verified free accounts/models in hosting secrets and run each provider's synthetic
JSON diagnostic before activation.
Cloudflare/Groq free-plan flags are operator attestations, not billing controls.
Image/PDF reading, harmonization and advanced intake remain on non-AI fallback
in free mode until separately validated. See the guide for exact boundaries.

## Pickleball final tuning, phase 6, December 17, 2026

The last planned gameplay phase is on `review/pickleball-feel` in draft
[PR #846](https://github.com/jongsky25/css-is/pull/846). It adds a contracting timing ring,
shot-specific stereo cues, visible drill progress, timing feedback, pause and resume for local
play and a balance adjustment for Beginner. The [gym plan](OFFICE_GYM_PLAN.md) includes the
simulation results and phone captures. Main through #847 is included on this branch.

[Phase 5 CI](https://github.com/jongsky25/css-is/actions/runs/49972101970) timed out waiting for
a closed tab to end a rematch. The gym now closes the event generator explicitly on interrupted
sends and checks idle player connections every second. The browser test verifies both the pause
and timeout. A new regression test cancels a send while the generator is suspended.

The isolated run passed 83 tests with no skips, including Chromium, Firefox and WebKit phone
checks. Separate checks covered seven screen sizes, all four complete drills and a six-return
mixed-browser match. The timing simulation ran 60,000 points per version. The stereo preview
uses synthetic users, fixed solo opponent choices and real browser audio. JUnit, JavaScript syntax,
links, release note and diff checks passed.

Next, check CI for the latest commit. Review on physical phones for real touch latency, speakers,
vibration and network interruptions. Keep the draft unmerged pending the owner's release instruction.

## Live pickleball, phase 5, December 17, 2026

Draft [PR #846](https://github.com/jongsky25/css-is/pull/846) on `review/pickleball-feel` now
includes instant local returns, a three-beat countdown, a match-point cue, a six-second reconnect
window, one retry for a dropped hit or miss and a shot comparison. The [gym plan](OFFICE_GYM_PLAN.md)
includes player captures. Main through #841 is incorporated in this review branch. Both sets
of project notes are preserved.

The isolated run passed 81 tests with no skips. It covered the gym, Office floor, selected
furniture and wellness journeys and browser security, including delayed and dropped requests,
disconnect expiry, resuming a rally, rematches and spectators. Separate mixed-browser sessions
completed six returns using touch and keyboard with Chromium and WebKit players and a Firefox
spectator. A landscape check uncovered a Sound button covering Leave. After the fix, all three
phone layout checks passed again. Node syntax, JUnit, local links, release note and diff checks
passed. The recording uses synthetic accounts, browser audio and a simulated disconnect.

Next, review CI and proceed with phase 6 testing and polish. Phone hardware and real-world
mobile connections remain unverified. Keep the PR in draft pending final review. No production
release requested.

## Pickleball opponents and practice, phase 4, December 17, 2026

Draft [PR #846](https://github.com/jongsky25/css-is/pull/846) on `review/pickleball-feel` adds
four solo difficulties, remembered in this browser, and four eight-ball practice drills. The
[gym plan](OFFICE_GYM_PLAN.md) describes reaction times, positional counters and practice scoring
with phone captures. Intermediate is the default. Live play keeps its existing timing and rules.

The isolated run passed 79 tests without skips, including a two-player game with a spectator,
the eight-ball corner drill, Office floor, selected furniture and wellness journeys, security
and phone checks in Chromium, Firefox and WebKit. A separate Chromium run finished the other
three drills, switched drills and checked results at three phone sizes. The short recording
uses browser audio, simulated touch and normal opponent choices. Node syntax, JUnit, local links,
release note and diff checks passed.

Next, check CI and continue with multiplayer polish. Physical phone latency, speakers and
vibration still need hardware checks. Keep the PR in draft. No merge or deployment requested.

## Pickleball shots and court movement, phase 3, December 17, 2026

Draft [PR #846](https://github.com/jongsky25/css-is/pull/846) on `review/pickleball-feel` now includes
drives, lobs, dinks, smashes, volleys and a choice of recovery position in solo and live games.
See the [gym plan](OFFICE_GYM_PLAN.md) for controls and phone captures. The live server derives
shot type and contact depth. The receiver still judges timing locally. The update from main
through #845 affected only these notes in common with the pickleball work.

The isolated run passed 78 checks with no skips, including gym rules, Office floor, selected
furniture and wellness journeys, browser security, phone journeys in Chromium, Firefox and WebKit
and a separate six-size layout check. A separate three-session test verified six returns including
a lob, overhead smash and volley. The recorded solo point used fixed opponent choices and real
browser controls and audio. Node syntax, JUnit, links, release note and diff checks passed.

Next, check CI and try touch, audio and vibration on hardware. The next planned phase covers
opponent behavior and difficulty. No hosted preview or production release requested. Keep the PR
in draft and unmerged.

## Pickleball timing and audio, phases 1 and 2, December 17, 2026

[PR #840](https://github.com/jongsky25/css-is/pull/840) shipped the original gym redesign in 12.22.
The next review branch, `review/pickleball-feel` from `fc9fecf6`, improves touch timing, recovery,
flight, bounce and perfect returns in solo and live play. See the [gym plan](OFFICE_GYM_PLAN.md)
for the new sound settings and behavior. Effects, music and vibration are opt-in.

75 isolated checks passed with no skips. These covered the gym, the Office floor, selected furniture
and wellness journeys, browser security and two additional runs of the phone journey in Firefox
and WebKit. Local WebKit used the headless WPE browser with temporary libraries. A separate live
check with three synthetic sessions confirmed a single return sound per browser and a vibration
request on the hitter only. A Chromium recording captured a seven-return point with Web Audio.
JavaScript syntax, local links, JUnit, release note and diff checks passed.

Next, check CI and review timing, sound and vibration on a physical phone. No hosted preview,
merge or production release requested for this follow-up. Phase 3 covers new shots and movement,
followed by opponents, multiplayer refinements and final device testing.

## Manager videos — December 17, 2026

PR #845 (room and travel videos) merged on the owner's instruction. Owner then asked for manager page videos:
Approvals (as a synthetic chief), team schedule / ANNEX C and wellness team monitoring, English and Filipino
(2,062 ElevenLabs credits), shared "anyone with the link" in the Drive folder, linked in `tours.VIDEOS`; What's new
tells chiefs. Next: CI; merge on owner instruction.

## UX Insights review and fixes — December 17, 2026

The owner asked to assess what to improve from UX Insights (`/admin/ux-insights`), then to fix the list before merging
(PR #841, branch `claude/gracious-cannon-l4zfwp`). The 30- and 90-day handoff exports were read from the live app (read
only; kept out of the repository because they hold staff names). The live container log starts at each restart, so old
crashes could not be traced. Changes:

1. Server errors: a 500 records `meta.error` (exception class and app file:line, never the message); a browser
   disconnect is a 499 and not reported. `/me` and wellness-decision 500 causes are still unknown (a local search of
   about 7,700 `/me` inputs found none); read "Server errors (500) by cause" after deploy.
2. Emails on wellness decide/apply/cancel and AWA file/change/decide go out after the response (inline sends waited
   up to 30 s inside async handlers).
3. Wellness decide links for a settled request say who decided it (200); room links the same.
4. Forms turned back record the message shown (`meta.reason`, digits masked); an abandoned form records whether an
   error was showing (`meta.blocked`). Handoff sections: "Why forms were turned back", "Left while the form showed an
   error". AWA/break 400s and drop-off need this data before rule or wording changes.
5. Home shows "Open the team schedule" only to those who can open it (12 refusals).
6. Dead clicks: Office map taps go to the nearest place; gym panel closes on a tap outside; dialogs close only beyond
   their edges; whole Home companion stage is a tap area; exact-time row opens the picker. Telemetry no longer counts
   backdrop taps (pop-ups, phone menu, tour) as dead. Calendar gap taps and the wellness hub stats were left alone.
7. Speed: gzip except `/supplies` (form tokens); content-hash ETags for static files; service worker media cache
   (`css-media-v1`) that deploys do not clear; Office floor loads only on-screen harbor art and the Field texture on
   demand (3.0 to 2.0 MB on a phone before compression); logo mask 92 to 16 KB; Participation default view prebuilt;
   advisory revision images lazy.

Verification: new tests in `tests/test_telemetry_ingest.py`, `test_ux_handoff.py`, `test_notifications.py`,
`test_rooms_notify_pages.py`, `test_landing_insights.py`, `test_routes.py`, `test_pwa.py`, `test_avatar_care.py`,
`test_office_floor_browser.py`; affected suites pass locally (browser suites need the Chromium link in
`docs/CLOUD_WORKSPACE.md`). Owner decision on the 12 destinations unused in 30 days: keep them under a collapsed "More
tools" heading (`NAV_MORE_TOOLS` in `app.py`). Only four are menu items (Room closures and three travel office tools);
the other eight were already search/tab-only. Next: CI on PR #841; merge on
owner instruction; a week after deploy, read the new UX Insights sections and fix the 500 causes, the rules that turn
forms back, and consider a smaller preview image for advisories.

## Conference room and travel claim videos — December 17, 2026

PR #844 (plain wording) merged on the owner's instruction. Owner then asked for room and travel videos: made in
English and Filipino (1,417 ElevenLabs credits), uploaded to the shared Drive folder as "anyone with the link can
view", linked in `tours.VIDEOS`. Filipino videos are now recorded with the Filipino tour; the three earlier ones
were re-recorded and relinked (old files left in Drive). Next: CI; merge on owner instruction.

## Illustrated gym games and phone checks, phases 4 and 5

All five phases are implemented on `review/gym-play` in [PR #840](https://github.com/jongsky25/css-is/pull/840).
See the [game rules and phone captures](OFFICE_GYM_PLAN.md). The three workout stations now have separate
artwork, poses, timing and scoring. Each supports pause, replay and session bests. No growth points
or persistent scores were added. The existing WebKit job now exercises the gym on a phone viewport.

The isolated run passed 71 repository tests covering the gym, floor, selected Office furniture and wellness
browser journeys and browser security. The same phone journey passed separately in Firefox and WebKit
(73 total, no skips). Local WebKit used Playwright's headless WPE browser with its missing libraries
supplied in a temporary directory. JavaScript syntax, JUnit, local links, release note and diff checks
passed. Browser tests used synthetic accounts and emulated phone sizes.

The owner requested the merge on December 17. [CI passed on the gym branch](https://github.com/jongsky25/css-is/actions/runs/49952303823)
before integration with PRs #842 and #844. The only conflict was in this status file. Check CI on the
combined branch before merging, then verify the automatic deployment. No hosted preview was published.
Physical phone sound and vibration remain unverified.

## Gym live multiplayer, phase 3

Draft [PR #840](https://github.com/jongsky25/css-is/pull/840) on `review/gym-play` now includes
live spectator controls and cheers, late joining, numbered shots, a fallback for an unresponsive
receiver, match results and mutually accepted rematches. See the [gym plan](OFFICE_GYM_PLAN.md)
for the rules and three-browser captures. The isolated gym, floor, selected Office furniture
and wellness browser cases and browser security checks passed (69 tests, no skips). JS syntax,
release note and diff checks passed. The browser checks used synthetic accounts and emulated phones.
Check CI on the latest push. Phase 4 is the workout overhaul, followed by Phase 5 polish and device
testing. The owner requires that the PR remain unmerged until all five phases are complete.
No production deployment is authorized.

## Gym map and pickleball, phases 1 and 2

Review branch `review/gym-play` from `b2ae9b12`. The [gym plan and phone captures](OFFICE_GYM_PLAN.md)
cover the illustrated map, equipment panel link, court animation, aimed returns, solo replay and
live lane handling. The existing 30-second workouts and no-growth-points rule remain in place.
The isolated run passed 66 checks with no skips (gym, floor, three furniture and wellness browser
cases, browser security). Node syntax, diff and release note checks passed. Phone views were checked
with Chromium emulation. Next, review on an actual phone and check PR CI. No production release
requested. Expanded multiplayer and dedicated workout games remain outside this change.

## Plain wording on two forms (help plan item 9, second pass) — December 17, 2026

PR #842 (Filipino tours, glossary) merged on the owner's instruction. With no usage data reachable, the 40 toured
pages were scored for wording ([SCREEN_WORDING_AUDIT.md](SCREEN_WORDING_AUDIT.md)); the wellness break and
conference room forms got plainer text, and the glossary explains DM and standby request. Verification: wellness,
rooms (approval, pages, guidance), tours suites; `test_rooms_approval` now checks the new standby label. Next: CI;
merge on owner instruction; further screens once the UX insights export or "Not helpful" notes show where.

## Filipino tours and a word list (help plan item 9, first pass) — December 17, 2026

PR #839 (Help Center) merged on the owner's instruction. Owner asked to do the last item without the usage
export: every tour, the welcome tour and What's new in Filipino (`tours_fil.py`, in `deploy_hf.py`), switched with
"?" → Mga tour sa Filipino or on the tour card; Filipino search questions; a plain-words glossary in the Help
Center. Screen wording itself is unchanged: next pass, chosen from usage data and "Not helpful" notes. Details:
[HELP_AND_TOURS_PLAN.md](HELP_AND_TOURS_PLAN.md). Verification: new tests in `tests/test_tours.py` and
`tests/test_tours_browser.py`; tour, search, welcome, What's new, rating, accessibility, AI help, deploy and
security suites. Next: CI; merge on owner instruction.

## Help Center (help plan item 8) — December 16, 2026

PR #838 (tutorial videos, played on `/help/videos`) merged on the owner's instruction; the owner then had the
Drive folder and its six videos shared as "anyone with the link can view", so staff can play them. The Guide is
now the Help Center: quick links, guides grouped like the menu, one-page printable guides (`/help/print`).
Details: [HELP_AND_TOURS_PLAN.md](HELP_AND_TOURS_PLAN.md). Verification: new Help Center and print tests in
`tests/test_tours.py`, tour, welcome, What's new, rating, accessibility, browser security and AI help suites.
Next: CI; merge on owner instruction; then simpler wording and Filipino text (plan item 9), guided by the
usage export the owner may still send.

## Tutorial videos (help plan item 7) — December 16, 2026

PR #837 (What's new, "Was this helpful?", phone tour card) merged on the owner's instruction. Owner approved
ElevenLabs voiceovers and a Google Drive folder. Six videos (calendar, AWA filing, wellness break; English and
Filipino) made from synthetic data and uploaded to "Office Connect tutorials" on Drive. Owner asked for the
links on a sub-page: `/help/videos` plays them (embedded Drive players), linked from "?", the phone menu, the
Guide and What's new. Re-make: `scripts/tour_videos/README.md`. The Drive files are still private, so the players
need sharing before staff can watch. Next: CI; merge (owner said yes); sharing decision; Help Center (item 8).

## Office gym room (spot feedback #239) — December 16, 2026

Owner chose: a gym room anyone can enter from the Office floor, with an invite during an approved wellness break; a
tap-along workout; pickleball two players live with everyone else watching (solo against your companion); no card
game; no growth points. Plan: [OFFICE_GYM_PLAN.md](OFFICE_GYM_PLAN.md). New `office_gym.py` (in-memory, added to
`deploy_hf.py`), `/office/gym` routes in `office_floor_routes.py`, `templates/office_gym.html`, `static/js/office_gym.js`,
`static/css/office_gym.css`; floor link and break invite. Verification: `tests/test_office_gym.py` (11, incl. a
three-browser live match and solo/workout), office floor suites. Next: CI on the PR; merge on owner instruction;
reply to #239.

## "What's new", "Was this helpful?" and phone tour card (help plan items 4–6) — December 16, 2026

PR #836 (welcome tour) merged on the owner's instruction. Branch `claude/inspiring-meitner-o1r8mh` restarted
from main. Home shows `tours.WHATS_NEW` announcements once per account after the welcome tour; every tour asks
"Was this tour helpful?" (a "no" note becomes Spot Feedback; counts in /help for feedback triage); on phones
the card docks full width away from its target. Details: [HELP_AND_TOURS_PLAN.md](HELP_AND_TOURS_PLAN.md).
Verification: new `tests/test_whats_new_tour.py`, `tests/test_tour_rating.py`, phone layout checks in
`tests/test_tours_browser.py`; tour, home, calendar tab, accessibility and feedback suites. Next: CI; merge on
owner instruction; then per-feature videos (plan item 7: English and Filipino voiceover, Google Drive).

## Welcome tour by role (help plan item 3) — December 16, 2026

PR #832 (tours for 40 pages, "Show me" search answers) merged on the owner's instruction and deployed by the
main workflow. Branch `claude/inspiring-meitner-o1r8mh` restarted from main for the welcome tour: once per
account on Home, role steps for approvers, chiefs, Administrative Section and administrators; replay from "?"
or the phone menu. Details: [HELP_AND_TOURS_PLAN.md](HELP_AND_TOURS_PLAN.md). Verification: new
`tests/test_welcome_tour.py` (per-account, per-role, browser walk at 390px and 1280px), tour and home suites.
Next: CI on the PR; merge on owner instruction; then the "what's new" tour (plan item 4).

## Seated companions drawn at standing size (owner phone report) — December 16, 2026

Owner's phone screenshots showed their companion reading on the Office sofa at about twice the size of everyone
else. Cause: a companion using generic furniture (sofa, shelf, TV, coffee, pantry/beach/field seats) was drawn at
13% of the floor's width, against 7.5% (crowded) or 10% for standing companions, capped at 4.4/5.2rem; zoomed in, the
gap reached 2.5×. Measured in all four settings (office, café, field, beach) at iPhone 13 size. That rule is removed, so
these companions keep their standing size; poses painted to a desk, meeting seat, café laptop, booth or field chair
keep their own widths. Making standing companions scale with zoom was tried and dropped: a companion standing below
the window desk then had its head under the empty chair's tap area (`test_a_person_and_a_parol_on_the_same_spot_both_stay_tappable`).
Verification: new `test_companions_keep_their_size_when_seated_and_zoomed` (fails before, passes after); office floor,
café and companion form suites 71 passed, 0 skipped. Known limit: zoomed in, desk-pose companions still look larger
than standing ones. Owner said "merge"; merged as PR #833 once CI passed (merging deploys).

## Guided tours and "Show me" search answers (help plan phases 1–2) — December 16, 2026

Plan, decisions and owner answers: [HELP_AND_TOURS_PLAN.md](HELP_AND_TOURS_PLAN.md). Branch
`claude/inspiring-meitner-o1r8mh`, PR #832. Tours went from 13 pages (mostly survey) to 40. Search and the
assistant answer "how do I…" with the matching step and open the tour there. Templates gained `data-tour`
attributes only. `tests/test_tours_browser.py` checks every tour on its real page. CI's first run showed the
new tours covering older browser tests' pages; browser tests now start with tours turned off. Next: CI
green on PR #832; merge on owner instruction; then the welcome tour by role (plan order item 3).

## Beach sea, dolphins and nightly fireworks — December 16, 2026

Branch `claude/focused-archimedes-m8n4o1`. The owner reviewed an animated mock-up, then asked for fireworks on
ordinary nights as well as at New Year ("no one will open" the New Year view). `static/js/office_waves.js` now leaves the
painted water still and draws swells, sun/moon glints, the whale and three dolphins over it on a 360-pixel grid matching
the artwork. Dolphins are rebuilt each frame and snapped to solid pixels, so they turn without jagged edges and switch to
moonlit silhouettes. `office_beach.js` passes the sun or moon position as `--glint-x`/`--glint` instead of drawing the
dashed reflection. The SVG fireworks on the beach became a canvas (`.beach-fireworks`, `data-show="night"` or `"newyear"`)
shown whenever the sky body is the moon, except with reduced motion, forced colours or the contrast theme. A tap on the
night sky launches a shell. `_newyear_fireworks.html` remains for the seasonal banner. On owner request the Santa
sleigh and Christmas countdown also fly over the New Year (moonlit) beach until Christmas Day (Manila);
from December 26 the New Year beach hides them (`data-santa-home`). The default theme keeps its year-round countdown.
Verification: Office floor, seasonal and moonlit suites in Chromium (results in the PR). WebKit is not installed in
this cloud image, so `tests/browser_beach_webkit.py` was not run locally; CI runs it. Next: owner reviews the PR
screenshots or a preview; merging deploys.

## Office gym panel fields in dark mode (spot feedback #240) — December 16, 2026

The Office floor's wellness gym panel is a fixed cream card, but in dark mode its selects took the browser's dark grey
and kept the card's dark green text (about 2:1), so the fields could not be read. The panel now uses a light colour
scheme with white fields. Verification: new dark-mode contrast test (fails before, passes after) and office floor
suites (62 passed). Merged as PR #831 and live; #240 marked Done.

## Year-end companion promotion — December 16, 2026

Owner asked that everyone use the top-stage companion until the end of December, expiring January 1, 2027, and that
everyone opening the app after the update be told it is temporary. `storage.avatar_stage_at` returns the top stage for
every account while `COMPANION_PROMO_END` (2027-01-01, Manila date) is in the future; points are not touched, so stages
revert by themselves on that date and mature forms (coats) stop showing. A notice in `dash_layout.html` shows on any
page until the account closes it (`admin_user.companion_promo_seen`, `POST /companion-promo/seen`). The test suite sets
`COMPANION_PROMO_END=2000-01-01` in `tests/conftest.py`; `tests/test_companion_promo.py` turns it on. Next: CI on the
PR; merge only on owner instruction (merging deploys). Nothing to remove after January 1; the code can be cleaned up later.

## Wellness exact time from phone pickers (spot feedback #244) — December 16, 2026

Choosing "an exact time" on /wellness/apply with a picker that fires only "change" (phones, the desktop clock pop-up)
left the hidden start_time empty, so the pre-check said "Pick a valid start time" while the box showed a time.
The form now takes the box's time on change and just before checking. Verification: new browser test (fails before,
passes after) and wellness suites (74 passed). Merged as PR #828 and live; #244 marked Done.

## Companion growth from more features (from spot feedback #238) — December 16, 2026

#238 said late AWA filing cost wellness points; the code has no such rule (a broken streak drops its streak points).
Owner then asked to link growth to other features. Plan and decisions: [COMPANION_GROWTH_POINTS_PLAN.md](COMPANION_GROWTH_POINTS_PLAN.md).
From 2027-01-01: AWA on time 10/period, whereabouts by Monday 2/week, travel on time 10, care 1/day, feedback Done 5,
birthday cards 2 (10/month), CSS 5 at 10 and 5 at 30 responses (to the activity's creator and calendar staff);
wellness lowered to 5/3/3/1. Points before 2027 keep old values. New `growth_points.py` (added to `deploy_hf.py`),
table `avatar_care_day`; `wellness_stats` and the leaderboard read it. Verification: new `tests/test_growth_points.py`
(13) and related suites (769 passed, 22 skipped). Next: CI on the PR; merge on owner instruction; reply to #238.

## Companion turns across growth stages — December 16, 2026

Branch `feat/companion-round-turns` adds **Turn around** in Wellness for all seven
plants. Each of the 56 stage and form combinations uses 60 projected views
plus the closing front pose. Regenerate them from the project artwork with
`.venv/bin/python scripts/avatar_release/plant_orbits.py`. Only the visible
interactive plant with a Turn around control requests its strip. Reduced
motion keeps the original still artwork. The pot stays round as the light
and facial features travel around it.

Home and Wellness now move the companion without squeezing its entire body
through zero width. In stages 1–6 the cat, dog and bird lead with their heads,
the turtle turns across its shell, and the fish and dolphin face forward
midway through the reversal. Both adult cat forms use a seated pivot in
interactive walks and chases. The Office map retains its separate adult cat
walking artwork.

The owl already had a complete rear view and full circle. The remaining
animals get their full rotations in the follow-up described below.

Verification covered 112 species and stage combinations in Chromium.
The 111 moving cases kept the full width of the travel container. The adult
bat stayed in place. The animal motion checks passed all 432 stage, mood and
theme cases. All 72 form and care checks, 42 related appearance, animal
and turn checks, and 61 Office tests passed. Both Blossom forms also passed
a mobile tap and interruption check on the Wellness page. PR #830 merged
at `20fb9b70` after CI and Avatar release acceptance passed.

## Full animal turns in Wellness — December 16, 2026

[PR #834](https://github.com/jongsky25/css-is/pull/834) on `feat/animal-full-turns`
builds on [PR #830](https://github.com/jongsky25/css-is/pull/830). Both include the
Office template fixes and the feature tours from main `f5f8846a`.
**Turn around** now works for the cat, dog, rabbit, bird, turtle, bat, fish and
dolphin. The owl keeps its existing turn and the dolphin keeps its swimming
motion. Each new turn uses 60 projected angles and a matching closing pose.
Regenerate the 64 strips for stages 1–6 and both adult forms with
`.venv/bin/python scripts/avatar_release/animal_orbits.py`. The renderer uses
the original art with depth and shading for parts that turn out of view.
Only a visible care card with motion enabled loads its selected strip.
Accessories fade while the companion faces away.

Local checks covered all 64 silhouettes and seams, controls for alternate
coats, reduced motion, the turtle's Hide and peek, and a 390 × 844 Wellness
test of turning, exploring and returning with both adult swimmers.
All 137 functional tests and 432 motion cases passed locally, followed by
16 local turn, Blossom and tour checks after the feature tours landed.
The owner authorized merging both PRs when ready. #834 now targets main
with one new release note. Verify CI and Avatar release acceptance before
merging, then check the automatic deployment, live version and health.

## Owl rotation and fish direction changes — December 16, 2026

[PR #822](https://github.com/jongsky25/css-is/pull/822) on
`feat/owl-fish-turns` adds a full perched rotation to all seven owl stages.
Use **Turn around** in Wellness to replay the idle motion. The younger owls
move their vector features independently. Honeyruff and Pearlwing use 72
angles plus the closing front pose. The active coat loads its rotation
strip when visible with motion enabled. Front accessories fade out as
the owl turns away. Flight and chase no longer mirror younger owls.

Regenerate the two full rotations with
`.venv/bin/python scripts/avatar_release/owl_orbit.py`. The separate 33-view
owl glances and 25-view fish reversals use
`.venv/bin/python scripts/avatar_release/owl_fish_views.py`. Marigold Fan
and Moonveil reverse through a front view like the dolphin.

Chromium checks covered all stages, both Office headings, mobile touch,
interrupted turns, reduced motion and flight. At their narrowest, the painted
heads kept over 91% of their front width and the bodies over 84%. All 14
form checks and 47 related companion and care checks passed after correcting
the profile sampling times in the new test. The initial avatar acceptance
run expected the old head tilt. The updated check follows the whole owl
through both profiles and the rear and verifies its width. All 432 local
animal cases passed across three themes. The owner authorized deployment
after verification. Require CI and avatar acceptance on the final commit,
then verify the automatic deployment and live version.

## Rooms grid on phones (spot feedback #241) — December 16, 2026

On a phone the Rooms availability grid collapsed to a ~145px block (app.css makes tables scroll under 640px), so the
week caption wrapped beside narrow cells. The single-day grid now stays a full-width table. Verification: new browser
test (fails before, passes after) and rooms suites. The same PR makes `tests/test_turtle_forms.py` wait for the
touch release to hide the frames (an idle plod could show them again first; it failed this PR's CI once), the
pattern #817 used for bonsai. Owner said "merge when ready". Next: merge when green; mark #241 Done.

## Intermittent companion browser tests — December 16, 2026

Three Playwright tests failed intermittently in CI on December 16 and blocked unrelated pull requests. Branch `claude/happy-goldberg-qvkewb`.
1. Rabbit (`tests/test_rabbit_final_form.py`): an app bug. `reactionSide` measured the side from `.rabbit-portrait`, whose box covers the whole strip of 25 painted views and slides as the head turns. Main fixed the app side the same day (`4102f3e`, the side is judged from the whole rabbit). This branch keeps a check that holds the left side while the head still faces right; it fails on the old code.
2. Bonsai (`tests/test_bonsai_forms.py`): the idle loop bends the tree in a breeze at random. One starting just after the release kept the bend filter past the 5-second assertion. The test stops the idle timer before the touch checks.
3. Office walk (`tests/test_office_floor_browser.py`): all four reference accounts have lunch at 12:20, and only two companions may walk at once. Ana sometimes waited behind two trips for 15–17 s locally, against an 18 s timeout. The test now deactivates the two extra accounts. A new `tap()` helper picks a new point when a companion sits down behind furniture after the point was chosen; every companion tap in that file now uses it, after the same race failed `test_a_bubble_and_a_poke_reach_the_other_person` in CI.
4. Office full screen, field (`test_full_screen_floor_and_tap_destination[field]`, owner asked to fix it too): Ben strolls in the field, and when he stood on the fixed tap point the tap opened his card instead of setting a destination. Forcing Ben onto the point reproduces it. The test now checks that the point shows open floor, and if Ben covers it, first sends him to a nearby spot.
Verification: the three original tests passed in 8 repeated local runs, half with 4× CPU throttling; PR #817 CI passed twice on one head (run 49754285757, attempts 1 and 2). Merged as PR #817 on the owner's "merge when ready". Items 4 and 5 are in PR #824 (owner approved merging it).
5. Turtle (`test_painted_turtle_owner`), which failed the deploy gate for the #817 merge (the next deploy succeeded): the eight-second hide-and-peek runs on the test's installed page clock, which ran at about half real time on the runner, so the fixed 6.5 s and 9 s waits ran out. The test now advances that clock with `page.clock.run_for` and stops the idle loop. With the clock frozen after the play starts, the old test fails at the cap check and the new one passes.
Verification for 4 and 5: the full-screen test passed 4 repeated runs of all three scenes; the whole office floor file passed 35/35; the turtle file passed 3 runs, one with 4× CPU throttling.

## Growth shortcut lands on its heading (spot feedback #243) — December 16, 2026

Home's "How <companion> grows" shortcut opened /me with the heading under the sticky top bar, so people landed
mid-section. The heading now has a scroll margin for the bar. Verification: browser test at 390px plus Home/profile
suites. Owner said "merge when ready": PR #816 merged as 51f4dc4, deployed. #234/#235/#242/#243 marked Done on the live board.

## Ticket reader explains a failed reading (spot feedback #234/#235) — December 16, 2026

#235 (TF-2612-0016 Appendix A and B failed) was fixed Dec 7 (relay Version 25); its status now shows all forms made.
#234 ("why is the reading document not available?"): the live AI log showed Gemini answering but the receipt checks
rejecting most readings that afternoon, and every rejection showed "not available right now". Now a refused reading says
the file could not be read reliably, a document with no price is "no amount found", and the log's error names the check.
Verification: AI and travel suites 1290 passed, 23 skipped. PR #813 also fixed two intermittent CI tests (rabbit
petting side; season refresh timing). Owner said "merge when ready": merged as 7d0327a. Next: read
`/admin/ai?feature=travel_scan` for which check refuses real tickets; mark #234/#235 Done.

## Change companion button (spot feedback #242) — December 16, 2026

Open Spot Feedback pulled Dec 14: 10 open, all New (#234–#243). Owner asked to fix #242. On a computer the
Me greeting's "Change companion" did nothing (the companion's drag captured the click); the button was also
a full-width white bar. PR #811 on `claude/cool-sagan-4eaa34`: links skip the drag; banner style applies.
Verification: related suites 83 passed, 30 audio browser tests skipped (Chromium build missing here).
Owner said "merge when ready": PR #811 merged as f90f9bb after all checks passed. Next: mark #242 Done.

## Sunflower forms — December 13, 2026

Golden Mantle and Copper Chorus unlock at 700 current wellness points. Each has painted front and three-quarter blooms, pot eyes and root feet. Owners choose a form in their profile and can turn it toward either side, hold, water it or play its walk in wellness. [Artwork and motion study](https://sunflower-field-studies-805.social-mesa-9100.chatgpt.site)

## Blossom forms — December 13, 2026

Rose Posy and Meadow Arc unlock at 700 current wellness points, including on accounts using the default plant. Both use the approved flower and leaf paintings, pot eyes and root feet. Select a form in the profile. The wellness companion turns toward a touch, leans during a hold and nods when watered. [Approved artwork and motion](https://blossom-field-studies-802.social-mesa-9100.chatgpt.site)

## Painted bonsai forms — December 13, 2026

Ember Stair and Eastward Pine unlock at 700 current wellness points. Both use the approved paintings with hazel eyes and three-toed root feet. The profile saves the form independently of accessories and seasonal appearance. On the wellness page, hold either side to bend nearby branches, slide to reverse, or choose Walk to play the root-foot gait. [Artwork and motion study](https://bonsai-form-study-dec.social-mesa-9100.chatgpt.site)

## Painted turtles in the app — December 13, 2026

Branch `feat/painted-turtle-forms` implements the [turtle study](avatars/turtle-final-form.md). At 700 current wellness points, owners can save Ambervault or Jadestream in their profile. Both face forward at rest. On the wellness page, hold either side to reach, or choose **Hide and peek** to watch the turtle walk, withdraw, wiggle its shell and peek out. Head and neck equipment follows the animal. The office floor uses a smaller walking strip.

Phone-width Chromium checks cover both saved forms, the tuck, touch, drag, keyboard play, feeding and reduced motion. Threshold and wardrobe checks cover the level-six wellness cap and keeping the selected form when points fall below 700 and recover. Next action is review of the implementation on a phone.

## Turtle artwork review — December 12, 2026

The [phone study](https://turtle-field-study-791.social-mesa-9100.chatgpt.site) shows the unadorned stage-six renderer with Ambervault and Jadestream. The [comparison](design/turtle-field-study/comparison.png) uses one foot line and three display sizes. Width and height measurements use the resting silhouette at 4× raster scale and a 50% alpha threshold to exclude the ground shadow. The [12-second reel](design/turtle-field-study/movement.mp4) samples the review poses at 24 fps. The 700-point forms rest facing the viewer, turn toward either side on touch and settle back to center. The reel opens and closes on the front pose. The profile portraits also face forward. Both paintings retain low domes and the common foot line. The comparison reports nose-to-tail length and shell-top-to-foot height. Each pose paints the shell, shoulders, head and feet together. The two pose sheets register the eyes, beak, shell and feet through the turn and tuck. The renderer bends each continuous silhouette for foot plants and neck extension. Ambervault has a slower step cycle. Jadestream has a striped face and longer reach. The pose slider holds any instant in the selected animation for inspection. Both painted forms also have an [eight-second hide-and-peek](design/turtle-field-study/hide-and-peek.mp4) with a walking approach, full retreat, shell wiggle, peek and front-facing return. The phone study plays it once on entry when motion is enabled.

A 390 px Chromium touch study exercised selection, replay, both sides, sustained contact, release, reversing a turn, scrubbing to full tuck and resuming touch from the front pose. Branch `review/turtle-painted-study` holds the standalone study. Next action is owner review on a phone before application integration.

## Painted mushroom forms — December 12, 2026

Branch `feat/painted-mushroom-forms` implements the [approved mushroom study](https://github.com/jongsky25/css-is/pull/793). Honeyfold is the default at 700 current wellness points. The owner can select Lantern Bell in the profile and keep the choice across accessory and outfit changes. The two SVG paintings use separate layers for the eyes, caps and shoots. Holding the cap lets the owner switch sides, and moving before the hold engages drags the pot. Keyboard play shows the root-foot walk. The isolated companion, wellness and office checks passed, including touch tests at phone width. Next step is implementation review on the branch.

## New Year Home layout — December 11, 2026

Branch `fix/team-newyear-layout` puts the Team and Me companions in the Manila Bay greeting. Phones preserve the image proportions and place the controls beside the companion. The browser regression covers both tabs at 320, 390 and 1024 pixels with a named companion wearing Midnight Gala. All 68 targeted Home, seasonal and appearance tests passed. The countdown now has a gold-edged clock face, and the Beach shows staggered fireworks in the visible sky when seasonal artwork and effects are enabled. The 20 focused appearance and New Year checks passed, including both Home tabs and the fitted phone Beach view. Next step is review before release. [Beach fireworks](design/seasonal/newyear-beach-show.png) and [Team phone screenshot](design/seasonal/newyear-team-phone.png)

## Super Administrator powers in Documents — December 11, 2026

The owner asked that the Super Administrator be all-encompassing in Documents and chose "manage and act on every record". Branch `claude/gracious-allen-is2if2`, restarted from main after PR #762. `documents_permissions.py` gives an active Super Administrator account the records, workflow and grant administrator powers on every unit and sight of every record, restricted ones included. It also gets Director-class authority: the Director's Inbox, the first routing instruction, review and approval. Signing still needs a Signatory grant. The Super Administrator is not added to every record's notices or as an explicit reader on merges. Details: [ADMINISTRATOR_POWERS_PLAN.md](ADMINISTRATOR_POWERS_PLAN.md) section 5. Tests: new `tests/test_documents_super_admin.py`. 33 tests that used the Super Administrator as the account without access now use a plain-staff `outsider` fixture; several setup tests now assert the new rule. The Documents, Work and advisory test files pass locally. Next action: the owner reviews the PR; merging deploys.

## New Year Manila Bay appearance — December 11, 2026

The saved design on `feat/newyear-manila-bay` had never reached main. The fix restores its phone and desktop illustrations and motion-aware fireworks to the current Home layout. Midnight Gala has its own outfit selection so published party-hat choices keep working. All 38 focused appearance, seasonal and Gala tests passed. [Phone render](design/seasonal/manila-bay-home-phone.png). Ready for review before production release.

## New Year companion attire — December 11, 2026

The review branch `fix/new-year-attire` adds the missing New Year outfit to the appearance editor, gallery and matching button. All 23 appearance unit and browser tests passed, including a phone-width check that starts with Christmas reindeer and saves the New Year outfit as a draft. The next step is review before release.

## Notice of meeting e-signature — December 11, 2026

The owner asked that a notice of meeting can carry an e-signature once approved. Branch `claude/gracious-allen-is2if2`, restarted from main after PR #760. 1. The converted notice template has one `{{OFFICE_CONNECT_SIGNATURE}}` line above the Director's name, and the relay's file-copy page leaves it out, because signing needs it exactly once. 2. Registering a calendar draft also attaches it as the record's draft version once Drive confirms the file. If Drive cannot, the record fills the draft into its attach form. 3. A test takes a registered calendar notice through verify, review, approval and signing. Tests: `tests/test_documents_calendar_drafts.py`, `tests/test_activity_office_templates.py` and the file-copy test in `tests/test_activity_docs.py`. Not live until an administrator follows the steps in [ACTIVITY_DOCS_SETUP.md](ACTIVITY_DOCS_SETUP.md): redeploy the relay, rebuild the notice template, set the Notice of meeting rule and the Director's signatory grant and signature. Merged as PR #762 on the owner's instruction (December 11, 2026), which deployed the app part. The owner rebuilt the notice template the same day (`makeOfficeNoticeTemplate()` activated it); the relay redeploy, the Notice of meeting rule and the Director's Signatory grant were still to be confirmed.

## Field companion interactions — December 11, 2026

[PR #761](https://github.com/jongsky25/css-is/pull/761) packages seedling watering and damp soil, a drivable jeep with wheel and dirt effects, a window bench inside the field house, and refreshed field furniture. The 26 Office floor unit tests and three Field browser scenarios passed locally. An additional motion-enabled phone playthrough covered the full sequence with a cat companion. [See the phone screenshots](design/field-interactions/phone.webp). Next action is owner review of the package and its CI checks before merge.

## Calendar documents linked to Documents — December 11, 2026

The owner asked for a map of the documents a calendar item produces (sample: notice of meeting) and their relationship with the Documents module, then to carry out the plan. The map is [CALENDAR_DOCUMENTS_MAP.md](CALENDAR_DOCUMENTS_MAP.md). Before this change no calendar draft was ever registered, and `document_calendar` links were read only by Documents. Branch `claude/gracious-allen-is2if2`: 1. "Register in Documents" under each Google Docs draft opens New document filled in as an Outgoing draft. Registering stays the person's choice because it uses a permanent number, and saving links the record to the item. 2. The item shows each registered draft's number, only to people who may open the record. 3. The record page names its calendar item. 4. The calendar follow-up starts on the Inbox's event date. Tests: new `tests/test_documents_calendar_drafts.py`, plus the non-browser calendar, documents and work test files locally; the full suite and shuffled order run in CI. Merged as PR #760 on the owner's instruction (December 11, 2026), which deployed it.

## Calendar tab on phones: date range and holiday banner — December 10, 2026

The owner reported two problems on the home Calendar tab on a phone (Christmas artwork on). 1. The range line ("Dec 07 – Dec 13, 2026 · 7 items") was squeezed to a letter-wide column beside the arrows and ran under Filters: on phones `static/css/calendar.css` now puts it on its own line, with Filters at the right end of the arrows row. 2. The big Christmas/New Year banner with the "Maligayang Pasko" ribbon was drawn on `/?view=calendar`: `templates/_seasonal_scene.html` now skips the celebration there (Team, Me and other pages keep it). Branch `claude/peaceful-knuth-91pcqv`. Tests: new `tests/test_home_calendar_tab_browser.py` (320, 390, 430 with large text, 1280 px); the home, calendar, seasonal and appearance test files (132) passed locally with no skips. Next action: merge the PR when CI passes; merging deploys.

## Home Phase 3: Team layout C built — December 10, 2026

The owner chose layout C (team hub). Team now runs: greeting, search, Today (who is where, by name), Needs you (approvers' queues and who has not filed; personal rows are one tap away on Me), This week (one line each for wellness, work arrangement and activities), Coming up, Trends and charts (folded), shortcuts. The growth card, leaderboard card and three doors left Team; `HOME_PAGE_PLAN.md` section 13 has the detail and the before/after sizes (section head on a phone 5,107 → 2,312 px; team content starts at 313 px instead of 1,681 px). Team keeps the full greeting with the companion's room while Christmas or New Year artwork is on.

Built on `claude/elegant-heisenberg-i3meq4` as three commits (Today, Needs you, This week) in PR #757 into `claude/home-team-phase3`; main was merged in twice (#754, #758, calendar refinement) with no code conflict. Verification: the six CI shards, dependency audit, release metadata and WebKit accessibility passed on the PR; one shard needed a single re-run because its artifact upload lost the connection after all 1,723 tests had passed. Locally the home, team, wellness, work-arrangement, calendar, companion and seasonal test files passed with no skips; the whole suite was not run locally (too slow in this workspace). Rendered at 320, 390 and 1280 px with a synthetic 10-person section: no sideways scroll, no page errors.

Limits: three of the four section-12 decisions were not answered and were built the cautious way (charts stay folded on home; scopes over 15 people show counts with names one tap away; no wellness break times on Team). Not checked on a physical phone.

Next action: PR #755 (`claude/home-team-phase3` → `main`) releases Team once its checks pass; merging it starts the Hugging Face deployment. Afterwards the owner can answer the three open choices in section 13.

## Home page Phase 3 (Team) started — December 10, 2026

Branch `claude/home-team-phase3`, started from PR #753's head (Me redo: compact greeting, My week, My requests). Owner's decisions: growth and leaderboard stay as shortcut links on Me, the three doors stay for now, Team stays the default tab (`HOME_PAGE_PLAN.md` section 11). No code changed yet; `changes/home-team-tab.md` is a placeholder to rewrite when Team changes. Next step, in a new session: assess Team as section 11 describes and offer layouts; build only the one the owner picks. If PR #753 has merged, merge main into this branch first.

## Calendar refinement: phases 5 and 6 — December 10, 2026

PR #754 (section colours and phases 1–4) passed CI and was merged to main on the owner's instruction to continue the plan and merge when checks pass; the merge starts the production deploy. Branch `claude/pensive-johnson-ppp5y6`, restarted from main, builds phases 5 and 6 of [the plan](CALENDAR_REFINEMENT_PLAN.md). Phase 5: on a phone "+ Add" opens Quick add, which gains a place field; `static/js/calendar_times.js` sets the end time an hour after the start and asks the new `GET /calendar/overlaps` whether the people being added are already booked (it reads through `office_calendar.items_between`, so only items the asker may see are named, and saving is never blocked); the full form shows ticked people as chips and folds the repeat row and "Other sections involved". Phase 6: the colour and icon key is a one-line fold, and the feedback button is in the page flow on `/calendar`. Local, synthetic data: the non-browser calendar, home, rooms, browser-security and release-note tests and the calendar browser tests passed; the full suite and shuffled order run in CI. Limits and owner choices still open: Month starts on Sunday on purpose (the Word calendar does); calendar times are 24-hour beside the room picker's AM/PM; lighter cards and one icon set wait for a look on the preview; check `/calendar/colours` against the live unit names after the deploy. Next action: merge this PR when CI passes, then the owner's choices above.

## Calendar refinement: section colours and phases 1–4 — December 10, 2026

The owner asked for an assessment of the calendar's flow, fill-up and visual design and a plan; it is saved as [the calendar refinement plan](CALENDAR_REFINEMENT_PLAN.md) with the owner's four decisions (view names, Quick add first on phones, remember the last view, a distinct colour for every section). Branch `claude/pensive-johnson-ppp5y6` builds phase 1 and the colours. `calendar_tones.py` gains Navy, Olive and Teal (14 colours) and `DEFAULT_SCHEME`; `effective()` gives the bureau, S1–S10, MSU and AU a distinct colour unless one was chosen, and `office_calendar`, the Word import's colour reading and `/calendar/colours` use it. No setting is written. Month, Week, Timeline and the home week list now style every colour (five of eleven fell back to grey). Phase 1: the item sheet loads `calendar_entry.css` on both calendar doors, `calendar_guidance.plain_error` and `when_label` give plain refusals and friendly dates, nine calendar templates use `APP_VERSION` instead of a pinned 7.87, and the phone Save bar is one row. Phase 2: the item page opens with one "Activity details" card (date, place, link, people, Join, Edit), documents fold under one line on phones, and the sheet shows facts and actions only. Phase 3: `calendar_routes.remember_view` keeps the layout and scope a person chooses in the `cal_pref` cookie on `/calendar` and the home tab (the "Save as preferred view" button is removed; `POST /calendar/preference` still answers old pages), and the phone toolbar is three 44 px rows, so the first day starts near 281 px instead of 554. Phase 4: the views read List, People, Timeline, Week and Month with unchanged `view=` values (`week` is People, `schedule` is Week), People is a day-by-day list on phones, and later days of a multi-day item are slim rows. Local, synthetic data: the calendar, home and release-note tests and the calendar browser tests passed after each phase; the full suite and shuffled order ran only in CI. The owner told this session to continue the plan and merge when checks pass. Limits: units are matched by short name, path or "Section N", so check `/calendar/colours` on live data; Dark Blue, Dark Yellow and Teal Word highlights now name a unit; Month still starts on Sunday on purpose (it matches the Word calendar) until the owner says otherwise; the feedback button still floats over content, and calendar times are 24-hour beside the room picker's AM/PM. Next action: phase 5 of [the plan](CALENDAR_REFINEMENT_PLAN.md), faster adding, on a fresh branch from main.
## Home page "My requests" on Me — December 10, 2026

Same branch and PR #753. Below "Needs you", Me lists my requests still under way with their steps (`office_connect.my_requests`, `HOME_PAGE_PLAN.md` section 10): wellness breaks, work arrangements, room requests, supplies and travel filings; "Needs you" drops the waiting lines this list now shows. Tests: three new in `tests/test_home_me.py` (listing and steps, one failing module, every source against the real schema); 302 passed across the home, calendar, wellness, accessibility and seasonal files. Next step: the owner reviews the preview of PR #753; then Phase 3 (Team), the remaining Phase 0 items, or the default-tab decision.

## Home page Phase 0: calendar order and feedback button — December 10, 2026

Branch `claude/inspiring-wright-qnppty`, after PR #751. 1. `office_calendar._time_rank` orders a day: all-day items first (unchanged), then the timeline, where a time note holding a clock time sorts at that time, "AM"/"Morning" at the end of the morning and "PM"/"Afternoon" at the end of the day; other notes last. Used by `items_between` and the month grid's lanes. 2. On the home page (all three tabs) the 💬 feedback button is in the page flow at the end instead of fixed in the corner, as on the calendar entry and Office floor pages. Tests: two in `tests/test_calendar_page.py`, new `tests/test_home_feedback_browser.py`. The other Phase 0 items (keyboard legend, "Nobody has filed yet", leaderboard ties, holiday-only days) are not done. Next step: Phase 1, the smaller greeting with the companion beside it.

## Home page Phase 1 on Me — December 10, 2026

Same branch, after Phase 0. On Me the companion is drawn at 84 px beside the greeting (`pet_stage(" me-hero-pet", 84, false)` in `templates/office_connect.html`), and on phones the assistant link is a ✨ button beside the search box (`HOME_PAGE_PLAN.md` section 8). Team is unchanged. Tests: home, seasonal, accessibility and feedback files pass (345); opt-in avatar browser tests pass apart from the known `animal_batch` failures. Next step: "My week" on Me, or Phase 3 (Team) if the owner prefers.

## Home page "My week" on Me — December 10, 2026

Same branch and PR #753. On Me the calendar card is "My week" (`office_connect.my_week`, `HOME_PAGE_PLAN.md` section 9): seven day buttons and the chosen day's items, including my wellness breaks and room requests; radio buttons and CSS, no script. Team keeps "Coming up". Tests: `tests/test_home_me.py` (two new), new `tests/test_home_week_browser.py`, card tests in `tests/test_calendar_home.py` accept either title; 459 passed across the home and calendar files. Next step: "My requests" on Me.

## Home page Me tab, layout C — December 10, 2026

Branch `claude/inspiring-wright-qnppty`, PR #751, merged to main on the owner's instruction (December 10, 2026), which starts the production deploy. The Me tab of `/` now has a status row, "Needs you" (to-do plus bell) and shortcuts; the companion stays at the top, inside the Christmas/New Year banner when that theme is on (`docs/HOME_PAGE_PLAN.md` section 7). Team is unchanged. Tests: new `tests/test_home_me.py`; home, seasonal and avatar tests updated (the Christmas room test now runs on Team, and a new check covers the companion in the Me banner). `test_avatar_animal_batch_browser` fails on main too, unrelated. Next step: the owner reviews the preview; then "My week" and "My requests", or Phase 0 fixes.

## Home page assessment and plan — December 10, 2026

Branch `claude/inspiring-wright-qnppty`, analysis only. `docs/HOME_PAGE_PLAN.md` assesses the Me, Team and Calendar tabs of `/`, measured at 390 and 1280 px on an isolated synthetic database, and proposes six phases (0 fixes, 1 top of page, 2 Me, 3 Team, 4 Calendar, 5 measure). One bug found: calendar items with only "AM"/"PM" sort before timed items on the same day (`office_calendar.items_between`). Next step: the owner answers the four decisions in section 5 of the plan, then Phase 0.

## Documents 5.2: staff study kit on the preview — December 10, 2026

Item 5.1 merged as PR #749 and deployed. Branch `claude/epic-feynman-6xp4dj` prepares 5.2. New `documents_study_seed.py` loads three fake personas into the private preview (`scripts/preview_app.py`), each with a task waiting: records staff (`records@example.invalid`) with four Inbox emails, the Director (`director@example.invalid`) with a letter awaiting the first instruction, and a contributor (`contributor@example.invalid`, Study Division) with an assigned letter. They share the preview password. `docs/DOCUMENTS_STAFF_STUDY.md` has the consent statement, facilitator script, task cards, designed-path counts, thresholds and record sheet. `tests/test_documents_study_walkthrough.py` boots the staged preview bundle and runs all six tasks at 390 px through `tests/study_walkthrough.py`, checking each saved. It found that acknowledging needs a typed progress note (the field is required), which the kit asks facilitators to watch. `scripts/deploy_preview_hf.py` now also stages the `docs/` files production ships, fixing a preview Inbox crash on the missing routing draft. No staff session has run. Next step: the owner authorizes the study, gives participants access to the private Space and gets consent; then sessions follow the kit. Otherwise the user chooses what comes next.

## Documents Phase 5: measures — December 10, 2026

Item 4.3 merged as PR #747 and deployed; Phase 4 is complete. Branch `claude/epic-feynman-6xp4dj` does 5.1. New `documents_measures.py` computes office totals from data the module already keeps: registrations by route (Inbox events carrying `intake_ids`, split by the new `one_tap` flag that `documents_intake.confirm_suggestions` passes to `register`; New document registrations are `registered` events without an Inbox registration), hours from `document_intake.discovered_at` to the Inbox registration event, and Inbox items still waiting at the end of each of the last 14 days (registered items close at their registration event, dismissed ones at `updated_at`; replies reviewed with their first email are left out). `/admin/ux-insights` shows them in a "Documents measures" card, for the selected window up to 90 days. The plan's Phase 5 section records the after-measurement of every screen at 390 px against the baseline and the designed steps per job. Tests: `tests/test_documents_measures.py`. Next step: 5.2, the staff usability study in `docs/DOCUMENTS_NEXT_PHASE_HANDOFF.md`, only once the owner authorizes it with an approved preview and staff consent; otherwise the user chooses what comes next.

## Documents item 4.3: short registration — December 10, 2026

Item 4.2 merged as PR #746. Branch `claude/epic-feynman-6xp4dj` does 4.3, the last Phase 4 item. `templates/documents/new.html` now has three steps: "1. What is it?" (direction, subject, type, sender, document date, received time), "2. Shared work" and "3. Register". Drive link, unit, deadline, priority, references, receipt channel and evidence fold into `#intake-more`, and the requests and focus-area form into `#intake-understanding-options`. Both are `details.intake-optional`, open when the page is re-shown with values in them, and `static/js/work-intake.js` opens them when a reading or an edit fills one of their fields. The "Approve details" gate is removed. The `confirmed` box is the single confirmation and is cleared by any edit, direction change or new reading; registering is still blocked while a PDF is being read. Server validation is unchanged: requests and focus area were already optional, and must be confirmed only when filled. On the record page, `understanding_detail.html` shows an "Add details" card (linked from the top of the record) for incoming records with no request status, request or focus area, opening the existing `/documents/{id}/understanding` review. Inbox review is unchanged: under decision 1, mail that needs action keeps its review before the number. Tests: new `tests/test_document_short_registration.py`; browser tests no longer click "Approve details" and open the requests section first. Next step: Phase 4 is complete. Phase 5 (measure) is ongoing and has no PR queued; the user chooses what comes next.

## Documents item 4.2: one-tap registration for For-information mail only — December 10, 2026

Item 4.1 merged as PR #744. Branch `claude/epic-feynman-6xp4dj` does 4.2, the owner's decision 1. `documents_intake.one_tap_ready(labels, draft)` allows a number in one tap only for email whose action label is "for information", with a suggested type, no deadline and no urgency. `confirm_suggestions` refuses anything else before claiming it (so a single tap, a stale page or bulk confirm cannot register action mail), and `list_page` marks each item `one_tap` for the template. The Inbox card shows "Registers as: subject · from sender · dated date" from the draft next to the button; bulk confirm uses the same flag. Test changes: `tests/test_documents_intake_lanes.py` now expects due, action and invitation mail to be refused (it used an invitation for the stale-revision check, which now uses a new For-information mail) and checks the summary line. Next step: 4.3 (short registration: Step 1 issues the number; requests and focus area move to "Add details").

## Documents item 4.1: one registration rule for manual and Inbox — December 10, 2026

Item 3.5 merged as PR #743 and deployed. Phase 4 is split into three PRs (4.1–4.3, ticked in the plan). Branch `claude/epic-feynman-6xp4dj` does 4.1, the owner's decision 2. `documents.receive(conn, user, doc)` runs inside both registration transactions (`documents_intake.register` and `documents_registration.register`, guided through `work_intake.register_in_transaction` or legacy): incoming records get `instruction_state='pending'`, so they wait for the Director's first routing instruction, and outgoing ones `not_required`. A record is `verified` when the registrant passes `permissions.officer` for it (a records officer for its unit, the Director or a seat over it); otherwise it stays `pending` and a records officer verifies it before the Director can instruct (`route_instruction` already requires verification). Owner's decision during 4.1 (December 10, 2026): shared work chosen when registering incoming mail waits too. `work_intake.register_in_transaction` saves the choice in the new `document_pending_work` table instead of creating or linking the work (`work._document_for_link` refuses a record awaiting the Director). `documents.mutate` calls `work_intake.start_pending` after `route_instruction`, in the same transaction and as the registrant, inside a savepoint: if the work cannot start, the instruction stands, the reason is kept on the row and in a `pending_work_failed` event, and the record page shows it. Tests that create shared work at registration now use outgoing drafts, where it still starts immediately. Manual incoming registration no longer creates automatic assignments; routing rules still set its policy and default deadline at registration, and are re-evaluated at the Director's instruction. Inbox behaviour is unchanged, since its reviewers hold a bureau-wide records grant. New document's confirm step says incoming documents go to the Director. Tests: `tests/test_document_registration_rules.py`. Next step: 4.2 ("Confirm and register" for For-information Inbox mail).

## Documents item 3.5: state-fit actions — December 10, 2026

Item 3.4 merged as PR #741 and deployed; it also fixed the Office floor tap test (`head()` now finds a point on a person that nothing covers, after the lunch counter covered Ben's head). Branch `claude/epic-feynman-6xp4dj` does item 3.5. `documents.fits(doc, action)` says whether the record's state accepts an action, mirroring the state checks in `mutate` and `documents_operations.attach`: Reopen only on closed or cancelled records, which otherwise accept only receipt and relate; while the first routing instruction is pending, no lead, assignment, re-evaluation, status change, close, review or attach; no cancel, field correction or attach once released; reconcile only when `reconcile` is set; an incoming record is not offered the status it already has; review only for unreleased outgoing records; acknowledgment only once released. Role checks are unchanged. `detail_context` passes `fits` to `detail.html`, which wraps each action form in it. Person pickers (`forms.html` `person`) carry `data-person-picker`; `static/js/document_person_picker.js` adds a search box to lists of 8 or more, narrows the options as you type, and chooses a single match; without JavaScript the plain list works. Tests: three in `tests/test_document_guidance_routes.py` (page by state, incoming status, and hidden actions are the ones `mutate` refuses) and one in `tests/test_document_guidance_browser.py`. Next step: item 4 (two-step registration), with the owner's decisions recorded under Phase 4.

## Documents item 3.4: Reply — December 10, 2026

Item 3.3 merged as PR #740 and deployed. Branch `claude/epic-feynman-6xp4dj` does item 3.4. An incoming record that is not cancelled or archived shows a Reply button under its status line. It opens `/documents/new?reply_to=<id>` as an Outgoing draft with the subject "Re: …" and a "Replying to …" note; the record must be visible to the user, or the page returns 404. On save, `documents_registration.reply_target` checks the record again and that the direction is Outgoing (400 otherwise), and the new record gets a `reply` row in `document_relation` in the same transaction. A retried submission links nothing twice. The typed-ID "Link a reply or related record" form stays for other links. Tests: `tests/test_document_reply_routes.py` and a reply test in `tests/test_document_registration_browser.py`. Next step: item 3.5 (state-fit actions).

## Activity draft failed on multi-line lists: relay fix — December 10, 2026

A Notice of Meeting draft (entry 512, revision 7) showed "The document service refused this request". The Space log
gave the relay's own reason: `TypeError: Cannot read properties of null (reading 'setListId')`. `applyBlocks_` in
`apps_script/travel_docs.gs` chained `setListId` onto `ListItem.setText`, which returns nothing in Apps Script, so every
list-type block with two or more lines failed. The JS test fakes returned the item from `setText`, which hid it; they now
return nothing, and the old script fails `tests/test_activity_office_relay.py` with the same error. Fix on
`claude/practical-planck-sg2ytj`. Verification: relay, travel-script and activity-doc suites, 185 passed.

Next action: the owner pastes `apps_script/travel_docs.gs` into the "Office Connect Travel Documents" Apps Script project,
deploys a new version and presses Draft again on the activity. The app release itself only carries the source and the note.
Limit: activity drafts still show only the generic sentence; the relay reason is in the Space log alone.

## Documents item 3.3: Shared work in For me — December 10, 2026

Item 3.2 merged as PR #739 and deployed. Branch `claude/epic-feynman-6xp4dj` does item 3.3. `/documents/actions?view=work` (with `work=waiting` for "Waiting for review") renders `work_inbox.page` items as `doc_card`s through `documents_actions.work_page`; the same permission checks and cursor paging apply, and bad `work` or `before` values return 400. `work_inbox` entries now carry `kind` and `state`, so the "Needs my action" view leaves out unmigrated document contributions in `assigned`, `acknowledged`, `in_progress` or `submitted`, which My next steps already shows. Work targets read "Target Friday" or "2 days overdue", since they are internal planning dates. The For me tab row gains "Shared work", the old "My shared work" sentence is gone, and the launcher's My work entry (`app.py`) opens the tab. `/work/mine` and the Work section's own navigation are unchanged. Tests: `tests/test_documents_shared_work.py`; the screen audit now captures the tab as `shared-work`. Next step: item 3.4 (Reply).

## Documents item 3.2: one-tap card steps — December 9, 2026

Item 3.1 merged as PR #738. Desk cards carry a `form` (and the document `revision`) for two steps, rendered by `quick_form` in `templates/documents/cards.html`:

1. Instruction: "Mark read" posts `instruction_read` with `directive_id`.
2. Contribution: a required one-line progress note and one button per `guidance.assignment_choices` transition, posting `contribution` with `assignment_id` and `status`.

Both post to the existing `POST /documents/{id}/{action}`, so CSRF, permission and revision checks are unchanged. A hidden `after=queue` makes the route return to the validated `return_to` For me URL with `done=read` or `done=contribution` (`documents_navigation.return_to_queue`), which For me shows as a status notice; an unsafe `return_to` falls back to the record. The step-generation triggers already invalidate the cached For me index. The card keeps a secondary link to the step on the record, because instruction text on the card is cut to 240 characters.

Undo (owner's decision, December 9, 2026): the notice after a one-tap step carries an Undo form for `UNDO_MINUTES` (15) in `documents.py`. `instruction_unread` deletes the reader's own read row. A contribution event now stores `previous` (status and outcome), and `contribution_undo` restores it as a new history event, only for the person who saved it, only while the assignment still has that status and no later contribution event touched it (409 otherwise).

Deviations from the plan, agreed with the owner: "Confirm lead" needs a person chosen, so it keeps the record page. "Confirm and register" belongs to the intake flow that item 4 reworks. Tests: `tests/test_document_one_tap_routes.py` (one tap returns to For me, stale revision 409, blank note 400, bad form token 403, another person refused, off-site `return_to` ignored, undo of each step, late or overtaken undo refused, another person's undo refused) and `tests/test_document_one_tap_browser.py` (390 and 1280 px). Phone For me 4,388 → 4,905 px in the screen audit, from the note field on each contribution card; no overflow, nothing covered. Next step: item 3.3 (merge My work).

Owner's decisions for item 4, December 9, 2026 (recorded under Phase 4 in `docs/DOCUMENTS_SIMPLIFICATION_PLAN.md`): (1) For-information mail only may be numbered before requests and focus area are reviewed, through a one-tap "Confirm and register" on its Inbox card; mail for action keeps review first. (2) Manually registered incoming mail goes to the Director, like Inbox mail. Item 4 is no longer blocked.

## Documents item 3.1: one card per document — December 9, 2026

Item 2.3 merged as PR #736, with three Office floor test fixes: a parol lantern or the beach chair stays on top and tappable, and a person on the same spot is tapped by the head. `documents_actions.group_cards` groups the flat desk cards by document at display time only; the flat list, counts, filters and paging are unchanged. The lead step is the first by state (ready, attention, waiting), then overdue, then the document's workflow step before a personal instruction or contribution, then the earlier deadline. `doc_card` takes a `more` list rendered as `<details class="doc-card-more">` ("+N more steps"); each step keeps its own anchor id, chip, deadline, body text and link, and `document_action_link.js` opens the details when the return link targets one of them. Tests: `test_one_card_per_document_leads_with_the_step_to_act_on`, `test_desk_shows_each_document_once_with_its_other_steps_folded`; the contribution browser case now opens "+N more steps" first, and the shared-card test counts chips in the card header only. The screen-audit seed has one step per document, so desk height is little changed (phone 4,388 px, no overflow, nothing covered). Next step: item 3.2 (one-tap actions).

## Documents item 2.3: record page layout — December 9, 2026

Built on top of PR #735 (items 2.2 and 2.4); it becomes its own PR once #735 merges. `templates/documents/workspace.html` now lays out the record page in this order: the action workspace first (next step, current action, routing slip), then the source. The source is one full-width `<details id="document-source">` that starts collapsed, or open when a `?file=` tab was chosen. `document_action_link.js` already opens a `<details>` that is a hash target, so the "Source" section link opens it. With no file and no email body it is a one-line "Document · No source file is attached yet." From 761 px up, the routing slip sits beside the next step. The Drive iframe loads only when the preview is opened. Record page at 1280 px: 2,142 → 1,936 px; at 390 px: 2,614 → 2,487 px; no overflow, nothing covered. Next step: Phase 3, item 3.1 (one card per document).

## Documents items 2.2 and 2.4: phone bottom bar and labels — December 9, 2026

Item 2.1 merged as PR #734, which also fixed an Office floor bug: someone the idle routine seated in the beach chair could not be tapped, and that failed `test_a_bubble_and_a_poke_reach_the_other_person` at random. Branch `claude/epic-feynman-6xp4dj` does items 2.2 and 2.4.

1. Labels: For me (was My desk), Records (was Register), New document (button and page heading). Back links read "Back to For me" and "Back to Records". URLs are unchanged.
2. Below 600 px, `.doc-bottom-bar` ("Documents shortcuts") replaces the tab row: For me, Inbox, Search (`/documents#records-search`), New, and More (a `<details>` holding Records, Overview, Settings). Other pages get `scroll-padding-bottom` so scrolled-to controls stay above the bar, and the feedback button sits above it. The Inbox review page hides the bar because its sticky review actions come first.
3. At 600 px and wider, the primary nav is one segmented tab bar.
4. Badges come from `context()` in `documents_routes.py`. Inbox uses `documents_intake.lane_counts`. For me uses `documents_actions.badge_count`, which reads only a cached personal index for the current generation and never builds one. A first attempt that built the index on every page broke `test_complete_http_page_query_growth_is_bounded`.
5. `tests/test_documents_navigation_tasks_browser.py` runs the plan's three tasks ("my items", "new mail", "find a letter") at 390 and 1280 px.

Next step: item 2.3 (record page layout).

## Documents item 2.1: shared card — December 9, 2026

Item 1.6 merged as PR #733 and deployed. Branch `claude/epic-feynman-6xp4dj` does item 2.1. `templates/documents/cards.html` holds `doc_card`, `status_chip` and `initials`. My desk renders every card with `doc_card`: a status chip with an icon, the deadline in words from `documents_actions._date_label` ("2 days overdue", "Due today", "Due tomorrow", "Due Friday", then the full date), the subject with the number under it, the responsible person with an initial, and one primary button. The title link's `::after` covers the card, so a tap anywhere opens the record; the button and the scrollable detail sit above that layer. The Register and Inbox keep their table markup, which became phone cards in item 1.4 with table semantics kept, and use `status_chip` for the workflow and review states. The optional interactive Register grid (`document-registry.js`) is unchanged. Phone My desk 4,171 → 4,472 px because of the button and initials; no overflow, nothing covered. Next step: items 2.2 and 2.4 together (phone bottom bar and labels).

## Documents item 1.6: setup gaps to administrators only — December 9, 2026

Item 1.5 merged as PR #732 and deployed. Branch `claude/epic-feynman-6xp4dj` does item 1.6. The `closure_policy` and `release_policy` guidance stages (a document type with no closure or release requirements) no longer make desk cards for anyone (`SETUP_STAGES` in `documents_actions.py`), so they also drop out of the step counts. Workflow administrators get one "Needs workflow setup" banner on My desk from `_setup_gaps`: open records they can view in their workflow units whose policy lacks `closure`, or, for outgoing records, any of `signature_required`, `release` and `ack_required`. The banner counts them by type and links to `/documents/rules`. On the record page the same stages read "Waiting for workflow setup … Nothing is needed from you now." for everyone else; a workflow administrator for the record's unit sees what to set up and a link to the routing rules. `test_document_step_filters.configure` now makes its "Needs attention" sample with a sign request whose outcome is unknown, because a missing policy is no longer a desk step. Phone My desk 5,617 → 4,171 px in the screen audit. Next step: item 2.1 (shared card).

## Documents item 1.5: quieter Overview — December 9, 2026

Item 1.4 merged as PR #731. Branch `claude/epic-feynman-6xp4dj` does item 1.5: the workflow chart and count table list only stages with records, and the zero-count stages are named under "Show all states (N with no records)". Each count table sits in a "Count table" disclosure that is open in the HTML and is closed by `document-dashboard.js` only after that panel's chart renders, so without JavaScript or when charts fail the tables stay open (the always-available-table rule). Minimum chart height 260 → 160 px. Exports and the JSON data are unchanged. Two browser tests were updated for the intended change: the draft bar is found by label, and two tests open "Count table" before using the table. Phone Overview 3,523 → 2,102 px. Next step: item 1.6 (setup gaps to administrators only).

## Documents item 1.4: phone cards — December 9, 2026

Item 1.3 merged as PR #730. Branch `claude/epic-feynman-6xp4dj` does item 1.4: below 600 px the standard Register and Inbox tables (`.doc-cards`) show each row as a card, with labels from `data-label`, the Register subject first and the number small. Explicit table roles keep the semantics that `display:block` would drop; the header row is visually hidden. The interactive Tabulator grid, opened on demand, is unchanged. Computers keep the tables. Phone Register 2,287 → 2,659 px for 8 records (labelled fields replace a squeezed table whose columns were cut off); Inbox 1,384 → 1,449 px. Next step: item 1.5 (quieter Overview).

## Documents item 1.3: one Inbox filter row — December 9, 2026

Item 1.2 merged as PR #729. Branch `claude/epic-feynman-6xp4dj` does item 1.3: the Inbox keeps the lane row visible; status and reviewer chips sit in one "Filter: Waiting · All reviews" disclosure that opens by itself when either is not the default or the user holds active reviews, so a chosen filter and "My reviews" are never hidden. Filter logic and URLs are unchanged. The "Inbox tools" and "Filter" summaries now draw their own ▸ marker (flex summaries lose the native one). Phone Inbox 1,473 → 1,384 px. Next step: item 1.4 (cards on phones).

## Documents item 1.2: Inbox tools — December 9, 2026

Item 1.1 merged as PR #728. Branch `claude/epic-feynman-6xp4dj` does item 1.2: the Inbox shows one "Drive last checked …" status line (adding the check state when it is not idle) and a collapsed "Inbox tools" section holding the Drive-check details, "Check Drive now", intake settings, clear queue and routing keywords (administrators), learning report and daily digest. They were not moved into Settings ▸ Intake as the plan said, because that page is administrators-only and reviewers use the digest, learning report and Drive check. Queue messages and sync errors stay visible. Phone Inbox height 1,660 → 1,473 px. Next step: item 1.3 (one filter row in the Inbox).

## Documents item 1.1: "How this works" — December 9, 2026

Branch `claude/epic-feynman-6xp4dj` does plan item 1.1: a shared `how_it_works` macro (`templates/documents/help.html`) holds each screen's explanatory paragraphs in one collapsed disclosure on Register, My desk, Overview, Inbox, New correspondence and the Inbox item; the Register's interactive table has its own "How this table works". Count lines, status messages, links and the "keep this page open" warning stay visible. Overview snapshot and My desk "As of" times use `humandt`. Phone page heights fell by 50–290 px against the Phase 0 pages (Inbox 1,954 → 1,660 px). Next step: item 1.2 (settings out of the Inbox).

## Documents Phase 0 fixes — December 9, 2026

Branch `claude/epic-feynman-6xp4dj` (stacked on PR #725's branch) does plan items 0.1-0.4 in `docs/DOCUMENTS_SIMPLIFICATION_PLAN.md`: `documents.css` uses app theme tokens instead of undefined variables and fixed colours; Documents pages leave room for the feedback button; the Inbox item's action bar sticks only while a review is active, and its "Review next" note sits above it; records, Register (table and interactive grid), Inbox and Inbox item show dates via `humandate`/`humandt` and capitalised states. Exports keep raw values. 1,544 Documents/work tests passed locally after updating five grid assertions for the new date wording; 9 OCR tests fail here and on unchanged code (no Tesseract); the WebKit gate could not run here (no WebKit), CI runs it. The capture script now also records end-of-page overlaps and dark/contrast screenshots. Next step: owner review of the PR, then item 1.1.

## Documents simplicity assessment — December 9, 2026

Branch `claude/exciting-heisenberg-io825r` adds `docs/DOCUMENTS_SIMPLIFICATION_PLAN.md`: a phone/desktop screenshot audit of every Documents screen (isolated test database, synthetic records), process-flow and visual findings, and a six-phase plan (0 fixes, 1 tidy, 2 cards and bottom bar, 3 one-tap actions and Reply, 4 two-step registration, 5 measure). It also adds `tests/ux_capture_documents.py` (opt-in screenshot audit, not collected by normal runs) and an implementation guide with files, tests, model/effort and a progress checklist per item. No application code changed. Next step: a new session takes item 0.1 from that checklist on its own branch from `main` (the plan must be on `main`, or the session must start from this branch).

## Natural companion routines

Branch `feature/natural-office-routines` adds local visual routines for online and offline companions in all four settings. Phone-width Chromium checks exercise wordless conversations in populated scenes. Next step is phone review of the activity mix and pacing.

## Neighborhood Café furniture and counter

Draft PR #710 on `fix/cafe-furniture-interactions` includes painted workstations, pastry and coffee orders, booth invitations and office chat. Companions can finish orders at a seat. The optional camera follows walks, and the café lighting follows local time. All 46 isolated office floor tests passed, including phone-width camera tracking, shared dining, reconnecting and morning/evening lighting. Next step is phone review.

## Wellness gym artwork and avatar placement

Branch `fix/floor-gym-art` replaces the opaque gym tile and keeps companions on the clear floor in front of the equipment. Phone-width Chromium checks cover the approved break and wellness form. Next step is visual review.

## Release notes instead of version bumps: candidate 11.06, December 8, 2026

Owner merges several PRs at once; every PR edited APP_VERSION, both changelogs and the sw.js cache version, so
parallel PRs clashed (today 11.02 -> 11.03 -> 11.04 renumbering, each costing a merge and a CI rerun). Now a PR adds
`changes/<topic>.md` and never edits versions (`scripts/release_notes.py check` in the metadata job rejects
version edits and rewritten released notes). On main, each first-parent merge that adds notes is one release:
version = committed APP_VERSION + 0.01 per release since APP_VERSION last changed. The deploy job (fetch-depth 0)
runs `stamp`, which writes version.py, CHANGELOG.md and sw.js in the uploaded copy only, then `check_release`
verifies they agree. Committed files stay at the 11.05 base (#706 merged first with a manual bump, the last one); `python scripts/release_notes.py current` prints
the shipped version. Faster merge-to-live results (Dec 8): PR checks 80 -> ~10 min; deploy 77 -> ~5.5 min
(7 of 7 deploys reused PR results); nightly-shuffled starts on main (run 47996788546). Stale queued deploy run
47899646249 (Dec 7, ae9ddf1) cannot be cancelled (HTTP 409) or deleted (403) from this session; harmless, the
owner can delete it in Actions. Next: merge on green, confirm deploy shows 11.06.

## Office furniture actions — December 8, 2026

Review branch `feature/office-integrated-actions` adds room requests, wellness filing and a weekly TV calendar to the Office floor. Mobile Chromium exercised all three submissions against an isolated database, including seeing the saved event in the agenda. Room and wellness requests retain their approval workflows. Next step is phone review before any production release.

## Faster merge-to-live: nightly start fix — candidate 11.04, December 8, 2026

Step 4 (11.01, PR #703) PR CI took 9.3 min (shards 7.4-9.1 min; 11,550 tests across the six JUnit
reports) and merged as ca661c7; deploy run 47991409633 reused the PR suite (~4 min to deploy). The first
manual nightly-shuffled run (47989943242) failed before creating any job. Branch dispatches isolated
the cause to passing `${{ github.run_number }}` into the number input `shuffle_seed`; release-checks now
computes the seed itself (`full_shuffle && github.run_number || 311`). Branch run 47992001106 started all
jobs with this fix. Renumbered 11.02 -> 11.03 -> 11.04 as #701 and #699 released first.
Next: merge on green; confirm the scheduled nightly run.

## UNA logo for Google Slides advisories: candidate 11.03 — December 8, 2026

10.94 (released Dec 7: PR #694 merged as fd8b1d3, deploy run 47855952679 succeeded, live sign-in
page showed 10.94) put the UNA logo only on the generated advisory picture (`advisory.py`). The owner's
test advisory 2026-1208-001, made from the Google Slides master (`TPL_advisory`), had no UNA logo: that
master lives in the office mailbox's Drive and is not reachable from the owner's Drive connector.
First version of `addUnaLogoToMaster()` (looking for logo pictures on the slides) skipped all 4 master
slides: the owner's `describeAdvisoryMaster` readout showed each design is one full-page picture in the
slide's layout. Second version redrew the letterhead on slide 1's layout only (slides 1 and 4); the
owner said every design must have the logo and that the UNA logo sat too high next to the two logos.
Third version (current): screenshots of all designs show the same letterhead geometry measured from the
band below it; the slide 1 result showed the logo 3.8 pt above the seal's centre, so positions moved
down (cover 0-103 pt). The owner then pointed to the UNA Visual Identity "Logo System" slide: UNA is as
tall as the Bagong Pilipinas logo, tops and bottoms in line. Logo now 146.9 x 63.4 pt at (174, 23), so its
artwork spans 23.8-85.7 like the two logos; divider at 332 pt, office name box from 338 pt. Designs: slide 1 white (#FFFFFF, ink #103737,
divider black), slide 2 cream (#ECE8E2, ink and divider #103737), slide 3 dark (#0E3636, white ink,
divider and reversed logo); slide 4 shares slide 1's layout. A rerun removes the earlier drawing first.
The logo asset was rebuilt with solid fills (the first cut was slightly see-through, which washed out
on cream and dark). Checked with mock-ups on the owner's screenshots. Verification: Node harness
`tests/js/una_logo_harness.js`, 3 tests in `tests/test_advisory_slides.py`; slides and advisory
suites passed. Owner ran the final script on Dec 8 (log: slide 1 redrawn, slides 2 and 3 added, slide 4 shares slide 1)
and confirmed it done. The app's generated advisory picture (`advisory.py`) now follows the same rule:
UNA as tall as Bagong Pilipinas (artwork y 46-196 design units), divider at 756, office name from 790.
Owner asked to merge once CI passes. While its CI ran, 10.98-11.00 (faster merge-to-live steps) were released
from another branch, so this release was renumbered 11.01 when main was merged in; 11.01-11.02 were then released from
other branches during its CI, so it was renumbered again to 11.03.

## Faster merge-to-live, step 4 of 4: session schema template — candidate 11.01, December 8, 2026

Step 2 (10.99) deploy run 47987918876 took 5.4 min. Step 3 (11.00, PR #702) PR CI took 14.6 min and merged
as 9da9cbb; nightly-shuffled run 47989943242 was started manually to prove the full-shuffle path. GitHub
merge queues are not offered for repositories owned by a personal account, so step 4 instead removes the
largest per-test cost: `tests/conftest.py` copies a session schema template into each new, empty test
database (see RELEASE_GATES.md). Locally, init_db fell from 0.26 s to 6 ms; test_telegram_mentions.py took
17 s instead of 49 s; a shard ran 0.16 s/test instead of 0.34 s, and its non-browser failures (OCR and
browser prerequisites missing in this container) fail identically with the template off.
Next: merge on green; refresh tests/shard_weights.json from a post-11.01 CI JUnit if shards drift apart.

## Faster merge-to-live, step 3 of 4: shuffled order nightly — candidate 11.00, December 8, 2026

Step 1 (10.98) deployed: deploy run 47985568901 reused PR #698's passing suite, ran metadata, audit
and deploy in 4.9 min (04:25-04:30 UTC, after waiting 6.5 min behind the 10.97 deploy); live check
v10.98 OK. Step 2 (10.99, PR #700) PR CI took 15.6 min (12 shard jobs, 9.8-15.4 min each) and merged
as f6661b9. Step 3: pull requests and deploys run the normal order only (six shards); new
`nightly-shuffled.yml` (19:17 UTC = 03:17 Manila) runs the whole suite in one shuffled process with
the run number as seed, via `release-checks.yml` `full_shuffle`. Next: merge on green, then step 4.

## Faster merge-to-live, step 2 of 4: six-way sharded suite — candidate 10.99, December 8, 2026

Owner authorized merging each step once its PR checks pass. Step 1 (10.98) merged as 877b9b6 (PR #698;
its PR CI took ~80 min as before). Step 2 on `claude/nifty-heisenberg-p1ju7y`: `--shard i/6` in
`tests/conftest.py` with `scripts/test_shards.py` greedily balancing files by `tests/shard_weights.json`
(from the Dec 7 CI JUnit, 84 min of test time); each order runs as six jobs. Collect-only check: the six
shards are disjoint and their union equals the full 11,518-test collection. Next: merge on green, then
step 3 (shuffled order nightly) and step 4 (session schema template; local shard run 54% faster per test).

## Faster merge-to-live, step 1 of 4: deploy reuses passing PR checks — candidate 10.98, December 8, 2026

Owner asked to cut merge/deploy time without reducing testing, in four steps, one by one, without disturbing
the merge in progress (PR #697, 10.97). Baseline (GitHub Actions, successful runs, median): PR checks 80 min and
deploy 77 min in the week of December 7 (the suite took 6-10 min in mid-October; ~11,500 tests now run serially).
Plan: 1) deploy reuses the PR's passing suite for identical code; 2) run the suite in parallel;
3) move the shuffled-order run to a nightly schedule; 4) merge queue and per-test setup profiling.
Step 1 on `claude/nifty-heisenberg-p1ju7y`: `scripts/ci_evidence.py` plus a `run_suite` input in
`release-checks.yml` (see RELEASE_GATES.md). A dry run against the last 8 main merges found reusable
evidence for all 8. Verification: `tests/test_ci_evidence.py`, deploy diagnostics and release-check tests
(55 passed); metadata OK for 10.98. Next: merge after #697 on owner instruction, then measure the deploy run.

## Empty Appendix B explanation broke Appendix A and B: relay fix, candidate 10.95 — December 7, 2026

- TF-2612-0016 (reimbursement) failed with the relay's own reason "Exception: Cannot insert an empty text element."
  (template `claim_rei`), read through the 10.93 admin status view.
- Cause: `applyBlocks_` in `apps_script/travel_docs.gs` wrote an empty line when a block was empty. The Appendix B
  `explanation` block is empty when the itinerary was strictly followed. The earlier `diagnoseClaimForms` check sent no
  blocks, so it passed.
- Fix: an empty block now only removes its placeholder, and blank lines are skipped. Checked with a fake document in Node
  and with `tests/test_travel_relay.py` and `tests/test_travel_scripts.py`.
- The owner pasted the change into the "Office Connect Travel Documents" Apps Script project and deployed it as Version
  25 on December 7, 2026. The app release (10.95, renumbered after the 10.94 UNA logo release) only records the source
  and version; the owner said "release".
- Next action: TF-2612-0016's filer clicks "Try this form again"; an administrator can confirm on its status link.

## UNA logo on advisories: candidate 10.94 — December 7, 2026

Owner asked for the UNA para sa Kalusugan logo on the advisory, following slide 28 ("Logo System")
of the UNA Visual Identity deck: DOH seal, then Bagong Pilipinas, then UNA, with UNA no more
prominent than the Department's identity. The deck's "UNA Logos" asset folder was not reachable
from this account, so `assets/advisory/una_para_sa_kalusugan.png` was cropped from the owner's
phone screenshot of the logo, with the white background made transparent. `advisory.py` places it
after Bagong Pilipinas (95 units tall, smaller than the seal) and moves the office name to three
lines after the divider. Built on `claude/great-bell-nk6vex`. Verification: `tests/test_advisory.py`
(37 passed), `test_advisory_new`, `test_advisory_slides`, `test_advisory_send` and
`test_advisory_workflow` passed; release metadata check OK for 10.94; sample poster rendered and
checked by eye. Limit: the screenshot is lower resolution than the official artwork; swap in the
official PNG under the same file name when available. Next: owner reviews the sample, then
release 10.94 on owner instruction.

## Travel failure reason for Administrators: released 10.93 — December 7, 2026

10.92 showed the relay's reason only to `manage_users` (Super Administrator) and Admin Unit
members; the filer of TF-2612-0016 is an Administrator (`system_admin`), so their status had no
`detail`. 10.93 shows it to both admin roles (`auth.ADMIN_ROLES`) and the Admin Unit, and lets
both admin roles open any filing's `/travel/f/{ref}/status` (owner request; document links are
blanked unless they could already view the filing). The forms
page also asked for `travel_prepare.js?v=10.61`, so browsers could keep the old script; it now
uses the release version. Relay check: an editor-run `diagnoseClaimForms` made `claim_liq` and
`claim_rei` successfully, so the relay and templates work; the failure is specific to this
filing or was a passing Google error. `travel_templates.gs` now carries the Travel Reimbursement
Template folder id. Verification: new test fails on the 10.92 rule and passes now; travel suites
and release metadata re-run. Next: release 10.93 on owner instruction, then read the stored
reason on TF-2612-0016 (no retry needed).

## Travel form failures show the relay's reason: released 10.92 — December 7, 2026

Released on owner instruction: PR #690 merged as 7b19dae; deploy run 47781650788 succeeded and the
live sign-in page shows 10.92. Travel relay project "Office Connect Travel Documents": active
deployment Version 24 (Dec 4, 2026, 12:03 PM), after the last relay code change; its
`checkTravelTemplates` reports every template complete except `rer: MISSING ride_mode` (run
`rebuildRerTemplate()` to fix; done Dec 7 after setting `TM_SOURCE_FOLDER_ID`, now "rer: all placeholders present"). The relay catches its own errors, so its Executions show
"Completed" even when a form fails. Next: owner retries TF-2612-0016's Appendix A and B form
and reads the "For administrators" reason.

Before release, live state was 10.90. A filer's Appendix A and B form (TF-2612-0016) failed with the generic "form
service refused this request" while the RER and Post Travel Report were made; the relay's actual
error was discarded. Built on `claude/upbeat-allen-u3dcs0`: new column `travel_item.gen_detail`
keeps the relay's own error (cleaned, at most 300 characters, never form contents) with the
template key; a later success clears it. `/travel/f/{ref}/status` returns it only to
administrators (`manage_users`) and Admin Unit members, and the forms list shows it under the
failed form. Filers still see only the plain sentence. Verification: 2 new tests in
`tests/test_travel_generate.py`; all non-browser travel suites (541 passed), the travel guidance
browser tests, `node --check` and the release metadata check passed. Same day: the missing
whereabouts emails were an office internet/email outage (sent by the app at 07:01, confirmed);
Gmail importer errors on Dec 4 came from mid-edit Apps Script files and Google server errors.
Next: owner checks the travel relay's Apps Script Executions for the failed run, then release
10.92 on owner instruction.

## Office Floor Christmas Parol Hunt — December 6, 2026

Review branch `feature/office-christmas-parol-hunt` adds 12 individually saved parols, three in each walkable office area. Completing the set unlocks the Christmas companion outfit and personal office decorations as a single skin. The phone-width, two-player browser check covered all 12 pickups, full-screen interaction, resuming after seven, equipping and removing the skin, and coworker visibility. Next step is review of the 10.87 candidate.

## Themed office floor and WFH café — December 6, 2026

Review branch `feature/themed-floor-activities` adds reported-setting placement,
seasonal map decorations and shared furniture activities. The office floor tests
include a two-session café check for seat occupancy, theme changes and the
movement restriction. The next step is review on the Office page.

## Intake attachment text for AI 10.85 — December 6, 2026

Live state: 10.84 (daily digest) merged to main as e4220b5 on Dec 6 (PR #683); Hugging Face
deploy run 47617989208 started. While it ran, the owner asked for the next optional item:
attachment text for AI. Built on `claude/sleepy-newton-rqeejp`: new opt-in AI feature
`intake_attach` (off by default, Gemini only, metadata-only log, daily cap 20). After a reviewer
reads an email attachment by OCR, the email's first 4,000 characters plus the OCR text get the
full reading (summary, type, action, unit, requests, each quoted word for word). The OCR text is
never stored; the reading is kept on the email and reused for the same file content unless read
again; an AI failure keeps the OCR result. Verification: new
`tests/test_documents_intake_attach_ai.py` (2 tests, Gemini faked) plus AI core and intake suites
run locally. [10.84](https://github.com/jongsky25/css-is/actions/runs/47617989208)
and [10.85](https://github.com/jongsky25/css-is/actions/runs/47624359056)
deployed successfully. PR #685 merged at `64ad9312`. The owner controls
`intake_attach` under Admin → AI. The status update in #687 records the
release only. It does not establish that the option was switched on.

## Intake daily digest: candidate 10.84 — December 6, 2026

Live state: v10.83 (intake stages 5 and 6), confirmed Dec 6. Owner asked for the daily digest
(plan stage 3, item 11). Built on `claude/sleepy-newton-rqeejp` (PR #683, which also carries the
10.83 status update): bell line for records officers with Inbox emails due soon and for action
and how many arrived in the last day (shown by default, hidden per person); opt-in daily email
from the existing reminder sweep with counts and a sign-in link only, at most once a day, only
when something is due soon or new; new email switch `job_intake_digest` at /admin/email.
Choices at `/documents/intake/digest`. New tables `document_intake_digest_pref`,
`document_intake_digest`. No Telegram delivery (the Telegram brief is on demand only).
Verification: new `tests/test_documents_intake_digest.py` (5 tests, sending faked); email
admin, coverage, notifications, bell, intake, work and deploy suites run locally. Offline check
(counts only, copy deleted): 1 records officer; 10 waiting, none due soon or for action, 1 new.
Next: release 10.84 on owner instruction. Remaining optional plan item: attachment text for AI.

## Intake sorting stage 6: released 10.83 — December 6, 2026

Live state: v10.81. 10.82 (stage 5) merged Dec 6 on owner instruction (PR #680, merge 32e634b),
but deploy run 47592006335 skipped the deploy: its dependency audit failed on 30 new advisories
against filelock 4.2.4 (release tooling and deploy client). This candidate pins filelock 4.3.0,
so releasing 10.83 deploys stages 5 and 6 together. Owner asked to do the next stage.
Stage 6 of [DOCUMENT_INTAKE_AGENT_PLAN.md](DOCUMENT_INTAKE_AGENT_PLAN.md) built on
`claude/sleepy-newton-rqeejp`: monthly learning report at `/documents/intake/learning` (records or
workflow administrators): noise rules and returns, label/AI/routing suggestions kept or changed,
most corrected labels and keywords, arrival-to-registration hours, day-end open emails.
Additive column `document_intake_email.routing_json` and table `document_intake_daily`. No new
secret, setting or external call.
Offline check on a read-only copy (counts only, copy deleted): 55 emails sorted out in December,
none returned; no email-registered documents yet (queue cleared in bulk; 11 waiting).
Verification: new `tests/test_documents_intake_learning.py` (5 tests); intake, routing, email,
AI and deploy suites run locally. CI is the reference for browser tests.
Released Dec 6 on owner instruction ("queue on merge when ready"): PR #682, merge 6870dcd, deploy
run 47605222614 succeeded; v10.83 confirmed on /login. Stages 5 and 6 are live. Owner ticked
`intake_label` and `intake_read` at Admin → AI (mode "assistant", which includes router).
Next: owner chooses the FOI focal person if not yet done. Remaining plan items are optional:
daily digest (stage 3, item 11) and attachment text for AI; they start only on owner request.

## Intake sorting stage 5: merged 10.82 — December 5, 2026

Live state: 10.79 (stage 4) released Dec 5 on owner instruction; main since took 10.80 and 10.81
(other sessions), so this is 10.82. Owner chose Gemini for harder AI work, then to reuse the existing Gemini key (Dec 5).
Stage 5 of [DOCUMENT_INTAKE_AGENT_PLAN.md](DOCUMENT_INTAKE_AGENT_PLAN.md) built on
`claude/sleepy-newton-rqeejp`: AI reading of emails the rules could not label (summary, type,
action, unit; requests in the full reading), each value quoting the email. Additive column
`document_intake_email.ai_json`. New AI features `intake_label` (quick reading) and
`intake_read` (full reading, Gemini only, no Groq), both off by default and both on the existing
`CSS_GEMINI_API_KEY`; no new secret.
Owner setup after release: at Admin → AI set the mode to at least "router" and tick
`intake_label` and `intake_read`. No Apps Script change.
Verification: new `tests/test_documents_intake_ai.py` (6 tests); AI core, admin AI, intake,
routing, email, sync and deploy suites pass locally. Browser tests need the Playwright browser,
missing here and failing the same on main; CI is the reference.
Merged Dec 6 on owner instruction: PR #680, merge 32e634b. Not deployed: run 47592006335 skipped
the deploy after the filelock audit failure; it goes live with 10.83.

## Logbook scanners list: candidate 10.80 — December 5, 2026

Owner asked (Dec 5) to replace the monthly logbook assignment with one control that assigns one or more
people. Built on `claude/bold-tesla-jv64of`: "Who scans the logbook" tick list on `/logbook`; per-month
Assign removed. No schema change (app setting `logbook.scanners`). See CHANGELOG 10.80 and
[LOGBOOK_PLAN.md](LOGBOOK_PLAN.md). Tests: `tests/test_logbook.py` (8 pass); CI green on 10.79 numbering.
Main took 10.79 (intake stage 4, PR #678); this candidate became **10.80** after merging main.
Next: owner reviews; release only on owner instruction. After release, open `/logbook` and press Save
once on the list (it starts with this month's existing assignee).

## Intake sorting stage 4: released in 10.79 — December 5, 2026

Live state: 10.78 (stage 3) released Dec 5 on owner instruction. Owner action pending: "Sort the
queue now" once so waiting mail gets labels and lanes.
Stage 4 of [DOCUMENT_INTAKE_AGENT_PLAN.md](DOCUMENT_INTAKE_AGENT_PLAN.md) built on
`claude/sleepy-newton-rqeejp`: routing suggestions (topic keywords, FOI focal person first) on
Inbox rows, review page and the Director's instruction form; Routing keywords page
(`/documents/intake/routing`) with add/remove/move, try a subject, match and change counts, undo.
Additive table `document_routing_keyword`; the draft keyword list loads once on first use.
After release a workflow administrator chooses the FOI focal person on that page (not named in
tracked files). No Apps Script change.
Verification: new `tests/test_documents_routing.py` (6 tests) plus intake, email, Gmail settings,
navigation, routes, guidance and deploy suites pass locally in shuffled order; CI is the reference.
Released Dec 5 (PR #678, merge `ea97fb1`, deploy run 47513319740; `/login` shows v10.79).

## Intake sorting stage 3: released in 10.78 — December 5, 2026

Live state: 10.76 (stage 2) released Dec 5 on owner instruction (PR #671, merge `fe691ac`,
deploy run 47473767466 succeeded; `/login` shows v10.76). Live queue labels are not yet computed
for mail already waiting: use "Sort the queue now" once.
Stage 3 of [DOCUMENT_INTAKE_AGENT_PLAN.md](DOCUMENT_INTAKE_AGENT_PLAN.md) built on
`claude/sleepy-newton-rqeejp`: Inbox lanes (Due soon, For action, Invitations, For information,
Other), suggested labels and evidence on each row, one-tap "Confirm and register", and bulk
confirm of up to 10 For information items. No schema change; no Apps Script change.
Verification: new `tests/test_documents_intake_lanes.py` plus intake, email, Gmail settings,
navigation, next-review and deploy tests pass locally; CI is the reference.
Main took 10.77 (office routines, PR #674); this candidate became **10.78** after merging main.
Released Dec 5 (PR #675, merge `a4d7f6c`, deploy run 47494438212; `/login` shows v10.78).
The daily digest (stage 3 item 11) is optional and not built.

## Intake sorting stage 2: released in 10.76 — December 4, 2026

Live state before this candidate: 10.72 and 10.73 released Dec 4 (owner instruction); Gmail
scripts updated in Apps Script (preview shows `thread_id`, importer resumed); bulk clear and
"Sort the queue now" used on the live queue (54 noise, 168 grouped, 406 test-reset). Records and
workflow administrator grants added in the app (grant page: Documents → Settings → Document role grants).
Stage 2 of [DOCUMENT_INTAKE_AGENT_PLAN.md](DOCUMENT_INTAKE_AGENT_PLAN.md) built on
`claude/sleepy-newton-rqeejp`: rule-based labels (type, action, references, deadline, event date,
priority) with evidence, prefilling empty review fields; request finder reads email bodies.
Additive schema: `document_intake_email.labels_json`. No Apps Script change.
Main took 10.74 (office scenes, PR #669); this candidate became **10.75** after merging main; main then took 10.75 (office visuals, PR #673), so it became **10.76**.
Released Dec 5 (see above).

## Office scenes 10.74 — December 4, 2026

Owner asked (Dec 4) for one office where companions walk instead of a desk per person, with places: office
(conference room, pantry, desks), a field view and an on-leave view. Owner decisions: people working from
home appear on a video-call screen in the office; day off goes to the leave scene; offline companions do not
walk and stay where they are; people can walk their own companion to another spot (included now). Candidate
**10.74** on `claude/fervent-cannon-o9i9ex`: see CHANGELOG 10.74. Walking runs in each browser; the server only
broadcasts a person's chosen spot (memory only, `POST /office/move`). No schema change. Tests:
`tests/test_office_floor.py`, `tests/test_office_floor_browser.py` (two phone-sized browsers: tabs, bubble,
poke, wave, walking yourself to the pantry).

[PR #669](https://github.com/jongsky25/css-is/pull/669) merged at `c93bcd0d`.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/47333636003)
verified the backup and version 10.74. The owner confirmed in #672 that
approved wellness breaks stay visible to everyone as “On a break” in the pantry.

## Intake sorting stage 1: candidate 10.73 — December 4, 2026

Owner said "execute" (release 10.72, then build stage 1). Stage 1 of
[DOCUMENT_INTAKE_AGENT_PLAN.md](DOCUMENT_INTAKE_AGENT_PLAN.md) built on `claude/sleepy-newton-rqeejp`,
committed after the 10.72 PR: noise dismissed on arrival, replies grouped with the first email
(Gmail thread ID, else subject), repeated attachments flagged, sorting switch and "Sort the queue now".
Additive schema: `document_intake_email.thread_key`, `thread_head_id`. Gmail script change documented in
[GMAIL_DOCUMENT_INTAKE.md](GMAIL_DOCUMENT_INTAKE.md) (paste only after 10.73 is live).
10.72 merged to main on owner instruction (PR #667, merge d2a33bc). 10.73 is PR #670 (draft).
Full local suite: the deploy runtime list lacked the new module (fixed); OCR, scanned-reader and
browser/mobile failures also occur on 10.72 here (no Tesseract, browser mismatch) and pass in CI.
Next: release 10.73 on owner instruction; then the owner pastes the two Gmail scripts.

## Intake queue bulk clear: candidate 10.72 — December 4, 2026

Read-only look at the live intake queue (backup snapshot copied to temporary storage, not run,
deleted): 551 items, all still waiting, none registered; about 80 are noise and half are replies
in the same conversations. Findings: [DOCUMENT_INTAKE_REVIEW_2026_12_04.md](DOCUMENT_INTAKE_REVIEW_2026_12_04.md).
Owner chose bulk dismiss (not purge). Candidate **10.72** on `claude/sleepy-newton-rqeejp` (PR #667):
Intake settings → "Clear the queue" dismisses every open, unfiled item (optionally only those found
before a date) with a reason, and "Return them to Waiting" restores the last batch. No schema change.
Agent master plan for owner review: [DOCUMENT_INTAKE_AGENT_PLAN.md](DOCUMENT_INTAKE_AGENT_PLAN.md).
Owner answered plan decisions 1, 2, 3 and 5 (recorded in the plan); routing (4) list accepted with corrections (FOI focal person first; DPO/JOAS to AU); owner wants an admin page to manage keywords (planned with stage 4).
Main took 10.71 (office floor, PR #668); this candidate became **10.72** after merging main.
Owner said "execute" (Dec 4): release 10.72 once CI passes, then build stage 1.

## Office floor (virtual office): 10.71 live — December 4, 2026

Owner asked for a 2D office where people can poke and talk. Owner decisions (Dec 4): online status always
shown, with no way to turn it off; free text plus preset reactions; chat not recorded. Candidate **10.71** on
`claude/fervent-cannon-o9i9ex`: `/office` (Office menu) shows every active account's companion at a desk with
an online dot; tap to poke; say a line (140 characters) or a preset. Presence, pokes and bubbles live in
process memory only (no table, audit entry or log line; a restart forgets them; needs the single worker).
Desks grouped into team pods (directory section) on an office floor with a pantry; chat panel beside the room
on desktop, pinned to the bottom on phones. Outside scenes from today's basic status (scope respected): field site,
beach (leave), homes (WFH), park (off). Tap card (poke, wave, high-five); conference room lit for the current
booking; approved breaks in the pantry as "On a break"; shared birthdays get a hat; own team first; day/night.
No schema change. Tests: `tests/test_office_floor.py`, `tests/test_office_floor_browser.py` (two browsers).
Released Dec 4 on owner instruction: PR #668 merged as 11dedda; deploy run 47286468726 passed checks,
secured a fresh verified live backup, and the live /login check showed v10.71. Open for the owner: approved
wellness breaks show to everyone as "On a break" (before, only chiefs saw breaks). Superseded by 10.74 scenes.

## Monthly scanned logbook: candidate 10.70 — December 4, 2026

Released Dec 3: 10.67 (PR #664) and 10.68 + 10.69 (PR #665, merge ad51bc8) are live; #214, #215, #216,
#218 and #220 marked Done. Advisory emails switched on by the owner (test sent Dec 2). 2027 holidays added
live from Proclamation No. 1427 (18 days; EDSA Feb 25 is a working day; Eid days to be added when
proclaimed). Owner answers on #230 (Dec 4): any Admin Unit member can be assigned; one Google Drive folder
per month in the existing Workspace; a page listing all months. Candidate **10.70**: `/logbook`
([LOGBOOK_PLAN.md](LOGBOOK_PLAN.md)). Additive schema: `logbook_month`.
Owner action after release: paste relay script version 5 (`apps_script/travel_docs.gs`), deploy a new
version, press Test the relay, then assign December on `/logbook`.
Next: release on owner instruction; mark #230 Done once the first folder is made.
Still open for the owner: change the ray@gmail.com password.

## Claims received, Onsite label, bureau week, logbook plan: candidate 10.69 — December 3, 2026

Owner answers (Dec 3): #214 both traveller and Admin Unit; #215 label "In the office/Onsite" and all staff
see the week; #230 plan first. Candidate **10.69**: Admin Unit "Claims to receive" page; "In the office/Onsite";
"Whole bureau" week view (basic status outside own team). Plan: [LOGBOOK_PLAN.md](LOGBOOK_PLAN.md).
Additive schema: travel_filing.received_at, received_by.
Next: push after PR #665 (10.68) merges; release on owner instruction; owner answers the logbook plan's
three questions; mark #214 and #215 Done after release.

## Monitor name list: candidate 10.68 — December 3, 2026

PR #664 (10.66 + 10.67) merged at a73e8f6 on owner instruction; deployment check pending. #212 and #222
closed with replies. Owner said "go": candidate **10.68** adds a compact Monitor name list (#216).
Next: release on owner instruction; then mark #216 Done. Remaining open: #214 (who marks a claim filed?),
#215 (Onsite rename + weekly location view), #230 (scanned logbook; needs a plan), plus #218/#220 once
10.67 is live.

## Per-participant responses in Excel: candidate 10.67 — December 3, 2026

Owner said "okay do it" for #218. Candidate **10.67**: the Monitor's Excel download gains a Responses sheet,
one row per participant with every survey answer and comment (organisers of the activity only; audited).
#221 marked Done (relay version 3+ confirmed live). No schema change.
Next: push after PR #664 (10.66) merges; release on owner instruction; then mark #218 Done.

## Director's name on the claim form: candidate 10.66 — December 3, 2026

Owner asked to do the next item while 10.65 waited. #220's flagged element is the Appendix A/B claim form.
Candidate **10.66**: travel relay script version 4 aligns the Director's name and title at the 3-inch mark on
the claim form and bolds the name (bold only if the name sits in a table). No schema change.
Next: release on owner instruction; then the owner pastes `apps_script/travel_docs.gs` (version 4; it also
carries version 3's reviewer sharing for #221), deploys a new version and presses Test the relay; then
mark #220 (and #221) Done.

## Wellness apply page clarity: candidate 10.65 — December 3, 2026

10.64 is live (deployment run 47035095616; live /login v10.64, 05:59 UTC); #232 marked Done.
#233 investigated read-only: the reporter had a 2-hour break pending approval that day, so the apply page
showed 0 hours left without saying why, and the dashboard showed 2 left. Owner said "go".
Candidate **10.65** on `claude/wizardly-einstein-er26o6`: apply page lists the week's requests and their
status; dashboard "Left" counts pending. No schema change.
Next: CI on the PR; release only on owner instruction; afterwards reply to #233 and mark it Done.

## Edit advisory details and make the slide again: candidate 10.64 — December 3, 2026

Owner said "okay do that" for #232. Candidate **10.64** on `claude/wizardly-einstein-er26o6`: an
"Edit details or make the slide again" page for draft advisories (same number; earlier Slides files
listed and kept in Drive). No schema change, no Apps Script change.
Next: CI on the PR; release only on owner instruction; afterwards mark #232 Done.

## Monitor and report fixes: candidate 10.63 — December 2, 2026

10.61 and 10.62 are live (10.62 verified 08:42 UTC; owner alerted to switch advisory emails on at
/admin/email). Fixed-and-live feedback marked Done (#213, #223, #226, #227, #228, #231).
Candidate **10.63** on `claude/wizardly-einstein-er26o6`: unowned bureau activities stay on their
creator's Monitor and the Create form defaults to the creator's section (#224/#225); refused management
actions say why (#210/#211, not reproducible now); inline Save view and Copy link (#217). No schema change.
Owner said "merge when ready": PR #661 merged at 418ef9c; **10.63 is live** (deployment run 46961353116,
live /login v10.63, 21:49 UTC). #210, #211, #217, #224, #225 marked Done with replies (#210/#211 asked to retry).
Open feedback: #212, #214, #215, #216, #218, #220, #221, #222, #230, and new #232 (advisory 4: "make it again"
and a way back to the page where its content is typed). Next: owner chooses which to take on.

## Advisory email switch: candidate 10.62 — December 2, 2026

10.60 and 10.61 are live (10.60 verified 04:58 UTC; owner alerted to paste advisory script version 2).
Read-only check found live "Document sending: Disabled" with no in-app control to enable it, so
advisory step emails and issued copies could not go out. Owner chose a separate advisory switch.
Candidate **10.62** on `claude/wizardly-einstein-er26o6`: Super-Administrator-only "Advisory emails"
switch on /admin/email, enabled after a test email to themselves; step emails sent every scheduler
tick. Other Documents email stays off. No schema change.
Verification: 857 passed, 1 browser test skipped; release metadata OK.
Next: CI on the PR; release only on owner instruction; then the owner presses "Send me a test" and
"Turn advisory emails on" on /admin/email.

## Quick fixes #223, #228, #213: candidate 10.61 — December 2, 2026

Owner asked for the quick fixes, an alert when the advisory script and email switch need attention
(a check-in sends a push notification once 10.60 is live), and closing the filing notes on the
feedback board (#229 and #219 marked Done with a reply on Dec 2).
Candidate **10.61** on `claude/wizardly-einstein-er26o6`: leave a day out of the Post Travel Report
(#223); "No claim needed" on the Travel waiting list (#228); "Standard details" registration preset
plus a per-activity contact-number requirement (#213). No schema change.
Verification: travel, registration and route-guard tests pass (630+226 passed; the 23 skipped are
browser tests that need Chromium); release metadata OK.
Next: CI on the PR; release only on owner instruction.

## Advisory fill-in, named reviewers, step emails: candidate 10.60 — December 2, 2026

Spot Feedback #226/#227 investigated read-only: advisory 4's details were saved, but Designs 2–4 in
the Slides master have only `{{number}}`, so its text went nowhere. Owner decisions (Dec 2): keep all
designs and strengthen the fill-in; name whose Chief and Director reviewed; they can comment from
creation and approve after sending (recommendation); everyone involved is emailed at each step
(recommendation). Plan: [ADVISORY_REVIEW_NOTICES_PLAN.md](ADVISORY_REVIEW_NOTICES_PLAN.md).
Candidate **10.60** on `claude/wizardly-einstein-er26o6`: relay script version 2 (text box on blank
designs; `advisory_fill`), "Fill in my text" button, labelled designs, named Chief/Director and
decisions, comment access from creation, step emails. No schema change.
Verification: 627 passed, 1 browser test skipped (Chromium missing here); script syntax checked with
node; release metadata OK.
Next: CI on the PR; release only on owner instruction. After release the owner pastes script
version 2 and deploys a new version (setup guide), then advisory 4's preparer presses "Fill in my
text". Check the Documents sending switch is on, or no emails go out.

## Everyone can view advisories: 10.59 live — December 1, 2026

Owner pulled open Spot Feedback (21 open, all New) and added a verbal comment as #231: draft
advisories should be viewable to everyone. Owner then said "show everyone the draft and final
advisories. plan first then execute". Plan: [ADVISORY_VIEW_ALL_PLAN.md](ADVISORY_VIEW_ALL_PLAN.md).
Candidate **10.59** on `claude/wizardly-einstein-er26o6`: every signed-in account can read every
advisory (register, page, saved copies, history, issued files); all actions keep their old checks;
review discussion and delivery details stay with people who have Documents access. Owner
answers (Dec 1): agreed to replace the Nov 25 Super-Administrator-only rule; said yes to sharing
the Slides file with all staff, so every active office-domain account is a viewer of each file
(no Apps Script change; older advisories pick this up at their next step). No schema change.
Verification: advisory suites 123 passed, 1 browser test skipped (Chromium build missing in this
container); calendar link, two Directors, documents routes and release checks 89 passed; release metadata OK.
Owner said "merge when ready": PR #656 merged at 06526be after all required checks passed.
**10.59 is live**: deployment run 46625234846 succeeded (all checks, deploy step) and the live
/login shows v10.59 (11:32 UTC).
Next: preparers of older Slides advisories (e.g. advisory 4) press "Share with everyone" or wait
for the next step. Open Spot Feedback #226/#227 (advisory 4 sharing and empty content) and
#231 (this request; mark Done on the board) remain for the owner to choose.

## Travel reviewer file access 10.56 — November 25, 2026

[PR #651](https://github.com/jongsky25/css-is/pull/651) merged at `539e4749`.
The release record in #653 confirms 10.56. The `share_filing` action in
version 3 of the travel relay shares the folder with the assigned reviewer
on request and again when the reviewer opens the page. The relay answered
the owner's test. Its deployed script version was unconfirmed at handoff.
Check the version indicator in Travel filing settings before changing it.

## Administrator powers: candidate 10.54 — November 25, 2026

Owner asked to give the Administrator more administration but limit its power to delete in
Users & roles and Directory. Plan and owner answers: [ADMINISTRATOR_POWERS_PLAN.md](ADMINISTRATOR_POWERS_PLAN.md)
(no settings/Ops; may deactivate accounts below Administrator; no merging). Built as candidate
10.54 on `claude/eloquent-sagan-theglm` (PR #648); no schema change. Verification is recorded in the PR.
Owner said "merge when ready" (Nov 25): merge once CI on the merged head is green; the merge deploys 10.54.

Owner answered all questions (section members edit; Slides comments too; real activity
created with the advisory; no public page for general advisories; email plus a Share button;
Telegram later; friendly-interface requirements recorded in the plan).
Owner said "start": increment 1 (relay companion `apps_script/advisory_slides.gs`, client
`advisory_slides.py`, setup guide [ADVISORY_SLIDES_SETUP.md](ADVISORY_SLIDES_SETUP.md)); then
increment 2 (New advisory flow: existing activity / new activity / general; details with design
thumbnails; advisory page with progress bar); then increment 3 (Send to Division Chief takes a
Slides copy as the reviewed revision; Slides access follows the stage; issue refused if the file
changed after approval); then increment 4 (issue from the approved copy; Share to group chats
button; no public page for general advisories). All built as candidate 10.52 on this branch (PR #645); additive schema.
Not merged or released. Verification is recorded in the PR.
Next: owner sets up the relay template (setup guide) and tries it live; increment 5 (remove the
old poster editor and renderer; clear trial advisories with a backup) on owner instruction. Merge/release only on owner instruction.

## Advisory listed with the activity's documents: candidate 10.55 — November 25, 2026

Spot feedback (owner relayed, Nov 25): "Create the activity to prepare an advisory" under Related
actions opened the create-survey page with no mention of the advisory. Owner approved the fix.
Candidate **10.55** (10.54 went to PR #648) on branch `claude/inspiring-brahmagupta-98vx03`: the Advisory card now sits in
"Documents for this activity" (Related actions only when an item has no documents block); its
button carries `then=advisory`, the create page says the advisory comes next, and the result page
offers "Continue to the advisory". PR #649. Verification: 292 related tests passed locally;
release metadata OK. Owner instruction (Nov 25): "merge when ready", i.e. merge once all required
checks pass, then verify the guarded deployment.
Next: confirm the 10.55 deployment and live /login version.

## Advisories in Google Slides 10.52 and 10.53 — November 25, 2026

[10.52](https://github.com/jongsky25/css-is/actions/runs/45434917201)
shipped creation, review, issue and sharing from Google Slides in #645
(`f4f3104`). [10.53](https://github.com/jongsky25/css-is/actions/runs/45535067314)
shipped clearer wording, Super Administrator visibility and backed-up trial
cleanup in #647 (`f0175b4`). Approval stays with the Chief and Director.

The owner recorded relay setup, a successful general advisory and removal
of two trial advisories in #650. That report covers creation only. See the
[plan](ADVISORY_SLIDES_PLAN.md) and [setup guide](ADVISORY_SLIDES_SETUP.md)
for the separate review, approval and sharing steps.

## User levels 10.51 — November 24, 2026

[PR #644](https://github.com/jongsky25/css-is/pull/644) merged at `092076f6`.
The [deployment](https://github.com/jongsky25/css-is/actions/runs/45394898810)
confirmed 10.51. Super Administrator retained full access. Administrator
covers section management and survey data corrections. Section and Division
Managers have unit and division scope respectively. Staff replaced Viewer
and Encoder, with a separate survey encoding permission.

The first-start role migration depends on an active owner administrator.
Verify the resulting assignments in Users & roles before making any changes.
The earlier password rotation reminder and findings 3 and 5–8 in the
[assessment](USER_LEVELS_ASSESSMENT.md) have no completion evidence in #646.

## Type 1 "Who served you?" turned on; 10.47 and 10.48 merged — November 24, 2026

Owner asked to let walk-in (Type 1) respondents say who served them. The storage,
validation, reports and admin edit already existed; only the switch (`ask_served_by` in
`survey_spec`) was off. Candidate 10.49 on `claude/eloquent-franklin-io5ptd` turns it on
for the public QR form and the paper-entry form, with tests in
`tests/test_walkin_served_by.py`. On owner instruction, PR #641 (10.47, deployed and
verified 04:09 UTC) and PR #640 (10.48, travel DM1-DM6) were merged first so the version
bump would not conflict. Next: CI on the 10.49 PR; release only on owner instruction.

## Travel claims vs DM 2026-0521 scoped — November 24, 2026

Owner asked to scope travel-claim improvements against DOH DM 2026-0521 (pre-audit
directives on per diem, TNVS, airfare, baggage, cash advances):
[TRAVEL_DM_2026_0521_SCOPE.md](TRAVEL_DM_2026_0521_SCOPE.md). Owner answered all seven
decisions (recorded there). DM1 (deadline rule, CA hand-in date and reminder, ready
attestation, checklist notes), DM2 (urgent cash advance inside the week, with a
justification upload), DM3 (meals/lodging default "provided", generated
Certificate of Non-Provision) and DM4 (AI-read receipt/ticket/fare-screenshot details
raising four new Admin Unit flag kinds; travel_flag table rebuild on boot) and DM5 (baggage
per flight; return-only baggage needs a justification and an Admin Unit check) and DM6
(read-only Admin Unit page /travel/preaudit) are built as candidate 10.48 in draft PR #640 (main went to 10.47 with PR #641; merged in); not merged,
not released. After release a person must run `makeNonProvisionTemplate()` in the travel
Apps Script project (docs/TRAVEL_DOCS_RELAY_SETUP.md) and the owner should approve the
certificate wording. Next: CI on PR #640; release on owner instruction; all six increments are built.
The restructure next steps below are unchanged.

## Emails for new staff; Division 3 decided — November 24, 2026

10.46 merged (PR #639). Owner decided Division 3 keeps the order's name, LHSIID (already
what the plan and mapping use). Owner supplied DOH emails for the staff the switch will
create; 26 were matched to DPO names (owner confirmed the probable ones and Ma. Carmela
Santiago) and added to the private mapping. Rule (owner): emails only for new records or
records not yet in use. Six addresses are not in the DPO; the owner confirmed they are not part of the office, so they are left out.
Candidate 10.47 adds the `email` support. Apply the restructure after 10.47 is live for
emails to be set; applying earlier creates the records without emails.
The 10.46 deploy (main 1076a9d) was blocked on November 24 by a date-dependent Telegram
test (1 of 11,228; it also fails on 10.45 code from that date). The test fix rides on 10.47,
which ships 10.46 with it. A dry run with emails on the newest snapshot exited 0 (26 set).

## Restructure ready to switch on; 10.45 live — November 23, 2026

Released and verified today (each guarded deployment: verified live snapshot, upload,
live /login version check): **10.43** two-Director routing (PR #636), **10.44** restructure
tooling (PR #637), **10.45** section colours, structure names and Admin -> Restructure
directory (PR #638, run 45209448613). 10.45's normal suite once hit the 75-minute job limit
at 98% with no failures and passed on its single re-run.

The switch is NOT applied yet. Owner steps: Admin -> Restructure directory -> upload the
private mapping (sent in chat; never committed) -> Preview (Nov 22 copy: ~19 units, 72
staff placed, 28 new records, 7 old units retired) -> confirm -> Apply (backup first).
Afterwards: accounts for the new leads (MSU lead, Division 5 Chief, Section 5/9/10 Heads),
acting OICs on new units, section colours, any REMAP routing rules.

Annex A received (docs/org/blhsd-annex-a-proposed-structure.jpg). Open: Division 3 name
(order "LHSIID" vs chart "HSIKCDD") — settle before applying; DPO number/effective date;
Division 3 mandate. Cleanup after applying: remove the private mapping and dry-run
workflow from the private backups repository (owner-approved storage, Nov 23).

Test time: ~10,660 tests; per-test setup 20-50 ms; identical code ran 48-65 min of test
time depending on the hosted runner. Job limit raised to 100 minutes (10.46). Faster
option for later: parallel test workers (needs a new locked test dependency).

## 10.43 live; Phase 2 merged; Phase 3 candidate 10.45 — November 23, 2026

10.43 verified deployed by run 45151910184 (fresh verified live snapshot, upload, live
/login v10.43). Owner: "merge 637 when ready": all required checks passed on `c23ab03`;
[PR #637](https://github.com/jongsky25/css-is/pull/637) merged at `0731da0` (10.44); its
guarded deployment must be verified.

Phase 3 (owner decisions: keep Equity branding; sections choose calendar colours first
come, first served; unit lead certifies travel for AU/MSU; templates use DPO unit names)
is candidate 10.45 on `claude/funny-bohr-qif52k`. Local: 1,479 calendar/travel/route/
two-Director/CSM tests passed; 23 Chromium-dependent tests skipped here.

Division 5 short name confirmed LHSSD (owner corrected an earlier "LHSDD"). A private staff mapping (70 named staff from the DPO,
one home unit each; never committed) was built and dry-run against a synthetic database:
every name matched exactly one record. It was sent to the owner as a file.

With owner permission, a manual "Restructure dry run" workflow was added to the private
backups repo (decrypts the newest snapshot on the runner only; writes nothing). Run on the
Nov 22 copy: 46 current records, 40 of 70 DPO staff matched, 30 DPO staff have no record
(5 leads), 6 records are not in the DPO. Name-level results went to the owner privately.
Fixed "Ma."/"Maria" matching; added opt-in `create_missing`.

Owner decisions recorded in the private mapping (create missing records; #355 is Chariza
dela Cruz -> S4; #286/#314 -> S2). Third dry run on the Nov 22 copy succeeded (exit 0):
44 moved, 28 created, old units retired with history, one old-unit acting OIC cleared.
10.44 verified live (run 45162375137). Built Admin -> Restructure directory (preview against
live data, apply after backup) on the Phase 3 PR; fixed the missing calendar_tones.py in the
deploy bundle (the import-closure test caught it).

Next: CI and merge of PR #638 on owner instruction; after 10.45 is live, the owner previews
and applies the mapping at /admin/restructure; then accounts for new leads, OICs, colours.

## Phase 1 merged; Phase 2 tooling candidate 10.44 — November 23, 2026

Owner instructed "merge pr 636 if ready". All required checks passed on `43423f8`;
[PR #636](https://github.com/jongsky25/css-is/pull/636) merged at `c20355f` (10.43).
Its automatic guarded deployment run 45151910184 started; verify backup and live 10.43.

Phase 2 (owner: "work on the next thing") is on `claude/funny-bohr-qif52k`, rebuilt from
that main, candidate 10.44: retired units, move/retire helpers, FK-wide deletion guard,
and `scripts/restructure_directory.py` with the [runbook](ORG_RESTRUCTURE_RUNBOOK.md).
Local: 5 new restructure tests and the related suites pass; the failures are 9 OCR tests
(no tesseract here, same on main) and 1 browser launch, all environmental. No live
directory change; the private mapping is git-ignored and must not be committed.

Next: CI and merge on owner instruction; then prepare the private mapping with the
office and dry-run it on a copy of the live database.

## Two-Director Phase 1 built — November 23, 2026

Owner said "do the next step once ready". Phase 1 (multi-office model) is built on
`claude/funny-bohr-qif52k` in [PR #636](https://github.com/jongsky25/css-is/pull/636),
candidate 10.43. Approvals, advisory/Documents Director review, signatures and team
views now follow the Director overseeing each unit; one-Director directories behave as
before. Details and remaining limits: [assessment §Phase 1](ORG_RESTRUCTURE_ASSESSMENT.md).
No schema, data, preview, merge or deployment. The live directory must not be
restructured until Phase 2 tooling (re-parent/retire units) exists.

Next: hosted CI on the PR; then Phase 2 (safe restructure tooling) when the owner asks.

## Office restructure reference and assessment — November 23, 2026

Owner supplied the interim BLHSD functional-structure DPO (copy dated November 20,
unnumbered, Annex A chart not included) and asked to save it as a reference and
assess where Office Connect must change. Main was `40d15e9` (10.42).

Saved a de-identified [structure reference](org/BLHSD_INTERIM_STRUCTURE_2026.md) with
[machine-readable units](org/blhsd_interim_structure_2026.json). The repository is
public, so staff names, named employment status and allowance authorizations are
not tracked; seat holders belong in the app directory. Wrote the
[impact assessment](ORG_RESTRUCTURE_ASSESSMENT.md): the code assumes one Director
and three levels, so entering Director III today breaks advisory review and
mis-routes approvals; MSU/AU and the second office have no place; units cannot be
moved or retired; several names are hardcoded.

Version 10.43 (documentation-only release metadata, required by the gate). No code, data, preview, merge or deployment. Checks: JSON parse, local links, diff check, release metadata.
Owner decisions recorded in the assessment: Director IV approves Director III's own
requests; final approval follows the Director overseeing the owning division;
Director III's views default to her units with an all-bureau option; old units kept
as retired history. AU lead and AU-owned and bureau-owned items go to Director IV; all AU staff
(including division admins/Director-office support) are approved by the AU lead.
All policy decisions are recorded. Next: Phase 1 (multi-office model) on a new review
branch; DPO number/effective date, Annex A and Division 5 acronym still to confirm
(placeholders acceptable until then). Then Phase 1 (multi-office
model) on a review branch. Do not change the live directory before Phases 1–2 ship.

## Final advisory slice ready for fresh gates — November 20, 2026

10.40 is verified deployed by run 44716416861 on `6a3ac9f`: complete required
checks, fresh verified live backup, code-only upload and live /login 10.40 check
all succeeded, followed by Telegram diagnostics. #634's refreshed full CI
44716480309 also passed; exact head `8cc8741` merged into main at
`1d46d158af26500cd8056de5e90e8b5b31918f6d`. Its automatic 10.41 deployment is pending.

Merged current main into `feat/advisory-issuance` without application code changes
and prepare #635 against main. Require new full CI on the pushed head and verified
10.41 guarded deployment before merging #635. Final version remains 10.42.
After that merge, alert the owner that all three merges are complete and state the
final deployment status honestly; continue until its backup/live-version checks
succeed. No real test notifications, production-data tests or external memo edits.

## Advisory review release preparation — November 20, 2026

All three original advisory candidates passed their complete hosted gates, including
normal/shuffled suites, WebKit, dependency audit, metadata and Required checks.
PR #633 (10.40) merged into main at `6a3ac9f168d7b2d8c2f2a4171aa832a24c6d5863`
after exact-head verification and active no-bypass ruleset checks. Its automatic
deployment must still be verified before merging this review slice.

Merged that current main into `feat/advisory-review-cycle` and prepare PR #634
against main. This changes ancestry/checkpoint only; the reviewed application code
is unchanged. Fresh full CI is required on the updated head. Do not merge #634
until both its new Required checks and the 10.40 guarded deployment succeed.
Then repeat the current-main update and release gates for #635. Completion alert
is due only after all three PRs merge; final deployment is reported separately.
No real test notifications, production-data tests, external memo edits or Sheet work.

## Advisory restart repair propagated — November 20, 2026

#633's first shuffled gate failed two restart-idempotency assertions (11,139 passed).
The advisory schema now installs before cache triggers capture dependency columns;
advisory tables are also tracked dependencies. Applied the same repair to this final
issuance candidate. Cache/restart/Telegram-change/issuance validation: **72 passed**, no
failures or skips. The draft and review candidates passed their 75/70 focused checks.

All agreed first-increment development remains saved across #633/#634/#635. No merge
or deployment has occurred. #633 reruns full CI on `8aeb354`; all later candidates
also require fresh full gates. Continue sequential guarded merges/deployment checks.
No real test notifications, production-data tests, external memo edits or Sheet work.
The memo wording is prepared in ADVISORY_MEMO_TEXT.md; no separate external edit.

## Advisory issuance and dashboard candidate 10.42 — November 20, 2026

The complete-development instruction remains active. Candidate 10.42 is prepared on
`feat/advisory-issuance`, stacked on [review PR #634](https://github.com/jongsky25/css-is/pull/634)
(`e332454`). [PR #633](https://github.com/jongsky25/css-is/pull/633) still awaits its
full normal/shuffled release gates; WebKit, dependency audit and metadata passed.
#634 has also passed those three hosted jobs; its full suites are running.
No merge or deployment has occurred in this cycle yet.

Built [controlled issuance and dashboard](ADVISORY_ISSUANCE.md): immutable issue/recipient
snapshots, exact PDF confirmation, existing Documents worker/dispatch and mailer reuse,
independent recipient attempts, guarded retries and evidenced unknown outcomes, explicit
scoped release access, internal issued-only access, frozen public publication,
replacement/supersession/cancellation, activity/nav integration, and shared-filter
status/month/division/audience counts. Prepared [matching memo text](ADVISORY_MEMO_TEXT.md)
in the repository; no external memo edit. No Sheet work or real notifications.

Verification: 37 advisory service/browser checks passed, followed by 116 issuance,
Documents job/lifecycle/guidance and advisory-rendering regressions. Phone issuance,
publication, failure/retry and filtered register pass with scripts on/off. JUnit gates,
10.42 metadata and diff checks passed. The final advisory run passed 24 checks, and deployment-bundle/navigation/draft
regression checks passed 28. Full hosted gates remain mandatory; synthetic checks are not
claimed as live transport proof.

Saved as [PR #635](https://github.com/jongsky25/css-is/pull/635). Follow-up checks
passed for evidenced notice retry (13 checks) and superseded-delivery guidance (10 checks).
Next: finish sequential gated merges and verify each guarded automatic
deployment before the next merge. All required first-increment plan development is now
represented in the three candidates; standalone/multiple advisories, Slides and ordinary
comment email are explicitly deferred options. Do not resume unrelated audit/setup queues.

## Advisory review cycle candidate 10.41 — November 20, 2026

Owner instructed **“merge then do the next ... until you finish everything ... on this plan.”**
This supersedes earlier planning/build-only restrictions for implementation and guarded
merge/automatic-deployment cycles. No manual real notifications, production-data tests,
external-file edits or gate bypasses are authorized or performed.

PR #633 (10.40, `f30dc50`) is ready; hosted normal/shuffled suites are still running.
WebKit, dependency audit and release metadata passed at the latest inspection.
Do not merge it until its required gate passes; verify its guarded automatic deployment
before merging the next release.

Prepared candidate 10.41 on `feat/advisory-review-cycle`, based on #633. See
[review implementation and policy defaults](ADVISORY_REVIEW.md). Chief → Director
review, returns/resubmission, revision-linked Work discussion, concern resolution,
append-only routing/decisions, current OIC checks, My desk and queued stage notices
are implemented. Policy recommendations P1–P5 are working defaults under the owner's
complete-development instruction, not separately answered policy questions.

Local review service tests: 8 passed. Final advisory service/browser run: 12 passed
(including both phone review and draft journeys, scripts on/off). Broader regression:
265 passed. Release metadata and diff checks passed; hosted checks remain required. Next: finish checks, save/open the review PR, then build controlled issuance,
delivery/publication and dashboard/memo guidance. Release each slice sequentially.
No Sheet import, transition, reconciliation or synchronization.

## Advisory private-draft slice built — November 20, 2026

Owner authorized implementation with **“start building”** after the planning checkpoint
`4eb7643`. Candidate **10.40** is saved on `plan/advisory-tracker-integration` in
[draft PR #633](https://github.com/jongsky25/css-is/pull/633). Main was rechecked at
`3eea227`; no merge/deployment is authorized. This supersedes the planning-only
next action immediately below.

Built the [private draft/register/revision slice](ADVISORY_DRAFTS.md): shared Documents
identity and restricted access, owning division, internal/external audience intent,
immutable PDF/PNG revisions and differences/history, activity/register entry points,
concurrent-save/idempotency guards and frozen existing public copies. Generic review,
release and publish bypasses are blocked for managed drafts; saving creates no notices
or dispatch jobs. Fixed the legacy render cache to use content identity rather than
reusable activity IDs. Private contacts do not update shared last-used defaults.

Uses recommended P2/P3 defaults (first-save reservation and one advisory per activity).
P1 issuing authority, P4 internal-roster timing and P5 formalities remain pending for
dependent slices. Chief review then Director approval is settled. Comments, returns,
resubmissions and internal/external issuance remain in the later implementation scope.
No Sheet import, transition, reconciliation or synchronization work.

Verification: locked Python 3.11 cloud setup/doctor passed; **164 regression/service/route
checks passed** plus **2 phone browser journeys passed** with scripts enabled/disabled,
all without failures or skips in the final JUnit reports. JUnit gates, 10.40 release
metadata, changed-document local links and `git diff --check` passed. Full normal/shuffled,
WebKit and dependency release CI remain separate hosted gates; no full-suite success
is claimed. Tests used synthetic data and disabled/mocked outbound integrations.

Next: review the saved first slice and resolve only P1/P4/P5 before their dependent
review/issuance work. Do not resume unrelated setup queues. No preview, production data
access, real notifications, external-file edits, merge or deployment occurred.

## Advisory implementation design prepared — November 20, 2026

Continued [draft PR #633](https://github.com/jongsky25/css-is/pull/633) from
`de8bda2` on `plan/advisory-tracker-integration`; inspected main remains `3eea227`.
Read repository guidance and the saved plan; inspected review/approval, permissions,
Work discussion, notification, dispatch/job, mail and advisory rendering/storage code.
The [implementation design](ADVISORY_IMPLEMENTATION_DESIGN.md) maps concrete reuse
and gaps, defines additive schema and existing-record compatibility, and prepares a
private draft/register/revision slice with synthetic acceptance criteria.

Five bounded policy recommendations were presented to the owner; answers remain
pending. No policy acceptance or implementation authorization is inferred. Next:
record the answers (P2/P3 affect slice 1), then wait for explicit implementation
authorization. All confirmed scope remains intact: Office Connect only, no Sheet
work; Chief review then Director approval; comments, returns/resubmissions, history
and internal/external issuance. Prior checkpoint's service-mapping next step is complete.

Documentation only. All 162 local Markdown targets across the three planning/status
files resolved; `git diff --check` passed. These are the checks for this checkpoint;
no application tests, live data access, external file changes, preview, merge,
deployment or real notifications. Save this checkpoint to the same branch/PR.

## Advisory workflow plan finalized — November 20, 2026

Saved as [draft PR #633](https://github.com/jongsky25/css-is/pull/633), plan
commit `14f3227`, on `plan/advisory-tracker-integration`. Owner authorized
finalizing, committing, pushing and opening this planning PR. See [plan and new-chat starter](ADVISORY_TRACKER_INTEGRATION_PLAN.md).
Office Connect owns the entire workflow: no Sheet import, transition,
reconciliation or synchronization. Division Chief reviews; Director approves.
Plan covers internal/external issuance, email notifications, return/revise/resubmit,
comment/action history and immutable approved/issued versions. Remaining bounded
policy choices are explicitly distinguished from confirmed scope.
Next: map existing services and prepare the first implementation slice, remaining
in planning until implementation is authorized. No merge, deployment, live email
or Google file changes. Source baseline `3eea227`; documentation-only validation.
Earlier release checkpoints below are historical, not the task for this session.

## Division filter candidate 10.39 — November 18, 2026

10.38 deployed successfully in guarded run 44305608431, including normal/shuffled
and WebKit verification, JUnit/AI gates, audit/metadata, fresh verified backup,
live-version check and diagnostics. Main is `7fbb8d1`.

Saved as [draft #632](https://github.com/jongsky25/css-is/pull/632), implementation
`ce88741`, on `feat/documents-division-filters`:  full permitted
Division exception counts, native state/overdue filters before pagination, and
preserved queue context. See [semantics and verification](DOCUMENT_DIVISION_FILTERS.md).
Local acceptance passed 49 tests with no failures/errors/skips, including phone
journeys, current OIC scope and private-work checks. JUnit, 10.39 metadata and
diff checks passed; full hosted CI remains pending.
This candidate is draft-only; no merge/deployment is authorized. The existing
follow-up task is now complete and disabled after saving this draft. Staff/device testing
and the accepted performance exception remain outside this increment.


## Authorized 10.38 release and Division follow-up — November 18, 2026

The owner said “do it” after the report that #631 passed all CI and needed merge
authorization. This authorizes #631, superseding its historical draft-only
restriction. Marked ready and merged normally at verified head `fc1d533`, after
fresh normal/shuffled, WebKit, JUnit/AI, metadata, audit and Required checks
passed in 44293624529; reviews/threads were empty and main ruleset 26274179
was active, strict and without bypass actors. Main is now
`7fbb8d1806ecfff1c86c11bdad6ef2399ec07a70`. Guarded deployment
[44305608431](https://github.com/jongsky25/css-is/actions/runs/44305608431)
is running; do not claim 10.38 live before its backup/deploy/version/diagnostic
gates complete. 10.37 deployment was already verified successful.

Next: verify this deployment, then implement Division follow-up full-scope
counts and Ready/Waiting/Needs attention filters on `feat/documents-division-filters`,
currently holding this handoff only. Follow the acceptance criteria in
[Documents accessibility follow-up](DOCUMENT_BROWSER_ACCESSIBILITY.md#next-queued-increment).
Preserve chief/OIC scope, private-work boundaries, mixed-state classification,
filter-before-pagination and return context; benchmark synthetic scopes. Save
a separate draft PR with meaningful regressions. That future PR is not yet
authorized for merge/deployment. Existing automation
`Automation_682f07db77048191ae8279bba93cb8fc` owns the follow-up; do not duplicate.
No staff contact or deferred recovery/Telegram/performance work.


## Verified 10.37 and current draft — November 18, 2026

Guarded deployment 44259658367 attempt 2 succeeded for main `f448d8c`: normal
and shuffled suites, JUnit/AI evidence gates, metadata, audit, Required checks,
fresh verified backup, code-only deploy, live version 10.37 and diagnostics.
Both authorized releases (#629/#630) are now deployed. Draft #631 is reconciled
with main and retargeted to main. Hosted overflow was a 321px Documents heading
with DejaVu Sans at a 320px viewport; reproduced locally and fixed by wrapping
the heading. Default-font and DejaVu Sans regressions now pass: 62 Chromium/
context/reconciliation/release-gate checks plus 23 WebKit journeys, no failures
or skips. Fresh full hosted CI remains required before readiness is reported.
Historical pending/retry checkpoints below are superseded.


## 10.37 deployment retry — November 18, 2026

Guarded deployment 44259658367 attempt 1 did not deploy: normal tests stalled
after calendar workspace browser cases and hit the unchanged 75-minute job
limit (job 134649637712). Shuffled tests, metadata and dependency audit passed;
Required checks failed and deploy/diagnostics were skipped. Main remains
`f448d8c`; live 10.37 is not verified. Retried failed jobs through the existing
push workflow, preserving all verification, backup and version gates. Assess
attempt 2 before proceeding; if the browser stall repeats, investigate the
harness rather than extending timeouts or bypassing checks. #631 remains draft
and awaits successful 10.37 guarded deployment before reconciliation.


## Latest release checkpoint — November 18, 2026, 07:32 UTC

#629 deployed 10.36 successfully in run 44233646882, including fresh verified
backup, live-version check and diagnostics. #630 was reconciled to main and
passed fresh CI 44242469772: both complete test orders, JUnit no-failure/no-skip
and AI evidence gates, metadata, dependency audit and Required checks. Live
reviews/threads were empty, and main ruleset 26274179 was strict, active and
without bypass actors. Normal merge was bound to verified head `fa9b204`,
producing main `f448d8c8d0cff029204baabe1b1b1f46f2e3f4aa`.

Guarded deployment [44259658367](https://github.com/jongsky25/css-is/actions/runs/44259658367)
is queued; 10.37 is not yet verified live. After all deployment and diagnostics
jobs succeed, reconcile this draft #631 with current main, retarget it, fix
the known hosted enlarged-text reflow failures and require fresh complete CI.
Preserve the strict assertions. Then prepare Division counts/filters separately
as queued below. No merge/deployment beyond #630 is authorized.


## Release checkpoint — November 18, 2026, 03:55 UTC

#629 merged normally at verified head `526d926`, producing main `6aefb7c`.
CI 44221827641 passed both complete orders, no-failure/no-skip JUnit and AI
evidence gates, metadata, dependency audit and aggregate Required checks.
Reviews/threads were empty; live main ruleset 26274179 was active, strict and
without bypass actors. Guarded deployment [44233646882](https://github.com/jongsky25/css-is/actions/runs/44233646882)
is running; success is not yet established. Wait for all deployment/diagnostics
before reconciling #630 to main and requiring fresh full CI.

Draft #631 hosted CI 44226570965 failed normal/shuffled suites and WebKit.
WebKit passed 19 journeys but both 320px/200% reflow cases overflowed on the
request work page in Ubuntu CI, despite the earlier local Debian pass. Keep the
strict assertion and gate; investigate/fix on the review branch during its queued
reconciliation after #630 deployment. This is not a user-only blocker.


## Sequential Documents queue — November 18, 2026

The owner's later “merge” authorizes #630 as well as #629, superseding the
historical draft-only cutoff below. “Okay queue one by one” then queues the
Safari/WebKit and accessibility increment first, followed by Division follow-up
counts/filters. Candidate **10.38** is on `test/documents-webkit-accessibility`,
saved as [draft #631](https://github.com/jongsky25/css-is/pull/631),
stacked behind #630. See [scope, fixes and verification](DOCUMENT_BROWSER_ACCESSIBILITY.md).
It adds a required WebKit acceptance job and repairs enlarged-text overflow found
in work grids/controls and the Documents new-correspondence link.

Authorized release order is #629 then #630. This candidate is queued for review;
its merge/deployment is not yet authorized. Local verification passed 81 focused
tests (21 WebKit, 60 Chromium/context/reconciliation/release-gate checks), with no
failures/errors/skips; hosted full CI remains required. Reconcile each successor to main
after predecessor merge, require fresh complete CI and successful predecessor
guarded deployment, and merge only the currently verified head. Keep the existing
conditional release follow-up; do not create another. It now also reconciles
#631 after #630 deployment, assesses its fresh CI, then prepares Division filters
as a separate draft PR and stops. Neither new draft is authorized for release. Division filters are the
next separate implementation, not part of 10.38. Do not contact staff or claim
real Safari/VoiceOver validation from Linux browser tests.

## Current release checkpoint — November 18, 2026

#629 is merged as main `6aefb7c719852e46e8e598be5fcc63a8b8678325`.
Guarded deployment [44233646882](https://github.com/jongsky25/css-is/actions/runs/44233646882)
succeeded: both complete test orders, JUnit/AI gates, metadata, audit, Required
checks, fresh verified backup, code-only deployment, live version 10.36 and
post-deploy diagnostics all passed.

The owner subsequently instructed “merge”, authorizing #630 too; historical
draft-only restrictions below are superseded. #630 (10.37) is now reconciled with
that main commit by a normal merge. Retarget to main and require fresh complete
CI on this head before a normal SHA-bound merge. Recheck current main/head,
reviews/threads and active strict no-bypass protection immediately before merging.
Then verify the full normal guarded deployment; never manually deploy.

The later “queue one by one” instruction preserves draft #631 on
`test/documents-webkit-accessibility` (10.38). After #630 deployment, reconcile
#631 to main, fix its hosted enlarged-text overflow failures without weakening
assertions, and assess fresh full CI. Then prepare Division follow-up counts and
filters as a separate draft using its saved acceptance criteria. Neither new
draft is authorized for merge/deployment. Existing follow-up automation
`Automation_682f07db77048191ae8279bba93cb8fc` tracks this sequence; do not duplicate.
Do not contact staff or resume deferred operations/performance work.


## Authorized #629 release and next history increment — November 18, 2026

The owner instructed “merge when ready then do the next.” #629 (10.36) is now
ready for review and authorized for checked merge and normal guarded deployment.
At this checkpoint head `526d926` has metadata/audit passed; full normal/shuffled
CI 44221827641 is running. No unresolved review threads; main ruleset 26274179
is active, strict and has no bypass actors. Recheck all of these immediately
before a regular merge bound to the checked head; never merge on this snapshot.
Main `39d346e` (10.35) deployed successfully in run 43918668426.

The next candidate, **10.37**, is prepared on
`feat/request-review-history-pagination`, initially stacked on #629. It adds
Older/Latest review navigation beyond the 20-entry truncation, preserving queue
context and current access checks. See the [pagination design and checks](REQUEST_RECONCILIATION_DESIGN.md#source-review-history-pagination--candidate-1037).
Local verification: 74 request/reconciliation checks and 14 final pagination
checks passed (overlapping groups), with no failures/errors/skips. Metadata and
diff checks passed; full PR CI remains required.
Saved as [draft #630](https://github.com/jongsky25/css-is/pull/630), implementation
`7b949e7`. Conditional hourly follow-up
`Automation_682f07db77048191ae8279bba93cb8fc` was created successfully to complete
#629's checked merge/deployment and then reconcile #630 to main, assess its fresh
CI and report. Do not create a duplicate task. The task must stop after that bounded
follow-up; it must not merge #630.
This next increment is draft-only, not authorized for merge/deployment. After #629
merges and its guarded deployment succeeds, reconcile/retarget this branch to
main and require fresh complete CI. Preserve both increments; do not rebuild them.
The older draft-only boundary for #629 below is superseded by this instruction.

## Documents navigation and accessibility — November 18, 2026

The owner requested the next streamlining work. Candidate **10.36** on
`feat/documents-context-accessibility` extends validated request return context to
consolidation, decisions, message actions, blockers and team/manager views, and
enlarges the return links. See [scope and reproducible checks](REQUEST_WORK_NAVIGATION.md#remaining-work-screens-and-accessibility--candidate-1036).
Local verification: 206 broader regressions and 24 final targeted checks passed
(overlapping groups), including Firefox; no failures/errors/skips. Metadata, locked
inputs, vendor integrity and diff checks passed. Full PR CI remains pending.
This is review work, not a production merge/deployment. Next action: review the
candidate and its required CI. Staff sessions, physical-device/screen-reader checks,
review-history pagination and count performance remain outstanding. The older
November 16 housekeeping next-action text below is historical; its owner deferrals
for recovery, Telegram and notifications remain in force.

## Current status — November 16, 2026

Verified release: **10.34**, merged main commit
`808676dc6c3c30aa6163f1a73ba1b7d27250b101`.
[PR #627](https://github.com/jongsky25/css-is/pull/627) is merged and
[guarded deployment 43834399312](https://github.com/jongsky25/css-is/actions/runs/43834399312)
succeeded. Both complete test orders, AI/report gates, dependency audits, metadata,
Required checks, deployment and diagnostics passed. The deployment verified a fresh
backup, a RUNNING host and live version 10.34. The release follow-up is disabled;
there is no remaining merge/deployment action for #627.

## Owner decisions and current next action

- [Monitoring test #576](https://github.com/jongsky25/css-is/issues/576) was closed
  on November 16 at the owner's explicit request. Closure does not establish phone
  receipt; no receipt confirmation was supplied. Do not reopen it or send another
  test automatically.
- The owner reports existing multiple backups and considers backup arrangements
  complete. Do not propose additional copies or repeat backup setup as unfinished.
  This is an owner confirmation, not a new verification of storage separation.
- **Deferred by the owner:** backup-separation review and full isolated recovery
  testing, including cold-start checks. Recovery targets were discussed but not
  selected; 15 minutes/4 hours were examples, not approved or measured commitments.
  Do not resume that decision process or recovery work without a new request.
- **Telegram feature work stays deferred.** The two test-clock repairs in #627
  did not change production Telegram code, activation or retention policy.
- Historical backup-exposure evidence remains an open follow-up, not an active
  investigation. No new provider contact or remediation is authorized here.

**Next action:** save/review this documentation closeout, then await the owner's
next selected task. Do not restart #627 release work, notification tests or deferred
recovery/Telegram work from older instructions. Optional Documents/accessibility
and advisory improvements remain backlog, not automatically queued work.

This documentation update is on `docs/housekeeping-closeout-2026-11-16`, candidate
**10.35**, for review only. The current request authorizes documenting these outcomes
and decisions; it does not request another production merge or deployment. Candidate
version/cache metadata follows the existing repository release gate.
Validation: 146 local Markdown links resolved, release metadata 10.35 passed
against origin/main, and diff/whitespace checks passed. No application suite
was run locally for this documentation-only closeout; required CI still applies
before any future release.

See [the operations closeout](operations/housekeeping-2026-11-16.md) for the evidence
and retained follow-up conditions. Documents phases 0–2 and the audit writer fix/
historical acknowledgment are complete; advisory posters shipped with the office logo.

### Historical #627 repair evidence

The next two subsections describe pre-release checkpoints. Their pending-CI/merge
instructions were fulfilled by the successful release above and must not be resumed.

### Cleanup-test clock repair — November 16, 2026

The owner authorized fixing only the release blocker while keeping Telegram feature
work deferred. CI 43813250752 on `abf6bfc` passed dependency audit and metadata;
both complete orders finished with the same two cleanup-test failures and 11,085
passes each. Both failures reproduced locally in isolation.

Root cause: event triggers timestamp rows with SQLite's real UTC clock, whereas
these tests advanced a fixed October 25 reference by 200 days. The resulting
180-day deletion cutoff was November 14; newly recorded events on November 16
correctly remained. This was a calendar-dependent test assumption, not evidence
that production retention was broken.

Only the two test clocks are repaired: derive the 180-day boundary from actual
stored event timestamps, assert retention at that exact boundary, then assert
deletion one second later. Existing restore/no-backfill, head/calendar preservation
and disabled-provider assertions remain. No production Telegram code, flag, feature,
notification or retention policy changes. Local verification: all 27 tests in the
module passed in both normal and shuffled order (seed 311), with JUnit gates
confirming no failures or skips; metadata and diff checks passed. Require fresh
full CI on the repaired
head before the already authorized #627 merge and guarded deployment.

### Release-gate repair — November 16, 2026

Initial CI 43807788405 found CVE-2026-126360 / GHSA-mf5v-w3w3-f6cg in
opentelemetry-api 1.45.1, a transitive FastAPI runtime dependency. Pin the advisory's
fixed 1.45.2 and regenerate runtime/test locks with locked uv 0.13.4, retaining
unrelated versions. No advisory suppression or release-gate change. Require fresh
normal/shuffled suites and dependency audit on the repaired head. See
[dependency maintenance](DEPENDENCIES.md). Remaining decisions proceed one at a time,
starting with receipt of the existing phone notification test.

Local repair checks: cloud setup/doctor passed on Python 3.11; 69 MCP read,
integration read and release-gate tests passed with no failures/skips. Strict
runtime-lock and installed-test dependency scans found no known vulnerabilities;
the installed-test report passed exact inventory coverage. Lock fingerprints,
release metadata and diff checks passed. Full normal/shuffled suites and the
container/tooling/deployment audit remain required in fresh CI.


## Historical setup and release evidence

Everything below is a dated historical checkpoint. Old “next action,” candidate,
access, workspace and pending-merge statements do not override the current status
above. Recheck live state before resuming any old queue or operational action.

## Documents next phase — verified post-10.12 handoff

PRs #596–603 are merged and their guarded deployments completed successfully.
Final main is `6452931b25d953b10a20dcea4750003e2ecd147d`; final deployment
[42411602460](https://github.com/jongsky25/css-is/actions/runs/42411602460)
succeeded including diagnostics. See the [complete next-phase handoff](DOCUMENTS_NEXT_PHASE_HANDOFF.md)
for shipped evidence, source map, My desk count/filter contract, request-execution
assessment, synthetic staff study plan and new-chat starter. This review branch
contains the handoff and CI diagnostics; #604 has explicit checked-release
authorization. Later feature releases require their own instruction. Older queue snapshots below
are historical. The first next action is the bounded My desk count-contract assessment.


Updated: 2026-11-03. Repository: `jongsky25/css-is` (Office Connect BLHSD).
Integration branch: `setup/cloud-mobile-continuity`; default startup branch after
merge: `main`.

## Collaboration workflow ready — operational follow-ups tracked separately

Completed: root `AGENTS.md`, the new-chat handoff in
`docs/CLOUD_COLLABORATION.md`, this checklist, and a README entry point.
Saved on GitHub branch `setup/cloud-mobile-continuity`; initial implementation
commit `d9d13e5`. All local Markdown links across the four changed files resolve;
`git diff --check` passed. Application tests were not run for documentation changes.
No application behavior, secrets, deployment settings, or live data changed.

The user shorthand **office connect** is now defined in root `AGENTS.md`.
It resumes the next unfinished setup step when these repository instructions
are available. It is not a globally registered chat command; repository/branch
access remains necessary in a fresh chat.

## Step 2 evidence — 2026-10-31

- Added `scripts/cloud_setup.sh`, `scripts/cloud_workspace.py`, and
  [cloud commands and isolation details](CLOUD_WORKSPACE.md).
- Installed CPython 3.11.17 with uv into this workspace and created ignored `.venv`.
  Installed `requirements-test.txt` using pip's hash verification and wheel-only
  policy. `pip check` passed. Default system Python remains 3.12; use `.venv`.
- Verified Node v24.19.0 and Tesseract 5.5.0 with English data.
- System-package installation through Playwright failed because su privileges
  are unavailable. Existing image libraries were sufficient: Playwright's pinned
  Chromium/headless shell downloaded successfully, and doctor launched a real
  headless page. Setup now makes system-package installation an explicit opt-in.
- `bash scripts/cloud_setup.sh` completed successfully on rerun with cached
  dependencies; doctor also passed independently. A separate fresh cloud image
  was not provisioned in this step; missing base-image prerequisites fail visibly.
- Isolation check confirmed inherited fake credentials/persistence paths were
  excluded, scheduler disabled, database precreated to prevent seed copying,
  and temporary database removed after completion.
- Temporary uvicorn server started on loopback port 8765; `/login` returned HTTP
  200 with a form; server was stopped after verification.
- 83 authentication/RBAC/document OCR tests passed in 13.16s. Three appearance
  browser tests passed in 13.13s using the image's `/usr/bin/chromium` (the tests
  prefer it). Both JUnit reports passed the no-failures/no-skips gate. The doctor
  separately verified Playwright's downloaded browser.
- Shell syntax, Python compilation and `git diff --check` passed. Full normal/
  shuffled suites, release metadata and dependency audits were not run; existing
  release gates still apply before merging. No public preview or release created.
- Logs/reports are local `/tmp/office-*` evidence, not durable artifacts; this
  summary and reproducible commands are saved in GitHub with the setup work.

## Evidence inspected

- GitHub connector successfully listed this repository with read/write access.
- Workspace origin is `https://github.com/jongsky25/css-is.git`; initial working tree
  was clean on branch `work`.
- Managed environment reports running/connected and an enforced unrestricted HTTP
  policy. It reports no configured secret bindings or outbound cloud identities.
  This does not prove every service credential is absent or every API is authorized.
- Repository is FastAPI/Jinja; Docker and CI specify Python 3.11.
- PR CI already calls shared release checks, including Chromium and OCR prerequisites.
- `.github/workflows/deploy-hf.yml` deploys main to Hugging Face after verification.
- Live branch/rule inspection confirms the branch-protection enforcement gap;
  see step 3 below.
- `DEPLOY.md` records conflicting historical persistence descriptions. Effective
  production storage and recovery have not been verified in this setup.

## Checklist

- [x] 1. Continuity files verified and saved remotely.
- [x] 2. Reproducible cloud development/test workspace verified (limits above).
- [x] 3. Main protection and CI enforcement verified against live rules.
- [x] 4. Separate private preview usable from a phone (iOS limitations below).
- [x] 5. Core hosting/log/storage access and isolated recovery verified; operational limits tracked.
- [x] 6. Monitoring gaps assessed and reusable workflow/templates documented; no external alerts configured.

## Next action

**November 12, 2026: integration research kept (10.31, docs only).** Older review PR
#423 (`research/integration-candidates`, 65 commits of progress notes) was reduced to
its durable content and added as [INTEGRATION_RESEARCH.md](INTEGRATION_RESEARCH.md) with
the three catalogs in `docs/integration-research/`. The long October 25 handoff
narrative was replaced by a short status section; the full history stays on the kept
branch. Checked for credentials and personal data (none). Research snapshots are from
October 2026 and must be rechecked before any candidate is chosen. Version 10.31
follows 10.30 (#624, longer duck race, merged as `9e6dfbb`) and 10.29 (#622).

**November 11, 2026: longer duck race for the comment raffle (10.30).** `templates/raffle.html`
only: countdown, about 20 seconds in total, lead changes, commentary, slow-motion finish and
medals; winner selection on the server is unchanged. Verified with `tests/test_raffle.py`
(18 passed) and a headless-browser run of the rendered draw screen at desktop and phone
widths against a stubbed draw response (no script errors, no losing duck past the flag).
Not run: full normal/shuffled suites (left to CI). Known and unchanged: the draw screen
scrolls sideways slightly at 390px width. Merged as #624 (`9e6dfbb`).

CI note, same day: from about 14:08 UTC the hosted runners could not resolve the default
Ubuntu package mirrors, so the Tesseract install failed before any test ran (this PR, #623
and the `main` deployment run for 10.29, which therefore needs its release state checked).
The OCR install step in `release-checks.yml` now falls back to other mirrors of the same
signed archive when the default ones are unavailable.

**November 11, 2026: assistant "where is <colleague> today?" ported (10.29).** Older
review PR #229 (`claude/home-search-assistant-phase-1-t49z0y`, 6.11) was re-applied onto
`main` as `port/person-status`. Conflicts: release metadata and one `app.py` hunk
where the AI router had been redesigned; `main` already renders known answer slots
directly, so the old "skip the grounded call" edit was dropped. Owner confirmed the
assistant is live and approved showing a named colleague's basic status; it follows the
existing bureau/team switch. Not verified against a live model. Version 10.29 follows
10.28 (#621, Travel saved views, merged as `78e89d7`).

**November 11, 2026: Travel saved views ported (10.28).** Older review PR #481
(`feat/travel-saved-views`, 8.71) was re-applied onto current `main` as
`port/travel-saved-views`; only release metadata conflicted. Adds up to ten private
saved filter/sort views to the personal Travel claims table (new `travel_claim_view`
table, created automatically). No change to claims, deadlines, approvals or payments.
Verified before the PR: 44 server tests, 11 real-browser tests and 69 related Travel
checks passed on current `main`; full CI is required on the PR head. Not merged or live.

**November 11, 2026: wellness email links ported (10.27).** Older PR #130
(`claude/kind-mendel-h8ze8q`) was re-applied onto current `main` as
`port/wellness-email-links` and extended to the expiry reminder email, which did not
exist when #130 was written. Content only: the live Apps Script mail relay must also
send the HTML part (see [MAIL_RELAY_SETUP.md](MAIL_RELAY_SETUP.md)); whether it
does has not been verified. Version 10.27 follows 10.26 (#619, GovMail, merged as `c76a05c`);
this branch was merged with that `main` before review.

**November 11, 2026: same-day GovMail ported (10.26).** Older review PR #583
(`fix/govmail-same-day`, 9.94) was re-applied onto current `main` as branch
`port/govmail-same-day`; only release metadata conflicted. Behavior: no label gate,
imports and saved recovery limited to the current Asia/Manila day, configured start
as lower bound, prior-day mail missed before midnight stays unimported. The live
Apps Script is not updated by deployment: replace all three companion scripts in the
mail project, set `GMAIL_DOCUMENTS_START_AT`, and verify a manual run (see
[activation instructions](GMAIL_DOCUMENT_INTAKE.md)). No production release authorized.

**November 9, 2026: #605 (10.14) merged; request-to-work navigation (10.15, #606) follows.**
#605 merged at `a21044a` after exact-head CI passed; its guarded deployment is
[run 42613919486](https://github.com/jongsky25/css-is/actions/runs/42613919486).
The owner accepted #605's cold-path result (about 1.3 s at 10k against the under-1 s
target) as a documented exception; see [the contract](MY_NEXT_STEPS_COUNT_CONTRACT.md).
The owner instructed that #606 be merged only after that deployment succeeds.
Branch `feat/request-work-navigation` (candidate 10.15, see
[scope and verification contract](REQUEST_WORK_NAVIGATION.md)) has `main` merged in;
its exact-head CI must pass on that merged head before release. Release order is
#604 → #605 → #606, verifying each guarded deployment. No staff contact,
production-data testing, relay activation, manual deployment or gate bypass.



**November 7, 2026: My next steps implementation authorized; candidate 10.14.**
The owner's “do that” authorized implementing the count/filter specification.
The feature is isolated on `feat/my-next-steps-filters`, based on the planning
branch and #604 repair `7de2a9b`. It adds full-scope permitted document counts,
ready/waiting/attention and same-step overdue filters, matching-card display,
stable return anchors and native no-script controls. See the
[contract and measured evidence](MY_NEXT_STEPS_COUNT_CONTRACT.md).

348 relevant regressions passed; the final 15 focused filter/browser checks also
passed (overlapping groups), with no failures/errors/skips. Nine synthetic
benchmark scenarios completed. At 10,000 records candidate median/p95 were
164/259 ms ordinary, 434/469 ms linked contributions and 58/66 ms restricted/alias
fixtures. The provisional <=20% median overhead goal is NOT met; retain this as
an explicit draft-review limitation. Complex consolidation/release graphs need
separate profiling. Metadata 10.14, JS syntax, Markdown links and whitespace pass.

Save/open this feature as a DRAFT stacked on #604 while it is unmerged. Do not
change #604's branch or its dedicated merge follow-up. After #604 merges, reconcile
and retarget this feature to main, requiring fresh full CI. Review the performance
budget or optimize further before release readiness. Only #604 has merge/deployment
authorization; the new feature, division rollout and later phases do not. No
production-data testing, staff contact, relay activation or manual deployment.


**November 7, 2026: My next steps count/filter specification prepared.**
The owner selected My next steps as the first planning slice. The proposed
[count contract](MY_NEXT_STEPS_COUNT_CONTRACT.md) is saved separately on
`docs/my-next-steps-count-contract`, based on #604 repair `7de2a9b` so its ongoing
CI remains unchanged. It defines overlapping document counts, same-step overdue
intersection, uncapped classification before pagination, matching-card display,
return context, an independent synthetic truth table and performance/acceptance
plans. No application implementation, benchmark or staff study was performed.
Review the proposed contract before explicitly authorizing implementation.
This branch is not authorized for merge or release. #604 alone retains its
checked-merge authorization and dedicated conditional follow-up; its CI
42424944568 was still in progress when this planning snapshot was prepared.


**November 7, 2026: #604 repair and checked merge authorized; candidate 10.13.**
The owner requested “assess and fix 604 then merge when ready.” #596–603 are
merged through `6452931b25d953b10a20dcea4750003e2ecd147d`; final guarded deployment
42411602460 succeeded, including diagnostics. Do not resume the historical queue
below. [The handoff](DOCUMENTS_NEXT_PHASE_HANDOFF.md) records the shipped baseline.

#604 at `e97835e` passed both full test orders and dependency audit, but CI
42419745505 failed release metadata and Required checks because version 10.12
was unchanged. The repair synchronizes 10.13 metadata and corrects stale authority
and continuation text. Require fresh complete CI on the repaired head, current
main/reviews/threads and strict no-bypass protection before a regular SHA-bound
merge. Verify the normal guarded deployment afterward. No later feature work,
staff contact, production-data testing, relay activation or manual deployment is
authorized. My desk count/filter planning remains the next feature-phase action.

**November 8, 2026: diagnostic CI follow-up.** Run 42424944568 at `7de2a9b`
passed shuffled verification (10,844 tests; 447 AI cases), metadata and dependency
audit. Normal order stalled after 2,304 reported passes and was cancelled at the
existing 75-minute limit; Required checks failed. Its five-minute thread dump
shows Playwright's sync event loop and an idle local HTTP server, but does not
identify the test or operation. Collection places the remaining partial line at
cases 2,305–2,376, including the calendar workspace browser tests (2,336–2,341).
The 95-test calendar neighborhood passed locally with no failures/errors/skips;
this does not establish the CI root cause or complete-suite readiness.

The shared release workflow now prints individual test names and streams
Playwright browser lifecycle diagnostics (not API payload logging). No timeout,
selection, assertion, report gate or dependency changes. Fresh full normal and
shuffled CI on this diagnostic head is required. If it stalls again, inspect the
identified test and browser launch/exit evidence before further retries. Preserve
the separate `feat/my-next-steps-filters` work; it is outside this release.

### Historical queue snapshots (superseded)

**November 7, 2026, 05:37 UTC: #596 merged; #597 checked release queued.**
#596 passed all six checks at `067f128`, including both complete test orders,
metadata/audit, avatar acceptance and Required checks. No unresolved review
threads; strict active main protection and no bypass actors were freshly verified.
It merged normally as `4c9657d`. Guarded deployment 42343521324 is queued; do not
claim production completion yet.

#597 is authorized and ready, retargeted to main and updated to `4d7dc8b`.
Require fresh full CI on that reconciled head and successful #596 deployment
before merging it. The existing hourly task continues through #597 deployment.
The next increment is already saved as [draft #598](https://github.com/jongsky25/css-is/pull/598),
implementation `4943f9c`, on `feat/documents-request-entry`. 102 regressions plus
five final browser checks passed, including real saves with/without JavaScript.
Its branch incorporates the reconciled #597 ancestry; preserve it and retarget
it to main after #597 merges. #598 is NOT authorized for merge/deployment.
Do not rebuild any of these completed increments or weaken existing gates.


**November 7, 2026: #597 merge authorized; progressive entry candidate 10.07.**
The owner's latest "merge when ready then do the next" authorizes #597 after
#596, superseding earlier draft-only restrictions for #597. #597 was marked
ready; all five checks at `40fdb04` passed against its stacked base. Require fresh
CI after main reconciliation and successful #596 deployment before its merge.
#596's repaired head `067f128` has normal tests, metadata, audit and avatar checks
passing; shuffled tests and the aggregate gate remain pending. Main protection
is active and strict with no bypass actors; #596 has no unresolved review threads.
The existing hourly task now handles #596 then #597 and verifies both deployments.

The next authorized implementation, candidate 10.07, is on
`feat/documents-request-entry`, based on #597. It adds progressive request forms
with stable slots, preserved partial entries/suggestions and no-script editing.
See [request-entry guide](DOCUMENT_REQUEST_ENTRY.md). 102 focused checks passed;
final browser save cases cover both script modes. Save as a draft stacked on
#597, then reconcile with main after predecessors merge. Neither the task nor
this request authorizes merging 10.07. Preserve all pending work; do not duplicate
these already implemented increments.


**November 7, 2026: checked merge follow-up and next draft saved.**
#596 is ready for review at `067f128`; full CI is running after its single browser
expectation repair. It is NOT merged yet. The user authorized its merge and normal
guarded deployment. Hourly conditional task `Automation_38e6d990e1f08191ab61d12a19909f16`
will verify current checks/protections, merge #596 with its verified head, verify
deployment, then reconcile the already built [draft #597](https://github.com/jongsky25/css-is/pull/597)
with main. Task creation succeeded; do not duplicate it or claim a merge early.
#597 implementation `7712cbf` is pushed on `feat/documents-intake-review`; its final
28 source-control checks passed after 138 focused and 23 layout checks (overlap).
#597 remains draft-only and is NOT authorized for merge. Preserve that boundary.
The previous main deployment 42317012991 succeeded. Next action is to inspect
#596 CI 42339512542 and advance only after complete success. Stop the task when
its bounded follow-up is complete. Earlier handoffs remain as historical evidence.


**November 7, 2026: intake experience candidate 10.06 prepared separately.**
The next authorized implementation is on `feat/documents-intake-review`, based on
#596's repaired head `067f128`. It adds Inbox Review/Resume buttons and one
read-and-fill action that preserves corrections and source/claim checks. See
[intake experience](DOCUMENT_INTAKE_EXPERIENCE.md). 138 focused tests and 23
subsequent browser/email checks passed (overlapping groups). It is review-only;
only #596 is authorized to merge. #596's new complete CI 42339512542 is pending
at this handoff; metadata and dependency audit passed. Native auto-merge is disabled.
Merge #596 only after its actual final head passes every required check and
review/protection requirements. Then reconcile/retarget the intake review to main
and require its own fresh CI. Do not claim either release from local test success.


**November 7, 2026: #596 release requested, then next intake increment.**
The user explicitly requested merging #596 and then building the next improvement.
Both full CI orders at `2e32c2c` had one identical browser failure (10,786 passes):
the registration test expected source details to be initially visible after they
became an intentional disclosure. Update that journey to open the disclosure,
retain all persistence/confirmation/escaping assertions, and require fresh full
CI on the repaired head. Do not bypass the gate. After checked merge, build the
intake reading/prefilling increment on a separate branch; that next increment is
not yet authorized for production merge. Earlier draft-only restriction for #596
below is superseded by this user instruction.


**November 7, 2026: document navigation and workspace, candidate 10.05.**
The user requested implementation after assessment of document-module friction.
The first navigation/workspace increment is on `feat/documents-my-desk`:
Documents opens My desk; queues consolidate in the register; current authorized
forms appear beside the source; requests and assignments are grouped. See
[experience scope and next increments](DOCUMENT_EXPERIENCE.md). Preserve all
existing workflow/permission checks. No merge, production deployment or relay
activation is authorized by this implementation request. 115 focused regressions and 14 final section-navigation checks passed (overlapping
groups), with no skips; four final layout checks also passed. Saved as
[draft PR #596](https://github.com/jongsky25/css-is/pull/596), implementation
`e3f8a86`. Require full CI before any later release. Intake/registration simplification and queue-return context are subsequent
increments recorded in the experience guide.


**Queue update — November 6, 2026, 23:08 UTC.** #593 passed all five checks
at `cc6427c` (CI 42295427614), including both full test orders and Required checks.
With #592 deployed, no unresolved threads and active strict/no-bypass main rules
verified, #593 merged as `9ee4790`. Its guarded deployment is pending. #594, the
last authorized increment, was retargeted to main and updated from its predecessor.
The clean local branch was fast-forwarded to that remote update before this
handoff-only edit. Require fresh full CI on the final resulting #594 head and
successful #593 deployment before its checked merge. Verify #594 deployment before
disabling the task. No later increment is authorized. Drive relay activation
remains manual and unclaimed.


**Queue update — November 6, 2026, 22:19 UTC.** #592 deployed successfully:
workflow 42295411492 passed all verification, deploy and diagnostic jobs at
`9e4cfbc`. #593 head `cc6427c` remains unmerged: metadata, audit and shuffled
suite passed, while normal tests in 42295427614 are still running and the final
gate has not completed. No unresolved review threads; main ruleset remains active
without bypass actors. Merge only after full success, then retarget/reconcile
#594 and require its fresh checks plus #593 deployment success. Keep the task
enabled through #594; no later increment authorized. Clean review work preserved.
Drive relay activation remains manual and unclaimed.


**Queue update — November 6, 2026, 21:17 UTC.** #591's deployment retry
42268096935 completed successfully: all verification, deploy and diagnostics jobs
passed. No timeout or release guard was relaxed. #592 at `bcfaab4` passed all five
CI checks in 42268117855; review threads were resolved and the main ruleset was
confirmed active, strict and without bypass actors. #592 merged as `9e4cfbc` and
its guarded deployment is pending. #593 was retargeted to main and its branch
update requested; inspect fresh checks on the resulting head and wait for #592
deployment success before merging. #594 remains queued last. The task remains
enabled. Clean review-branch work was preserved; this is a handoff-only edit.
Drive relay activation remains manual and unclaimed.


**Queue update — November 6, 2026, 19:36 UTC.** #591's guarded deployment
42268096935 did not deploy: normal test job 128065195613 exceeded its 75-minute
limit (GitHub check annotation), so Required checks failed and deploy/diagnostics
were skipped. Shuffled tests, metadata and dependency audit passed. A targeted
rerun of the cancelled normal job was accepted; retain the existing timeout and
all verification/backup/version gates. Inspect the new attempt and downstream
gate/deploy outcomes; if it times out again, investigate before further retries.
#592 at `bcfaab4` passed every CI check in 42268117855 but remains unmerged until
#591 deployment succeeds. #593–#594 remain queued. Task stays enabled: this is a
routine retry, not a user-only blocker. No code or dirty-tree edits were made;
this handoff is saved on the clean latest review branch. Drive relay activation
remains manual and unclaimed.


**Queue update — November 6, 2026, 18:09 UTC.** #591 passed all five required
checks at `e7c5c58` (CI 42249455058); its normal suite and final gate completed.
With #590 deployed, no unresolved threads and the active strict/no-bypass main
ruleset verified, #591 merged as `e8714ec`. Its guarded deployment is pending.
#592 was retargeted to main and its branch update requested. Require fresh checks
on its resulting head plus successful #591 deployment before merging. #593 and
#594 remain queued in order; no further feature work authorized. The task remains
enabled. The clean review branch matched remote before this handoff-only edit.
Drive relay activation remains manual and unclaimed.


**Queue update — November 6, 2026, 17:15 UTC.** #590 deployed successfully:
guarded workflow 42249433586 at `39f62c0` passed all verification, deploy and
post-deploy diagnostic jobs. #591 is next, head `e7c5c58`: metadata, dependency
audit and shuffled suite passed, but its normal suite in 42249455058 is still
running and Required checks has not completed. Do not merge until both pass.
No unresolved review threads; main ruleset remains active with no bypasses.
#592–#594 remain queued behind #591 and each successful predecessor deployment.
The review branch was clean and matched remote before this handoff-only edit.
Keep the task enabled. Drive relay activation remains manual, not completed.


**Queue update — November 6, 2026, 16:07 UTC.** #589's guarded production
workflow 42237842415 completed successfully, including deployment and diagnostics.
#590 passed all five checks at `7b9fbc7` (CI 42237860045), with no unresolved
review threads. Main ruleset remains active, strict and without bypass actors.
#590 merged as `39f62c0`; its production deployment remains pending. #591 was
retargeted to main and its branch update requested; require fresh checks on the
resulting head and successful #590 deployment before merging. #592–#594 remain
queued in order. Latest branch was clean and its work preserved; this handoff
updates only the review branch. The task remains enabled through #594. Drive
relay activation remains manual and is not claimed.


**November 6, 2026: abbreviated request deadlines, candidate 10.04.**
Ready [PR #594](https://github.com/jongsky25/css-is/pull/594), implementation
`dc87848` on `feat/document-request-abbreviated-dates`, is stacked on #593 (`1b3f8e4`).
The common parser now recognizes complete English abbreviated-month deadlines,
including dotted and wrapped dates, without splitting their request at the month
period. Source evidence preserves its original spelling and punctuation. Parsing
uses an explicit English month map, validates the calendar, requires four-digit
years and keeps event/ambiguous/relative/conflicting dates out of deadline fields.
No schema, dependency, relay API or saved-review rewrite.

The owner's “do the same for next” authorizes this release after #593, superseding
the previous limit at 10.03. Extend the existing checked queue through the ready
10.04 PR only. Require fresh full normal/shuffled CI, metadata and audit on each
main-reconciled head, and successful guarded predecessor deployment. Never bypass
backup/version gates. #588 is deployed; #589 deployment 42237842415 remains in
progress and #590's fresh checks remain pending at this handoff. No later increment
is authorized. Drive analysis still needs the manual Docs/travel relay activation.

Initial parser regression: 119 tests passed. Expanded reader/intake/browser/release
regression passed 237 tests without failures or skips after correcting a test
import to the actual local-reader summarizer. Release metadata and whitespace checks passed. Full CI remains required;
no shared preview or production release of this increment. The existing task now
queues #594 after #593. Next: inspect fresh full CI and advance only after all gates.

### Earlier handoff (authorization superseded above)

**November 6, 2026: request follow-up overview, candidate 10.03.**
Ready [PR #593](https://github.com/jongsky25/css-is/pull/593), implementation
`aeda449` on `feat/document-request-overview`, is stacked on #592 (`a935b31`). Incoming
detail/review pages now summarize saved requests, review needs, missing source
details, primary focus and accessible contribution status. Source-change warnings
link to comparisons, including receipts whose requests were cleared. Document
readers without work access see neither its status nor cleared receipts. Counts
are explicitly limited to visible work; missing source fields are not requirements
or claims that the document lacks them. No schema, dependency or relay change.

The owner said “do the same for the next,” authorizing this increment for the
checked merge queue after #592. This supersedes the earlier limit at 10.02.
Sequence remains #588 → #589 → #590 → #591 → #592 → the ready 10.03 PR.
Require fresh full CI on reconciled main-based heads and successful predecessor
deployments. #588 deployed; #589 deployment 42237842415 remains in progress;
#590's fresh checks are pending. No increment beyond 10.03 is authorized.

41 overview/proposal/comparison/review-route/document-route checks passed without
failures or skips, including a 390×844 no-script browser flow from document
overview to the proposal form. Tests cover gaps, cleared requests, restricted work
visibility, unclear interpretations and disabled modules. Release metadata and
whitespace checks passed. Another 30 review-browser and release checks passed without failures/skips;
full CI remains required. No shared preview or production release of 10.03 yet.
Drive analysis still requires the existing manual Docs/travel relay activation.
The existing merge task now includes #593 after #592. Next: inspect fresh full
CI and advance releases only after all gates pass.

### Earlier handoff (authorization superseded above)

**November 6, 2026: request/source comparison, candidate 10.02.**
Ready [PR #592](https://github.com/jongsky25/css-is/pull/592), implementation
`5fc20e7` on `feat/document-request-comparison`, is stacked on #591 (`be5ae4b`). It adds
read-only comparison of the preserved source, latest saved request/focus fields,
and current contribution details. Changed fields are expanded, unchanged fields
remain available, cleared requests are explicit, and source/work differences are
not treated as errors. Both current permissions remain required; viewing never
acknowledges changes or modifies work. No schema or dependency change.

The owner requested building and queuing this next increment, including #591 as
its prerequisite. This supersedes earlier draft-only restrictions below. #591 is
ready and the existing hourly task now handles #588 → #589 → #590 → #591 → the
10.02 comparison PR once published and ready. Each merge requires fresh normal/
shuffled CI, metadata/audit checks and successful predecessor deployment. #588 is
deployed; #589 merged as `26d14ab` and deployment 42237842415 is in progress.
#590 is updated against main at `7b9fbc7` with fresh checks pending. No further
increment beyond 10.02 is authorized. Preserve active branches/dirty worktrees.

84 comparison/proposal/review/route/browser/release checks passed without failures
or skips, including a real 390×844 no-script comparison with a 1,000-character
unbroken source passage. Tests cover cleared requests, independently changed
work, source escaping, access loss, disabled modules and unchanged revisions on
read. An initial missing fixture import was corrected before the passing run.
Release metadata and whitespace checks passed. Existing Starlette/httpx warning
only. Full CI remains required; no preview or production release of 10.02 yet.
Drive analysis still requires manual activation of the existing Docs/travel relay.
Next: inspect #592’s fresh full CI and let the checked merge queue advance in
order. Do not claim deployment or relay activation from branch/test success.

### Earlier handoff (authorization superseded above)

**Queue update — November 6, 2026, 14:52 UTC.** #588's guarded production
workflow 42223684442 completed successfully, including deployment and diagnostics.
#589 passed all current-head checks at `af7abd7` with no unresolved review threads
and merged as `26d14ab`. Its guarded deployment must succeed before #590 merges.
#590 was retargeted to main and its branch update requested; require fresh checks
on the resulting head. #591 remains draft and unapproved for production merge;
its `3707bdf` CI passed, but this handoff commit requires fresh exact-head checks.
Retarget/reconcile #591 only after #590 merges. The hourly queue remains enabled.
Drive relay activation is still a manual step; no Apps Script activation claimed.



**November 6, 2026: proposed work from reviewed requests, candidate 10.01.**
Draft [PR #591](https://github.com/jongsky25/css-is/pull/591), implementation
`85a2dfd` on `feat/document-request-work`, stacked on #590 (`ca11672`), adds explicit
conversion of one confirmed request into a shared work item and an unassigned
proposed contribution. It retains the source/focus snapshot, requires output/unit/
target review, observes Director routing and official deadlines, and preserves
normal officer confirmation. Atomic creation, current permissions, stale-source
checks and a unique request-position receipt prevent duplicate or partial work.
Changed source is flagged on the receipt and work contribution; no silent updates.
See [behavior and constraints](DOCUMENT_UNDERSTANDING.md).

The owner authorized #590 after #589. The existing hourly conditional merge task
now handles #588 → #589 → #590 with fresh full checks and successful deployment
between releases; it leaves this fourth increment draft. #588 passed all five CI
checks at `aadf608` and merged as `c1573bb` on November 6. Its guarded deployment
[42223684442](https://github.com/jongsky25/css-is/actions/runs/42223684442) is still
running verification, not yet deployed. Main ruleset 26274179 was rechecked active
with Required checks, strict update policy, resolved threads and no bypasses.
#589 was retargeted to main and updated to `af7abd7`; fresh CI
[42224013371](https://github.com/jongsky25/css-is/actions/runs/42224013371) is running.
#590 is ready and queued after #589, not merged. Do not treat the old #589 checks
as acceptance for its updated branch. Preserve/reconcile this draft after #590
merges; no fourth production merge is authorized. The relay still requires manual
activation in the existing Docs/travel Apps Script deployment.

Final targeted validation: 19 tests passed, including real session/CSRF routes,
a 390×844 no-script browser submission, concurrent duplicate retry, access loss,
invalid fields, source changes and audit rollback. The broader request/review/
work/document-route/release regression run passed 300 tests with no failures or
skips. Existing Starlette/httpx deprecation warning only. The final 19 targeted
tests include later concurrency/access and work-source-link coverage. Release
metadata (10.01), compilation and whitespace checks passed. No shared
preview or production deployment of this draft. Next: inspect the draft PR’s exact-head full CI before a later release.

### Previous increment handoff

**November 6, 2026: saved request-review corrections, candidate 10.00.**
Branch `feat/document-understanding-review`, based on #589 head `6f44ff9`, adds
post-registration correction of requests and focus areas for authorized staff on
active incoming records. An additive history table preserves original intake and
subsequent snapshots with reviewer, time and reason; edits require individual and
overall confirmation. Saves use document revision checks, audit and reconciliation,
without changing assignments, internal instructions or document-wide deadlines.
History inherits current document access and is paginated. See
[behavior and constraints](DOCUMENT_UNDERSTANDING.md).

The owner explicitly queued #589 to merge when ready, after #588. The existing
hourly conditional task now handles both in order, requiring successful current
checks and deployment between releases. Both PRs' metadata and dependency audits
pass; full test orders are still running at this handoff. GitHub auto-merge is
disabled, so the task performs a normal checked merge. This new 10.00 increment
remains a separate draft and is not authorized for production merge. Retarget it
to main after #589 merges. Drive relay activation remains a manual Apps Script
editor step; no activation or deployment is claimed here.

Verification: 194 focused review/history/parser/intake/registration/lifecycle/route
and browser tests passed without failures/skips. Phone-width correction and history
were visually inspected. Final focused reruns passed all 5 route/browser tests and all 26 review/history
tests, including review-page wording and the ready-to-release state guard. Metadata, lock-input, evaluation-contract,
JavaScript syntax and diff checks passed. Existing Starlette/httpx deprecation
warning remains. Initial browser harness failures were corrected to follow the
real POST redirect inside TestClient rather than escaping the isolated fake host;
no application redirect bypass was introduced. Full CI remains required.


**November 6, 2026: next OCR increment, candidate 9.99.**
The owner requested merging #588 when ready and proceeding to the next increment.
Draft [PR #589](https://github.com/jongsky25/css-is/pull/589) contains the next increment.
An hourly conditional task is enabled to finish #588 after all gates pass, verify
its deployment, retarget #589 to main, and stop after completion or a user-only
blocker. The subsequent owner instruction authorizes #589 after #588 and all gates.
Branch `feat/document-request-details`, based on #588 head `aadf608`, prepares
literal deliverable, named recipient, explicit deadline and submission instruction
suggestions. Each suggested detail shows source evidence. Relative/ambiguous dates
stay blank; neighboring explicit requests retain separate details. No new schema,
dependency, assignment or external provider is introduced in this increment.
See [extraction boundaries](DOCUMENT_UNDERSTANDING.md).

Verification: 167 focused parser/reader/OCR/intake/registration/route/browser tests
passed. After the final date-alternative safeguard, all 53 understanding tests
passed. Browser coverage includes review-before-confirmation, stored structured
details and no accidental promotion of a request deadline to the document-wide
deadline. A focus-suggestion rendering regression caught during browser testing
was corrected before the successful 167-test run. Version 9.99 metadata, JS
syntax and diff checks passed. Full CI is required on the final review head.

Release status: #588 remains open pending both full test orders; its repaired
built-image dependency audit and metadata gates pass. GitHub auto-merge is disabled
for this repository. User authorization permits #588 to merge once all gates pass;
it does not authorize bypassing checks. The subsequent owner instruction also
authorizes #589 after #588; candidate 10.00 remains a separate draft. The Drive relay update remains
necessary and no connected Apps Script deployment capability is available.


**November 6, 2026: incoming document understanding implemented, candidate 9.98.**
Branch `feat/document-understanding`, based on main `63f8c4e`. User authorized the
recommended first release. Local PDF and Drive intake now support five individually
confirmed sender requests, reviewed deliverables/deadlines/submission details,
source evidence and primary/secondary controlled focus tags. A new additive table
stores the reviewed intake snapshot atomically with registration. No assignment or
routing change is created by this feature. See
[behavior, activation and limits](DOCUMENT_UNDERSTANDING.md).

Verification: 202 focused reader/OCR/intake/registration/route/relay/browser/lifecycle
and workspace tests passed without failures/skips. Subsequent extractor safeguards
passed all 22 understanding tests; all 7 registration browser tests passed again
after the final wording adjustment.
Phone-width screenshot inspected; literal hostile text stays text. Locked setup,
doctor, version 9.98 metadata, dependency-lock inputs, vendored integrity, evaluation
contract, JavaScript syntax and diff checks passed. Existing Starlette/httpx
deprecation warning remains. Full normal/shuffled CI and dependency audit are still
required. No production application, relay or preview deployment performed.

User authorized merging PR #588 when ready on November 6. Its initial dependency
audit found CVE-2026-49272 in OAuthLib 4.0.0; the branch pins fixed 4.0.1 and
regenerates runtime/test locks without unrelated upgrades. Recheck complete CI
on the repaired head before merging. The authorized release must include a
new version of the existing Docs/travel relay for Drive request analysis. Older
relays retain manual entry with an explicit unavailable notice. Local PDF analysis
works without that relay update. This first release uses conservative English
phrase rules; structured output/deadline details are reviewer-entered, focus
vocabulary is code-maintained, and real office scan accuracy needs acceptance
sampling. Saved snapshots have no post-registration editing in this release.


**November 5, 2026: Paskong Pinoy implemented, candidate 9.96.** User instructed
execution of the recommended Christmas replacement. Branch `feat/paskong-pinoy-theme`
contains original optimized capiz artwork, Christmas-only responsive styling,
matching light strands and a green/gold companion setting. Nonblank saved greetings,
existing companion controls and other seasons are preserved. No schema change.
[Real application screenshots and handoff](design/christmas-replacement/IMPLEMENTATION.md).

Verification: 40 focused appearance/browser/seasonal/companion tests passed without
failures/skips; after the final artwork crop adjustment, all 3 affected browser
layout/opt-out/companion tests passed again. Phone/desktop screenshots inspected.
A mobile cascade defect discovered visually was fixed and covered by a stacking
assertion. Eight new text/background contrast pairs exceed 4.5:1. Locked Python
setup/doctor, metadata, JavaScript syntax, SVG and diff checks passed. Existing
Starlette/httpx deprecation warning remains. Full normal/shuffled CI and dependency
checks remain required; no production release or shared-preview publication occurred.
Next: review the draft PR and real-page screenshots; verify current CI before any
separately authorized release. The original concept study below is historical.


**November 5, 2026: Christmas replacement mockups.** User requested stronger
festive designs informed by external resources. Reviewed existing seasonal CSS,
artwork and seasonal/companion desktop screenshots; consulted parol and Giant
Lantern Festival references plus Balsam Hill decorating guidance. Created an
original three-direction desktop/phone concept board and
[design handoff](design/christmas-replacement/README.md) on
`design/christmas-replacement-mockups-2026-11-05`, based on main `75a7eb4`.
Recommended direction: Paskong Pinoy; alternatives: Christmas at Home and Festival
of Lights. Board is AI-generated design exploration, not implemented UI or a
responsive test result. Visually inspected the rendered board; local artifact/link
and diff checks passed. No application code, release metadata, live appearance,
shared preview or deployment changes. Next: user selects/refines the direction
before application integration. Existing unrelated next actions remain below.


**November 5, 2026: System Health performance diagnostics prepared.**
Owner requested the next diagnostic step after a 4.5-second reading and a later
screenshot showing 1.6 seconds, no errors, 103 requests/five minutes and one active
request. Candidate 9.95 on `feat/system-health-timings` adds admin-only slow-route
and fixed-operation timing tables, bounded in-memory samples and safe framework
route labels. See [measurement behavior and verification](SYSTEM_HEALTH_TIMINGS.md).
Initial focused run: 98 passed; final shuffled run: 99 passed, no failures/skips.
Synthetic slow-audit attribution works; production root cause remains unconfirmed.
No production deployment/configuration/data changed. Next: finish exact-head CI
and obtain explicit release authorization before collecting live measurements.

**November 5, 2026: registration-question permission repair, candidate 9.94.**
Branch: `fix/registration-question-team-permissions`. User requested the fix and
merge when ready. All five registration-question writes now supply the database
connection to the shared activity authority check, matching the Manage page's
section/team access. This prevents authorized non-creator managers from being
redirected to the participant page before saving. No schema change.

Verification: 90 focused team-scope, registration-question and event-link tests
passed with no skips. The new 25-case HTTP matrix first reproduced all five
same-team-manager failures against unchanged handlers (20 other cases passed),
then passed with the fix. It covers persistence/redirects, presets, edits,
removal, ordering, admin access and rejection without mutation for another team,
a same-team viewer and an unlinked manager. Release metadata, lock inputs,
vendor integrity, evaluation contract, compilation and diff checks passed.
Next: require complete normal/shuffled CI, dependency audit and current PR checks
on the actual review head before merging. Merge is authorized and triggers the
existing guarded production workflow, including fresh backup/version gates;
no bypass or manual live-data edit is authorized by this repair.


**November 4, 2026: learned-rule repairs implemented, candidate 9.93.**
Branch: `feat/learned-rules-repair`. Restores the encoding tour, separates
calendar-month answers from rolling 30-day answers, adds the six reviewed
phrases, and prevents vague, conflicting or team-scoped fuzzy matches from
selecting unrelated personal answers. Migration is transactional and one-time;
only unchanged enabled system seeds are repaired. Edited/paused/manual rules
and existing patterns remain authoritative and may need manual review.
See [assessment](LEARNED_RULES_REVIEW_2026_11_04.md) for evidence and deferred work.

Verification: 184 focused tests passed normally and in shuffled order (seed
311); includes migration rollback/idempotency, month/year/leap boundaries,
answer routing and encoding help. All 447 offline AI tests and the evaluation evidence gate passed on local
implementation commit `b45baef`; normal/shuffled JUnit gates passed without
failures or skips. The following commit changes only this status record.
Metadata, contract, lock-input, vendor-integrity and diff checks passed. Full release CI remains required. Next: review the saved PR and
its CI; no production deployment or live-rule mutation has been performed.
Candidate-console recency/classification changes remain deferred.


**November 4, 2026: learned rules assessed, read-only.**
See [learned rules review](LEARNED_RULES_REVIEW_2026_11_04.md), saved on
`docs/learned-rules-review-2026-11-04`. Live FAQ: 57 enabled seed rules,
six lifetime hits, 27 retained-history candidates. Visible October 5–November 4
routing sample: 14 successes, one rule-served. Priorities are unavailable
encoding-help target, wellness navigation/balance ambiguity, calendar-month
semantics, then a small tested phrase set. No live rule or setting was changed.
The preceding UX implementation PR #581 merged as `d93eb737` after complete
CI and avatar acceptance passed; deployment availability remains unverified
in this assessment. Implementation of learned-rule changes remains a next task.


**November 4, 2026: UX coverage and wellness filing implementation.**
User authorized the proposed improvements. Candidate 9.92 on
`feat/ux-coverage-wellness` includes complete retained-event date-range reads,
version filtering on dashboard/export/AI analysis, requested/observed coverage
and retention caveats, and a separately capped 200-event export appendix.
Wellness filing shares read-only preflight rules with authoritative creation,
explains unavailable slots on touch/keyboard, preserves entries and directs
focus to invalid fields. Preflight attempts do not count as form submissions.
Synthetic phone flow covers overlap rejection, network failure/retry and one
successful filing. No production configuration/data or deployment changed.
See [implementation notes](UX_COVERAGE_WELLNESS.md) for checks and limitations.
Next: review the branch and its full CI results; production release is separate.


**November 4, 2026: requested UX review completed.** See
[UX evidence and recommendations](UX_REVIEW_2026_11_04.md). Live 9.91 export
succeeded, but the requested 30-day window is truncated to 5,000 events from
October 27–November 4 (45 users, 357 sessions). Priorities: complete-period
reporting, wellness time selection/validation, version-specific filing error
investigation and check-in search discovery. Analysis only; no application,
deployment or configuration changes. Saved on `docs/ux-review-2026-11-04`.
Earlier Telegram operational instructions below remain separate from this review.

**November 4, 2026 (Asia/Manila): production testing replaces isolated pilot.**
Owner explicitly cancelled the isolated pilot and requested production testing
with @blhsd_bot, reporting Telegram has not been launched. Follow the
[production test/release plan](TELEGRAM_PRODUCTION_TEST_PLAN.md). This supersedes
prior production deferrals and pilot-restoration/password/sender prerequisites.
No webhook redirect or secret copy/rotation is needed. The isolated Space stays
unpublished/off. Prepare PR #572 release through fresh exact-head CI, current
main/rules/reviews, canonical full verification and fresh backup/version gates;
then verify actual deployed source/version/health/diagnostics. Initial personal
checks use the owner's existing link/menu/status/calendar reads. Subsequent
feature activation/consent scope and actual receipt remain to be established.

Fresh production: RUNNING/CPU Basic, login **9.62**, health 200/ok; writable
bucket mount `/data` and CSS_PERSIST_DIR verified. Existing inbound/delivery/link/
calendar_read variables are on. No production configuration or record changed.
Inspected review head `d7ab3c6` has avatar/metadata/dependencies passing; full
normal/shuffled checks are still running. New documentation save requires its
own checks before merge; prior results cannot certify it. Main is `625c60f`.
No merge/deploy or personal acceptance has yet occurred. Earlier preflight
blockers below are retained as history, not prerequisites for this new path.

**November 4, 2026 (Asia/Manila): stage-2 reuse preflight resumed.**
Owner selected **@blhsd_bot** and configured cloud
`OFFICE_TELEGRAM_PILOT_BOT_TOKEN`. Fresh managed readiness reports this binding
and `HF_TOKEN` ready, current observations and enforced unrestricted HTTP policy.
`getMe` confirms the expected bot. `getWebhookInfo` reports the existing
production callback, zero pending updates, no last delivery error and allowed
updates `message`, `callback_query`, `my_chat_member`, `chat_member`.
No webhook mutation, polling/getUpdates, dropped updates or real message occurred.
The repository has no polling consumer; external consumers are not established
by this source inspection. The production registration remains intact.

**Concrete blockers:** the existing webhook secret is not readable through
Telegram, so restoration must be possible through the owner's secure store
before redirecting this bot. The protected pilot currently has only
`CSS_SESSION_SECRET` and `CSS_TELEGRAM_WEBHOOK_SECRET`; password, sender allowlist
and bot-token host secret names are absent. Do not extract production credentials.
Owner confirmed the restoration secret is unavailable or uncertain and that
password/sender setup is still needed. No repeated stage-2 authorization is required. Next: resolve these setup facts,
securely configure the four distinct test passwords and nominated sender IDs,
complete secret-name/configuration checks, then publish the paused protected pilot
and follow the runbook's build/auth/reachability checks before any redirect.
All hosted acceptance remains Pending; production/stage 3 remains deferred.

Fresh GitHub read/write access is verified. Starting local/remote/PR head
`6dd70e8fedc5d699b0568c66b6b43c15c4c2cf0e` matches and the tree was clean.
Main remains `625c60f2fc91ddf98519a9084a5c4217fd1f2e56` (9.62).
Exact-head [CI 41749159550](https://github.com/jongsky25/css-is/actions/runs/41749159550)
and [avatar 41749159725](https://github.com/jongsky25/css-is/actions/runs/41749159725)
completed successfully, including normal/shuffled, dependency, metadata and
aggregate gates. A fresh network-free bundle dry run passed: **1,029 files**,
version **9.91**, source `6dd70e8`. These green checks certify that inspected head;
this subsequent documentation save requires its own exact-head checks before
publication. No application-suite rerun is needed for these documentation edits.

Pilot metadata remains protected/private-source Docker, requested CPU Basic,
`NO_APP_FILE`, Space commit `e2d291524f61103636baeb65b68ec82185c9556b`, batch off.
No upload, target secret mutation, shared-preview change or production action
was performed during this preflight.

**November 4, 2026 (Asia/Manila): reuse the existing bot.** Owner explicitly
selected reuse; a new bot is no longer required. Follow the updated
[reuse preflight](TELEGRAM_PILOT_OPERATOR.md#existing-bot-reuse--november-4-2026-asiamanila).
Cloud readiness currently exposes only `HF_TOKEN`; expected bot @username and
`OFFICE_TELEGRAM_PILOT_BOT_TOKEN` are missing. Requested only the username in chat
and secure token configuration. No provider call, registration change, pilot
upload or production change occurred. Password/participant setup and actual
hosted acceptance remain pending. Earlier dedicated/new-bot requirements below
are superseded by this owner decision.

Fresh GitHub checks: review/local head `3d7321d5eee451b69012da63a61081bdb0c4b10e`
matched; main remained `625c60f2fc91ddf98519a9084a5c4217fd1f2e56`.
[CI 41663290885](https://github.com/jongsky25/css-is/actions/runs/41663290885)
completed successfully: normal, shuffled, release metadata, dependency audit and
Required checks all passed. [Avatar 41663294365](https://github.com/jongsky25/css-is/actions/runs/41663294365)
completed successfully. These results certify that tooling commit, not the later
documentation commit saving this decision; recheck the eventual published head.


**Stage 2 authorized and prepared — November 3, 2026.** Owner instructed “do
stage 2”, authorizing the saved isolated pilot scope. Production/stage 3 remains
deferred. [Operator runbook](TELEGRAM_PILOT_OPERATOR.md) records exact credentials,
publication/registration procedure, fixtures, acceptance and remaining limits.

Created only `equityinhealth/office-connect-telegram-pilot`, protected Docker /
CPU Basic: API `visibility=protected`, `private=true`, expected app origin;
anonymous source README returns 401. Empty creation commit `e2d291524f61103636baeb65b68ec82185c9556b`
reports NO_APP_FILE. New session/webhook secret names exist and batch is `off`.
No bundle upload, registration, real message, shared-preview change or production
change has occurred. Dedicated bot cloud binding and test passwords/participants
are not configured; owner setup questions are pending. Never obtain these values
from production or ask for secrets in chat.

Added separate test-only launcher/publisher/native fixture seed. They preserve
the production runtime and version 9.91. Publisher fixes the exact protected
target, requires a clean source and secret-name presence, defaults to dry-run,
and emits source/version/per-file SHA-256 manifest. Launcher precreates a fresh
synthetic DB, clears inherited providers/persistence, disables schedulers/direct
sends and limits intake to authenticated allowed private senders. Pre-boot updates
are ignored after a disposable reset. Signed-in fixture index and PILOT banner
support actual phone testing. It is not a persistent recovery environment or an
OS-level sandbox. Specialized native-review/fault cases still need source setup
or explicitly labelled local evidence; all hosted checklist cases remain Pending.

Final local regression group: **101 passed** in 37.74s, no failures/errors/skips.
Seed-311 shuffled pilot group: **14 passed**, clean JUnit (groups overlap).
Includes staged actual app/390×844 no-script sign-in, linking via message-visible
codes, calendar/menu and duplicate handling; secret/body/allowlist/stale-update
fences; native fixture roles/ownership/restricted-source checks and inherited
provider/persistence isolation; existing preview, webhook/bot and release/bundle
regressions. Test providers are synthetic. Existing Starlette/httpx warning only.
Early fixture runs exposed a missing scratch parent, native comment ID return type
and the test runner's fixed clock versus the subprocess real clock; corrected
without changing application behavior or weakening timestamp rejection.
Release metadata, lock inputs, AI contract, compilation and whitespace passed;
local Markdown links checked before save. Dry-run stages 1,029 code-only files.
Fresh full exact-head CI/avatar gates remain required for this tooling save;
final results belong in PR #572 without another source-only evidence push.

Next: save/verify final-head CI, obtain dedicated bot credential through supported
cloud secrets and passwords/allowlisted participant setup, then publish the paused
protected pilot, verify actual build/isolation, register only the test bot and
execute owner phone batch A. Continue approved B–F and lifecycle cases only with
recorded evidence; stage 2 cannot close until actual receipt and owner acceptance.
No further approval of this already-authorized test scope is needed. Stage 3 still
requires explicit production release/selected activation and canonical gates.


**Finishing session — November 3, 2026:** optional features remain frozen.
Inspected head `edcc4375c5dfa044251726ab1ba8a968f9cc2e8c` (9.91) matches remote
and draft PR #572; actual main `625c60f2fc91ddf98519a9084a5c4217fd1f2e56` (9.62)
is already an ancestor. No reconciliation/runtime fix was needed at inspection.
[CI 41637847706](https://github.com/jongsky25/css-is/actions/runs/41637847706):
normal and seed-311 shuffled suites each **10,538 passed**, zero failures/skips;
both JUnit and **447-case offline AI gates passed**. Metadata, dependency/container
audit and aggregate Required checks passed. [Avatar 41637847714](https://github.com/jongsky25/css-is/actions/runs/41637847714)
passed: **137 functional tests**, clean JUnit and rig/contact-sheet steps. These results
belong only to `edcc437`, not the later documentation commit containing this note.

Fresh API reads confirm active main ruleset 26274179, no bypass actors, required
PR/resolved threads, zero required approvals, strict up-to-date required check
`verification / Required checks` (Actions 15368), and deletion/force-push blocks.
PR reviews and review threads are empty; no approval is implied. GitHub connector
and shell fetch/API access work. Runtime reports enforced unrestricted HTTP;
configured `HF_TOKEN` readiness is not proof of a pilot-target permission.

Prepared [the concrete stage-2 plan](TELEGRAM_STAGE2_PILOT_PLAN.md): proposed
separate HF target/test bot, visibility/reachability decision, test-only isolation
prerequisites, account/fixture matrix, exact switch/consent batches, evidence,
pause and release gates. All live checklist cases remain Pending. The dedicated
launcher/bundle is not yet implemented and needs local verification before
publication review. Read-only HF identity reports the intended owner and Pro;
HF documents protected visibility (private source/public app) as included. That
is the preferred pilot profile. Proposed target lookup returned 404 (not proof
of availability/create permission); shared preview is untouched, private/Docker,
SLEEPING at Space commit `d98f59e`. No purchase is needed by the proposal.
No application behavior/version,
provider registration, hosting configuration, real message or deployment changed.

Next: finish checking CI on this save's exact final head, record final run/job
results in PR #572 (avoiding another evidence-only source push), and freeze that
candidate. Stage 1 is complete only when its full normal/shuffled/JUnit/AI,
metadata/dependencies/Required checks and avatar acceptance are green. Then
resolve the plan's target/visibility and participant/secret prerequisites before
requesting publication/activation/message approval. Stage 2 execution and stage 3
production release remain deferred. Documentation-only validation: local links,
flag/scope inventory and whitespace; no local application-suite claim.


**Latest owner direction — finish the current batch:** feature additions are
frozen. Use the [three-stage finishing handoff](TELEGRAM_FINISHING_HANDOFF.md):
(1) finish exact-head CI/fixes, (2) prepare and perform an explicitly approved
test pilot/personal acceptance, (3) perform only an explicitly approved production
release/selected activation through canonical gates. Publication, activation, real
messages and main merge are still deferred until that scoped approval. This
supersedes earlier next-feature recommendations and mobile startup prompts.


Standalone avatar CI repair #580 is merged in actual main `625c60f` (9.62) and
has been incorporated into this review branch with released history preserved.
Previous feature head `585a9cb` passed avatar acceptance; its full CI found a
maximum-origin menu overflow (4121 UTF-16 units). This increment repairs menu and
status wording while retaining all commands, feature labels and permissions.
Inspect fresh exact-head complete CI before any promotion. For a fresh phone
session, use the [Telegram mobile handoff](TELEGRAM_MOBILE_HANDOFF.md).

**Current Telegram feature work — November 3, 2026:** continue draft
[PR #572](https://github.com/jongsky25/css-is/pull/572), branch
`feat/telegram-private-work-lookup`, candidate **9.91**. The latest addition is
[own supplies submission](TELEGRAM_SUPPLY_SUBMISSION.md), following
[guided own supplies drafts](TELEGRAM_SUPPLY_DRAFTS.md), following
[own-message edit shortcuts](TELEGRAM_COMMENT_EDITING.md), following
[inbox acknowledgement shortcuts](TELEGRAM_UPDATE_READ.md), following
[inbox/follow discussion navigation](TELEGRAM_DISCUSSION_NAVIGATION.md), following
[discussion browsing](TELEGRAM_DISCUSSION_BROWSING.md), following
[reply shortcuts from discussion views](TELEGRAM_REPLY_SHORTCUTS.md), following
[selected discussion thread/message reading](TELEGRAM_DISCUSSION_READING.md), following
[exact-thread discussion text search](TELEGRAM_DISCUSSION_SEARCH.md), following
[my followed discussions lookup](TELEGRAM_FOLLOWED_DISCUSSIONS.md), following
[own discussion following](TELEGRAM_DISCUSSION_FOLLOWING.md), following
[explicit own-notice read acknowledgement](TELEGRAM_UPDATE_READ.md), following the
[private discussion inbox](TELEGRAM_DISCUSSION_INBOX.md), following colleague mentions, author-owned comment editing, replies and comment posting, dependency management, blocker recording/clearing and lookup, review queue, cancellation and task reopening/reassignment,
initial assignment, submitted-task review, deadline changes and guided proposals. Freeze optional features; finish current-head CI and the agreed acceptance plan.
Deployment, preview publication, activation and personal/live testing remain
explicitly deferred. Monitoring follow-ups below remain separately tracked and
are not the active Telegram task. See the latest evidence at the end of this file.


## Preserved standalone CI preparation notes

**Standalone avatar CI repair — November 3, 2026.** Candidate 9.62 on
`fix/avatar-ci-standalone`, based on main `25fe812` (9.61), contains only browser
acceptance provisioning/diagnostics and required version/cache/changelog metadata.
It includes no unpublished Telegram feature code and does not modify PR #572's
branch. The same browser source/1 GiB configuration passed 137 interaction/frame
tests, 432 rig cases and six contact sheets on Telegram head `e7bea14` in
[run 41607212977](https://github.com/jongsky25/css-is/actions/runs/41607212977);
that earlier result is not acceptance for this standalone candidate.
Next: inspect this candidate's complete exact-head CI and avatar acceptance before
merge. Main merge triggers the existing gated production deployment. Preserve
all gates. Telegram can continue independently, then update from main and retain
the released 9.62 history; expected coordination concerns release/status metadata,
not Telegram runtime code. Do not merge PR #572 as part of this repair.

## Preserved seasonal preparation notes

Main companion refinements #579 are merged at `25fe812` (9.61). The following incoming notes are preserved as historical preparation; Telegram publication remains deferred.


**Christmas companion release preparation — November 2, 2026.** Owner requested
the next preparation/verification step. Candidate 9.61 on
`feat/christmas-companion-refinements`, based on main `adb83b4` (9.60), with
synchronized version/changelogs/cache. The accepted build scope is unchanged from
preview source `a9441df`. Earlier focused appearance/wardrobe/care/audio checks
passed (132), final refinement checks passed (4), opt-in geometry/resize/chase
passed (5), preview bundle passed (3); groups overlap, not full release CI.
Next: open a draft release PR, observe full normal/shuffled/dependency/metadata/
avatar/aggregate checks on its exact final head and resolve failures without
bypassing gates. Final evidence belongs in the PR to avoid a source-only status
commit restarting the full run. No merge, auto-merge or production deployment is
authorized by this preparation step. Telegram `af51001` (9.79) is untouched;
coordinate companion-first release and then reconcile its shared release/status
history. If main advances first, update/reconcile and rerun required checks.

**Christmas companion candidate published for review — November 2, 2026.**
Source `a9441df` on `feat/christmas-companion-refinements` is RUNNING on the
existing private CPU Basic preview, Space commit `d98f59e4aa973dfba99c67e1a0a5b7c17eb90cb2`.
Manifest matches; authorized health/login and new assets return 200; preview
banner/header present; sampled new assets match source SHA-256. Anonymous
health/login return 404. Password unchanged; hosted signed-in phone review pending.
[Review images, checks and build handoff](CHRISTMAS_COMPANION_BUILD.md).
Next: owner sets/names a synthetic companion in Profile if needed, chooses Follow
seasonal appearance and a Christmas outfit in Appearance, then reviews the private
view. Production stays 9.60; no release number or Telegram code was changed.
Release preparation/full CI and merge-order reconciliation follow preview feedback.

**Christmas companion refinement candidate — November 2, 2026.** Owner requested
implementation of the plan while preserving ongoing Telegram work. Separate branch
`feat/christmas-companion-refinements`, based on main `adb83b4` (9.60): five
Christmas outfits, season-grouped actor-aware gallery/mismatch help, full-width
centred companion panel, separate tree-free courtyard and controls below scenery.
[Build handoff and synthetic review images](CHRISTMAS_COMPANION_BUILD.md).
Broader targeted group 132 passed; final refinement group 4 passed; opt-in geometry/
resize/chase 5 passed; staged preview bundle 3 passed. No failures/skips in final
reports; JUnit gates passed. Release metadata/dependencies/Telegram runtime untouched.
Compared Telegram `af51001`: no source-path overlap; only this shared status file
overlaps after documentation. Save candidate, coordinate/verify shared preview,
then collect phone review. No production merge/deploy or live settings change.
Full release CI/version reconciliation remain required before promotion.



Main now includes merged PR #578 at `adb83b4` (code version 9.60). The notes
below retain its earlier preparation history; Telegram publication remains deferred.

**Seasonal release PR opened — November 1, 2026.**
[Draft PR #578](https://github.com/jongsky25/css-is/pull/578) prepares 9.60.
Owner accepted the richer preview design and requested checks/release preparation;
production approval remains pending. Local release/appearance/preview group:
67 passed in 44.60s, no failures/skips. Metadata, lock-input and AI contract checks
passed. Required CI is running on the PR; exact final-head status must be read
from GitHub before claiming release readiness. Do not enable auto-merge.
Post-metadata merge-tree simulation against Telegram `cb192da` confirms conflicts
only in CHANGELOG.md, version.py, static/js/sw.js and docs/SETUP_STATUS.md.
These are release history/cache/status reconciliation, with no seasonal/Telegram
runtime source conflict observed. Proposed order remains seasonal first; if main
advances, update/reconcile and rerun all required checks. Keep the accepted preview
at `f4438aa` while CI runs; no republish or production change is needed.
Next: inspect full exact-head normal/shuffled/dependency/metadata/aggregate results,
resolve failures if any, and ask for explicit merge/deployment approval only once
the candidate passes. Final CI evidence belongs in PR #578 to avoid restarting
the verified source commit solely to record check results.

**Seasonal release preparation authorized — November 1, 2026.** Owner accepted
the richer design and requested release preparation/PR/checks, with merge and
production deployment explicitly left for final approval. Candidate 9.60 on
`feat/seasonal-theme-design`, based on current main `a7b9b38` (9.59).
Proposed order: seasonal first while Telegram continues independently at candidate
9.77/head `cb192da`. This is not a lock on the other thread: if main advances,
refresh/reconcile versions and repeat required checks before release. Initial
merge-tree simulation against Telegram found only the shared status-document
conflict. Metadata/cache/changelog now synchronized for seasonal 9.60; final
metadata adds the expected shared release-file reconciliation work.
Phone design acceptance applies to preview source `f4438aa`; release metadata is
the only subsequent application-facing preparation change. No feature activation,
schedule installation, preview replacement, merge or production deployment.
Next: open the release PR and observe complete normal/shuffled, dependency/container,
metadata and aggregate CI on its exact candidate head; fix failures without bypass.

**Richer seasonal design revision — November 1, 2026.** Owner requested stronger
festivities after the first preview. Added fuller Christmas tree/parol/gift artwork,
garlands, New Year fireworks/skyline/year display and bunting, decorated companion
settings, gold Home card details and festive footers. Phone hero artwork now stays
visible. Sound remains deferred; accessibility controls retained. Initial focused
group 19 passed; final seasonal group after refinements 13 passed, no failures/skips,
JUnit gate passed. [Screenshots and implementation notes](SEASONAL_THEME_IMPLEMENTATION.md).
Published source `f4438aaf361e527bb73747f87fb3ed9b1084dae9` to the existing
private preview; Space commit `62e72b31bec9cfa0c1d26c9a7e683278dab6b35f`
is RUNNING. Authorized health/login and new festive assets return 200; login has
PREVIEW banner. This replaces our original seasonal preview. Password unchanged;
phone review pending. Next: owner reloads/signs in, enables artwork and reviews
both richer themes. No production release, merge or Telegram publication.

**Seasonal private preview published — November 1, 2026.**
Owner requested publication. Source `5f6a18c2f5171dc17e6ee7462db2a8e77fe9ac64`
is RUNNING on the existing private CPU Basic preview; Space commit
`d5ed25c6bc88f4b7e194ca5c8ed8b463135b3071`. Remote manifest matches; authorized
health/login and seasonal assets return 200, login has PREVIEW banner/header;
anonymous health/login return 404. Isolated preview-bundle tests: 3 passed,
JUnit gate passed with zero failures/skips. Existing password secret unchanged;
no hosted app sign-in is claimed because the password is unavailable here.
The replaced preview was old collaboration source `f03125c2`; Telegram's latest
handoff explicitly defers preview publication. No Telegram build was overwritten.
[Phone review instructions and evidence](SEASONAL_THEME_IMPLEMENTATION.md).
Next: owner reviews Christmas/New Year on phone, then resolve feedback and reconcile
release order with Telegram. Shared preview now holds the seasonal candidate;
serialize future publishes. No production merge/deployment or version change.

**Seasonal application integration candidate — November 1, 2026.**
`feat/seasonal-theme-design` now implements Christmas/New Year palettes and parol
scenes, Home countdown to a validated target year in Asia/Manila, static midnight
greeting, optional bounded effects and generalized Appearance controls. No sound.
[Implementation, real-page screenshots and coordination handoff](SEASONAL_THEME_IMPLEMENTATION.md).
Existing appearance checks: 22 passed; combined checks: 34 passed; expanded seasonal
checks: 13 passed (overlapping groups), zero failures/skips, JUnit gates pass.
Final focused browser/new-season run after the admin-copy change: 16 passed,
zero failures/skips; JUnit gate passed.
No event published, Telegram message, preview overwrite, PR, merge or deployment.
Version metadata is intentionally deferred until release order with Telegram is
known; full required CI/release checks and hosted phone acceptance remain pending.
Latest compared Telegram branch head: `6a83c07`; only this status file overlaps by
changed path. Next: coordinate the shared preview slot and review on phone, then
refresh both feature branches and validate the eventual combined release.

**Seasonal build started in isolation — November 1, 2026.**
Branch `feat/seasonal-theme-design` starts from main `a7b9b38` in a separate
worktree. [Interactive mockups, screenshots and merge-coordination notes](design/seasonal/README.md)
cover Christmas/New Year Home, light/dark, a working form and simulated midnight.
32 browser layout combinations, draft retention and countdown transition/reset
passed. No application/runtime tests, integration, preview, release metadata,
Telegram messages, merge or deployment. Open Telegram draft PR #572 remains
independent; the current shared changed path is this status document only.
Next: refresh both branches, then integrate dedicated seasonal assets/tokens and
the configured server-synchronized countdown from
[the build handoff](SEASONAL_THEME_BUILD_HANDOFF.md). Sound remains deferred.

**Monitoring release deployed; automatic trigger and phone receipt pending — November 1, 2026.**

[PR #575](https://github.com/jongsky25/css-is/pull/575) merged as
`c81b235da0745dddf0e388c05b8496ea61532fb9`, release **9.58**.
All PR checks and the production normal/shuffled suites, dependency audit,
metadata and aggregate gate passed. The existing backup/version gates and
deployment also passed in [run 41273309243](https://github.com/jongsky25/css-is/actions/runs/41273309243).

Authenticated post-deploy observations confirm version 9.58/commit c81b235 and
the unchanged acknowledged historical audit incident: operational audit ok,
acknowledged=true, checkpoint_changed=false, raw_ok=false, through_id=9452.
Live probes in [run 41273427503](https://github.com/jongsky25/css-is/actions/runs/41273427503)
attempt 2 returned **uptime=true, backup=true, audit=true, monitor=true** in both
observations. No extra notification was created on this retry.

The initial marked delivery test succeeded: bot-created
[issue #576](https://github.com/jongsky25/css-is/issues/576) is assigned to
`jongsky25`. GitHub accepted the issue/assignment; phone receipt has not been
confirmed. An asynchronous receipt question is pending.

**Automatic coverage is not yet verified.** No event=schedule execution has
been observed. The cron is saved on main, but source/manual runs alone do not
prove continuous monitoring. A conditional owner check of the workflow's
Enable workflow button is now resolved: the owner's screenshot shows Disable
workflow, and the API confirms state=active. Command access has recovered.
On November 1 at 06:15:58 UTC the agent refreshed scheduling registration by
disabling and immediately re-enabling workflow 403282831; its final state is
active. No application code, deployment or data was changed by that refresh.

A normal manual [run 41280398437](https://github.com/jongsky25/css-is/actions/runs/41280398437)
then passed with uptime, backup, audit and monitor all true in both observations,
and no alert transitions. This is a workflow_dispatch run, not evidence of an
automatic scheduled execution. The owner has no further Enable button to find.

Investigation at 06:49–06:55 UTC confirmed the workflow is active, the repository
is public/non-fork/non-archived with default branch main, and the exact cron source
is on main. No schedule-triggered runs exist. GitHub Status reports no current
incident. Reading repository-wide Actions policy is denied (403), although manual
Actions execute successfully. The root cause remains unconfirmed; do not call the
original valid range/step expression a syntax error.

A review candidate on `fix/monitor-schedule-registration` (9.59) replaces the
range/step expression with equivalent explicit minutes to prompt source-based
schedule registration. This is a repair attempt, not proof of a GitHub defect or
an established fix. Full release checks and production promotion are required
before it can affect scheduling on main. Existing alert logic and credential
scope are unchanged.

Candidate saved as [PR #577](https://github.com/jongsky25/css-is/pull/577).
All 37 isolated monitor tests passed without skips/failures; the release metadata,
JUnit, documentation-link and diff checks passed. Full required CI is running.
Production promotion requires owner approval because merging restarts the live
app through the existing gated deployment; this investigation did not itself
authorize a new production release. No workflow gates are bypassed.

Next: obtain release approval, complete the candidate checks and promotion,
then observe a real scheduled execution
with healthy/valid signals, and obtain phone receipt confirmation. Do not claim
either step passed until evidence exists. No production outage, failed backup
or audit corruption was induced. Only generic statuses were published; no private
record contents or credential values were disclosed.

This handoff is saved separately on
`docs/monitoring-handoff-41273309243`; application code is merged/deployed.
Automated sign-ins use the existing deployment account and consequently appear
in its audit/usage views. Broader backup exposure/retention/recovery work remains
outside this monitoring request.

### Historical implementation notes

**Automatic monitoring requested — November 1, 2026.**
Candidate 9.58 is on `feat/operational-monitoring`. The owner requested outage,
backup and new-audit alerts plus a phone delivery test. GitHub owner-assignment
notifications are the initial channel while the asynchronous channel choice is
pending; no phone receipt is claimed. Independent five-minute GitHub checks use
two observations twenty seconds apart, durable incident deduplication and automatic
recovery closure. A private read-only status endpoint uses existing admin/session
checks; the historical audit acknowledgment is preserved.

See [monitoring procedure and limits](MONITORING_WORKFLOW.md). The repository is
public, so incident metadata is generic and no private records/provider errors
leave the app. No new paid service or secret is required. Existing deployment
secret names are reused by trusted main only. The integration cannot access the
GitHub secrets public-key endpoint; it did not retrieve any secret values.

Local isolated Python 3.11 checks: **183 passed**, no failures/skips (13.98 seconds),
including actual synthetic sign-in/status/sign-out, backup/auth and deployment
regressions. The initial 67-check subset also passed. Hash-verified cloud setup
and doctor completed. The monitor waits for the public protocol marker before
sending credentials and uses an existing-account-only sign-in guard, preventing
first-admin creation against an empty database. These regression checks passed;
full CI restarts on the corrected source. One existing Starlette/httpx deprecation warning remains.
Release/full CI, activation and delivery test are pending; source alone does not
establish automatic monitoring or phone delivery. The current request authorizes
the gated release/configuration needed to activate this monitoring.

Next: save/open the candidate, pass full release checks, merge/deploy, run a normal
check, send one marked owner notification test, verify the schedule and obtain
phone receipt confirmation. No app outage or data corruption will be induced to
test alerts. Backup exposure review and other operational follow-ups stay separate.

### Completed audit work

**Audit warning resolved operationally — November 1, 2026.**
The owner-requested writer fix [PR #573](https://github.com/jongsky25/css-is/pull/573)
merged as `5f3d775` and deployed as 9.56. The historical incident acknowledgment
[PR #574](https://github.com/jongsky25/css-is/pull/574) merged as `5a6338d` and
deployed as **9.57**. Both PRs passed both full-suite orders, dependency audit,
metadata, avatar acceptance and the required aggregate gate. Both production
workflows passed their own verification, backup/version gates and deployment.

Final [deployment run 41263751821](https://github.com/jongsky25/css-is/actions/runs/41263751821)
completed successfully. Authenticated post-deploy Operations observations confirm
version 9.57, commit `5a6338d`, `ok=true`, `acknowledged=true`, `bad_id=null`,
`checkpoint_changed=false`, and `through_id=9452`. `raw_ok=false` is expected:
original audit records/hashes remain unchanged and the historical chain failure
is still documented. This clears the active audit warning without rewriting
history. Changes to the reviewed prefix and new chain failures remain actionable.
Only typed, sanitized status was read from the workflow archive; no private audit
records or credential values were published. Temporary audit snapshot directories
were checked absent after the read-only inspections.

No further audit data repair is needed for this reviewed incident. Continue with
the owner's next requested work. Automatic monitoring alerts remain a separate
follow-up; the owner reports backups fixed. This final handoff is saved on
`docs/audit-warning-resolved`; application changes are merged and deployed, while
this documentation-only completion update is saved separately from main.

### Historical action notes

November 1 follow-up: owner authorized merging PR #573 and then clearing the
reviewed historical warning. PR #573 is ready for review, with metadata,
dependency audit and avatar acceptance passing; both full suites are still
running at this handoff. Auto-merge is disabled on the repository, so merge must
be performed after observing the required aggregate gate pass.

The acknowledgment candidate is on `fix/audit-incident-acknowledgment` (9.57).
It pins the exact reviewed historical prefix, preserves the strict verifier and
all original database records, and keeps future failures actionable. See the
[incident acknowledgment design](operations/audit-2026-11-01.md).
Local verification: 59 targeted audit/health/deploy-diagnostics checks passed,
zero skips/failures (7.03 seconds); JUnit, release metadata and diff checks pass.
Two independent read-only snapshots (`084815` and `085017` auto snapshots on
November 1) matched the 9,411-row fingerprint through #9452. Candidate operational
checks on the latter report acknowledged history with no active failure, while
the raw full-chain failure remains. No app ran on the snapshot; temporary data
was removed. Existing post-deploy diagnostics now expose only typed audit status
alongside existing sanitized Operations observations for live verification.

Next: finish the gated #573 merge, then merge/deploy the acknowledgment candidate
after its checks, and confirm the live audit status. This owner request includes
the releases necessary to clear the warning; no backup settings or automatic
monitoring alerts are in scope. This is work in progress, not a claim of deployment.

User resumed the audit warning on November 1 and reports backups fixed.
Investigation and prospective write fixes are on `fix/audit-chain-investigation`;
see [audit investigation](operations/audit-2026-11-01.md). The #8949 numeric-zero
hash mismatch is reproduced; two later forks match the concurrent-writer defect.
Historical records and warnings are preserved. Validation and save results are
recorded below. No production release is authorized by this request.
Automatic monitoring remains separate. Earlier deferral statements below are
historical and no longer defer this requested investigation.


Use the [mobile/cloud workflow](MOBILE_CLOUD_WORKFLOW.md) for the user's next
requested feature or fix. The collaboration setup is ready on this branch;
release 9.55 is being integrated with explicit user approval to merge once
ready. Main triggers production deployment; all release/backup gates still apply.

The user explicitly deferred the audit investigation to finish collaboration
setup. Do not automatically resume #8949 investigation or exposure remediation.
Keep [operational follow-ups](OPERATIONS_ACCESS.md) visible; return to them when
requested. Monitoring is currently manual; automatic outage alerts and phone
notification delivery have not been configured or verified.

## Step 3 evidence — 2026-10-31, 14:15 UTC

- Main is `aaef9d3da0ac5289ca79b1e458c249a404292ddf`; branch endpoint reports
  `protected: false`, required status checks off, and no contexts.
- Ruleset listing and active main branch rules both returned empty lists.
- Detailed classic protection returned HTTP 403 through connector and gh; this
  integration lacks administration access. The connector has no rule write tool.
- Latest five workflow runs succeeded. Latest PR CI `41201937781` and main deploy
  `41206532759` each succeeded on attempt 2; their job lists confirm metadata,
  dependency audit, both test orders and aggregate gate passed. No reruns triggered.
- Required check name confirmed from the actual check run:
  `verification / Required checks`, GitHub Actions integration ID `15368`.
- Prepared a policy requiring PRs, the current aggregate check, up-to-date branches,
  resolved review threads, no bypasses, and blocking deletion/force pushes.
  It requires zero approvals to support a solo maintainer. Not yet applied.
- Changes are documentation/configuration proposals only. No live settings, main
  commits, workflows, deployments, or application behavior were changed.

## Release status

No PR merge or production deployment authorized by this setup request. These
documentation changes do not bump application versions; existing release metadata
checks may require reconciliation before any later merge. Do not bypass them.

## Step 3 follow-up — 2026-10-31, 14:35 UTC

The user created ruleset `26274179`, **Office Connect main release gate**.
Live branch, applicable-rules and ruleset-detail reads confirm:

- Main is now `protected: true`; the ruleset is active and targets only main.
- Bypass list is empty; current integration reports bypass `never`.
- PRs required, zero approvals, review conversations must be resolved.
- Required check is `verification / Required checks` from GitHub Actions `15368`.
- Deletion and force pushes blocked.
- **Remaining gap:** `strict_required_status_checks_policy` is false. The user
  must enable the up-to-date branch requirement; no administration write access
  is available through this integration.

The branch endpoint's legacy `protection.enabled: false` describes classic
protection, not the active ruleset. Applicable rules and ruleset details establish
that the new protection is enforced. No merge, deployment or failing push was used
to test enforcement. Previous unprotected observations above are historical.

## Step 3 final verification — 2026-10-31, 14:37 UTC

After the user's second save, both the ruleset-detail endpoint and applicable
main-branch rules confirm `strict_required_status_checks_policy: true`.
Ruleset `26274179` remains active, targets only `refs/heads/main`, has no bypass
actors, requires PRs and resolved review threads with zero required approvals,
requires `verification / Required checks` from GitHub Actions app `15368`, and
blocks deletion and force pushes. The integration cannot bypass the rules.
All intended settings are now verified. Step 3 is complete. Verification used
read-only APIs; no test push to main, merge, workflow rerun or deployment occurred.

## Step 4 evidence — 2026-10-31

- User explicitly chose Hugging Face for preview instead of Render. No Render
  resources were created or changed.
- Target is fixed to `equityinhealth/office-connect-preview`; production target and
  deployment script remain untouched. No preview has been created or uploaded.
- No HF cached token or configured `HF_TOKEN` was available. Cloud environment
  reports no secret bindings. GitHub Actions production secrets were not accessed.
- Added `scripts/deploy_preview_hf.py`: dry-run defaults, code-only bundle, private
  target check, committed-source provenance, and explicit publish flag. A staged
  940-file bundle passed exclusion checks. Production databases, env files and
  deploy scripts are not included. Generated metadata/Docker/README replace live
  equivalents for the preview only.
- Added `scripts/preview_app.py`: new temporary SQLite DB and synthetic admin on
  each start, isolated signing key, scheduler disabled, inherited provider settings
  removed, and Python/asyncio outbound socket guard. No real data is used.
- Added visible PREVIEW banners to staged template copies, environment response
  headers, noindex headers and a readiness endpoint. Source templates unchanged.
- `tests/test_preview_setup.py`: two tests passed without skips, including staged
  bundle startup, HTTP auth rejection/success, Chromium login at 390×844, banner,
  untouched sentinel DB/persistence path, and external socket rejection. JUnit gate
  passed. This does not prove deployed private access or an OS-level egress sandbox.
- Isolated deployment SDK installed from hash-verified `requirements-deploy.txt`;
  required HfApi method signatures verified. Dry-run made no network requests.
- Current official Hugging Face docs confirm CPU Basic has no hourly charge but
  new compute Spaces require eligible account plans. Eligibility remains unknown;
  no plan/hardware/storage purchase was made.
- Remaining: private Space, preview password secret, scoped credential, upload,
  successful remote build, unauthorized-access rejection and authorized phone test.
  No remote URL is claimed live. Full release suites/audits were not run.

## Step 4 manual progress — 2026-10-31

- User created `equityinhealth/office-connect-preview`. Initial public metadata
  showed Gradio; user corrected it and changed visibility to private.
- User screenshot of committed README `06597e0` confirms `sdk: docker`,
  `app_port: 7860`, no python_version line, and a private badge.
- Anonymous metadata/README reads now return HTTP 401. Authenticated metadata
  has not been verified; `HF_TOKEN` is not configured in this workspace.
- User reports saving `OFFICE_PREVIEW_PASSWORD` in the preview Space's secrets.
  Its value was neither requested nor inspected. Presence remains to be verified
  by authenticated secret-name lookup or successful preview startup.
- Next action: create a fine-grained HF token with write access only to the
  preview Space and bind it as cloud secret `HF_TOKEN`. First locate the client's
  supported cloud secret settings if necessary. Never paste credentials in chat.
  After binding, verify SDK/private state and secret-name presence, publish the
  prepared bundle, then monitor and test remotely. Preview is not yet deployed.

## Step 4 publication — 2026-10-31

- Fresh managed environment reports `HF_TOKEN` ready; authenticated HF API calls
  succeeded. Token contents were not printed. The preview password secret name
  was verified remotely; its value was not retrieved or replaced.
- Installed the hashed deploy lock in isolated Python 3.11 environment;
  `pip check` passed. Published the existing 940-file code-only bundle using
  `scripts/deploy_preview_hf.py --publish` from a clean tree.
- Source: `2cff502345d4c477985c80031c8c7663a0c4cc1a`; Space commit:
  `0d6467f4b82527f9546fe5fe20f3336918da39c8`. Downloaded
  `preview-build.json` confirms the source commit.
- API confirms private Docker Space, stage `RUNNING`, hardware `cpu-basic`.
  No plan/hardware/storage upgrade or production operation was performed.
- Anonymous `/preview-health` and `/login`: HTTP 404. Authorized health: HTTP
  200 and expected readiness text. Authorized login: HTTP 200, PREVIEW banner,
  `x-office-connect-environment: preview`.
- URL: https://huggingface.co/spaces/equityinhealth/office-connect-preview
- Remaining: successful signed-in phone login and synthetic page action, using
  the owner's saved preview password. No production data or credentials copied.
  Full release suites/audits were not rerun for this publication/status update.

## Step 4 iOS embedding repair — 2026-10-31

- Owner's phone confirmed Hub access but the app frame was blank. Authorized
  remote `/login` had `frame-ancestors 'self'` and `X-Frame-Options: SAMEORIGIN`,
  blocking the Hub embed. Direct `.hf.space` access returned private-access 404;
  a Hub session does not automatically authorize that top-level URL on iOS.
- Preview wrapper now permits only self and `https://huggingface.co` ancestors,
  removes its incompatible frame-options header, and uses SameSite=None on
  hosted preview cookies while retaining Secure/HttpOnly and origin checks.
  Production security middleware and cookie configuration are unchanged.
- Fresh hashed Python 3.11 test environment setup/doctor passed. The first browser
  attempt ran before Chromium finished installing and failed to launch; after
  installation, all 3 preview checks passed, including synthetic HTTP/mobile
  login, isolation and header/cookie regression checks. All 23 existing browser
  security tests passed. Both JUnit gates passed without skips; diff check passed.
- Publish and remote header verification follow this committed change. Phone
  acceptance remains pending. No production release or visibility change authorized.

- Repair publication verified: Space commit
  `5ac1982785c0298e0e9203c084a465f6d1ead53d`, source
  `f03125c2d56e9f6f4f029e77ef821d91be46d076` confirmed from remote build metadata.
  Runtime is RUNNING on CPU Basic. Authorized health/login both return 200.
  Login now advertises `frame-ancestors 'self' https://huggingface.co` with no
  X-Frame-Options header. Anonymous login remains hidden with HTTP 404.
  Owner should retry the signed-in Hub page; iOS cookie restrictions may still
  require the provider's temporary cross-site tracking workaround. Successful
  remote phone login remains unverified; local mobile login passed.

## Step 4 phone login confirmed — 2026-10-31

Owner supplied an iPhone Safari screenshot showing the private Space Running,
the PREVIEW synthetic-data banner, and the authenticated synthetic administrator
home page (Hi, Preview). This confirms remote phone login and home rendering after
the embedding repair. The screenshot does not establish a subsequent page action
or whether Safari tracking protection was restored. Next: open Calendar or Your
profile and confirm the page loads while remaining signed in. Step 4 remains open
for that final interaction check. No hosting/code/production change in this update.

## Step 4 accepted on phone — 2026-10-31

Owner's second iPhone Safari screenshot confirms Calendar navigation after login:
dated agenda cards, empty schedule, holiday entries and calendar legend rendered
inside the private Running Space. Together with the preceding authenticated home
screenshot, this completes the requested phone login/page-action acceptance.
Step 4 is complete. This verifies navigation/rendering, not calendar data writes
or all application features. iOS private-Space cookie limitations remain; whether
tracking protection was restored has not been verified. Preview remains synthetic,
disposable and private; production is unchanged. Next is setup step 5.

## Step 5 read-only inspection — 2026-10-31

See [Operations access and recovery](OPERATIONS_ACCESS.md) for evidence and limits.
Production/preview hosting, deployed production version 9.54/main aaef9d3,
health, settings-name access and bounded hosting-log access are verified.
Startup logs establish local css_is.db, /data/_backups/scheduled, a boot restore
and a 60-second saver with 24 retained snapshots. They do not establish current
backup age or a tested recovery objective.

Important finding: equityinhealth/office-connect-data is public. Explicitly
anonymous bucket metadata/listing succeeds and exposes 25 database snapshot
entries. No database was downloaded. Confirm the exact mount mapping before
making the bucket private and validating continued durability; visibility was
not changed in this session. The configured HF token also has broader production
read access than the intended preview-only scope.

App admin credentials are absent, and /ops and /admin/backups redirect to login.
GitHub deployment job metadata is readable, but secret-name listing is denied
and useful deployment log text could not be retrieved. Actual recovery, independent
backup retention and current durability remain unverified. Step 5 stays open.
No test suite was rerun for this read-only/documentation task; Markdown links
and git diff checks are the applicable validation.

## Step 5 bucket privacy correction — 2026-10-31, 15:59 UTC

Owner authorized the live bucket visibility change. The SDK update succeeded;
authenticated bucket metadata now reports private=true. Anonymous metadata and
snapshot listing both return HTTP 401; authenticated snapshot listing succeeds.
Production health remained HTTP 200/status ok. New periodic snapshot
css_is_20261031_235908_auto.db appeared after the change, confirming continued
backup writes. No backup contents were downloaded or restored, no forced snapshot
was requested, and no mount/restart/deployment/token change was made.

The exact mount identity remains unavailable through the current API/browser
access; settings HTML requires the owner's browser login. A cold-start remount
was not tested. Current write evidence does not replace integrity/recovery
verification or assessment of the earlier public exposure. Step 5 stays open for
admin/mount/recovery evidence. Documentation diff and local-link checks passed;
application tests were not rerun for a bucket settings change.

## Step 5 recovery/exposure follow-up — 2026-10-31, 16:06 UTC

Owner authorized the follow-up. Downloaded one existing private-bucket snapshot
into restricted temporary storage, verified size/integrity, and exercised actual
backups.restore_backup against a separate temporary destination under an isolated
credential-free environment and outbound socket guard. Both integrity checks,
synthetic pre-restore safety-copy check and restored session/integration reset
postconditions passed. Source was unchanged. No app was run on the recovered data.
Temporary database/cache copies were removed; production health remained 200/ok.
Anonymous snapshot HEAD remains 401. Observed download/drill: 16.2 seconds;
local restore/check: 0.83 seconds. These are not agreed recovery objectives.

Sanitized evidence and limitations are saved in
[recovery-2026-10-31.json](operations/recovery-2026-10-31.json). Snapshot contains
account, document and integration credential records; source stores read keys as
hashes. Prior third-party downloads/public exposure duration remain unknown.
Current tools provide no historical bucket access audit. No production account/key
reset or external notification was performed. Owner admin/mount evidence,
independent retention, recovery objectives and exposure decisions remain pending.
Documentation links/diff checks passed. No application suite rerun: this was an
isolated exercise of the existing deployed recovery routine and documentation.

## Step 5 owner Operations verification — 2026-10-31

Owner production screenshot confirms live permanent-storage saves (displayed
2026-11-01 00:09:16 local), daily backups on, 25 saved/about 1.1 GB, last daily
backup OK and next daily backup 2026-11-01 02:00. Owner admin durability status
is now verified. Do not confuse the daily maintenance schedule with the 60-second
periodic durability saver.

The screenshot also reports audit gap #8949. Read-only inspection of existing
snapshot css_is_20261101_001016_auto.db confirms one content-hash mismatch at
#8949 (previous link itself matches #8948) and two later link-only mismatches.
Sanitized [audit evidence](operations/audit-2026-10-31.json) is saved; no audit
field contents were published. The cause remains unknown; recovery/integrity
success does not establish audit authenticity. No rehash, deletion, live repair,
restart or deployment was performed. Temporary audit snapshot/caches were removed.
Audit investigation and exposure/remaining operational limits stay open.

## Step 6 — monitoring assessment and reusable workflow, 2026-10-31

User chose collaboration setup before the deferred audit investigation. Inspected
monitoring.py, request/exception middleware, health/Operations endpoints, durability
and audit checks, CI and production deployment workflow, release gates and preview
publisher. Existing in-process metrics/logs/health/Operations already cover manual
diagnostics. No configured external uptime checker/error exporter or verified
phone alert delivery was found. No new SDK, paid service, scheduled automation,
alert recipient or production monitoring change was introduced.

Added the phone request → branch → isolated build/tests → committed private preview
→ phone acceptance → PR/release procedure, monitoring coverage/gap assessment,
request/PR templates and a session handoff template. Documented shared-preview
publish serialization, exact candidate provenance, iOS limitations, fresh-session
access checks and production-connected main. AGENTS.md now follows current status
and preserves deferred findings rather than automatically resuming them.

Core step 5 access/storage/recovery evidence is complete within its recorded scope;
remaining operational hardening/exposure/audit tasks are separate tracked work.
Step 6's monitoring assessment and reusable procedures are complete. This does not
claim external automatic alerting or full production security/recovery acceptance.
Work is saved on setup/cloud-mobile-continuity; no merge, production deployment or
preview republish occurred. GitHub issue/PR templates become default only after
integration into the relevant default-branch workflow; they are usable as files now.
No release CI or app suite was run for these docs/templates. Diff, links and issue
frontmatter validation are the applicable checks. Instructions are still held on
the setup branch; a fresh chat must select that branch until approved integration.

## Main integration candidate — release 9.55

User explicitly requested preparation, required checks and merge once ready,
including the production deployment triggered by main. Reviewed the accumulated
setup changes; production runtime logic remains unchanged except release metadata
and service-worker cache version. Preview behavior is isolated in its own tooling.
Updated startup instructions so “office connect” uses current main or the saved
active review branch, rather than always selecting the historical setup branch.
Synchronized version.py, Markdown changelog and service-worker version to 9.55.

This entry records the candidate, not a claim that CI, merge or deployment has
completed. The PR and GitHub checks provide the actual integration outcome.
Deferred audit/exposure findings stay deferred. No release gates may be bypassed.

## Telegram review handoff — 2026-10-31

Requested broader Telegram review is saved on `docs/telegram-broader-review`.
See the [reconciled integration ledger](TELEGRAM_TWO_WAY_PLAN.md#broader-integration-review--2026-10-31).
Private reply/link repairs #569/#570 are merged; latest main deployment run
41227419174 passed. The complete T4.4 hosted pilot remains unverified, and its
runbook PR #488 remains open. Next: verify hosted linking, then fresh outgoing
connectivity before group/action/scheduled delivery and the full pilot.
T5–T7 remain gated on T4.4. This was a source/GitHub/documentation review; no
application tests, live sends, feature-switch changes, merge or deployment.
Deferred audit/exposure work remains deferred.

Owner subsequently confirms live Telegram linking and calendar retrieval. The
next feature request is progressive Telegram expansion; recommended first scope
is usable private guided meeting creation, then room requests. First-expansion
preference is pending; see the Telegram ledger's owner acceptance entry.

## Telegram task/work expansion — 2026-11-01

Owner selected private task and work-status lookup. Implementation is saved on
`feat/telegram-private-work-lookup`, candidate 9.56: `/my_tasks`, `/task_status`,
`/my_work`, `/work_status`, bounded pages and source links; no writes or pushes.
New `work.read` consent and default-off `CSS_TELEGRAM_WORK_READ_ENABLED` are
required. Existing calendar permission does not grant this access. See the
[runbook](TELEGRAM_WORK_LOOKUP.md) and
[implementation evidence](TELEGRAM_TWO_WAY_PLAN.md#t61a-implementation-evidence--2026-11-01).

Fresh setup/doctor passed. Local verification: 26 focused tests (including mobile
no-script two-channel consent/lookup), 419 broader regressions and 46 targeted
shuffled tests passed without skips/failures; counts overlap. Metadata, locks,
vendor, AI contract, compatibility, compile, relative links and diff checks pass.
Full repository suites/container audit remain CI gates. Next: review exact-head
CI and the PR, then separately authorized release/activation and actual hosted
acceptance. No live switch, real Telegram send, preview publish, merge or deploy.
Deferred operations findings remain deferred.

Saved remotely in [draft PR #572](https://github.com/jongsky25/css-is/pull/572),
implementation commit `b31a6f2`; exact-head CI pending. No merge/deployment.

## Private Telegram task batch staged — 2026-11-01

Owner approved building more before deployment/live testing. Same draft PR #572
and branch `feat/telegram-private-work-lookup`, still candidate 9.56, now include
overdue/upcoming/review task filters, completed/total work progress, acknowledgement
and output submission for review through exact private previews/confirmation.
Separate default-off action switches and `tasks.acknowledge`/`tasks.submit` consent
are required along with work-read access. Canonical ownership, workflow, blockers,
revision checks, audit and atomic durable receipts apply. No group task actions
or automatic notifications. See the [updated runbook](TELEGRAM_WORK_LOOKUP.md).

Final local checks: 292 broader regressions, 88 shuffled cases and 43 final
consent/link/browser cases passed with zero failures/skips (overlapping groups).
Two actual mobile no-script workflows cover reading and task submission with
outbound Telegram forbidden. Metadata/locks/vendor/compatibility/AI contract,
compile, local links and diff checks passed. Full repository suites and dependency
audit remain PR CI gates. Next: keep reviewing/adding on the draft; release,
activation and live testing are deferred by the owner's explicit instruction.
No production/preview setting, real message, merge or deployment changed.

## Document lookup and summary staged — 2026-11-01

Owner approved the next additions on the same branch/draft PR #572 (candidate
9.56): `/documents [BEFORE_ID]`, `/find_documents WORDS`, `/document_status ID`,
and `/my_summary`. Document metadata/status requires separate unchecked
`documents.read` consent and default-off `CSS_TELEGRAM_DOCUMENTS_READ_ENABLED`;
it uses webhook-only replies independently of Collaborative work. Search covers
number/subject only and retains no search text in Telegram queue payloads.
Summary uses work-read access and current Manila-date authorized-set counts.
See the [document/summary runbook](TELEGRAM_DOCUMENT_LOOKUP.md).

Validation: 277 broader regressions and 55 shuffled cases passed without
failures/skips (overlapping groups), including two actual phone-width no-script
read-consent flows with outgoing sends forbidden. Metadata/locks/vendor/AI
contract/compatibility, compilation, relative links and whitespace passed.
Full repository suites/container audit remain PR CI gates. Next: review or
continue building on the draft as directed; deployment, activation and live
testing remain deferred. No real messages, production/preview changes or merge.

## Next increment: own supplies-request lookup staged — 2026-11-01

User instructed continuation once ready. Verified all checks passed at draft head
`8ec39b4`: functional, metadata, dependency audit, full Python 3.11 normal/shuffled
suites and Required checks (CI run 41259502581). Continued to bounded T7.2a on the
same draft PR #572/branch/candidate 9.56, preserving deferred deployment/live tests.

Added `/my_supplies [all|active|needs_action|completed] [PAGE]` and
`/supply_status REQUEST_ID`: only the owner's reference, approval/collection stage,
needed date and source link. Separate default-off Supplies-read switch/consent;
Supplies must be enabled, Documents/work need not be. No stock/item/people/notes
projection, actions, receipt acknowledgement or notifications. Source requester
stage defines pickup/handover/receipt semantics. [Runbook](TELEGRAM_SUPPLIES_LOOKUP.md).

257 broader cases, 41 shuffled cases and 18 final focused cases passed with zero
failures/skips (overlapping groups), including source-service approval→handover→
receipt transitions, admin/business-role isolation and a third no-script mobile
consent/read/disconnect case. Metadata/locks/vendor/compatibility/AI contract,
compile, links and diff checks passed. Fresh exact-head PR CI is required for
this new child; prior head's green CI is historical evidence. Next: inspect
that CI/review before further expansion. Draft remains unmerged and no hosting,
preview, feature switch, real Telegram send or live acceptance was performed.

## Travel, meals and arrangement lookup staged — 2026-11-01

Owner approved this next read-only batch in draft PR #572, same branch/candidate
9.56. Added travel list/detail with deadlines, filing/paper-review states and
source completeness count; standalone and room-linked meal list/detail with
order/delivery states; and work-arrangement list/detail with requested period/type
and filing status. Eight commands are documented in the
[personal lookup runbook](TELEGRAM_PERSONAL_LOOKUP.md). Each of the three source
areas requires separate unchecked consent and its own default-off Telegram switch.
Travel also honors its source module switch and excludes purged filings. All
reads are private/webhook-only and owner-bound even for admins/managers.

No amounts, file URLs, dietary/special requests, venues, people, arrangement
reasons, review/decision notes or colleague data are projected. No filing,
review/submission/approval, meal ordering or arrangement changes occur.

426 broader regressions and 76 shuffled cases passed without failures/skips
(overlapping groups). Six actual phone-width no-script read-consent flows now
cover every private-read scope, with outgoing Telegram forbidden. Metadata,
locks/vendor/compatibility/AI contract, compile, local links and diff checks pass.
Full repository suites/container audit remain exact-head PR CI gates. Next:
review those checks or continue bounded additions as directed. No merge,
production/preview settings, real send, deployment or live acceptance; those
remain explicitly deferred.

## Private meeting/room webhook flow staged — 2026-11-01

Owner approved the next core-workflow repair on the same draft PR #572/branch,
candidate 9.56. Private `/meeting` and `/room_request` now return guides through
webhook replies; real forms show `/meeting_preview OPERATION_ID` or
`/room_preview OPERATION_ID`; private confirmation/receipt commands commit and
recover the existing authorized action without an outgoing provider connection.
Combined room failure preserves the meeting and supports a fresh parent-linked
room-only retry. Room requests remain pending approval, never auto-booked.
[Runbook](TELEGRAM_PRIVATE_MEETING_WEBHOOK.md).

No new grants/switches: current explicit calendar read/create and room read/request
consent still apply. Source business mutations, audit, consumed preview, receipt,
update deduplication and uncertain response handoff commit atomically. Private
webhook pushes are not queued; old pending private pushes are suppressed in that
mode. Group-origin confirmations still use the existing async membership path;
direct-mode behavior remains available. Uncertain sends are never replayed.

322 broader regressions and 19 shuffled flow/browser cases passed without
failures/skips (overlapping groups). Two real phone no-script browser flows use
only actual message/form-visible codes and forbid outbound sends/membership
calls. Tests cover duplicate/concurrent commits, source/current authority,
partial retry, old queue suppression and complete rollback on handoff failure.
Metadata/locks/vendor/compatibility/AI contract, compile, links/diff checks pass.
Full repository suites/container audit remain fresh exact-head CI gates. Next:
review CI or separately scoped additions as directed. No merge/deployment,
production/preview setting, real provider call or hosted acceptance. Live testing
and full T4.4/group/scheduled-delivery verification remain deferred/open.

## Audit warning candidate — November 1, 2026

Branch `fix/audit-chain-investigation`, based on main `e0dde74` (merged 9.55).
Saved as [draft PR #573](https://github.com/jongsky25/css-is/pull/573), initial
implementation commit `360517c`. Release CI is not yet verified.
Version 9.56 synchronizes release metadata for review; it is not deployed.
Read-only snapshot investigation and production limits are in
[the audit report](operations/audit-2026-11-01.md).

Python 3.11 hashed test-lock installation and pip check passed. Isolated targeted
audit, integration access/changes, travel transaction, appearance and monitoring
checks: **125 passed**, zero skips/failures (27.47 seconds). JUnit gate, release
metadata check, changed documentation links and git diff check passed. One
existing Starlette/httpx deprecation warning was emitted. Full normal/shuffled
suites and dependency/container audits remain release CI requirements; these
targeted results do not replace them. No preview is needed for this storage-only
change. No production data mutation, merge, restart or deployment occurred.

Next: review the saved candidate and its CI before any explicitly requested
release. The historical #8949 warning is intentionally preserved; incident
acknowledgment/checkpoint design remains separate from the prospective writer fix.

## Telegram candidate reconciled with current main — 2026-11-01

Main advanced to `5a6338d` with separately merged audit-write/incident work
(PRs #573/#574), source version 9.57. Preserved those changes by merging current
main into the Telegram review branch. This does not resume audit operations or
authorize a production change. Previous audit candidate/status entries are
historical. The current Telegram candidate is now **9.58**, with main's 9.56/9.57
release history retained and Telegram's unpublished notes moved to 9.58.

Meeting/room implementation commit `f9ab222` holds the transport repair. Before
reconciliation, 322 broader cases, 19 shuffled flow cases and two final actual
mobile webhook cases passed without failures/skips; the final browser run also
verifies nullable legacy routing contexts do not crash the signed-in page.
Fresh merged-candidate checks follow; prior-head results are not transferred.
Draft PR #572 remains unmerged; deployment, activation and live testing deferred.

## Reconciled Telegram 9.58 checks complete locally — 2026-11-01

After merging actual main `5a6338d`, source head `4ad1955` passed **766** all-
Telegram plus audit/deployment/release tests and **45** shuffled private-webhook/
legacy-worker browser/audit tests, with zero failures/skips (groups overlap).
Reports: `/tmp/telegram-958-merged-regressions.xml` and
`/tmp/telegram-958-merged-shuffled.xml`. Metadata/increase against main 9.57,
locks/vendor/installed compatibility/AI contract, compile, relative links and
PR whitespace checks pass. Final edits only save this evidence/handoff; no
application changes followed the passing merged-source runs.

Draft PR #572 remains the durable review location on
`feat/telegram-private-work-lookup`, candidate **9.58**. Inspect fresh exact-head
repository-wide normal/shuffled/dependency/aggregate CI before any readiness or
release claim; prior-head results are historical. Next: review those checks or
continue separately scoped work when directed. Production/preview release,
feature activation, real messages and live acceptance remain explicitly deferred.
The complete T4.4 group/calendar/room/reminder/revocation/rollback hosted pilot
and outgoing scheduled/group delivery are still unverified.

## Personalized menu and acceptance plan implemented — 2026-11-01

Owner approved `/menu`/`/help` grouped discovery, availability explanations and
record-specific next steps, plus a concrete later live-testing checklist.
Implementation is staged on the existing Telegram branch/draft PR #572.
Pre-main-reconciliation checks: 310 broader tests, 84 shuffled cases and 10 final
menu cases passed without failures/skips (groups overlap), including six actual
phone no-script consent/read/menu/status/disconnect flows with outgoing Telegram
forbidden. All live acceptance checklist cases are explicitly Pending.
Current main advanced to monitoring release 9.58; Telegram's unpublished candidate
will be reconciled above it before fresh checks. No live action is authorized.

## Telegram candidate reconciled above monitoring release — 2026-11-01

Preserved main `c81b235` / separately merged PR #575 monitoring changes. Telegram
menu implementation is saved at `97953e6`; the current unpublished candidate is
now **9.59**, with actual main release 9.58 preserved. Current runbooks and the
Pending live-test checklist reflect 9.59. Fresh merged-source verification follows.
No operational-monitor run/notification test, production data change, Telegram
activation, merge to main or deployment was initiated by this task.

## Personalized menu and checklist verified — current candidate 9.59

Source/test head `cee7614`, with main `c81b235` preserved, passed **813** all-
Telegram plus operational-monitor/audit/deployment/release cases and **69**
shuffled menu/phone/guided/monitor cases, zero failures/skips. Final menu/worker
run: **23 passed**. Groups overlap. Reports are
`/tmp/telegram-959-merged-regressions-final.xml`,
`/tmp/telegram-959-merged-shuffled.xml`, `/tmp/telegram-menu-worker-final.xml`.
The earlier stale help-heading assertion is fixed and now explicitly verifies
neutral unlinked help with no business commands. Six actual no-script phone
consent/read/menu/status/disconnect cases pass with outgoing Telegram forbidden.

`/menu` and `/help` show only currently available/consented commands, grouped with
examples; `/status` explains exact missing consent or paused controls without
listing unavailable commands. Task-specific next actions honor current owner,
write consent, source state/open-work/blocker rules. List/detail/back/recovery
guidance is added without granting permission or creating records.

See the [menu guide](TELEGRAM_MENU.md) and the
[concrete later live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md), whose
live cases are all Pending. Metadata/locks/vendor/compatibility/AI contract,
compile, links and PR whitespace checks pass. Final edits only record results;
no app source changes follow those runs. Draft PR #572 remains unmerged on
`feat/telegram-private-work-lookup`, candidate **9.59**. Next: inspect fresh
exact-head full normal/shuffled/dependency/aggregate CI and review the draft;
release, host activation, real messages and live acceptance remain deferred.
No monitor run, notification test, production/preview deployment or live data
mutation was initiated by this task. Group/scheduled/outgoing T4.4 work stays open.


## Daily work brief and saved reminder choices — 2026-11-01

Owner approved building an on-demand daily brief and reminder preferences before
activation/live testing. Draft PR #572 continues on
`feat/telegram-private-work-lookup`, unpublished candidate **9.60**. Main c81b235
(9.58) is preserved; this task does not resume monitoring or operations work.

`/brief` composes permitted personal calendar entries for today through six days
ahead, the existing task/work summary and own room/supplies/personal-request
statuses. Each source requires its existing consent/module/pilot. Sections have
bounded current-source results and full lookup commands; no business record is
changed and no business text is cached for replay. Calendar covers the full dated
range, including earlier entries today. Recent personal filings include all
statuses and are labeled accordingly.

The signed-in, phone-width, JavaScript-free notification page saves separate
section choices, an off-by-default future reminder preference and preferred
Manila time. CSRF, current session/account, input bounds, stale revisions and
atomic audit checks apply. There is no daily-brief scheduler, enqueue path or
sending hook. Saved choices neither grant permissions nor change existing
calendar/room reminders, email channels, quiet hours or host switches.

See [daily brief details](TELEGRAM_DAILY_BRIEF.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md).

Current isolated Python 3.11 verification: **775 all-Telegram plus deployment/
release regressions passed**, **37 shuffled brief/menu/phone-form cases passed**,
zero failures/errors/skips (overlapping groups). Reports:
`/tmp/telegram-brief-regressions.xml` and `/tmp/telegram-brief-shuffled.xml`;
both JUnit gates pass. The earlier initial subset passed 33 cases and the three
phone-form cases passed separately; these overlap the final groups. Metadata/
version increase (9.60 over main 9.58), dependency locks/vendor integrity, installed
compatibility, AI contract, compilation, documentation file links and whitespace
checks passed. The existing Starlette/httpx deprecation warning remains. No
application source changes followed the passing runs. Full repository-wide
normal/shuffled suites and dependency/container audit are fresh exact-head CI
gates, not claimed passed locally.

Next: inspect exact-head full normal/shuffled/dependency/aggregate CI and review
the draft. Deployment, preview publication, activation, real messages and live
testing remain deferred. A future scheduled-brief delivery implementation needs
separate consent/delivery/quiet-hour/deduplication/expiry/revocation design and
verification; storing a preferred time does not authorize or activate it.


## Unified private metadata search — 2026-11-01

Owner approved `/find WORDS` across permitted tasks/work titles, document
numbers/subjects and meeting titles. Draft PR #572 continues on
`feat/telegram-private-work-lookup`, unpublished candidate **9.61**; main c81b235
(9.58) is preserved. Private webhook replies use each existing source grant,
module and pilot without any umbrella permission. Source visibility/ownership
and literal casefold matching precede bounded result limits. Hidden linked
documents suppress related work/tasks. Meetings use canonical calendar blend
visibility, the meeting kind and explicit next-31-day Manila window, retaining
source recurrence links.

Grouped results show source status where available, deadlines and actual detail
commands; work has no invented overall status. Only metadata fields are searched
and projected. No outputs, file/OCR contents, sender/people/note/venue/meeting-URL
fields are queried for matching. Source titles remain user-authored. Search text
stays ephemeral inside the existing intake transaction and is never queued or
cached. Existing deduplication, rate limits, private identity and restore/revoke
fences apply. No schema, grant, dependency, scheduler or external service is added.

See [search behavior](TELEGRAM_PRIVATE_SEARCH.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). Six real phone
consent/read flows now exercise permitted search sources and deny search after
disconnect with outgoing Telegram forbidden.

Current isolated Python 3.11 verification: **796 all-Telegram/deployment/release
regressions passed**, plus **61 shuffled search/menu/phone/brief cases**, zero
failures/errors/skips (groups overlap). Reports:
`/tmp/telegram-search-regressions.xml` and `/tmp/telegram-search-shuffled.xml`;
both JUnit gates pass. The earlier focused run passed 37 cases, including the six
real no-script phone flows; it overlaps the final groups. The initial schema-
fixture error was corrected before the final runs. Candidate 9.61 metadata/
increase over actual main 9.58, locks/vendor integrity, installed compatibility,
AI contract, compilation, documentation file targets and whitespace checks pass.
The existing Starlette/httpx deprecation warning remains. No application source
edits followed the passing runs. Exact-head repository-wide normal/shuffled/
dependency/container/aggregate CI remains required and is not claimed passed.


Next: inspect fresh exact-head full normal/shuffled/dependency/aggregate CI and
review the draft. Production/preview publication, feature activation, real
messages and live testing remain deferred. Existing daily-brief reminder choices
are still saved preferences only; search does not activate any delivery. No
monitoring/operations action or live data access occurred for this task.


## Private meeting management implemented — 2026-11-01

Owner approved continuing feature development while personal/live testing stays
deferred. Draft PR #572 continues on `feat/telegram-private-work-lookup`,
unpublished candidate **9.62**, preserving main c81b235 (9.58).

Added separately consented, default-off `calendar.reschedule` and
`calendar.cancel` actions. `/meeting_reschedule` and `/meeting_cancel` return
signed-in, script-free forms; prepared operation IDs retrieve exact private
previews with five-minute deadlines and action-specific confirmation/recovery
commands. Existing create/read consent cannot grant either new write action.

Only an actor's own plain native one-day meeting is eligible. Recurring, imported,
activity-linked, already-cancelled and managed video cases stay in Office Connect.
Active linked room requests/bookings block preparation and confirmation, including
new links after preview; this increment does not move/cancel rooms or meals.
Rescheduling changes date/start/end only, preserving remaining source fields.
Cancellation uses native soft cancellation. Source notices follow current
notification settings; no feature/notice/reminder delivery is activated now.

Native calendar update/cancel now supports caller-owned transactions with existing
default behavior preserved. Source revision/outbox/audit, consumed preview and
operation receipt commit together. A full source hash plus latest revision ID
blocks stale or edited/reverted previews. Atomic rollback, duplicate/concurrent
confirmation, creator/current-authority/private transport fences and deletion
recovery are covered by synthetic checks.

See [meeting-management behavior](TELEGRAM_MEETING_MANAGEMENT.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md).

Current isolated Python 3.11 verification: **1789 regression cases** across
Telegram, native calendar, audit-chain writers, deployment and release checks
passed, plus **98 shuffled action/menu/phone cases**, **11 native Meet relay
cases** and **4 final normal late-receipt/consent cases**, zero failures/errors/
skips. Groups overlap; the four final cases were added after broad-run collection
and also passed in the shuffled group. The earlier new-management/phone run
passed 48 cases, overlapping these groups. Initial synthetic table/API/seen-marker
assertions were corrected to the actual source schema/semantics before final
runs; no permission or atomicity assertion was weakened. JUnit reports:
`/tmp/telegram-manage-regressions.xml`, `/tmp/telegram-manage-shuffled.xml`,
`/tmp/telegram-manage-relay.xml`, `/tmp/telegram-manage-extra.xml`. All gates pass.

Candidate 9.62 metadata/increase over main 9.58, dependency locks/vendor integrity,
installed compatibility, AI contract, compilation, documentation file targets
and whitespace checks pass. Existing Starlette/httpx deprecation warning remains.
No application source edits followed the passing runs. Fresh exact-head full
repository normal/shuffled/dependency/container/aggregate CI remains required;
no live acceptance or deployment is claimed.

Next: inspect fresh exact-head repository-wide normal/shuffled/dependency/aggregate
CI and review the draft. Production/preview publication, host activation, real
messages and user/live testing remain deferred. Independent room management and
managed provider/series editing remain future work; no operational monitor action
or live data access occurred in this task.


## Private room withdrawal and date moves — 2026-11-01

Owner approved room-request management while publication/activation and live
testing remain deferred. Draft PR #572 continues on
`feat/telegram-private-work-lookup`, unpublished candidate **9.63**, preserving
main c81b235 (9.58). Separate default-off `rooms.withdraw` / `rooms.move` pilots
and explicit consent also require current room read; existing read/request
consent cannot grant either new action.

`/room_withdraw` and `/room_move` return script-free signed-in forms accepting
an own room reference or ID. Exact five-minute private previews precede
confirmation and action-specific recovery. Pending date moves change the request
in place. Approved moves submit a new pending child while the old booking stays
held until normal approval; no bot action grants approval. Withdrawing releases
held hours and identifies pending move children also withdrawn. Withdrawing only
a move leaves the original unchanged and reports its actual current status.

Only the actual requester can act, including when an administrator can view other
requests. Meals/meal forms, series, standby, guests, direct activity links and
on-behalf-of cases stay in Office Connect. A calendar-linked move additionally
requires calendar read and a new date matching the current permitted meeting.
The calendar is never silently edited.

Native room writes/notices now support strict caller-owned transactions while
existing default behavior remains. Source rows/held slots, move child, notice
outbox/audit, consumed preview and receipt share one transaction. Durable source
heads and full room/slot/family hashes stop stale/edited-reverted previews; linked
meeting revisions and current target conflicts are also checked. Shared signed-in
form handling retains actor/session/CSRF, strict fields, body bounds and rate
limits for both meeting and room paths.

See [room-management behavior](TELEGRAM_ROOM_MANAGEMENT.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md).

Local Python 3.11 verification: **1,454 broad regressions passed** across
Telegram, native room/approval/meal/series/guest/UI workflows, calendar links,
existing MCP room tools, audit-chain writers, deployment and release checks.
**142 final shuffled action/menu/phone checks** and **2 final normal parent-status/
approval-race checks** passed, zero failures/errors/skips. Groups overlap. The
broad run began before a final preview-only correction to show an original
booking's actual status when cancelling a pending move; business writes were
unchanged. The final shuffled/normal groups cover that correction and the
additional race assertion. Initial expected old-booking status was corrected
to native `withdrawn` after normal move approval, preserving the actual source
semantics and held-slot assertions. Earlier focused run: 92 passed; initial
native/shared-form subset: 90 passed.

Reports: `/tmp/telegram-room-manage-regressions.xml`,
`/tmp/telegram-room-manage-shuffled-final.xml`,
`/tmp/telegram-room-manage-final-state.xml`; all JUnit gates pass. Candidate 9.63
metadata/increase over main 9.58, locks/vendor integrity, installed compatibility,
AI contract, compilation, local documentation file targets and whitespace checks
pass. Existing Starlette/httpx deprecation warning remains. No app source edits
followed the final passing groups. Fresh exact-head repository-wide normal/
shuffled/dependency/container/aggregate CI still needs inspection; no hosted or
user acceptance is claimed.

Next: inspect fresh exact-head full normal/shuffled/dependency/container/aggregate
CI and review the draft. Deployment, preview publication, host activation, real
messages and user/live testing remain deferred. Meal/series/guest/on-behalf-of
management, different-hour moves and combined calendar/room rescheduling remain
separate future scope. No operational monitor action or live data access occurred.


## Private guided task proposals — 2026-11-01

Owner requested the next Telegram feature while deployment, preview publication,
activation and personal/live testing remain deferred. Added `/new_task` guided
proposals in draft PR #572 on `feat/telegram-private-work-lookup`, candidate
**9.64**. Independent main monitoring registration repair `a7b9b38` (9.59,
PR #577) was preserved by review-branch merge `6b064fc`; its released changelog
entry remains below the unpublished Telegram batch. No monitor execution or
configuration action was initiated by this task.

Separate default-off `CSS_TELEGRAM_TASKS_CREATE_ENABLED` / `tasks.create` consent
requires work read, available document/work modules and the original private
webhook/account/bot context. The script-free signed-in form captures permitted
work ID, task title, expected output, contributing unit, optional proposed owner
and exact optional deadline. A five-minute private preview precedes confirmation;
source deadline, visibility/intersection and open-work rules are checked again.

Confirmation creates one native required contribution in proposed state, with no
confirmed owner. Officer assignment remains a separate source decision and still
requires linked-document access for the eventual owner; no access is granted by
proposal. Native task/event/audit/review effects, consumed preview, receipt and
final private reply share one transaction. Duplicate/concurrent confirmations
produce one proposal. New receipt deletion fencing prevents numeric-ID reuse
from displaying a replacement task. Legacy ack/submit preview endpoints reject
proposal-shaped operations.

Active latest, not-yet-invalidated consolidation review packets on nonterminal
documents block bot creation. Native additions there can reset dependent formal
approvals; those amendments stay in Office Connect, including when review starts
after preview. Native services remain unchanged. Source module pause also blocks
guides and directory forms.

See [task proposal behavior](TELEGRAM_TASK_PROPOSALS.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md).

Isolated Python 3.11 verification: **1,408 broad regressions passed** across
Telegram, native work/assignment/review/completion/legacy/UI behavior, audit-chain
writers, deployment and release checks. **125 final shuffled checks** cover new
proposals, current module/formal-review guards, task ack/submit separation, menus,
action engine and existing meeting/room phone forms. **3 final normal guard
cases** passed; zero failures/errors/skips in all groups. Groups overlap.

The broad run started before final proposal-only refinements: source pause now
blocks guides, preview wording identifies required contributions, and active
formal-review amendments stay in Office Connect. The final shuffled and normal
guard groups cover those refinements. Earlier dedicated proposal/phone run: 35
passed; existing task/menu/shared-form subset: 73 passed. Initial synthetic
officer-confirmation reason and long-source-label fixtures were corrected to
actual native requirements before passing final groups. No permission assertion
was weakened.

Reports: `/tmp/telegram-task-create-regressions.xml`,
`/tmp/telegram-task-create-shuffled-verified.xml`,
`/tmp/telegram-task-create-final-guards.xml`; JUnit gates pass. Candidate 9.64
metadata/increase over actual main 9.59, locks/vendor integrity, installed
compatibility, AI contract, compile, local file links and whitespace checks pass.
Existing Starlette/httpx deprecation warning remains. No app source edits followed
the final passing groups. Fresh exact-head full repository normal/shuffled/
dependency/container/aggregate CI still requires inspection; no hosted or user
acceptance is claimed.

Next: inspect fresh exact-head repository-wide normal/shuffled/dependency/
container/aggregate CI and review the draft. Release, host activation, real
messages and user/live acceptance remain deferred. Automatic assignment, task
acceptance/cancellation/deadline changes and amendments to active formal reviews
remain separate scope. No production data or external staff messaging was used.


## Private internal task deadlines — 2026-11-01

The owner requested the next feature while keeping deployment, preview publication,
activation and personal/live testing deferred. Added `/task_deadline` with a
signed-in no-script form, `/deadline_preview`, `/deadline_confirm` and
`/deadline_receipt` to draft PR #572, review branch
`feat/telegram-private-work-lookup`, candidate **9.65**. Actual main remains
`a7b9b38` (released 9.59); its changes and released changelog remain preserved.
No main merge, provider calls, monitor execution or production data access occurred.

Separate default-off `CSS_TELEGRAM_TASKS_DEADLINE_ENABLED` / `tasks.deadline`
consent requires work read, source modules and original private webhook/account/
chat/bot proof. The native concerned-officer or confirmed-work-lead `milestone`
authority is checked at preparation and confirmation. Task ownership alone is
insufficient. The form requires set/change with an exact date or explicit clear
with a blank date, plus a bounded reason. The preview identifies work/task, status,
old/new deadline and reason before exact five-minute confirmation.

Confirmation uses the native task milestone transaction. Owner, progress,
required status, expected output, submission and official deadlines stay unchanged.
Internal targets cannot follow linked official deadlines. Completed/closed work,
done/cancelled tasks, lost document visibility and active formal consolidation
review block the operation. Formal review beginning after preview also blocks it;
dependent approval amendments remain in Office Connect. Shared proposal/deadline
helpers retain these rules and hash source state without projecting submissions.

Native source/event/audit/reminder effects, preview consumption, receipt and
private handoff commit atomically. Duplicate/concurrent confirmation changes one
milestone; audit/receipt/handoff failures roll back. Task deletion cancels pending
previews and clears recorded targets to fence numeric-ID reuse. Read revocation,
source/host pauses, stale/reverted source, restored connection, expired proof and
changed officer/lead authority refuse confirmation. Recovery rechecks current
source view and reports current state without repeating a change.

See [feature details](TELEGRAM_TASK_DEADLINES.md) and the extended
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live cases
remain Pending. No scheduler, automatic assignment, acceptance, cancellation or
external staff message was added.

Isolated Python 3.11 verification: **1459 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **167 current shuffled checks** (seed 311) passed across
deadline/proposal services and phone forms, menu, generic action engine, existing
task actions and private meeting webhook handling. Zero failures/errors/skips in
both groups; groups overlap. The broad run includes the final authority-revocation
and four native nonterminal-state cases. No application source edits followed
these runs.

Earlier dedicated proposal/deadline/menu/phone sample: 90 passed; earlier generic
engine/deadline sample: 76 passed. Initial synthetic linked-document fixtures
needed access for the assigned contributor; the legacy-schema simulation needed
to remove the newer deletion trigger before dropping its referenced table. Those
fixtures were corrected without weakening authority or migration assertions.
Final passing groups cover both corrections.

Reports: `/tmp/telegram-task-deadline-regressions.xml` and
`/tmp/telegram-task-deadline-shuffled.xml`; both pass the JUnit no-skips gate.
Candidate 9.65 release metadata/increase over actual main 9.59, locks/vendor
integrity, installed compatibility, AI contract, Python compilation, local Markdown
links and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. No hosted or user acceptance is claimed.

Next: inspect fresh exact-head repository-wide normal/shuffled/dependency/
container/aggregate CI and continue the requested feature work. No hosted/user
acceptance is claimed. Main merge, preview publication, release, feature activation,
real messages and live testing remain deferred until the owner's later instruction.


## Private submitted-task review — 2026-11-01

Owner explicitly requested task acceptance and return-for-changes after the latest
internal deadline feature. Added `/task_accept` and `/task_return`, separate
signed-in no-script guides, private previews, exact confirmation and receipts to
review branch `feat/telegram-private-work-lookup`, draft PR #572, candidate
**9.66**. Actual main remains `a7b9b38` (released 9.59). Deployment, preview
publication, activation and personal/live testing remain explicitly deferred.

Separate default-off `CSS_TELEGRAM_TASKS_ACCEPT_ENABLED` / `tasks.accept` and
`CSS_TELEGRAM_TASKS_RETURN_ENABLED` / `tasks.return` require work read and current
private inbound/link/delivery/source/account/bot proof. The concerned case officer
or confirmed work lead must have the native action. Task ownership or another
Telegram permission alone grants neither review action. The form captures only
permitted work/task IDs and a bounded mandatory reason. Review the current
submission in Office Connect first; bot previews identify work/task, For review →
Done or In progress, and the actor-entered reason without disclosing stored output.

The existing native `accept`/`return` task transaction remains authoritative.
Acceptance preserves recorded-blocker, unfinished-prerequisite and unresolved
changed-decision rules. Return may request changes with those blockers still
present; it does not resolve them. Changed source/submission/event history, lost
visibility/authority, closed/completed work and task states, revocation/pause/
restore/expiry and original-context checks prevent stale writes. Active formal
consolidation review before or after preview blocks bot amendments, preserving
dependent official approvals. No native work service was changed.

Review preserves owner, submission, output, required status and deadlines. It does
not complete the work case or approve/release/close an official document. Native
source/event/audit/reminder effects, consumed preview, receipt and private handoff
share one transaction. Audit/receipt/handoff failure rolls back. Duplicate and
concurrent confirmation changes one task once; a pending opposite action cannot
reverse a confirmed result. Deletion cancels pending previews and clears receipt
targets, fencing numeric-ID reuse. Recovery reports the recorded outcome and
current permitted state without repeating the action.

Isolated Python 3.11 verification: **1559 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **265 current shuffled checks** (seed 311) passed across
new review services/phone forms, deadline/proposal services/phone forms, menu,
action engine, existing task actions and private meeting webhook handling. Zero
failures/errors/skips in both groups; groups overlap. Both include final opposite-
preview and native owner-account cases. Earlier focused service/phone group:
94 passed; initial menu/action wiring group: 46 passed. No application source
changes followed these runs.

The first focused pass caught four changed-decision test fixtures treating the
native discussion's returned message ID as a record. The fixture now uses that ID
and its actual initial revision. A copied browser-selector syntax error was fixed
before the final passing service/phone run. Current passing groups cover both
corrections without weakening source or browser assertions.

Reports: `/tmp/telegram-task-review-regressions.xml` and
`/tmp/telegram-task-review-shuffled.xml`; both pass the no-skips JUnit gate.
Candidate 9.66 metadata/increase over actual main 9.59, dependency locks/vendor
integrity, installed compatibility, AI contract, Python compilation, local file
links and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. Earlier-head results are not current acceptance.

See [task review behavior](TELEGRAM_TASK_REVIEWS.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md); all live cases
remain Pending. No real provider message, production data access, scheduler,
monitor execution or Telegram activation occurred. Assignment/reassignment,
reopening, cancellation and formal-review amendments remain separate scope.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI, then continue the next explicitly requested feature.
Main merge, release, preview publication, pilot activation and personal/live
acceptance remain deferred until the owner's later instruction.


## Private initial task assignment — 2026-11-01

Owner explicitly requested officer-confirmed initial task assignment after task
review. Added `/task_assign`, a signed-in no-script owner selector, private
`/taskassign_preview`, exact `/taskassign_confirm` and `/taskassign_receipt` to
review branch `feat/telegram-private-work-lookup`, draft PR #572, candidate
**9.67**. Actual main remains `a7b9b38` (released 9.59), preserved on this branch.
Deployment, preview publication, activation and personal/live testing remain
explicitly deferred. Initial access inspection found prior-head functional,
metadata and dependency CI passing; full normal/shuffled were still running.
Those results are not transferred to this candidate.

Separate default-off `CSS_TELEGRAM_TASKS_ASSIGN_ENABLED` / `tasks.assign` consent
requires work read, source modules and current private inbound/link/delivery/
account/bot proof. The actor needs the native `confirm` action over the task's
contributing unit; work-lead/proposer/suggested-owner status alone is insufficient.
The form requires explicit owner selection and a bounded reason. No suggested
owner is automatically selected. Preview identifies task/work/unit, suggestion,
selected name/account, unchanged deadline and Proposed → To do before confirmation.

The selected active person needs existing access to every linked document.
Assignment grants no document permissions; confirmed ownership participates in
normal work membership rules and keeps linked-document visibility intersections.
Native source owner/document/date checks are repeated at preview and confirmation.
Account/name/source changes, lost task-unit officer or contributor rights,
completed/closed work, already-assigned/cancelled tasks and stale/revoked/expired/
restored contexts block confirmation. Active formal consolidation review beginning
before or after preview blocks amendments to preserve dependent approvals.

Confirmation calls the existing native `confirm` transaction, setting the selected
owner and To do state while preserving deadline, title/output/submission, required
status, unit and original proposal. It does not acknowledge, submit, review,
complete the case or approve an official document. Native source/event/audit/
reminder effects, consumed preview, receipt and private handoff share one atomic
transaction. Audit/receipt/handoff failure rolls back; duplicate/concurrent
confirmation assigns once. A competing pending owner choice cannot reassign the
confirmed task. Deletion fences numeric-ID reuse. Recovery reports current owner/
status and recorded outcome without replaying the original assignment.

Proposal wording now says officer assignment is separately confirmed, allowing
this independent private officer flow without granting proposal scope any new
authority. Native work/task services and source permissions remain unchanged.

Isolated Python 3.11 verification: **1618 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **323 current shuffled checks** (seed 311) passed across
assignment/review/deadline/proposal services and phone forms, menu/action engine,
existing task actions and private meeting webhook handling. Zero failures/errors/
skips in both groups; groups overlap. Both include the final positive contributing-
unit officer case. Earlier focused assignment and phone/proposal-phone group:
58 passed; existing menu/action/proposal wiring group: 83 passed. No application
source changes followed these runs.

The initial assignment sample caught one fixture assumption: changing an account's
technical role also revokes its Telegram connection, so it cannot retrieve a guide.
The corrected case tests native technical-admin authority directly and still
requires source denial. Current groups cover connection revocation and source
permissions without weakening either rule. A hidden-document case independently
retains officer authority while removing explicit restricted-document visibility.

Reports: `/tmp/telegram-task-assign-regressions.xml` and
`/tmp/telegram-task-assign-shuffled.xml`; both pass the JUnit no-skips gate.
Candidate 9.67 metadata/increase over actual main 9.59, locks/vendor integrity,
installed compatibility, AI contract, Python compilation, local Markdown links
and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. Earlier-head checks are not candidate acceptance.

See [assignment behavior](TELEGRAM_TASK_ASSIGNMENT.md),
[proposal boundary](TELEGRAM_TASK_PROPOSALS.md) and the extended
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live cases
remain Pending. No provider call, production data access, scheduler, monitor
execution or pilot activation occurred. Reassignment/reopening/cancellation and
formal-review amendments remain separate source actions.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI, then continue the next explicitly requested feature.
Main merge, release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private officer task reassignment — 2026-11-01

Owner requested the next feature after initial assignment. Added `/task_reassign`,
a signed-in no-script different-owner selector, `/taskreassign_preview`, exact
`/taskreassign_confirm` and `/taskreassign_receipt` to review branch
`feat/telegram-private-work-lookup`, draft PR #572, candidate **9.68**. Actual main
remains `a7b9b38` (released 9.59), preserved on this branch. Deployment, preview
publication, activation and personal/live testing remain explicitly deferred.
Initial access inspection found prior-head functional/metadata/dependency checks
passing and full normal/shuffled still running; those are not current acceptance.

Separate default-off `CSS_TELEGRAM_TASKS_REASSIGN_ENABLED` / `tasks.reassign`
consent requires work read, source modules and current private inbound/link/
delivery/account/chat/bot proof. Initial assignment consent grants no transfer
right. Native officer authority must cover the task's contributing unit; task
ownership or work-lead status alone is insufficient. Only To do/In progress/For
review tasks qualify, and the new active owner must differ from the current one
and already read every linked document. The bot grants no document access.

The form and exact private preview explicitly show the reset to To do, including
In progress and For review tasks. Preview identifies old/new owner, current/new
state, work/task/unit, unchanged deadline and bounded reason. Existing submission,
output, original proposal, required status, deadline and blocker/follow-up/
prerequisite/changed-decision information remain preserved. Source membership
rules determine the old/new owners' access; stored submissions stay in Office
Connect. Transfer does not resolve blockers, accept work or approve a document.

Native reassignment remains authoritative. Initial assignment and reassignment
share identity/access/snapshot/receipt routing, with separate native actions,
result codes, scopes/pilots and command protocols. Source/account/submission/
event changes, lost officer/new-owner rights, hidden documents, closed/completed
work and revoked/expired/restored contexts prevent stale transfer. Active formal
consolidation review starting before or after preview blocks bot amendments,
preserving dependent approvals. No native work/task service was changed.

Native source/event/audit/reminder effects, consumed preview, receipt and final
private handoff share one transaction. Audit/receipt/handoff failure rolls back;
duplicate/concurrent confirmations transfer once. Competing owner choices cannot
transfer the updated source again. Deletion cancels previews/clears targets to
fence ID reuse. Recovery checks current source view and reports recorded outcome
plus current owner/status without replay, including later source transfer/progress.

Isolated Python 3.11 verification: **1680 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **384 current shuffled checks** (seed 311) passed across
reassignment/initial-assignment/review/deadline/proposal services and phone forms,
menu/action engine, existing task actions and private meeting webhook handling.
**4 final normal phone checks** passed for reassignment and initial assignment.
Zero failures/errors/skips in all groups; groups overlap. Earlier focused transfer
service sample: 56 passed; combined transfer/initial-assignment/phone sample:
116 passed; initial wiring group: 104 passed.

Broad/shuffled collection preceded one wording-only refinement to the initial
assignment form: it now points to the separately consented reassignment flow
rather than saying all reassignment stays in Office Connect. Final four normal
phone cases cover both current forms after that refinement. All functional source
and the final three service cases (changed submission, missing access before
preview and contributing-unit officer positive) were present before broad/shuffled
collection. No functional code edits followed these groups.

Reports: `/tmp/telegram-task-reassign-regressions.xml`,
`/tmp/telegram-task-reassign-shuffled.xml` and
`/tmp/telegram-task-reassign-phone-final.xml`; all pass the JUnit no-skips gate.
Candidate 9.68 metadata/increase over actual main 9.59, locks/vendor integrity,
installed compatibility, AI contract, Python compilation, local Markdown links
and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. Earlier-head results are not current acceptance.

See [transfer behavior](TELEGRAM_TASK_REASSIGNMENT.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live cases
remain Pending. No provider call, production data, scheduler, monitor execution,
publication or activation occurred. Reopening/cancellation and formal-review
amendments remain separate source actions.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI, then continue the next explicitly requested feature.
Main merge, release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private accepted-task reopening — 2026-11-01

Owner requested the next feature after reassignment. Added `/task_reopen`, a
signed-in no-script reason form, `/taskreopen_preview`, exact private
`/taskreopen_confirm` and `/taskreopen_receipt` to review branch
`feat/telegram-private-work-lookup`, draft PR #572, candidate **9.69**. Actual main
remains `a7b9b38` (released 9.59), preserved on this branch. Deployment, preview
publication, activation and personal/live testing remain explicitly deferred.
Initial exact prior-head inspection found all functional/release metadata/
dependency/full normal/full shuffled/aggregate CI checks passing at `3bea6d1`.
Those checks establish the earlier candidate only, not this new head's acceptance.

Separate default-off `CSS_TELEGRAM_TASKS_REOPEN_ENABLED` / `tasks.reopen` consent
requires work read, work/document modules and original private inbound/link/
delivery/account/chat/bot proof. Native concerned case-officer or confirmed
work-lead authority is checked on every preparation/confirmation; task ownership
alone is insufficient. Only Done tasks qualify. Existing owner must still be
active and able to read every linked document. The bounded mandatory reason and
identified task/current owner/Done → In progress are shown before confirmation.

Confirmation uses the existing native `reopen` mutation. It preserves owner,
submission/output, deadline, required status, unit, original proposal and history.
Pending changed-decision reviews or unfinished prerequisites remain unresolved;
normal resubmission/acceptance blockers still apply. Source changes/reversion,
lost rights, missing/ineligible owner, hidden documents and revoked/expired/
restored contexts prevent stale writes. Active formal consolidation review begun
before or after preview blocks amendments to preserve dependent approvals.
Completed work must be reopened separately in Office Connect first; this task
action does not reopen the case or an official document.

The shared review adapter supplies source snapshots and receipt routing, with a
separate reopening action/result/scope/protocol. Native task/work services remain
unchanged. Source/event/audit/reminder effects, consumed preview, receipt and
private handoff commit atomically. Audit/receipt/handoff failure rolls back;
duplicate/concurrent confirmation reopens once. Deletion fences numeric-ID reuse.
Recovery checks current read/source view and reports later status without replay.

Expanded status initially exceeded Telegram's limit by 13 UTF-16 units. Removed
repeated per-feature relinking instructions while preserving every missing-consent
label and the shared account/relink footer. Current menu assertions require the
full reopening/work-read consent labels and the 4096-unit budget.

Isolated Python 3.11 verification: **1734 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **437 current shuffled checks** (seed 311) passed across
reopening/reassignment/initial-assignment/review/deadline/proposal services and
phone forms, menu/action engine, existing task actions and private meeting webhook
handling. Zero failures/errors/skips in both groups; groups overlap. Both include
the final native pending-direction/unfinished-prerequisite cases and the current
status budget fix. Earlier focused service sample: 49 passed; combined reopening/
review/menu/phone sample: 159 passed. No application source edits followed these
passing groups.

The initial shared review/menu/action run had one failure: expanded status was
4109 UTF-16 units, above Telegram's 4096 limit. The fix preserves each human consent
label and states relinking instructions once in the footer. Current budget and
visibility assertions remain; full reopening/work-read consent labels are also
asserted. The final groups cover this correction and both officer/lead phone flows.
No permission, workflow or no-skips assertion was weakened.

Reports: `/tmp/telegram-task-reopen-regressions.xml` and
`/tmp/telegram-task-reopen-shuffled.xml`; both pass the JUnit no-skips gate.
Candidate 9.69 metadata/increase over actual main 9.59, dependency locks/vendor
integrity, installed compatibility, AI contract, Python compilation, local Markdown
links and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. Earlier-head results are not current acceptance.

See [reopening behavior](TELEGRAM_TASK_REOPENING.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live cases
remain Pending. No provider call, production data, scheduler, monitor execution,
publication or activation occurred. Task cancellation, completed-work reopening
and amendments under active formal review remain separate source actions.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI, then continue the next explicitly requested feature.
Main merge, release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private officer task cancellation — 2026-11-01

Owner explicitly approved task cancellation. Added `/task_cancel`, a signed-in
no-script reason form, `/taskcancel_preview`, exact `/taskcancel_confirm` and
`/taskcancel_receipt` to review branch `feat/telegram-private-work-lookup`, draft
PR #572, candidate **9.70**. Actual main remains `a7b9b38` (released 9.59), preserved
on this branch. Deployment, preview publication, activation and personal/live
testing remain explicitly deferred. Initial prior-head inspection at `535ef54`
found metadata passing and the remaining checks still running; those are not
this candidate's acceptance.

Separate default-off `CSS_TELEGRAM_TASKS_CANCEL_ENABLED` / `tasks.cancel` consent
requires work read, source modules and current private inbound/link/delivery/
account/chat/bot proof. Native officer authority must cover the task's contributing
unit; work-lead/task-owner status alone is insufficient. Proposed/To do/In progress/
For review tasks qualify; Done/already-Cancelled tasks and completed/closed work
refuse the action. Preview identifies work/task/unit, required/optional flag,
retained owner, current → Cancelled, reason and completion/dependency effects.

Cancelled tasks are excluded from outstanding-contribution checks, including
required tasks. Cancellation does not accept output or satisfy dependencies
requiring its acceptance. Work completion and official document decisions remain
separate. Owner fields, previous submission/output, deadline, required status,
original proposal, blocker/follow-up/decision history and dependency edges are
preserved. Native cancellation can close unassigned tasks or tasks with ineligible
owners without granting access; actor view/officer checks still apply. Normal
membership can remove a former owner's work access without another source right.
Cancelled tasks cannot use the Done-task reopening command. No task is deleted.

The existing native `cancel` mutation remains authoritative; no native task/work
service changed. Shared review snapshots/receipt routing use separate cancellation
action/result/scope/protocol. Source/submission/work/history changes, lost officer
rights, hidden documents, source pauses and revoked/expired/restored context block
stale confirmation. Active formal consolidation review before or after preview
blocks amendments, preserving dependent approvals. Source/event/audit/reminder
effects, consumed preview, receipt and private handoff commit atomically. Audit/
receipt/handoff failure rolls back. Duplicate/concurrent confirmation cancels
once; deletion fences ID reuse. Recovery checks current source view and reports
recorded outcome/current state without replay.

Isolated Python 3.11 verification: **1788 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **490 current shuffled checks** (seed 311) passed across
cancellation/reopening/reassignment/initial-assignment/review/deadline/proposal
services and phone forms, menu/action engine, existing task actions and private
meeting webhook handling. Zero failures/errors/skips in both groups; groups
overlap. Earlier focused cancellation services: 46 passed; verified cancellation/
phone/menu group: 63 passed; shared review/reopening/menu/action wiring: 193 passed.
All functional source and final completion/dependency/blocker/optional/submission
cases preceded broad/shuffled collection. No application source edits followed
the passing groups.

The first combined phone run had two fixture failures: a copied selector still
pointed at the reopening form. Corrected it to the cancellation form without
weakening any assertions. The verified 63-case group and current broad/shuffled
runs use the corrected selector, exercise proposed and For review phone flows,
and preserve all CSRF/allowlist/source/no-provider/no-skips assertions.

Reports: `/tmp/telegram-task-cancel-regressions.xml`,
`/tmp/telegram-task-cancel-shuffled.xml` and
`/tmp/telegram-task-cancel-verified.xml`; all pass the JUnit no-skips gate.
Candidate 9.70 metadata/increase over actual main 9.59, locks/vendor integrity,
installed compatibility, AI contract, Python compilation, local Markdown links
and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. Earlier-head results are not current acceptance.

See [cancellation behavior](TELEGRAM_TASK_CANCELLATION.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live cases
remain Pending. No provider call, production data, scheduler, monitor execution,
publication or activation occurred. Completed-work/document lifecycle and
amendments under active formal review remain separate source workflows.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI, then continue the next explicitly requested feature.
Main merge, release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private current task review queue — 2026-11-01

Owner explicitly approved a review queue after task actions. Added `/review_queue
[BEFORE_ID]` and `/review_task WORK_ID TASK_ID` to review branch
`feat/telegram-private-work-lookup`, draft PR #572, candidate **9.71**. Actual main
remains `a7b9b38` (released 9.59), preserved on this branch. Deployment, preview
publication, activation and personal/live testing remain explicitly deferred.
Initial prior-head inspection at `74fe448` found functional/metadata/dependency
passing and normal/shuffled still running; those are not new-head acceptance.

Separate default-off `CSS_TELEGRAM_TASKS_REVIEW_READ_ENABLED` / `tasks.review.read`
metadata consent requires work read, source modules and current private inbound/
link/delivery/account/chat/bot proof. The consent explicitly covers task/work/
owner/deadline metadata; it grants no accept/return authority. Existing own-task,
search and brief projections are unchanged. Only submitted tasks with current
native case-officer or confirmed-work-lead review authority, source visibility,
open work, no active formal review and an eligible current owner are shown.
Owner/task-unit officer status alone is insufficient; hidden/unknown/ineligible
details share a neutral denial.

Rows show bounded task/work titles, IDs, owner display name/account and deadline.
Submission/output/blocker reasons stay in Office Connect. A source-blocked
acceptance can still permit return; each command hint also requires its separate
write scope/pilot. Queue-only consent gives source review guidance without write
commands. Offered existing start commands lead to the signed-in ID/reason form,
expiring private preview and exact confirmation; no read creates an operation,
preview, origin or source mutation. Fresh reads remove tasks after acceptance or
return and recheck source/host/scope/context changes.

SQL applies visibility and case coordinator authority before native bounded scan.
At most 200 permitted candidates are inspected in batches of 50; rows then pass
canonical work/open/formal-review/owner/native-action checks. Five-row/message
budgets and seek cursors avoid skips. An empty page can offer Continue when more
permitted source candidates remain after many fail eligibility; it never claims
global emptiness. A one-row lookahead verifies continuation. Hidden-source IDs
are excluded before scan limits. Queries/names/bodies are never retained in
projections, reads create no worker push, and duplicate updates are not replayed.
Current context is checked again before private reply handoff.

Isolated Python 3.11 verification: **1832 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **533 current shuffled checks** (seed 311) passed across
review queue/services/phone cases and all current task actions, menu/action engine,
existing task actions and private meeting webhook handling. Zero failures/errors/
skips in both groups; groups overlap. Both include final write-pilot guidance and
formal-review-after-earlier-list checks. Earlier focused queue services: 38 passed;
combined queue/menu/three phone flows: 51 passed; bot/link/menu wiring: 56 passed.
No application source edits followed the passing groups.

Phone cases cover read-only metadata consent and separately consented queue →
accept/return with the existing signed-in form, exact private preview, confirmation/
retry, current queue removal and disconnection denial. Native source/permission/
owner/blocker/formal-review guards, no source/prepared writes, private/direct/group/
topic boundaries, duplicate intake, ephemeral query/metadata, Unicode paging,
pre-limit visibility/authority filtering and bounded scan continuation pass.

Reports: `/tmp/telegram-review-queue-regressions.xml`,
`/tmp/telegram-review-queue-shuffled.xml` and
`/tmp/telegram-review-queue-verified.xml`; all pass the JUnit no-skips gate.
Candidate 9.71 metadata/increase over actual main 9.59, locks/vendor integrity,
installed compatibility, AI contract, Python compilation, local Markdown links
and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. Earlier-head results are not current acceptance.

See [review queue behavior](TELEGRAM_REVIEW_QUEUE.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live cases
remain Pending. No provider call, production data, scheduler, monitor execution,
publication or activation occurred. Native review/task/work services are unchanged.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI, then continue the next explicitly requested feature.
Main merge, release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private blocker and prerequisite lookup — 2026-11-01

Owner explicitly approved blocker/prerequisite lookup. Added `/task_blockers
WORK_ID TASK_ID [BEFORE_ID]` to review branch `feat/telegram-private-work-lookup`,
draft PR #572, candidate **9.72**. Actual main remains `a7b9b38` (released 9.59),
preserved on this branch. Deployment, preview publication, activation and personal/
live testing remain explicitly deferred. Initial prior-head `5941882` inspection
found metadata/dependency checks passing and functional/normal/shuffled still
running; those checks are not new-head acceptance.

Separate default-off `CSS_TELEGRAM_TASKS_BLOCKERS_READ_ENABLED` /
`tasks.blockers.read` metadata consent requires work read, source modules and
current private inbound/link/delivery/account/chat/bot proof. Existing own-task
and review details offer the hint only with this independent grant/pilot. Source
work/task visibility permits metadata reading; reviewer/officer authority is not
required merely to read. Existing own-task/search/brief projections are unchanged.

Reply shows native waiting/clear check, recorded-blocker and unresolved-direction
flags, permitted follow-up display name/account/date, and unfinished same-case
prerequisite IDs/titles/states/deadlines. Native decision/blocker checks supply
flags. Blocker/dependency reasons, decision/resolution/discussion notes, outputs
and submissions remain in Office Connect. Inactive or no-longer-permitted follow-up
accounts are neutral, while the permitted task's date remains visible. Hidden/
unknown/wrong-case targets and inconsistent foreign dependency edges share denial.

Only Done satisfies a prerequisite; Cancelled remains waiting. Source unblocking,
acceptance and changed-direction resolution update the next read. Completed work
and terminal tasks can be read as history with a lifecycle warning; lookup enables
no action, resolves nothing and changes no edge/deadline/task. Native source links
point to exact task anchors. Five-row/UTF-16-budget pages filter same-case and
non-Done state before seek/limit and avoid skips/duplicates. Empty cursor pages
never imply global completion; other task state/permissions/review rules still apply.

Reads remain in the incoming webhook transaction with context/grant/module recheck
before handoff, retain no query/name/body projection, and never enqueue or replay
worker pushes. No source mutation, operation, preview or origin is created. Native
task/work/blocker/decision services remain unchanged. Group/topic/direct contexts,
duplicate updates, revoked/restored links and changed bot proof remain fenced.

Isolated Python 3.11 verification: **1869 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **569 current shuffled checks** (seed 311) passed across
blocker/queue services and phone flows, all current task actions, menu/action
engine, existing task actions and private meeting webhook handling. Zero failures/
errors/skips in both groups; groups overlap. Earlier focused blocker services:
32 passed; combined blockers/phone/queue/menu group: 86 passed; bot/link/menu/queue
wiring: 96 passed. All final resolution freshness and independent hint cases were
present before broad/shuffled collection. No application source edits followed
these passing groups.

Phone cases use ordinary owner and lead with read-only consent, open the exact
source task anchor (detailed reason visible only there), verify no lookup mutation
of task/edges or prepared actions, and observe a separate native resolution on
fresh Telegram read before disconnect denial. Source/owner visibility, current
modules/scopes/context, historical state, foreign-edge denial, body exclusion,
accepted/cancelled prerequisites, direction resolution, Unicode seek paging and
private/direct/group/topic/duplicate boundaries pass. No permission/no-skips
assertion was weakened.

Reports: `/tmp/telegram-task-blockers-regressions.xml`,
`/tmp/telegram-task-blockers-shuffled.xml` and
`/tmp/telegram-task-blockers-verified.xml`; all pass the JUnit no-skips gate.
Candidate 9.72 metadata/increase over actual main 9.59, locks/vendor integrity,
installed compatibility, AI contract, Python compilation, local Markdown links
and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. Earlier-head results are not current acceptance.

See [blocker lookup behavior](TELEGRAM_TASK_BLOCKERS.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live cases
remain Pending. No provider call, production data, scheduler, monitor execution,
publication or activation occurred.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI, then continue the next explicitly requested feature.
Main merge, release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private blocker recording and clearing — 2026-11-01

Owner explicitly approved recording and clearing blockers. Added `/task_block` and
`/task_unblock`, separate signed-in no-script forms, exact private previews/
confirmation and receipts to review branch `feat/telegram-private-work-lookup`,
draft PR #572, candidate **9.73**. Actual main remains `a7b9b38` (released 9.59),
preserved on this branch. Deployment, preview publication, activation and personal/
live testing remain explicitly deferred. Initial prior-head `a2be3ff` inspection
found metadata passing and other checks running; those are not new-head acceptance.

Independent default-off `CSS_TELEGRAM_TASKS_BLOCK_ENABLED` / `tasks.block` and
`CSS_TELEGRAM_TASKS_UNBLOCK_ENABLED` / `tasks.unblock` require work read, source
modules and original private inbound/link/delivery/account/chat/bot proof. Metadata
lookup and other task grants grant neither write. Native task-owner/current-
follow-up/lead/concerned-officer authority is rechecked; noncoordinator recording
participants select only themselves. A coordinator may choose another active
person who already reads the case and every linked document; no access is granted.

Recording requires no existing blocker, an explicit follow-up person/exact date
and bounded reason. It refuses silent overwrite; existing-blocker amendments stay
in Office Connect or require a separate clearing first. Clearing requires a
recorded blocker and resolution reason, removes its follow-up fields, and keeps
native ability to clear despite an inactive former follow-up/task owner. Acting
user/source rights remain required. The exact preview shows actor-entered reason
and selected follow-up fields; old stored blocker details are hashed only and not
copied into Telegram. Native history retains the old and resolution details.

Task owner/state/submission/output, task deadline, dependency edges and pending
changed-direction history stay unchanged. Clearing one blocker does not resolve
prerequisites/decisions or bypass resubmission/acceptance checks. Done/Cancelled
tasks, completed/closed work and active formal consolidation review before/after
preview block amendments. Source/account/blocker changes, lost permissions,
revocation/pause/expiry/restore and cross-protocol contexts refuse stale actions.

Extracted `work_blockers.mutate_in_transaction` with strict caller-owned transaction
requirement; public `mutate` keeps its existing transaction wrapper and identical
native business rules. Telegram calls that helper so source/revision/event/audit,
preview consumption, receipt and private handoff are atomic. Audit/receipt/handoff
failure rolls back. Duplicate/concurrent confirmation changes once. Deletion
fences numeric-ID reuse; recovery reports recorded outcome/current flag without
replay or disclosure of stored blocker text, including later source changes.

Isolated Python 3.11 verification: **1961 broad regressions passed** across
`tests/test_telegram*.py`, `tests/test_work*.py`, audit-chain writers, deployment
and release checks. **659 current shuffled checks** (seed 311) passed across
blocker management/lookup, queue and all current task services/phone forms,
menu/action engine, existing task actions and private meeting webhook handling.
Zero failures/errors/skips in both groups; groups overlap. Earlier focused blocker
management services: 77 passed; combined service/phone/menu group: 97 passed;
native-work/menu/action wiring: 209 passed. All final changed-blocker and inactive-
former-owner clearing cases preceded broad/shuffled collection. No application
source edits followed these passing groups.

Native participant/coordinator/self-selection/member/document rules, no overwrite/
no-op, exact dates/strict fields, current source/context/terminal/formal-review
fences, unchanged prerequisites/changed direction with blocked resubmission,
strict caller-owned contract, audit/receipt/handoff rollback, concurrent retries,
ID reuse and later-current-state receipts pass. Two JavaScript-disabled phone
flows check separate scopes, prohibited other-person choice, CSRF/allowlists,
exact private preview/confirmation/retry, retained state/deadline/submission,
expired sessions and no outgoing provider calls. No native business rule or
permission/no-skips assertion was weakened.

Reports: `/tmp/telegram-blocker-manage-regressions.xml`,
`/tmp/telegram-blocker-manage-shuffled.xml` and
`/tmp/telegram-blocker-manage-verified.xml`; all pass the JUnit no-skips gate.
Candidate 9.73 metadata/increase over actual main 9.59, locks/vendor integrity,
installed compatibility, AI contract, Python compilation, local Markdown links
and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push. Earlier-head results are not current acceptance.

See [blocker management behavior](TELEGRAM_BLOCKER_MANAGEMENT.md) and the expanded
[pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live cases
remain Pending. No provider call, production data, scheduler, monitor execution,
publication or activation occurred. Dependency amendments remain separate source
workflows; this feature changes only recorded blocker/follow-up fields.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI, then continue the next explicitly requested feature.
Main merge, release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private task dependency management — 2026-11-01

Owner explicitly approved adding/removing task prerequisites. Implemented
`/task_dependency_add` and `/task_dependency_remove`, signed-in no-script forms,
exact private previews/confirmation and outcome recovery on review branch
`feat/telegram-private-work-lookup`, draft PR #572, candidate **9.74**. Actual main
remains `a7b9b38` (released 9.59), preserved on the review branch. Deployment,
preview publication, activation and personal/live testing remain deferred.

Independent default-off `CSS_TELEGRAM_TASKS_DEPENDENCY_ADD_ENABLED` /
`tasks.dependency_add` and `CSS_TELEGRAM_TASKS_DEPENDENCY_REMOVE_ENABLED` /
`tasks.dependency_remove` require work-read consent and current private inbound/
link/delivery/account/bot/chat proof. Other task/blocker/metadata scopes grant
neither action. Native current work-lead/concerned case/task-officer authority
must permit the active dependent task; ownership or follow-up responsibility
alone is insufficient. Both tasks must currently be readable in the same work.

Exact preview shows dependent/prerequisite IDs, titles, states, dependency
direction, consequences and mandatory actor-entered reason. It never projects
stored submissions, output criteria, blocker reasons or discussion. Adding
refuses self/duplicate/cross-work/cancelled-prerequisite links and cycles of any
length. Done prerequisites are allowed and labelled already satisfied. Removing
requires the exact existing link and can remove a cancelled prerequisite. Only
one edge/dependent revision/native history changes; other task fields, upstream
task, deadlines, blockers and changed-decision history stay unchanged. Removal
does not auto-submit or bypass remaining native submission/acceptance guards.
Done/Cancelled dependents, closed/completed work and active formal consolidation
review before/after preview refuse bot amendments.

Current task/work/document digest, full prerequisite record, source history and
same-work edge graph fence stale previews, including graph changes without task
revision/event changes. The adapter calls the existing native caller-owned
mutation inside the generic transaction. Source/task/edge/event/audit, consumed
preview, receipt and webhook reply handoff are atomic; failures roll back and
concurrent retry changes once. No native mutation or permission rule changed.

Additive nullable `telegram_operation.dependency_task_id` migrates idempotently
before trigger creation, preserving older operations. Pending previews are
cancelled/scrubbed if either task is deleted; target deletion clears both pointers,
prerequisite deletion clears its pointer and marks recovery, fencing numeric-ID
reuse. Retained-key cleanup clears both. Recovery reports original outcome and
current link/status or deletion with current source view, without replay.

Expanded menu status shortens repeated work-read prerequisite wording while
retaining each feature and full missing action consent. The upgrade test now
simulates the new trigger/column's absence and checks unchanged old operations.

Isolated Python 3.11 verification: **2072 broad regressions passed**
across Telegram, native work, audit-chain writers, deployment and release checks.
**766 shuffled current task/action/menu/phone checks** (seed 311)
passed. **318 combined dependency/phone/shared/native-work checks**
also passed, with a separate **1 maximum-origin menu/status budget check**.
All groups have zero failures/errors/skips; groups overlap. The final menu boundary
case was added after broad/shuffled collection and passed separately. No application
source edits followed the passing final combined/broad/shuffled groups.

Both 390×844 JavaScript-disabled phone flows, independent consent/pilots, current
coordinator-only/source rules, exact direction, self/cross-work/duplicate/cancelled/
acyclic guards, Done prerequisites/cancelled-link removal, stale tasks/work/docs/
graph/formal review/context, native remaining submission gates, audit/receipt/
handoff rollback, concurrent retries, both task deletion/ID reuse, retention and
later-current-state recovery pass. Initial checks caught the expanded missing-
consent status budget and a schema-upgrade fixture missing the new trigger; the
status was shortened and the upgrade fixture extended, then passing groups reran.
No native rule, permission assertion or no-skips gate was weakened.

Reports: `/tmp/telegram-dependency-regressions.xml`,
`/tmp/telegram-dependency-shuffled.xml`,
`/tmp/telegram-dependency-verified-final.xml` and
`/tmp/telegram-dependency-menu-limit.xml`; all pass the JUnit no-skips gate.
Candidate 9.74 metadata over actual main 9.59, dependency locks/vendor integrity,
installed compatibility, AI contract 1.12.0, Python compilation, local Markdown
links and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push; prior-head evidence is not current acceptance.

See [dependency behavior](TELEGRAM_DEPENDENCY_MANAGEMENT.md) and
[pending live acceptance](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live rows
remain Pending. No real Telegram message/provider registration, production data,
scheduler/monitor execution, deployment, publication or activation occurred.
Initial prior-head `936b7ab` inspection found metadata/dependency audit passing
and normal/shuffled/avatar checks running; those are not new-head acceptance.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI and continue only the next explicitly requested feature.
Main merge/release, preview publication, activation and live testing remain
deferred until the owner's later instruction.


## Private work and task comments — 2026-11-01

Owner explicitly approved work/task discussion posting. Implemented `/work_comment`
and `/task_comment`, signed-in JavaScript-free preparation, exact private previews/
confirmation and receipt recovery on branch `feat/telegram-private-work-lookup`,
draft PR #572, candidate **9.75**. Actual main remains `a7b9b38` (released 9.59),
preserved on the review branch. Deployment, preview publication, activation and
personal/live testing remain explicitly deferred.

Independent default-off `CSS_TELEGRAM_WORK_COMMENT_ENABLED` / `work.comment` and
`CSS_TELEGRAM_TASKS_COMMENT_ENABLED` / `tasks.comment` require separate work-read
consent and current private inbound/link/delivery/account/bot/chat proof. Neither
another task scope nor one comment scope grants the other. Private webhook-only
handling rejects group/topic/direct-worker paths. Consent grants no source access.

Native current work visibility, including every linked document, permits informal
discussion; task ownership/lead/officer status is not required simply to post.
Work-level comments accept no task; task comments require an exact task in that
work. Each form takes only target IDs and plain text, up to 1,000 characters with
normalized line endings. Unsupported reply/mention/edit/status/approval fields and
controls are refused. Literal @name creates no mention. The exact preview shows
target titles/IDs/current states and complete actor-entered text with visibility
notice; stored discussion, submissions, output and blocker reasons are not copied.

A comment creates native immutable message/revision history, normal permitted
follower notices and the author's observed-revision marker. Task/work/document
state, revisions, deadlines, ownership, submission, blockers, dependencies, events
and formal approvals remain unchanged. Native discussion stays available on
completed work, Done/Cancelled tasks and under active formal review. Changed
source after preview still requires a fresh preview; unrelated new comments do
not invalidate each other. No reply, mentions, edits, follow preference, digest
setting or access grant is added. Independently configured existing digests may
later include normal source notices; no scheduler/digest/provider is executed here.

Extracted strict caller-owned `work_discussion.post_in_transaction`; the public
`post` wrapper keeps its transaction and native body. AST comparison after SQL
indentation normalization confirms identical posting logic. The adapter uses that
helper inside generic confirmation, so comment/revision/follower notices/author
read marker, operation comment ID, preview consumption, receipt and reply handoff
commit atomically. Notice/receipt/handoff failure rolls back; retries/concurrent
confirmation post once. Native author-only edits and reply/mention rules remain
available unchanged to existing source callers.

Additive nullable `telegram_operation.comment_id` migrates before triggers and
preserves old operations. Pending task deletion cancels/scrubs task previews;
work deletion cancels/scrubs comment previews and clears routing/identifier fields,
fencing numeric-ID reuse. Native immutable history/FKs protect committed source
references. Retention clears comment/source routing IDs. Recovery checks current
source/thread/original author and reports recorded outcome, link/current revision
without stored text or replay. A later source edit changes only the reported
revision. Pending deleted-source recovery stays cancelled without describing a
replacement. Schema upgrade now simulates absence of the new column/trigger and
checks older operations acquire no new comment identifier.

Isolated Python 3.11 verification: **2229 broad regressions passed**
across Telegram/native work, integration submission API/MCP submissions, audit-chain
writers, deployment and release checks. **857 current shuffled
comment/dependency/blocker/task/action/menu/phone checks** (seed 311) passed.
**300 combined comment/phone/shared/native-work checks**
and an earlier **49 phone/menu/action/budget group** passed.
All groups have zero failures/errors/skips and overlap. All final comment/source-
access/line-ending/deletion assertions preceded broad/shuffled collection; no
application source edits followed these passing final groups.

Ordinary-reader and every-linked-document/source access, separate scopes/pilots,
strict thread/input boundaries, literal mentions, normalized text, native follower/
author-read effects, unchanged business state/reviews, terminal/formal discussion,
independent comments, current source/context/restore fences, native caller-owned
contract, atomic notice/receipt/handoff rollback, retries/concurrency, deletion/ID
reuse, retention and later edited-revision recovery pass. Both 390×844 JavaScript-
disabled phone flows pass CSRF/allowlists, exact text/target previews, confirmation/
retry, unchanged tasks/work and expired sessions with no outgoing calls. Expanded
menu/status fit the maximum supported origin. Initial checks required extending
the schema-upgrade fixture for the new column/trigger and respecting native lead
linked-document eligibility and append-only events in synthetic fixtures. Pending
work deletion now explicitly asserts the existing cancelled receipt and cleared
routing, without describing a reused ID. No native constraint, permission or
no-skips assertion was relaxed.

Reports: `/tmp/telegram-comment-regressions.xml`,
`/tmp/telegram-comment-shuffled.xml`, `/tmp/telegram-comment-verified-final.xml`
and `/tmp/telegram-comment-phone-wiring.xml`; all pass the JUnit no-skips gate.
Candidate 9.75 metadata over actual main 9.59, dependency locks/vendor integrity,
installed compatibility, AI contract 1.12.0, Python compilation, local Markdown
links and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push; prior-head evidence is not current acceptance.

See [comment behavior](TELEGRAM_COMMENT_MANAGEMENT.md) and
[pending live acceptance](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live rows
remain Pending. No real Telegram message/provider registration, production data,
scheduler/monitor execution, deployment, preview publication or activation occurred.
Initial prior-head `1e1063e` inspection found metadata/dependency audit/avatar
functional checks passing and normal/shuffled checks running. Those are not
new-head acceptance.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI and continue only the next explicitly requested feature.
Main merge/release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private work and task replies — 2026-11-01

Owner explicitly approved replying to existing work/task comments. Implemented
`/work_reply` and `/task_reply`, signed-in no-script forms, exact private previews/
confirmation and recovery on branch `feat/telegram-private-work-lookup`, draft
PR #572, candidate **9.76**. Actual main remains `a7b9b38` (released 9.59), preserved
on the review branch. Deployment, preview publication, activation and personal/live
testing remain explicitly deferred.

Independent default-off `CSS_TELEGRAM_WORK_REPLY_ENABLED` / `work.reply` and
`CSS_TELEGRAM_TASKS_REPLY_ENABLED` / `tasks.reply` each require work-read consent
and current private inbound/link/delivery/account/bot/chat proof. Other comment/
task/read scopes enable neither reply, and one reply scope grants neither the
other nor ordinary comment posting. Groups/topics/direct-worker paths are refused.

Native current work visibility, including every linked document, permits informal
replies; ordinary source readers need no task-owner/lead/officer role. Selecting
work/task/parent grants no access. Exact parent ID must exist in the same selected
work-level or same-task discussion; cross-work/work-vs-task/other-task/missing
parents are refused. Same-thread replies to replies remain allowed. The form
accepts exact target IDs, parent ID and plain text up to 1,000 characters, normalizes
line endings and rejects controls/unsupported fields. Literal @name adds no mention.

Preview shows work/task IDs/titles/current states, exact parent number/current
revision/source link and complete actor-entered reply with visibility/notice
effects. Parent text/author names and other stored discussion/submission/output/
blocker contents stay in Office Connect. The full parent record is hashed only;
parent edits before preview pull or confirmation refuse stale input. Fresh preview
shows the new revision. Unrelated discussion remains independent. Current work/
task/document digest/history, source rights, modules, scopes/pilots, expiry and
original context are rechecked; revocation/account change/disconnect/restore/pause
cannot revive stale replies.

Uses the existing unchanged native `work_discussion.post_in_transaction` with
exact parent and no mentions. One immutable reply/revision, normal permitted
follower/eligible parent-author notices and author-read marker are created. Native
notice deduplication applies; inactive/no-longer-permitted parent authors and
self-replies create no parent-author notice. No follow/access/notification setting
is added, and no digest/scheduler/provider is enabled/executed. Work/task/document
state, revisions, ownership, submissions, blockers, dependencies, deadlines, events
and formal review/approvals stay unchanged. Native informal discussion remains
available on terminal work/tasks and under active formal review; changed source
still requires a fresh preview. Mentions, edits and stored discussion reads remain
source workflows.

Reply/history/notices/read marker, saved comment identifier, preview consumption,
receipt and private reply handoff are atomic; failures roll back and retries/
concurrent confirmation post once. Existing comment receipt/retention metadata is
reused; no source mutation logic, new table or identifier column was introduced.
Deletion and work-read-revocation fences include both reply scopes. Native
append-only parent history and FKs protect parent/thread deletion/ID reuse, with
constraints intact. Recovery checks source/thread/original author/nonempty parent,
reports original reply outcome/parent/link/current reply revision, and never
projects saved parent/reply text or posts again. A later native author edit changes
only the reported reply revision. Ordinary post forms now point to separate reply
commands while retaining their strict no-parent contract.

The native discussion page now displays comment numbers and current revisions
so the reply target can be selected from visible source metadata without inspecting
a URL. Both final phone flows verify that source label before preparing the reply.

Isolated Python 3.11 verification: **2337 broad regressions passed**
across Telegram/native work, integration submission API/MCP submissions, audit-chain
writers, deployment and release checks. **963 current shuffled
reply/comment/dependency/blocker/task/action/menu/phone checks** (seed 311) passed.
Focused reply services: **104 passed**; earlier phone/shared/menu/
maximum-origin group: **49 passed**, with **47
earlier shared wiring checks**. All groups have zero failures/errors/skips and
overlap. Core reply behavior and service cases were fixed before broad/shuffled
collection. Visible source comment numbers/revisions and their phone assertions
were added afterward and verified separately by **2 final
390×844 JavaScript-disabled phone flows**. No source edits followed those final
phone checks or the completed broad/shuffled groups.

Exact thread/work/task/parent boundaries, ordinary-reader/current document access,
independent scopes/pilots, strict plain fields/literal mentions/normalized text,
hash-only parent storage, stale edited-parent pulls/confirmations and fresh revision
previews, replies to replies, eligible/no-access/inactive/self parent notices,
unchanged business/formal/terminal source state, independent comments, current
context/revoke/restore fences, atomic notice/receipt/handoff rollback, retries/
concurrency, immutable parent/FK protection, retention and edited-reply revision
recovery pass. Both final phone cases verify native source ID/revision discovery,
separate grants/menu/forms, CSRF/strict parent/thread fields, exact full text/parent
preview, confirmation/retry, unchanged work/tasks, no mentions/outgoing calls and
expired sessions. No native rule, source constraint, permission or no-skips gate
was changed or weakened.

Reports: `/tmp/telegram-reply-regressions.xml`,
`/tmp/telegram-reply-shuffled.xml`, `/tmp/telegram-reply-focused.xml`,
`/tmp/telegram-reply-phone-wiring.xml`, `/tmp/telegram-reply-phone-final.xml` and
`/tmp/telegram-reply-wiring.xml`; all pass the JUnit no-skips gate.
Candidate 9.76 metadata over actual main 9.59, dependency locks/vendor integrity,
installed compatibility, AI contract 1.12.0, Python compilation, local Markdown
links and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push; prior-head evidence is not current acceptance.

See [reply behavior](TELEGRAM_REPLY_MANAGEMENT.md) and
[pending live acceptance](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live rows
remain Pending. No real Telegram message/provider registration, production data,
scheduler/monitor execution, deployment, preview publication or activation occurred.
Initial prior-head `7c0e8a5` inspection found metadata/dependency audit/avatar
functional checks passing and full normal/shuffled checks running; those are not
new-head acceptance.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI and continue only the next explicitly requested feature.
Main merge/release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private author-owned comment editing — 2026-11-01

Owner explicitly approved editing their own work/task comments. Implemented
`/work_comment_edit` and `/task_comment_edit`, signed-in no-script forms, exact
private previews/confirmation and recovery on branch
`feat/telegram-private-work-lookup`, draft PR #572, candidate **9.77**. Actual main
remains `a7b9b38` (released 9.59), preserved on the review branch. Deployment,
preview publication, activation and personal/live testing remain deferred.

Independent default-off `CSS_TELEGRAM_WORK_COMMENT_EDIT_ENABLED` /
`work.comment_edit` and `CSS_TELEGRAM_TASKS_COMMENT_EDIT_ENABLED` /
`tasks.comment_edit` require work-read consent and current private inbound/link/
delivery/account/bot/original chat proof. Other comment/reply/task/read grants
provide neither edit; one edit scope grants neither the other nor post/reply
creation. Group/topic/direct-worker paths are refused. Consent grants no access.

Only the original author with current work/every-linked-document access may edit,
including their own replies. Reader/lead/officer/technical administrator status
cannot override authorship. Exact comment must be in the selected work-level or
same-task thread. Form takes exact source IDs/current comment revision and complete
plain replacement text (up to 1,000 characters), normalizes line endings and refuses
controls, unsupported parent/mention/progress fields, invalid/stale revisions and
unchanged text. Visible source comment number/revision supports selection.

Preview shows exact target, current → next revision, unchanged reply parent if any,
source link and full replacement text with visibility notice. Old text/history
and mentioned identities stay in Office Connect. The current comment/mention
metadata is hashed only; older revision contents are not fetched. Existing
structured mentions are preserved via native mentions=None and currently validated
before preview/confirmation; inactive/no-access mentions block editing, including
eligibility lost after preview without a source revision change. Their count alone
is shown. Literal @name adds no mention. Amend mention selection in source if needed.

One immutable revision is added; original comment, author, timestamp, parent and
all old revisions remain intact. Native edit notice/author-read behavior applies,
without new follower/reply notices or notification preferences. Work/task/document
status, revisions, ownership, submissions, blockers, dependencies, deadlines, events
and formal review/approvals remain unchanged. Native informal editing can remain
available on completed work, terminal tasks and under active formal review. Unrelated
comments remain independent. Newer edits before preview retrieval/confirmation
require review of the latest revision and a fresh preview; no later text is overwritten.
Current source/module/scope/pilot/context/expiry/revoke/account/disconnect/restore
fences remain enforced.

Extracted strict caller-owned `work_discussion.edit_in_transaction`; public `edit`
retains its wrapper and identical native edit body (AST parity verified). Revision,
retained mentions/native notice/read effects, recorded edit revision, consumed
preview, receipt and private reply handoff commit atomically. Failures roll back;
duplicate/concurrent confirmation adds one revision once. Native source constraints
and authorship/history/mention behavior remain unchanged for existing callers.

Additive nullable `telegram_operation.comment_revision` migrates before triggers
and leaves older operations unchanged/null. Existing comment_id stores the selected
comment; the recorded saved revision is retained separately from current source
revision. Deletion/revocation fences include both edit scopes. Work deletion and
retained-key cleanup clear identifier/revision/routing fields; native immutable
history/FKs protect source references. Recovery checks current source/thread/author
and reports original edit revision/current revision plus a link, without stored
text/replay/overwrite. A later native edit to revision 3 leaves an earlier operation
reported as recorded 2/current 3. Existing comment/reply forms now link to separate
edit commands and keep their original field contracts.

Shared status lists the repeated work-read prerequisite once when both action and
read consent are missing, while retaining every feature/full missing action consent
and the separate Work lookup consent. This fixes the maximum-origin message budget
without hiding availability details. Schema-upgrade coverage simulates absence of
the new column and checks that old pending operations receive no saved edit revision.

Isolated Python 3.11 verification: **2466 broad regressions passed**
across Telegram/native work, integration submission API/MCP submissions, audit-chain
writers, deployment and release checks. **1090 current shuffled
edit/reply/comment/task/action/menu/phone checks** (seed 311) passed.
**337 combined edit/phone/shared/native-work checks** passed,
including both final inactive-mention-after-preview cases. Earlier focused edits:
**123 passed**; earlier phone/shared/menu/budget group:
**49 passed**. All groups have zero failures/errors/skips and
overlap. All final service/phone cases preceded broad/shuffled collection; no
application source edits followed the passing final groups.

Original-author authority against reader/lead/officer/technical-admin overrides,
exact source/thread/revision selection, plain/no-op refusal, stale preview retrieval/
confirmation and fresh revision, old immutable history/reply parent, retained
mentions/current eligibility before/after preview, native notice/read effects,
unchanged terminal/formal/business state, current source/context/revocation/restore
fences, strict caller-owned contract, notice/receipt/handoff rollback, retries/
concurrency, retention and recorded-versus-current revision recovery pass.
Both 390×844 JavaScript-disabled phone flows verify source comment ID/revision,
independent grants/menu/forms, CSRF/strict fields, other-author/stale revision
refusal, full exact replacement preview, confirmation/retry, old history, unchanged
work/tasks, no mentions/outgoing calls and expired sessions. Native discussion and
submission API/MCP callers pass with the identical public edit body. Initial shared
wiring exposed the expanded maximum-origin status budget; the repeated work-read
prerequisite is now listed once without hiding any feature or missing action
consent. Final combined/broad/shuffled groups include that passing budget case.
No native constraint, author/permission assertion or no-skips gate was weakened.

The initial broad attempt was interrupted after the 8.8 GiB temporary volume filled
with retained synthetic test databases (browser crashes and SQLite disk-full setup
errors; 1982 reported cases, 2 failures/229 errors). Its report is retained separately
as `/tmp/telegram-comment-edit-regressions-disk-full-interrupted.xml` and is not
acceptance evidence. Removed only completed/interrupted synthetic pytest directories,
preserving XML reports, and reran the entire unchanged broad command with
`--basetemp=/workspace/office-test-tmp/comment-edit-regressions` on the larger
workspace volume. The passing broad count above is from that clean rerun.
`docs/CLOUD_WORKSPACE.md` now records capacity checks, separate larger-volume
pytest scratch paths for concurrent runs, report preservation and clean reruns.

Reports: `/tmp/telegram-comment-edit-regressions.xml`,
`/tmp/telegram-comment-edit-shuffled.xml`, `/tmp/telegram-comment-edit-verified.xml`,
`/tmp/telegram-comment-edit-focused.xml` and
`/tmp/telegram-comment-edit-phone-wiring.xml`; all pass the JUnit no-skips gate.
Candidate 9.77 metadata over actual main 9.59, dependency locks/vendor integrity,
installed compatibility, AI contract 1.12.0, Python compilation, local Markdown
links and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push; prior-head evidence is not current acceptance.

See [editing behavior](TELEGRAM_COMMENT_EDITING.md) and
[pending live acceptance](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live rows
remain Pending. No real Telegram message/provider registration, production data,
scheduler/monitor execution, deployment, preview publication or activation occurred.
Initial prior-head `6a83c07` inspection found metadata/dependency audit/avatar
functional checks passing and full normal/shuffled checks running; those are not
new-head acceptance.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI and continue only the next explicitly requested feature.
Main merge/release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Colleague mentions in comments and replies — 2026-11-01

Owner explicitly approved colleague mentions in work/task comments and replies.
Added optional explicit selection to the existing `/work_comment`, `/task_comment`,
`/work_reply` and `/task_reply` forms/preview/confirmation protocols on branch
`feat/telegram-private-work-lookup`, draft PR #572, candidate **9.78**. Actual main
remains `a7b9b38` (released 9.59), preserved on this branch. Deployment, preview
publication, activation and personal/live testing remain explicitly deferred.

Independent default-off `CSS_TELEGRAM_WORK_MENTIONS_ENABLED` / `work.mentions`
requires work-read consent plus the applicable existing post/reply permission and
pilot. Auxiliary consent alone cannot post/reply/edit or grant source access; one
posting grant alone cannot select colleagues. Unmentioned posts remain available
without auxiliary consent. Existing text edits retain their original strict fields
and preserve existing mention metadata using native current eligibility checks.

New source-only GET loader within the signed-in forms accepts original private
request/source IDs, never draft text, CSRF/action keys or selected people in the
URL. It prepares/posts nothing. Current work/task/optional-parent scope is verified
before native `work_updates.candidates` returns only active current readers of
that work and every linked document. No directory before selection, on unavailable
source, or without mention consent/pilot. No person is preselected. Main POST fields,
CSRF/key/origin checks remain separate. Optional repeated mentions are declared
only for these comment/reply routes; other keys stay single-valued/allowlisted and
unrelated shared forms retain their contracts. Body/field limits bound selection.

Up to 20 distinct strict account IDs normalize in sorted order; malformed,
duplicate, over-limit, inactive and nonreader selections are refused. Full selected
account/role/active/resource/display-name snapshots bind the exact private preview.
Message plus each selected name/account are displayed, with native notice/no-access
effects. Any name/current source eligibility change before pull/confirmation
requires a fresh preview, including document-access loss without revision change.
Stored parent/discussion/submission contents remain in Office Connect. Oversized
Unicode previews refuse rather than silently dropping people or message text.

Existing unchanged native `work_discussion.post_in_transaction` receives validated
IDs. Message/revision/structured mentions, normal permitted notices/author-read
marker, consumed preview, receipt and private handoff commit atomically. Notice/
receipt/handoff failure rolls back all; duplicate/concurrent confirmation posts
once. Native parent/follower/mention priority deduplicates one person/message;
self mention records metadata without a self-notice. No follow/notification setting,
source membership/access, external destination or scheduler/digest/provider execution
is added. Existing independent digest policies remain separate. Task/work/document
state, revisions, ownership, submissions, blockers, dependencies, deadlines, events
and formal review/approvals stay unchanged; native informal terminal/formal discussion
behavior is preserved.

Current auxiliary/base/read scopes and pilots, source rights/modules, recipient
names/eligibility, expiry and original account/bot/chat/context are rechecked.
Revoking auxiliary consent cancels/scrubs pending previews in all four posting flows
conservatively, including unmentioned pending previews; fresh unmentioned posting
remains available under its own grants. Existing edit previews/committed messages
keep their own permissions. Pause, disconnect, restore and context loss cannot
produce stale selected-mention creation. Core receipts remain source/thread/author
bound, report original post/current revision without stored recipient names, and
never replay notices. Existing deletion/retention rules remain intact. No new
business action, source mutation rule/table or receipt identifier was introduced.

Isolated Python 3.11 verification: **2604 broad regressions passed**
across Telegram/native work, integration submission API/MCP submissions, audit-chain
writers, deployment and release checks. **1227 current shuffled
mention/edit/reply/comment/task/action/menu/phone checks** (seed 311) passed.
**148 final mention/phone/menu/budget checks** passed,
alongside **4 dedicated phone flows** and **239
earlier shared action/menu/unmentioned comment/reply/budget checks**. All groups
have zero failures/errors/skips and overlap. All final service/phone assertions
preceded broad/shuffled collection; no application source edits followed these
passing final groups.

All four posting modes, independent auxiliary/base/read consent/pilots, empty/
loaded/source-scoped/paused choices, strict/duplicate/20-person selection, current
name/active/work/every-document eligibility (including permission loss without
source revision), revoke/pause/expiry/disconnect/restore, native mention/follower/
parent notice priority/deduplication and self behavior, unchanged source/access/
preferences, atomic notice/receipt/handoff rollback and concurrent/repeated
confirmation pass. Four 390×844 JavaScript-disabled phone cases verify exact consent,
source-ID-only loader URLs with no prepared/posting effects, blank default choices,
CSRF/allowlists, invalid recipients, full message/name/account preview, confirmation/
retry, unchanged work/tasks, native mention/notice rows, no outgoing calls and
expired sessions. Existing unmentioned posts/replies, mention-preserving text edits
and unrelated shared-form defaults remain protected by regressions.

Initial new-test assertions expected a text reply after disconnect/restore and
used an ambiguous selector for the new GET+POST forms. They now explicitly assert
no inline response/no source mutation after context loss, and select the POST form
for its CSRF/origin/key; native no-response and strict field behavior were preserved.
No native constraint, permission/eligibility assertion or no-skips gate was weakened.

Reports: `/tmp/telegram-mentions-regressions.xml`,
`/tmp/telegram-mentions-shuffled.xml`, `/tmp/telegram-mentions-verified-complete.xml`,
`/tmp/telegram-mentions-phone-final.xml` and `/tmp/telegram-mentions-wiring.xml`;
all pass the JUnit no-skips gate. Long concurrent suites use separate workspace
`--basetemp` paths per CLOUD_WORKSPACE.md; completed synthetic databases are removed
after keeping reports. No temporary-volume exhaustion occurred in these runs.
Candidate 9.78 metadata over actual main 9.59, dependency locks/vendor integrity,
installed compatibility, AI contract 1.12.0, Python compilation, local Markdown
links and whitespace pass. Existing Starlette/httpx deprecation warning remains.
Full exact-head repository normal/shuffled/dependency/container/aggregate CI still
requires inspection after push; prior-head evidence is not current acceptance.

See [mention behavior](TELEGRAM_COLLEAGUE_MENTIONS.md) and
[pending live acceptance](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All live rows
remain Pending. No real Telegram message/provider registration, production data,
scheduler/monitor execution, deployment, preview publication or activation occurred.
Initial prior-head `cb192da` inspection found metadata/dependency audit/avatar
functional checks passing and full normal/shuffled checks running; those are not
new-head acceptance.

Next: inspect fresh exact-head full repository normal/shuffled/dependency/
container/aggregate CI and continue only the next explicitly requested feature.
Main merge/release, preview publication, activation and personal/live testing
remain deferred until the owner's later instruction.


## Private own discussion inbox — 2026-11-02

Owner approved a private inbox for their mentions/unread discussion updates.
Implemented `/my_updates [all|mentions|replies|following] [BEFORE_ID]` and
`/update_status NOTICE_ID` on branch `feat/telegram-private-work-lookup`, draft
PR #572, candidate **9.79**. Deployment, preview publication, activation and
personal/live testing remain explicitly deferred.

Reconciled current main `adb83b4` (code version 9.60, merged seasonal PR #578)
into this review branch as merge `1f834c4`. Preserved both runtime feature sets,
seasonal preparation notes and every main changelog entry exactly (AST comparison).
Shared release/status/cache conflicts were corrected locally, with no unresolved
markers pushed. No seasonal/Telegram preview was replaced or feature activated.
Initial previous draft head `808777d` had all metadata/dependency/full normal/full
shuffled/required/avatar functional checks passing; that is previous-head evidence,
not acceptance of the new merged feature head. Main deployment was not inspected.

Independent default-off `CSS_TELEGRAM_WORK_UPDATES_READ_ENABLED` /
`work.updates.read` requires work-read consent, enabled source work/documents,
current private inbound/link/delivery/account/bot/chat proof and webhook replies.
Other task/comment/reply/mention/read grants provide no inbox delegation. Inbox
consent grants no post/edit/reply/mention/follow/read-marker or source access change.
Group/topic/direct-worker paths cannot retrieve or replay a private inbox reply.

Queries bind notice recipient to the current linked user. Foreign/missing/hidden
notice details have the same neutral denial, even for case leads/admins. Current
native work/every-linked-document visibility and same-work task resolution apply
on each request. Terminal work/task discussion stays readable if source access
permits it. Metadata includes own notice ID/reason, work/task ID/title, comment ID,
notice/current comment revisions, native timestamp/read status and exact source
link. No comment/parent text, authors, recipient names, submission/output or hidden
counts are projected. Comment body and task submission/output columns are never
read; a SQLite authorizer guard executes the real renderer on that same connection.

Unread semantics match native observed revision < notice revision. Later source
edits show distinct notice/current revisions. Source-managed read status removes
an entry from the unread list; its own detail can still report already read.
Telegram lookup marks nothing read and creates no source mutation, prepared action,
follow/preference, new notice or scheduled/outgoing push. Discussion content and
read-state management remain Office Connect actions.

Own/unread/category/source-visibility SQL filters precede a bounded 200-candidate
scan (50-row batches), native current visibility checks and six-entry lookahead.
Pages show up to five UTF-16-budgeted entries. Last-shown seek IDs preserve category;
long Unicode pages and bounded scans keep continuation without false global empty
claims or hidden counts. Each page/detail is rendered from current source, never
cached private projections. Current scopes/pilots/modules/context/bot are rechecked;
revoke/pause/disconnect/restore prevent stale reads. Duplicate webhook IDs reply
once; queries/source names/text are not retained in update/delivery descriptors.
Existing routing metadata is unchanged. Rendering requires the intake transaction;
no source or Telegram schema changes were introduced.

Status header/footer wording was shortened to fit the additional feature at the
maximum supported origin while preserving every availability/missing-consent item.
The actual main 9.60 seasonal source/appearance checks are included alongside
Telegram/native work verification on this combined candidate.

Isolated Python 3.11 verification: **2683 broad regressions passed**
across Telegram/native work, submission API/MCP submissions, audit-chain writers,
deployment/release and actual-main seasonal/appearance checks. **1283
current shuffled inbox/comment/task/action/menu/phone/seasonal checks** (seed 311)
passed. **67 current focused inbox/phone/menu/budget/seasonal checks**
passed; earlier focused inbox group: **35 passed**. All groups have
zero failures/errors/skips and overlap. All final SQL-minimization/authorizer and
service/phone assertions preceded broad/shuffled collection; no application source
edits followed passing final groups.

Own-recipient isolation against foreign/lead IDs, current work/every-document scope,
strict filters/IDs, exact source links, native notice-vs-current revision/read state,
no source/read-marker writes, bounded and Unicode seek continuation, no retained
query/body projection, no comment-body/task-submission/output SQL reads (real same-
connection authorizer), terminal visibility, current scopes/pilots/modules/origin/
account/bot/context, groups/topics/direct/duplicate/no-push paths and link consent
pass. Three 390×844 JavaScript-disabled phone flows cover mention/reply/follow
notice creation in synthetic source data, independent read grants/menu/list/detail,
no Telegram marking, exact source content navigation, native source-managed read
state, unchanged tasks and disconnect. Initial status budget failure was fixed by
shortening repeated header/footer wording while preserving every feature/consent
item; final groups include the passing maximum-origin budget check.

Merge reconciliation preserves actual-main seasonal runtime and all release entries;
version.py parses, release metadata passes against adb83b4/9.60, and conflict-marker/
whitespace checks pass. No native read/history/permission assertion or no-skips gate
was weakened. Reports: `/tmp/telegram-discussion-updates-regressions.xml`,
`/tmp/telegram-discussion-updates-shuffled.xml`,
`/tmp/telegram-discussion-updates-current.xml` and
`/tmp/telegram-discussion-updates-focused.xml`; all pass the JUnit no-skips gate.
Concurrent long runs use separate workspace --basetemp paths per CLOUD_WORKSPACE.md;
completed synthetic databases are removed after reports are preserved. No disk-full
interruption occurred. Candidate 9.79 metadata, locks/vendor integrity, installed
compatibility, AI contract 1.12.0, compilation, Markdown links and whitespace pass.
Existing Starlette/httpx deprecation warning remains. New exact-head full repository
normal/shuffled/dependency/container/aggregate CI still requires inspection after
push; green previous-head 808777d checks are not new-head acceptance.

See [discussion inbox behavior](TELEGRAM_DISCUSSION_INBOX.md) and
[pending live acceptance](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md). All new live rows
remain Pending. No real Telegram message/provider registration, production data,
scheduler/monitor execution, deployment, preview publication or activation occurred.

Next: inspect new exact-head full repository normal/shuffled/dependency/container/
metadata/aggregate CI, keep main freshness, and continue only the next explicitly
requested feature. Main merge/release, preview publication, activation and personal/
live testing remain deferred until the owner's later instruction.


## Explicit own-notice read acknowledgement — 2026-11-02

Owner: Office Connect maintainers; implementation agent Codex. Status: in review
on `feat/telegram-private-work-lookup`, draft PR #572, candidate **9.80**.
User approved building the next Telegram feature; all deployment, preview publication,
activation and personal/live testing remain deferred.

Added `/update_read` with a signed-in no-script form taking one own notice ID and
exact notice revision, private `/updateread_preview`, five-minute confirmation and
`/updateread_receipt` recovery. Independent `work.updates.acknowledge` and default-off
`CSS_TELEGRAM_WORK_UPDATES_ACKNOWLEDGE_ENABLED` require both work/inbox read scopes
and pilots. Own recipient, current work/every-linked-document/thread, source metadata,
read marker and latest comment revision are rechecked. Revoke of either prerequisite
scrubs pending previews. Current private account/bot/context/module/reply-mode guards
apply throughout. Main companion refinements #579 (`25fe812`, 9.61) are merged into
the review branch; actual released entries and runtime changes are preserved.

Native `mark_read_in_transaction` advances only the selected notice revision using
the existing monotonic per-comment/per-account read marker. Notice 1/current comment
2 records read 1: the native unread notice leaves the list, while revision 2 is not
acknowledged. Changed source/read markers require a fresh preview. Already-read
notices need no new action. Preview/receipt metadata contains no discussion bodies,
author identities or task submissions. Source/read marker, operation receipt and
webhook handoff share one transaction; faults roll back and retries do not replay.
Receipt distinguishes recorded acknowledgement from current comment/read revision.
No bulk read, other-recipient changes, comment/notice/history/task/event/approval,
follow or notification-preference changes. Reading lookups still mark nothing read;
their footer now points to /menu for separately permitted actions.

Behavior: [read acknowledgement](TELEGRAM_UPDATE_READ.md). Live checklist includes
two new acknowledgement rows, both Pending. Local verification is synthetic and
blocks outgoing providers. Final verification evidence follows.
No live data, real messages/provider registration, host changes, scheduler execution,
preview replacement, activation, main push/merge or deployment.


Isolated verification: **2788 broad checks passed**, zero failures/errors, across
Telegram/native work, submission API/MCP, audit-chain writes, deployment/release,
seasonal/appearance and companion changes. That raw report also records **one
intentional opt-in companion browser skip** because its file was manually selected.
The exact skipped check was then explicitly enabled and **passed separately (1)**
through the same credential-filtered wrapper using a temporary early pytest hook
that sets only CSS_AVATAR_BASELINE; that hook was removed. The broad raw report is
not claimed as a passing no-skips gate. The fresh standard affected shuffled group
(seed 311) has **955 passed, zero failures/errors/skips**, and passes the JUnit gate.
Earlier focused **114**, lookup/acknowledgement **189**, and final status-budget/phone
**17** checks pass their no-skips gates; groups overlap. All final application edits
precede the completed broad/current shuffled runs. Reports:
`/tmp/telegram-update-read-broad-current.xml`,
`/tmp/telegram-update-read-shuffle-clean.xml`,
`/tmp/telegram-update-read-final-focus.xml`,
`/tmp/telegram-update-read-wording-final.xml`,
`/tmp/telegram-update-read-budget-final.xml` and
`/tmp/telegram-update-read-avatar-optin.xml`.

The maximum-origin status test initially found 4247 UTF-16 units; repeated
permission wording was shortened with an explicit “needs = missing consent” legend,
retaining every feature/permission and the unchanged 4096-unit assertion. The
registered-adapter expectation now includes the new action. Exploratory interrupted
runs are not counted as passing evidence. No disk-full interruption occurred;
separate workspace scratch directories were used and completed synthetic databases
are removed after reports are preserved. The existing Starlette/httpx deprecation
warning remains. Candidate 9.80 release metadata against main 25fe812/9.61,
lock inputs, all five vendor integrity groups, installed compatibility, AI contract
1.12.0, compilation, actual-main released-entry preservation and whitespace pass.
Markdown link checks cover the changed handoff/behavior documents.

Next: inspect new exact-head complete repository normal/shuffled/dependency/container/
metadata/aggregate CI after remote save, keep main freshness and continue only the
next requested feature. Earlier af51001 checks are green but are not acceptance for
this new head. Main push/merge/release, preview publication, activation and personal/
live testing remain deferred. All new live checklist rows remain Pending.


## Own discussion follow/unfollow management — 2026-11-02

Owner: Office Connect maintainers; implementation agent Codex. Status: in review
on `feat/telegram-private-work-lookup`, draft PR #572, candidate **9.81**.
User approved follow/unfollow for work and task discussions. One independently
consented `work.follow` capability and default-off CSS_TELEGRAM_WORK_FOLLOW_ENABLED
pilot manage the linked account's own preference; separate work read is required.
No inbox/read-acknowledgement grant is inferred or needed for this native preference.
`/discussion_follow` opens a signed-in no-script form for exact work, optional task
and Follow/Unfollow choice, followed by private preview, five-minute confirmation
and non-replaying receipt. Work-wide follows include all task discussions; a task
unfollow does not override work-wide coverage, and work unfollow retains task follows.
Existing direct mention/reply notices, prior unread notices, read markers and delivery
preferences stay unchanged. Native future notices require current source access.
No transport is enabled. Deployment, preview publication, activation and personal/
live testing remain deferred. Local checks use synthetic data and blocked providers.
Final verification evidence and next action follow.


Final isolated Python 3.11 verification: **1208 regressions passed** across follow/
inbox/read acknowledgement, discussion writers/mentions, action/link/menu/private
webhook/task/dependency flows, native work/channels, submission API/MCP, audit writers,
deployment bundle and release checks. **903 affected shuffled checks passed**
(seed 311). Both have zero failures/errors/skips and pass the JUnit gate; groups
intentionally overlap. Earlier focused follow group: **72 passed**; four no-script
phone cases plus menu/maximum-origin checks: **15 passed**; initial budget/adapter
checks: **2 passed**. The corrected disconnect assertion explicitly checks one
appended native `telegram_disconnect` audit record while preserving all business
source/follow data; its isolated check passed before final groups. Exploratory
interrupted runs are not counted as passing evidence. No application source edits
followed completed final groups.

All four exact work/task Follow/Unfollow paths, own-account isolation, strict scope/
choice/no-op handling, work-wide/task overlap, future native notice behavior,
unchanged old notices/read markers and direct mention/reply behavior pass. Current
work/every-document access, grant/pilot/module/bot/account/generation/context,
expiry/restore/disconnect/private protocol checks, actual-connection SQL authorizer,
atomic native/receipt/handoff faults, concurrent confirmation, duplicate webhook,
current-versus-recorded receipts, unrelated-account follows and retention pass.
The native `follow` wrapper retains its behavior and delegates to a transaction-only
helper; native work/channels and integration regressions pass. No permission,
coverage, atomicity, audit-chain or no-skips assertion was bypassed.

Reports: `/tmp/telegram-discussion-follow-regressions-final.xml`,
`/tmp/telegram-discussion-follow-shuffled-final.xml`,
`/tmp/telegram-discussion-follow-focus.xml`,
`/tmp/telegram-discussion-follow-phone.xml`,
`/tmp/telegram-discussion-follow-budget.xml` and
`/tmp/telegram-discussion-follow-disconnect.xml`. Separate workspace scratch paths
prevent small-/tmp exhaustion; completed synthetic data is removed after reports
are preserved. No disk-full interruption occurred. Release metadata 9.81 over
actual main 25fe812/9.61, lock inputs, five vendor integrity groups, installed
compatibility, AI contract 1.12.0, compilation, released-entry preservation,
Markdown links and whitespace pass. Existing Starlette/httpx deprecation warning
remains. Previous exact-head 133d6f0 full CI is green; it is not new-head acceptance.

See [following behavior](TELEGRAM_DISCUSSION_FOLLOWING.md) and the updated pending
live checklist. No actual source/host data, real message/provider registration,
configuration/secret, scheduler, preview, activation or main deployment was touched.
Next: inspect new exact-head complete repository normal/shuffled/dependency/container/
metadata/aggregate CI after remote save, retain current main, and continue only the
next requested feature. Main push/merge/release, preview publication, activation
and personal/live testing remain deferred. Both new live acceptance rows are Pending.


## My followed discussions lookup — 2026-11-02

Owner: Office Connect maintainers; implementation agent Codex. Status: in review
on `feat/telegram-private-work-lookup`, draft PR #572, candidate **9.82**. User
approved a private list of own saved work-wide/task-specific discussion follows,
coverage explanation and source/control links. Independent work.follows.read consent
and default-off CSS_TELEGRAM_WORK_FOLLOWS_READ_ENABLED require work read. Lookup
changes no preferences, notices or read state, creates no origin/draft/operation,
and enables no provider/scheduler. Existing follow controls require separate
work.follow grant/pilot and original private origin; links prefill source IDs only.
Deployment, preview publication, activation and personal/live testing remain deferred.
Final verification and next action follow.


Final isolated Python 3.11 verification: **1315 regressions passed** across followed
lookup, follow/unfollow, inbox/read acknowledgement, discussion writers/mentions,
action/link/menu/private meeting webhook/bot/task/dependency flows, native work/
channels, submission API/MCP, audit-chain writes, deployment bundle and release
checks. **1010 affected shuffled checks passed** (seed 311). Both reports have zero
failures/errors/skips and pass the JUnit gate; groups overlap. Earlier current
focused group **81 passed**, six new-list/existing-follow phone checks **6 passed**,
and menu/maximum-origin group **11 passed**, each with no failures/errors/skips.
All final application and test edits preceded collection of the final groups;
only documentation/PR evidence changed afterward.

Own saved rows/current every-document rights, explicit work-wide/task coverage,
strict SQLite composite cursor bounds and filters, multi-work seek ordering,
Unicode/max-origin/control-link budget continuation, SQL visibility before bounded
native scan, no global-empty claim at scan bounds, legacy cross-work references,
fresh titles/follow state, current private context/grants/pilots/modules, restore/
disconnect/bot/direct/duplicate/no-push behavior and independent linking pass.
A SQLite authorizer on the actual renderer connection rejects all discussion,
notice/read-marker and mention table reads plus task submission/expected-output
columns. Lookup snapshots show no preference/read/source changes or action/origin
creation. Control links require separate work.follow consent/pilot and prefill
only source IDs; two 390×844 JavaScript-disabled phone cases cover read-only links
and explicit existing preview/confirmation with refreshed saved rows. Four existing
work/task Follow/Unfollow phone flows also pass. Opening a source discussion retains
its normal native read-management behavior; following-control GETs mutate nothing.

The new callback test exposed a pre-existing numeric comparison of a missing chat
ID in private action routing. The guard now checks supported command/context before
comparison, so unsupported callbacks remain ignored. The visibility-fixture setup
was corrected to commit synthetic inserts before native transaction-owning helpers;
no source permission, paging, audit, atomicity or no-skips assertion was weakened.
The initial exploratory report is not counted as passing evidence.

Reports: `/tmp/telegram-followed-discussions-regressions.xml`,
`/tmp/telegram-followed-discussions-shuffled.xml`,
`/tmp/telegram-followed-discussions-current.xml`,
`/tmp/telegram-followed-discussions-phone.xml` and
`/tmp/telegram-followed-discussions-budget.xml`. Separate workspace scratch paths
avoid small-/tmp exhaustion; completed synthetic databases are removed after reports
are preserved. No disk-full interruption occurred. Candidate 9.82 release metadata
over actual main 25fe812/9.61, lock inputs, five vendor integrity groups, installed
compatibility, AI contract 1.12.0, compilation, exact actual-main released-entry
preservation, Markdown links and whitespace pass. Existing Starlette/httpx deprecation
warning remains. At start, prior head 50869d2 functional/metadata/dependency checks
were green and full normal/shuffled CI were running; none is new-head acceptance.

See [followed discussions behavior](TELEGRAM_FOLLOWED_DISCUSSIONS.md) and the updated
pending live checklist. No real Telegram message/provider registration, production
source/host configuration, secret, scheduler, preview, activation, main push/merge or
deployment was changed. Next: inspect new exact-head complete repository normal/
shuffled/dependency/container/metadata/aggregate CI after remote save, retain main
freshness and continue only the next requested feature. Publication, activation and
personal/live testing remain deferred; both new live checklist rows stay Pending.


## Private exact-thread discussion text search — 2026-11-02

Owner: Office Connect maintainers; implementation agent Codex. Status: in review
on `feat/telegram-private-work-lookup`, draft PR #572, candidate **9.83**. User
approved searching comments/replies with limited text excerpts and source links.
Independent work.discussion.search consent and default-off
CSS_TELEGRAM_WORK_DISCUSSION_SEARCH_ENABLED require separate work read. One exact
work-level discussion or task thread is selected before any body search; only current
revisions match a literal 2–80-character Unicode-casefold phrase. Queries/excerpts
are ephemeral; no read state, follow, notice, source record, draft/operation or
provider/scheduler is changed. Deployment, preview publication, activation and
personal/live testing remain deferred. Final verification and next action follow.


Final isolated Python 3.11 verification: **1386 regressions passed** across discussion
search/followed lists/follow management/inbox/read acknowledgement, discussion writers/
mentions, metadata search, action/link/menu/private meeting webhook/bot/task/dependency
flows, native work/channels, submission API/MCP, audit-chain writes, deployment bundle
and release checks. **1081 affected shuffled checks passed** (seed 311). Both reports
have zero failures/errors/skips and pass the JUnit gate; groups overlap. Initial
search service group **48 passed**, phone/metadata-search/menu group **34 passed**,
and maximum-origin menu group **11 passed**, each passing the no-skips JUnit gate.
All final application/test changes preceded the completed final groups; only
handoff/behavior/PR documentation changed afterward.

Exact work-level versus task/reply scope, current-only revision refresh, literal
SQL metacharacters and Unicode casefold expansion, bounded late-match excerpts,
strict source/phrase/SQLite seek grammar, preserved scope/query continuation and
max-origin Unicode reply budgets pass. Native hidden/missing/cross-work denial is
proved before any body query with a SQLite body-read denial authorizer. A separate
authorizer on the actual renderer connection forbids author-ID, task submission/
output and notice/read/follow table reads; returned match rows contain only ID,
reply indicator, current revision and bounded excerpt. Metadata/inbox/follow/write
scopes do not grant text search, and /find remains metadata-only. Source snapshots
and Telegram descriptors prove no read/preference/source writes, origin/draft/
operation creation, queued push or retained plaintext query/excerpt. Current source/
document/grant/pilot/module/account/bot/restore/disconnect/private/context and
duplicate-update guards pass. Two 390×844 JavaScript-disabled phone cases cover
explicit text consent, work/task current parent/reply excerpts, omitted history/
other threads, exact full-source navigation, unchanged read/notice/follow/source
state, metadata isolation and disconnect. Source discussion pages retain their
normal native read behavior; search itself marks nothing read.

Reports: `/tmp/telegram-discussion-search-regressions.xml`,
`/tmp/telegram-discussion-search-shuffled.xml`,
`/tmp/telegram-discussion-search-focus.xml`,
`/tmp/telegram-discussion-search-phone.xml` and
`/tmp/telegram-discussion-search-budget.xml`. Separate workspace scratch paths keep
synthetic data off small /tmp; completed databases are removed after reports are
preserved. No interrupted/disk-full test run or skipped check occurred. Candidate
9.83 release metadata against actual main 25fe812/9.61, lock inputs, five vendor
integrity groups, installed compatibility, AI contract 1.12.0, compilation, exact
actual-main released-entry preservation, Markdown links and whitespace pass. The
existing Starlette/httpx deprecation warning remains. At start, prior head 487633e
functional/metadata/dependency checks were green and full normal/shuffled CI were
running; those are not acceptance for this new head.

See [discussion search behavior](TELEGRAM_DISCUSSION_SEARCH.md) and the updated
pending live checklist. App query/excerpt processing is ephemeral; text already
sent to Telegram remains in that chat and cannot be retracted by scope revocation.
No real provider registration/message, production source/host/secret/configuration,
scheduler, preview, activation, main push/merge or deployment changed. Next: inspect
new exact-head complete repository normal/shuffled/dependency/container/metadata/
aggregate CI after remote save, keep current main and continue only the next requested
feature. Publication, activation and personal/live testing remain deferred. Both
new live acceptance rows remain Pending.


## Private selected discussion thread and message reading — 2026-11-02

Owner: Office Connect maintainers; implementation agent Codex. Status: in review
on `feat/telegram-private-work-lookup`, draft PR #572, candidate **9.84**. User
approved opening a selected comment and replies through private bounded pages.
Independent work.discussion.read consent and default-off
CSS_TELEGRAM_WORK_DISCUSSION_READ_ENABLED require work read. Current source/exact
message metadata is checked before body SQL. Selected previews/direct replies,
parent/nested navigation, full current messages in revision-bound 900-character
parts and source links create no read/preference/source change or operation/origin.
Search/inbox grants do not imply reading; search links appear only with a current
independent read grant/pilot. Text/query processing is ephemeral in the app, while
delivered text remains in Telegram. Deployment, preview publication, activation
and personal/live testing remain deferred. Final verification and next action follow.


Final isolated Python 3.11 verification: **1448 regressions passed** across thread/
message reading, discussion search/followed lists/follow management/inbox/read
acknowledgement, discussion writers/mentions, metadata search, action/link/menu/
private meeting webhook/bot/task/dependency flows, native work/channels, submission
API/MCP, audit-chain writes, deployment bundle and release checks. **1143 affected
shuffled checks passed** (seed 311). Both reports have zero failures/errors/skips
and pass the JUnit gate; groups overlap. Initial reader group **60 passed**, phone/
existing-search/menu group **61 passed**, maximum-origin menu group **11 passed**,
and combined Unicode/max-origin thread/part/search-link integration group **2 passed**.
All pass the JUnit no-skips gate. All final application/test edits preceded the
completed final groups; only documentation/PR evidence changed afterward.

Exact selected/direct/nested/same-scope parent reading, no sibling/other-thread
expansion, defensive legacy cross-work references, current-only root/reply refresh,
complete five-part Unicode/newline/NUL/control text, stale revision refusal before
body SQL, unavailable parts, strict IDs/seek/part grammar and SQLite bounds pass.
Native source/selected-message denial is proved before body SQL. A real-renderer
SQLite authorizer rejects comment-author ID, task submission/output and notice/
read/follow table reads. Read-only snapshots show no source/read/preference writes,
origin/draft/operation creation, queued pushes or retained body/query projections.
Independent search/inbox/write scopes do not grant reading. Search View thread
links require a current separate read grant/pilot, and max-origin Unicode thread/
part/search-link budgets preserve continuation. Current work/every-document rights,
private/grant/pilot/module/account/bot/restore/disconnect/context and duplicate
webhook guards pass. Two 390×844 JavaScript-disabled phone flows cover work/task
independent consent, selected/direct/nested/parent views, complete parts, a native
intervening edit, refused old continuation/current reopen, full-source navigation
and unchanged native read state. Source discussion pages retain normal read behavior;
Telegram reading itself marks nothing read.

Reports: `/tmp/telegram-discussion-read-regressions.xml`,
`/tmp/telegram-discussion-read-shuffled.xml`,
`/tmp/telegram-discussion-read-focus.xml`,
`/tmp/telegram-discussion-read-phone.xml`,
`/tmp/telegram-discussion-read-budget.xml` and
`/tmp/telegram-discussion-read-integration-budget.xml`. Separate workspace scratch
paths keep synthetic databases off small /tmp; completed data is removed after
reports are preserved. No interrupted/disk-full run or skipped test occurred.
Candidate 9.84 release metadata over actual main 25fe812/9.61, lock inputs, five
vendor integrity groups, installed compatibility, AI contract 1.12.0, compilation,
exact actual-main released-entry preservation, Markdown links and whitespace pass.
Existing Starlette/httpx deprecation warning remains. At start, prior head d349e13
functional/metadata/dependency checks were green and full normal/shuffled CI were
running; those are not acceptance for this new head.

See [discussion reading behavior](TELEGRAM_DISCUSSION_READING.md) and updated pending
live acceptance. App body/query processing is ephemeral; already delivered Telegram
text cannot be retracted by revoking future access. No real provider registration/
message, production source/host/secret/configuration, scheduler, preview, activation,
main push/merge or deployment changed. Next: inspect new exact-head complete repo
normal/shuffled/dependency/container/metadata/aggregate CI after remote save, retain
main freshness and continue only the next requested feature. Publication, activation
and personal/live testing remain deferred. Both new live checklist rows stay Pending.


## Reply shortcuts from private discussion views — 2026-11-03

Owner: Office Connect maintainers; implementation agent Codex. Status: in review
on `feat/telegram-private-work-lookup`, draft PR #572, candidate **9.85**. User
approved opening existing reply forms from thread views with work/task/parent IDs
prefilled. Links require the matching current work.reply or tasks.reply grant/pilot
in addition to the view's existing read/work access. No new scope, command, origin,
draft, write helper or permission expansion is introduced. Existing private request,
empty entered text/mentions, CSRF, exact preview/current parent revision and native
confirmation/receipt rules remain required. Deployment, preview publication, activation
and personal/live testing stay deferred. Final verification follows.


Final isolated Python 3.11 verification: **873 regressions** and **832 shuffled checks** (seed 311) passed with zero failures, errors or skips; both JUnit gates pass and groups overlap. Focused checks: 77 passed; phone flows: 8 passed. Four new 390×844 no-script cases cover work/task and selected/direct-reply shortcuts, source-only prefill, no implicit origin or operation, CSRF/strict fields, exact preview and one confirmed native post with retry safety. Service checks cover current matching grants/pilots, opposite-scope denial, lost document access, parent changes before and after preview, unchanged read/source state and maximum-origin Unicode paging/part budgets. No final application/test changes followed the completed groups.

Reports: `/tmp/telegram-reply-shortcuts-regressions.xml`, `/tmp/telegram-reply-shortcuts-shuffled.xml`, `/tmp/telegram-reply-shortcuts-focus.xml` and `/tmp/telegram-reply-shortcuts-phone.xml`. Release metadata 9.85 against main 25fe812/9.61, dependency locks, vendor integrity, pip compatibility, AI contract, compilation, main release history, links and whitespace pass. Existing Starlette/httpx deprecation warning remains. Prior head d2f999f CI was green, which does not establish acceptance for the new head.

Next: inspect CI for the new head and continue the next requested feature. Deployment, activation, preview publication and personal/live testing remain deferred. New live checklist rows remain Pending. See [reply shortcuts](TELEGRAM_REPLY_SHORTCUTS.md).

### Telegram fresh-session review — November 3, 2026

- Inspected draft PR #572 at `3cea8f5`; clean review branch
  `feat/telegram-private-work-lookup`. Fetched main remains `25fe812` (9.61).
- Exact-head [CI run 41569265716](https://github.com/jongsky25/css-is/actions/runs/41569265716)
  passed normal/shuffled Python 3.11 suites and their no-skips/AI evidence gates,
  dependency/container audit, release metadata and aggregate Required checks.
- Separate [avatar acceptance run 41569265827](https://github.com/jongsky25/css-is/actions/runs/41569265827)
  failed in installation: Chromium and chromium-common
  `156.0.8078.73-1~deb13u1` unavailable (apt exit 100). Functional tests did not
  run. This confirms the blocker persists on the documentation head.
- Recommended next feature, awaiting owner approval: bounded private discussion
  browsing by work/task scope, listing current top-level comments with older-page
  navigation and links into existing selected threads/message parts/reply forms.
  Reuse independent discussion-reading consent and current native source checks;
  browsing must leave notices/read/follow state unchanged. Existing commands need
  a comment ID or search phrase, so browsing fills the discovery gap.
- No application/workflow change or local application test in this review.
  Deployment, preview publication, activation, real messages, personal/live tests
  and main merge remain deferred. Fix browser availability without weakening
  gates before claiming complete acceptance. This documentation save starts fresh
  checks; the results above belong only to `3cea8f5`.

### Discussion browsing delivered — November 3, 2026

- Codex, draft PR #572, review branch `feat/telegram-private-work-lookup`,
  candidate **9.86**, based on main `25fe812`. Owner approved implementation.
- Added [discussion browsing](TELEGRAM_DISCUSSION_BROWSING.md):
  `/discussion_browse WORK_ID work|TASK_ID [before:COMMENT_ID]`, current top-level
  comments only, three bounded previews plus lookahead, older seek pages and
  existing thread/message/source/conditional reply navigation. Reuses reading
  consent/pilot and native source checks before body SQL. No new grant, storage,
  notices/read/follow changes or outgoing activation.
- **291 regressions passed**, including **6 phone flows**; **285 shuffled checks
  passed** (seed 311), no failures/errors/skips. Groups overlap. Reports:
  `/workspace/browse-regressions.xml`, `/workspace/browse-shuffled.xml` (local).
  Extended shared guard/projection tests cover browsing; dedicated cases cover
  strict grammar, current revisions, exact scope, root-only seek completeness,
  maximum-origin Unicode budgets with reply links, empty pages, source checks
  before body SQL and no persisted text/state changes. Two existing no-script
  phone flows now enter through browsing. Earlier attempts had a missing scratch
  parent and then a test update-ID collision; corrected before passing reruns.
- Release increase/metadata, locks, vendor integrity, compatibility, AI contract,
  compilation, YAML/relative documentation links and whitespace passed. Existing
  Starlette/httpx deprecation warning remains. No full local repository suite run.
- Avatar workflow setup now installs the fixed browser revision selected by the
  hashed Playwright lock and exposes its executable as `chromium` for existing
  scripts. The unavailable rolling Debian Chromium pin is removed. A local
  alias/version/headless launch passed with Chrome for Testing 151.0.7922.34;
  all functional/visual gates remain. Actual Python 3.12 container setup and avatar
  acceptance require fresh CI; this is not a claim those tests passed locally.
- Next: inspect new exact-head normal/shuffled/dependency/container/metadata/
  aggregate and avatar acceptance CI after push. Deployment, previews, activation,
  real messages, personal/live testing and main merge remain deferred.

### Inbox and followed-discussion navigation delivered — November 3, 2026

- Codex, `feat/telegram-private-work-lookup`, draft PR #572, candidate **9.87**
  on main `25fe812`. Owner approved this increment.
- [Navigation guide](TELEGRAM_DISCUSSION_NAVIGATION.md): `/my_updates` and
  `/update_status` offer exact current-comment thread commands; `/my_follows`
  offers exact saved-work/task browse commands. Current independent reading
  consent/pilot is required for shortcuts. Destination commands recheck current
  source and private context. Work-wide follow coverage does not expand the
  work-level browse shortcut into task rows. Metadata views query no bodies and
  change no notices, read markers, follows, origins or operations.
- **302 regressions passed**, including **10 phone flows**; **292 shuffled
  checks passed** (seed 311), no failures/errors/skips. Earlier **159 focused**
  and **10 phone** checks passed. Groups overlap. Local JUnit reports are
  `/workspace/nav-regressions.xml`, `/workspace/nav-shuffled.xml`,
  `/workspace/nav-focused.xml`, `/workspace/nav-phone.xml`. Coverage includes
  independent consent/pilots, grant/pilot removal, current versus notice revision,
  body-SQL denial on metadata views, source loss on cached commands, work/task
  scope, unchanged state and Unicode/maximum-origin paging with shortcuts.
- Release metadata/increase, lock inputs, vendor integrity, compatibility, AI
  contract, compilation, relative documentation links and whitespace passed.
  Version/changelog/service-worker cache synchronized at 9.87. No dependencies,
  schema, runtime module, permission or pilot added. Existing Starlette/httpx
  deprecation warning remains. Full local repository suites were not run.
- Inspected previous application head `df55759`: full [CI run 41578060290](https://github.com/jongsky25/css-is/actions/runs/41578060290)
  passed. [Avatar run 41578060479](https://github.com/jongsky25/css-is/actions/runs/41578060479)
  installed its locked browser successfully, then passed **131 tests** before
  `test_native_visibility_and_touch` failed with `Page.evaluate: Target crashed`
  on the profile animation query. Visual steps were skipped. The log establishes
  a browser crash, not a failed business assertion or its root cause. No avatar
  test, gate or resource setting was changed in this navigation increment.
- Next: inspect fresh exact-head complete CI and avatar acceptance after this
  save; investigate any continuing native browser crash before promotion.
  Deployment, preview publication, activation, real messages, personal/live
  testing and main merge remain deferred.

### Inbox acknowledgement shortcut delivered — November 3, 2026

- Codex, draft PR #572, `feat/telegram-private-work-lookup`, candidate **9.88**,
  main `25fe812`. Owner approved this increment.
- Unread `/update_status` details offer a [notice-prefilled acknowledgement
  form](TELEGRAM_UPDATE_READ.md) only with current independent acknowledgement
  consent/pilot. URL contains notice ID and notice revision only. No private
  origin, operation, preview or read marker is created by listing/opening it.
  Start `/update_read`, prepare the signed-in CSRF-protected form, then review
  and confirm the exact private preview. Notice revision remains distinct from
  newer current text. Existing authority, stale checks, atomic native markers and
  retry/receipt behavior are unchanged. Already-read details hide the shortcut.
- **400 regressions passed**, including **6 phone flows**; **394 shuffled checks
  passed** (seed 311), no failures/errors/skips. **5 supplementary shortcut checks
  passed** after strengthening maximum-origin/Unicode coverage. Groups overlap.
  Reports (local): `/workspace/ack-shortcuts-regressions.xml`,
  `/workspace/ack-shortcuts-shuffled.xml`, `/workspace/ack-shortcuts-budgets.xml`.
  Six no-script 390×844 work/task mention/reply/following flows cover no-origin
  GET, source-only prefill, CSRF/strict fields, unchanged pre-confirmation state,
  exact confirmation, retry/receipt, hidden shortcut after acknowledgement and
  already-read/revoked cached forms. Expanded phone fixtures were corrected for
  test rate-limit isolation and the existing forbidden-response behavior before
  the final passing rerun; no application limits or guards were changed.
- Release metadata/increase, locks, vendor integrity, compatibility, AI contract,
  compilation, relative documentation links and whitespace passed. Release
  metadata/changelog/service-worker cache synchronized at 9.88. No dependencies,
  schema, native write service, new permission or pilot added. Existing
  Starlette/httpx deprecation warning remains. Full local repository suites unrun.
- Prior head `3dc7600` [full CI](https://github.com/jongsky25/css-is/actions/runs/41593251822)
  passed. [Avatar acceptance](https://github.com/jongsky25/css-is/actions/runs/41593251795)
  again passed installation and 131 tests before the native visibility test
  reported `Page.evaluate: Target crashed`. Root cause remains unproven; no
  avatar gate or resource setting changed in this increment.
- Next: inspect fresh exact-head complete CI and avatar acceptance after push.
  Deployment, previews, activation, real messages, personal/live testing and
  main merge remain deferred. Hosted acceptance checklist remains Pending.

### Own-message edit shortcuts delivered — November 3, 2026

- Codex, draft PR #572, `feat/telegram-private-work-lookup`, candidate **9.89**,
  main `25fe812`. Owner approved this increment.
- [Own-message shortcuts](TELEGRAM_COMMENT_EDITING.md) in browsing, selected
  threads/direct replies and current message parts require matching independent
  work/task edit consent/pilot and exact own-author/source/revision predicate.
  No author ID/label is projected; absent/opposite edit grants avoid author-column
  SQL. URLs carry source IDs/current revision only; replacement text stays empty.
  Listing/opening creates no origin, preview, operation or edit. Existing private
  request, strict signed-in CSRF form, ownership/source/revision revalidation,
  exact preview, confirmation, native history/mentions/read rules and receipts
  remain authoritative. Cached forms cannot overwrite newer native edits.
- With edit controls enabled, selected/direct-reply thread previews are bounded
  at 60/45 characters to preserve paging with combined Reply/Edit URLs and maximum
  numeric IDs/revisions/origin. Full 900-character message parts and their revision
  boundaries are unchanged. Permission changes cannot shift those boundaries.
- **539 regressions passed**, including **10 phone flows** (four edit work/task
  top-level/reply flows, two reading and four reply shortcut flows). **529 shuffled
  checks passed** (seed 311), no failures/errors/skips. **30 combined shortcut/phone
  checks passed** before the broader runs; groups overlap. Reports (local):
  `/workspace/edit-shortcuts-regressions.xml`, `/workspace/edit-shortcuts-shuffled.xml`,
  `/workspace/edit-shortcuts-budgets.xml`. Initial focused checks exposed a native
  edit/read-marker fixture expectation and combined-control paging exhaustion;
  corrected state snapshots and bounded previews before final passing runs.
- Coverage includes current ownership/revision, matching/opposite/revoked grants
  and pilots, author-column SQL denial without matching edit consent, unchanged
  read/source state during reading, source-only GET prefill/ignored body query,
  no-origin GET, strict fields/CSRF, one confirmed edit with retained history/parent,
  receipt/retry and stale cached forms after newer edits. Maximum 19-digit IDs/
  revisions and 200-character origins retain nested paging and message parts below
  Telegram's 4096 UTF-16-unit limit.
- Release metadata/increase, locks, vendor integrity, compatibility, AI contract,
  compilation, relative Markdown links and whitespace passed. Version/changelog/
  service-worker cache synchronized at 9.89. No dependency, schema, native write
  service, permission or pilot added. Existing Starlette/httpx deprecation warning
  remains. Full local repository suites were not run.
- Last inspected previous head `c14c205`: full [CI 41600574241](https://github.com/jongsky25/css-is/actions/runs/41600574241)
  was still in progress; [avatar acceptance 41600573915](https://github.com/jongsky25/css-is/actions/runs/41600573915)
  installed successfully and passed 131 tests before the same native visibility
  `Page.evaluate: Target crashed` failure. Root cause remains unproven; no avatar
  gate/resource setting changed in this increment.
- Next: inspect fresh exact-head complete CI and avatar acceptance after push.
  Deployment, previews, activation, real messages, personal/live testing and main
  merge remain deferred. Hosted acceptance remains Pending.

### Guided own supplies drafts delivered — November 3, 2026

- Codex, draft PR #572, `feat/telegram-private-work-lookup`, candidate **9.90**,
  main `25fe812`. Owner approved draft creation only.
- [Behavior and boundaries](TELEGRAM_SUPPLY_DRAFTS.md): `/supply_draft`, signed-in
  no-script searchable active catalog (25-row seek pages), up to five lines and
  1000-character purpose, optional native date, exact private five-minute preview
  and confirmation. New independent `supplies.draft` consent/default-off
  `CSS_TELEGRAM_SUPPLIES_DRAFT_ENABLED` requires current supplies read consent/pilot
  and native internal-staff/unit eligibility. Current requester/catalog changes
  invalidate previews; current native requestability is rechecked. No inventory
  balance/history is exported by catalog choices. No truncation of exact previews.
- Reuses native `save_draft_in_transaction`, with namespaced operation UUID, atomic
  own draft/lines/history/audit/outcome and incoming webhook reply handoff. No
  submission, control number, approval, reservation/issue, alert or approver mail.
  Receipts distinguish original saved revision from current owner-only state and
  never overwrite later UI edits. Additive source-deletion and supplies-read grant
  dependency triggers fence ID reuse and scrub revoked pending previews. No new
  table/column, dependency or provider is introduced. Runtime bundle includes both
  new modules; generic action/menu/consent paths retain existing defaults/guards.
- **374 regressions passed**, including **two 390×844 JavaScript-disabled phone
  flows**; **372 shuffled checks passed** (seed 311), no failures/errors/skips.
  **41 release/bundle/diagnostic checks passed**. Groups overlap. Reports (local):
  `/workspace/supply-draft-regressions.xml`, `/workspace/supply-draft-shuffled.xml`,
  `/workspace/supply-draft-release.xml`; phone-only final report
  `/workspace/supply-draft-phone-final.xml`. Coverage includes independent consent,
  stale catalog/directory/stock/module/grants/context/expiry, strict inputs, exact
  labels/control/bounds, concurrent/repeated confirmation, later native edits,
  deleted-source ID reuse, retention, no stock-column SQL for choices, rollback
  on native audit and webhook handoff failure, and unchanged stock/submission/
  numbering/approver-mail state. Phone flows cover catalog search/seek pages, one/
  multiple lines, CSRF, no draft before confirmation, stale rejection and fresh
  preparation, one own draft, source navigation and receipt retry. Initial fixture
  corrections used the native stocktake API, expected handoff HTTP 503, explicit
  catalog re-search after page reset, a genuinely oversized preview fixture and
  the expanded action registry before the final passing runs. No gate weakened.
- Release metadata/increase, locks, vendor integrity, compatibility, AI contract,
  compilation, relative links and whitespace passed; version/changelog/cache
  synchronized at 9.90. Existing Starlette/httpx deprecation warning remains.
  Full local repository suites were not run.
- Preserved four incoming CI-investigation commits by fast-forwarding from
  `c31fc95` to `e7bea14` before saving this feature. They add browser diagnostics
  and container shared-memory provisioning. [Avatar acceptance 41608119276](https://github.com/jongsky25/css-is/actions/runs/41608119276)
  passed on `e7bea14`; its full [CI 41608119291](https://github.com/jongsky25/css-is/actions/runs/41608119291)
  was still running at last inspection. That previous-head success is not
  acceptance for this new feature head. Existing investigation notes are preserved.
- Next: inspect fresh exact-head complete normal/shuffled/dependency/container/
  metadata/aggregate and avatar checks after push. Deployment, preview publication,
  activation, real messages, personal/live testing and main merge remain deferred.
  Hosted acceptance remains Pending.

### Main freshness — November 3, 2026

Merged actual main `625c60f` (released 9.62, standalone avatar CI repair PR #580)
into the Telegram review branch. Preserved its exact released changelog/version
entry and CI provisioning/diagnostics; review candidate remains 9.90 until the
next increment. No push/merge to main, deployment or activation performed.

### Own supplies submission delivered — November 3, 2026

- Codex, draft PR #572, `feat/telegram-private-work-lookup`, candidate **9.91**.
  Owner requested the next bounded feature after draft creation. Incorporated
  actual main `625c60f` (9.62 / standalone avatar CI repair #580) into this review
  branch at `78a160c`; all **661** actual-main release entries remain exact.
  No push/merge to main, deployment or activation performed by this work.
- [Own submission](TELEGRAM_SUPPLY_SUBMISSION.md): new independent default-off
  `supplies.submit` / `CSS_TELEGRAM_SUPPLIES_SUBMIT_ENABLED`, plus supplies read.
  `/supply_submit` opens a signed-in no-script request/revision form; own draft/
  returned `/supply_status` details offer a source-only shortcut with no implicit
  origin or write. Complete exact private preview includes purpose/date/all
  items/quantities, requester/unit, status/revision, retained/allocation-at-confirm
  numbering and current eligible approver count. Zero approvers gives a warning
  while preserving native submission policy. Draft consent grants no submission.
- Confirmation reuses `submit_in_transaction`: numbering, immutable submitted
  version, source state/revision, canonical history/audit, normal approval-mail
  queue, consumed preview/outcome and incoming reply handoff are atomic. Native
  requestability is rechecked; no approval, reservation, issue or direct provider
  send. Submitted demand still participates in native requestable calculations.
  Returned requests retain their number. Receipts bind original native operation/
  immutable version/history and report original routing separately from current
  status, never resubmitting or overwriting later changes. Added source-deletion
  and prerequisite-grant fences; no new table/column or dependency.
- Previous exact-head full CI (`585a9cb`, run **41611545208**) had one maximum-
  origin menu failure: **4121 > 4096 UTF-16 units** in both normal/shuffled suites
  (10,483 passes each before that failure). Shortened descriptions retain all
  commands/examples; status uses concise prerequisite names and paused reasons
  without dropping feature labels. The original max-origin regression and seven
  ready/revoked/inbound/delivery/pilot/module/direct status states now pass.
  The previous head's [avatar run 41611545551](https://github.com/jongsky25/css-is/actions/runs/41611545551)
  passed. These previous-head results are not acceptance for the new head.
- **483 regressions passed**, including **five 390×844 no-script phone flows**
  (three submission, two draft), and **478 shuffled checks passed** (seed 311),
  no failures/errors/skips. **77 action/release/bundle/diagnostic checks passed**.
  Groups overlap. Local reports: `/workspace/supply-submit-regressions.xml`,
  `/workspace/supply-submit-shuffled.xml`, `/workspace/supply-submit-release.xml`;
  `/workspace/supply-submit-phone.xml`, `/workspace/supply-submit-status-budgets.xml`.
  Coverage includes exact/foreign ownership, independent/revoked scopes/pilots,
  request/catalog/identity/routing (including same count/different approvers)/stock/
  year changes, number exhaustion, zero approvers, returned resubmission, original
  versus current receipt, concurrency, deletion/ID reuse, control/length bounds,
  expiry/restore and audit/handoff rollback including numbers/versions/mail.
  Phone flows cover no-origin prefill, strict CSRF/fields, stale revision/fresh
  review, exact confirmation, one submission, source navigation and receipt retry.
- Fixture corrections use native role revocation and the required submitted-
  version argument; old-schema simulation now removes/reinstalls the new deletion
  trigger before asserting preserved old operations. No gate weakened. The local
  merge's metadata syntax was corrected and gated before publication.
- Release metadata/increase, locks, vendor integrity, compatibility, AI contract,
  compilation, main release history, Markdown links and whitespace passed. Version/
  changelog/cache synchronized at 9.91. Existing Starlette/httpx deprecation warning
  remains. Full local repository suites were not run.
- Next: inspect fresh exact-head complete CI and avatar checks after push.
  Deployment, preview publication, activation, real messages, personal/live testing
  and main merge remain deferred. Hosted acceptance stays Pending.

### Three-stage finishing handoff saved — November 3, 2026

Owner requested a full handoff to finish checks, acceptance and authorized release.
Added TELEGRAM_FINISHING_HANDOFF.md with current feature/source evidence, exact-head
CI requirements, private-preview integration limitation, isolated test-bot/target
planning, acceptance batches, approval boundaries, canonical backup/deploy/activation
steps and rollback/completion criteria. No new feature or hosted action performed.
At application head `1f25bbd`, avatar acceptance 41634542442 passed; CI 41634542460
metadata/dependency passed while normal/shuffled suites were still running. This
documentation push creates a new head: inspect its fresh checks, not old evidence.


### Christmas companion room — November 5, 2026

PR #586 merged as 7859b31 (9.96). The next requested enhancement is saved on
`feat/christmas-companion-nook`, candidate 9.97. The approved fuller room now
surrounds the live companion with garlands, bows, gifts, stockings, capiz windows
and a rug; it complements the existing parol header. Two responsive decorative
WebP backgrounds total 485,828 bytes. Sound/edit hooks and artwork preferences
are retained. No live appearance or production data was touched.

[Implementation and real browser screenshots](design/christmas-nook/README.md).
Forty focused appearance/seasonal/companion tests passed, followed by four passing
companion checks after final positioning and forced-colour spacing changes.
No skips; existing Starlette/httpx deprecation warning only. Release metadata
(9.97) and whitespace checks passed. Normal/shuffled full CI and dependency audit
remain pending after push. Next: review the draft PR and current-head CI before
any separately authorized release. No deployment was requested for this branch.

## Documents return context 10.08 — November 7, 2026

Latest owner instruction: “do the next improvement and queue in the merging”.
This authorizes PR #598 request-entry and the next return-context increment for
the guarded sequential merge queue, superseding earlier draft-only restrictions
for #598. No subsequent increment is authorized for merge.

Implemented on `feat/documents-return-context`, stacked on #598 head `30dceec`.
See [return-context behavior and limits](DOCUMENT_RETURN_CONTEXT.md). Preserve
queue/search/page and row context through record links and ordinary saves;
interactive returns restore applied filters and sorting. URL context is bounded
and validated, with all existing server authorization checks retained.

Verification: 91 grid/pagination/workspace checks and 32 navigation/guidance/intake
checks passed; a final 56 grid (including new filter/sort and no-script return),
deployment, release, guidance-browser and request-entry checks passed. Groups
overlap. No failures/skips; existing Starlette/httpx deprecation warning only.
Version 10.08 release metadata, JavaScript syntax and whitespace checks passed.
No production data, notifications, relay changes or manual deployment.

Sequence at handoff: #596 merged as `4c9657d`; guarded deployment `42343521324`
is still running. #597 is ready, based on main at `4d7dc8b`, with fresh CI
`42343527614` running. #598 is ready at `30dceec`, stacked on #597; its current CI
is `42343580748`. The next return-context PR is ready to queue behind #598.
Existing automation `Automation_38e6d990e1f08191ab61d12a19909f16` owns follow-through.
Retarget/reconcile each next PR with main after its predecessor merges; require
fresh complete normal/shuffled suites, metadata/audit/aggregate and applicable
avatar checks. Inspect current reviews, threads, actual head/main and active
strict no-bypass protection immediately before regular SHA-bound merge. Verify
each guarded main deployment succeeds before merging the next increment.
Never bypass backup/version gates; retain other worktrees and concurrent changes.

## Registration entry 10.09 — November 7, 2026

Owner's next instruction, “do the next and queue in the merging”, authorizes this
bounded next increment behind #599, including its guarded merge/deployment.
Implemented on `feat/documents-registration-entry`, based on #599 `eff246f`.
See [registration entry](DOCUMENT_REGISTRATION_ENTRY.md): choose direction first,
enter details immediately, open optional PDF/link reading when needed. Direction
changes invalidate approval without erasing entries; native manual registration
and existing confirmations, permissions and retry safeguards remain.

Thirty focused registration/request-entry checks passed across the initial run
and two corrected new-test assertions (the fixture returns tuples, not named
rows). Three synthetic Node/browser reader-feedback, approval and worker harnesses
passed after refreshing stale fixture context and replay-policy expectations.
Release metadata 10.09, JS syntax and whitespace checks pass. Full PR CI remains
pending. No production data, notifications, manual deployment or relay changes.

Merge queue now continues #597 → #598 → #599 → this registration-entry PR.
#596 is merged (`4c9657d`); its deployment job succeeded in `42343521324`, while
post-deploy diagnostics were still running at this inspection. #597's fresh CI
`42343527614` passed all five checks. Verify the entire predecessor deployment,
current main/head, all checks/reviews/threads and strict no-bypass protection
before merging. Retarget/reconcile each stacked successor to main and require
fresh CI; verify each guarded deployment before proceeding. Existing automation
`Automation_38e6d990e1f08191ab61d12a19909f16` continues this sequence. No increment
beyond registration entry is authorized for merge. Preserve concurrent work.
A further 30 service-worker retry and release-gate checks passed without skips.

## Inbox review availability 10.10 — November 7, 2026

Implemented on `feat/documents-inbox-focus` behind #600 `9fd7375`. See
[Inbox availability](DOCUMENT_INBOX_FOCUS.md). Available/unclaimed, own active and
other active reviews are filtered before pagination, with full permitted status
counts and preserved return context. No claim, provider or workflow side effects
on reads; existing claim and access safeguards remain.

The owner requested the next improvement and queueing, then supplied a queue
instruction explicitly limiting merge authorization through #600. This next
increment is therefore saved as a draft behind #600; do not merge it under that
cutoff. The existing automation continues the authorized sequence only.

#596 deployment `42343521324` completed successfully. #597 merged at verified head
`4d7dc8b` as `0ee1cffffebe69147ba951fd1d71fda1b13bf0b4` after both full suites
passed 10,804 tests with no failures/skips, metadata/audit/aggregate checks passed,
no reviews or unresolved threads, and current strict no-bypass protection was
verified. Guarded deployment `42348890661` is running. #598 was retargeted to main
and reconciled through GitHub update-branch to `fbcc376`; fresh CI `42348932141`
is running. #599 and #600 remain stacked; require reconciliation and fresh full
CI for each, plus predecessor deployment success, before regular SHA-bound merge.
No manual deployment, production data, notifications or relay changes occurred.

Verification: 65 initial intake regressions passed. The broader run passed 70
existing regressions and three new service/route cases; two browser cases exposed
the synthetic redirect interceptor, which was corrected to follow the POST via
the isolated TestClient (the route case separately asserts the 303 location).
All five final new tests then passed, including both phone script modes. Groups
overlap. No skips in these runs. Release metadata 10.10 and whitespace checks pass.
Full fresh CI remains required after main reconciliation. Saved as a draft PR;
latest explicit merge cutoff remains #600.

## Inbox name/subject search 10.11 — November 7, 2026

Latest owner instruction “do the next and queue in the merging” authorizes #601
and the next Inbox search increment for the guarded sequential merge queue,
superseding the earlier #600 cutoff. #601 was marked ready; this implementation
is on `feat/documents-inbox-search`, stacked on #601 `85b3f72`.
See [Inbox search](DOCUMENT_INBOX_SEARCH.md). Search runs before pagination with
matching full-status and availability counts; native links preserve it through
filtering and return navigation. No provider, claim or workflow mutation on reads.

75 existing regressions and six new tests passed without failures/skips, including
phone/no-script journeys and permission/count scope. Release metadata 10.11 and
whitespace checks pass. Full CI will run after publication; no merge gate bypass.
No schema/dependency/relay/notification changes or production data use.

Current sequence: #596 deployed successfully; #597 merged as `0ee1cff`, guarded
deployment `42348890661` still running. #598 is reconciled to main at `fbcc376`,
fresh CI `42348932141` running. #599 repair `b484970` restored absent dashboard
sort defaults; 19 dashboard/grid browser checks passed and fresh CI is running.
#600 `9234926` and #601 `85b3f72` incorporate that repair and need their current
checks plus fresh main-reconciled CI after predecessors merge. Queue this next
search PR behind #601; no subsequent increment is authorized to merge.
Existing automation `Automation_38e6d990e1f08191ab61d12a19909f16` continues the
sequence. Inspect actual head/main, tests, metadata/audit/aggregate and applicable
avatar checks, reviews/threads and strict no-bypass protection immediately before
each SHA-bound merge. Verify each predecessor deployment succeeds before merging
its successor. Retarget/reconcile each next branch to main without losing work.

## Review next stays in scope 10.12 — November 7, 2026

Latest owner instruction “do the next and queue in the merging” authorizes this
next increment after #602, including guarded merge/deployment. Implemented on
`feat/documents-review-next-scope`, based on #602 `670364e`.
See [review-next scope](DOCUMENT_REVIEW_NEXT_SCOPE.md). Register and review next
uses the originating Inbox status/search/availability across the full queue,
skips other staff claims, and returns to the same filtered Inbox when no next
review can be opened. Existing registration and exclusive claim safeguards remain.
No subsequent increment is authorized for merge.

Six new service/route checks and five final browser journeys passed, including
phone with/without JavaScript and concurrent claim handling. Initial browser
checks exposed a tuple/dict return mismatch in the new selector; fixed before
these final checks. Version 10.12 metadata and whitespace checks pass. Full PR CI
is still required after publication and again after reconciliation with main.

#596 deployed successfully. #597 merged `0ee1cff`; deployment `42348890661` remains
running. #598 head `fbcc376` fresh CI `42348932141` remains running. #599 `b484970`,
#600 `9234926`, #601 `85b3f72` and #602 `670364e` are ready in the existing sequence.
Reconcile/retarget each successor with main after its predecessor merges, require
fresh complete normal/shuffled suites, metadata/audit/aggregate and applicable
avatar checks, reviews/threads and current strict no-bypass protection, then use
regular SHA-bound merge only after predecessor deployment success. Automation
`Automation_38e6d990e1f08191ab61d12a19909f16` continues through this new increment.
No manual deployment, production data, real notifications or relay changes.
Final combined regression run: 78 checks passed, including the five browser
journeys above; six separate new scope checks also passed. Both JUnit reports
have no failures, errors or skips. Working changes are ready for the stacked PR.

## Merge queue advancement and shared browser-test repair — November 7, 2026

#598 merged as `043c9069927e4dc447a3afd1083e6ec3cf091eda` after fresh CI
`42348932141` passed both full orders (10,809 tests each, no failures/skips),
metadata/audit/aggregate checks passed, current main/head and clean reviews/threads
were rechecked, and strict active protection with no bypass actors was verified.
#597 deployment `42348890661` completed successfully before that merge.
#598 guarded deployment `42362949336` is now running. #599 was retargeted to main
and reconciled to `e3e6fb113408b0f4cc4f9be1eb9ce118215b495d`; fresh CI
`42362957347` is running. Do not merge #599 before both gates complete successfully.

Diagnosed #600's normal/shuffled failures and inspected normal logs for #601–603:
the same no-script registration browser test left the synthetic intercepted host
on its native POST redirect. Other normal-order tests passed: 10,823 / 10,828 /
10,834 / 10,842 respectively. Replaced only that test's transport with a loopback
HTTP bridge to the synthetic TestClient, JavaScript disabled from context creation.
It retains and strengthens actual 303 destination, one POST, one document and one
registration assertions. Ten registration browser checks passed; JUnit has no
failures/errors/skips. See the repair note in DOCUMENT_REGISTRATION_ENTRY.md.
Repair `b8048ad` is pushed on #600, merged into #601 `f88cdb8`, #602 `22622ff`, and
this #603 branch. Fresh full CI is required; old failing heads are superseded.

Authorization remains through #603 only. After #603 merges and its guarded
deployment succeeds, prepare `docs/DOCUMENTS_NEXT_PHASE_HANDOFF.md` from verified
main on a dedicated documentation review branch, update this status there, push
and open a draft PR. Include shipped baseline/evidence, process/code/test map,
prioritized My desk counts/filters and request-execution integration plans,
synthetic staff usability study protocol/metrics, acceptance criteria, unresolved
choices, release safeguards and a copy-ready new-chat starter with exact saved
branch/commit and links. This authorizes handoff/planning, not future feature
implementation/merge, production-data testing, or staff invitations. Do not merge
the handoff PR automatically. Keep automation
`Automation_38e6d990e1f08191ab61d12a19909f16` active until all authorized deployments
and the remotely saved handoff are complete, or a user-only blocker needs action.

## Queue advanced through return context merge — November 7, 2026

#598 guarded deployment `42362949336` completed successfully. #599 merged as
`1bb67b198c2a4515377e0f86cd4ebbfb0c66ce30` from verified head
`e3e6fb113408b0f4cc4f9be1eb9ce118215b495d`. CI `42362957347` passed both
complete orders (10,822 tests each with no failures/skips), metadata, dependency
audit and aggregate Required checks. Immediately before merge, current main/head,
clean reviews/unresolved-thread state and active strict no-bypass protection were
verified; no avatar acceptance path was changed. Its guarded deployment
`42371458688` is queued/running and must succeed before the next merge.

#600 retargeted and reconciled with main at
`0bc066eec728eff890a8ccabff81064bd95b0b88`; require its fresh full CI.
Repaired stacked heads #601 `f88cdb8`, #602 `22622ff` and #603 `5a87bc5` each
passed all five checks at this inspection. These successes do not replace fresh
checks after their later main reconciliation. This documentation update gives
#603 a newer head and fresh CI as well. No new feature work was introduced.

Continue #600 → #601 → #602 → #603 under all existing release/deployment gates,
then publish the requested next-phase documentation handoff from verified main.
No authorization extends to merging that handoff PR or implementing later phases.
## Queue recovery checkpoint — November 7, 2026

This checkpoint supersedes earlier queue cutoffs: owner authorization extends
through #603 only, followed by a documentation-only next-phase handoff draft.
#596–598 merged and their guarded deployments succeeded. #599 merged as
`1bb67b198c2a4515377e0f86cd4ebbfb0c66ce30`; deployment workflow
[42371458688](https://github.com/jongsky25/css-is/actions/runs/42371458688)
failed verification before deployment. #600 CI 42371466854 hit the same
Files-disclosure browser timing race in normal order; shuffled orders passed.

The browser changes its fragment before the hashchange callback opens Files.
The immediate assertion raced that callback. The test now waits for the open
attribute and summary focus, retaining form-value, authorization, revision and
no-write assertions. A delayed-callback case reproduced the old failure. Eight
workspace/guidance browser checks passed with zero failures/errors/skips using
`.venv/bin/python scripts/cloud_workspace.py test -q tests/test_document_workspace_navigation.py tests/test_document_guidance_browser.py --junitxml=/tmp/files-reveal-repair.xml`. No application code changed. Fresh full CI is required.

Resume the original guarded push workflow for #599 with all verification jobs
and backup/version guards intact; do not merge #600 until that deployment fully
succeeds. Carry this test repair through #601–603, reconcile each successor with
main after its predecessor, and require fresh full CI and live merge checks.
The existing automation owns continuation. After #603 deployment succeeds, save
`docs/DOCUMENTS_NEXT_PHASE_HANDOFF.md` on a dedicated review branch and open a
draft documentation PR for My desk counts/filters, request-execution integration
and synthetic staff usability planning; no later implementation is authorized.

Recovery action: original push workflow 42371458688 was retried in full (attempt 2),
with all gates retained. Test repair f8e9c72 is saved on #600 and propagated to
#601 532f130, #602 3358a7f and this branch. Fresh CI is pending on these heads.

## Registration merged; Inbox reconciliation — November 7, 2026

#599 guarded deployment 42371458688 attempt 2 completed successfully, including
post-deploy diagnostics. #600 merged as
`55ffa5e598ad7d1e9c2a802ba5f4b685cd2c329f` from
`f8e9c72e16183b8ab5087411ae2d882187599d60` after both complete CI orders
passed 10,825 tests with no failures/skips, metadata/audit/Required checks passed,
and current head/main, reviews/threads and active strict no-bypass protection
were reverified. No avatar acceptance paths changed. Guarded deployment
[42381842494](https://github.com/jongsky25/css-is/actions/runs/42381842494)
must complete successfully before merging #601.

#601 retargeted/reconciled to main at
`87d19da15fd33d780e0886096466ccc85eb4ef81`; fresh full CI
[42381850727](https://github.com/jongsky25/css-is/actions/runs/42381850727)
is queued. #602 and #603 remain stacked and passed their prior full CI; each
still needs reconciliation and fresh checks after its predecessor merges.
Continue sequentially through #603, then publish the authorized documentation
handoff draft. Existing automation remains responsible for guarded continuation.

## Inbox CI stall investigation — November 7, 2026

#600 guarded deployment 42381842494 completed successfully including diagnostics.
#601 CI 42381850727 attempt 1 passed normal tests, metadata and dependency audit,
but shuffled testing stopped after 5,328 reported completions and hit the
75-minute job limit. The five-minute stack dump shows Playwright waiting and an
idle loopback HTTP server; there is no assertion failure or completed JUnit.
Required checks correctly failed. This is not release readiness.

Collected the exact #601 head 87d19da shuffled order (seed 311, 10,830 tests).
The following 72-test reporting interval contains two existing calendar browser
journeys. Running that interval in the same order against isolated fixtures
passed all 72 tests in 30.41s, with no failures/errors/skips. This does not prove
the full-suite hang's cause; cumulative browser/runner state remains possible.
No application/test/timeout changes were made. Retried the entire original CI
42381850727 as attempt 2 with all gates intact. If the stall recurs, investigate
the repeated location and improve diagnostics rather than repeatedly rerunning.
#601 remains unmerged; #602–603 still await sequential reconciliation and fresh
CI. The authorized post603 documentation handoff remains outstanding.

## Inbox availability merged — November 7, 2026

#601 CI 42381850727 attempt 2 passed both full orders: 10,830 tests each,
no failures/skips, with metadata, dependency audit and aggregate checks passing.
The previous browser stall did not recur; its cause remains unproven. After
rechecking main/head, reviews/threads and active strict no-bypass protection,
#601 merged from 87d19da15fd33d780e0886096466ccc85eb4ef81 as
`65bde2751ebb40f6b2cb1acea8c2ca3d8796856c`. #600 deployment had completed
successfully. #601 guarded deployment 42398402696 is queued; verify its complete
success before the next merge. #602 retargeted/reconciled to main at
`facdb06f76c42ced8b187b1eb77d029f57a4cdb4`; require fresh full CI. #603 remains
stacked and awaits the same reconciliation after #602 merges. Continue through
#603 deployment and the authorized next-phase documentation draft handoff only.

## Office floor visual review — December 4, 2026

Draft PR #673 (`design/floor-visuals`) replaces the Office page with connected
2D office, field and beach maps. Walks use obstacle-checked curves, individual
gait speeds, gradual starts and stops, and varied rests. Check roaming, a high-five, a walk
to another office room, the video-call station and the people list. The crowd
fixture uses 34 desk companions, 22 callers, seven field companions and eight
on leave at 320, 390 and 1280 pixels. Production promotion requires separate
release authorization.

## Autonomous office routines — December 5, 2026

Implemented on `feat/office-floor-routines`, based on main `17dc220`.
Online office companions follow staggered local-time coffee, lunch, meeting and
social windows, then return to a regular desk. Manual moves take priority for
ten minutes; reduced motion, hidden pages and the people list pause automatic
departures. Real presence and work arrangements remain authoritative. See
[behavior and schedule](OFFICE_FLOOR_ROUTINES.md).

Verification: 18 office unit/browser tests passed with zero failures/skips;
the JUnit gate passed. This includes the 80-person full-day schedule harness,
terrain route checks, live bubbles/pokes/moves, crowd layouts at 320/390/1280px,
automatic lunch and desk return, manual override and reduced-motion pause/resume.
JavaScript syntax and diff whitespace checks passed. Full release CI was not run.
Next action: review this branch/PR and optionally publish a preview. No production
merge or deployment is authorized by this implementation request.

### Office routines preview published — December 5, 2026

User requested a preview. Published source `1954cfc531cd81e8a88de813cd95a82e01ed58db`
to the existing private `equityinhealth/office-connect-preview` Space, remote
commit `06b429e3947cda9789318e8e6c2092d5062a4f2b`. Verified private visibility,
CPU Basic, RUNNING at that remote commit and matching `preview-build.json`.
Authenticated health/login/routine-script requests returned 200; the login had
the PREVIEW banner/header and the new routine script was served. Anonymous
health returned 404. The existing preview password was not read or changed;
a fresh hosted app login was not verified. User can sign in with the existing
synthetic account and open Office. Preview routines use local wall time.
No production deployment. This preview replaces the prior shared preview build.

### Office routines checked release authorized — December 5, 2026

The owner requested “can we merge when ready?” for PR #674, authorizing its
guarded merge and deployment. This supersedes earlier draft-only restrictions
for this PR only. Reconciled main fe691ac (10.76) and synchronized candidate
10.77 release metadata. The preview remains source 1954cfc, prior to this
metadata update and main reconciliation. Main protection is active, strict,
requires GitHub Actions Required checks and resolved threads, and has no bypass
actors. No reviews or unresolved threads were present at preparation time.

Next action: require fresh complete CI on the final head, recheck main/head,
reviews/threads and protection, merge normally with a matching head SHA, then
verify the automatic guarded deployment. Do not bypass tests, backup or version
guards. Repair bounded failures and rerun required checks if needed.

Release-preparation local verification passed: office behavior/browser and release
check suites completed with no failures/skips; metadata and diff checks passed.
Full CI remains the merge gate. GitHub native auto-merge is disabled; conditional
continuation will perform an ordinary SHA-bound merge after readiness, and track
the normal guarded deployment through completion. The preceding main deployment
47473767466 was still running at preparation time; verify it succeeds first.

## Full-screen Office floor — December 5, 2026

Branch `feat/office-floor-fullscreen` starts from main `f3cfe68`. The floor-only
dialog fits the selected scene on entry and provides pinch, pan, zoom buttons,
Fit floor, and ×. Tapping open ground sends the office companion to that point
through the existing walking and live movement system. Destinations use floor
coordinates and stay in process memory alongside manual room selections.

Verification passed for 20 Office floor tests with zero skips, release metadata
10.78, JavaScript syntax and diff checks. The Chromium tests include touch input,
portrait and landscape fit, pinch, drag, avatar selection and keyboard dismissal.
An additional iPhone 13 WebKit emulation passed the fit, zoom, movement, card and
dismissal checks. Physical device acceptance remains pending. Next action is
review of the draft PR. A phone preview and production release are separate steps.

### Field and Beach tap-to-walk

Extended PR #676 so a companion assigned to Field or On leave can walk to a
tapped point in that scene. The destination is shared with viewers and restored
when the page reconnects. A stored outdoor destination cannot move a companion
out of the scene assigned by their current work status.

All 22 focused Office floor tests passed with zero skips. Separate iPhone 13
WebKit emulations passed for Field and Beach, including tap accuracy after zoom
and destination restoration after reload. Physical phone review remains pending.

### PR #676 queued for guarded release

The user authorized merging #676 when ready. Main advanced to a4d7f6c with the
10.78 Documents Inbox release. Merged that base into the feature branch and
updated the Office candidate to 10.79. The 22 Office tests and 3 intake lane
tests passed together with zero skips. Release metadata and whitespace checks
passed. Require fresh full CI for this head and verify the preceding deployment
before the ordinary PR merge. Track the automatic deployment of the merge commit.

PR #676 passed full CI on c32f7e1. Main then advanced to ea97fb1 with the
10.79 Documents routing release. The reconciled Office candidate is 10.80.
All 28 Office floor and Documents routing tests passed together with zero skips.
Release metadata and whitespace checks passed. Fresh CI on the new head and
successful deployment of the preceding main commit are required before merging.

PR #676 passed full CI on e5c2c36. Main then advanced to 535f171 with the
10.80 Logbook release. The Office candidate now includes that base as 10.81.
All 30 focused Office and Logbook tests passed with zero skips, along with
release metadata and whitespace checks. Fresh CI on the new head and the
preceding main deployment must pass before the ordinary PR merge.

### Furniture use and seasonal floor artwork

Review branch `floor-season-interactions` starts at main `6116101`. The four
front-row office computers have individual seats and walkable approaches.
Manual and ambient visitors enter and leave through the aisle. The bat has
rear-facing typing artwork and a side-facing coffee pose. Coffee pours into a
cup at the dispenser, then the visitor raises and lowers it. Painted chair
backs overlap the seated avatar. Christmas displays are anchored to the beach
lookout, field hut and harvest crates, office windows and café shelving.

The focused floor, avatar-care and Christmas companion run passed 72 tests.
The final terrain and item changes passed all 25 floor tests. The Christmas
scene captures were checked at phone width with Chromium. The local WebKit
runner lacked system libraries, so iPhone Safari acceptance remains open.
The next review is the desk, coffee, beach and field on a physical phone.

### Expanded companion activities and seasonal displays

PR #688 on `floor-season-interactions` now carries candidate 10.88. Cats,
dogs and rabbits reach for the keyboard with their paws. Plants tap keys with
shoots and water their soil. Occupied office monitors light up. Companions can
read on the sofa, mark a map at the field table or use binoculars at the beach
chair. Field and beach visitors can also choose those stops during a walk.
Halloween and New Year each have artwork drawn for the four individual maps.

The floor, avatar-care and Christmas companion suites passed 78 tests. A
separate run of floor API, preview setup and release checks passed 48 tests,
including some of the same floor tests. Five mobile WebKit journeys passed
with an iPhone 13 viewport. Review each scene at Fit floor, then zoom in on
the reading, map and binocular poses. Physical phone acceptance is pending.

### Shared meeting seats and drink stations

Candidate 10.89 on PR #688 lets two people sit across from each other in the
office. Each scene has a drink station with a separate waiting place. The
first visitor steps aside after their turn. The waiting visitor takes over
when the first finishes, moves away, or closes their last office tab. A person
can leave the line by choosing another destination. The pantry walk now uses
the narrow aisle between the counter and the round table.

At Christmas, the beach drink stand has palm thatch, shells and an ice chest.
The field stand has a bamboo roof, harvest basket and hanging parol. The
artwork setting switches both back to the everyday flask table.

Two signed-in mobile sessions exercised the meeting seats and drink handoff.
The focused floor and companion run passed 84 tests. The preview, release and
floor API run passed 53 tests with overlapping floor coverage. Six iPhone 13
WebKit journeys exercised the floor, including a two-person visit. Review the
seat alignment and waiting space on a physical phone in the private preview.

Main subsequently added the saved Christmas parol hunt in 10.87. Candidate
10.90 incorporates that release, including scarf and lantern state. The hunt
garland has its own layer so the desk and meeting chair backs still render.

### Parol Keeper reward review — December 7, 2026

Branch `design/parol-glow-office` upgrades the existing Christmas hunt reward
in candidate 10.91. The office floor run passed 39 tests. A focused mobile
browser rerun verified the reward preview, steady reduced-motion halo,
coworker visibility, private room textiles, reload and removal. A crowded
390-pixel synthetic floor comparison was captured with name labels hidden.
Physical phone review and production release are pending.

## Full-screen gadget floor — December 7, 2026

Branch `feature/gadget-fullscreen-floor` opens the floor in Fill mode and keeps
the zoom, fit/fill and close buttons over the visible artwork. All 39 floor and
floor browser tests passed in the isolated workspace. The three full-screen
cases also passed after strengthening the coverage and zoom-out assertions.
WebKit could not launch because system libraries were missing. Physical phone
review and production deployment are pending.

## Individual advisory management — December 8, 2026

Branch `feat/advisory-archive-delete` adds reversible register archiving for creators
and Super Administrators, and confirmed, backed-up deletion of one advisory for
Super Administrators. Archiving affects the register only. All 150 isolated advisory
tests passed, including the existing browser suites. The deletion route regression
also passed after adding the failed-backup case. Next step is review before release.

## Office furniture and group conversations — December 9, 2026

Review branch `feature/floor-social-furniture` adds individual seats, TV and
bookshelf use, counter-to-table lunch trips and local conversations for up to
five companions. The private preview starts with ten synthetic coworkers for
phone review. The phone furniture, pantry journey and four scene conversation
checks passed, along with the three preview setup checks. Review the office in
Fit floor mode and tap a chair, the bookshelf and the TV. Production release
requires separate authorization.

## Field water and seedling beds — December 9, 2026

Review branch `feature/garden-water-interactions` adds stream and paddy motion,
watering for the painted beds beside the hut and path, and a woven field chair
with seated feedback. Portrait phones have a dedicated control row above the map.
Watering is a temporary effect for the person who taps the bed.

All 56 Office floor service and Chromium browser checks passed with zero skips.
The Field watering and seating journey also passed after adjusting the path bed
to clear the holiday tree. The next phone review is to open Field, watch the
bridge, water a bed, sit and walk away. Physical iPhone Safari remains unverified.

## Home Phase 3: Team assessed — December 10, 2026

Team was rendered as a section head and as staff at 390 and 1280 px with a synthetic 10-person
section (`docs/HOME_PAGE_PLAN.md` section 12). It is 5,107 px on a phone for a section head and team
content starts at 1,681 px. Three layouts were drawn; C (team hub) is recommended. No application
code changed and no tests were run; the measuring script was temporary and is not in the repository.
The work is on branch `claude/elegant-heisenberg-i3meq4`, a pull request into
`claude/home-team-phase3` (PR #755). In this workspace `scripts/cloud_setup.sh` installed the locked
packages and then exited with an error; the browser needed the link in `docs/CLOUD_WORKSPACE.md`.

Next action: the owner answers the four decisions in section 12, then the chosen layout is built
with tests and the release note `changes/home-team-tab.md` is rewritten.

## Fully grown Super Administrator companions — December 12, 2026

The review branch `feature/super-admin-grown-avatar` builds on the Vesper bat
in #769. The profile, wellness hub, office floor and leaderboard use the maximum
species stage for Super Administrators while scoring still counts actual activity.
149 companion and wellness tests plus a mobile-width screenshot check passed.
Next action is visual review of Bat and Rabbit under Profile → Your companion.

## Free-provider timeout diagnostics — December 17, 2026

The owner reported continued Cloudflare timeouts after #854, including the tiny
JSON connection test, and requested better diagnostics. Branch
`fix/ai-timeout-diagnostics` categorizes HTTP timeouts into connection setup,
request sending, response reading, local pool waits or unknown phase. Only fixed
labels and elapsed milliseconds reach errors. Each failed outbound attempt now
has its own measured latency; pre-call gates stay unmeasured. Zero milliseconds
renders as a measurement in the admin table. Credentials and raw exception prose
remain excluded. No timeout, budget, routing order or production setting changed.

88 isolated provider/admin tests passed with no failures or skips, including all
five timeout categories, safe diagnostics and separate failed/successful failover
timings. The owner authorized merging PR #873. Main advanced with #856 at
0f059f29; only this status document conflicted, and both entries are preserved.
CI 50202197730 passed on 114a4a78. Main then advanced with #872 to
b3b6dd81; reconciliation again preserves both status entries and leaves the AI
implementation unchanged. CI 50209405783 passed on dab7e2ce. Main advanced
again with #875 to e8b4846a; both entries are preserved and this AI handoff is
now at the end of the document to avoid repeated top-entry conflicts. Next: require fresh full CI, merge normally, verify guarded deployment, and
run one live Cloudflare JSON test to observe the actual failing phase. No
live provider success or cause is inferred from synthetic tests.

## Four-floor consistency review — December 19, 2026

Branch `review/four-floor-spacing` contains the combined changes from
[Beach #899](https://github.com/jongsky25/css-is/pull/899) and
[Café and Field #906](https://github.com/jongsky25/css-is/pull/906).
It reconciles the shared assets and walking rules and adds a common toolbar,
name thresholds and minimum artwork width. Office companions use aisle
positions. Large groups on the other floors reserve space between tap centers.
See [companion spacing](OFFICE_FLOOR_ROUTINES.md#companion-spacing).
Use the combined draft for review. Both original drafts are preserved and
would duplicate these changes if released separately.

Ten focused Chromium checks and five WebKit checks passed, including phone
interactions and the new four-floor spacing coverage. The walking route
checks, JavaScript syntax, release note and version dry run passed. The
isolated Fit layout audit covered 4, 8, 12, 25 and 35 synthetic companions
at 320 and 390 pixels wide, in landscape at 844 × 390 and on desktop at
1280 × 844. Center hit tests and visible name spacing passed. Artwork can
still touch on narrow screens. Physical phone verification remains open.

Next, review the combined draft's own CI. Keep all three drafts unmerged
and leave the shared preview and production unchanged per the owner's hold.

### Meeting sign clearance on small screens

[Draft #909](https://github.com/jongsky25/css-is/pull/909) had one WebKit
failure on bd6291eb. At 320 pixels with 35 companions, the meeting sign
could cover a companion's center depending on the system font. The revised
Office layout moves that arrival to the open right aisle. The four-floor
test now checks the meeting button as well and exercises the sign at its
full allowed width. The new test reproduced the original failure locally.
The revised layout passed a WebKit hit test at four widths from 320 to 428
pixels with four font settings. Walking routes and syntax checks passed.

Check the new CI run before review. A physical device is still needed for
phone acceptance. Keep #899 and #906 open pending approval of the combined
draft. Merging and deployment remain on hold.

### Crowded arrivals and walks on all four floors

The combined [draft #909](https://github.com/jongsky25/css-is/pull/909)
on `review/four-floor-spacing` now staggers arrivals. At 25 companions or
more, on-foot art uses 76% of the button width with a 26 px minimum. The
buttons and foot anchors retain their sizes and positions relative to the
walk. Automatic routines consider occupied seats, current positions and
reserved destinations. Long walks can bend around people when the scenery
allows it. The [routine guide](OFFICE_FLOOR_ROUTINES.md#companion-spacing)
describes the limits.

Across 80 synthetic Chromium Fit layouts, all 1,344 avatar centers and
1,080 activity centers were reachable. For 35 companions per floor, the
combined number of intersecting artwork boxes at 320 px went from 242 to
122. At 390 px it went from 79 to 38. These counts include transparent
edges. Both engines passed the simulated touch checks for the meeting sign
and the adjacent Office arrival at three screen sizes.

A one-minute Chromium run on each floor with 35 companions at 390 px
sampled positions every 400 ms. No stationary pair was closer than 4% of
the map width. Close passes still occur. Automatic trips can be less
frequent when few destinations are free, particularly on the beach.
All four computers filled in 20 seeded Office routine runs after clearing
the aisle for desk approaches.

Next, check the new commit's CI and review the four floors on a physical
phone. Keep #899 and #906 open until #909 is approved. Merging, shared
preview publishing and production deployment remain on hold.

### Walking flow and activity frequency — December 20, 2026

Branch `review/four-floor-spacing` continues [draft #909](https://github.com/jongsky25/css-is/pull/909).
On the beach, in the Café and in the Field, groups of 25 or more now
compare open routes before starting optional walks. A missed seat no
longer gives a stroll the long rest intended for a seated activity.
A short walk on clear sand can use one grid step. The Office keeps its
room-based choices so walkers can get around desks. All four busy floors
try narrower turns when passing another companion. Speeds, tap areas,
artwork sizes, manual destinations and the four-walker limit are unchanged.

Compared with 06d7b57c, three one-minute Chromium simulations with 35
companions on the beach averaged 46.7 seconds with someone walking, up
from 30.3 seconds. The average number of distinct walkers went from 14.7
to 28.7. At 25 companions, time with motion rose from 41.3 to 54 seconds.
These are local observations at 390 px in Fit mode with a controlled clock,
400 ms samples and seeds 123456, 428 and 23. They do not predict every
visit. Companions can still cross in motion. The shared browser test
checks participation and time with motion on the crowded beach, and
the route test covers narrow turns, furniture and blocked strolls.

Next, review this commit's CI and verify the flow on a physical phone.
Keep #899 and #906 pending approval of #909. The shared preview, merge
and production deployment remain on hold.

### Idle gestures on four floors — December 20, 2026

Branch `review/four-floor-spacing` continues [draft #909](https://github.com/jongsky25/css-is/pull/909).
The [routine guide](OFFICE_FLOOR_ROUTINES.md#companion-interests) covers
the existing Office hobbies. Each floor now rotates through three local
gestures between walks, starting with watching the waves on the beach.
Floor gestures use the existing routine clock and leave travel, tap targets,
activity claims, spacing and avatar sizes unchanged. The extra head turns,
blinks and ear movements are limited to the active floor gesture.

All 23 focused suite checks passed without skips. Chromium and WebKit
at 390 × 844 verified all twelve turns, including
the existing Office stretch. The checks cover rotation, a beach head turn,
props, reduced motion, interruptions and the people list. A separate local
Chromium check covered quiet mode and live Café tray changes using a simulated
event stream. The review clip uses staged close-ups with shortened pauses.

Next, verify this commit's CI and check the timing and readability of
gestures on a physical phone. Keep #899 and #906 pending approval of
#909. Shared preview publishing, merging and deployment remain on hold.

### Beach stops and kayak boarding — December 20, 2026

Branch `review/four-floor-spacing` continues [draft #909](https://github.com/jongsky25/css-is/pull/909).
The [beach routines](OFFICE_FLOOR_ROUTINES.md#beach-activities) now use
open sand near the surf, palm shadows and BBQ. Companions can lie down
under the umbrella when the mat is free. A real visit takes priority.
The rider walks to the painted kayak and settles before paddling.
Reconnecting preserves the paddle destination for an existing claim.
The artwork determines whether a companion can show its back or uses
a profile or lean. Sizes, tap areas, walking speeds and existing spacing
thresholds are unchanged.

All 32 Office floor tests, 12 Chromium checks and seven WebKit checks
passed locally without skips. Both engines also passed the repeated
320-pixel test after the final BBQ speech adjustment. It covers the
grill and diner targets, the shade handoff, boarding, a replayed claim
and returning before the first stroke. The review video stages synthetic
visitors on a 390-pixel map and shortens the waits between activities.

Next, verify GitHub CI on this commit and review the beach on a physical
phone. Keep #899 and #906 open pending approval of #909. Shared preview
publishing, merging and deployment remain on hold.

### Shoreline strolls and walking pairs — December 20, 2026

Branch `review/four-floor-spacing` continues [draft #909](https://github.com/jongsky25/css-is/pull/909).
The [beach routines](OFFICE_FLOOR_ROUTINES.md#beach-activities) now
include short shoreline walks, occasional pairs and a pause for the view.
Each pair uses two walking slots. Either companion can be redirected.
Companions remember their last three stops and check for clear approaches
to seats and conversations. Sizes, tap areas, speeds and standing gaps
are unchanged.

All 32 Office floor tests, 14 Chromium checks and eight WebKit checks
passed locally without skips. Both browsers exercised single and paired
walks, the pause, returning to the same starting point, redirecting one
walker and avoiding a stationary guest at 320 pixels. The staged review
clip uses synthetic guests on a 390-pixel map and shortens the waits.

Compared with `5b7d178a`, ten matched 90-second Chromium simulations
at 390 pixels used 8, 12, 20, 25 and 35 guests with two seeds per size.
At 400 ms intervals, 7 of 2,545 walking samples were within three map
width percentage points of a stationary guest by the standing gap
measure, down from 97 of 2,944. Returns to one of the last three sampled
stops fell from 75 of 558 arrivals to 38 of 522. In both 35-guest runs,
28 companions walked in the first minute, with fewer active samples
than before and no room for pairs. These are synthetic observations.
Moving companions can still pass close together.

Next, check CI on the pushed commit and verify walks and tap redirects
on a physical phone. Keep #899 and #906 open pending approval of #909.
Shared preview publishing, merging and deployment remain on hold.

#### Moonlit surf check on the same draft

[CI on 2453efd3](https://github.com/jongsky25/css-is/actions/runs/50590615942)
timed out waiting for the surf glow to change. A local check confirmed
that a refresh from the appearance service can overwrite the test's
browser-only toggle and restore the original canvas. The test now
publishes each change through the isolated admin fixture and checks the
open beach after a focus refresh. It still verifies the surf pixels,
kayak and daylight fallback. The updated test passed locally both under
normal conditions and with appearance responses delayed by 1.2 seconds.
No production lighting code changed.

Next, verify CI on this follow-up and review the beach on a physical
phone. Keep the same draft, preview, merge and deployment holds.
