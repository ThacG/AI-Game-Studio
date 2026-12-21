# V10 Discord commands

[Phone setup and permissions](README.md) · Brackets indicate optional fields. Run /access to check your role.

## Yuki · 71 

| Command | Purpose |
| --- | --- |
| `/access [role]` | Check your own bot permissions, assigned roles and room setup |
| `/arcade` | Collect GG, retry cosmetic roles and open Contract Chaos |
| `/raid` | View weekly team damage, your contribution and rewards |
| `/achievements [member]` | Check employee level, badges and progress |
| `/add member` | Ticket • Add a member |
| `/ai_model bot model` | Founder • Switch one bot's OpenAI model without resetting its allowance |
| `/alerts` | Pick updates and playtest notifications |
| `/announcement title text` | Founder • Send an announcement draft for approval |
| `/ask question` | Private AI chat • sent to the studio AI provider • 24h memory • no personal data |
| `/assign member` | Ticket • Assign a member |
| `/award member kind reference` | Founder • Award a badge for a verified contribution once per reference |
| `/backup_now` | Founder • Save a private verified SQLite backup and server layout on the volume |
| `/bind_reward role [confirm]` | Founder • Bind an existing safe cosmetic rank or Inventor role |
| `/budget [action]` | Founder • Check estimated spend or pause and resume OpenAI calls |
| `/budget_approve bot` | Founder • Allow the last held request once, up to $0.20. Retry it within five minutes of submission. |
| `/budget_start usd expires` | Founder • Preview an allowance for the current grant. No automatic renewal. |
| `/claim` | Ticket • Claim in the current support room |
| `/close` | Ticket • Close in the current support room |
| `/close_request` | Staff • Invite the requester to close the case or follow up |
| `/connect_studio [confirm] [public_boards]` | Founder • Link private departments and activate live boards after /setup_server |
| `/contributions` | See your personal contribution history |
| `/decide ticket decision` | Founder • Accept into the backlog or decline by ticket number |
| `/delete [confirm]` | Founder • Permanently remove a closed ticket and notes |
| `/draft_reply summary` | Staff • Private AI draft from your anonymous summary only |
| `/escalate` | Ticket • Escalate in the current support room |
| `/forget` | Erase your saved Yuki chat memory from this bot |
| `/greeting_preview [event]` | Founder • Privately preview Yuki's welcome or farewell GIF |
| `/handoff_bug text` | Ticket • Handoff Bug • Only send an anonymous summary |
| `/kb [topic]` | Browse answers to common support questions |
| `/leaderboard` | Top employee XP totals |
| `/my_tickets` | See your latest ten supported ideas and their progress |
| `/new [category]` | Open a private ticket with the right staff team |
| `/notifications updates [public_credit]` | Choose feedback DMs and optional public contributor credit |
| `/onboard` | Founder • Refresh roles, guides and team, then link the welcome channel |
| `/patch_notes version tickets [ai]` | Founder • Create a release draft from published summaries of released tickets |
| `/pause` | Ticket • Pause in the current support room |
| `/poll ticket summary` | Founder • Preview a public vote using only your summary |
| `/priority level` | Staff • Change urgency |
| `/profile [member]` | Check employee level, badges and progress |
| `/public_summary ticket text` | Founder • Give an accepted ticket a safe release summary without posting it |
| `/queue [state]` | Founder • Browse tickets by support and review them with buttons |
| `/rank [member]` | Check employee level, badges and progress |
| `/rate stars` | Review a closed support ticket |
| `/remove member` | Ticket • Remove a member |
| `/rename text` | Ticket • Rename |
| `/reopen` | Ticket • Reopen in the current support room |
| `/reply text` | Ticket • Reply |
| `/request_info text` | Ticket • Request Info |
| `/restore_preview [number]` | Founder • Compare the saved structure with Discord without changing it |
| `/resume` | Ticket • Resume in the current support room |
| `/setup_server` | Founder • Preview and create missing categories, channels and roles |
| `/setup_v9 [moderator] [support_staff] [confirm]` | Founder • Preview and bind support and moderation roles for the dashboard. |
| `/setup_v8 [moderator] [support_staff] [confirm]` | Founder • Configure support and moderation after /setup_server. The V7 command remains an alias. |
| `/setup_v7 [moderator] [support_staff] [confirm]` | Founder • Preview support, ticket staff, moderation channels and cosmetic ranks |
| `/staff_note text` | Ticket • Staff Note |
| `/status` | Founder • Check optional features and command availability |
| `/submit_ticket kind description` | Send an idea or bug privately to the founders. No personal details. |
| `/summarize notes` | Support • Turn redacted notes into a handoff for human review |
| `/support` | Get help privately or report a problem |
| `/support_list` | Your private support requests |
| `/support_queue [page]` | Staff • List accessible cases |
| `/ticket_health` | Staff • Validate panel, staff routes and ticket configuration |
| `/ticket_help` | Ticket commands and privacy |
| `/ticket_info` | Ticket • Ticket Info in the current support room |
| `/ticket_notes` | Ticket • Ticket Notes in the current support room |
| `/ticket_settings [limit] [cooldown] [idle_hours] [retention_days] [confirm]` | Founder • Configure per-user limits, inactivity and channel retention |
| `/transcript` | Ticket • Transcript in the current support room |
| `/translate language text` | Support • Translate an anonymous draft, privately |
| `/trending` | Open ideas ranked by net support |
| `/unclaim` | Ticket • Unclaim in the current support room |
| `/yuki` | See how to submit an idea or report a bug |

