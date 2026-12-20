# Yuki 3 • You Asked For This!

One Discord bot, one server, one Railway process. Atlas runs inside Yuki. It ranks work and creates task briefs for review. It has no GitHub push permission, Roblox credentials or live publishing capability.

## Upgrade from v2 on your phone

1. Keep the service, Discord application and SQLite volume. Back up /data first. Keep DISCORD_TOKEN, GUILD_ID, OWNER_ID and DB_PATH=/data/relay.db. OWNER_ID must be the actual Discord server owner's user ID for provisioning. Never paste credentials into Discord or GitHub.
2. Merge this release and check Railway's active deployment for **StudioRelay online • Yuki 3**. If auto-deploy is disabled, deploy the latest main commit. No new variables are required for server setup. The migration adds SQLite tables and an index. Old tickets and votes stay in place.
3. In Discord server settings give Yuki Manage Channels, Manage Roles, View Channels, Send Messages, Embed Links, Read Message History, Attach Files, Connect and Speak. For fresh read-only sections also allow Create Public Threads, Create Private Threads and Send Messages in Threads during setup. No Administrator. Position Yuki above the two alert roles and below privileged staff roles where possible.
4. Run /setup_server. Check the preview and the members of Founder, Moderator and Alpha Tester before confirming. The two new alert roles should be created by Yuki. Existing alert roles are never adopted by name. Rename a conflicting manual role if needed. Rerun after a partial failure. Review skipped names manually. Existing channels, including insecure ones, are never automatically repaired or moved.
5. Use Discord’s role preview or a normal test account to check the voice matrix below. Do not sync restricted rooms with their parent category. Assign staff and tester roles manually. Remove Manage Channels after setup. Keep Manage Roles for alert buttons.
6. Run /onboard to publish or refresh the welcome and guidance panels. This posts publicly on confirmation. It edits only tracked panel IDs on repeat runs. Check /status and /yuki. Test /submit_ticket twice, support it from a second account via /poll, accept it in /queue and check /atlas. Verify a redeploy retains the same ticket.

## Voice access

| Section | Rooms | Access |
| --- | --- | --- |
| Community | Elevator Lounge, Shift 01, Shift 02, Shift 03 | Everyone, up to six in each Shift |
| Idea Factory | Brainstorm Lab | Everyone, up to ten |
| Live Development | Alpha Playtest | Alpha Tester, Founder, Moderator, up to six |
| Management | Management Meeting, Contract Review | Founder and Moderator |

Discord owners and administrators bypass channel restrictions. Management text stays owner, administrators and Yuki only. Nobody can self-assign staff or tester roles through Yuki. Voice setup never joins, listens to or records calls.

## Optional Railway settings

Enable corresponding privileged intents under Discord Developer Portal → Bot before turning on listener or join settings. Unauthorized intents can prevent login. Remove the affected variable or set it to 0 and redeploy to recover.

| Variable | Effect |
| --- | --- |
| YUKI_WELCOME=1 | Needs Server Members Intent. Greets humans joining after the welcome panel is registered. |
| YUKI_LISTEN=1 | Needs Message Content Intent. After /onboard, six submission rooms use local text rules and talk-to-yuki uses public AI replies when configured. |
| ATLAS_DAILY=1 | Once per UTC date send the owner a private priority report. First attempt on startup, then check every 15 minutes. Allow DMs. |
| AI_URL | Trusted HTTPS endpoint including the full chat completions route |
| AI_KEY | Provider bearer key stored only in Railway |
| AI_MODEL | Model ID supporting messages and max_tokens |
| AI_DAILY_LIMIT | Shared daily request ceiling in UTC. Default 50. Failed requests count. Set 0 to disable. Set a provider spend cap separately. |

Automatic capture applies to suggestions, enemy-ideas, location-ideas, contract-ideas, modifier-ideas and bug-reports only. It ignores bots, webhooks, attachments, other channels and messages outside 3 words to 250 characters. Suggestions need a cue such as “add” or “what if”. One message per person per 10 seconds across the listener. Use /submit_ticket for guaranteed manual submission. Auto-detection is heuristic and can miss or misclassify messages. Similarity hints never silently merge distinct ideas.

## Command guide

- /yuki and /status show help and owner diagnostics. /alerts lets people toggle Game Updates and Playtest Alerts with persistent buttons. No automatic game access.
- /ask sends a private chat question and up to three recent exchanges to your configured AI provider. /forget clears local chat context. Public chat has no private context. /plan drafts an elevator contract from an owner-written prompt.
- /submit_ticket and /my_tickets let members file feedback and see progress. /poll posts an owner-written public summary after preview, once per pending ticket. One vote per user, including the submitter. Votes close when reviewed.
- /queue and /decide control acceptance. /atlas ranks the top eight open tickets by unique votes plus three points for bugs. Accepted work gets a backlog entry automatically, even without AI.
- /task ticket:1 action:show previews the job. Use draft with a sanitised summary for AI planning. Set building, testing, released or backlog manually. These are tracking labels. /brief exports a Markdown handoff. Treat player reports and model output as untrusted, review before passing to any developer tool.

## Data and verification

Before inviting the public, publish a privacy notice identifying your processor, collection channels and retention. Use a provider permitted for the data. /ask, talk-to-yuki, /plan and draft can send text externally. The bot does not automatically send feedback to the provider. Private context expires after 24 hours and is cleaned periodically. SQLite keeps tickets, IDs, votes and briefs until owner deletion. Discord posts, backups and provider logs are separate. Handle data removal requests manually, including associated votes, polls and briefs. No automatic moderation. Start with a private test group.

Python 3.12. Install requirements.txt. Run `python logic.py` and `python -m unittest -v`. The mock suite does not use live credentials. If needed revert the code release to v2 without deleting the database. Discord rooms and published panels persist independently.
