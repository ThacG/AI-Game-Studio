"""Yuki • private ticket reviews and opt-in Discord server provisioning."""

import asyncio
import os
import unicodedata
from typing import Literal

import aiohttp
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
    INFO: "👋・welcome 📜・rules 📢・announcements 📰・patch-notes ❓・faq 🤖・meet-the-developers",
    COMMUNITY: "💬・general 🎮・game-discussion 📸・media 😂・memes 🤝・looking-for-group 🤖・talk-to-yuki",
    IDEAS: "💡・suggestions 👹・enemy-ideas 🌍・location-ideas 📋・contract-ideas 🌪️・modifier-ideas 🗳️・community-voting 🐛・bug-reports",
    LIVE: "🔨・currently-building 🎨・concept-art 📊・development-progress 🧪・testing-previews 🗺️・roadmap ✅・implemented-ideas",
    PRIVATE: "📥・approval-requests 📋・development-queue 🚨・critical-bugs 💰・ai-expenses 📊・daily-reports 📦・deployment-history ⚙️・bot-controls 📝・system-logs",
}
HINTS = {
    "welcome": "Welcome aboard! Start with the rules, then introduce yourself in general.",
    "talk-to-yuki": "Use /yuki to see available commands. Yuki only responds to commands.",
    "bug-reports": "Use /submit_ticket with bug. Include what happened and what you expected.",
    "development-queue": "Use /queue for private ticket reviews.",
}
lock = asyncio.Lock()


class Client(discord.Client):
    async def setup_hook(self):
        await tree.sync(guild=guild)

    async def on_ready(self):
        print("StudioRelay online • Yuki 2", flush=True)


intents = discord.Intents.none()
intents.guilds = True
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
    return i.guild_id == guild.id and i.user.id == owner


async def denied(i):
    await reply(i, card("🔒 Owner only", "Use `/submit_ticket` to send an idea or bug.", GOLD))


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
    if authorised(i):
        e.add_field(
            name="🔑 Owner tools",
            value="`/queue` Review tickets\n`/decide` Decide by ID\n`/plan` Draft a contract\n`/setup_server` Preview server layout",
            inline=False,
        )
    await reply(i, e)


def ticket_card(num, kind, text, state, n):
    label, colour = STATUS[state]
    e = card(f"#{num:04}  ·  {kind.title()}", clean(text), colour)
    e.add_field(name="Review", value=label)
    e.add_field(name="Support", value=f"{n} {'person' if n == 1 else 'people'}")
    return e


@tree.command(
    guild=guild, description="Send an idea or bug privately to the owner. No personal details."
)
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
    return card(
        f"{STATUS[state][0]}  ·  #{num:04}", f"**{kind.title()}**\n{clean(body)}", STATUS[state][1]
    )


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
            """SELECT id,kind,body,count(*) AS n FROM tickets
            JOIN votes ON ticket=id WHERE state=? GROUP BY id ORDER BY n DESC,id LIMIT 1 OFFSET ?""",
            (self.state, self.offset),
        ).fetchone()
        self.num = num
        e = ticket_card(num, kind, body, self.state, n)
        if note:
            e.add_field(name="Last action", value=note.strip(), inline=False)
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
            note = decide_ticket(self.num, state, i.user.id).title + "\n"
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


@tree.command(guild=guild, description="Owner • Browse tickets by support and review them with buttons")
async def queue(i: discord.Interaction, state: Literal["pending", "accepted", "declined"] = "pending"):
    if not authorised(i):
        return await denied(i)
    await reply(i, *QueueView(state).render())


@tree.command(guild=guild, description="Owner • Accept into the backlog or decline by ticket number")
async def decide(
    i: discord.Interaction,
    ticket: app_commands.Range[int, 1, 999999999],
    decision: Literal["accepted", "declined"],
):
    if not authorised(i):
        return await denied(i)
    await reply(i, decide_ticket(ticket, decision, i.user.id))


@tree.command(guild=guild, description="Owner only • Send your own sanitised brief to configured AI")
@app_commands.checks.cooldown(2, 60)
async def plan(i: discord.Interaction, brief: app_commands.Range[str, 1, 500]):
    if not authorised(i):
        return await denied(i)
    url, key, model = [os.getenv(k, "") for k in ("AI_URL", "AI_KEY", "AI_MODEL")]
    if not (url.startswith("https://") and key and model):
        return await reply(
            i,
            card(
                "🛠 Planning is offline",
                "Configure AI_URL, AI_KEY and AI_MODEL on Railway. Ticket reviews still work.",
                GOLD,
            ),
        )
    await i.response.defer(ephemeral=True)
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "Design a Roblox co-op elevator contract for 1-6 players. Give objective, twist, solo fallback, counterplay and 3 playtests. Use short bold headings and a numbered test checklist. Under 150 words, no code.",
            },
            {"role": "user", "content": brief},
        ],
        "max_tokens": 500,
    }
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40)) as s:
            async with s.post(
                url, headers={"Authorization": "Bearer " + key}, json=payload, allow_redirects=False
            ) as r:
                r.raise_for_status()
                msg = (await r.json())["choices"][0]["message"]["content"]
                if not isinstance(msg, str) or not msg.strip():
                    raise ValueError
    except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, IndexError, TypeError, ValueError):
        return await reply(
            i, card("Planning unavailable", "Check provider settings, model and quota.", GOLD)
        )
    await reply(i, card("📋 Contract draft", msg[:3500]))


def key(name):
    return "".join(c for c in unicodedata.normalize("NFKC", name).casefold() if c.isalnum())


