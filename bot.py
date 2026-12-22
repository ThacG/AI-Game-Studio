"""Yuki • private ticket reviews and opt-in Discord server provisioning."""

import sys, arcade
import studio, service, community, founder, v7core
import social
import os
import unicodedata
from typing import Literal

import discord
from discord import app_commands
from logic import connect, submit, review

guild = discord.Object(id=int(os.environ["GUILD_ID"]))
owner = int(os.environ["OWNER_ID"])
db = connect(os.getenv("DB_PATH", "relay.db"))
BLUE, GREEN, GOLD, RED = 0x547DFF, 0x28A780, 0xE19B35, 0xDB576B
STATUS = {
    "pending": ("🕒 Awaiting review", GOLD),
    "accepted": ("✅ In the backlog", GREEN),
    "declined": ("⛔ Declined", RED),
}
ROLES = {
    "Founder": 0xF5B642,
    "AI Developer": 0x789AFF,
    "Moderator": 0x25B9AD,
    "Alpha Tester": 0xB185EE,
    "Founding Employee": 0xF17A50,
    "Creative Employee": 0xE383B7,
    "Inventor": 0x68BB78,
    "Employee": 0x98A9BE,
}
INFO, COMMUNITY, IDEAS, LIVE, PRIVATE = (
    "📢 INFORMATION",
    "💬 COMMUNITY",
    "💡 IDEA FACTORY",
    "🛠️ LIVE DEVELOPMENT",
    "🔒 MANAGEMENT",
)
LAYOUT = {
    "🎮 CONTRACT CHAOS": "🎮・arcade 🏆・leaderboards 🎖️・achievements 🛒・gg-shop 📅・daily-contracts 🌟・hall-of-fame",
    social.DEPT: "❄️・community-management 🧭・project-management 🛠・programming 🎨・art-and-design 🧪・quality-assurance 📈・analytics",
    INFO: "👋・welcome 📖・about-us 🎭・roles 🏅・employee-ranks 📜・rules 📢・announcements 📰・patch-notes ❓・faq 🤖・meet-the-developers",
    COMMUNITY: "💬・general 🎮・game-discussion 📸・media 😂・memes 🤝・looking-for-group 🤖・talk-to-yuki",
    IDEAS: "💡・suggestions 👹・enemy-ideas 🌍・location-ideas 📋・contract-ideas 🌪️・modifier-ideas 🗳️・community-voting 🐛・bug-reports",
    LIVE: "🔨・currently-building 🎨・concept-art 📊・development-progress 🧪・testing-previews 🗺️・roadmap ✅・implemented-ideas",
    PRIVATE: "🏢・studio-hq 💬・studio-discussion 📚・session-logs 📥・approval-requests 📋・development-queue 🚨・critical-bugs 💰・ai-expenses 📊・daily-reports 📦・deployment-history ⚙️・bot-controls 📝・system-logs",
}
HINTS = {
    "about-us": "Start here • How to play, meet the team and share your first idea.",
    "welcome": "Shift arrivals and departures • Choose your alerts in roles.",
    "talk-to-yuki": "Use /yuki to see available commands. Please leave out personal information.",
    "bug-reports": "Use /submit_ticket with bug. Include what happened and what you expected.",
    "development-queue": "Use /queue for private ticket reviews.",
}
lock = service.lock


class Client(discord.Client):
    async def setup_hook(self):
        studio.start(self)
        if os.getenv("STUDIO_BRIDGE_SECRET"):
            try:
                import web_portal

                await web_portal.start(sys.modules[__name__])
            except Exception as exc:
                print("Web bridge disabled", type(exc).__name__, flush=True)
        self.add_view(service.Panel())
        self.add_view(service.Controls())
        self.add_view(service.ClosedActions())
        await tree.sync(guild=guild)

    async def on_ready(self):
        v7core.spawn(self, service.upkeep)
        social.ready(self, "yuki", db, guild.id, owner)
        print("StudioRelay online • Yuki 11.0", flush=True)


intents = discord.Intents.none()
intents.guilds = True
intents.guild_messages = True
intents.message_content = os.getenv("YUKI_LISTEN") == "1" or social.enabled() or os.getenv("YUKI_XP") == "1"
intents.members = os.getenv("YUKI_WELCOME") == "1"
client = Client(intents=intents, allowed_mentions=discord.AllowedMentions.none())
tree = app_commands.CommandTree(client)


