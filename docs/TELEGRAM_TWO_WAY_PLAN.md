# Office Connect ↔ Telegram delivery plan

## Current status — December 21, 2026

T0 through T4.3.2 and [#572](https://github.com/jongsky25/css-is/pull/572)
have merged. The owner confirmed private linking and calendar retrieval.
The complete T4.4 workflow still lacks hosted evidence. Follow the
[hosted acceptance guide](TELEGRAM_HOSTED_PILOT.md) for scope, evidence
and stop conditions. The November 4 [production testing decision](TELEGRAM_PRODUCTION_TEST_PLAN.md)
supersedes the isolated pilot instructions below. No additional feature,
group or scheduled message is authorized by this plan.

Repository: jongsky25/css-is.
Planning baseline inspected: abf3141 (merge of PR #458).
Owner: Office Connect maintainers. Delivery agent: Sol or another assigned coding agent.

## Historical completion priority — November 3, 2026

Stage 2 is now explicitly authorized by “do stage 2”. See the
[operator runbook](TELEGRAM_PILOT_OPERATOR.md) and the current status entry for
implemented tooling, protected target creation, 101 regression / 14 shuffled pilot
checks, credential blockers and fresh-head CI. No hosted acceptance is claimed;
production release remains separately deferred.

The owner requested a handoff to finish the current private-feature batch through
three stages. Optional feature additions are frozen; use the
[finishing handoff](TELEGRAM_FINISHING_HANDOFF.md) for exact-head CI/fixes,
explicitly approved pilot/acceptance and separately approved production release/
activation. Live/deployment deferrals remain until scoped approval. Later backlog
items are not prerequisites to closing this batch, and unverified T4.4 remains
separate.

## Finishing evidence and pilot proposal — November 3, 2026

Review head `edcc437` / 9.91 matches PR #572; actual main `625c60f` / 9.62 is
already incorporated. CI run 41637847706 passed 10,538 tests in each normal and
seed-311 shuffled order, clean JUnit and 447 offline AI cases in each order;
metadata, dependency/container audit and aggregate Required checks passed.
Avatar run 41637847714 passed 137 functional tests, clean JUnit and rig/contact-sheet steps. No new runtime defect was
observed and no gate was changed. These are inspected-head results; the later
documentation commit needs its own complete CI. Final evidence is recorded in
PR #572 without repeatedly moving the candidate to record check conclusions.

The [stage-2 isolated pilot plan](TELEGRAM_STAGE2_PILOT_PLAN.md) specifies the
separate proposed HF target, dedicated bot, source-visibility/reachability choice,
local pilot-tooling prerequisites, synthetic accounts/fixtures, switch/consent
batches, per-case actual receipt and pause/release gates. It does not provision a
target or claim the separate launcher exists. All hosted acceptance remains
Pending, including T4.4. No publication, activation, real messages, production
merge/deploy or optional feature work occurred. Next: finish final-head stage 1,
then resolve the concrete target/access prerequisites before stage-2 approval.

## Start here in any chat

Read this entire file, applicable repository instructions, and the current source before working. This file is the durable scope, progress ledger, and handoff for the Telegram integration.

Suggested prompt:

> Continue the Office Connect Telegram plan in docs/TELEGRAM_TWO_WAY_PLAN.md. Reconcile its progress with merged code, select the first ready incomplete increment, implement only that increment, run its acceptance checks, and update this Markdown in the same PR. Report the PR, checks, remaining limitations, and next increment. Do not treat merged code as proof of live deployment.

**Mandatory maintenance rule:** update this file when an increment starts, its scope changes, it becomes blocked, an implementation PR opens, it merges, or its live pilot is verified. Every implementation PR must include the corresponding plan update. At the start of a later chat, reconcile stale statuses with GitHub before choosing work.

Use statuses: planned → in progress → in review → merged → pilot verified. Use blocked with a concrete reason and unblock action. Keep implementation status separate from deployment/activation status. Never mark work complete solely because code exists or mocked tests pass.

For every started increment, record: owner, date, branch/PR, changed behavior, checks and results, known gaps, deployment/feature-switch state, and next action. Record merge SHA and live evidence when available. If merge metadata was unavailable in the PR itself, reconcile it in the next documentation update.

## Goal and first release

Telegram is a conversational interface to Office Connect. Office Connect owns records, permissions, business rules, and audit history.

First complete workflow:

Team calls bot → exact meeting preview → confirmation → Office Connect calendar entry → linked conference-room request → actual approval status and subsequent changes returned to the right Telegram conversation.

The first release includes private account linking, registered team groups, permitted calendar lookup, room-slot lookup, meeting creation, room requests, status updates, and reminders. Use the existing Office Connect calendar and conference-room model. Do not assume a catalog of multiple rooms or personal Google/Outlook free/busy exists.

Start with commands, buttons, and guided fields. Natural-language extraction follows a working deterministic flow. A language model can propose fields; business services decide whether an action is allowed.

## Verified repository baseline

- Telegram currently provides optional private unread-discussion reminders through Apprise. Its documented pilot excludes groups, business content, and inbound commands.
- Calendar and room services already exist, including approval rules and linked calendar/room records.
- The versioned API supports permission-checked work/document reads and task acknowledgement/submission with durable receipts. Existing task writes require registered user sessions; read credentials do not grant bot writes.
- The change feed covers documents and shared work/tasks. It is not a universal calendar/room event feed or a complete permission synchronization protocol.
- MCP provides permission-checked reads and has its own phased expansion plan. Telegram must not silently widen MCP grants or bypass its boundaries.
- This baseline is source inspection, not verification of production configuration or delivery.

References:
[Telegram pilot](APPRISE_TELEGRAM_DIGESTS.md),
[API access](INTEGRATION_ACCESS.md),
[change feed](INTEGRATION_CHANGES.md),
[webhook adapter](INTEGRATION_WEBHOOKS.md),
[MCP plan](MCP_PHASED_EXPANSION_PLAN.md),
[calendar source](../office_calendar.py),
[calendar routes](../calendar_routes.py),
[room routes](../rooms_routes.py),
[task operations](../integration_operations.py).

## Product and implementation decisions

1. Link a Telegram numeric user ID to an authenticated Office Connect account using an expiring single-use flow. Never identify staff by display name or username alone. Never collect Office Connect passwords or browser cookies in Telegram.
2. Register each group explicitly, with an Office Connect owner, permitted purpose, and defined shared audience. Telegram group membership never grants Office Connect access. Staff must start a private bot conversation before private delivery can work.
3. Sensitive/personal results go to the linked person's private chat or signed-in page. Group messages contain only explicitly approved shared fields. A requester's access alone does not authorize disclosure to the whole group. Resolve the audience model before enabling group reads.
4. Reuse domain services and current actor authority. Add action-specific delegated authorization; do not impersonate a global administrator or reuse browser sessions as bot credentials.
5. Each write has a structured preview, actor-bound expiring confirmation, expected record revision where applicable, durable operation ID, and receipt. Recheck account, grant, permissions, conflicts, and module state when committing. Duplicate updates and button clicks return the original outcome.
6. Store Telegram update IDs and action receipts durably. Verify inbound webhook authenticity, limit request sizes/rates, and acknowledge only after durable receipt. Specify restart and retry handling before enabling actions.
7. Record outbound work durably with the business change where possible. Recheck destination eligibility before sending. Distinguish queued, accepted by Telegram, failed, and uncertain delivery. Telegram acceptance is not proof of reading. Do not promise exactly-once message delivery or blindly resend uncertain attempts.
8. Calendar creation and room approval are distinct. Requested slots do not constitute a confirmed booking. Report partial outcomes and reuse the original operation when recovering.
9. Use Asia/Manila as the office default and show date, time, duration, and timezone before confirming. Resolve ambiguous dates and participant names. Never infer consent from general group conversation.
10. Start with explicit bot commands/replies and only context Telegram actually provides. Account for privacy mode, bot removal, group migration, changed membership, and revoked access. No assumption of arbitrary past-chat retrieval.
11. Enable capabilities independently and default new actions off. Preserve existing private digest behavior. Document disconnect, pause, restore, and recovery behavior.
12. Keep dependencies consistent with the existing Python application. A new platform, database, queue, or AI framework requires a demonstrated need; it is not a prerequisite for this plan.

## Phases and bounded increments

Implement one increment per PR. If an increment needs multiple independent migrations or workflow changes, split it into numbered children and update this file first. Dependencies are gates, not permission to bundle all subsequent work.

| ID | Deliverable and boundary | Depends on | Required acceptance evidence |
| --- | --- | --- | --- |
| T0 | Inventory exact domain services, permission predicates, hosting constraints, schemas, and delivery architecture. Specify webhook vs polling, action grants, group audience, receipts, retention, and switch names. Documentation/design only. | None | Concrete field/role matrix and failure-state contract; identify any service extraction needed. |
| T1.1 | Add durable Telegram connection, update, operation, and delivery storage with migrations and independent switches. No business actions. | T0 | Upgrade/restart/restore fixtures; existing digest regression checks; switches default off. |
| T1.2 | Receive authenticated updates; deduplicate; handle private /start and /help; provide bounded delivery handling. | T1.1 | Invalid webhook rejected; duplicate update processed once; restart recovery; malformed/oversized input rejected. |
| T1.3 | Account link, connection status, disconnect, and revocation. | T1.2 | Expiry/replay/cross-account tests; deactivated users denied; disconnect blocks next read/write/send; credentials absent from logs. |
| T1.4 | Register groups and topics, establish permitted shared fields and routing, handle removal/migration. | T1.3 | Unregistered groups denied; unauthorized staff cannot bind a group; restricted data never sent to a group; changed membership handled by defined audience policy. |
| T2.1 | Private calendar lookup with bounded dates, paging, and source links. | T1.3 | Low/high privilege parity with calendar screens; empty, disabled, revoked, and timezone cases. |
| T2.2 | Room-slot availability and own request status. Read only. | T2.1 | Free/requested/booked/closed match source rules; holidays, booking horizon, and conflicts represented accurately. |
| T2.3 | Group-safe schedule/room lookup using registered audience rules. | T1.4, T2.2 | Requester-only information stays private; approved group projection and source links tested. |
| T3.1 | Reusable action preview/confirmation/receipt contract and calendar create service extraction if needed. Keep bot creation disabled. | T2.3 | Cross-user/expired/replayed confirmations; stale state; timeout after commit; two clients racing; UI behavior preserved. |
| T3.2 | Create one non-recurring calendar meeting through guided input, in private or registered group contexts. | T3.1 | Correct participants/audience/time; same permission rules as UI; one record on repeated clicks; receipt and source link. |
| T3.3 | Submit one conference-room request and link it to an existing permitted meeting. Preserve normal approval. | T3.2 | Conflict recheck; pending vs approved; unauthorized linking denied; duplicate submission recovery; no automatic approval. |
| T3.4 | Combine meeting creation and room request into the guided meeting flow. | T3.3 | Calendar-success/room-failure shown clearly; retry does not recreate meeting; source links and next responsible party shown. |
| T4.1 | Add durable calendar/room change events and delivery routing for committed changes from any supported interface. | T3.4 | UI-originated changes captured; rolled-back writes emit nothing; routing and revocation checked; replay does not repeat business actions. |
| T4.2 | Send meeting changes and room decision results to eligible private/group destinations. | T4.1 | Approval/decline/time-change cases; bot blocked/removed; provider failure and uncertain responses; no disclosure after disconnect. |
| T4.3.1 | Add self-service calendar/room channel preferences and Manila quiet hours for automatic change/status notices, including owned group updates. Preserve interactive replies and existing digest/alert controls. | T4.2 | Own-account/CSRF/stale-form checks; cross-midnight UTC/Manila deferral; no provider attempt during quiet; channel opt-out/final-send fences; email/Telegram choices do not silently re-enable the other channel. |
| T4.3.2 | Add configurable durable calendar/approved-room reminders using the preferences and quiet hours from T4.3.1. | T4.3.1 | Timezone/day boundaries, rescheduled/cancelled sources, scheduler restart, per-occurrence deduplication, current authority and repeated runs; new reminders default off. |
| T4.4 | Pilot the complete first release with linked test staff and one approved group; record runbook and rollback. | T4.3.2 | Real group request → calendar → room approval → Telegram update; UI changes return correctly; revoked account denied; deployed SHA recorded. |
| T5.1 | Parse explicitly supplied natural-language meeting details into the existing preview. | T4.4 | Ambiguous dates/names prompt clarification; quoted content cannot bypass permissions; no write without confirmation; guided fallback works. |
| T5.2 | Permit meeting edits using the existing revision/confirmation contract; recurring events require a separately scoped child increment. | T4.4 | Concurrent edits rejected; room/time implications explicit; notifications reflect final state; existing UI rules preserved. |
| T6.1 | Split: T6.1a private interactive task/work lookup; T6.1b assignment/status notifications. | T6.1a: verified private linking/webhook reads; T6.1b: T4.4 | Reuse read/feed permission rules; hidden linked documents respected; deduplication and disconnect verified. |
| T6.2 | Private task acknowledgement after exact preview and confirmation. | T6.1a; separate action grant | Current assignee authority; duplicate and stale-state recovery; read-only grants cannot write. |
| T6.3 | Private task submission for review after signed-in output preparation and private confirmation. | T6.2; separate action grant | Existing readiness/review rules; private submission content protected; durable receipt and reviewer notification. |
| T7 | Expand additional modules through separately specified read → draft → submit increments. No blanket write enablement. | T4.4 and relevant services | Each child has exact fields, authority, acceptance tests, and independent switch before implementation. |

## Later-module backlog

These are candidates, not ready-to-build increments. Promote one at a time into the table with concrete acceptance criteria.

| Module | Telegram into Office Connect | Office Connect back to Telegram | Default context |
| --- | --- | --- | --- |
| Documents | Permitted lookup, routing/review status; later reviewed drafts | Routing/review notices and signed-in links | Private; group metadata only if explicitly allowed |
| Supplies | Catalog, own draft/request submission, receipt acknowledgement | Approval, collection, issue status | Private |
| Travel | Own checklist/status; later draft and review submission | Missing items, deadlines, reviewer feedback | Private |
| Meals/work arrangements | Own eligible request/update | Submission and decision status | Private |
| Activities/reports | Permitted schedules and aggregate summaries; later activity drafts | Schedule/report notices | Audience checked |
| Approvals | Initially open signed-in approval screen; later separately scoped decisions | Notify assigned approver and requester | Private, role checked |

Cancellation, deletion, withdrawal, official signing/dispatch, financial posting, stock adjustments, sensitive wellness details, and role/credential administration remain in existing Office Connect screens for this plan. Telegram may link to those screens. This boundary does not remove existing UI capabilities.

Google/Outlook two-way calendar synchronization, external free/busy, automatic video-meeting creation, multiple-room inventory, automatic monitoring of all group conversation, voice/file ingestion, and bulk operations require separate scopes. ICS feeds alone do not implement two-way synchronization.

## Definition of done for each increment

- User-visible behavior and exact scope match the increment.
- Current authorization and domain rules are reused, including disabled-module behavior.
- Meaningful tests cover success, denial, stale state, and applicable duplicate/restart/failure cases.
- Run repository-required checks and focused regressions; record actual commands/results.
- No real staff data, bot tokens, chat IDs, or private content appear in test artifacts.
- Migration and recovery effects are documented; feature switches and operator steps are explicit.
- This plan is updated in the same PR, with evidence and next action.
- Mark merged only after merge is confirmed; mark pilot verified only after real hosted evidence. A code-complete increment may remain disabled pending its pilot.

## Progress ledger

T0 merged in PR #465 at `4cd01a0bfd17ccf57dba12b05a24c72bfd098f29`. T1.1 merged in PR #466 at `bef000127846aebb9fc1176c190664797d262eb4`. T1.2 merged in PR #467 at `5490f454d6c9e9d43e7e9599be8174ec454cba55`. T1.3 merged in PR #468 at `bb9bc86407f641a0244617113d0f1fa271b12906`. T1.4 merged in PR #469 at `0f10b242032479a588e98209b17333dba28f0015`. T2.1 merged in PR #470 at `e1394120781c7d4838cee8c1fa9aa7d9c497437b`. T2.2 merged at `540705db32dfadadb8be8b38122dccfe71deb79d`. T2.3 merged in PR #472 at `43e6c660cf46242417dbc3ab49bb588ad9d2b262`; T3.1 merged in PR #474 at `62b216531c580cd3258c84fb4c21fb1c6235bfe4`; T3.2 merged in PR #476 at `59cb776b2a80c440201ae3eec78af939ca6c0cce`; T3.3 merged in PR #478 at `2684e78d36f9d736d935463047226d4283ff7ad3`; T3.4 merged in PR #482 at `6c2c7788d28f64c430e6e395606a188a677330ae`; T4.1 merged in PR #484 at `ab544d1a955353c1075639bbaaf2a422cca14e3e`. All two-way capabilities remain default-off; no live verification is recorded.

| Increment | Status | Owner / date | PR / commit | Evidence | Activation / next action |
| --- | --- | --- | --- | --- | --- |
| Planning document | Published | Codex / 2026-10-25 | See GitHub file history | Source inspection at abf3141; documentation-only change | Plan available for cross-chat handoff |
| T0 | Merged | Codex / 2026-10-25 | [PR #465](https://github.com/jongsky25/css-is/pull/465), `docs/telegram-t0-contract` | [Source-backed design contract](TELEGRAM_T0_CONTRACT.md); main reconciled at f9e868e; checks below | Merged at `4cd01a0bfd17ccf57dba12b05a24c72bfd098f29`; live deployment unverified |
| T1.1 | Merged | Codex / 2026-10-25 | [PR #466](https://github.com/jongsky25/css-is/pull/466), `feat/telegram-t1-1-storage` | Four inert tables, independent default-off switches, migration/restart/restore and digest checks passed | Merged at `bef000127846aebb9fc1176c190664797d262eb4`; live deployment unverified |
| T1.2 | Merged | Codex / 2026-10-25 | [PR #467](https://github.com/jongsky25/css-is/pull/467), `feat/telegram-t1-2-webhook` | Authenticated intake, durable deduplication, private help, bounded delivery; checks below | Merged at `5490f454d6c9e9d43e7e9599be8174ec454cba55`; switches off; live deployment unverified |
| T1.3 | Merged | Codex / 2026-10-25 | [PR #468](https://github.com/jongsky25/css-is/pull/468), `feat/telegram-t1-3-linking` | Two-step linking, signed-in status/disconnect, grant and account-change revocation; checks below | Merged at `bb9bc86407f641a0244617113d0f1fa271b12906`; live deployment unverified |
| T1.4 | Merged | Codex / 2026-10-25 | [PR #469](https://github.com/jongsky25/css-is/pull/469), `feat/telegram-t1-4-groups` | Exact destination, administrator/owner consent, provider verification, fixed group status and lifecycle fencing; checks below | Merged at `0f10b242032479a588e98209b17333dba28f0015`; live deployment unverified |
| T2.1 | Merged | Codex / 2026-10-25 | [PR #470](https://github.com/jongsky25/css-is/pull/470), `feat/telegram-t2-1-calendar` | Current private calendar visibility, bounded windows, signed paging and source links; checks below | Merged at `e1394120781c7d4838cee8c1fa9aa7d9c497437b`; live deployment unverified |
| T2.2 | Merged | Codex / 2026-10-25 | [PR #471](https://github.com/jongsky25/css-is/pull/471), `feat/telegram-t2-2-rooms` | Private slots and own request status, source rules and revocation checks; evidence below | Merged at `540705db32dfadadb8be8b38122dccfe71deb79d`; read only; default off; next T2.3 |
| T2.3 | Merged | Codex / 2026-10-25 | [PR #472](https://github.com/jongsky25/css-is/pull/472), `feat/telegram-t2-3-group-reads` | Explicit per-entry version consent, safe slots and mobile sharing checks; evidence below | Merged at `43e6c660cf46242417dbc3ab49bb588ad9d2b262`, release 8.63; default off; next T3.1 |
| T3.1 | Merged | Codex / 2026-10-25 | [PR #474](https://github.com/jongsky25/css-is/pull/474), `feat/telegram-t3-1-confirmation` | Dormant confirmation/receipt contract and shared calendar service; 651 final tests passed | Merged at `62b216531c580cd3258c84fb4c21fb1c6235bfe4`, release 8.64; next T3.2 |
| T3.2 | Merged | Codex / 2026-10-25 | [PR #476](https://github.com/jongsky25/css-is/pull/476), `feat/telegram-t3-2-meetings` | Guided form/private confirmation, atomic receipt and mobile checks; evidence below | Merged at `59cb776b2a80c440201ae3eec78af939ca6c0cce`, release 8.67; all required CI passed; next T3.3 |
| T3.3 | Merged | Codex / 2026-10-25 | [PR #478](https://github.com/jongsky25/css-is/pull/478), `feat/telegram-t3-3-room-requests` | Linked pending request, atomic notices/receipt and mobile checks; 764 tests passed | Merged at `2684e78`, release 8.69; all required CI passed; next T3.4 |
| T3.4 | Merged | Codex / 2026-10-25 | [PR #482](https://github.com/jongsky25/css-is/pull/482), `feat/telegram-t3-4-meeting-room` | Combined guided meeting and separate room child; 849 tests passed | Merged at `6c2c778`, release 8.72; all required CI passed; next T4.1 |
| T4.1 | Merged | Codex / 2026-10-25 | [PR #484](https://github.com/jongsky25/css-is/pull/484), `feat/telegram-t4-1-change-events` | Durable source changes and metadata-only routing; 926 tests passed | Merged at `ab544d1`, release 8.73; all required CI passed; next T4.2 |
| T4.2 | Merged | Codex / 2026-10-25 | [PR #485](https://github.com/jongsky25/css-is/pull/485), `feat/telegram-t4-2-change-notices` | Safe notices through the existing durable sender; 927 regressions + 29 release tests passed | Merged at `e78dfcb`, release 8.75; all fresh CI passed; next T4.3.1 |
| T4.3.1 | Merged | Codex / 2026-10-25 | [PR #486](https://github.com/jongsky25/css-is/pull/486), `feat/telegram-t4-3-1-preferences` | Channel controls and quiet hours; 1,013 regressions + 29 release tests passed | Merged at `3e88262`, release 8.76; all required CI passed; next T4.3.2 |
| T4.3.2 | Merged | Codex / 2026-10-25 | [PR #487](https://github.com/jongsky25/css-is/pull/487), `d68fc899dd343f94235c2d4b1e49b27d824ed98b` | Durable private Telegram reminders; implementation evidence below | Operator supplied /ops build evidence for v8.77 / d68fc89 on 2026-10-27; replies remain unverified |
| T4.4 | In progress; hosted workflow unverified | Codex / 2026-10-31 | PR #569 and #570 merged; [hosted runbook](TELEGRAM_HOSTED_PILOT.md) in #488 | Private `/start` receipt recorded; latest main deployment workflow passed at e0dde74; all components remain on Hugging Face | Owner confirms hosted linking/calendar reads. Draft 9.58 private actions await later live acceptance; resolve/verify outgoing provider connectivity for group/notice/reminder and the full revocation/rollback pilot. Private webhook replies alone cannot complete it. |
| T6.1a | In review (draft) | Codex / 2026-11-01 | [PR #572](https://github.com/jongsky25/css-is/pull/572), `feat/telegram-private-work-lookup` | Private interactive task/work lookup; owner explicitly selected this expansion | Separate work consent/switch; webhook reads do not require T4.4 outgoing delivery. See [runbook](TELEGRAM_WORK_LOOKUP.md). |
| T6.2–T6.3 | In review (draft); same batch by owner request | Codex / 2026-11-01 | PR #572 | Separate action grants/switches; private previews, explicit confirmation, canonical task workflow and atomic receipt | Build/test with synthetic data now; deployment and live acceptance explicitly deferred |
| T7.1a | In review (draft) | Codex / 2026-11-01 | Draft PR #572 | Private document metadata lookup and status; separate permission/switch | Owner selected this independent private read child; hosted acceptance deferred |
| T7.2a | In review (draft) | Codex / 2026-11-01 | Draft PR #572 | Own supplies requests and source approval/collection status; separate read scope | Independent private read; no stock/approval/write access or live activation |
| T7.3a–T7.5a | In review (draft) | Codex / 2026-11-01 | Draft PR #572 | Owner-only travel, standalone/room-linked meals and arrangement filing status; separate scopes/switches | No source writes or live activation; see personal lookup runbook |
| Private menu/discovery | In review (draft) | Codex / 2026-11-01 | Draft PR #572, candidate 9.59 | Current-account grouped menu/status and record-specific next steps; later acceptance checklist | Live testing/activation remain deferred; inspect fresh exact-head CI |
| T5, T6.1b, other T7 | Planned | Unassigned | — | Not implemented | T4.4 remains a prerequisite for push/group expansion |

### T0 handoff — 2026-10-25

- Owner: Codex. Draft [PR #465](https://github.com/jongsky25/css-is/pull/465), initial design commit `9148395`; opened and merged 2026-10-25 at `4cd01a0bfd17ccf57dba12b05a24c72bfd098f29` (release 8.54). Started and completed design on `docs/telegram-t0-contract` from main `f9e868e`; no merged T0 implementation was present at reconciliation.
- Delivered: [T0 contract](TELEGRAM_T0_CONTRACT.md), including exact service/field/role matrix, webhook choice, proposed schemas, grants, group disclosure policy, retention, switch names, restore/retry state contract and required service extractions. Documentation only.
- Checks: `git diff --check`, `python scripts/lock_dependencies.py --check`, `python scripts/check_vendor_dependencies.py`, `python scripts/ai_evaluation.py contract --base origin/main` passed. Relative Markdown links and six required contract sections verified with a local Python check.
- Initial release limitation: `python scripts/check_release.py release --base origin/main` fails because application version remains 8.53. CI applies this gate unconditionally, including documentation PRs. The initial documentation-only revision left release metadata unchanged; resolved on user instruction to merge by adding release 8.54 metadata and matching service-worker cache version. The release metadata gate now passes. No runtime tests were run for the original design-only change; release metadata was subsequently added to satisfy CI.
- Deployment/switch state: no deployment, credentials, webhook registration or feature activation performed. All two-way capabilities remain unimplemented/inactive. Existing digest behavior unchanged by this documentation change.
- Known gaps: production storage paths, snapshot durability, webhook ingress and Bot API egress remain unverified. Snapshot rollback may lose local commits; business writes must stay off until reconciliation/recovery is demonstrated. Design review is not live evidence.
- Next increment, now started after T0 merge: T1.1, four inert durable tables, independent default-off switches and migration/restart/restore fixtures plus existing digest regressions. Do not include inbound handling or business actions.

### T1.1 operator and implementation handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t1-1-storage`, based on T0 merge `4cd01a0`. [PR #466](https://github.com/jongsky25/css-is/pull/466) opened 2026-10-25; implementation commit `0b32c19`; merged at `bef000127846aebb9fc1176c190664797d262eb4`.
- Scope: additive `telegram_storage.install` via `storage.init_db`; four empty tables and independent exact-`1` environment switches from the T0 contract. No receiver, transport, scheduler, account linking, grants or business actions. The host upload closure includes the new module.
- Migration: normal application initialization installs tables/indexes idempotently. Existing business rows and Apprise digest preferences are preserved. No database topology change. A normal process restart preserves rows, claims and generations; this increment does not execute or recover queued work.
- Restore: all current `app.py` snapshot/seed hydration paths call `backups.clear_restored_sessions`; deliberate `backups.restore_backup` does too. That hook now pauses two-way connections even for routine snapshot recovery, rotates random generations, clears received payloads and stale claims, cancels pending operations/updates/deliveries and marks interrupted sends uncertain. Committed/partial/failed receipts and provider acceptance metadata remain. Legacy snapshots without these tables are supported. Future grant/group/preview increments must extend the hook when their tables exist.
- Operator steps: keep every `CSS_TELEGRAM_*_ENABLED` capability unset or `0`; do not register a webhook. Existing `CSS_APPRISE_TELEGRAM_ENABLED` remains separate. Turning a new switch on cannot activate a capability in this storage-only release. No bot secrets are needed for T1.1.
- Pause/rollback: unset the new switches; leave additive tables in place rather than deleting receipts. A code rollback must retain the restore hook before any future reactivation. After restoring a snapshot, do not manually mark rows active or resend uncertain work; receipt reconciliation and relinking belong to later increments. Existing digests retain their current separate restore semantics.
- Limitations: no cleanup worker or retry engine is implemented here; T1.2 and subsequent increments own runtime handling. Real production storage durability and transport remain unverified. No live sends or deployment verification claimed.
- Checks (using isolated `/tmp/telegram-test-venv`, installed from hash-locked `requirements-test.txt`, with `CSS_TEST_NOW=2026-10-20T06:00:00`):
  - `python -m pytest tests/test_telegram_storage.py tests/test_work_channels.py tests/test_deploy_hf.py tests/test_backups.py tests/test_phase0_persistence.py tests/test_persist_health.py tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t1-1.xml`: 125 passed, no failures/skips. JUnit gate passed.
  - After adding actual `make_backup`/`restore_backup` coverage and invalid-state checks: `python -m pytest tests/test_telegram_storage.py --tb=short`: all 18 passed.
  - `python -m pytest tests/test_work.py -k 'digest or notification_preferences or routine_bell or quiet_preferences' --tb=short -q`: passed (exit 0).
  - `git diff --check`, release metadata (`--base origin/main`), dependency lock, vendor integrity, AI evaluation contract, compile checks and `pip check`: passed. Existing Starlette/httpx deprecation warning only. Full repository/browser suites were not run; no UI changed.
- Release metadata: 8.55 in version/changelog/service-worker cache, satisfying the unconditional release gate. T1.1 merged as PR #466; no deployed SHA or live evidence available.
- Next: T1.2 authenticated update ingestion, durable deduplication, private `/start` and `/help`, bounded handling. Do not bundle linking or calendar actions.

### T1.2 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t1-2-webhook`, based on T1.1 merge `bef0001`. [PR #467](https://github.com/jongsky25/css-is/pull/467) opened 2026-10-25; implementation commit `a86b6f8`. Merged as PR #467 at `5490f454d6c9e9d43e7e9599be8174ec454cba55`; live deployment/pilot unverified.
- Delivered: `telegram_bot.py` authenticated webhook, durable receipt and rate limits, neutral private `/start` and `/help`, database-backed help queue and bounded processing/delivery; `telegram_transport.py` one fixed-provider Bot API attempt with bounded response, TLS, no redirects/retries or provider-body logging. Added scheduler call, exact public/Origin exception and runtime upload closure. Storage adds five indexes for rate checks, destination/connection history and retention only; no new tables or business workflows.
- Scope clarification: `/start` does **not** create a link challenge yet; T1.3 owns account linking. Group messages, callbacks, edited messages and unsupported commands are durably ignored. No arbitrary text, names, usernames, link arguments or provider response bodies are saved. Only neutral private help can be rendered/sent. Existing digest behavior stays separate.
- Processing/recovery: commit receipt before HTTP 200. Duplicate provider update IDs return the existing acknowledgement, even at the rate limit. Up to 20 updates/tick; help enqueue and processed marker share one transaction. Up to 20 delivery candidates/tick, one per destination per second after acceptance, with committed sending markers and conditional finalizers. Expired internal processing/claimed leases can recover; interrupted sending becomes uncertain and never auto-resends. Restore cancels pending work and fences in-flight finalizers. Current account/connection generation, configuration fingerprint, switch and private destination are rechecked before sending.
- Failure handling: only definite Telegram 429 rejection enters retry_wait (honor retry_after up to the 24-hour expiry, max five attempts). Permanent 4xx rejection fails that attempt and suppresses older queued replies for the destination; a **new authenticated private command**, after the rejection, is required to attempt another neutral reply. This refines the T0 destination-pause rule for an unlinked help-only bot without adding a destination management workflow. Network timeout, ambiguous 5xx, malformed/mismatched response and interrupted sends stay uncertain. Accepted means provider acceptance, not reading.
- Retention: input content is never persisted; minimal help descriptors are cleared on processing. Each tick scrubs routing/payload fields from at most 20 update receipts older than seven days while keeping ID/hash tombstones for deduplication, and deletes at most 20 terminal delivery rows older than 180 days. Pending help expires 24 hours after receipt. No task/calendar operation cleanup exists yet because this increment creates no business operations.
- Activation: leave all switches unset/0 for this PR. A later help-only operator pilot requires validated `CSS_TELEGRAM_BOT_TOKEN`, a random 32–256 character `[A-Za-z0-9_-]` `CSS_TELEGRAM_WEBHOOK_SECRET`, `CSS_TELEGRAM_INBOUND_ENABLED=1` and `CSS_TELEGRAM_DELIVERY_ENABLED=1`. All link/group/read/write/reminder switches remain 0. Register exactly `POST /integrations/telegram/webhook` on the canonical verified HTTPS origin through Telegram setWebhook with the matching secret_token; no polling/getUpdates or automatic registration is performed by the app. Do not put tokens into shell history, URLs in logs or the Markdown.
- Before enabling: verify actual deployed SHA, durable local DB/snapshot paths and restore behavior, public HTTPS routing, bot ownership, provider egress, and one webhook owner. Use a synthetic private account to check `/start`, `/help`, duplicate update handling and restart before introducing real staff. No such hosted pilot was performed in this increment.
- Pause/rollback: disable inbound (503/no new receipts) and delivery independently. Queued help may wait until expiry; processing requires inbound on. Uncertain attempts never resume automatically. Disable both before rollback or webhook removal. Preserve receipts/tombstones; never reset IDs or bulk replay pending updates. A fresh user command may request another help response; it does not authorize replay of an uncertain send or any business action. Existing Apprise digests are controlled independently.
- Tests: with hash-locked `/tmp/telegram-test-venv` and `CSS_TEST_NOW=2026-10-20T06:00:00`, `python -m pytest tests/test_telegram_bot.py tests/test_telegram_transport.py tests/test_telegram_storage.py tests/test_work_channels.py tests/test_deploy_hf.py tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t1-2.xml` passed **126 tests**. `python -m pytest tests/test_request_origin.py tests/test_backups.py tests/test_phase0_persistence.py tests/test_persist_health.py tests/test_work.py -k 'not browser' --tb=short --junitxml=/tmp/telegram-t1-2-regressions.xml` passed **252 tests**. Coverage includes real application middleware, two concurrent receipt writers and send workers, enqueue rollback, restart, restore during send, credential-safe logs, bounds, rate limits, expiry, retries, retention and fixed-provider payload. No real network sends, credentials or staff data used. Full repository/browser suites were not run; no UI changed.
- Additional gates passed: diff whitespace, Python compilation, dependency lock, vendor integrity, AI evaluation contract, pip compatibility, release metadata 8.56 and both JUnit reports (no failures/skips). Existing Starlette/httpx deprecation warning only.
- Remaining gaps: no account linking/status/disconnect UI, group registration, calendar/room reads or writes. Production configuration and live behavior remain unverified; all two-way switches stay off by default. No external provider registration or activation performed.
- Next ready after T1.2 review/merge: T1.3 account link/status/disconnect and revocation, with expiring single-use challenge, cross-account and replay checks, action-specific consent and restore invalidation for its new tables.

### T1.3 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t1-3-linking`, based on T1.2 merge `5490f45`. [PR #468](https://github.com/jongsky25/css-is/pull/468) opened 2026-10-25; implementation commit `f7fabe5`. Merged as PR #468 at `bb9bc86407f641a0244617113d0f1fa271b12906`; live deployment/pilot unverified.
- Delivered: `telegram_links.py` service, `telegram_link_routes.py` signed-in `/account/telegram` page, discoverable from Connected tools; private `/start`, `/confirm CODE`, `/status`, `/disconnect` handling; additive `telegram_link_challenge` and `telegram_grant` tables/indexes and account-change trigger. Existing public webhook authentication and browser Origin protection remain intact; no new CSRF exemption was added for linking forms.
- Two approvals: `/start` under the independent link switch creates a ten-minute challenge without creating any connection/grant. The original private chat receives a code and a fixed signed-in page URL. The browser displays its current account, requires cookie-bound CSRF and explicit link consent, and permits separate optional `calendar.read` / `rooms.read` choices (unchecked by default). A successful browser claim consumes the claim code and queues an account/permission preview to the original private chat. Only that numeric sender's matching `/confirm` code, with the original browser session still current, activates the link/grants. Browser claims, sender checks, expiry and uniqueness are rechecked under the SQLite writer lock. Different update IDs cannot replay a consumed confirmation.
- Credential handling refinement: codes are 256-bit HMAC outputs over random 256-bit per-challenge nonces with phase separation, derived using the existing webhook secret. SQLite stores their hashes and nonce only; raw codes are rendered just before sending, never stored in the delivery descriptor or used in URLs. Key/bot rotation invalidates pending proofs. This permits durable private delivery without persisting plaintext codes. The browser session ID is held internally only while awaiting confirmation; it is never sent to Telegram and is cleared on confirmation/cancellation/expiry. No Office Connect password or browser cookie is collected in Telegram.
- Grant boundary: linking alone grants no business access; only browser-selected read scopes become separate consent records. Current grant checks bind account, connection generation and bot configuration fingerprint, active/eligible account, link switch and capability switch. All domain visibility/permission rules must still be enforced by future read services. This increment implements no calendar/room read handler and no write grant; forged write scopes are rejected.
- Disconnect/revocation: browser status and disconnect work while the link or delivery switch is off. `/disconnect` revokes synchronously in the authenticated intake transaction while inbound is on, even if linking/delivery is paused; it intentionally queues no post-disconnect message. It cancels that sender's pending challenges/updates/operations/sends, revokes grants and rotates the connection generation. Already-sending work becomes uncertain and stale finalizers cannot overwrite it. A future explicit `/start` can begin fresh consent; replacement of an active or paused binding requires disconnect first. No automatic revival after account reactivation.
- Account changes: active/must-change, role, username, password or salt changes atomically revoke the affected account's bot binding/grants, invalidate pending proofs and cancel pending work. Old historical claims cannot revoke another account's later consented binding. Logging out the browser invalidates a pending confirmation; it does not revoke a separately established delegated link. Restore pauses bindings, revokes all Telegram grants and invalidates pending challenges, in addition to T1.1 fences. Future group/preview tables must extend those hooks.
- Retention: scheduler batches expire/cancel pending challenges and clear their session IDs; expired challenge rows are purged after 24 hours (at most 20 per tick). Existing update/delivery retention remains. New grants retain consent/revocation metadata; no sensitive message body is persisted. Audit summaries describe link/confirm/disconnect without codes, chat IDs or cookies.
- Activation: every two-way capability remains off by default. Do not enable as part of this PR. A later operator pilot needs the existing authenticated inbound and delivery setup, `CSS_TELEGRAM_LINK_ENABLED=1`, the verified canonical HTTPS `CSS_BASE_URL`, and the same valid webhook secret/bot configuration. Keep group, calendar/room read/write and reminder switches off. First check private code → browser claim → original-chat account preview → private confirmation → signed-in active status → disconnect with delivery/link paused. Use synthetic staff first and verify expiry, forwarded-code rejection, account deactivation and restore before production staff. No such hosted pilot or provider registration was performed here.
- Pause/rollback: disable linking to stop new claims/confirmations; signed-in status/disconnect remain available. Disable inbound/delivery separately to stop their work. Retain additive tables/receipts, account-revocation trigger and restore hooks on rollback; never restore old grants or manually set connections active. In-flight provider requests cannot be recalled. Token rotation makes old grants ineligible until fresh disconnect/relink. Existing Apprise digests remain independent.
- Validation (hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, browser executable `/usr/bin/chromium`):
  - `python -m pytest tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_bot.py tests/test_telegram_transport.py tests/test_telegram_storage.py tests/test_work_channels.py tests/test_deploy_hf.py tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t1-3-focused.xml`: **147 passed**, including the final immediate-disconnect and account-transfer isolation checks.
  - `python -m pytest tests/test_telegram_bot.py tests/test_telegram_transport.py tests/test_telegram_storage.py tests/test_work_channels.py tests/test_deploy_hf.py tests/test_request_origin.py tests/test_backups.py tests/test_phase0_persistence.py tests/test_persist_health.py tests/test_work.py --tb=short --junitxml=/tmp/telegram-t1-3-regressions.xml`: **349 passed** (overlaps the focused suite).
  - `python -m pytest tests/test_phase0_security.py tests/test_integration_access.py tests/test_work_channels_browser.py --tb=short --junitxml=/tmp/telegram-t1-3-auth.xml`: **82 passed**, including existing session/integration consent and private digest browser behavior.
  - Diff whitespace, Python compilation, lock/vendor checks, AI evaluation contract, pip compatibility, 8.57 release metadata and JUnit gates passed. Existing Starlette/httpx deprecation warning only; full repository suite not run.
  - Browser evidence: The phone-sized flow uses a real local ASGI server and Chromium with JavaScript disabled; only provider I/O is mocked. The local HTTP test origin is isolated to the browser harness; production HTTPS origin validation has separate denial tests.
- Remaining gaps: no group registration or group reads, domain reads/writes, official room workflow or live deployment verification. Production settings and provider behavior remain unverified. Code completion is not activation or pilot evidence.
- Next ready after review/merge: T1.4 registered groups/topics and explicit shared audience/routing rules. T2.1 private calendar lookup is also dependency-ready after T1.3; follow table order and keep one increment per PR.

### T1.4 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t1-4-groups`, based on T1.3 merge `bb9bc86`. [PR #469](https://github.com/jongsky25/css-is/pull/469) opened 2026-10-25; implementation commit `1dc2008`. Merged as PR #469 at `0f10b242032479a588e98209b17333dba28f0015`; live deployment/pilot unverified.
- Delivered: `telegram_groups.py`, signed-in `/account/telegram/groups` routes and a script-independent page linked from the private account page; additive `telegram_group_request` / `telegram_group` storage, lifecycle/connection generation fences and fixed-provider `getChatMember` support. No business group projection, calendar lookup or room action is added.
- Registration: a currently linked Office Connect administrator sends bare `/register` in the exact group/topic. The authenticated receipt records an expiring ten-minute observed request; it sends nothing to that unregistered group. That same signed-in administrator must consent as owner, specify a nonempty bounded purpose and accept the shared-audience policy. The service verifies both their numeric Telegram user and the bot as current Telegram administrators outside the writer lock, then rechecks current session, owner connection generation, bot configuration, request state/expiry and uniqueness before committing. The purpose, owner, policy and registration generation are audited. Telegram usernames, chat titles and arbitrary group conversation are not collected.
- Initial ownership boundary: binder and consenting owner are the same linked Office Connect administrator. A regular staff member cannot register a group, even when they are a Telegram administrator. Separate staff ownership/delegation needs a later explicit workflow. A different owner requires explicit revocation of the old registration before fresh consent; paused registrations never resume automatically.
- Audience contract: all current and future members may see only explicitly approved shared fields; membership grants no Office Connect role/grant. `bureau_shared_v1` records the T0 field allowlists (calendar title/date/time/timezone/venue/status/signed-in link; room date/slots/availability). Personal data, participant names, notes, meeting URLs, request titles/reasons and private results never enter group delivery. **Only a fixed neutral connection-status string can actually be rendered in T1.4.** T2.3 must add explicit source-share opt-in and permission-checked business projection before enabling group reads.
- Routing: bare `/group_status` requires a current linked actor and an active exact chat/topic registration. Its durable receipt captures registration generation; enqueue/send recheck owner, actor, bot provenance, policy, switches, exact topic and generations. No fallback from a topic to the general group or another topic exists. Each group send freshly verifies the owner and bot as administrators, and a different requester as a current member. New members receive no Office Connect access and cannot request status without their own private account link. Private/linking/business delivery descriptors are rejected for negative group destinations.
- Bounded delivery: at most two group provider-verification candidates per scheduler tick, within the existing 20-candidate drain. Group work is committed as claimed before read-only membership checks; only a successful fresh local recheck commits sending before `sendMessage`. Claimed work can recover safely after a crash; interrupted sending stays uncertain without automatic retry. Topic IDs are included in the provider request and checked in its response. Provider bodies/exceptions/tokens never enter logs or stored receipts. Provider membership may change after a check; T1.4 sends no sensitive business content and cannot recall a request already in flight.
- Lifecycle: authenticated bot removal/demotion, owner demotion/departure, topic closure/reopening and migration pause routing synchronously with durable receipt, even when the groups switch is off. Ordinary member changes follow the approved all-current-and-future-members policy rather than granting directory access. Migration pauses both known destinations and never forwards old queued work; the new destination needs a fresh observed command, verification and consent. Connection/account changes and restore pause owned registrations, rotate generations and cancel pending group sends; already sending rows become uncertain and stale finalizers are fenced. Requester disconnect cancels their group sends without pausing an unrelated owner's registration.
- Migration/provenance: new private confirmations now store the configured bot identity/fingerprint directly on `telegram_connection`; upgrade adds nullable columns without assigning provenance to legacy rows. Older unbound links can still use their existing private pilot, but must disconnect/relink before group registration or group requests. This avoids silently trusting a changed bot. Fresh group requests are purged 24 hours after expiry in batches of 20; registries/purpose/audit metadata remain for operator history. Owner/admin listings are bounded to 50 recent registrations and 20 recent own observed requests.
- Activation: leave all switches off for this PR. A later synthetic group pilot needs the verified private-link setup plus `CSS_TELEGRAM_GROUPS_ENABLED=1`; keep business read/write switches off. The linked registering administrator and bot must both be Telegram administrators. With privacy mode retained, use explicit bare commands; no historical chat retrieval or arbitrary conversation monitoring is implemented. Configure webhook update delivery for message, my_chat_member and chat_member events so removal/demotion is observed; provider verification still fails closed if an event is missed. No webhook reconfiguration or external activation was performed here.
- Operator checks: sign in → private link → send `/register` in the intended group/topic → reload the groups page → verify exact destination and purpose → approve audience rules → verify administrators/register → request `/group_status`. Check that a sibling topic/unregistered group gets no reply, private fields never appear, unlinked members gain no access, and removal/migration/owner revocation immediately pauses/cancels work. Repeat consent after rejoining/migration; never manually reactivate rows or retarget old deliveries.
- Pause/rollback: signed-in owners and administrators can pause/revoke even when the groups pilot is off; stale-generation forms are rejected. Disable groups to stop new registration/routing, or delivery/inbound independently. Keep additive registry data, connection/group triggers and restore fences on rollback. Do not drop consent/receipt history or replay uncertain sends. All production storage/provider behavior and deployed SHA remain unverified.
- Validation (hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, `CSS_TEST_CHROMIUM=/usr/bin/chromium`):
  - `python -m pytest tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_bot.py tests/test_telegram_transport.py tests/test_telegram_storage.py tests/test_work_channels.py tests/test_deploy_hf.py --tb=short --junitxml=/tmp/telegram-t1-4-focused.xml`: **147 passed**.
  - After adding concurrent group-claim and pre-T1.4 schema upgrade/restart checks: `python -m pytest tests/test_telegram_groups.py --tb=short --junitxml=/tmp/telegram-t1-4-group-final.xml`: **22 passed**.
  - `python -m pytest tests/test_request_origin.py tests/test_backups.py tests/test_phase0_persistence.py tests/test_persist_health.py tests/test_work.py tests/test_phase0_security.py tests/test_integration_access.py --tb=short --junitxml=/tmp/telegram-t1-4-regressions.xml`: **333 passed**.
  - `python -m pytest tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t1-4-release.xml`: **29 passed**. All JUnit gates passed with no failures/skips; release metadata 8.58, dependency lock/vendor integrity, AI evaluation contract, pip compatibility, compilation and diff checks passed. Existing Starlette/httpx deprecation warning only.
  - Browser evidence: The local mobile flow uses Chromium with JavaScript disabled and mocked provider I/O. No real bot credentials, destinations, staff data or provider sends were used. Full repository suite not run.
- Next ready after review/merge: **T2.1 private calendar lookup** with bounded dates, paging, source links, module/visibility parity and revocation checks. Group business reads remain deferred to T2.3.

### T2.1 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t2-1-calendar`, based on T1.4 merge `0f10b24`. [PR #470](https://github.com/jongsky25/css-is/pull/470) opened 2026-10-25; implementation commit `864619a`. Merged as PR #470 at `e1394120781c7d4838cee8c1fa9aa7d9c497437b`; live deployment/pilot unverified.
- Delivered: `telegram_calendar.py` private lookup, command normalization/metadata receipt and bounded delivery integration, runtime upload closure and current-capability instructions on the signed-in private connection page. No schema migration, new credential type, business operation or group business renderer.
- Commands: `/calendar` defaults to today through six days ahead using Asia/Manila (UTC+8); `/calendar YYYY-MM-DD` selects one day; `/calendar START END [blend|mine|section|division|bureau]` accepts an inclusive maximum 31 days. The scope label is displayed; `bureau` means everything the current actor may see, not elevated authority. Section/division scopes must be offered by the current calendar viewer context. Malformed dates, reversed/oversized windows and unsupported scopes return neutral guidance without a source query.
- Source parity: use `office_calendar.items_between` with its current `viewer_context`, `entry_visible`, scope narrowing, directory appointments, recurrence/skips and linked-room folding. The explicitly allowed providers are entries, holidays and room-calendar items. Activities, leave, birthdays, comments/notes, people lists, meeting URLs, contacts, documents and travel filing chips are not projected. This matches the same selected providers on the calendar screen, not every layer of the full page. Room-calendar visibility/status comes from existing calendar rules; requested/standby rows are labelled not booked. Slot availability and own request-detail lookup remain T2.2 under separate room consent.
- Current authority: every intake/enqueue/render/send requires the linked numeric private destination, current connection generation/account and current `calendar.read` grant bound to the configured bot, `CSS_TELEGRAM_LINK_ENABLED` and `CSS_TELEGRAM_CALENDAR_READ_ENABLED`. Inbound and delivery retain their separate switches. No independent calendar-module switch exists in current UI source, so none is invented; unrelated Documents/work switches are not used to broaden or incorrectly gate this calendar provider.
- Privacy/revocation: update/delivery records retain only validated dates, scope and paging metadata; calendar titles, fields and rendered messages are never saved in those queues. Source data is projected from a fresh serialized snapshot immediately before provider I/O and authority/claim/configuration are checked again at the final send boundary. Visibility changes after enqueue filter current output; disconnect or grant/account revocation cancels/suppresses the reply. An in-flight provider request cannot be recalled. Group and topic input never enables `/calendar`, and all group delivery still rejects its descriptor.
- Projection/links: only permitted title/kind/status/date/time/all-day/venue/owner label and a signed-in source link are rendered. Fields are clipped and control characters removed; there is no Telegram parse_mode or arbitrary external link source. Canonical HTTPS origin must pass existing validation and fit within 200 characters. Normal entries and recurring occurrences link to their source entry/date; room-calendar items and holidays link to their existing signed-in calendar/room screens. Times are office-local and labelled Asia/Manila; no external free/busy inference is made.
- Bounds/paging: up to 2,000 currently visible items per query; larger results ask for a narrower range or the Office Connect page. Pages contain at most ten items and may be smaller to fit a 4,096 UTF-16-unit Telegram message. `/calendar_next TOKEN` carries a ten-minute HMAC-signed token bound to account, connection/generation, bot configuration, dates/scope, offset and a digest of the current visible projection. It grants no access on its own. Cross-user/tampered/expired tokens are denied; changed visibility/content asks for a new query rather than serving a saved page or silently skipping changed results. No paging table or cached calendar snapshot is stored.
- Existing pilot behavior: disabled/unconsented lookups are acknowledged as ignored without reading records or sending calendar data. `/help` advertises lookup only when its pilot switch is on; the signed-in account page displays command instructions only with current consent and enabled delivery/inbound. Existing links lacking calendar consent need explicit disconnect/relink with that checkbox selected; no read grant is added automatically. Existing private help, linking, group status and Apprise digests remain separately gated.
- Activation/runbook: keep all two-way defaults off in this PR. A later synthetic private pilot needs verified T1.3 link/inbound/delivery configuration, valid canonical HTTPS origin and `CSS_TELEGRAM_CALENDAR_READ_ENABLED=1`, plus the user's separate calendar read consent. Leave room-read/write, calendar-create and group business-read capabilities off. Verify `/calendar`, a 31-day query, a second page, empty results, recurring/holiday/timezone boundaries, source links, low/high privilege parity, source visibility changes and disconnect before using staff data. Group business reads remain deferred to T2.3. No provider registration, production configuration or hosted pilot was performed here.
- Pause/recovery: disabling the lookup switch or revoking its grant blocks the next source read/send, even for queued queries. Restore/disconnect use the existing generation/claim fences; ordinary restart preserves metadata receipts. Duplicate updates do not queue a second reply. Definite provider throttling may rerender current permitted data on retry; uncertain sends never replay automatically. Paging tokens require the existing stable application signing secret and current permission checks after restart; signing-secret changes invalidate old tokens.
- Validation (hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, browser executable `/usr/bin/chromium`):
  - `python -m pytest tests/test_telegram_calendar.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_transport.py tests/test_telegram_storage.py tests/test_work_channels.py tests/test_deploy_hf.py --tb=short --junitxml=/tmp/telegram-t2-1-focused.xml`: **173 passed**. Covers four account roles with directory/bureau/no-directory scopes, signed-in capability instructions, cursor tampering/cross-user/expiry/staleness, Unicode limits, source changes after enqueue, no cached message bodies, final-boundary disconnect, restart/deduplication, denied group requests and existing mobile browser flows.
  - `python -m pytest tests/test_calendar_scope.py tests/test_calendar_multi_units.py tests/test_calendar_api_ai.py tests/test_calendar_rooms.py tests/test_calendar_recurrence.py tests/test_calendar_page.py tests/test_request_origin.py tests/test_backups.py tests/test_phase0_security.py --tb=short --junitxml=/tmp/telegram-t2-1-regressions.xml`: **276 passed**.
  - `python -m pytest tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t2-1-release.xml`: **29 passed**. Release metadata 8.59 and all JUnit gates passed (no failures/skips), as did dependency lock/vendor integrity, AI evaluation contract, pip compatibility, compilation, whitespace and relative Markdown link checks. Existing Starlette/httpx deprecation warning only. Full repository suite not run; provider I/O is mocked and all data/identities are synthetic.
- Remaining gaps: production activation/deployed SHA and provider behavior remain unverified. No meeting creation, room-slot/request-detail command, group business lookup, external calendar synchronization or complete meeting workflow is delivered by T2.1.
- Next ready after review/merge: **T2.2 room-slot availability and own request status**, read only, reusing room business-day/holiday/horizon/conflict rules and separate `rooms.read` consent.

### T2.2 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t2-2-rooms`, based on T2.1 merge `e139412`. [PR #471](https://github.com/jongsky25/css-is/pull/471) opened 2026-10-25; implementation commit `55d850e`. Merged 2026-10-25 at `540705db32dfadadb8be8b38122dccfe71deb79d`, release 8.61; pilot unverified. Concurrent search PR #463 required release/runtime-closure conflict reconciliation before merge.
- Delivered: `telegram_rooms.py` private read-only commands, normalized metadata receipts and current-source delivery; shared private actor helper now accepts an explicit read action (calendar default unchanged). Signed-in account instructions and help advertise the room pilot only when applicable. Runtime closure and release metadata updated (8.61 after concurrent search release reconciliation); no migration, new service or booking action.
- Commands: `/room_slots [YYYY-MM-DD]` defaults to the current Asia/Manila date; `/my_rooms` defaults to today through 30 days ahead, or accepts `START END` up to 31 inclusive days; `/room_status CR-YYYY-NNNN` checks one owner-bound reference. Dates/IDs are strictly parsed; invalid input returns neutral room guidance without source reads. The date selected at intake stays explicit if queued over midnight; current availability/status is rendered at send time.
- Authority: independent `CSS_TELEGRAM_ROOMS_READ_ENABLED=1` and explicit current `rooms.read` consent are required in addition to the private link, current account/connection/generation/bot and canonical HTTPS origin checks. Calendar consent/flag never grants this request-detail access, and disabling calendar lookup does not disable a separately consented room pilot. Group commands/destinations remain denied. There is no separate room-module enable switch in current signed-in source, so none is invented.
- Slot truth: reuse `rooms.day_view` with the signed-in 90-day horizon and current office date. Its existing `day_closed`, holidays, weekend/past-date rules, room blocks and slot states determine free/requested/booked/closed, including conflicting pending and approved records. Same-day requests remain subject to current source rules (current lead is zero). Requested and standby requests never imply a held booking. No request is submitted, approved or reserved by these commands; every result is a current snapshot and future writes must recheck conflicts.
- Request ownership/privacy: `get_by_ref` gains an optional requester qualifier, so another person's record is excluded before full hydration; `list_for_user` gains optional date bounds and a validated SQL limit while preserving all existing caller defaults. The bot always supplies the current linked account ID. Even an administrator gets only their own request status; an unknown and another person's reference return the same neutral denial. Requester reassignment after enqueue is respected on the fresh source read.
- Projection/bounds: slots expose date/hour labels/states plus safe day-wide closure reasons and a signed-in room-board link. Per-slot block reasons, other request IDs/titles and people never appear. Own status exposes only reference, date, hours, actual request/decision status and a signed-in My requests link; titles, purpose, decision notes, attendee counts and contact details stay on the page. Lists read at most 11 records, show at most ten and explicitly direct additional results to the signed-in page or a narrower range. There is no new room-list cursor; reference lookup can address any owned request. UTF-16-aware budgets keep replies within Telegram's limit, including long labels.
- Durability/revocation: receipts/deliveries store validated dates/reference/mode only, never source status text or rendered messages. Ownership and authority are read from a serialized current snapshot immediately before sending; current claim/configuration/authority are rechecked at the provider-call boundary. Disconnect/account/grant revocation or restore suppresses pending sends. Ordinary restart and update deduplication preserve one delivery; definite throttling may rerender current state, while uncertain sends never replay. Source changes after a read snapshot appear on subsequent lookup; in-flight messages cannot be recalled.
- Activation/runbook: leave all two-way defaults off in this PR. A later synthetic private pilot needs the verified private-link/inbound/delivery setup, valid canonical HTTPS origin and `CSS_TELEGRAM_ROOMS_READ_ENABLED=1`, plus the user's room read checkbox consent. Existing links without that consent require explicit disconnect/relink; no grant is added automatically. Verify free/requested/booked/closed, weekday/holiday/90-day-horizon cases, own pending/approved/declined/withdrawn/cancelled/expired/standby statuses, unknown/other-owner reference denial, room/calendar consent independence, source links and disconnect before real staff use. Keep writes and group business reads off. No hosted activation, provider registration or live verification performed.
- Validation (hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, browser executable `/usr/bin/chromium`):
  - `python -m pytest tests/test_telegram_rooms.py tests/test_telegram_calendar.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_transport.py tests/test_telegram_storage.py tests/test_work_channels.py tests/test_deploy_hf.py --tb=short --junitxml=/tmp/telegram-t2-2-focused.xml`: **198 passed**.
  - `python -m pytest tests/test_rooms_core.py tests/test_rooms_approval.py tests/test_rooms_guest.py tests/test_rooms_pages.py tests/test_rooms_series.py tests/test_calendar_rooms.py tests/test_calendar_api_ai.py tests/test_request_origin.py tests/test_backups.py --tb=short --junitxml=/tmp/telegram-t2-2-regressions.xml`: **224 passed**, including backwards-compatible existing room reads/pages/approval/series behavior.
  - After adding signed-in capability instructions coverage: `python -m pytest tests/test_telegram_rooms.py --tb=short --junitxml=/tmp/telegram-t2-2-rooms-final.xml`: **26 passed**. Tests include own-only admin denial, reassignment, all source availability states, no message-body persistence, invalid input, independent consent, revocation/restore, groups denied, restart/deduplication, timezone and final-boundary disconnect.
  - `python -m pytest tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t2-2-release.xml`: **29 passed**. Release metadata 8.60, all JUnit gates (no failures/skips), lock/vendor integrity, AI evaluation contract, pip compatibility, compilation, whitespace and relative Markdown link checks passed. Existing Starlette/httpx deprecation warning only; full repository suite not run. Provider I/O is mocked and all accounts/destinations/data are synthetic.
- Remaining gaps: production activation/deployed SHA/provider behavior remain unverified. No room requests, meeting creation, group business data, approvals or external calendar integration are delivered by T2.2.
- Next ready after review/merge: **T2.3 group-safe schedule/room lookup**, using registered audience rules and explicit source-share consent. Do not enable a requester-only private projection for a group.

### T2.3 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t2-3-group-reads`, based on T2.2 merge `540705d`. [PR #472](https://github.com/jongsky25/css-is/pull/472) opened 2026-10-25, implementation commit `f32b941`; merged 2026-10-25 at `43e6c660cf46242417dbc3ab49bb588ad9d2b262`, release 8.63; pilot unverified. Concurrent ChatGPT readiness release 8.62 was preserved before merge. T2.2 was merged only after preserving both search and room runtime modules, advancing its release to 8.61, and passing affected room/deployment/release checks.
- Delivered: `telegram_group_reads.py`, explicit group commands, additive `telegram_group_share` table/index/triggers, sharing preview/consent/revocation forms on the existing signed-in group screen, and runtime closure. No meeting creation, booking, approvals, arbitrary conversation monitoring or external calendar integration.
- Commands: `/group_calendar [DATE [END]]` defaults to the current Asia/Manila day and allows at most 31 inclusive days; `/group_rooms [DATE]` defaults to that same local day. These commands work only in the exact registered group/topic, with current linked actor, separate `calendar.read` or `rooms.read` consent/flag and the existing group/link/inbound/delivery setup. Private calendar/status commands remain private, and group commands are ignored in private chats. Fresh provider checks verify owner and bot administrators plus a different requester's current membership before rendering.
- Calendar disclosure: the registered owner (currently a linked Office Connect administrator) opens `/account/telegram/groups`, enters the numeric ID from the signed-in calendar entry address, previews the exact clipped shared title/date/time/timezone/venue/status and source link, checks explicit current/future-member consent for an exact destination, and approves that source version. Ordinary bureau entries only; people/unit entries, linked activity overlays and recurring sources are excluded. A requester's private access or bureau visibility alone never creates sharing consent. The audit records destination, generation and source-version digest, without copying source content into the queue or consent table.
- Source/version safety: consent binds the registration generation and digest of the source's parent fields. Any parent entry update revokes consent. Source update/deletion, explicit unsharing and restore cancel queued/claimed/retry work; a committed sending marker becomes uncertain and loses its claim token. Re-registration never inherits old-generation consent. Render reuses `office_calendar.viewable_entry`, current grants and current source/digest; the final claim/config/authority fence suppresses a source change between render and provider call. Cancellation is deliberately conservative for every pending reply to the affected registration. A send already in flight cannot be recalled.
- Safe projections/bounds: calendar emits only the consented fields above and signed-in `/calendar/entries/ID` links. No owner labels, participant names, notes, meeting URLs, leave, birthdays or private room-request data. Calendar lookup fetches at most 51 consent candidates, inspects at most 50 and shows at most ten within a UTF-16 budget; excess results explicitly ask for narrower dates or Office Connect. There is no group paging token. Room lookup uses current `rooms.day_view` weekday/holiday/90-day-horizon/conflict rules but emits only date, slot labels and free/requested/booked/closed, with no closure reasons, references, titles, requesters or decision details. Pending is explicitly not booked; all availability is a snapshot.
- Migration/recovery: normal idempotent initialization installs one additive consent table and invalidation triggers; normal restart preserves consent. Snapshot recovery revokes consent in addition to pausing registrations/connections and existing delivery fences. Restore or re-registration requires new source sharing approvals. Existing signed-in calendar/room writers and business rules are unchanged. Keep additive metadata and audit history during rollback; do not replay uncertain delivery.
- Operator steps: leave all defaults off for this PR. A later synthetic pilot requires the verified canonical HTTPS/base URL, private linking, exact registration/audience consent, appropriate read switch and each requesting user's read grant. Calendar additionally requires the owner to approve exact source versions on the group screen. No new grant or switch is created automatically. Verify exact topics, unshared and people/unit exclusion, safe fields/source links, free/pending/booked/closed, membership loss, edit/revoke/restore fencing and private-command denial before introducing staff. Pause/revoke registration or revoke individual entry sharing to stop disclosure; unsharing remains available with group/read switches off. Received/accepted messages cannot be recalled. All writes/notices/reminders remain off. No credentials, provider registration, real sends or hosted verification performed.
- Validation: hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`; browser tests also use `CSS_TEST_CHROMIUM=/usr/bin/chromium`.
  - `python -m pytest tests/test_telegram_group_reads.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_rooms.py tests/test_telegram_calendar.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_transport.py tests/test_telegram_storage.py tests/test_work_channels.py tests/test_deploy_hf.py tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t2-3-focused.xml`: **253 passed**. Includes mobile JavaScript-disabled preview, unchecked consent, exact sharing and revocation while the pilot is off.
  - `python -m pytest tests/test_calendar_storage.py tests/test_calendar_scope.py tests/test_calendar_api_ai.py tests/test_calendar_rooms.py tests/test_rooms_core.py tests/test_rooms_approval.py tests/test_request_origin.py tests/test_backups.py --tb=short --junitxml=/tmp/telegram-t2-3-regressions.xml`: **224 passed**. An initial invocation used a nonexistent `test_calendar_core.py`, ran no tests and was corrected to the actual storage/scope modules in this successful run.
  - Final additional private-shape, room-grant/flag/account independence, foreign-owner, provider-check race and Manila parsing coverage: `python -m pytest tests/test_telegram_group_reads.py --tb=short --junitxml=/tmp/telegram-t2-3-shared-final.xml`: **34 passed** (supersedes the shared-module subset above).
  - Release metadata 8.62, dependency lock/vendor integrity, AI evaluation contract, pip compatibility, compilation, whitespace and JUnit gates passed. Existing Starlette/httpx deprecation warning only. Full repository suite not run; provider calls mocked and all data/IDs synthetic.
- Known gaps: production activation/deployed SHA/provider behavior remain unverified. Source edits conservatively require fresh approval; recurring and linked-activity sharing are outside this increment. Group audience continues to include all current/future members, who gain no Office Connect authority. This is read only and does not complete the first meeting-to-room workflow.
- Next ready after review/merge: **T3.1 reusable preview/confirmation/receipt contract and calendar service extraction**; keep bot writes disabled and preserve UI behavior.

### T3.1 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t3-1-confirmation`, based on T2.3 merge `43e6c66`. [PR #474](https://github.com/jongsky25/css-is/pull/474) opened 2026-10-25, implementation commit `fc5f32a`; merged 2026-10-25 at `62b216531c580cd3258c84fb4c21fb1c6235bfe4`, release 8.64; pilot unverified. All PR #474 CI checks passed before merge. Before T2.3 merge, reconciled concurrent readiness release 8.62, advanced group lookup to 8.63 and passed affected group/deployment/release tests; all original PR #472 CI checks had passed.
- Delivered: [action contract](TELEGRAM_ACTION_CONTRACT.md), dormant `telegram_actions.py` engine, additive `telegram_preview` table and nullable operation `context_hash` migration, pending-preview invalidation triggers, bounded cleanup, and shared `calendar_actions.py`. Runtime closure includes both new modules. No bot creation/request adapter, command, callback, action preview screen or write-consent issuance exists; the production adapter registry remains empty even when switches are enabled. Existing linking `/confirm` continues to confirm account linking only.
- Preview identity: a new actor/client key creates one operation and one five-minute preview atomically. The preview binds action, normalized fields, exact structured summary, expected revisions, actor/connection generation, bot provenance and exact private or registered group/topic context. Tokens carry 256 random bits (43 URL-safe characters) and are stored only as hashes; payload/summary/expected JSON are each bounded to 16 KiB. An identical pending key never generates a second token; a different input/context is rejected. Terminal same-key replay returns the original receipt after current-access checks. Expired/cancelled keys require a new preview/key.
- Confirmation/receipt: acquire the writer lock, recheck current active account, bot, delegation and underlying read consent/switch, action switch, routing/generations, expiry, input hash and adapter domain revisions. Group membership proof occurs outside that transaction and is followed by local rechecks. A trusted adapter applies a noncommitting/no-network mutation; receipt update and single-use preview consumption share its transaction. Exceptions roll back business records, audit/outbox and receipt together. Replayed consumed tokens and operation-ID recovery return the original outcome after fresh domain access checks. No delivery is queued by this engine in T3.1; outbound/action wiring belongs to later increments.
- Calendar extraction/UI parity: moved the former nested parser to the shared module and reused it for UI create/edit. The UI creation wrapper checks current account/participants and uses `cal_create(commit=False)` inside its writer transaction, so calendar entry/revision, audit and existing email outbox commit together. Source remains `app`; arbitrary import/source/overlay fields are rejected. Existing UI recurrence/detach handling, room precheck/post-save partial outcomes and post-commit Meet relay behavior remain in the routes. No relay runs inside the new shared mutation. Room transaction extraction remains T3.3.
- Revocation/recovery: connection/account changes, required read/write grant revocation and group state/generation changes cancel/scrub pending previews and cancel their pending operations. Restore explicitly invalidates pending previews while preserving committed receipts and applying existing pause/grant revocation fences. Ordinary restart preserves an unexpired preview and its original token hash. Pending content clears on consumption/cancellation; each tick expires at most 20 previews, purges at most 20 non-pending token rows after expiry plus 24 hours, and compacts at most 20 terminal receipt details after 180 days. Operation key/hash/context tombstones remain, preventing key reuse. Pending previews are never deleted before cancelling their operations.
- Validation (hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, browser executable `/usr/bin/chromium`):
  - Final combined command: `python -m pytest tests/test_telegram_actions.py tests/test_calendar_actions.py tests/test_telegram_storage.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_group_reads.py tests/test_telegram_calendar.py tests/test_telegram_rooms.py tests/test_telegram_transport.py tests/test_backups.py tests/test_work_channels.py tests/test_deploy_hf.py tests/test_release_checks.py tests/test_calendar_entry_pages.py tests/test_calendar_entry_room.py tests/test_calendar_recurrence.py tests/test_calendar_linked_edit.py tests/test_calendar_multi_units.py tests/test_calendar_storage.py tests/test_calendar_scope.py tests/test_calendar_outbox.py tests/test_calendar_api_ai.py tests/test_calendar_rooms.py tests/test_meet_relay.py tests/test_request_origin.py --tb=short --junitxml=/tmp/telegram-t3-1-final.xml`: **651 passed**.
  - Dedicated final contract/service run: `python -m pytest tests/test_telegram_actions.py tests/test_calendar_actions.py --tb=short --junitxml=/tmp/telegram-t3-1-contract-final.xml`: **45 passed**. Tests use an explicitly test-installed real calendar adapter; production remains dormant. Covers linked cross-user denial, exact group/topic bindings and fresh provider proof, expiry, changed revisions/participants, grant/config revocation, input tampering/bounds, two clients racing, lost response after commit, rollback including receipt-insert failure, failed receipts, restart/recovery access checks, upgrade/restore and bounded expiry without orphan operations.
  - Initial focused suite passed 340 tests. A subsequent cleanup guard introduced a Python quoting error detected during collection/UI regression; corrected, compiled and reran the final combined suite above. Earlier test-only table-name and legacy-schema simulation mistakes were also corrected before these final passing runs. Final gates do not rely on failed reports.
  - Release metadata 8.64, JUnit, lock/vendor integrity, AI evaluation contract, pip compatibility, Python compilation, whitespace and relative Markdown links passed. Existing Starlette/httpx deprecation warning only. Full repository suite not run; real provider I/O mocked and all data/IDs synthetic.
- Activation/rollback: leave every two-way default off. This is not an activatable business-action pilot: do not manually add write grants or adapters to SQLite/runtime. No live provider registration, credential/environment change, staff action or hosted verification performed. Rollback leaves additive preview/receipt metadata in place; retain expiry/restore fencing and never replay uncertain or restored operations. Calendar UI remains available through its usual signed-in workflow.
- Known limits and T3.2 integration requirements: trusted adapters must not commit or perform I/O, and must enforce their own domain/revision rules and safe exact preview. Full participant details are not automatically group-safe. Existing receipt result foreign keys need an explicit deletion/recovery policy before real bot-created entries become reachable, preserving signed-in delete behavior. No automatic relay retry/recovery is supplied. Snapshot rollback still requires hosted reconciliation evidence before any bot business write activation. This increment supplies the reusable contract, not a functioning bot create workflow.
- Next ready after review/merge: **T3.2 one non-recurring calendar meeting through guided private/registered-group input**, real action consent/adapter, current UI parity and safe preview/receipt delivery. Do not include room submission or enable production writes merely because T3.1 is merged.

### T3.2 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t3-2-meetings`, based on T3.1 merge `62b2165`. [PR #476](https://github.com/jongsky25/css-is/pull/476) opened 2026-10-25, implementation commit `a9e41fb`; merged 2026-10-25 at `59cb776b2a80c440201ae3eec78af939ca6c0cce`, release 8.67 after concurrent-release reconciliation; pilot unverified. T3.1 merged after all CI checks passed; merge is not activation evidence.
- Delivered: [guided meeting workflow/runbook](TELEGRAM_MEETINGS.md), real calendar adapter in `telegram_meetings.py`, signed-in `/account/telegram/meeting` fields page/router/template, bare `/meeting` private or registered-group/topic start, private `/meeting_confirm CODE` and `/meeting_receipt OPERATION_ID`, transactional preview/receipt descriptors and runtime closure. Updated [action contract](TELEGRAM_ACTION_CONTRACT.md). No room submission, natural-language parsing, recurring meetings, group content disclosure, automatic video link or change notices.
- Exact interaction boundary: Telegram starts and confirms the action; deterministic field selection uses a signed-in browser form. Full fields/participants never go into a group. Group-origin requests retain the exact registration/topic generations and verify current bot/owner administrators and requester membership at confirmation. All guides, previews, errors and receipts route to the linked private chat. A group request does not create source-share consent, even for a bureau-audience meeting.
- Consent: fresh browser linking can separately select `calendar.create` only when its pilot is enabled, alongside required `calendar.read`. The original private bot linking preview names both permissions and requires confirmation before either is granted. Existing links require explicit disconnect/relink; migrations and switches never add write grants. The adapter rechecks read/create switches and current grants, account/link/configuration and original context at preparation, confirmation and delivery. Room-request scopes/adapters remain unavailable.
- Fields/UI parity: shared actor-aware calendar service supplies current participants/unit choices, normalizes storage fields and applies current account/participant authorization. The bot supports only one same-day confirmed meeting, exact YYYY-MM-DD/HH:MM with end after start, title/venue at most 120 characters, explicit people/unit/bureau audience and up to twelve active selected participants. The private preview shows exact participant labels/account numbers, owner unit, audience, date/start/end/duration, Asia/Manila timezone, no-room statement and exact deadline. Participant or unit-label changes require a new preview. The browser retains fields and origin after validation errors. Existing signed-in calendar/recurrence/room/Meet behavior remains unchanged.
- Durable action/delivery: origin references contain only account-bound routing metadata and expire after ten minutes. The five-minute preview token is now a domain-separated HMAC over random 256-bit nonce + operation ID using the existing signing key; only nonce/hash are stored, and the code is derived transiently for delivery. Incoming confirmation codes are hashed at authenticated private intake before persistence. Preview creation + its outbox descriptor share one transaction. Calendar entry/revision/audit/email outbox, consumed preview, operation receipt and private receipt descriptor share the confirmation writer transaction. Providers run outside it. Duplicate workers/clicks and a crash before update finalization recover the original outcome without another entry or receipt enqueue. Uncertain sends remain uncertain; an explicit receipt command can request another copy without a business mutation.
- Worker/race fences: claim action updates durably before group provider verification, cap group confirmations at two per processing tick within the twenty-update limit, and retain existing outbound bounds/pacing. Elapsed scheduler/provider time counts against expiry, which is checked again before commit. A newly arriving action update cannot be discarded by the ordinary read/help worker. Current participants/grants/context are rechecked at the private preview send boundary; current receipt source visibility is also required.
- Deletion/recovery: a before-delete trigger cancels pending source receipts (sending becomes uncertain and loses its claim), clears result foreign keys and records `calendar_deleted`. Existing admin hard deletion succeeds; later recovery reports deletion without a stale link or recreating the entry. Raw operation context is retained with receipts so private recovery works after token-row purge, then scrubbed at the existing 180-day receipt compaction. Origin references are removed in batches of twenty after expiry plus 24 hours. Restore deletes origins and applies all prior preview/grant/connection/delivery fences. Normal restart preserves unexpired work. No snapshot-rollback exactly-once guarantee is claimed.
- Validation: hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`; browser runs use `CSS_TEST_CHROMIUM=/usr/bin/chromium`.
  - Combined regression command: `python -m pytest tests/test_telegram_meetings.py tests/test_telegram_meetings_browser.py tests/test_telegram_actions.py tests/test_calendar_actions.py tests/test_telegram_storage.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_group_reads.py tests/test_telegram_calendar.py tests/test_telegram_rooms.py tests/test_telegram_transport.py tests/test_backups.py tests/test_work_channels.py tests/test_deploy_hf.py tests/test_release_checks.py tests/test_calendar_entry_pages.py tests/test_calendar_entry_room.py tests/test_calendar_recurrence.py tests/test_calendar_linked_edit.py tests/test_calendar_multi_units.py tests/test_calendar_storage.py tests/test_calendar_scope.py tests/test_calendar_outbox.py tests/test_calendar_api_ai.py tests/test_calendar_rooms.py tests/test_meet_relay.py tests/test_request_origin.py --tb=short --junitxml=/tmp/telegram-t3-2-final.xml`: **689 passed**.
  - Final explicit deadline, elapsed-provider expiry and previous-schema upgrade coverage: `python -m pytest tests/test_telegram_meetings.py tests/test_telegram_meetings_browser.py tests/test_telegram_actions.py --tb=short --junitxml=/tmp/telegram-t3-2-flow-final.xml`: **76 passed**, superseding these subsets above. Mobile test uses JavaScript disabled: fresh read/create browser consent → original bot link confirmation → /meeting → guided form → private exact preview → private confirmation → one calendar source entry and private receipt. Provider calls mocked; no room record.
  - Final mobile form-repeat check after outcome-message refinement: `python -m pytest tests/test_telegram_meetings_browser.py --tb=short --junitxml=/tmp/telegram-t3-2-browser-final.xml`: **1 passed**; resubmitting the same prepared form after confirmation reports the existing receipt and preserves one entry.
  - Additional real-adapter tests cover private/group topics, foreign sender/browser origin denial, changed participants/units, replay/restart/two workers, receipt enqueue rollback, late-update arrival, disconnect/grant/restore/config/switch denial, field bounds/ambiguity, source deletion after render, hard-delete recovery after token purge, read/create consent dependencies and migration idempotence. A T3.1 test asserting no installed adapter was updated to assert no unconsented action/room adapter under the new explicit T3.2 boundary; initial failure did not affect final passing reports.
  - Release metadata 8.65, all JUnit gates, dependency lock/vendor integrity, AI evaluation contract, pip compatibility, Python compilation, whitespace and relative Markdown links passed. Existing Starlette/httpx deprecation warning only. Full repository suite not run; all accounts, destinations and provider interactions synthetic.
- Activation/rollback: every default remains off; no environment change, real provider registration, live send, staff event or hosted verification performed. A later operator pilot needs verified durable storage/snapshot reconciliation, deployed SHA, canonical HTTPS webhook/bot ownership and egress, independent inbound/delivery/link/calendar read/create switches and fresh user consent. Registered-group starts additionally need the existing group pilot and exact registration. Verify duplicate/denial/revocation/restart/restore behavior before staff use. Disable calendar-create to stop pending commits; keep receipts and restore hooks on rollback. No bulk replay of historical confirmations/uncertain sends.
- Remaining gaps: hosted write activation remains gated on durable recovery evidence. Natural-language fields, room requests, automatic change notifications and the complete meeting → room approval → return-update workflow are not delivered yet. Preparation deliberately uses a signed-in form; no arbitrary group conversation is parsed. Old dormant previews without new nonce/context metadata must be replaced by a fresh request.
- Next ready after review/merge: **T3.3 one conference-room request linked to an existing permitted meeting**, with caller-owned room transaction extraction, current conflict/linking authorization, normal approval, pending-vs-booked truth and duplicate receipt recovery. Do not combine meeting creation and room submission until T3.4.

### T3.3 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t3-3-room-requests`, based on T3.2 merge `59cb776`. [PR #478](https://github.com/jongsky25/css-is/pull/478) opened 2026-10-25, implementation commit `98f9b77`; merged in PR #478 at `2684e78d36f9d736d935463047226d4283ff7ad3`, release 8.69; pilot unverified. No T3.3 implementation started until T3.2 merge was confirmed.
- Merge readiness evidence: PR #476 conflicted with concurrent survey discovery 8.65 and Schedule 8.66. Preserved both and their runtime modules, advanced T3.2 to 8.67, passed 129 affected tests plus 25 Schedule browser checks, then waited for updated GitHub CI. Both complete Python orders, dependency audit, release metadata and Required checks passed (shuffled: 6,866 tests). Immediately before merge, PR was clean/mergeable at head `6ce39ec`; no local merge, active/queued merge-group workflow or queued auto-merge was found. Merge confirmed at `59cb776b2a80c440201ae3eec78af939ca6c0cce` before creating this branch. No hosted verification inferred.
- Delivered: [linked room-request guide/runbook](TELEGRAM_ROOM_REQUESTS.md), `room_actions.py` domain authorization/orchestration, `telegram_room_requests.py` real request adapter, signed-in `/account/telegram/room` router/template, `/room_request` in private/registered group contexts and private `/room_confirm` / `/room_receipt`. Reused action-origin, preview, worker and private delivery plumbing with explicit action discrimination; meeting/room origins and tokens cannot be swapped. Runtime closure includes the new modules.
- Consent/authority: new optional `rooms.request` checkbox requires both `calendar.read` and `rooms.read` choices and the independent request pilot. Original-private-chat linking confirmation names the permissions; no automatic grants or upgrades. Existing links require disconnect/relink. Room submission needs current link/account/configuration, inbound, calendar/room read switches/grants and room-request switch/grant; calendar-create consent is unnecessary. Group starts additionally retain exact registration/topic generations and fresh current membership checks at confirmation. Every guide, preview, receipt and error stays private.
- Source/fields: one existing visible one-day, non-recurring, non-cancelled calendar meeting without a CSS activity overlay. The actor must be creator or listed participant; bureau visibility/admin role alone is denied. Choose the source number and one continuous configured room block; the meeting's date is authoritative. The private preview shows exact meeting identity/date/time/status, requested start/end/slot labels/duration, Asia/Manila, requester and pending-approval/no-hold truth. Missing/all-day meeting times remain labelled, without inventing a meeting clock. No other requesters, titles, references or decision reasons are copied into a group.
- Commit/revision rules: source fingerprint includes parent/source data and participant roles but excludes read-seen metadata. Source edits, lost authority, changed/deactivated/gapped slots, dates, holidays, closures, 90-day horizon, approved/blocked conflicts and another live link are checked before new preview delivery and again in the writer transaction. Pending competitors are allowed by the source rules and hold nothing. A new key is denied while a live requested/approved link exists; the original key/operation recovers its receipt, including after approval. No meeting is created/edited and no approval flag is set.
- Transaction extraction: plain internal `rooms.request(commit=False)` and `rooms.link_entry(commit=False)` require a caller-owned transaction; unsupported guest/meals/standby/series/move/source variants are refused in that mode. Existing callers retain default commits, courtesy notification behavior and supported UI workflows. Lazy slot seeding now preserves caller work instead of committing it. `rooms_notify.on_requested(commit=False)` and `_add(commit=False)` insert normal approver notices without commits/network I/O. Reservation, slots, link, audit, approver notice outbox, action receipt, consumed preview and private receipt descriptor commit atomically. A notice/receipt failure rolls back the bot action rather than silently committing a partial request.
- Lifecycle/retention: origin table gains an action discriminator with old rows defaulting to calendar creation; no new queue/service/database. Calendar-read revocation now immediately scrubs room previews as well as the existing read/request/account/group/restore fences. Room-result deletion detaches receipt foreign keys and cancels/fences stale sends. Calendar/room deletion recovery reports deletion without recreating records or stale links. Current own room status is returned on explicit recovery (requested is not booked; approved is booked). Pending/cancelled action status is reported separately from a submitted reservation's pending approval. Existing bounded nonce/origin/receipt/tombstone cleanup and snapshot reconciliation requirements remain.
- Validation (hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, browser executable `/usr/bin/chromium`):
  - Final combined command: `python -m pytest tests/test_telegram_room_requests.py tests/test_telegram_room_requests_browser.py tests/test_telegram_meetings.py tests/test_telegram_meetings_browser.py tests/test_telegram_actions.py tests/test_calendar_actions.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_storage.py tests/test_telegram_transport.py tests/test_telegram_calendar.py tests/test_telegram_rooms.py tests/test_telegram_group_reads.py tests/test_backups.py tests/test_deploy_hf.py tests/test_work_channels.py tests/test_release_checks.py tests/test_rooms_core.py tests/test_rooms_approval.py tests/test_rooms_notify.py tests/test_rooms_notify_pages.py tests/test_rooms_pages.py tests/test_rooms_guest.py tests/test_rooms_series.py tests/test_rooms_meals.py tests/test_rooms_activity.py tests/test_rooms_bump.py tests/test_calendar_entry_room.py tests/test_calendar_rooms.py tests/test_calendar_entry_pages.py tests/test_request_origin.py --tb=short --junitxml=/tmp/telegram-t3-3-final.xml`: **764 passed**, no failures/skips.
  - Earlier independent runs passed 387 focused Telegram tests and 340 room/calendar regressions; the final combined run supersedes them. Dedicated room/storage run passed 53 before adding final slot/pending-recovery cases. One test initially observed only the paced guide before its receipt and was corrected to advance the drain. The previous-schema fixture also needed to remove the newly introduced trigger before dropping its target table; corrected before the final passing run. Initial quoting/slot-parameter wiring mistakes were corrected during implementation, before final validation.
  - Mobile script-disabled test covers fresh calendar/room/read-request consent → original-private link confirmation → /room_request → signed-in existing-meeting/hour fields → exact private preview → private confirmation → one self-owned pending linked reservation → same-form replay/recovery. Existing guided meeting mobile behavior remains covered. All provider I/O mocked and data/IDs synthetic.
  - Other coverage: all four roles with bureau-view-only denial, creator/participant eligibility, source/slot revision, current grants/config/expiry/restore, group topic/member loss, pending/approved conflicts, new-link rejection, two workers, receipt/notice rollback, lazy-seed rollback, action token separation, current approval recovery after token purge, hard-delete recovery and immediate dependent-read revocation scrubbing. Existing guest, meals, series, activity, bump, approval and notification suites passed.
  - Release metadata 8.68, JUnit, dependency lock/vendor integrity (including preserved Schedule vendor assets), AI evaluation contract, pip compatibility, compilation, whitespace and relative Markdown links passed. Existing Starlette/httpx deprecation warning only. Full repository suite for this new increment not run locally; the full CI evidence above belongs to the prior increment's reconciled merge.
- Activation/rollback: leave every default off. No credentials, environment flags, external webhook/provider registration, live sends, staff records or hosted verification changed. A later synthetic pilot needs verified deployed SHA, durable snapshot recovery and canonical bot/webhook ownership/egress plus fresh separate consent. Disable room-request to stop new commits; delivery/inbound remain independently pausable. Preserve receipts/tombstones and restore fences on rollback, and do not replay uncertain sends or historical confirmations. Existing requests/approvals remain in Office Connect.
- Known limits: no guest/on-behalf-of, meals, standby, series, approval/cancel/withdraw action or automatic change notices. A source deletion is not automatic withdrawal of a surviving request; review it in Office Connect. Group source sharing still needs separate consent. Snapshot rollback cannot guarantee exactly-once outcomes; hosted recovery evidence is still required before activating writes. The first complete combined meeting-to-room/return-notice workflow remains incomplete.
- Next ready after review/merge: **T3.4 combine meeting creation and the separate room child operation**, preserve calendar-success/room-failure outcomes and recover the original meeting rather than create it again. Do not add change-feed delivery before T4.

### T3.4 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t3-4-meeting-room`; [PR #482](https://github.com/jongsky25/css-is/pull/482) opened 2026-10-25, implementation commit `67841c7`, merged at `6c2c7788d28f64c430e6e395606a188a677330ae`, release 8.72, with all required CI passed; no live verification. Branch created only after PR #478 merge was confirmed at `2684e78d36f9d736d935463047226d4283ff7ad3`. T3.3 reconciled Travel release 8.68, advanced to 8.69, passed 124 affected tests and all updated GitHub checks (normal/shuffled complete suites, dependency audit, release metadata, Required checks; run 40174796402). Immediately before merge: clean expected head `43a94e5`, no local merge, active/queued merge-group run or queued auto-merge.
- Scope: optional exact room hours in the guided meeting flow, separately consented room child operation, durable calendar-success/room-failure receipt and fresh room-only retry using the original meeting. No automatic approval, group disclosure or T4 change feed.
- Delivered: [combined flow/runbook](TELEGRAM_MEETING_ROOMS.md), `telegram_meeting_rooms.py` trusted coordinator, optional unchecked room fields on the signed-in meeting form, separate child identity/receipt and parent-bound room-only retry in the existing room form. Existing calendar-only and room-only paths remain available. Both room grants/switches are required in addition to the existing meeting gates; group origins retain exact provenance/membership proof and send every detail privately.
- Preview/commit: bind exact configured room slots/clocks/labels and duration separately from the meeting clock, and explicitly confirm that the saved meeting survives a definite room refusal. Known conflicts/dates are checked before new preview issuance. Current slots/consent/context revalidate before calendar creation; dynamic domain conflicts are rechecked inside the child savepoint. Success saves a requested, self-owned linked reservation with normal approval. A `rooms.RoomError` rolls back child room/link/slot/audit/notice writes and records failed child plus partial parent. Unexpected child/notice/receipt errors, elapsed expiry or lost authority roll back the entire parent transaction. No provider runs under the writer.
- Recovery: duplicate parent confirmation, restart, concurrent workers and same-form replay recover one meeting and one initial child. A failed parent receipt includes source/child IDs and says the requester must choose new hours. After fresh `/room_request`, its signed-in retry URL prefills the original source; server checks parent ownership and exact source ID before a new room-only preview/confirmation. Current source revision/creator-or-participant and live-link checks remain authoritative. Later receipt rendering can show current successful child approval status while retaining the parent's original partial outcome. Deletion never recreates a record. The Administrative Section remains responsible for pending approval.
- Migration/lifecycle: nullable indexed `telegram_operation.parent_operation_id` preserves existing rows as NULL and is installed idempotently. Parent/child references retain operation identity with the existing tombstones; preview content and result/context details follow existing bounded expiry/180-day cleanup. New dependent room-grant trigger scrubs combined calendar previews without cancelling calendar-only ones. Restore preserves terminal outcomes, cancels pending work, revokes/pauses the link and fences sends. Snapshot rollback still needs hosted reconciliation.
- Base/release: after T3.3 merge, concurrent Travel CSV PR #479 merged at `b4b1b92`; pulled its changes intact. This increment is release 8.71, preserving Travel CSV 8.70. No additional Telegram increment is bundled.
- Validation: hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, `CSS_TEST_CHROMIUM=/usr/bin/chromium`.
  - Final command: `python -m pytest tests/test_telegram_meeting_rooms.py tests/test_telegram_meeting_rooms_browser.py tests/test_telegram_room_requests.py tests/test_telegram_room_requests_browser.py tests/test_telegram_meetings.py tests/test_telegram_meetings_browser.py tests/test_telegram_actions.py tests/test_calendar_actions.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_storage.py tests/test_telegram_transport.py tests/test_telegram_calendar.py tests/test_telegram_rooms.py tests/test_telegram_group_reads.py tests/test_backups.py tests/test_deploy_hf.py tests/test_work_channels.py tests/test_release_checks.py tests/test_rooms_core.py tests/test_rooms_approval.py tests/test_rooms_notify.py tests/test_rooms_notify_pages.py tests/test_rooms_pages.py tests/test_rooms_guest.py tests/test_rooms_series.py tests/test_rooms_meals.py tests/test_rooms_activity.py tests/test_rooms_bump.py tests/test_calendar_entry_room.py tests/test_calendar_rooms.py tests/test_calendar_entry_pages.py tests/test_request_origin.py tests/test_travel_grid.py tests/test_travel_grid_browser.py tests/test_travel_grid_export.py tests/test_travel_grid_export_browser.py --tb=short --junitxml=/tmp/telegram-t3-4-final.xml`: **849 passed**, no failures/skips, 85.69 seconds. Full repository CI remains separate.
  - New coverage includes mobile JavaScript-disabled fresh four-scope consent, unchecked room option, field retention after invalid hours, exact separate clocks/durations, private confirmation, late conflict/partial receipt, same-form replay, source-prefilled fresh room-only retry and one calendar entry. Core cases include current pending/approved status, two workers, restart/token purge, group proof/member loss, known conflicts, malformed/on-behalf-of fields, slot changes, room grant/flag revocation before/during writes, source/room ownership loss, deletion, savepoint rollback after insertion, unexpected notice/receipt rollback, additive migration/idempotence and restore preserving terminal parent/child outcomes. Providers and all records/destinations are synthetic.
  - Earlier 105 existing-flow tests and 19 new-flow tests passed. An outbox assertion initially had no selected participants; corrected the fixture to include a notification recipient. The first broad run had 848 passes/one legacy migration-fixture failure: the fixture dropped the preview table without dropping the new dependent trigger. Added that trigger to its historical-schema teardown and reran the entire 849-test command successfully. No production migration failure remains.
  - `python scripts/check_release.py release --base origin/main`, final JUnit gate, dependency lock, vendor integrity, AI evaluation contract, `pip check`, compilation, whitespace and relative Markdown links passed. Release 8.71 and matching cache version. Existing Starlette/httpx deprecation warning only.
- Activation/limits: every switch remains default-off. No credentials, environment flags, webhook/provider registration, live sends, real staff records or hosted verification changed. Production durable recovery, deployed SHA and synthetic end-to-end pilot remain unverified. Pause combined writes with calendar-create or room-request/read gates; preserve operation tombstones and restore fencing on rollback. No automatic approval, group source-share consent, change-feed delivery or snapshot-rollback exactly-once claim.
- Next after review/merge: **T4.1 durable calendar/room change events and permission-checked delivery routing for committed writes from all supported interfaces**, including UI writes and rollback/revocation/replay checks. T4.2 notices, reminders, natural language, recurring/guest/meals/standby/on-behalf-of/approval actions remain outside this PR.

### T4.1 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t4-1-change-events`; [PR #484](https://github.com/jongsky25/css-is/pull/484) opened 2026-10-25, implementation commit `ef98ec4`, merged at `ab544d1a955353c1075639bbaaf2a422cca14e3e`, release 8.73, with all required CI passed; no live verification. Branch created after T3.4 merge confirmation at `6c2c7788d28f64c430e6e395606a188a677330ae`. PR #482 preserved activity survey release 8.71, advanced T3.4 to 8.72, passed 165 affected tests plus two survey-link tests and fresh full CI (run 40184611552). Normal/shuffled suites, dependency audit, release metadata and Required checks all passed; expected head `66361d8` was clean and no local/active/queued merge was found before merge.
- Scope: same-transaction metadata-only events for stored calendar/room business changes, stable source incarnations/revisions, bounded restart-safe permission-checked route preparation, revocation/restore/retention fences. No notification renderer or provider send; T4.2 owns delivery. Existing business permissions and mutations are reused unchanged.
- Delivered: [writer inventory, routing and operator runbook](TELEGRAM_CHANGE_EVENTS.md), `telegram_changes.py`, install/restore integration and bounded scheduler maintenance. Three additive tables contain source incarnation/revision/deletion identity, immutable event metadata with continuation cursors, and unique prepared destination descriptors. Existing records are not backfilled. No business body, participant list, title, name, token or decision reason is copied into events/routes.
- Capture: SQLite triggers share the actual business transaction across calendar UI/import/actions, participant/tag/unit/detail writers, linked activity parent edits, room request/slot/approval/link/move/bump/series/guest/meal state and scheduler expiry. Same-value/read-seen/courtesy timestamp changes are excluded. Calendar sequence is not a full change revision, so an independent monotonic per-incarnation counter tracks title-only and child-row edits too. Row-ID reuse gets a fresh incarnation. Source changes supersede old events and cancel prepared routes atomically; rollback/savepoint rollback undoes both source and capture. Slot/block configuration changes are metadata-only availability events with no invented subscriber policy.
- Routing: independent existing `change_notices` switch plus current inbound/delivery/link/config/read gates; default off. One event, at most 20 active connections and 20 registrations per worker call; durable cursor and route inserts commit together. Private calendar routes require current visible source plus creator/participant interest; private room routes require the current requester. Shared calendar requires exact-version source-share consent and current owner/read/group authority. Anonymous room availability routes bind the original successful room operation's exact group/topic/generations and current requester. No sibling-topic/unregistered/unrelated-room routing or requester-specific group projection. No render or `telegram_delivery` enqueue occurs.
- Final eligibility/lifecycle: `authorize_route` checks epoch, 24-hour expiry, incarnation/revision, current account/link/bot/read authority, source visibility/ownership and exact route/share. `verify_route` makes fresh existing group owner/bot/requester proofs outside the writer, counts elapsed time and rechecks local state; it sends nothing. Source, grant, link/account, registration and sharing changes fence staged work. Directory/environment changes are checked on use and bounded maintenance. Restore rotates epoch and cancels old events/routes alongside prior fences. Restart preserves identities, pagination and deduplication; replay never invokes a business action. Snapshot rollback remains unable to promise exactly-once outcomes.
- Retention: at most 20 expired pending events, 20 route eligibility checks, 20 cancelled route removals after 30 days and 20 unreferenced terminal event removals after 180 days per tick. Minimal source identity tombstones remain. The app now runs local Telegram maintenance even while inbound/delivery are off; disabled flags still prevent input processing, provider reads and sends. This gives default-off capture a bounded retention path.
- Validation (hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, `CSS_TEST_CHROMIUM=/usr/bin/chromium`): final combined command `python -m pytest tests/test_telegram_changes.py tests/test_telegram_meeting_rooms.py tests/test_telegram_meeting_rooms_browser.py tests/test_telegram_room_requests.py tests/test_telegram_room_requests_browser.py tests/test_telegram_meetings.py tests/test_telegram_meetings_browser.py tests/test_telegram_actions.py tests/test_calendar_actions.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_storage.py tests/test_telegram_transport.py tests/test_telegram_calendar.py tests/test_telegram_rooms.py tests/test_telegram_group_reads.py tests/test_backups.py tests/test_deploy_hf.py tests/test_work_channels.py tests/test_rooms_core.py tests/test_rooms_approval.py tests/test_rooms_notify.py tests/test_rooms_notify_pages.py tests/test_rooms_pages.py tests/test_rooms_guest.py tests/test_rooms_series.py tests/test_rooms_meals.py tests/test_rooms_activity.py tests/test_rooms_bump.py tests/test_calendar_entry_room.py tests/test_calendar_rooms.py tests/test_calendar_entry_pages.py tests/test_request_origin.py tests/test_calendar_storage.py tests/test_activity_docs.py tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t4-1-final.xml`: **926 passed**, no failures/skips, 83.12 seconds. JUnit gate passed. Covers real signed-in UI create/room approval capture, rollback and invisible uncommitted events, read noise/no-op/import deduplication, title-only/child changes, ID reuse, privacy, current parties, group consent/topic/provider proofs, elapsed expiry and source changes during proof, revocation/restore epochs, feature-off maintenance, bounded cursor/restart/two-worker routing, rollback of failed route staging, migration/no-backfill/idempotence, cleanup and zero business action replay. Earlier focused run passed 90 storage/action/combined/deployment tests; initial new-flow run had 15 passes and two test API/consent assumptions corrected (`request_move`/`expire_past_requests` and fresh source-sharing approval). The corrected core passed 23 tests, then added feature-off maintenance, elapsed-provider/source-change checks and 30-day destination cleanup. Broad Telegram/calendar/room/security/backup/deployment/activity-doc regression run passed 894 tests; final flow/release run passed 55 before the last retention case. Provider calls, accounts, destinations and data are synthetic. No full repository CI result for this new increment is claimed.
- Release/activation: version 8.73 and matching service-worker cache; release metadata, lock/vendor integrity, AI contract, pip compatibility, compilation, whitespace and relative Markdown links passed. All pilots remain default-off. No deployment, credentials, environment flag change, provider/webhook registration, real send or hosted verification performed. T4.2 must implement a safe renderer and existing durable transport handoff with fresh final checks; a prepared route is not a message or provider acknowledgement.
- Known limits/next: deleted sources suppress pending routes rather than authorize deleted content; configuration-only availability events have no notification subscription. Synthetic calendar layers/activity-only records without stored overlays, external calendar synchronization and unrelated modules are outside this owned calendar/room capture. T4.2 next sends eligible meeting/room decision changes; T4.3 reminders/quiet hours and T4.4 live pilot remain separate. Preserve tombstones, metadata and restore hooks during rollback; pause routing with the independent change/inbound/delivery/read gates without replaying actions or uncertain sends.

### T4.2 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t4-2-change-notices`; [PR #485](https://github.com/jongsky25/css-is/pull/485) opened 2026-10-25, implementation commit `e713d85`, merged at `e78dfcba20dd39c6cd056a7c3f5ecd612f7028ec`, release 8.75, after all fresh required CI; no hosted verification. Branch created only after PR #484 merged at `ab544d1a955353c1075639bbaaf2a422cca14e3e`. All required CI passed (normal/shuffled complete suites, release metadata, dependency audit and Required checks; run 40187257707). Expected head `cdb46c8` was clean, with no local merge, active/queued merge-group run or queued auto-merge found before merge.
- Scope: bounded atomic handoff of current prepared routes to the existing durable sender, safe private/shared projections, current source/consent checks at proof/render/final send, definite provider rejection pause and existing retry/uncertain semantics. No reminders/quiet hours, new business action or production activation.
- Delivered: [change-notice behavior and operator runbook](TELEGRAM_CHANGE_NOTICES.md), `telegram_notices.py`, install/runtime closure, bounded handoff in the existing scheduler and notice dispatch through the existing sender. Reuses independent current read/inbound/delivery/link/change-notice gates; no new delegated action, business write or extra provider client. Every default remains off.
- Handoff/migration: additive nullable `telegram_change_route.delivery_key` and index, indexed `telegram_notice_pause` metadata table, route-cancellation and recognized-command recovery triggers. Existing prepared routes keep NULL; up to 20 current routes hand off per tick. Stable event/destination/topic key, outbox descriptor and permanent handoff marker commit in one writer transaction. Restart, rollback and two workers recover one outbox row; terminal failed/uncertain/accepted outcomes never reset the marker or replay a business mutation. Descriptors contain IDs and bot provenance only.
- Projection/authorization: private calendar updates use current creator/participant visibility and bounded title/date/time/timezone/venue/status/source link; private room updates show only the current requester's reference/date/hours/status and My room requests link. Requested is pending approval without a hold; approved is booked. Shared calendar requires exact current source consent; original exact-topic room group gets anonymous free/requested/booked/closed only, without reference/title/requester/reason/private calendar link. Existing domain permission checks and normal room approval remain authoritative.
- Send fences: event/route/destination/generation/bot/read/ownership checks at handoff, proof, render and final I/O boundary. Group membership proof stays outside the writer and counts elapsed time. Source, consent, account/link, group and restore cancellation now atomically cancels queued/claimed/retry notices or marks sending uncertain and clears its claim. Accepted messages cannot be recalled; a late finalizer cannot overwrite a revoked claim. Current source edits after rendering and restore/source edits during HTTP are covered.
- Provider outcomes/recovery: reuse existing pacing, twenty-candidate/two-group limit, fixed-provider transport, definite 429 delay/five-attempt/24-hour cap and uncertain-without-retry behavior. A matched definite notice rejection pauses that exact bot/destination/topic, including across different eligible group senders. Wrong-topic/ignored/old updates cannot clear it; a fresh authenticated recognized command in that conversation or a new verified binding permits future changes. Recovery clears the pause durably before seven-day update cleanup. Failed/uncertain historical notices stay terminal. Active pause metadata remains useful for suppression; obsolete bindings remove in batches of 20 after 30 days. Existing route/event/outbox retention and restore epochs remain.
- Validation: hash-locked `/tmp/telegram-test-venv`, `CSS_TEST_NOW=2026-10-20T06:00:00`, `CSS_TEST_CHROMIUM=/usr/bin/chromium`.
  - `python -m pytest tests/test_telegram_notices.py tests/test_telegram_changes.py tests/test_telegram_meeting_rooms.py tests/test_telegram_meeting_rooms_browser.py tests/test_telegram_room_requests.py tests/test_telegram_room_requests_browser.py tests/test_telegram_meetings.py tests/test_telegram_meetings_browser.py tests/test_telegram_actions.py tests/test_calendar_actions.py tests/test_telegram_bot.py tests/test_telegram_links.py tests/test_telegram_links_browser.py tests/test_telegram_groups.py tests/test_telegram_groups_browser.py tests/test_telegram_storage.py tests/test_telegram_transport.py tests/test_telegram_calendar.py tests/test_telegram_rooms.py tests/test_telegram_group_reads.py tests/test_backups.py tests/test_deploy_hf.py tests/test_work_channels.py tests/test_rooms_core.py tests/test_rooms_approval.py tests/test_rooms_notify.py tests/test_rooms_notify_pages.py tests/test_rooms_guest.py tests/test_rooms_series.py tests/test_rooms_meals.py tests/test_rooms_activity.py tests/test_rooms_bump.py tests/test_calendar_entry_room.py tests/test_calendar_rooms.py tests/test_calendar_entry_pages.py tests/test_request_origin.py tests/test_calendar_storage.py tests/test_activity_docs.py --tb=short --junitxml=/tmp/telegram-t4-2-regressions.xml`: **927 passed**, no failures/skips, 91.32 seconds.
  - `python -m pytest tests/test_release_checks.py --tb=short --junitxml=/tmp/telegram-t4-2-release.xml`: **29 passed**. Both JUnit gates passed. Release 8.74, lock/vendor integrity, AI contract, pip compatibility, compilation, whitespace and relative Markdown links passed. Existing Starlette/httpx deprecation warning only; full repository CI for this new increment is separate.
  - Coverage: real signed-in UI create/edit → private notice, exact current times/source link; pending/approved/declined/withdrawn own room states; anonymous exact-topic group availability and approved shared-calendar fields; membership/source/share/group changes before and during proof; rejection pause/recovery across group senders and sibling-topic denial; rate-limit cap/uncertainty; duplicate/restart/two-worker handoff; failed outbox-marker transaction rollback; source/grant/link/flag/bot/deletion/ownership/restore fences; post-render and in-flight races; additive migration/idempotence and retention/missing-route binding. No test performs real provider I/O or uses real staff records.
  - Earlier smoke run passed 109 existing flow/storage/deployment checks; the final dedicated notice suite passed 30 (`/tmp/telegram-t4-2-notices-final.xml`), including explicit reuse of a cleaned-up numeric route ID without authorizing its old descriptor. Two test assumptions were corrected before final validation: the safe availability projection says booked (not raw approved), and browser token payload is resolved through `links.current` rather than an assumed id key. Final 927-test run includes those cases and the cross-sender destination-pause fix.
- Activation/limits: all defaults off; no deployed SHA, live configuration/credential change, webhook/provider registration, real send or hosted verification performed. Source deletion suppresses notices rather than disclosing deleted content; configuration-only availability and unrelated synthetic calendar layers gain no new subscriptions. Initial creation receipts and email can coexist with current change notices; preferences/quiet hours/reminders and cross-channel noise controls remain T4.3. Source edits can coalesce to the latest version, and a message already in flight cannot be recalled. Snapshot rollback still cannot guarantee exactly-once outcomes.
- Next after review/merge: **T4.3 configurable reminders, quiet hours and channel preferences**, preserving current source/authority/restart/cancel/reschedule fences and preventing redundant email/Telegram noise. T4.4 is still required for a real complete-workflow pilot. Pause change-notice or delivery/inbound/read gates as needed; preserve metadata and restore hooks on rollback and never bulk replay actions or uncertain sends.

### T4.3.1 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t4-3-1-preferences`, created only after PR #485 merge confirmation at `e78dfcba20dd39c6cd056a7c3f5ecd612f7028ec`. Original head passed CI but concurrent survey PR #483 merged during the final merge check. Preserved survey release 8.74, advanced T4.2 to 8.75, passed 134 affected and 10 survey/readiness tests, then all fresh complete CI (run 40192775995). Expected head `be2cfa1` was clean; no local, active/queued merge-group or queued auto-merge was found immediately before merge.
- Review/merge: [PR #486](https://github.com/jongsky25/css-is/pull/486), implementation `aea749a1d6191d8eaf261a4279c188894ce2c4be`, final head `a3cfab7`; all required CI passed in run 40196199760, including 7,085 tests in each full order. Merged at `3e88262044f0376b395722fbf26de38dc320f08c`; production activation remains unverified.
- Scope split: the plan requires numbered children for independent workflows. T4.3 combines preference/quiet-hour delivery controls with a new durable reminder scheduler. This PR implements T4.3.1 only; T4.3.2 is the next dependency-ready child afterward. T4.4 depends on both children. Parent T4.3 is not complete until both merge.
- Scope: current-user channel controls, shared existing calendar email setting, own-room status email preference, owned-group automatic-update switches and one explicit Asia/Manila quiet window; defer automatic updates without consuming attempts or shortening provider retry delays. No reminder generator, live activation or change to interactive replies/legacy digests/approval alerts.
- Implementation: [notification preferences runbook](TELEGRAM_NOTIFICATION_PREFERENCES.md), `telegram_preferences.py`, `telegram_preference_routes.py` and the native no-script settings template. Current-user saves use existing Origin/session/CSRF protection, an allowlisted bounded form, revision/shared-calendar-email conflict checks and one audit/cancellation transaction. The calendar email choice shares the existing profile field; no duplicate truth or automatic fallback is introduced.
- Migration/delivery: additive account-keyed preference table and nullable `telegram_delivery.not_before`. Quiet deferral is independent of provider `retry_at`; changing the window cannot shorten a 429 delay. Deferred notices retain original expiry and all current source/grant/owner/group checks. Disabling Telegram categories cancels pending routes and fences in-flight claims; re-enabling does not replay cancelled/uncertain work. Group controls use the current registered owner's choices. Existing interactive replies, reminders, security/admin/approver alerts and Apprise digests retain their controls.
- Verification: **1,013 tests passed, no failures/skips**, including mobile JavaScript-disabled save while all pilots are paused, own-account isolation, invalid/CSRF/stale forms, shared email CAS, Manila/UTC midnight boundaries, quiet deferral without attempts/proofs, 429 retry preservation, source/grant/restore fences, opt-out after rendering and during HTTP, audit rollback and immediate interactive replies. Calendar and room email tests recheck preferences immediately before provider I/O. Report: `/tmp/telegram-t4-3-1-regressions.xml`. **29 release tests passed** (`/tmp/telegram-t4-3-1-release.xml`). All records, destinations and providers are synthetic/mocked.
- Release: 8.76 and matching service-worker cache. Release increase/metadata, dependency lock and vendor integrity, AI contract, pip compatibility, compilation, JUnit and whitespace gates passed. No dependency change. Full normal/shuffled suites and dependency audit are delegated to required PR CI.
- Activation/limits: all pilots remain default-off; no deployment, live credential/configuration change, provider/webhook registration, real send or hosted verification performed. Email uses its existing queue/expiry rules; a preference change cannot recall a message already in flight. Snapshot recovery may restore older preferences and requires review before activation. T4.3.1 is merged, not pilot verified.
- Next after merge: **T4.3.2 configurable durable calendar/approved-room reminders**, opt-in by default with occurrence deduplication, reschedule/cancel/restart checks and current preference/quiet-hour/authority fences. Do not mark parent T4.3 complete or begin T4.4 before both children merge.

### T4.3.2 implementation and operator handoff — 2026-10-25

- Owner/branch: Codex, `feat/telegram-t4-3-2-reminders`, created after PR #486 merged at `3e88262044f0376b395722fbf26de38dc320f08c`. Tested head `a3cfab7` passed full normal/shuffled suites, dependency audit, release metadata and Required checks (run 40196199760). Immediately before merge the PR was clean, main unchanged, local merge absent and no active/queued merge-group or auto-merge was found.
- Review: [PR #487](https://github.com/jongsky25/css-is/pull/487), implementation `d99900652f710c74bb1961ded7cad69e5c4579b9`; code complete, awaiting required PR CI/review/merge. This documentation handoff is in the same PR.
- Scope: separate default-off private Telegram reminder opt-ins and lead times for timed calendar occurrences and own approved room bookings; reuse current channel/quiet-hour settings and the existing durable sender. No new email reminder transport, group reminder disclosure, business mutation or live activation.
- Acceptance: own-account/session/CSRF/stale-form checks; Manila/UTC/day boundaries; durable per-occurrence deduplication, restart/two-worker/restore behavior; cancelled/rescheduled/skipped sources; current account/link/grant/source checks before I/O; quiet deferral without consuming attempts or shortening 429 delays. Existing reminders, interactive replies, group change notices and independent digests preserve their controls.
- Implementation/runbook: [private reminder policy and operator guide](TELEGRAM_REMINDERS.md), `telegram_reminders.py`, settings router/template, existing bot tick/sender and source/grant/preference fences. Native current-user form offers Off/15/30/60 minutes/one day per category, with session/Origin/CSRF, bounded allowlist, revision conflicts and atomic audit/cancellation. Calendar visibility plus creator/participant relationship and current own approved room slots remain authoritative. Existing email reminders, group updates and digests preserve their controls.
- Durability/migration: new account reminder preferences and minimal occurrence hash/time tombstones; persisted bounded round-robin account/source cursors; metadata-only identity seeding for older calendar/room sources without fabricated changes. One serialized transaction records an occurrence and its existing-sender handoff. Key is account/category/source incarnation/UTC start, independent of lead, link generation and bot rotation. It survives normal delivery retention; repeated ticks/restart/two workers cannot replay the same recorded occurrence. Rescheduled starts have new keys; cancelled/skipped/lost-authority old schedules suppress. Restore keeps settings/hashes while existing global fences cancel pending sends and pause/revoke links/grants.
- Quiet/provider behavior: reuse current recipient channel/Manila window and read consent. `not_before` defers without attempts; quiet changes preserve provider `retry_at`; quiet windows ending at/past start cancel stale reminders. Final source/configuration/authority checks precede I/O; source/slot/grant/channel/lead changes fence sending claims as uncertain. Existing provider pacing, definite-429 limits, rejection pauses and uncertain-never-retry semantics remain.
- Verification: **1,130 tests passed, no failures/skips** (`/tmp/telegram-t4-3-2-regressions-final.xml`), including **47** dedicated reminder cases (`/tmp/telegram-t4-3-2-core-final.xml`). Coverage includes no-script phone settings with pilots off, own-account/invalid/CSRF/stale/unauthenticated form checks, every lead and UTC/Manila midnight boundaries, recurring/skipped dates, approved room/current requester/day/slot/status, bounded scanning, two workers/restart/retention/restore, atomic handoff/audit rollback, ID reuse, opt-out/no replay and source/grant/lead/channel races before/during HTTP. **29 release tests** passed (`/tmp/telegram-t4-3-2-release.xml`). All records/destinations/providers are synthetic/mocked.
- Release: 8.77 with matching service-worker cache; release metadata/increase, dependency lock/vendor, AI contract, pip compatibility, compilation, JUnit, whitespace and relative Markdown links passed. No dependency change. Required full normal/shuffled suites and dependency audit run in PR CI.
- Activation/limits: both the reminder switch and every account's reminder lead default off. No deployment, credential/configuration change, webhook registration, real send or hosted verification performed. This increment sends private Telegram reminders only; no new email transport/group reminders. It excludes all-day entries, CSS activity overlays and unrelated calendar layers. Calendar and room opt-ins can intentionally produce separate reminders for a linked booking. Best-effort bounded scans may deliver later than the selected lead; nothing catches up after start. Messages in flight cannot be recalled, and older snapshots can lose newer tombstones/settings, so exactly-once recovery is unproven.
- Next after required CI/review/merge: **T4.4 hosted complete-workflow pilot** with synthetic linked staff and an approved group, deployed SHA, actual provider outcomes and rollback evidence. Parent T4.3 remains incomplete until this second child merges; implementation tests do not establish hosted activation.

### T4.4 silent-reply investigation — 2026-10-27, resumed 2026-10-31

- Owner: Codex. The operator initially observed v8.77 (`d68fc89`), registered the previously missing webhook, and subsequently observed real webhook HTTP 200 while private `/start` and `/help` stayed silent. The user authorized autonomous repair and confirmed other MCP merges are paused. Source activation defaults remain off.
- Access: this workspace has source/GitHub access but no desktop control, live application/provider credentials or permitted direct egress to the Hugging Face host. The existing canonical deployment and its separate read-only diagnostic job use their established credentials without exporting them here. Never copy cookies, tokens or codes into source, chat or evidence.
- Missing diagnostic behavior: before 9.51 the scheduler discarded Telegram exceptions without reporting their stage, and Operations exposed neither worker freshness nor provider outcomes. Mocked private-command ticks passed and did not prove real delivery. PR #493 corrected the diagnostic gap; the connection failure below remains unresolved.

### T4.4 diagnostic delivery and hosted evidence — 2026-10-31

- PR/branch: [PR #493](https://github.com/jongsky25/css-is/pull/493), `fix/telegram-live-replies`, release 9.51 merged at `a357a26`, preserving all intervening releases through 9.50. Both complete Python 3.11 suites passed **8,312 tests** with no failures/skips on the PR head and again in canonical deployment run `41176612762`; both passed the **447-case** offline AI gate. All required checks passed. Local targeted regressions passed **618** tests; earlier integration-head evidence is historical.
- Delivered behavior: administrator-only worker freshness/stage, scheduler/key-switch status, configuration-format checks, aggregate retained queue states and the last send's fixed outcome/category/HTTP status. Worker failures expose only fixed stage/category and first-party source location. Per-process status resets at restart. Configuration format does not verify credentials; provider acceptance does not mean read. No exception text, SQL, tracebacks, identities, tokens, codes, provider bodies or message content enter the diagnostic report.
- Automation: canonical deployment logs only aggregate counts from its verified pre-deploy snapshot. The separate main-only `telegram-diagnostics` job runs after deployment with existing application admin credentials and no HF write token. It samples allowlisted metadata through signed-in GET /ops and can be rerun without a restart or deployment. It does not send messages, process business actions or change configuration. Missing access or invalid/oversized responses fail safely.
- Live release: canonical run `41176612762` secured a fresh verified **49.1 MB** snapshot, performed the code-only deployment, reached RUNNING and verified login **v9.51 at a357a26**. Worker scheduling is enabled, state is healthy/finished, inbound/delivery/link switches are enabled and configuration formats are valid. No feature flag, credential, webhook registration or grant was changed by this deployment.
- Authentic post-deployment check: the operator sent a fresh private `/start` and reported silence after one minute. The **07:59–08:00 UTC** read-only observations showed processed updates increasing **7 → 8** and uncertain deliveries **4 → 5**. Last provider result was `uncertain / transport_failure` with **no HTTP status**. This establishes failure before an HTTP response; DNS, TLS, proxy, timeout and credentials have not been distinguished. Old uncertain attempts were not replayed.
- Scheduler hypothesis: an unpublished local test reproduced reply starvation behind blocked email, and a separate prototype avoided it. Live evidence instead shows a healthy worker and an outbound attempt, so that prototype is excluded from this repair. Its optional broad local run exhausted temporary storage and is not full-suite evidence; generated synthetic fixtures were moved to workspace storage.

### T4.4 outbound connection diagnosis — 2026-10-31

- Owner/branch/status: Codex, `fix/telegram-provider-network`, release **9.52 candidate** on deployed main `a357a26`; in review in [PR #567](https://github.com/jongsky25/css-is/pull/567). No additional permission request is pending.
- Scope: explicit administrator-only Operations connection check using read-only Telegram `getMe` with Requests (the sending client) and HTTPX (already used by the app). Both retain TLS verification and hosting proxy settings. Fixed destination, no redirects, bounded timeouts/body, one concurrent probe and a one-minute cache. No sends, replay, private command, business record, grant or feature-switch change. The existing read-only deployment job requests the probe once, then samples its safe result; diagnosis no longer requires private test messages.
- Privacy: only allowlisted client/state/status/error categories leave the server. Wrapped exception classes are inspected without formatting their text. Bot identity and provider bodies are validated then discarded. Telegram URL log filtering covers HTTPX, HTTPcore's lower-level connection/protocol/proxy loggers and urllib3. The existing sender gains a fixed connection-error category while retaining its outcome/retry semantics.
- Validation: **98 focused** network/transport/worker/deployment/release tests passed without failures/skips. Coverage includes admin gating, explicit opt-in, no business writes or sends, TLS/proxy preservation, concurrency/cache, wrapped certificate classification, response bounds, log privacy and allowlist validation. The broader Telegram/domain/Operations/backup/origin/deployment run passed **644** tests, and mail/notification client regressions passed **69**, with no failures/skips (713 broader cases including the focused checks). Release increase/metadata, lock inputs, dependency compatibility, vendor integrity, AI contract, compilation and whitespace checks passed. Fresh required CI is pending; hosted probe results remain unverified.
- Next: finish checks, merge/deploy through the canonical backup-gated workflow, inspect both clients' read-only results, implement the specific connection repair and verify a genuinely fresh reply. Preserve paused/revoked/uncertain work. T4.4 stays incomplete until the separate hosted group/calendar/room/reminder/revocation/rollback observations are complete; the prepared runbook in PR #488 is not proof of live behavior.

### Per-increment handoff template

- ID / title:
- Status / owner / last updated:
- Branch / PR / merge SHA:
- Delivered behavior and files:
- Tests run and actual results:
- Open gaps or blocker / unblock action:
- Deployment version / switches / live evidence:
- Next ready increment and exact next action:

## Decision log

- 2026-10-25: User requested a durable GitHub Markdown plan, phased for Sol delivery, with mandatory updates when development starts or finishes.
- 2026-10-25: First release targets internal calendar plus existing conference-room requests and return notifications.
- 2026-10-25: Guided commands precede natural-language extraction; one bounded increment per implementation PR.
- 2026-10-25: Every future implementation PR must maintain this plan; production activation and verification are tracked separately.

- 2026-10-25: T0 selected as first ready increment; documented the implementation contract against f9e868e. No runtime behavior or production activation changed.

- 2026-10-25: User authorized T0 merge and next increment. T0 merged as PR #465; T1.1 started separately with inert storage and restore fencing.

- 2026-10-25: User authorized T1.1 merge and next increment. PR #466 merged at bef0001; T1.2 implemented separately. Neutral help uses fresh private commands to recover from permanent rejection; business actions remain out of scope.

- 2026-10-25: User authorized T1.2 merge and next increment. PR #467 merged at 5490f45; T1.3 adds separate browser and private-chat approvals with hash-only durable code handling. No activation performed.

- 2026-10-25: T1.3 merged as PR #468 at bb9bc86. T1.4 starts with the registering linked administrator as consenting owner (delegated ownership is a later workflow), exact observed destinations and neutral status only. No business group projection is enabled before T2.3.

- 2026-10-25: T1.4 implements group registration and neutral status only; the T0 group-disable gate applies to business reads, which still require T2.3 explicit source-share consent. Fresh bot provenance is required for group authority; legacy private connections require disconnect/relink before group use.

- 2026-10-25: User authorized T1.4 merge and next increment. PR #469 merged at 0f10b24; T2.1 delivers private calendar lookup with current visibility and metadata-only paging/delivery. No activation performed.

- 2026-10-25: User authorized T2.1 merge and next increment. PR #470 merged at e139412; T2.2 implements separately consented private room availability and own status only. No activation performed.

T2.2 merge reconciliation: preserved concurrent search release 8.60 and its runtime module; room lookup advances to 8.61.

- 2026-10-25: User authorized T2.2 merge and next increment. PR #471 merged at 540705d after reconciling concurrent search release 8.60; room lookup is release 8.61. T2.3 implements exact-version, per-registration calendar disclosure and anonymous room-slot states separately, with all defaults off.

- T2.3 merge reconciliation: preserve the concurrent ChatGPT readiness release 8.62; group lookup advances to release 8.63.

- 2026-10-25: User authorized T2.3 merge and next increment. PR #472 merged at 43e6c66 after preserving concurrent readiness release 8.62; group lookup is release 8.63. T3.1 adds a dormant confirmation/receipt engine and shared UI calendar service only. Real bot action/grant wiring is deferred to T3.2.

- 2026-10-25: User authorized T3.1 merge and next increment. PR #474 merged at 62b2165. T3.2 uses a signed-in deterministic form launched from private/registered Telegram context and private bot confirmation; raw tokens remain transient via nonce/HMAC derivation, and group source sharing remains a separate consent. All activation defaults remain off.

- T3.2 merge reconciliation: preserve survey discovery release 8.65 and Schedule release 8.66 (including calendar_schedule runtime closure); guided meeting release advances to 8.67. No next-increment implementation started before merge.

- T3.2 reconciliation checks: 129 meeting/contract/calendar Schedule/deployment/release tests passed (`/tmp/telegram-t3-2-merge.xml`); release 8.67, lock/vendor/AI contract/whitespace gates passed. Await updated PR CI before merging and starting T3.3.

- 2026-10-25: User requested merge only when ready with no ongoing merge, then the next increment after confirmation. PR #476 was reconciled with current main, waited for all updated CI, and merged at 59cb776 after merge-activity checks. T3.3 then started separately: one self-owned linked pending room request and current private recovery; no combined creation or production activation.

- T3.3 merge reconciliation: preserve Travel claims release 8.68 and its runtime module; linked room requests advance to 8.69. Prior head CI passed, but current-main conflicts required updated CI before merge. Those checks subsequently passed and merge was confirmed at `2684e78`; T3.4 started afterward.

- 2026-10-25: User requested merge with no ongoing merge, then the next increment. PR #478 was reconciled, waited for updated full CI, checked for merge activity and merged at `2684e78`. T3.4 then completed separately in PR #482, with 849 passing regressions and Markdown evidence in the same PR. Await new PR CI/review/merge; do not start T4.1 or activate pilots from code completion alone.

- T3.4 merge reconciliation: preserve activity survey-person links release 8.71; guided meeting/room flow advances to 8.72. Previous head passed all CI but current main conflicted in release metadata. Reconciled checks and fresh full CI subsequently passed; merge confirmed at `6c2c778` before T4.1 began.

- 2026-10-25: User requested merge if ready, then the next increment. Reconciled PR #482, passed updated CI and merge-activity checks, merged at `6c2c778`, then completed T4.1 separately in PR #484 with 926 passing regressions and the Markdown inventory/runbook in the same PR. Await that PR’s CI/review/merge; T4.2 and production activation have not started.

- 2026-10-25: User requested merge if ready with nothing ongoing, then the next increment. PR #484 passed all required CI, was clean at `cdb46c8` with no local/active/queued merge found, and merged at `ab544d1`. T4.2 then completed separately in PR #485 with 927 regression tests and 29 release tests passed, plus the Markdown runbook/progress update in the same PR. Await new PR CI/review/merge; T4.3 and live activation have not started.

- T4.2 merge reconciliation: all checks passed at `ad65c7f`, but activity-specific survey PR #483 merged during the final mergeability check. Preserved its 8.74 release and advanced change notices to 8.75. New readiness checks are required before merge; T4.3 has not started.

- 2026-10-25: Split T4.3 under the existing independent-workflow rule before implementation: T4.3.1 channel choices/quiet hours, then T4.3.2 durable reminders. Both are prerequisites for T4.4; delivering preferences alone does not complete T4.3.

- 2026-10-25: Confirmed PR #485 merged at `e78dfcb` after fresh CI and no ongoing merge. Completed the separate T4.3.1 preference/quiet-hour child in [PR #486](https://github.com/jongsky25/css-is/pull/486) with 1,013 passing regressions and 29 release checks; Markdown runbook and progress evidence are included in the same PR. Await its CI/review/merge before T4.3.2; no reminder scheduler or hosted activation is claimed.

- 2026-10-25: Confirmed PR #486 merged at `3e88262` after full normal/shuffled CI, required checks and no ongoing/queued merge. Completed T4.3.2 separately in [PR #487](https://github.com/jongsky25/css-is/pull/487) with 1,130 passing regressions, 29 release tests and the Markdown runbook/progress handoff. Await new PR CI/review/merge before T4.4; no hosted activation is claimed.

### Hugging Face-only private reply repair — October 31, 2026

- The user requires every component to remain on Hugging Face. PR #568 was closed unmerged; no Render resource or hosting configuration was created.
- Live v9.52 accepts authentic Telegram requests, but Requests reports `read_timeout` and HTTPX `connect_timeout` without an HTTP response. Read-only samples at 10:14–10:15 UTC showed a healthy worker, enabled inbound/delivery/link switches, nine processed updates, six uncertain deliveries and three cancellations. This does not establish a permanent platform restriction.
- The 9.53 candidate uses Telegram's documented webhook-response `sendMessage` method for private linking/help/status/calendar/room lookup commands. Intake, current authorization, rendering and an uncertain one-time handoff share a writer transaction. Duplicate updates and the worker cannot resend it. No extra host, outbound proxy, token copy, migration, business grant or activation-switch change is required.
- Telegram provides no success result/message ID for this method. Operations reports handoffs separately; scheduled messages, group commands and guided actions still need the outgoing connection. Full T4.4 remains incomplete. See [transport runbook](TELEGRAM_WEBHOOK_REPLIES.md).
- Validation: 18 focused webhook cases passed, covering a real two-channel linking flow, private reads, revocation, switch/config changes, rollback, duplicate updates, destination isolation and concurrent worker/retry exclusion. Existing asynchronous-worker behavior remains separately tested. Broader regressions, full CI and actual hosted user receipt are pending.

### Pending link confirmation repair — October 31, 2026

- Owner: Codex; branch `fix/telegram-link-confirmation`, release 9.54 candidate on main `7212bd7`. User requires all components remain on Hugging Face.
- PR #569 deployed 9.53 in canonical run `41197950816` after a verified 49.1 MB snapshot; live commit `7212bd7`, Space commit `36e5c586ef4e1703f9536c44ebe0a82a6dbc2aed`. Both PR and postmerge full normal/shuffled checks passed; PR suites each passed 8,356 cases and the 447-case offline AI gate. The user confirmed actual `/start` receipt, then reported that pasting its code left Office Connect unlinked.
- Root cause: the browser claim still queued its second private confirmation on the timed-out outgoing path. The 9.53 linking tests derived the final confirmation from a synthetic database row, so they missed this delivery gap. Do not treat the 9.53 receipt as completed account linking or the full pilot.
- Change: in webhook mode, a browser claim stays pending without queuing an outgoing push. The user sends `/status` privately to retrieve the current account/permissions and exact `/confirm` command through a new webhook response. Current sender, browser session, bot, expiry, consent and feature checks remain authoritative. Existing uncertain sends are never retried. Direct mode keeps its original queued path. The account page explains awaiting confirmation and the exact remaining steps.
- Verification: the actual phone browser form and both webhook messages complete a link with scripts disabled and outgoing Telegram sends forbidden. This uses only message-visible codes; security and broader regressions/full CI remain in progress. Hosted end-to-end linking and all scheduled/group/guided-action delivery remain unverified.

### Broader integration review — 2026-10-31

- Owner: Codex; documentation branch `docs/telegram-broader-review`, based on clean main-equivalent `e0dde7452ccfa4dc383fffa2c1b0f207285bdc15`. GitHub branch/PR/workflow reads and local source review performed; no production setting, provider call or message changed.
- GitHub reconciliation: PR #567 merged, PR #568 closed unmerged, PR #569 merged at `7212bd7a11338d31b3d79729cc4e5e55815fd154`, and PR #570 merged at `aaef9d3da0ac5289ca79b1e458c249a404292ddf`. PR #570's metadata, audit, normal/shuffled and aggregate checks all report success. Main is protected and matches this checkout's starting commit.
- Latest canonical [deployment run 41227419174](https://github.com/jongsky25/css-is/actions/runs/41227419174) reports success for verification, deploy and read-only Telegram diagnostics at `e0dde74` (release 9.55). This review did not obtain diagnostic payloads or independently verify current provider connectivity, feature switches, user receipt or live linking. Successful job conclusions are not full-pilot evidence.
- The source confirms webhook responses cover only private start/help/status/confirm/calendar/room-read commands. Group membership checks, group commands, guided write confirmations, change notices and reminders retain asynchronous outgoing transport. The previously observed Requests/HTTPX timeouts therefore remain an unresolved pilot blocker until fresh hosted evidence establishes recovery. An incoming webhook cannot provide an independently scheduled push.
- T0–T4.3.2 deliver the implemented first-release scope: identity/groups, permission-checked reads, meeting/room writes, change capture/delivery and preference-controlled reminders. T4.4 remains incomplete. T5 language extraction/edits, T6 shared-work/task features and T7 module expansion remain planned behind T4.4; Google/Outlook synchronization and automatic video links remain separately scoped.
- [PR #488](https://github.com/jongsky25/css-is/pull/488) provides the updated [evidence ledger](TELEGRAM_HOSTED_PILOT.md). The release of documentation alone leaves T4.4 open.
- Next action: confirm the 9.54 hosted linking sequence using message-visible codes (`/start` → signed-in consent form → `/status` → `/confirm` → active account page). Then inspect fresh read-only hosted outbound diagnostics and repair/verify the Hugging Face outgoing path before the full approved-group/calendar/room approval/change/reminder/revocation/rollback pilot. Do not replay uncertain attempts. No new production activation or release is authorized by this review.
- Validation: documentation diff and relative-link checks only; no application tests rerun or full-suite claim made. Existing GitHub check outcomes above were read, not rerun.

### Owner acceptance and expansion request — 2026-10-31

- Owner confirms the account is linked and calendar retrieval works through Telegram. This is user-reported hosted acceptance of those two flows, not independent verification of room commands, writes, group delivery or scheduled pushes. Supersedes the earlier linking-unverified handoff for this owner.
- Owner requests progressively more Telegram capabilities. Recommended next bounded increment: make the existing private guided meeting creation flow usable end to end on Hugging Face, including user-visible preview retrieval, confirmation and receipt without reliance on a failing outgoing push; then linked room requests. Reuse current permissions, separate write consent and durable operation receipts. This is a proposed increment, not implementation or activation evidence.
- Existing private read commands also include `/room_slots`, `/my_rooms` and `/room_status REFERENCE`, requiring room-read activation and the account's explicit room-read grant. `/help` reflects enabled host features; it does not establish that every listed flow works or is consented for the current user.
- A preference question is pending for the first expansion: meetings/rooms (recommended), tasks/work status, or documents/status. T4.4 remains incomplete. If the owner selects a later module, explicitly rescope the plan and its prerequisites before implementation rather than silently marking T4.4 complete. No production change is implied by the expansion request.

### T6.1a private task/work lookup — 2026-11-01

- User explicitly selected tasks/work status as the next expansion. Rescope T6.1 into T6.1a private interactive reads and a later T6.1b assignment/status push notifications. T6.1a may proceed before the full T4.4 pilot because it reuses verified private webhook replies and requires no outgoing provider call. T4.4 and push/group verification remain incomplete; T6.2/T6.3 writes remain gated and out of scope.
- Owner: Codex; branch `feat/telegram-private-work-lookup`; [draft PR #572](https://github.com/jongsky25/css-is/pull/572), in review. Separate default-off `CSS_TELEGRAM_WORK_READ_ENABLED` and explicit `work.read` linking consent. Existing calendar grants are unchanged.
- Scope: bounded `/my_tasks [BEFORE_ID]` for owned tasks, `/task_status WORK_ID TASK_ID` for owned task metadata, `/my_work [BEFORE_ID]` for currently permitted cases and `/work_status WORK_ID` for current case metadata/task-state counts. No submission text, discussion, document contents, names, notifications, acknowledgements or writes. Source-document visibility uses the same RegistryScope policy as existing work reads. Disabled Documents/Collaborative work deny Telegram reads.
- Webhook/direct transport both supported; current authorization rechecked at intake, processing and rendering/send; queues store command IDs only. No group commands. Fresh relinking is required for work consent. Tests and PR evidence follow below. No deployment or activation authorized.

#### T6.1a implementation evidence — 2026-11-01

- Implemented [private work adapter](../telegram_work.py), webhook/direct command integration, current delegated `work.read` grant, consent/help/account instructions, default-off work switch and deployment runtime closure. No schema/dependency changes. Release candidate 9.56 metadata is synchronized. [Operator/user runbook](TELEGRAM_WORK_LOOKUP.md).
- Fresh hashed Python 3.11 setup and doctor passed. Focused tests: **26 passed** including 25 task/work cases and one actual 390×844 JavaScript-disabled browser consent/link/lookup/disconnect flow, with outbound Telegram forbidden. Broader Telegram/link/browser/calendar/room/work/API/deployment/release regression run: **419 passed**. Current targeted shuffled run (seed 311), including worker/deployment diagnostics and the phone flow: **46 passed**. Reports `/tmp/telegram-work-final.xml`, `/tmp/telegram-work-regressions.xml`, `/tmp/telegram-work-shuffled.xml` all passed no-failure/no-skip JUnit gates. Counts overlap and must not be summed as distinct tests.
- Tests cover source-document hiding, own-task isolation, denied/unknown parity, invalid input before source reads, authorization before paging limits, duplicate webhook handoff, all four commands over webhook, stale queued source changes, revocation/disconnect/deactivation/restore/module and feature pause, current status and source-content exclusion. Providers and all business fixtures are synthetic.
- Release metadata/increase, lock inputs, installed dependency compatibility, vendor integrity, AI evaluation contract, compilation, Markdown local links and whitespace checks passed. Full normal/shuffled repository suites and container dependency audit have not been run locally; those remain PR CI/release gates. No real hosted task lookup, preview publication, feature activation, merge or deployment occurred.
- Next: review PR and exact-head CI, then explicitly authorized release/activation and owner acceptance of all four commands with fresh work consent. T6.1b notifications, T6.2 acknowledgement and T6.3 submission remain unimplemented. T4.4 retains its independent outgoing/group/full-workflow gaps.

- PR opened: [#572](https://github.com/jongsky25/css-is/pull/572), draft, implementation commit `b31a6f2`; exact-head CI is pending. Branch is pushed; no merge/deployment.

### Owner-authorized private task batch — 2026-11-01

- The owner explicitly requested adding more before deployment/live testing, then approved overdue/upcoming/review filters, acknowledgement, review submission and clearer work progress. This overrides the earlier one-increment-per-PR sequence for this bounded private-task batch. Work stays in draft PR #572 on `feat/telegram-private-work-lookup`, release candidate 9.56; no release/activation is authorized.
- Scope adjustment: T6.2/T6.3 depend on T6.1a private lookup and separately consented task grants. They do not require outgoing push transport. T4.4 remains incomplete, T6.1b assignment/status notifications are not implemented, and no full-pilot completion is inferred.
- Implemented task filters before paging limits using Asia/Manila dates; `/work_status` reports completed/total tasks and task-state counts. Separate default-off acknowledgement/submission switches and consent checkboxes. `/task_ack` issues an expiring preview; `/task_submit` opens the signed-in bounded output form; `/task_preview` retrieves exact normalized content; `/task_confirm` applies the canonical domain action; `/task_receipt` recovers the durable outcome. Private webhook mode only for task writes.
- Reused `telegram_actions` preview/confirmation engine with explicit caller-owned private transactions. Task mutation, audit, consumed preview, receipt and uncertain webhook response commit together. A savepoint rolls back late action failures before neutral errors. Existing calendar/room transaction behavior remains the default. No submission content is stored in Telegram intake/delivery descriptors. Existing preview schema is reused; the grant-revocation trigger is refreshed to scrub pending task previews when work-read access is revoked. No new dependency or service.
- Runbook: [private work/task commands and activation](TELEGRAM_WORK_LOOKUP.md#draft-batch-filters-acknowledgement-and-review-submission). Verification and exact commit follow after final regressions.

#### Private task batch verification — 2026-11-01

- Final broader task/work/action/link/storage/webhook/meeting/room/deployment/release run: **292 passed**, zero failures/skips (`/tmp/telegram-batch-regressions-final.xml`). Shuffled action/read/mobile run with seed 311: **88 passed**, zero failures/skips (`/tmp/telegram-batch-shuffled-final.xml`). Final permission/link/submission-browser run: **43 passed**, zero failures/skips (`/tmp/telegram-task-consent-final.xml`). These groups overlap.
- Actual 390×844 browser with JavaScript disabled linked using three explicit work/action scopes, acknowledged a task, entered synthetic evidence in the real submission form, retrieved its preview only through webhook output, confirmed submission and recovered the same result on repeat. Outgoing Telegram sends were forbidden. Tested invalid CSRF, own-task bounds, hidden documents, changed revisions/owner, paused modules/switches, grant/account/disconnect revocation, expiry, blockers, Unicode budgets, revocation scrubbing, two concurrent confirmations, SQLite receipt failure rollback and a late domain-error rollback. Filters cover paging and the UTC/Manila date boundary.
- Early runs found the old adapter-inventory assertion and uncommitted fixture updates in new filter cases. Both were corrected; final green reports above replace the failing reports. No implementation test assertion was weakened to bypass permissions or source policy.
- Synchronized 9.56 candidate metadata, dependency locks/vendor integrity, installed dependency compatibility, AI contract, compilation, relative Markdown links and whitespace passed. Full repository normal/shuffled suites and container dependency audit remain exact-head PR CI gates. No real provider sends, external deployment, preview publication, live activation or live task acceptance occurred.
- Next action: continue review/additions on draft PR #572 as requested. Deployment/activation/live acceptance are explicitly deferred until the owner asks to release. Keep separate flags and consent for read, acknowledgement and submission; T6.1b push notifications and the complete T4.4 group/calendar/room pilot remain open.

### Private document lookup and personal summary — 2026-11-01

- Owner explicitly approved adding private document lookup and `/my_summary` to the existing draft before deployment/live testing. Same branch `feat/telegram-private-work-lookup`, PR #572, candidate 9.56. This is a bounded T7 document-read child (`T7.1a`); no document writes, notifications or full T4.4 completion is inferred.
- `/documents [BEFORE_ID]`, `/find_documents WORDS` (literal number/subject only), `/document_status DOCUMENT_ID`; independent default-off `documents_read` switch and explicit `documents.read` consent. Existing grants are unchanged. Private webhook-only reads use the existing serialized intake/uncertain-handoff path. Search terms and rendered source metadata are never retained in Telegram queue payloads or URLs. Current RegistryScope visibility applies before limits; metadata is rechecked for current account/grant/configuration at reply handoff. No bodies, file URLs, people, instructions, review comments or history are projected.
- `/my_summary` adds authorized-set counts for owned overdue/upcoming/review tasks and accessible work with review tasks, using Manila dates and existing work-read consent. Hidden source documents still suppress linked work and tasks. It creates no scheduled notification and requires no new grant.
- Source metadata covers workflow, verification, routing instruction state, lead/reviewer assignment indicators, current-version approval and signed-in links. Default document lists/search exclude archives and merged aliases; detail resolves a permitted alias to the canonical record and denies invalid/cyclic aliases. Documents lookup remains available independently of Collaborative work.
- Runbook: [document lookup and summary](TELEGRAM_DOCUMENT_LOOKUP.md). Final test/CI evidence follows below. Deployment/activation/live acceptance remain explicitly deferred.

#### Document lookup/summary verification — 2026-11-01

- **277 passed**, no failures/skips in broader documents/work/browser/tasks/action/link/storage/webhook/API/deployment/release regressions (`/tmp/telegram-documents-regressions.xml`). **55 passed**, no failures/skips in shuffled document/work/mobile cases, seed 311 (`/tmp/telegram-documents-shuffled.xml`). Counts overlap.
- Includes two actual 390×844 JavaScript-disabled browser flows for separately consented document lookup and work summary. Outbound Telegram is forbidden. Cases cover fresh workflow/routing metadata, restricted/other-owner records, canonical aliases/cycles, permission-before-limit paging, literal metadata-only search, transient search text, invalid inputs, separate read grants, module independence, revocation at final reply, duplicate updates, paused/direct/group contexts, summary hidden-source counts and empty states. All records and providers are synthetic.
- Candidate metadata/increase, lock inputs, installed compatibility, vendor integrity, AI contract, compilation, Markdown local links and diff checks passed. No schema/dependency change. Full normal/shuffled repository suites and container audit remain exact-head PR CI gates; no live verification is claimed.
- Saved in the same draft PR #572. Next: review or continue additions as directed. Production deployment/activation/live testing remain deferred; automatic reminders/outgoing transport and T4.4 full pilot are still separate open work.

### T7.2a private supplies lookup started — 2026-11-01

- The owner instructed continuation to the next ready increment after readiness. All exact-head checks at `8ec39b428a0ac3164864714d737d803b7ea106df` passed: functional, release metadata, dependency audit, full normal/shuffled Python 3.11 and Required checks. CI run [41259502581](https://github.com/jongsky25/css-is/actions/runs/41259502581). This is code readiness, not live verification. Draft PR #572 remains unmerged.
- Next independent read child: T7.2a own supply requests and approval/collection status. Owner: Codex, same draft branch/candidate 9.56; in progress. User continues to defer deployment, activation and live acceptance.
- Exact scope: `/my_supplies [all|active|needs_action|completed] [PAGE]` and `/supply_status REQUEST_ID`, owner-only even for custodians/approvers/admins. Five entries per page, bounded numeric input. Return reference, approval state, source requester-stage label/neutral guidance, needed date and signed-in source link. No purpose, item descriptions, quantities, approver identities, decision notes, stock data, writes, receipt acknowledgment or notifications. Separate unchecked `supplies.read` consent and default-off `CSS_TELEGRAM_SUPPLIES_READ_ENABLED`; Supplies must be enabled, Documents/work may be paused.
- Reuse existing `supplies_dashboard.queue` owner predicates and `request_stage` for actual fulfillment/acknowledgment semantics. Private webhook replies only, current authority before reads and at reply handoff, uncertain one-time handoff, no retained rendered data or query text. Source stage is informational and must not mark approved quantities as received before actual handover/acknowledgment.
- Tests and final evidence follow. No new dependency/schema/service or broader inventory/approval grant.

- T7.2a user/operator controls and exact filter/status semantics: [supplies lookup runbook](TELEGRAM_SUPPLIES_LOOKUP.md).

#### T7.2a verification — 2026-11-01

- **257 passed** in broader supplies/Telegram/document/task/link/storage/webhook/requester-stage/request/receipt/deployment/release regressions (`/tmp/telegram-supplies-regressions.xml`), **41 passed** in shuffled supply/document/mobile cases, seed 311 (`/tmp/telegram-supplies-shuffled.xml`), and **18 passed** in the final focused supplies run (`/tmp/telegram-supplies-final.xml`). All JUnit reports pass with zero failures/skips; groups overlap.
- Actual source-service lifecycle covered submitted → approved/reserved/ready for pickup → issued/pending receipt → acknowledged/received. Tests compare source filters, business/stock/audit snapshots before/after lookup, owner isolation even with admin/custodian/auditor/approver roles, separate grants, paused modules/switches, invalid input, pagination, final-reply revocation, duplicates, groups/direct mode and independent reading while Documents/work are paused. An early fixture deliberately changing account role hit the correct delegation-revocation fence; it was replaced with a genuinely fresh admin link before the final green runs. No production revocation behavior was weakened.
- Three actual 390×844 no-script browser cases verify work, document and supply read consent/lookup/disconnect with outgoing Telegram forbidden. Separate checkbox, host switch, help/account guidance and deployment import closure are included. Metadata/increase, locks/vendor, installed compatibility, AI contract, compilation, local Markdown links and diff checks pass.
- Source from the previously approved draft head `8ec39b4` has passed full normal/shuffled CI and dependency/aggregate gates. The new T7.2a head requires its own fresh CI; do not transfer prior-head success. All work remains on the same draft PR #572, candidate 9.56; no merge/deploy/activation/real sends. Live testing stays deferred.
- Next: inspect exact-head CI/review for this bounded child. Further module/write expansion requires its own recorded scope; scheduled notifications and full T4.4 hosted workflow remain open and are not resumed by these private-read additions.

### T7.3a–T7.5a personal status batch started — 2026-11-01

- Owner explicitly approved private travel filing lookup, then meal and work-arrangement request status, before live release/testing. Same draft PR #572/branch/candidate 9.56. Bounded read children T7.3a travel, T7.4a meals and T7.5a arrangements are in progress, independently of outgoing delivery and full T4.4 pilot.
- Exact scope: `/my_travel [BEFORE_ID]`, `/travel_status ID`; `/my_meals [BEFORE_ID]`, `/meal_status ID`, `/my_room_meals [BEFORE_ID]`, `/room_meal_status ID`; `/my_arrangements [BEFORE_ID]`, `/arrangement_status ID`. Owner predicates precede limits and detail lookups, even for admins/reviewers/approvers. Up to five rows, seek pagination with current authority.
- Separate unchecked `travel.read`, `meals.read`, `arrangements.read` consent and default-off matching host switches. Private webhook-only, no persistent rendered source data, source links, final-send authority fences. Travel also honors `travel.enabled` and excludes purged filings; no source module switch exists for ordinary meal/arrangement screens, so none is invented. Documents/work may remain paused.
- Travel: activity/reference/kind/dates/deadline, source filing/review states and count of source completeness issues (not notes or readiness changes). No financial amounts, travel answers, DPO numbers, file URLs or reviewer identities. Meals: standalone and room-linked parent/status/date and each selected meal delivery/order state, without quantities, dietary/special requests, places, contacts or notes. Arrangements: filing period/requested type/source filing state, without reasons, approver remarks or weekday schedules; not a claim about the effective schedule in force.
- All operations read only. No filing, review request/decision, meal ordering, arrangement change, approval, submission, receipt marking, notifications or live activation. Final tests and evidence follow.

#### T7.3a–T7.5a verification — 2026-11-01

- **426 passed**, no failures/skips, in broader personal/work-browser/supplies/documents/tasks/bot/link/storage/webhook/travel-core/meals/arrangement/deployment/release regressions (`/tmp/telegram-personal-regressions.xml`). **76 passed**, no failures/skips, in shuffled personal/work-browser/supplies/document cases, seed 311 (`/tmp/telegram-personal-shuffled.xml`). Counts overlap.
- Six actual 390×844 no-script browser consent/read/disconnect cases cover work, documents, supplies, travel, meals and arrangements, all with outgoing Telegram forbidden. Personal fixtures use source travel/standalone-meal/arrangement creation services; source room-meal selection/status rules are exercised. Tests cover updated review/delivery/filing states, exact source completeness count, no sensitive contents, no business mutations on read, owner-before-pagination/detail (including admin), separate scope/flag/disconnect/account fences, module independence, purged/paused travel, final-reply revocation, invalid arguments, duplicate updates and denied group/direct mode.
- Candidate 9.56 metadata/increase, locks/vendor/installed compatibility, AI contract, compilation, relative Markdown links and diff checks pass. Runtime deployment closure includes the new personal adapter. No schema/dependency change. Full normal/shuffled repository suites and container audit remain exact-head PR CI gates; no unrun check is claimed as passing.
- [User/operator runbook](TELEGRAM_PERSONAL_LOOKUP.md) records all eight commands, consent/switches, source-state distinctions, retained-data limits and pause behavior. Same draft PR #572; no production/preview changes, merge, activation, real Telegram sends or live user acceptance.
- Next: review exact-head CI or continue independently scoped additions when directed. Live release/testing, outgoing transport repair, automatic notifications and the complete T4.4 hosted workflow remain deferred/open.

### Private meeting/room webhook transport repair started — 2026-11-01

- Owner explicitly approved making guided meeting creation and optional/separate room requests work end to end through private webhook replies before live release/testing. Same draft PR #572, candidate 9.56, branch `feat/telegram-private-work-lookup`. Existing action/read scopes and switches remain authoritative; no automatic grant or activation.
- Add private `/meeting_preview OPERATION_ID` and `/room_preview OPERATION_ID`. `/meeting`/`/room_request` return account-bound signed-in preparation links through the incoming webhook. The existing forms preserve their fields/CSRF rules and now show the exact preview-retrieval command after saving. Confirmations and receipt commands use the same private webhook transaction, with current authority/revisions/expiry and canonical business services. Optional combined calendar+room outcomes retain separate child receipts and pending-approval semantics. Room-only retry must reuse the original saved meeting.
- Source preview/receipt rendering supports explicit caller-owned transactions; its ordinary direct/group behavior remains the default. Private webhook action forms issue no queued pushes. Old pending private action pushes become ineligible while webhook mode is active; uncertain deliveries are never retried. Group-origin confirmations and group/private pushes retain the old worker/membership-verification path, even when the configured private reply transport is webhook. No external provider verification occurs under the private writer lock.
- Business mutation, audit, consumed preview, operation receipt, update deduplication and uncertain webhook handoff commit atomically. A local savepoint rolls back late domain/expiry errors before returning a neutral reply; SQLite failure returns 503 after full rollback so the same authentic update may retry safely. Unknown/wrong-account/action/group-context pulls cannot disclose a preview or cause a mutation.
- New true webhook browser acceptance extracts all codes from actual bot responses and operation commands from the actual posted forms. Existing worker browser cases are explicitly direct mode; they no longer implicitly claim webhook coverage by deriving codes from synthetic database rows. Final test/runbook evidence follows. All hosted verification, group/automatic delivery and T4.4 full-pilot claims remain separate and unverified.

#### Private guided webhook verification — 2026-11-01

- **322 passed**, no failures/skips, in broader meeting/room/combined/action/browser/bot/webhook/group/storage/task/deployment/release regressions (`/tmp/telegram-guided-webhook-regressions.xml`). **19 passed**, no failures/skips, in shuffled private-webhook and legacy-worker browser/flow cases, seed 311 (`/tmp/telegram-guided-webhook-shuffled.xml`). Counts overlap.
- Two actual 390×844 JavaScript-disabled browser cases complete real message-visible linking → private guide → signed-in meeting form → operation preview pull → exact private confirmation → receipt, for calendar-only followed by separate room request and optional combined calendar+room creation. Both outgoing sends and membership calls are forbidden. No confirmation code is obtained from a database fixture. Three legacy browser cases explicitly retain direct mode.
- Unit flows verify one meeting under duplicate/concurrent confirmations, current/expired/revoked/foreign/wrong-action denial, no auto-booking, group confirmation worker/membership preservation, private old-push suppression, atomic 503 handoff-insert rollback, late domain rollback, partial room failure and parent-linked room-only retry/current recovery without a second meeting. Existing core tests also cover permission/revision/source-conflict rules.
- [Private guided workflow runbook](TELEGRAM_PRIVATE_MEETING_WEBHOOK.md) documents commands, atomicity/uncertain handoff, pending approval, retry, direct/group boundaries and rollback. Related meeting/room/transport docs now link the draft behavior. Metadata/locks/vendor/compatibility/AI contract, compilation, local links and whitespace pass; no schema/dependency change. Fresh exact-head full normal/shuffled suites and container audit remain PR CI gates.
- Same draft PR #572, branch `feat/telegram-private-work-lookup`, candidate 9.56. No merge, preview publication, deployment, provider registration, host switch/grant change, real Telegram send or live acceptance. T4.4 full hosted group/calendar/room/reminder/revocation/rollback pilot remains incomplete; outgoing scheduled/group behavior remains unverified.
- Next: inspect exact-head CI/review or continue a separately scoped addition when directed. Live activation and user testing remain explicitly deferred.

### Current-main reconciliation — candidate 9.58, 2026-11-01

- Current main `5a6338d` contains separately merged audit PRs #573/#574 and source release 9.57. Merged those changes into this review branch, preserving all source behavior and audit evidence. No audit investigation or live database action was resumed.
- Telegram transport implementation is saved at `f9ab222`; all draft Telegram release notes move from unpublished 9.56 to **9.58**, preserving main's released 9.56/9.57 histories. Current operator runbooks reflect 9.58; earlier candidate entries above are historical.
- Final pre-merge phone cases: two passed without skips/failures (`/tmp/telegram-guided-webhook-browser-final.xml`), including no-script private meeting/separate room/combined flows with outgoing sends/membership calls forbidden and safe nullable legacy operation routing. New merged-head validation follows; full exact-head CI remains required. No production merge/deploy/activation authorized.

#### Reconciled 9.58 validation — 2026-11-01

- Implementation/merge source head `4ad1955` (main `5a6338d` preserved): **766 tests passed**, no failures/skips, across all `tests/test_telegram*.py` plus upstream audit-chain/audit-incident, deployment and release tests (`/tmp/telegram-958-merged-regressions.xml`). **45 shuffled tests passed**, no failures/skips, across private-webhook/legacy-worker browser flows and upstream audit regressions, seed 311 (`/tmp/telegram-958-merged-shuffled.xml`). Counts overlap.
- This replaces pre-reconciliation targeted evidence for current source compatibility. Both JUnit gates pass, as do metadata/increase against actual main 9.57, lock inputs, vendor integrity, installed compatibility, AI contract, compilation, local relative Markdown links and full PR whitespace checks. Source runtime changes are tested after main's shared audit writer changes, not assumed compatible from prior-head CI.
- No application changes follow those passing merged-source runs; final edits only record the evidence and current handoff. Fresh exact-head repository-wide normal/shuffled suites and container audit remain required PR CI gates. CI metadata/dependency checks had passed at `4ad1955` while its full suites were still running; final-head check results must be inspected separately.
- Current review candidate: **9.58**, draft PR #572, `feat/telegram-private-work-lookup`. No production or preview publication, Telegram activation, provider/credential/grant change, real message or hosted acceptance. Private end-to-end behavior is verified only using synthetic no-script browser/webhook flows. Group/scheduled/outgoing delivery and full T4.4 live pilot remain open.

### Personalized menu and guided next steps started — 2026-11-01

- Owner approved a private personalized menu showing only enabled/consented commands, grouped Calendar/Tasks and work/Documents/Requests, with examples and missing-permission guidance; also a staged live-testing checklist. Same draft PR #572/candidate 9.58/branch. No deployment, activation or real messaging authorized.
- `/menu` aliases the existing private `/help` projection and inherits its authentication, dedupe, destination/generation and transport fences. Menu readiness is recomputed from current account/link/bot, host switches, separate read/action grants, source module switches, prerequisites and private reply transport. It never queries source records or changes consent. `/status` explains unavailable features without publishing their commands. Pending two-channel linking status remains authoritative and unchanged.
- Add record-bound detail/back commands to results, and only currently consented/available task next actions. Record ownership, source workflow/open-case/blocker checks and confirmation remain mandatory. Meeting/room guides/previews keep their explicit form/confirmation steps and URL positions; receipts name their own recovery command and menu. No bulk replay or new outbound provider call. Final tests and checklist evidence follow.

### Menu candidate reconciled with monitoring main — 2026-11-01

- Source main `c81b235` independently merged operational-monitoring PR #575, release 9.58. Preserved those changes on the Telegram review branch; no monitor run, incident test, live configuration, message or deployment was initiated by this task. Telegram menu implementation is saved at `97953e6`.
- The unpublished Telegram batch is now candidate **9.59**, preserving main's actual 9.56/9.57/9.58 release histories. Current Telegram runbooks/checklist reflect 9.59. Earlier candidate entries remain historical.
- Pre-merge menu checks: 310 broader cases, 84 shuffled cases, 10 final menu cases passed, zero failures/skips. Six actual no-script phone flows exercise current private menu/status after read consent and before disconnect. Fresh merged-candidate validation follows; no old-head CI result is transferred.

- Menu worker compatibility: merged-source broad testing found one stale help-heading assertion. Updated it to the intentional neutral private-menu heading and strengthened it to require linking guidance and forbid business commands for an unlinked user. The final menu/worker run passed **23 tests**, no failures/skips (`/tmp/telegram-menu-worker-final.xml`). Full merged-source rerun is in progress; no failing report is treated as a passed gate.

### Menu/acceptance plan final verification — candidate 9.59, 2026-11-01

- Merged main `c81b235` is preserved; source/test head `cee7614` passed **813 tests**, zero failures/errors/skips, across all Telegram tests plus operational-monitor, audit-chain/incident, deployment and release tests (`/tmp/telegram-959-merged-regressions-final.xml`). **69 shuffled cases passed**, zero failures/errors/skips, covering menu/phone/guided workflows and upstream operational monitoring, seed 311 (`/tmp/telegram-959-merged-shuffled.xml`). Final focused menu/worker run: **23 passed** (`/tmp/telegram-menu-worker-final.xml`). Counts overlap.
- Broad rerun replaces the report containing the obsolete help-heading assertion; that assertion was updated for the intentional copy change and strengthened to prohibit business commands for unlinked help. No permission/workflow assertion was removed. Source configuration/consent/transport/precondition and message-size tests pass, including all-grant/no-grant menus, current revocation, paused module/prerequisite, pending linking and task-specific blocker/write hints. Six actual no-script phone read/menu/status/disconnect flows pass with outbound Telegram forbidden.
- User/operator docs: [personalized menu](TELEGRAM_MENU.md). The [later private live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md) covers actual version/SHA/CI/backup prerequisites, low-privilege scope discovery, records/paging, task and guided meeting/room confirmations/recovery, all module statuses, privacy/revocation and pause/evidence. Every live case is explicitly Pending; no action is scheduled or authorized now.
- Candidate 9.59 metadata/increase against main 9.58, runtime closure, lock/vendor/installed compatibility, AI contract, compilation, local relative links and full PR whitespace checks pass. No app source changes follow the final merged-candidate runs; final commit only records these outcomes. Fresh exact-head repository-wide normal/shuffled/dependency/aggregate CI still must be inspected before any release/readiness claim.
- Same draft PR #572, `feat/telegram-private-work-lookup`. No new scope, schema, provider/service, BotFather registration, activation, Telegram message, monitor test, live data action, preview publication or deployment was performed by the menu task. Next: review fresh CI and the concrete draft/checklist, or continue separately scoped additions when requested. T4.4 group/scheduled/outgoing/live acceptance remains open.


### Daily brief and staged reminder choices — candidate 9.60, 2026-11-01

Owner approved an on-demand daily work brief and reminder preferences, with
scheduled delivery, activation and live testing deferred. `/brief` combines
current permitted personal calendar entries, existing work/task summary and
own-only request statuses. Every source retains its independent read grant,
module, pilot and ownership/visibility policy. Bounded sections provide full
lookup/detail commands; no records are mutated or business text queued.

The signed-in notification page saves own section choices and a future reminder
preference/time. The reminder preference defaults off and has no scheduler,
worker/enqueue hook or automatic activation. Existing reminders and quiet hours
remain separate. See [daily brief behavior](TELEGRAM_DAILY_BRIEF.md) and the
expanded [pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md).

Verification is being completed on `feat/telegram-private-work-lookup`; no
production or preview publish, real message, host activation or live test is
authorized by this implementation request. Exact-head full CI is still required.


Daily-brief verification: **775** all-Telegram/deployment/release regressions and
**37** shuffled brief/menu/phone-form cases passed with zero failures/errors/skips
(groups overlap). Both JUnit gates, 9.60 metadata/increase, locks/vendor, installed
compatibility, AI contract, compile, documentation links and whitespace pass.
No source edits followed these runs. Full exact-head normal/shuffled/container
dependency/aggregate CI remains a release gate; live cases remain Pending.


### Unified private search — candidate 9.61, 2026-11-01

Owner approved `/find WORDS` across permitted task/work titles, document
numbers/subjects and meeting titles. Existing independent read consent, source
module/host controls, ownership and canonical visibility apply before limits.
Meetings use the calendar blend scope, entries layer/meeting kind, and the
explicit next-31-day Manila window with source recurrence/visibility rules.
Grouped two-result sections show source status where available, due dates and
detail commands; work has no invented overall status. No notes, outputs, file
contents, people or meeting URLs are searched/projected.

Search is private webhook only, read only, literal Unicode-casefold metadata
matching. Query text stays ephemeral in intake and is never queued/cached;
existing deduplication, rate limits and uncertain-response behavior apply.
The menu shows the command only when a supported source is ready. Six real
no-script phone consent/read flows now check search scope isolation and denial
after disconnect. See [search behavior](TELEGRAM_PRIVATE_SEARCH.md) and the
expanded [pending live checklist](TELEGRAM_LIVE_ACCEPTANCE_CHECKLIST.md).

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


Deployment, host activation, real messages and live acceptance remain deferred.
Fresh exact-head full CI remains a release gate; no monitoring/operations work
or production data access is part of this request.


### Private meeting management implemented — 2026-11-01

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


### Private room withdrawal and date moves — 2026-11-01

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


### Private guided task proposals — 2026-11-01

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


### Private internal task deadlines — 2026-11-01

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


### Private submitted-task review — 2026-11-01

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


### Private initial task assignment — 2026-11-01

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


### Private officer task reassignment — 2026-11-01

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


### Private accepted-task reopening — 2026-11-01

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


### Private officer task cancellation — 2026-11-01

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


### Private current task review queue — 2026-11-01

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


### Private blocker and prerequisite lookup — 2026-11-01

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


### Private blocker recording and clearing — 2026-11-01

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

### Private discussion browsing — November 3, 2026

In progress, Codex, draft PR #572, `feat/telegram-private-work-lookup`, candidate
9.86. Owner approved bounded top-level work/task discussion browsing. Reuse
`work.discussion.read` and work read consent/pilots; current native source scope
precedes body SQL. Current revisions only, three comments plus lookahead, seek
pages, existing thread/message/reply navigation. No state changes or new grants.
Verification pending. Deployment, previews, activation, main merge and live tests
remain deferred. Chromium setup blocker is being investigated separately.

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

### Inbox/follow discussion navigation — November 3, 2026

In progress, Codex, draft PR #572, `feat/telegram-private-work-lookup`, candidate
9.87. Owner approved current-thread commands on inbox lists/details and scope-bound
browse commands on followed discussions. Current independent reading consent/pilot
controls shortcuts; destination commands recheck native source/context/consent.
Metadata views still read no body and change no notice/read/follow state.
Verification pending. Deployment, previews, activation, main merge and live tests
remain deferred. Prior head `df55759` passed full CI; avatar installation passed
but native visibility browser crashed during evaluation after 131 passing tests.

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

### Inbox acknowledgement shortcuts — November 3, 2026

In progress, Codex, draft PR #572, `feat/telegram-private-work-lookup`, candidate
9.88. Owner approved a notice ID/revision prefilled form shortcut from unread
`/update_status` details with current independent acknowledgement grant/pilot.
No implicit origin, preview or read marking; original `/update_read`, signed-in
strict form, exact private preview and confirmation remain authoritative.
Verification pending; deployment, previews, activation, main merge and live testing
remain deferred. Prior head `3dc7600` full CI passed; avatar acceptance failed.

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

### Own-message edit shortcuts — November 3, 2026

In progress, Codex, draft PR #572, review branch `feat/telegram-private-work-lookup`,
candidate 9.89. Owner approved author-only edit form shortcuts in reading views.
Independent matching edit grant/pilot gates ownership SQL. URLs prefill source
IDs/current revision only; replacement stays empty. Existing private origin,
exact preview, current ownership/source/revision and confirmation remain decisive.
Verification pending. Deployment, previews, activation, real messages, main merge
and personal/live testing remain deferred.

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

### Guided own supplies drafts — November 3, 2026

In progress, Codex, PR #572, `feat/telegram-private-work-lookup`, candidate 9.90.
Owner approved own draft creation only. New default-off `supplies.draft` consent/
pilot requires supplies read; private original-context signed-in catalog form,
up to five lines and 1000-character purpose, exact five-minute private preview
and confirmation. Reuse native requester/catalog/requestable and caller-owned
draft service. No submission, control number, approval, reservation/issue or
approver notification. Current requester/catalog changes invalidate previews.
Verification pending; deployment, previews, activation, real messages, main merge
and personal/live testing remain deferred.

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

### Own supplies submission — November 3, 2026

In progress, Codex, PR #572, `feat/telegram-private-work-lookup`, candidate 9.91.
Owner requested the next feature after draft creation; selected independent own
draft/returned submission. New default-off `supplies.submit` plus supplies read,
exact current request revision, complete purpose/date/items/quantities/requester/
approver-routing private preview and explicit confirmation. Native control number,
submitted version, approval mail queue and receipt commit atomically. No approval,
stock hold or direct provider send. Draft consent does not grant submission.
CI repair: shorten fully enabled menu descriptions, retaining every command,
after previous head exceeded 4096 UTF-16 units. Actual main 625c60f/9.62 merged
into review branch with released history retained. Verification pending.
Deployment, publication, activation, real messages and main merge stay deferred.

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