## Isla · 48 

| Command | Purpose |
| --- | --- |
| `/appeals` | Open appeal tickets for the moderation team |
| `/automod mode [confirm]` | Founder • Off, alerts only, or enforce deterministic spam filters |
| `/ban member reason` | Founder review • Ban a member with a reason |
| `/case number` | Inspect the original reason, actor and case status |
| `/cases [page]` | Browse all moderation actions |
| `/clean channel amount [member] [confirm]` | Preview then confirm removal from the most recent messages. Skips pins. |
| `/clearnotes member [confirm]` | Founder • Remove all notes on one account |
| `/deafen member reason` | Staff • Deafen a member with a reason |
| `/delnote number` | Remove your note by number |
| `/delwarn number` | Founder • Revoke a warning while retaining the case record |
| `/diagnose` | Review Isla's effective settings and missing permissions |
| `/duration member minutes reason` | Restrict a member in minutes • over ten requires founder review |
| `/editnote number text` | Amend your own moderation note |
| `/filter [action] [phrase]` | Founder • List, add or remove literal words or domains |
| `/history member [page]` | Review member history |
| `/ignore [member] [channel] [role]` | Founder • Toggle one channel, role or member exemption for local filters |
| `/ignored` | Review exemptions |
| `/isla` | Moderation console and command guide |
| `/kick member reason` | Founder review • Kick a member with a reason |
| `/lock channel` | Adjust the @everyone write permission in a watched public channel |
| `/lockdown [confirm]` | Founder • Lock monitored public rooms or restore saved overwrites |
| `/members role [page]` | List cached role members |
| `/moderations [page]` | Current member timeouts |
| `/modlogs member [page]` | Review member modlogs |
| `/modstats` | Case totals per moderator |
| `/mute member minutes reason` | Restrict a member in minutes • over ten requires founder review |
| `/native_filters [action] [confirm]` | Founder • Configure Discord's own mention-spam and spam blockers |
| `/note member body` | Record a confidential staff note |
| `/notes member` | Read recent private staff notes |
| `/purge channel amount [member] [confirm]` | Preview then confirm removal from the most recent messages. Skips pins. |
| `/reason number text` | Founder • Amend a reason and retain the original |
| `/review_context summary [complex_case]` | Founder • Request a private advisory review of a redacted incident summary |
| `/rolepersist member role enabled` | Founder • Keep a cosmetic role on rejoin, or cancel persistence without removing it |
| `/roles_due` | List scheduled role IDs and expiry timestamps, zero means persistent |
| `/slowmode channel seconds` | Set public channel slowmode, zero to remove |
| `/softban member reason` | Founder review • Softban deletes 24h of messages and attempts to unban immediately |
| `/star channel message_id` | Inspect star reactions on a watched public message |
| `/temprole member role minutes` | Founder • Timed cosmetic role in minutes |
| `/timeout member minutes reason` | Restrict a member in minutes • over ten requires founder review |
| `/unban user_id reason` | Founder • Request a ban reversal by Discord user ID |
| `/undeafen member reason` | Staff • Undeafen a member with a reason |
| `/unlock channel` | Adjust the @everyone write permission in a watched public channel |
| `/unlockdown [confirm]` | Founder • Lock monitored public rooms or restore saved overwrites |
| `/unmute member reason` | Staff • Unmute a member with a reason |
| `/untimeout member reason` | Staff • Untimeout a member with a reason |
| `/userinfo member` | Check account age, join date and role |
| `/warn member reason` | Staff • Warn a member with a reason |
| `/warnings member [page]` | Review member warnings |