def clean(text):
    return discord.utils.escape_markdown(discord.utils.escape_mentions(text))


def card(title, body, colour=BLUE):
    e = discord.Embed(title=title, description=body, colour=colour)
    if client.user:
        e.set_author(name="Yuki  •  Idea Factory", icon_url=client.user.display_avatar.url)
    e.set_footer(text="You Asked For This!   •   Private reply")
    return e


async def reply(i, embed, view=None):
    opts = {"embed": embed, "ephemeral": True}
    if view is not None:
        opts["view"] = view
    if i.response.is_done():
        return await i.followup.send(**opts)
    return await i.response.send_message(**opts)


def authorised(i):
    return i.guild_id == guild.id and v7core.privileged(i.user, owner)


async def denied(i):
    await reply(i, card("🔒 Founder only", "Use `/submit_ticket` to send an idea or bug.", GOLD))


@tree.command(guild=guild, description="See how to submit an idea or report a bug")
async def yuki(i: discord.Interaction):
    e = card("👋 Welcome aboard", "I’m Yuki. Send me one idea at a time. Leave out personal details.")
    e.add_field(
        name="💡 Suggest something",
        value="Use `/submit_ticket` and choose a kind.\nTry **enemy** · A microwave that hunts by sound.",
        inline=False,
    )
    e.add_field(
        name="🐛 Report a bug",
        value="Choose **bug**. Tell me what you did, what happened and what you expected.",
        inline=False,
    )
    e.add_field(
        name="❄️ Yuki 11.0",
        value="`/ask` Private AI chat · `/forget` Clear memory\n`/my_tickets` Your votes and requests · `/alerts` Notification roles\n`!yuki help` Public tips · **roles** Alert buttons",
        inline=False,
    )
    e.add_field(
        name="🎫 Help centre",
        value="/support · /new · /support_list · /ticket_help\n/arcade · /raid · /rank · /leaderboard · /trending · /notifications",
        inline=False,
    )
    if authorised(i):
        e.add_field(
            name="📌 Studio",
            value="`/onboard` Publish panels · `/status` Settings · `/budget` AI costs\n`/poll` Publish a vote · `/studio` Live assignments\n`/connect_studio` Link departments · `/greeting_preview` Test animations",
            inline=False,
        )
        e.add_field(
            name="🔑 Founder tools",
            value="`/queue` Review tickets\n`/decide` Decide by ID\n`/setup_server` Preview server layout\n/setup_v9 • Support and moderation · /control • Founder desk",
            inline=False,
        )
    await reply(i, e)


def ticket_card(num, kind, text, state, n):
    label, colour = STATUS[state]
    e = card(f"#{num:04}  ·  {kind.title()}", clean(text), colour)
    e.add_field(name="Review", value=label)
    e.add_field(name="Support", value=f"{n} {'person' if n == 1 else 'people'}")
    return e


@tree.command(guild=guild, description="Send an idea or bug privately to the founders. No personal details.")
@app_commands.checks.cooldown(3, 60)
async def submit_ticket(
    i: discord.Interaction,
    kind: Literal["idea", "bug", "enemy", "location", "modifier", "objective"],
    description: app_commands.Range[str, 1, 250],
):
    try:
        num, state, n = submit(db, kind, description, i.user.id)
    except ValueError:
        return await reply(
            i, card("Missing description", "Enter a short idea in 250 characters or fewer.", GOLD)
        )
    e = ticket_card(num, kind, description, state, n)
    e.add_field(
        name="📌 Saved",
        value="Identical submissions share a ticket. Each player counts once.",
        inline=False,
    )
    await reply(i, e)


def decide_ticket(num, state, actor):
    if not review(db, num, state, actor, owner):
        return card("Already reviewed or missing", "Open `/queue` to see current tickets.", GOLD)
    kind, body = db.execute("SELECT kind,body FROM tickets WHERE id=?", (num,)).fetchone()
    return card(f"{STATUS[state][0]}  ·  #{num:04}", f"**{kind.title()}**\n{clean(body)}", STATUS[state][1])


