# Studio after V9

## Delivered in V9 · 22 December 2026

- Seven worker profiles with chat controls, extra prefixes, Discord activity and heartbeat reporting. Six OpenAI workers enforce per-bot request limits below the existing Railway ceiling. The website also edits the shared routing, XP, ticket and moderation settings.
- Per-bot chat delegation to existing staff roles. Bot edits are validated and audited with before and after values. Concurrent changes block stale writes. Founders can undo eligible edits and requeue pending reward syncs.
- Published idea and worker status feeds, private bug screenshots, opt-in DM summaries, personal inbox events and founder playtest decisions. Updated onboarding and /setup_v9. See [setup and limitations](V9.md).
- Tested with 120 Python tests including mock guild roles, an HTTP bridge, privacy, attachment validation and delivery. A real Discord lifecycle and production role grants still need verification.

## Before a large public beta

- Stage a full Discord lifecycle with two founders, a moderator, a support agent and an ordinary member. Check welcome and departure delivery, role hierarchy changes, private ticket access, approval expiry and recovery after downtime.
- Add safe re-binding of pre-existing cosmetic roles to the founder retry queue. Reconcile missed weekly settlements after long outages and agree whether winner roles should rotate.
- Monitor the time spent replaying inputs and serving aggregate panels. Move heavy work off the Discord loop before scaling. Add anomaly review for scripted runs, duplicate accounts and coordinated star farming. A valid replay alone cannot prove a human played.
- Add data retention controls, member export and erasure, restore drills and versioned engine support for runs in progress.

## Later

- Add reliable multi-server provisioning, custom permission groups beyond the existing chat grants and more detailed health, usage and error histories. Each server currently needs an independent service and database.
- Expand audited permission and onboarding editors. Keep template previews isolated from real Discord mentions. Provide richer case search and redacted transcript access after privacy review.
- Add delivery retries with duplicate protection, per-topic alert choices, playtest cohorts, seasonal competitions, crew dialogue and approved community events.
- Test Studio and Blender automation on an available PC, including staging, rollback and founder release review. Design a separate verified Roblox identity link and idempotent reward delivery before offering any in-game benefit.