## Atlas · 20 

| Command | Purpose |
| --- | --- |
| `/approval number` | Founder • Review a single moderation or publication request |
| `/atlas` | Founder • View Atlas priorities and open work |
| `/brief ticket` | Founder • Download a Markdown task for review before handing it to Codex |
| `/control` | Founder • Studio control panel and decisions |
| `/crew ticket` | Founder • Check specialist work and recorded QA on one ticket |
| `/develop ticket part instruction [line] [depth] [confirm]` | Founder • Preview or queue one focused Nova edit and an Echo review |
| `/emergency action [confirm]` | Founder • Pause bot automation and budget. Native Discord rules stay independent |
| `/forget_rule number` | Founder • Remove one studio rule from future requests |
| `/game_pr ticket brief [confirm]` | Founder • Create a game branch and draft PR with only your approved Markdown brief |
| `/handoff ticket desk note` | Founder • Pass an instruction to an assigned desk and Sage’s permanent journal |
| `/memory [page]` | Founder • Review shared studio memory |
| `/patch number [action] [confirm]` | Founder • Inspect diff, retry, open a PR, verify checks or approve a tested merge |
| `/plan brief [depth]` | Founder only • Send your own sanitised brief to configured AI |
| `/proposal ticket` | Founder • Review an accepted ticket, assign work or clear an observed build |
| `/remember rule [scope]` | Founder • Save a short non-sensitive design rule for future AI advice |
| `/route bot task [depth]` | Founder • Preview an OpenAI route for free |
| `/simulate [scenario] [resume]` | Founder • Practise a failed QA cycle with no live changes or model costs |
| `/studio [page]` | Founder • Review studio assignments, decisions and estimated spend |
| `/studio_setting setting enabled` | Founder • Toggle weekly votes, chat XP or automatic backup |
| `/task ticket [action] [summary]` | Founder • Track an accepted job or generate a brief from your own safe summary |

## Nova · 3 

| Command | Purpose |
| --- | --- |
| `/nova [ticket]` | Founder • Open Engineering for an accepted ticket, or show the latest |
| `/nova_ask question [ticket] [depth] [share]` | Founder • Send your own sanitised question to Nova’s optional AI provider |
| `/nova_build ticket build changes` | Founder • Register a new revision for Echo and set Atlas’s task to testing |

## Mira · 3 

| Command | Purpose |
| --- | --- |
| `/mira [ticket]` | Founder • Open Art direction for an accepted ticket, or show the latest |
| `/mira_ask question [ticket] [depth] [share]` | Founder • Send your own sanitised question to Mira’s optional AI provider |
| `/mira_design ticket asset palette concept [stage]` | Founder • Save or replace this ticket’s art direction and preview the asset manifest |

## Echo · 3 

| Command | Purpose |
| --- | --- |
| `/echo [ticket]` | Founder • Open Quality assurance for an accepted ticket, or show the latest |
| `/echo_ask question [ticket] [depth] [share]` | Founder • Send your own sanitised question to Echo’s optional AI provider |
| `/echo_check ticket build scenario outcome evidence` | Founder • Record or update a manual QA result on Nova’s current build |

## Sage · 8 

| Command | Purpose |
| --- | --- |
| `/sage` | Founder • See real ticket counts and manually logged playtest rates |
| `/sage_ask question [ticket] [depth] [share]` | Founder • Send your own sanitised question to Sage’s optional AI provider |
| `/sage_batches` | Founder • Review the latest ten manual playtest batches |
| `/sage_close` | Founder • Summarise the oldest open session now. Uses Luna when enabled. |
| `/sage_journal` | Founder • Download all closed sessions in one Markdown document |
| `/sage_log batch started completed extracted` | Founder • Log a unique batch of playtest runs, without player identifiers |
| `/sage_note decision` | Founder • Include a non-sensitive decision in the next session summary |
| `/sage_remove batch confirm` | Founder • Remove a mistaken manual batch by its exact label |