class QueueView(discord.ui.View):
    def __init__(self, state, offset=0):
        super().__init__(timeout=600)
        self.state, self.offset = state, offset
        self.num = None

    def render(self, note=""):
        count = db.execute("SELECT COUNT(*) FROM tickets WHERE state=?", (self.state,)).fetchone()[0]
        if not count:
            return card("📭 Queue clear", note + "No tickets in this list.", GREEN), None
        self.offset = min(max(self.offset, 0), count - 1)
        num, kind, body, n = db.execute(
            """SELECT id,kind,body,count(voter) AS n FROM tickets
            LEFT JOIN votes ON ticket=id WHERE state=? GROUP BY id ORDER BY n DESC,id LIMIT 1 OFFSET ?""",
            (self.state, self.offset),
        ).fetchone()
        self.num = num
        e = ticket_card(num, kind, body, self.state, n)
        if note:
            e.add_field(name="Last action", value=note.strip(), inline=False)
        similar = studio.related(db, num, kind, body)
        if similar:
            e.add_field(name="Similar tickets • check before accepting", value=similar, inline=False)
        e.set_footer(text=f"Ticket {self.offset+1} of {count}  •  Most supported first  •  Private")
        self.prev.disabled, self.next_page.disabled = self.offset == 0, self.offset == count - 1
        if self.state != "pending":
            self.remove_item(self.accept)
            self.remove_item(self.decline)
        return e, self

    async def interaction_check(self, i):
        if authorised(i):
            return True
        await denied(i)
        return False

    async def change(self, i, step=0, state=None):
        note = ""
        if state:
            note = decide_ticket(self.num, state, i.user).title + "\n"
        # Fresh view per page binds each decision to the displayed ticket.
        e, view = QueueView(self.state, self.offset + step).render(note)
        self.stop()
        await i.response.edit_message(embed=e, view=view)

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def accept(self, i, button):
        await self.change(i, state="accepted")

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger)
    async def decline(self, i, button):
        await self.change(i, state="declined")

    @discord.ui.button(label="‹ Previous", row=1)
    async def prev(self, i, button):
        await self.change(i, -1)

    @discord.ui.button(label="Next ›", row=1)
    async def next_page(self, i, button):
        await self.change(i, 1)


@tree.command(guild=guild, description="Founder • Browse tickets by support and review them with buttons")
async def queue(i: discord.Interaction, state: Literal["pending", "accepted", "declined"] = "pending"):
    if not authorised(i):
        return await denied(i)
    await reply(i, *QueueView(state).render())


@tree.command(guild=guild, description="Founder • Accept into the backlog or decline by ticket number")
async def decide(
    i: discord.Interaction,
    ticket: app_commands.Range[int, 1, 999999999],
    decision: Literal["accepted", "declined"],
):
    if not authorised(i):
        return await denied(i)
    await reply(i, decide_ticket(ticket, decision, i.user))


def key(name):
    return "".join(c for c in unicodedata.normalize("NFKC", name).casefold() if c.isalnum())


VOICE = {
    COMMUNITY: {"☕ Elevator Lounge": 0, "🛗 Shift 01": 6, "🛗 Shift 02": 6, "🛗 Shift 03": 6},
    IDEAS: {"💭 Brainstorm Lab": 10},
    LIVE: {"🧪 Alpha Playtest": 6},
    PRIVATE: {"🔐 Management Meeting": 0, "📋 Contract Review": 0},
}
STAFF = ("Founder", "Moderator")
TESTERS = (*STAFF, "Alpha Tester")
ALERTS = ("Game Updates", "Playtest Alerts")
ROLES.update(
    {
        name: 0x8855FF if k == "violet" else 0xFFBB22 if k == "gold" else 0x379CF9
        for k, name in arcade.ROLES.items()
    }
)
ROLES.update({"Game Updates": 0x78BBC9, "Playtest Alerts": 0xBB96EF})
RANK_KEYS = {name: "rank:" + str(level) for level, name in v7core.LEVELS.items()}
for name in RANK_KEYS:
    ROLES.setdefault(name, 0x98A9BE)
ROLES["Support Staff"] = 0x56BDB3
V7_SECTIONS = {title: group for group, title, _ in service.SECTIONS}
voice_names = {n: limit for group in VOICE.values() for n, limit in group.items()}


def audience(title):
    return STAFF if title in (PRIVATE, social.DEPT) else TESTERS if title == LIVE else ()


def match(roles, name):
    return [r for r in roles if not r.managed and r.name == name]


