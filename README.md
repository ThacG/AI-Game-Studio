# AI Studio V6 • You Asked For This!

[Game source and Studio playtest](https://github.com/ThacG/You-Asked-For-This) · [API budget setup](#activate-from-discord-on-your-phone) · [Server permissions](#server-setup-on-your-phone)

## Upgrade an existing six-bot server

1. In the [Discord Developer Portal](https://discord.com/developers/applications), open **Bot** for each application. Enable **Message Content Intent** for all six if you want text commands. Enable **Server Members Intent** on Yuki for arrivals and departures. Save before enabling the corresponding Railway flags. Leave Presence off.
2. Back up the Railway volume. Deploy main with the same service, start command `python launch.py`, single always-on replica, persistent /data mount, DB_PATH, IDs and six separate tokens. Keep your existing budget settings. Add `STUDIO_CHAT=1`, `YUKI_WELCOME=1` and start with `YUKI_PUBLIC_AI=0`. The first two features are opt-in. Set either flag to 0 and redeploy if the respective intent is unavailable. Check the Yuki 6.0 line and five other workers.
3. In Discord as the server owner matching OWNER_ID, run `/setup_server` and tap **Create missing items** after reviewing permissions. The new layout includes **roles**, six private department channels, **studio-hq**, **studio-discussion** and **session-logs**. Existing rooms and voice permissions are preserved. Review any skipped names yourself.
4. Run `/onboard` and tap **Post or refresh panels**. Yuki updates tracked guide messages and introduces all six bots. The alert buttons move to **roles**. Only after that panel succeeds will Yuki retire her own tracked old “Clock in” card in **welcome**. Other messages stay. Keep the original database for the saved channel, role and message IDs. Yuki sends a GIF on human joins and leaves, with a text card if the file upload fails. Preview both privately with `/greeting_preview event:welcome` and `/greeting_preview event:farewell`.
5. Run `/connect_studio`, check the six bot IDs, then repeat with `confirm:True`. This grants each bot access to its department and the two shared rooms. Yuki maintains the private boards. The command skips rooms with unrecognised visibility grants. Server administrators can always read private rooms. To publish progress counts and a short roadmap, explicitly include `public_boards:True`. Reconnecting without this option stops future public updates and leaves existing cards visible.
6. Verify `/status`, `!studio` in **studio-hq**, and `!meeting How can solo players catch a chicken?` in **studio-discussion**. Try both alert buttons twice on a regular member account. Use a consenting test account to check live arrival and departure. If Discord also sends its own welcome text, check the server's system message settings.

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

Deploy main to the same Railway service with `python launch.py`, one replica and the existing persistent /data volume. Keep the six bot tokens, OWNER_ID, GUILD_ID and DB_PATH. No new secrets are required for the local tools. Check for Yuki 6.0 and five other workers. Follow the upgrade steps above for the new rooms.

1. In Discord as OWNER_ID, open Atlas's `/studio`. Use `/simulate scenario:new_enemy`. Approve, test, request a fix, retest and clear the rehearsal. Use the practice number with `/simulate resume` after a timeout. This is a scripted exercise with separate state, mock costs and no GitHub, API, live QA or publishing actions.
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

Recorded events include ticket numbers and decisions, art status, builds, tests, playtest counts, owner notes and handoffs, plus up to 240 characters of owner-only AI replies. Set `STUDIO_LOG_ADVICE=0` to omit reply excerpts. Keep these entries non-sensitive. The journal does not ingest Discord history, raw player tickets, private Yuki chat, or personal ChatGPT sessions. It persists across restarts and is separate from /forget. Session data may reach OpenAI. Owner-authorised handoffs can also reach the configured advice provider when asking about the same ticket. Keep the database and backups private.

## Optional GitHub bridge

Only Atlas needs `ATLAS_GAME_PAT`. Use a fine-grained token scoped to ThacG/You-Asked-For-This with repository contents and pull requests read/write. Store it only in Railway. Leave unset until needed.

For an approved proposal, preview `/game_pr` with your own non-sensitive brief. Confirm with confirm=True to create studio/ticket-N, add docs/tasks/N.md and open a draft PR against main. This sends only your brief and a fixed checklist. Existing PR links are returned on repeat runs. Inspect partial results on GitHub before retrying. No automatic merge or production write. For a code change, use the separate /develop workflow above.


## Activate from Discord on your phone

1. Deploy main to the existing Railway service. Keep one replica, the same /data volume, database path, Discord variables and Dockerfile command `python launch.py`. Back up the volume before changing production. Check for Yuki 6.0 in logs. The API budget itself requires no extra intents.
2. As OWNER_ID, run Yuki’s private `/budget`. Inspect the six allocations for free. Until activated, tickets, votes, exports, task tracking, design templates and QA records still work.
3. After claiming the [API credit benefit](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions), check the **remaining USD grant and expiry** in [API Billing](https://platform.openai.com/settings/organization/billing/overview). For grant-only use, avoid paid balances, auto-recharge and paid invoicing. Use a dedicated project in the linked organisation. Other projects may spend the same grant.
4. Create a [project API key](https://platform.openai.com/api-keys) with Responses access. Enter it **only** in Railway as `STUDIO_OPENAI_KEY` and apply the deployment. The launcher shares this one secret with the six trusted workers. Each Discord token stays separate. No new AI URL or model variables needed.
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
- Calls reserving over $0.10 need `/budget_approve` for the matching owner-only role. Check `/budget`, approve and repeat the identical prompt within five minutes of submission. No automatic retry. A digest ties approval to that model and prompt. Yuki is capped at $0.10, others at $0.20. Shorten the prompt if blocked. Owner DM alerts at 50%, 75% and 90% are checked every 15 minutes and grouped by role and studio. Allow DMs or check the dashboard. The ledger stores usage metadata and approval digests, separate from existing saved chat and advice.
- AI chat defaults to owner-only. After reviewing privacy notices, set `YUKI_PUBLIC_AI=1` for community /ask. Public replies require STUDIO_CHAT or the optional YUKI_LISTEN setting in onboarded talk-to-yuki. OpenAI requests set store=false. Keep personal data and secrets out of all questions.
- Optional local fallback is off. Only when a role share is too small for its next request, an owner-only bot can use your own trusted HTTPS Chat Completions endpoint. For Nova set `NOVA_LOCAL_FALLBACK=1`, `NOVA_LOCAL_URL` (full route), `NOVA_LOCAL_KEY` (separate secret) and `NOVA_LOCAL_MODEL`. Substitute the other owner-only prefixes as needed. Up to 10 fallback attempts per role per UTC day. No Yuki forwarding. Only use a server you control with no paid upstream. Its costs are outside this ledger.
- `STUDIO_AI_MODE` defaults to `openai`. Set `off` to disable all model requests. Only explicitly selecting `legacy` enables old AI_URL/AI_KEY/AI_MODEL settings below, bypassing V4 dollar controls. Never select legacy for grant-only use. Existing per-bot AI_DAILY_LIMIT settings still apply to OpenAI requests, default 50 each per UTC day.

Yuki, Atlas, Nova, Mira, Echo and Sage each have a Discord application, profile, command list and Python process. One Railway service runs the launcher. The bots share the server, deployment and SQLite volume. Credential filtering limits accidental mixing but the shared host and database are not a security boundary. Existing tickets, votes, settings and Atlas drafts stay intact. Updating the service restarts the enabled bots together.

## Railway token names

Set `YUKI_TOKEN` for Yuki on the existing service before deploying this version. The other five bots use `ATLAS_TOKEN`, `NOVA_TOKEN`, `MIRA_TOKEN`, `ECHO_TOKEN` and `SAGE_TOKEN`. Give each app a unique token. Keep the existing volume, DB_PATH, OWNER_ID and GUILD_ID.

## Add Nova, Mira, Echo and Sage from Android

**Already running Yuki and Atlas?** Keep both tokens and the existing database. Merge this update and use the current Railway service. No second volume, custom domain or new repository is needed. Check that a custom start command, if set, runs `python launch.py`.

1. In the [Discord Developer Portal](https://discord.com/developers/applications) create one new application per row below. On **Bot** give each one its name and icon. Turn off Requires OAuth2 Code Grant and enable Message Content Intent if using STUDIO_CHAT.
2. Generate each bot token under **Bot**. Store it securely. Never put tokens in chat, commits, issues, screenshots or support requests. Rotate a token if exposed.
3. On **Installation** select Guild Install and Discord Provided Link. For Guild Install use `bot` and `applications.commands`. Grant View Channels, Send Messages, Embed Links and Attach Files. No Administrator, role management, server management or voice access is needed. Save, open each install link and add each bot to the same server as Yuki.
4. Use any channel shared with that bot. For a private workspace, grant only the individual bot access to the appropriate text channel under Management. Keep @everyone denied. Avoid granting the whole AI Developer role or syncing the category just for a single bot. Yuki’s setup preview may flag those customised rooms for manual review.
5. In the existing Railway service’s **Variables**, add each token under its own key. Enter raw values without quotes or a Bot prefix. Deploy together or individually. Duplicate tokens are skipped. Omit a key to leave that worker offline. More workers consume additional memory, so monitor Railway usage after deployment.
6. Check Railway logs for one online line per configured bot. Try each home command as OWNER_ID. The new specialist commands, menus, downloads and forms are owner-only, and responses are private. No extra payment or AI key is required for the local tools.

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

Merge this release, keeping the current Railway service and settings. No new variables needed. Look for **StudioRelay online • Yuki 6.0** and run /yuki. After a successful guild command sync the four planning commands are removed from Yuki. Run /onboard again if old panels still describe Atlas as part of Yuki. Existing tickets, roles, rooms and task drafts remain intact.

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
2. Merge this release and check Railway's active deployment for **StudioRelay online • Yuki 6.0**. If auto-deploy is disabled, deploy the latest main commit. No new variables are required for server setup. The migration adds SQLite tables and an index. Old tickets and votes stay in place.
3. In Discord server settings give Yuki Manage Channels, Manage Roles, View Channels, Send Messages, Embed Links, Read Message History, Attach Files, Connect and Speak. For fresh read-only sections also allow Create Public Threads, Create Private Threads and Send Messages in Threads during setup. No Administrator. Position Yuki above the two alert roles and below privileged staff roles where possible.
4. Run /setup_server. Check the preview and the members of Founder, Moderator and Alpha Tester before confirming. The two new alert roles should be created by Yuki. Existing alert roles are never adopted by name. Rename a conflicting manual role if needed. Rerun after a partial failure. Review skipped names manually. Existing channels, including insecure ones, are never automatically repaired or moved.
5. Use Discord’s role preview or a normal test account to check the voice matrix below. Do not sync restricted rooms with their parent category. Assign staff and tester roles manually. Remove Manage Channels after setup. Keep Manage Roles for alert buttons.
6. Run /onboard to publish or refresh the alert and guidance panels and link welcome. This posts publicly on confirmation. It edits only tracked panel IDs on repeat runs. Check /status and /yuki. Test /submit_ticket twice, support it from a second account via /poll, accept it in /queue and check /my_tickets. Verify a redeploy retains the same ticket.

## Voice access

| Section | Rooms | Access |
| --- | --- | --- |
| Community | Elevator Lounge, Shift 01, Shift 02, Shift 03 | Everyone, up to six in each Shift |
| Idea Factory | Brainstorm Lab | Everyone, up to ten |
| Live Development | Alpha Playtest | Alpha Tester, Founder, Moderator, up to six |
| Management | Management Meeting, Contract Review | Founder and Moderator |

Discord owners and administrators bypass channel restrictions. Management text starts restricted to owner, administrators and Yuki. Linking grants the five other bots access to HQ and discussion. Nobody can self-assign staff or tester roles through Yuki. Voice setup never joins, listens to or records calls.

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
