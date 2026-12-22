# DoubleG AI Studio V11

[Current release and phone setup](V11.md) · [Roadmap](FUTURE.md)

## Earlier setup reference

👑 **Thac and Mint** · Studio founders

[All Discord commands](COMMANDS.md) · [Game repository](https://github.com/ThacG/You-Asked-For-This) · [API budget](#activate-from-discord-on-your-phone) · [Yuki setup permissions](#server-setup-on-your-phone)

## Upgrading a running studio

Start with [V9 dashboard and setup](V9.md), [V8 setup and reward rules](V8.md) and [future work](FUTURE.md). The older setup walkthrough below is for first-time installations.

## First installation from your phone

1. Keep one Railway replica, the existing persistent volume, DB_PATH, GUILD_ID, OWNER_ID, all six tokens, provider and GitHub settings. Back up the volume before updating. Deploy main with the Dockerfile and `python launch.py`. New tables are additive. Check **Yuki 8.0**. The original six can start without Isla.
2. Use a dedicated **Founder** role held only by the trusted founders. The server owner can run `/access role:Founder` and copy the numeric ID. In Railway set `FOUNDER_ROLE_ID` to that number. Each holder can control all seven apps including private reports, moderation, approval of spending and merges. Check role members and who can grant it. Do not bind a public, managed, XP or self-service role. No Discord Administrator permission is needed. Use the existing server owner's user ID for OWNER_ID as recovery. Matching names alone never unlock bot commands. Optional budget alerts and Atlas daily DMs still go to the recovery owner.
3. Install Isla in the same server using bot and applications.commands. Enable **Server Members Intent** and **Message Content Intent** on Isla before adding `ISLA_TOKEN` in Railway. For the original six keep Message Content on with `STUDIO_CHAT=1`. Yuki also needs Server Members for `YUKI_WELCOME=1`. Keep public AI off unless explicitly wanted. Only put secrets in Railway.
4. Give Isla View Channels, Send Messages, Embed Links, Attach Files and Read Message History. For enabled features give Manage Messages, Moderate Members, Kick Members, Ban Members, Deafen Members, Manage Channels, Manage Roles and View Audit Log. Manage Server is optional for /native_filters. Keep Isla above regular members and below trusted staff. Keep Yuki's setup permissions including Manage Roles, Manage Channels, thread permissions, Attach Files and Read Message History. Both must be able to see their designated rooms.
5. Redeploy and check all seven online. Have both founders run /access. Check with an ordinary member who should see Member. Run /setup_server and tap **Create missing items** if offered. This includes #employee-ranks, all eight cosmetic milestones, Support Staff, the four V7 categories and 14 support and moderation channels. Private Tickets starts empty. Review skipped matches and keep Yuki above the reward roles. Run /setup_v8 moderator:@Moderator support_staff:@Support Staff to preview access and link Founder access to existing restricted studio rooms. Repeat with the same options and confirm=True. Choose separate trusted moderator and support_staff roles, or omit both for founders only. This saves the selected role IDs, links Isla to moderation, and enables support and chat XP. To rotate staff membership, change who holds the role. Changing role IDs requires reviewing old Discord overwrites. Existing tickets retain their original access. Check Discord's role view after changes, including channel overrides. Review unmatched or customised rooms manually.
6. Run /onboard and tap **Post or refresh panels**. The read-only #about-us guide covers the studio, a sample round, all seven AI helpers and how to contribute. Tracked team, rules, FAQ, feedback, support and alert panels update in place. /onboard alone does not create rooms or grant staff rights. If the original department channels need linking, preview /connect_studio and repeat with confirm=True, including public_boards=True only if you want public progress cards. This links the original six. Isla uses /setup_v8 separately.
7. Verify /control, /diagnose and /ticket_health. Check a test /new general case, /claim, /staff_note, /transcript, /close, /rate and /reopen. Check a normal member cannot see someone else's case. Try /automod mode:observe confirm:True and review security-alerts before enabling enforcement. Use a private test server for destructive checks.

## Support

Use the persistent open-a-ticket dropdown or /new. The six forms open private rooms. General support and bugs go to support staff. Reports and appeals go to moderators. Business and purchase cases go to founders. Founders and Discord administrators can see all. Isla receives moderation event metadata, without automatic access to ticket contents. A banned user cannot use an in-server appeal. Provide an independent appeal route before banning.

- Founders can use **Delete ticket** on the closing card or /delete inside any tracked closed ticket. Confirm privately within 60 seconds. /delete confirm:True skips the preview. Export /transcript first if needed.
- /ticket_help lists staff controls. /ticket_settings changes the two-open-case limit, 60-second cooldown, 48-hour inactivity reminder and 14-day post-close retention. When changing settings specify all values. After a reminder members have another day to respond. Paused cases are excluded. Expiry deletes the tracked private room and notes and retains anonymous case statistics. Moved or repurposed channels require manual review. Backups and downloaded files have separate retention.
- /transcript privately exports up to the latest 1,000 messages as escaped HTML with attachment names. Export during retention. No automatic transcript reposts. /staff_note is separate. /add shares prior history. Never collect login details, receipts, personal information or payment credentials.
- /handoff_bug copies a founder-entered summary and links the reporter ID to feedback. Only forward a sanitised summary with permission. /queue and /proposal handle development separately. /draft_reply, /translate and /summarize use staff-provided, redacted text only in bug/general tickets. AI remains optional. Nobody should rely on automatic redaction.

## Isla and Atlas

- /isla gives the moderator guide. /diagnose lists watched public rooms. Use slash commands for private responses. Staff can also use !warn @user reason, !timeout @user 5 reason, !kick, !ban, !unban, !case, !history, !warnings, !lock, !unlock, !slowmode and more in staff-discussion. Text commands and their responses are visible there. /purge and /clean require confirmation. /lockdown changes @everyone write permissions on watched rooms. Explicit grants may still allow writing. /unlockdown restores saved write bits. Do not change those bits manually during lockdown.
- Deletion logging works independently of automod. Use /onboard to refresh the public notice and restrict #message-logs to trusted moderators. In watched public rooms Isla sends a preview and the original UTF-8 text as a file for cached member messages, including bulk deletions. Uploads are untrusted. Spoiler attachments preserve file bytes when available, up to 8 MiB each or the Discord upload limit if lower. The in-memory file cache holds up to 32 MiB, 256 files and four simultaneous downloads, for up to an hour. Recovery requires a cached message. Restarts, cache eviction, expired media and missing permissions can leave partial logs. Copies posted to Discord remain until removed. Private tickets and DMs are excluded.
- Local filters default to off. Observe logs metadata. Enforce can delete and warn on duplicate messages, floods, mass mentions, invites, scam lures, configured text and executable attachments. All caps is advisory. Three spam strikes within 90 seconds can trigger a five-minute timeout. Eight joins in 20 seconds lower the flood threshold for five minutes. Flood counters reset on restart. New accounts are flagged for review only. /ignore and /filter change local rules. /native_filters independently controls Discord-wide rules, which run even when Isla is paused. Review existing rules before enabling. /review_context only suggests actions from a founder's anonymised summary. It cannot punish anyone.
- /control combines case counts, bot health, budget, proposals, patches, settings and approvals. Select a request or use /approval. A founder may approve their own request. Kicks, bans, softbans, unbans and timeouts over ten minutes wait for approval. Review before accepting. A softban deletes 24 hours of messages and attempts an immediate unban. If the second call fails, the ban may remain. /control → History shows worker outcomes. Approval requests expire after one day. Ambiguous or interrupted operations require manual inspection and are not blindly replayed. Existing /proposal, /patch and /budget_approve keep their independent checks.
- /emergency action:pause confirm:True pauses bot automation, rejects open publication and moderation requests, pauses the AI period and holds queued edits. In-flight actions can finish. Explicit staff interactions, logging, scheduled role removal, native Discord enforcement and local journal maintenance are separate. Resume automation and the budget separately. Inspect all pending work.
- /backup saves a verified SQLite copy and channel/role JSON on the same Railway volume. /restore_preview displays differences and exports the structure, without applying overwrites. /studio_setting can enable daily backups. Only three recovery points are retained. Keep separate off-volume backups. To recover, stop workers, preserve the damaged volume, verify the chosen copy and restore it to DB_PATH with no stale SQLite sidecars before restarting. Inspect queued approvals before running restored bots. Never share the private database.

## Employee activity and releases

Eligible conversation in watched public text channels earns **5–10 XP at most once per rolling 60 seconds** across all rooms. One letter earns 5 XP. Each threshold of 4, 8, 12, 16 and 20 letters adds one point, capped at 10 XP. Check /rank without a member in #general to see room eligibility and cooldown. Enable Message Content Intent on Yuki. If neither STUDIO_CHAT nor YUKI_LISTEN is enabled, set YUKI_XP=1 in Railway for XP without enabling AI. The clock and ten recent normalised message digests survive restarts. Repetitive messages, links, commands, attachments, bot posts and messages outside monitored public rooms do not qualify. No XP from voice, time online, staff awards, submissions, builds, votes or releases. From level L, let n = L − 1. The next level costs 100 + 20n + 3n² XP. Excess XP carries over. A new member needs 1,062,567 XP to reach level 100. There is no daily award limit or maximum level. Elevator Legend at level 100 is the final role. The first deployment converts existing totals once to preserve earned levels and exact within-level XP. Cosmetic milestones use /rank. Use /bind_reward to approve pre-existing Employee or Inventor roles after checking their permissions. /award and accepted/released contributions give badges only. /studio_setting can disable chat XP.

Use !rank, !profile, !leaderboard, !achievements, !support and !trending in public rooms. /poll supports opposing votes and attempts a discussion thread. /studio_setting enables weekly voting reminders. New V7 submissions track the first submitter. /notifications controls their progress DMs and optional public credit. No retroactive authorship guesses. Use /public_summary if a released contribution has no public poll. /patch_notes combines public summaries of tickets marked released by a founder. /announcement and /patch_notes both need a separate /control approval before Yuki posts. No automatic Roblox publishing.

The six AI allocations remain intact. Isla's optional advisory reviews and Yuki's optional support and release drafts share Yuki's allowance and OpenAI key. No new autonomous AI moderation charges. Review provider model access and rates before funding. Keep all staff summaries free of sensitive data. The seven workers share SQLite and the host. Separate Discord credentials do not isolate a compromised process.

### Design references

[Ticket Tool private channels](https://docs.tickettool.xyz/) and [panel controls](https://docs.tickettool.xyz/dashboard/panel-configs), [Dyno moderation](https://docs.dyno.gg/modules/moderation), [Dyno Automod](https://docs.dyno.gg/modules/automod), [Discord native rules](https://docs.discord.com/developers/resources/auto-moderation). V7 is an independent Discord implementation with in-app controls. It does not include their web dashboards, services or complete premium catalogues.


## Which replies stay in chat?

| Where | What you can do | Visibility |
| --- | --- | --- |
| general, game-discussion, talk-to-yuki | `!yuki help`, `!y help`, @Yuki or reply to Yuki | Player help stays in chat. AI answers here require YUKI_PUBLIC_AI=1 and a provider. |
| Linked studio-hq and studio-discussion | `!studio`, `!tasks`, `!approvals`, `!memory`, `!budget`, `!nova status`, `!atlas ticket 7` | Only OWNER_ID can trigger these. Answers remain visible to people with room access. |
| Linked departments | Type a question directly in the relevant bot's room, mention it or reply. Each bot accepts its name or first initial after ! | Room replies persist. Reply context is limited to two recent exchanges per user, bot and channel for ten minutes in process memory. |
| Slash commands | Reviews, account history, changes, budget approvals and downloads | Private by default. Use `share:True` on specialist ask commands to post the answer in a linked restricted room. Publishing commands have their own controls. |

Prefix commands cover conversation and common lookups. Use slash commands for approvals and changes. Errors and short hints may disappear after 18 seconds. Avoid sensitive data in any chat. `YUKI_LISTEN` independently controls automatic submission capture and optional ordinary messages in talk-to-yuki. Yuki's /ask history is separate. Only post non-sensitive work in department rooms because plain questions there can trigger provider calls.

Yuki refreshes changed board messages in place, normally every 35 seconds. Run /connect_studio again to recreate a deleted card. The private boards cover worker heartbeats, approvals, the queue, estimated expenses and the latest closed session. Public cards omit raw reports, IDs and private decisions.

**Meetings** run in studio-discussion. Atlas chooses two specialists by topic, then concludes. Each gets one short turn, using the lightweight route under the existing budget or a labelled offline checklist. `ATLAS_MEETING_CENTS` sets an estimated reservation limit from 1 to 99 cents, default 10. Set 0 to disable meetings. One meeting runs at a time with a ten-minute timeout. Sage records the topic and short turn excerpts. These can reach the session summary provider. Use /sage_note for the final decision.

## Optional reviewed game changes

Continue to use `/game_pr` for a draft brief only. To request a focused code edit, configure the OpenAI project and budget below, plus `ATLAS_GAME_PAT` scoped to **ThacG/You-Asked-For-This** with Contents and Pull requests read/write and Actions read. The rest of V6 works without a GitHub token.

1. Accept a ticket and assign it with /proposal. Preview `/develop` with the ticket, a short instruction, a nearby line and a part. Choose **round** for Contract.lua, **server** for Shift.server.lua or **hud** for Hud.client.lua. Confirm to fetch the current file. SQLite stores the snapshot and proposed revision. Nova receives an excerpt and Echo reviews the diff through the budgeted OpenAI route. The bot never executes this code. Patch responses bypass local fallback and the advice journal.
2. Inspect `/patch number:1` using the actual number. A paused request may require /budget_approve. Retry explicitly with `action:retry confirm:True` up to twice. Start a fresh patch for a blocked or stale edit. Cancel before opening with `action:cancel confirm:True`.
3. Review the diff before `action:open confirm:True`. This writes one file to a new branch, opens a PR and can trigger GitHub Actions. Use `action:checks` to check the push workflow. If an operation is interrupted, inspect the branch and PR on GitHub before continuing.
4. Test that exact commit in a private Roblox Studio project. Enter the full head SHA as the /nova_build label, record real /echo_check results, complete required art records and clear /proposal. Only `action:merge confirm:True` asks GitHub to squash the reviewed PR after checks. This does not publish to Roblox. Keep repository protections enabled and review the final diff yourself.

The GIFs are bundled with the Docker image. To regenerate them locally from the original vector animation, install Node and FFmpeg with SVG support and run `sh art/render.sh` from the repo root.

## First run with no credits

Deploy main to the same Railway service with `python launch.py`, one replica and the existing persistent /data volume. Keep all configured bot tokens, OWNER_ID, GUILD_ID and DB_PATH. No new secrets are required for the local tools. Check for Yuki 8.0, Isla and five other workers. Follow the upgrade steps above for the new rooms.

1. In Discord as a founder, open Atlas's `/studio`. Use `/simulate scenario:new_enemy`. Approve, test, request a fix, retest and clear the rehearsal. Use the practice number with `/simulate resume` after a timeout. This is a scripted exercise with separate state, mock costs and no GitHub, API, live QA or publishing actions.
2. Try `/route bot:nova task:fix a minor typo` and `/route bot:nova task:diagnose a replication race condition`. These previews are free.
3. Use `/remember` for a design constraint like “All hazards need a visible tell and a solo solution”. Scope it to all development roles or one desk. Review with `/memory` and remove with `/forget_rule`. OpenAI advice takes up to six newest applicable rules, truncated to 800 characters. Public Yuki chat and journal summaries never receive these rules.
4. Yuki takes `/submit_ticket` and owner review in `/queue`. Accepted tickets enter Atlas’s proposal list. Open `/proposal ticket:7` using the real number. Approve to assign Nova and, for visual requests, Mira. Reject closes that proposal. Use Request changes and Reopen for revisions. Buttons expire after five minutes. Run the command again for a fresh view.
5. Use `/handoff` to put a non-sensitive instruction on a desk. Open `/nova`, `/mira` or `/echo` for pending work. `/crew` shows the latest evidence. Once an actual build exists, register `/nova_build`. Mira needs an art record at ready for visual tickets. Failed or blocked QA returns work to Nova. Record every real check with Echo. Reopen `/proposal` for owner clearance. A changed build, check or art record invalidates clearance. Only then use `/task action:released` for tracking. This does not deploy a Roblox game.
6. Set `ATLAS_DAILY=1` for an optional daily private summary. Queues are derived from actual stored records. They organise work but do not execute code, discuss indefinitely or run Studio/Blender unattended.

## Routing and cost

The default OpenAI router is a local ruleset. It checks the task text and role before building the reservation. Complex signals outrank minor wording. No paid classifier, retries or background escalation. Model availability depends on the API project.

| Example | Model | Effort |
| --- | --- | --- |
| Typo, small fix, palette, simple summary | GPT-6 Luna | low |
| Normal implementation question | GPT-6.2 Sol | low or medium |
| Architecture, replication, data loss, procedural rig | GPT-6.3 Astra | medium |
| Explicit deep review | GPT-6.3 Astra | high |

Use depth quick, standard or deep on the four specialist ask commands and Atlas's /plan. Quick uses Luna low and standard uses Sol medium. V4 model pins persist and override the chosen model. Reset each pin with `/ai_model bot:nova model:auto` and substitute the appropriate bot. Yuki defaults to Luna low. The budget dashboard shows the last actual route. Larger contexts can require approval or exceed the V4 per-request ceiling. Use /budget to check. Legacy mode uses its own settings.

## Sage’s permanent studio journal

Sage groups recorded studio activity into sessions separated by 30 idle minutes. It checks once per minute and processes the oldest session first. End one now with `/sage_close`. Export all closed sessions privately with `/sage_journal`. Add decisions with `/sage_note`. The file is **StudioSessions.md** next to DB_PATH, normally /data/StudioSessions.md. The SQLite archive can rebuild the one Markdown file on export. Large downloads are gzipped. Beyond the upload limit use the volume.

Sage uses Luna low once per closed session when OpenAI is active and funded. The input is capped at 4,800 characters with a full activity list retained locally. If disabled, unavailable or over budget, a local summary is saved without later retries. Set `SAGE_SUMMARIES=0` to keep summaries offline. Periodic work costs nothing when idle.

Recorded events include ticket numbers and decisions, art status, builds, tests, playtest counts, owner notes and handoffs, plus up to 240 characters of founder-only AI replies. Set `STUDIO_LOG_ADVICE=0` to omit reply excerpts. Keep these entries non-sensitive. The journal does not ingest Discord history, raw player tickets, private Yuki chat, or personal ChatGPT sessions. It persists across restarts and is separate from /forget. Session data may reach OpenAI. Owner-authorised handoffs can also reach the configured advice provider when asking about the same ticket. Keep the database and backups private.

## Optional GitHub bridge

Only Atlas needs `ATLAS_GAME_PAT`. Use a fine-grained token scoped to ThacG/You-Asked-For-This with repository contents and pull requests read/write. Store it only in Railway. Leave unset until needed.

For an approved proposal, preview `/game_pr` with your own non-sensitive brief. Confirm with confirm=True to create studio/ticket-N, add docs/tasks/N.md and open a draft PR against main. This sends only your brief and a fixed checklist. Existing PR links are returned on repeat runs. Inspect partial results on GitHub before retrying. No automatic merge or production write. For a code change, use the separate /develop workflow above.


## Activate from Discord on your phone

1. Deploy main to the existing Railway service. Keep one replica, the same /data volume, database path, Discord variables and Dockerfile command `python launch.py`. Back up the volume before changing production. Check for Yuki 8.0 in logs. The API budget itself requires no extra intents.
2. As a founder, run Yuki’s private `/budget`. Inspect the six allocations for free. Until activated, tickets, votes, exports, task tracking, design templates and QA records still work.
3. After claiming the [API credit benefit](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions), check the **remaining USD grant and expiry** in [API Billing](https://platform.openai.com/settings/organization/billing/overview). For grant-only use, avoid paid balances, auto-recharge and paid invoicing. Use a dedicated project in the linked organisation. Other projects may spend the same grant.
4. Create a [project API key](https://platform.openai.com/api-keys) with Responses access. Enter it **only** in Railway as `STUDIO_OPENAI_KEY` and apply the deployment. The launcher shares this one secret with the seven trusted workers. Each Discord token stays separate. No new AI URL or model variables needed.
5. Use `/budget_start` with an amount no higher than the remaining grant (USD 1–500) and `expires` as YYYY-MM-DD. Choose a cutoff at 00:00 UTC on or before the actual expiration, within 32 days. Check the local time preview and tap **Activate this period**. The bot cannot read your provider balance. Active periods cannot be reset. Verify each renewal and repeat manually. Never re-enter the original amount if you have spent part of it.
6. Try `/nova_ask` with “Give three server checks for a chicken pickup” and `/mira_ask` with “Design a supermarket dinosaur silhouette”. Review `/budget` after each. A key indicator only shows presence. The first successful call verifies access for that model. Check the provider dashboard for actual usage. Sage can now summarise closed sessions automatically.

| Bot | Typical example | Share | Usable on a $100 grant | First text command |
| --- | --- | ---: | ---: | --- |
| Yuki | GPT-6 Luna | 5% | $4.75 | /ask |
| Atlas | GPT-6.2 Sol | 10% | $9.50 | /plan |
| Nova | GPT-6.3 Astra | 40% | $38.00 | /nova_ask |
| Mira | GPT-6.3 Astra | 30% | $28.50 | /mira_ask |
| Echo | GPT-6.2 Sol | 10% | $9.50 | /echo_ask |
| Sage | GPT-6 Luna | 5% | $4.75 | /sage_ask |

### Controls and limits

- `/budget action:pause` stops new OpenAI calls across all workers. In-flight work can finish. Use `resume` after checking billing. Pausing, restarting and changing models preserve spending. Select a supported alternative via `/ai_model` without restarting.
- The ledger keeps 5% unallocated. It reserves against both limits in one SQLite transaction, then estimates cost from usage including reasoning tokens. It prices every input token conservatively at up to twice standard input cost, ignores cache discounts and rounds up to microdollars. Check [Luna](https://developers.openai.com/api/docs/models/gpt-6-luna), [Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) and [Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) before changing rates in ai_hub.py. This is a local guard, not a billing guarantee. No provider balance sync or automatic purchases. A database reset or restoring an older backup can lose spend records. Pause and reconcile before reactivating.
- Maximum 1,600 output tokens, task-dependent reasoning effort, standard tier, text only. Input reservation uses UTF-8 size plus overhead. Timeouts, crashes and missing usage keep a hold through expiry. Credit exhaustion and unexpectedly large actual estimates pause the period. Known rejected requests still count toward daily limits. See Railway logs for the HTTP status. For 401 check the key, for 403/404 check project/model access, for 429 check limits and credits.
- Calls reserving over $0.10 need `/budget_approve` for the matching founder-only role. Check `/budget`, approve and repeat the identical prompt within five minutes of submission. No automatic retry. A digest ties approval to that model and prompt. Yuki is capped at $0.10, others at $0.20. Shorten the prompt if blocked. Owner DM alerts at 50%, 75% and 90% are checked every 15 minutes and grouped by role and studio. Allow DMs or check the dashboard. The ledger stores usage metadata and approval digests, separate from existing saved chat and advice.
- AI chat defaults to founder-only. After reviewing privacy notices, set `YUKI_PUBLIC_AI=1` for community /ask. Public replies require STUDIO_CHAT or the optional YUKI_LISTEN setting in onboarded talk-to-yuki. OpenAI requests set store=false. Keep personal data and secrets out of all questions.
- Optional local fallback is off. Only when a role share is too small for its next request, an founder-only bot can use your own trusted HTTPS Chat Completions endpoint. For Nova set `NOVA_LOCAL_FALLBACK=1`, `NOVA_LOCAL_URL` (full route), `NOVA_LOCAL_KEY` (separate secret) and `NOVA_LOCAL_MODEL`. Substitute the other founder-only prefixes as needed. Up to 10 fallback attempts per role per UTC day. No Yuki forwarding. Only use a server you control with no paid upstream. Its costs are outside this ledger.
- `STUDIO_AI_MODE` defaults to `openai`. Set `off` to disable all model requests. Only explicitly selecting `legacy` enables old AI_URL/AI_KEY/AI_MODEL settings below, bypassing V4 dollar controls. Never select legacy for grant-only use. Existing per-bot AI_DAILY_LIMIT settings still apply to OpenAI requests, default 50 each per UTC day.

Yuki, Atlas, Nova, Mira, Echo, Sage and Isla each have a Discord application, profile, command list and Python process. One Railway service runs the launcher. The bots share the server, deployment and SQLite volume. Credential filtering limits accidental mixing but the shared host and database are not a security boundary. Existing tickets, votes, settings and Atlas drafts stay intact. Updating the service restarts the enabled bots together.

## Railway token names

Set `YUKI_TOKEN` for Yuki on the existing service before deploying this version. Isla uses `ISLA_TOKEN`. The other five bots use `ATLAS_TOKEN`, `NOVA_TOKEN`, `MIRA_TOKEN`, `ECHO_TOKEN` and `SAGE_TOKEN`. Give each app a unique token. Keep the existing volume, DB_PATH, OWNER_ID and GUILD_ID.

## Add Nova, Mira, Echo and Sage from Android

**Already running Yuki and Atlas?** Keep both tokens and the existing database. Merge this update and use the current Railway service. No second volume, custom domain or new repository is needed. Check that a custom start command, if set, runs `python launch.py`.

1. In the [Discord Developer Portal](https://discord.com/developers/applications) create one new application per row below. On **Bot** give each one its name and icon. Turn off Requires OAuth2 Code Grant and enable Message Content Intent if using STUDIO_CHAT.
2. Generate each bot token under **Bot**. Store it securely. Never put tokens in chat, commits, issues, screenshots or support requests. Rotate a token if exposed.
3. On **Installation** select Guild Install and Discord Provided Link. For Guild Install use `bot` and `applications.commands`. Grant View Channels, Send Messages, Embed Links and Attach Files. No Administrator, role management, server management or voice access is needed. Save, open each install link and add each bot to the same server as Yuki.
4. Use any channel shared with that bot. For a private workspace, grant only the individual bot access to the appropriate text channel under Management. Keep @everyone denied. Avoid granting the whole AI Developer role or syncing the category just for a single bot. Yuki’s setup preview may flag those customised rooms for manual review.
5. In the existing Railway service’s **Variables**, add each token under its own key. Enter raw values without quotes or a Bot prefix. Deploy together or individually. Duplicate tokens are skipped. Omit a key to leave that worker offline. More workers consume additional memory, so monitor Railway usage after deployment.
6. Check Railway logs for one online line per configured bot. Try each home command as a founder. The new specialist commands, menus, downloads and forms are founder-only, and responses are private. No extra payment or AI key is required for the local tools.

| Discord name | Railway token | Suggested room | Home command |
| --- | --- | --- | --- |
| Nova | NOVA_TOKEN | programming | /nova |
| Mira | MIRA_TOKEN | art-and-design | /mira |
| Echo | ECHO_TOKEN | quality-assurance | /echo |
| Sage | SAGE_TOKEN | analytics | /sage |

## First handoff

1. Submit **Giant microwave** as an enemy with Yuki’s /submit_ticket. Accept it using /queue. Use its actual ticket number in place of 7. No Atlas installation is required for the four desks to see an accepted ticket.
2. Open **/nova ticket:7**. The orange card lists scope, dependencies and QA. Download the handoff JSON and optional Luau starter for a private Studio project. The generic server ModuleScript handles lifecycle, timeout and cleanup. Implement the objective and server-side validation separately. A timer must call Stop on expiry if no completion attempt occurs.
3. Use **/mira_design** with ticket 7, creature, hazard, and “Toaster feet and a flickering warning light”. Mira keeps one current design per ticket. Her pink card gives a palette, pivot, animation suggestions and a triangle target. Download the JSON and optional Python palette script. Review it before using Blender’s Scripting workspace. It creates four named materials without applying them to a model or editing existing materials.
4. Once a real test build exists, use **/nova_build** with ticket, a unique build label and the changes. This marks the Atlas job testing. It never builds or deploys code.
5. Open **/echo ticket:7**. Put the optional Studio test Script beside Nova’s Contract_7 ModuleScript in a private Studio project and run Play. This checks only the starter lifecycle. Use the dropdown and form or /echo_check to record the six actual checks, outcomes and evidence. A new revision starts with no passes. Only the latest observation per case per build is stored. Current-build reports can be exported. No test status automatically publishes a game.
6. **/sage** counts live ticket support and workflow states from SQLite. **/sage_log** adds one batch of manual playtest totals. Use a unique anonymous label and non-overlapping groups of runs. Completed means objective met, extracted means at least one player returned. Each divides by total starts. See /sage_batches for the latest ten or /sage_remove to correct a mistake. CSV exports include aggregate counts only. No Roblox analytics are connected.
7. **/crew ticket:7** in Atlas shows the combined status. A role’s actual activity is reflected in the shared data even if that bot is offline. Clear the current revision in /proposal before marking it released with /task.

Use the Guide button on each desk. Ticket pickers list the 25 newest active tickets. Enter an older ID directly. Reopen a dashboard when its 10-minute buttons expire or after a deployment. If no tickets appear, verify GUILD_ID, DB_PATH and the acceptance decision.

## Specialist advice

Each specialist has a different AI instruction and budget. Use /nova_ask, /mira_ask, /echo_ask or /sage_ask. Requests include the owner’s question, role instructions, up to two relevant desk notes and applicable design constraints. Include any useful non-sensitive context yourself. The optional ticket argument saves the latest Q&A for that specialist against an active ticket. Sage handles aggregate questions only. Saved advice can appear in private downloads. No provider can run tools, publish changes, or mark tests as passed.

### Legacy mode only

| Bot | HTTPS chat completions endpoint | Secret | Model | Optional requests per UTC day |
| --- | --- | --- | --- | --- |
| Nova | NOVA_AI_URL | NOVA_AI_KEY | NOVA_AI_MODEL | NOVA_AI_DAILY_LIMIT |
| Mira | MIRA_AI_URL | MIRA_AI_KEY | MIRA_AI_MODEL | MIRA_AI_DAILY_LIMIT |
| Echo | ECHO_AI_URL | ECHO_AI_KEY | ECHO_AI_MODEL | ECHO_AI_DAILY_LIMIT |
| Sage | SAGE_AI_URL | SAGE_AI_KEY | SAGE_AI_MODEL | SAGE_AI_DAILY_LIMIT |

Use a trusted provider supporting Bearer auth, messages, max_tokens and choices[0].message.content. No inheritance of other bots’ keys. Each configured role defaults to 50 attempts per UTC day. Set provider-side spending caps. The desks are for preparation and review. Live Studio, Blender, Codex and analytics integrations are separate future work.

## Troubleshooting

- No commands from one bot? Check the named worker’s logs, installation in GUILD_ID, and channel access. A Discord 403 during command sync can mean a missing server installation. Check for duplicate tokens. Remove just the affected variable and redeploy to disable its worker.
- No /crew on Atlas? Check that Railway is running the newest main commit, including workflows.py, and ATLAS_TOKEN is set.
- Preserve /data and its backups. Stored asset notes, builds, observations and batches remain until removed by the owner. Do not use personal information in evidence or filenames.
- Existing team members can use Yuki’s community tools as before. No extra bot gets management voice permissions.

## Update Yuki alone

Merge this release, keeping the current Railway service and settings. No new variables needed. Look for **StudioRelay online • Yuki 8.0** and run /yuki. After a successful guild command sync the four planning commands are removed from Yuki. Run /onboard again if old panels still describe Atlas as part of Yuki. Existing tickets, roles, rooms and task drafts remain intact.

## Add Atlas later from a phone

1. Visit https://discord.com/developers/applications and create a new application called Atlas. On Bot set his name and avatar, disable Requires OAuth2 Code Grant and enable Message Content Intent if using STUDIO_CHAT. Reset and copy only his token into your password manager.
2. In Installation select Guild Install and Discord Provided Link. Set bot and applications.commands scopes. Give Atlas View Channels, Send Messages, Embed Links and Attach Files. No Administrator, Manage Roles or Manage Channels. Install him into the same server.
3. Use any channel both you and Atlas can access. To use a private management room, grant only Atlas those four permissions on the specific channel such as bot-controls. No need to grant management voice access. If you customise a management channel, Yuki may flag the existing channel for review on the next setup preview.
4. In the existing Railway service add ATLAS_TOKEN, leaving YUKI_TOKEN untouched. Apply and deploy. Use the Dockerfile command or python launch.py if a custom start command overrides it. No extra volume or second Railway service. Look for both bot startup lines, including **Atlas online • Project manager**.
5. Test /atlas as the configured owner. Submit a test ticket with Yuki and accept it in /queue. Under Atlas run /task with that ID and action show. Download the handoff with /brief. Remove ATLAS_TOKEN and redeploy to go back to Yuki alone.

### Optional Atlas settings

No paid AI is required for ranking, status edits or basic task exports. Only in legacy mode, for /plan and /task draft set ATLAS_AI_URL (full HTTPS chat completions endpoint), ATLAS_AI_KEY and ATLAS_AI_MODEL. ATLAS_AI_DAILY_LIMIT defaults to 50 per UTC date. Atlas never falls back to Yuki's provider settings. Set ATLAS_DAILY=1 only if you want optional owner DMs.

## Server setup on your phone

1. Keep the service, Discord application and SQLite volume. Back up /data first. Keep YUKI_TOKEN, GUILD_ID, OWNER_ID and DB_PATH=/data/relay.db. OWNER_ID must be the actual Discord server owner's user ID for provisioning. Never paste credentials into Discord or GitHub.
2. Merge this release and check Railway's active deployment for **StudioRelay online • Yuki 8.0**. If auto-deploy is disabled, deploy the latest main commit. No new variables are required for server setup. The migration adds SQLite tables and an index. Old tickets and votes stay in place.
3. In Discord server settings give Yuki Manage Channels, Manage Roles, View Channels, Send Messages, Embed Links, Read Message History, Attach Files, Connect and Speak. For fresh read-only sections also allow Create Public Threads, Create Private Threads and Send Messages in Threads during setup. No Administrator. Position Yuki above the two alert roles and below privileged staff roles where possible.
4. Run /setup_server. Check the preview and the members of Founder, Moderator and Alpha Tester before confirming. The two new alert roles should be created by Yuki. Existing alert roles are never adopted by name. Rename a conflicting manual role if needed. Rerun after a partial failure. Review skipped names manually. Existing channels, including insecure ones, are never automatically repaired or moved.
5. Use Discord’s role preview or a normal test account to check the voice matrix below. Do not sync restricted rooms with their parent category. Assign staff and tester roles manually. Keep Manage Channels while operating the ticket desk. Keep Manage Roles for alert buttons.
6. Run /onboard to publish or refresh the alert and guidance panels and link welcome. This posts publicly on confirmation. It edits only tracked panel IDs on repeat runs. Check /status and /yuki. Test /submit_ticket twice, support it from a second account via /poll, accept it in /queue and check /my_tickets. Verify a redeploy retains the same ticket.

## Voice access

| Section | Rooms | Access |
| --- | --- | --- |
| Community | Elevator Lounge, Shift 01, Shift 02, Shift 03 | Everyone, up to six in each Shift |
| Idea Factory | Brainstorm Lab | Everyone, up to ten |
| Live Development | Alpha Playtest | Alpha Tester, Founder, Moderator, up to six |
| Management | Management Meeting, Contract Review | Founder and Moderator |

Discord owners and administrators bypass channel restrictions. Management text starts restricted to founders, administrators and Yuki. Linking grants the five other bots access to HQ and discussion. Nobody can self-assign staff or tester roles through Yuki. Voice setup never joins, listens to or records calls.

## Optional Railway settings

Enable corresponding privileged intents under Discord Developer Portal → Bot before turning on listener or join settings. Unauthorized intents can prevent login. Remove the affected variable or set it to 0 and redeploy to recover.

| Variable | Effect |
| --- | --- |
| STUDIO_CHAT=1 | Enables text commands. Needs Message Content Intent for each running bot. |
| YUKI_WELCOME=1 | Needs Server Members Intent. Welcomes humans and bids them farewell after /onboard. |
| YUKI_LISTEN=1 | Needs Message Content Intent. After /onboard, six submission rooms use local text rules and talk-to-yuki requires YUKI_PUBLIC_AI=1 for public AI replies. |
| ATLAS_DAILY=1 | Once per UTC date send the owner a private priority report. First attempt on startup, then check every 15 minutes. Allow DMs. |
| AI_URL (legacy only) | Trusted HTTPS endpoint including the full chat completions route |
| AI_KEY (legacy only) | Provider bearer key stored only in Railway |
| AI_MODEL (legacy only) | Model ID supporting messages and max_tokens |
| AI_DAILY_LIMIT | Yuki daily request ceiling in UTC. Default 50. Failed requests count. Set 0 to disable. Set a provider spend cap separately. |

Automatic capture applies to suggestions, enemy-ideas, location-ideas, contract-ideas, modifier-ideas and bug-reports only. It ignores bots, webhooks, attachments, other channels and messages outside 3 words to 250 characters. Suggestions need a cue such as “add” or “what if”. One message per person per 10 seconds across the listener. Use /submit_ticket for guaranteed manual submission. Auto-detection is heuristic and can miss or misclassify messages. Similarity hints never silently merge distinct ideas.

## Command guide

- /yuki and /status show help and owner diagnostics. /alerts lets people toggle Game Updates and Playtest Alerts with persistent buttons. No automatic game access.
- /ask sends a private chat question and up to three recent exchanges to your configured AI provider. /forget clears local chat context. Public chat has no private context. Atlas /plan drafts an elevator contract from an owner-written prompt.
- /submit_ticket and /my_tickets let members file feedback and see progress. /poll posts an owner-written public summary after preview, once per pending ticket. One vote per user, including the submitter. Votes close when reviewed.
- /queue and /decide control acceptance. When Atlas is online, /atlas ranks the top eight open tickets by unique votes plus three points for bugs. Accepted work gets a backlog entry automatically, even without AI.
- /task ticket:1 action:show previews the job. Use draft with a sanitised summary for AI planning. Set building, testing, released or backlog manually. These are tracking labels. /brief exports a Markdown handoff. Treat player reports and model output as untrusted, review before passing to any developer tool.

## Data and verification

Before inviting the public, publish a privacy notice identifying your processor, collection channels and retention. Use a provider permitted for the data. /ask, talk-to-yuki, /plan and draft can send text externally. The bot does not automatically send feedback to the provider. Private context expires after 24 hours and is cleaned periodically. SQLite keeps tickets, IDs, votes and briefs until owner deletion. Discord posts, backups and provider logs are separate. Handle data removal requests manually, including associated votes, polls and briefs. No automatic moderation. Start with a private test group.

Python 3.12. Install requirements.txt. Run `python logic.py` and `python -m unittest -v`. The mock suite does not use live credentials. If needed remove ATLAS_TOKEN and redeploy without deleting the database. Discord rooms and published panels persist independently.