async def inventory(g):
    roles, channels = await g.fetch_roles(), await g.fetch_channels()
    missing = [r for r in ROLES if not match(roles, r)]
    cats = {key(c.name): c for c in channels if c.type == discord.ChannelType.category}
    used = {key(c.name): c for c in channels if c.type != discord.ChannelType.category}
    jobs, skipped = [], []
    rename = None
    info = cats.get(key(INFO))
    legacy = [
        c
        for c in channels
        if info
        and c.type == discord.ChannelType.text
        and c.category_id == info.id
        and key(c.name) == key("about-doubleg")
    ]
    if legacy and key("about-us") not in used:
        used[key("about-us")] = legacy[0]
        if len(legacy) == 1:
            rename = legacy[0]
        else:
            skipped.append("Multiple about-doubleg channels. Rename one to about-us manually.")
    for title, names in LAYOUT.items():
        cat = cats.get(key(title))
        todo = []
        for name in [*names.split(), *VOICE.get(title, {})]:
            existing = used.get(key(name))
            if existing is None:
                todo.append(name)
            elif name in voice_names:
                if (
                    not cat
                    or existing.category_id != cat.id
                    or existing.type != discord.ChannelType.voice
                    or audience(title)
                    and not safe_voice(g, existing, title, roles)
                ):
                    skipped.append(name)
            elif (
                not cat
                or existing.category_id != cat.id
                or existing.type != discord.ChannelType.text
                or title in (PRIVATE, social.DEPT)
                and (
                    existing.overwrites_for(g.default_role).view_channel is not False
                    or any(
                        perm.view_channel
                        for target, perm in existing.overwrites.items()
                        if target.id not in (g.me.id, g.owner_id)
                        and not v7core.founder_grant(g, target)
                        and not social.known(db, target.id)
                    )
                )
            ):
                skipped.append(name)
        if todo:
            jobs.append((title, cat, todo))
    # Only trust saved IDs for helpdesk channels, including renamed rooms.
    by_id = {c.id: c for c in channels}
    for group, title, names in service.SECTIONS:
        cat = by_id.get(int(v7core.get(db, "category:" + group, 0)))
        if (cat is None and key(title) in cats) or (cat and cat.type != discord.ChannelType.category):
            skipped.append(title)
            continue
        todo = []
        for name in names:
            existing = by_id.get(int(v7core.get(db, "room:" + name, 0)))
            if existing is None and key(name) not in used:
                todo.append(name)
            elif (
                not existing
                or not cat
                or existing.type != discord.ChannelType.text
                or existing.category_id != cat.id
                or existing.name != name
            ):
                skipped.append(name)
        if todo or cat is None:
            jobs.append((title, cat, todo))
    # Bind grants to the exact role IDs in the reviewed preview.
    grants = {name: tuple(r.id for r in match(roles, name)) for name in TESTERS}
    return missing, jobs, skipped, grants, rename


def safe_voice(g, ch, title, roles):
    expected = {r.id for r in roles if not r.managed and r.name in audience(title)}
    everyone = ch.overwrites_for(g.default_role)
    allowed = {t.id for t, p in ch.overwrites.items() if p.view_channel or p.connect}
    return (
        everyone.view_channel is False
        and everyone.connect is False
        and allowed == expected
        and len(expected) == len(audience(title))
        and all(p.view_channel and p.connect for t, p in ch.overwrites.items() if t.id in expected)
    )


def voice_rules(g, title, roles):
    restricted = audience(title)
    result = {
        g.default_role: discord.PermissionOverwrite(
            view_channel=not restricted, connect=not restricted, speak=not restricted
        )
    }
    for name in restricted:
        (role,) = match(roles, name)
        result[role] = discord.PermissionOverwrite(view_channel=True, connect=True, speak=True)
    return result


def rules(g, title):
    if title in V7_SECTIONS:
        return service.section_permissions(g, V7_SECTIONS[title])
    # Supply explicit permissions at creation, even for existing categories.
    everyone = discord.PermissionOverwrite()
    if title in (PRIVATE, social.DEPT):
        everyone.view_channel = False
    else:
        everyone.view_channel = True
        everyone.send_messages = title not in (INFO, LIVE, "🎮 CONTRACT CHAOS")
        if title in (INFO, LIVE, "🎮 CONTRACT CHAOS"):
            everyone.create_public_threads = False
            everyone.create_private_threads = False
            everyone.send_messages_in_threads = False
    permissions = {
        g.default_role: everyone,
        g.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
    }

    return v7core.grants(g, permissions) if title in (PRIVATE, social.DEPT) else permissions


