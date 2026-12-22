# AI Studio after V11

## V11 · 22 December 2026

- Persistent role-specific AI drafts with dependencies, priority, reservations through the existing budget system, founder review, cancellation, stale-write protection and recovery. Proposal transitions reuse Atlas. Worker and patch diagnostics, ticket assignment, log counters, alert controls, XP exclusions and role rebinding.
- Blind Lab rooms, weekly voting, event schedules, collectible awards, non-stacking XP boosts, poll and playtest counters, inbox filters, data requests, activity review, weekly reconciliation up to 12 missed weeks and bridge version reporting.
- Tested 136 Python tests including simulated restore, expiry, cancellation, access checks, HTTP bridge, 2–5 seat rooms and payouts. No new secrets. Keep one replica and the mounted database. See [V11 phone guide](V11.md).
- Open checks include production access grants, large guild throughput, deployment recovery, paid provider diagnostics, event announcement delivery and Studio testing. Multi-file game PR automation, automatic Supabase erasure and automatic Roblox release remain outside the draft workflow.

## Delivered in V10 · 22 December 2026

- Yuki now has /raid and updates the daily board with a weekly community boss. Every verified shift or daily clear adds one hit, five on a boss floor. At 100 hits, all contributors receive 250 GG through the existing ledger and inbox, including late joiners. The event rotates Monday UTC. Workshop and guest runs do not count.
- Ten weekly hits earn Lift Defender. A verified clear on three consecutive UTC dates earns On a Roll. Both integrate with the existing safe cosmetic role sync. Daily score comparisons require mutual friends with visible profiles.
- New runs use engine 10 with repair, turbo and shield pickups plus warning rows from floor three. Older stored runs keep their original simulation. Avoid starting on a stale web client after Railway updates.
- Tested 124 bot tests locally, including payouts, streaks, visibility, replay, role setup and command registration. Website and bot engine files match. After both deployments, refresh the site, preview and apply /setup_server, run /onboard, then check /raid and /arcade. Keep /setup_v9 for existing staff bindings. No new secrets or manual migrations. Live grants and sustained load still need verification.

## Delivered in V9 · 22 December 2026

- Seven worker profiles with chat controls, extra prefixes, Discord activity and heartbeat reporting. Six OpenAI workers enforce per-bot request limits below the existing Railway ceiling. The website also edits the shared routing, XP, ticket and moderation settings.
- Per-bot chat delegation to existing staff roles. Bot edits are validated and audited with before and after values. Concurrent changes block stale writes. Founders can undo eligible edits and requeue pending reward syncs.
- Published idea and worker status feeds, private bug screenshots, opt-in DM summaries, personal inbox events and founder playtest decisions. Updated onboarding and /setup_v9. See [setup and limitations](V9.md).
- Tested with 120 Python tests including mock guild roles, an HTTP bridge, privacy, attachment validation and delivery. A real Discord lifecycle and production role grants still need verification.

## Before a large public beta

- Stage a full Discord lifecycle with two founders, a moderator, a support agent and an ordinary member. Check welcome and departure delivery, role hierarchy changes, private ticket access, approval expiry and recovery after downtime.
- Verify re-binding and weekly catch-up with a staging backup. Decide whether winner roles should rotate.
- Monitor the time spent replaying inputs and serving aggregate panels. Move heavy work off the Discord loop before scaling. Expand anomaly review to duplicate accounts and coordinated star farming. A valid replay alone cannot prove a human played.
- Expand retention and export coverage. Drill a real volume restore and verify future engine migrations.

## Later

- Add reliable multi-server provisioning, custom permission groups beyond the existing chat grants and more detailed health, usage and error histories. Each server currently needs an independent service and database.
- Expand audited permission and onboarding editors. Keep template previews isolated from real Discord mentions. Provide richer case search and redacted transcript access after privacy review.
- Extend delivery retry reporting, playtest cohorts, bot dialogue and raid customisation.
- Test Studio and Blender automation on an available PC, including staging, rollback and founder release review. Design a separate verified Roblox identity link and idempotent reward delivery before offering any in-game benefit.
