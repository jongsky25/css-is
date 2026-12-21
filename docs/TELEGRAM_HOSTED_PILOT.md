# T4.4 hosted Telegram acceptance

**Incomplete as of December 21, 2026.** The owner reported successful
private linking and calendar retrieval. Group routing, room decisions,
scheduled delivery, revocation and rollback still need separate evidence.
The [delivery plan](TELEGRAM_TWO_WAY_PLAN.md) tracks dependencies.

## Scope before testing

The owner cancelled the isolated pilot on November 4. Follow the
[production testing decision](TELEGRAM_PRODUCTION_TEST_PLAN.md) for the
existing bot and host. The earlier [isolated setup](TELEGRAM_PILOT_OPERATOR.md)
is historical. Leave the webhook and its secrets in place. Do not revive
the isolated target, start a polling consumer or change feature switches
to complete this checklist.

1. For a private read check, the owner uses the existing private chat.
   Check `/status`, then `/menu` and `/calendar` if linked. Compare the
   response with the owner's signed-in calendar. For missing consent use
   the [linking instructions](TELEGRAM_PRODUCTION_TEST_PLAN.md#execution).
   Keep confirmation codes in the original private chat.
2. Before any further case, record the approved operation, actors, account
   consent, destination and time window privately. Stop if any is missing.
   Use only owner-created test records through normal controls. A private
   read does not grant write, group, email or scheduled delivery consent.
3. Confirm the source SHA and version in the signed-in Operations build
   panel. Record the [release checks](RELEASE_GATES.md), verified backup
   and deployment result for the selected build. Check worker health and
   whether each required feature is enabled. Record flag names only.
   A release or private webhook reply cannot demonstrate outbound delivery.
4. For group cases, obtain specific approval for the exact group and topic
   and its audience. Check active membership, registration, source sharing
   and the group owner's Office Connect and Telegram permissions. Confirm
   the room approver satisfies `rooms.is_room_admin`. Use role aliases in
   evidence. Stop if anyone else could receive a test notice.

## Acceptance cases

These are criteria for a separately selected test. Leave unapproved cases
pending. Use mocked services for faults, destructive actions, forced timing,
restart, deactivation and cross-account denial tests. Never provoke these
conditions in production. Mark simulated observations separately from live
acceptance. If a case cannot be observed safely, retain the gap.

| Case | Observation to record | Evidence still needed |
| --- | --- | --- |
| P1 | Requester opens the phone guide from `/meeting` in the approved topic. | Correct requester and destination, distinct meeting and room times, no write before confirmation. |
| P2 | Requester checks the private preview and confirms once in private. | One calendar entry and one linked pending request with separate receipts. No private details in the group. |
| P3 | Requester retrieves the meeting receipt. | Original result with no duplicate request. Check duplicate confirmations in isolation. |
| P4 | Eligible approver decides the test room request in Office Connect. | Correct source state and private requester status. Only permitted availability reaches the approved topic. |
| P5 | An approved test meeting changes after sharing. | Prior sharing expires. Only newly authorized fields appear on a fresh group calendar read. |
| P6 | A request is declined or a room becomes unavailable. | Preserve any successful calendar entry. A fresh room-only request cannot recreate it. |
| P7 | Participant reviews notification channels, quiet hours and reminder consent. | Chosen channels respected, quiet reminders deferred and expired occurrences suppressed. |
| P8 | An opted-in meeting and approved room booking reach their real reminder times. | One handoff per eligible occurrence. Record provider acceptance and recipient confirmation separately. |
| P9 | An approved test reminder is rescheduled or consent is withdrawn. | Superseded work stays cancelled, including after fresh consent. |
| P10 | Group or topic authorization ends. | No stale routing or sibling-topic disclosure. Check rejection and recovery with mocks. |
| P11 | An account loses access. | No further lookup, preview, confirmation, receipt disclosure or queued notice. Use synthetic accounts in isolated tests only. |
| P12 | An authorized operator ends the selected test. | Test delivery stops, receipts remain and ordinary calendar and room work continues. |

See [meeting and room behavior](TELEGRAM_MEETING_ROOMS.md),
[change notices](TELEGRAM_CHANGE_NOTICES.md),
[quiet hours](TELEGRAM_NOTIFICATION_PREFERENCES.md) and
[reminders](TELEGRAM_REMINDERS.md) for expected behavior.

## Stop and recover

Stop on unexpected recipients, uncertain sends, duplicate operations,
missing consent or a mismatch between the build and the evidence.
Record the last confirmed operation. An authorized operator can pause
the affected delivery or write path within the agreed scope. Avoid
changing unrelated users' channels. Never retry uncertain sends blindly.

Revoke only the approved test sharing or link through signed-in controls.
Withdraw test records only with the appropriate authority. Preserve receipts,
cancellations and audit history. Check that stale work remains suppressed
and normal use continues. Code rollback requires a separate approved release
through the usual backup and verification gates. It cannot undo business
writes. Never restore the live database to clean up a test.

## Evidence ledger

Record one row for each observation in the restricted operator record.
Use UTC for observations and Manila time for meeting and reminder targets.
Keep tokens, chat IDs, names, message content and personal records out of Git.

| Case | Build and time | Role and scope | Observed result | Evidence and follow-up |
| --- | --- | --- | --- | --- |
| Private linking and calendar retrieval | Earlier owner report | Owner, private reads | Reported working | [Historical record](TELEGRAM_TWO_WAY_PLAN.md). Reconfirm for the selected build. |
| P1–P12 | Pending | No additional scope selected here | Incomplete | Record each outcome and any unresolved risk separately. |

Keep T4.4 open until the required hosted observations, including stopped
delivery and rollback, are documented and reviewed. A passing local suite
or an approved document cannot close the verification gap.