def missing_perms(g, roles, jobs):
    needed = ["manage_roles"] if roles or jobs else []
    if jobs:
        needed += ["manage_channels", "view_channel", "send_messages"]
    if any(n in voice_names for _, _, names in jobs for n in names):
        needed += ["connect", "speak"]
    if any(t in V7_SECTIONS for t, _, _ in jobs):
        needed.append("read_message_history")
    if any(t in (INFO, LIVE) or t in V7_SECTIONS for t, _, _ in jobs):
        needed += ["create_public_threads", "create_private_threads", "send_messages_in_threads"]
    return [p.replace("_", " ").title() for p in needed if not getattr(g.me.guild_permissions, p)]


def preview(g, items):
    roles, jobs, skipped, grants, rename = items
    count = sum(len(names) for _, _, names in jobs)
    e = card(
        "🛗 Server setup  ·  Preview",
        f"**{len(roles)} roles  ·  {sum(c is None for _,c,_ in jobs)} categories  ·  {count} channels** to create\n"
        "New public channels are visible to everyone. Information, Live Development and Support Center are read-only for members. Private text rooms start with founders, administrators and Yuki. Run /setup_v9 to link staff and enable chat XP, then /onboard for guides.",
    )
    for title, _, names in jobs:
        e.add_field(
            name=title,
            value="  ·  ".join(n.split("・")[-1] for n in names) or "Private rooms open on demand.",
            inline=False,
        )
    e.add_field(
        name="🔊 Voice access",
        value="Public rooms include 3 six-player shifts. Management calls allow Founder and Moderator. Alpha Playtest also allows Alpha Tester. Server owners and admins always have access. Check existing members of these roles before confirming.",
        inline=False,
    )
    if roles:
        e.add_field(
            name="Roles to create",
            value=" · ".join(roles) + "\nNo server-wide permissions or automatic assignments.",
            inline=False,
        )
    if skipped:
        e.add_field(
            name="⚠ Check existing matches manually",
            value=", ".join(skipped)[:1000] + "\nVisibility and location unchanged.",
            inline=False,
        )
    needed = missing_perms(g, roles, jobs)
    if rename:
        e.add_field(
            name="Rename channel", value=f"<#{rename.id}> → 📖・about-us • Keep history and permissions."
        )
        if not g.me.guild_permissions.manage_channels and "Manage Channels" not in needed:
            needed.append("Manage Channels")
    if any(len(ids) > 1 for ids in grants.values()):
        needed.append("Resolve duplicate Founder, Moderator or Alpha Tester roles")
    if needed:
        e.add_field(
            name="Grant Yuki these server permissions, then retry",
            value=", ".join(needed),
            inline=False,
        )
    elif not (jobs or roles or rename):
        e.add_field(name="Nothing to create", value="Existing names were kept.")
    else:
        e.add_field(
            name="Confirm setup",
            value="Nothing gets deleted, moved or posted. Confirm within 3 minutes.",
            inline=False,
        )
    return e, bool((jobs or roles or rename) and not needed)


async def create_missing(g, items):
    roles, jobs, _, grants, rename = items
    current = list(await g.fetch_roles())
    if any(tuple(r.id for r in match(current, name)) != ids or len(ids) > 1 for name, ids in grants.items()):
        raise ValueError("Staff roles changed")
    reason = "Yuki setup confirmed by a founder"
    if rename:
        await rename.edit(name="📖・about-us", reason=reason)
    for name in roles:
        created = await g.create_role(
            name=name,
            permissions=discord.Permissions.none(),
            colour=discord.Colour(ROLES[name]),
            reason=reason,
        )
        current.append(created)
        for k, label in arcade.ROLES.items():
            if name == label:
                v7core.put(db, "medal:" + k, created.id)
        if name in RANK_KEYS:
            v7core.put(db, RANK_KEYS[name], created.id)
        if name == "Inventor":
            v7core.put(db, "inventor", created.id)
        if name in ALERTS:
            studio.save(db, "role:" + name, created.id)
    for title, cat, names in jobs:
        perms = rules(g, title)
        if cat is None:
            cat = await g.create_category(title, overwrites=perms, reason=reason)
            if title in V7_SECTIONS:
                group = V7_SECTIONS[title]
                v7core.put(db, "category:" + group, cat.id)
                if group == "cases":
                    v7core.put(db, "casecat:" + str(cat.id), 1)
        for name in names:
            if name in voice_names:
                await g.create_voice_channel(
                    name,
                    category=cat,
                    user_limit=voice_names[name],
                    overwrites=voice_rules(g, title, current),
                    reason=reason,
                )
                continue
            slug = name.split("・")[-1]
            topic = HINTS.get(slug)
            if not topic and title == IDEAS:
                topic = "Discuss ideas here. Use /submit_ticket to put one in Yuki’s review queue."
            channel = await g.create_text_channel(
                name, category=cat, overwrites=perms, topic=topic, reason=reason
            )
            if title in V7_SECTIONS:
                v7core.put(db, "room:" + name, channel.id)