async def inventory(g):
    roles, channels = await g.fetch_roles(), await g.fetch_channels()
    present = {key(r.name) for r in roles if not r.managed}
    missing = [r for r in ROLES if key(r) not in present]
    cats = {key(c.name): c for c in channels if c.type == discord.ChannelType.category}
    used = {key(c.name): c for c in channels if c.type != discord.ChannelType.category}
    jobs, skipped = [], []
    for title, names in LAYOUT.items():
        cat = cats.get(key(title))
        todo = []
        for name in names.split():
            existing = used.get(key(name))
            if existing is None:
                todo.append(name)
            elif (
                not cat
                or existing.category_id != cat.id
                or title == PRIVATE
                and (
                    existing.overwrites_for(g.default_role).view_channel is not False
                    or any(
                        perm.view_channel
                        for target, perm in existing.overwrites.items()
                        if target.id not in (g.me.id, g.owner_id)
                    )
                )
            ):
                skipped.append(name)
        if todo:
            jobs.append((title, cat, todo))
    return missing, jobs, skipped


def rules(g, title):
    # Supply explicit permissions at creation, even for existing categories.
    everyone = discord.PermissionOverwrite()
    if title == PRIVATE:
        everyone.view_channel = False
    else:
        everyone.view_channel = True
        everyone.send_messages = title not in (INFO, LIVE)
        if title in (INFO, LIVE):
            everyone.create_public_threads = False
            everyone.create_private_threads = False
            everyone.send_messages_in_threads = False
    return {
        g.default_role: everyone,
        g.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
    }


def missing_perms(g, roles, jobs):
    needed = ["manage_roles"] if roles or jobs else []
    if jobs:
        needed += ["manage_channels", "view_channel", "send_messages"]
    if any(t in (INFO, LIVE) for t, _, _ in jobs):
        needed += ["create_public_threads", "create_private_threads", "send_messages_in_threads"]
    return [p.replace("_", " ").title() for p in needed if not getattr(g.me.guild_permissions, p)]


def preview(g, items):
    roles, jobs, skipped = items
    count = sum(len(names) for _, _, names in jobs)
    e = card(
        "🛗 Server setup  ·  Preview",
        f"**{len(roles)} roles  ·  {sum(c is None for _,c,_ in jobs)} categories  ·  {count} channels** to create\n"
        "New public channels are visible to everyone. Information and Live Development are read-only for members. Management is for the server owner, admins and Yuki.",
    )
    for title, _, names in jobs:
        e.add_field(name=title, value="  ·  ".join(n.split("・")[-1] for n in names), inline=False)
    if roles:
        e.add_field(
            name="Colour roles only",
            value=" · ".join(roles) + "\nNo permissions added or roles assigned.",
            inline=False,
        )
    if skipped:
        e.add_field(
            name="⚠ Check existing matches manually",
            value=", ".join(skipped) + "\nVisibility and location unchanged.",
            inline=False,
        )
    needed = missing_perms(g, roles, jobs)
    if needed:
        e.add_field(
            name="Grant Yuki these server permissions, then retry",
            value=", ".join(needed),
            inline=False,
        )
    elif not (jobs or roles):
        e.add_field(name="Nothing to create", value="Existing names were kept.")
    else:
        e.add_field(
            name="Existing items stay unchanged",
            value="Nothing gets deleted, moved or posted. Confirm within 3 minutes.",
            inline=False,
        )
    return e, bool((jobs or roles) and not needed)


async def create_missing(g, items):
    roles, jobs, _ = items
    reason = "Yuki setup confirmed by server owner"
    for name in roles:
        await g.create_role(
            name=name,
            permissions=discord.Permissions.none(),
            colour=discord.Colour(ROLES[name]),
            reason=reason,
        )
    for title, cat, names in jobs:
        perms = rules(g, title)
        if cat is None:
            cat = await g.create_category(title, overwrites=perms, reason=reason)
        for name in names:
            slug = name.split("・")[-1]
            topic = HINTS.get(slug)
            if not topic and title == IDEAS:
                topic = "Discuss ideas here. Use /submit_ticket to put one in Yuki’s review queue."
            await g.create_text_channel(
                name, category=cat, overwrites=perms, topic=topic, reason=reason
            )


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
                    e = card(
                        "Preview changed", "Run `/setup_server` again to check the latest layout.", GOLD
                    )
                else:
                    await create_missing(i.guild, items)
                    roles, jobs, skipped = items
                    e = card(
                        "✅ Server setup complete",
                        f"Created **{len(roles)} roles** and **{sum(len(names) for _,_,names in jobs)} channels**.\n"
                        "Review Management visibility, then remove Manage Roles and Manage Channels from Yuki. Try `/yuki`.",
                        GREEN,
                    )
                    if skipped:
                        e.add_field(name="Review existing matches", value=", ".join(skipped))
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


@tree.command(
    guild=guild, description="Server owner • Preview and create missing categories, channels and roles"
)
@app_commands.default_permissions(manage_guild=True)
async def setup_server(i: discord.Interaction):
    if not is_founder(i):
        return await reply(
            i,
            card(
                "🔒 Server owner required",
                "Only the server owner matching OWNER_ID can set up this server.",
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
        return await reply(
            i, card("One moment", f"Try again in {int(exc.retry_after)+1} seconds.", GOLD)
        )
    print("Command error", type(getattr(exc, "original", exc)).__name__, flush=True)
    await reply(i, card("Command unavailable", "Check permissions and Railway logs, then retry.", RED))


if __name__ == "__main__":
    client.run(os.environ["DISCORD_TOKEN"])