def is_founder(i):
    return authorised(i) and i.guild is not None and i.guild.owner_id == owner


class Setup(discord.ui.View):
    def __init__(self, items):
        super().__init__(timeout=180)
        self.items = items

    async def interaction_check(self, i):
        if is_founder(i):
            return True
        await denied(i)
        return False

    @discord.ui.button(label="Create missing items", style=discord.ButtonStyle.primary)
    async def confirm(self, i, button):
        if lock.locked():
            return await reply(i, card("Setup is running", "Wait for Yuki’s completion card."))
        async with lock:
            self.stop()
            await i.response.edit_message(
                embed=card(
                    "🛠 Building the server", "This can take a few minutes. You can leave this screen."
                ),
                view=None,
            )
            try:
                items = await inventory(i.guild)
                if items != self.items or missing_perms(i.guild, *items[:2]):
                    e = card("Preview changed", "Run `/setup_server` again to check the latest layout.", GOLD)
                else:
                    await create_missing(i.guild, items)
                    roles, jobs, skipped, grants, rename = items
                    e = card(
                        "✅ Server setup complete",
                        f"Created **{len(roles)} roles** and **{sum(len(names) for _,_,names in jobs)} channels**.\n"
                        "Review staff membership. Run /setup_v9 with Moderator and Support Staff, repeat with confirm=True, then /onboard. Keep Yuki above reward roles.",
                        GREEN,
                    )
                    if rename:
                        e.add_field(
                            name="Renamed",
                            value=f"<#{rename.id}> • Run /onboard to refresh the website links.",
                        )
                    if skipped:
                        e.add_field(name="Review existing matches", value=", ".join(skipped)[:1000])
            except ValueError:
                e = card("Roles changed", "Run /setup_server again to refresh the preview.", GOLD)
            except discord.HTTPException as exc:
                e = card(
                    "Setup paused",
                    f"Discord error {exc.code}. Check role and category permissions. Run `/setup_server` to resume. Completed items stay in place.",
                    GOLD,
                )
            await i.edit_original_response(embed=e, view=None)

    @discord.ui.button(label="Cancel")
    async def cancel(self, i, button):
        self.stop()
        await i.response.edit_message(embed=card("Setup cancelled", "No changes made."), view=None)


@tree.command(guild=guild, description="Founder • Preview and create missing categories, channels and roles")
async def setup_server(i: discord.Interaction):
    if not is_founder(i):
        return await reply(
            i,
            card(
                "🔒 Founder required",
                "Ask a configured Founder or the server owner to run setup.",
                GOLD,
            ),
        )
    await i.response.defer(ephemeral=True, thinking=True)
    items = await inventory(i.guild)
    e, ready = preview(i.guild, items)
    await reply(i, e, Setup(items) if ready else None)


@tree.error
async def error(i, exc):
    if isinstance(exc, app_commands.CommandOnCooldown):
        return await reply(i, card("One moment", f"Try again in {int(exc.retry_after)+1} seconds.", GOLD))
    reason = getattr(exc, "original", exc)
    if isinstance(reason, ValueError):
        return await reply(i, card("Check this step", str(reason)[:500]))
    print("Command error", type(getattr(exc, "original", exc)).__name__, flush=True)
    await reply(i, card("Command unavailable", "Check permissions and Railway logs, then retry.", RED))


studio.register(sys.modules[__name__])
social.register(sys.modules[__name__])
service.register(sys.modules[__name__])
arcade.register(sys.modules[__name__])
community.register(sys.modules[__name__])
founder.recovery(sys.modules[__name__])

if __name__ == "__main__":
    client.run(os.environ["YUKI_TOKEN"])
