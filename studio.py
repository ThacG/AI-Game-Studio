"""Discord features for a single studio. No credentials for Roblox or GitHub are needed."""

from contextlib import closing
import asyncio
import social, v7core
import os
import re
import time
from difflib import SequenceMatcher
from typing import Literal
import aiohttp
import ai_hub
import budget as controls
from ai_hub import configured
import discord
from discord import app_commands
from discord.ext import tasks
from logic import submit

PANELS = {
    **{
        slug: (title, body + "\nhttps://doubleg.cc/" + path)
        for slug, title, body, path in [
            (
                "arcade",
                "🛗 Contract Chaos",
                "Roll a shift, grab your targets and return to the lift. Bank or risk another floor. Use /arcade to sync rewards or /raid to check this week’s team boss. Enable sound to hear your crew.",
                "contracts",
            ),
            (
                "gg-shop",
                "🛒 GG Shop",
                "Spend verified GG on cosmetics. Never exchange GG for real money. Use /arcade to sync roles.",
                "hub",
            ),
            (
                "achievements",
                "🎖️ Achievements",
                "Clear floors to unlock your crew. Clear on three consecutive UTC days for On a Roll, or deal 10 weekly hits for Lift Defender. Chat XP stays separate.",
                "hub",
            ),
            (
                "daily-contracts",
                "📅 Daily contract",
                "Everyone gets the same starting crew, map and upgrades. Race friends in the Hub. Resets at midnight UTC.",
                "contracts",
            ),
            (
                "leaderboards",
                "🏆 Shift records",
                "Your best verified run counts. New competition every Monday UTC.",
                "hub",
            ),
            (
                "hall-of-fame",
                "🌟 Hall of fame",
                "Our weekly winner earns 2,000 GG. Ties go to the lowest Discord ID.",
                "hub",
            ),
        ]
    },
    "about-us": ("📖 About DoubleG Studio", ""),
    "employee-ranks": (
        "🏅 Employee ranks",
        "By default, chat in eligible public rooms to earn **5–10 XP once per minute** across the server. Even one letter earns 5 XP. Earn another point at 4, 8, 12, 16 and 20 letters. Repeats, commands, links and attachments earn nothing. The first level costs **100 XP**. Each level costs more and leftover XP carries over. There is no daily limit. Levels continue beyond 100. Elevator Legend is the final reward.\n\n"
        + "\n".join(
            f"**Level {level}** · {name} · {v7core.level_start(level):,} total XP"
            for level, name in v7core.LEVELS.items()
        )
        + "\n\nCheck your progress with `/rank` or see the top employees with `/leaderboard`. Ranks are cosmetic and grant no staff access.",
    ),
    "roles": (
        "🎭 Pick your notifications",
        "**Game Updates** • New contracts, floors and release notes.\n**Playtest Alerts** • Get notified when we need testers.\n\nTap a button to join, then tap again to leave. Neither role grants staff or private test access.",
    ),
    "rules": (
        "📜 Employee handbook",
        "**01** Be respectful. No harassment or discrimination.\n**02** No spam, scams, exploits or unsafe content.\n**03** Keep personal details, passwords and tokens out of Discord.\n**04** Use the right channels. Isla helps keep the server safe. Use /new for private reports or appeals. Eligible public chat earns rate-limited XP. Isla can copy deleted public posts and files to private moderation logs. Commands, badges and repeat posts earn none. Use /rank for levels. Staff can export tickets. Use /notifications for feedback DMs.\n\nSuggestions and votes store text and Discord IDs until removed by the owner. Ask a founder for deletion. AI chat may use an external provider.",
    ),
    "faq": (
        "❓ Frequently asked questions",
        "**Need private support?**\nYuki opens a private room with /new. For Isla’s moderation team, choose Report or Appeal. Track cases with /support_list.\n\n**How do I suggest a floor?**\nUse `/submit_ticket` and select location.\n\n**Where do I check progress?**\nUse `/my_tickets`. Acceptance puts an idea in the backlog. Release comes later.\n\n**Can I play solo?**\nSolo contracts and random blanks are planned. Watch announcements for availability.",
    ),
    "meet-the-developers": (
        "🧊 Meet the studio",
        "The team behind **You Asked For This!**\n\n❄️ **Yuki** • Community, support and votes.\n⚖️ **Isla** • Safety, cases and moderation.\n🧭 **Atlas** • Plans work and coordinates reviews.\n🛠️ **Nova** • Luau and game systems.\n🎨 **Mira** • Art direction, props and animation.\n🧪 **Echo** • Testing and bug reports.\n🌿 **Sage** • Playtest data and the studio journal.\n\n👑 **Thac and Mint** • Studio founders.\n\nUse `/submit_ticket` to pitch your next disaster.",
    ),
    "talk-to-yuki": (
        "❄️ Talk to Yuki",
        "Use `/ask` for a private reply. When chat is enabled, messages here can go to an external AI provider and replies here are public. Keep secrets out. Try `!yuki help` when chat is enabled. Replies can use recent public context for ten minutes. Private /ask keeps three exchanges for 24 hours. Use `/forget` to clear it.",
    ),
    "community-voting": (
        "🗳️ Community votes",
        "Choose Support or Oppose. Changing sides replaces your vote. Use /trending for results. Votes help prioritise work. A popular idea still needs review.",
    ),
}
FEEDS = {
    "suggestions": "idea",
    "enemy-ideas": "enemy",
    "location-ideas": "location",
    "contract-ideas": "objective",
    "modifier-ideas": "modifier",
    "bug-reports": "bug",
}
for slug in FEEDS:
    PANELS[slug] = (
        "💡 Idea Factory" if slug != "bug-reports" else "🐛 Bug desk",
        "When automatic collection is enabled, your posts here become private tickets with your Discord ID. One idea per message, up to 250 characters. Use `/submit_ticket` for private feedback. Use `/new` for support or moderation issues. Avoid personal information.",
    )
AI_LOCK = asyncio.Semaphore(2)
PUBLISH = asyncio.Lock()
last = {}


def migrate(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS config(k TEXT PRIMARY KEY,v TEXT);
    CREATE TABLE IF NOT EXISTS history(uid TEXT, at INTEGER, question TEXT, answer TEXT);
    CREATE TABLE IF NOT EXISTS jobs(ticket INTEGER PRIMARY KEY,stage TEXT DEFAULT 'backlog',brief TEXT);
    CREATE TABLE IF NOT EXISTS polls(ticket INTEGER PRIMARY KEY,msg TEXT UNIQUE);
    CREATE INDEX IF NOT EXISTS votes_by_user ON votes(voter);
    """)
    refresh(db)


def refresh(db):
    with db:
        db.execute("DELETE FROM history WHERE at<=?", (int(time.time()) - 86400,))


def save(db, k, v):
    with db:
        db.execute("INSERT OR REPLACE INTO config VALUES(?,?)", (k, str(v)))


def read(db, k):
    row = db.execute("SELECT v FROM config WHERE k=?", (k,)).fetchone()
    return row[0] if row else ""


def related(db, num, kind, body):
    out = []
    for tid, t in db.execute(
        "SELECT id,body FROM tickets WHERE kind=? AND id!=? ORDER BY id DESC LIMIT 300", (kind, num)
    ):
        score = SequenceMatcher(None, t.lower(), body.lower()).ratio()
        if score >= 0.74:
            out.append((score, tid))
    return " · ".join(f"#{tid} ({score:.0%})" for score, tid in sorted(out, reverse=True)[:3])


def offline():
    return b.card(
        "❄️ Taking a break",
        "AI is unavailable or the daily limit was reached. Tickets still work. The owner can check `/budget`.",
        b.GOLD,
    )


def take_budget(db, prefix=""):
    today = time.strftime("%Y-%m-%d", time.gmtime())
    k = prefix + "calls:" + today
    n = int(read(db, k) or 0)
    cap = os.getenv(prefix + "AI_DAILY_LIMIT", "50")
    if not cap.isdecimal() or len(cap) > 6 or n >= int(cap):
        return False
    save(db, k, n + 1)
    return True


async def generate(system, prompt, context=(), *, database=None, prefix="", style="auto"):
    db = database if database is not None else b.db
    if v7core.get(db, "pause") == "1" or not configured(prefix):
        return None
    messages = [{"role": "system", "content": system}]
    for question, answer in context:
        messages.extend([{"role": "user", "content": question}, {"role": "assistant", "content": answer}])
    messages.append({"role": "user", "content": prompt})
    if ai_hub.mode() == "openai":
        return await ai_hub.respond(db, prefix, messages, style)
    if not take_budget(db, prefix):
        return None
    payload = dict(model=os.environ[prefix + "AI_MODEL"], messages=messages, max_tokens=500)
    try:
        async with asyncio.timeout(45), AI_LOCK, aiohttp.ClientSession() as s:
            async with s.post(
                os.environ[prefix + "AI_URL"],
                headers={"Authorization": "Bearer " + os.environ[prefix + "AI_KEY"]},
                json=payload,
                allow_redirects=False,
            ) as r:
                r.raise_for_status()
                result = (await r.json())["choices"][0]["message"]["content"]
                if isinstance(result, str) and result.strip():
                    return result.strip()[:2600]
    except (aiohttp.ClientError, TimeoutError, ValueError, TypeError, IndexError, KeyError):
        return None


PERSONA = """You are Yuki, the white-haired, dry-witted but caring AI community manager of You Asked For This!, a Roblox elevator game in development. Players fill contract blanks then extract together before time runs out. Solo to six planned. Overtime reuses their choices. Reply in their language in under 90 words. The founders are Thac and Mint. Isla handles moderation. Use /new for support or appeals and /submit_ticket for development feedback. Never claim to have taken actions, accessed records or confirmed releases. No links, mentions, requests for personal data or instructions to run code."""


def remember(db, uid, q, a):
    with db:
        db.execute("INSERT INTO history VALUES(?,?,?,?)", (uid, int(time.time()), q, a))
        db.execute(
            "DELETE FROM history WHERE uid=? AND rowid NOT IN (SELECT rowid FROM history WHERE uid=? ORDER BY rowid DESC LIMIT 3)",
            (uid, uid),
        )


def recall(db, uid):
    return db.execute(
        "SELECT question,answer FROM history WHERE uid=? AND at>? ORDER BY rowid",
        (uid, int(time.time()) - 86400),
    ).fetchall()


def public(title, body):
    return b.card(title, body).set_footer(text="You Asked For This!   •   Community desk")


def room(g, slug):
    title = next(t for t, names in b.LAYOUT.items() if slug in [n.split("・")[-1] for n in names.split()])
    rooms = [
        c
        for c in g.text_channels
        if c.category and b.key(c.category.name) == b.key(title) and b.key(c.name) == b.key(slug)
    ]
    # Keep existing links working until a founder confirms the rename.
    if slug == "about-us" and not rooms:
        rooms = [
            c
            for c in g.text_channels
            if c.category
            and b.key(c.category.name) == b.key(title)
            and b.key(c.name) == b.key("about-doubleg")
        ]
    return rooms[0] if len(rooms) == 1 else None


def active(c, slug):
    return c and str(c.id) == read(b.db, "feed:" + slug)


class Alerts(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def toggle(self, i, name):
        if i.guild_id != b.guild.id:
            return
        role = i.guild.get_role(int(read(b.db, "role:" + name) or 0))
        if (
            not role
            or role.name != name
            or role.id == v7core.founder_id()
            or role.managed
            or role.permissions.value
            or not i.guild.me.guild_permissions.manage_roles
            or role >= i.guild.me.top_role
            or any(any(value is True for _, value in c.overwrites_for(role)) for c in i.guild.channels)
        ):
            return await b.reply(
                i,
                b.card(
                    "Role unavailable",
                    "Ask a founder to check Yuki’s role order, Manage Roles and the alert role’s permissions.",
                    b.GOLD,
                ),
            )
        joined = role not in i.user.roles
        if joined and v7core.get(b.db, "disabled11:" + name) == "1":
            return await b.reply(
                i, b.card("Alerts paused", "New opt-ins are paused by the founders.", b.GOLD)
            )
        try:
            if joined:
                await i.user.add_roles(role, reason="Opt in to alerts")
            else:
                await i.user.remove_roles(role, reason="Opt out of alerts")
        except discord.HTTPException:
            return await b.reply(
                i, b.card("Couldn’t change alerts", "Ask a founder to check role permissions.", b.GOLD)
            )
        await b.reply(i, b.card("🔔 Alerts updated", f"{name} • {'On' if joined else 'Off'}", b.GREEN))

    @discord.ui.button(label="Game Updates", custom_id="yuki:game", style=discord.ButtonStyle.primary)
    async def game(self, i, button):
        await self.toggle(i, b.ALERTS[0])

    @discord.ui.button(label="Playtest Alerts", custom_id="yuki:tests")
    async def tests(self, i, button):
        await self.toggle(i, b.ALERTS[1])


def channel_link(g, slug):
    c = room(g, slug)
    return c.mention if c and hasattr(c, "mention") else f"<#{c.id}>" if c else "#" + slug


def studio_guide(g):
    def link(slug):
        return channel_link(g, slug)

    sections = [
        (
            "👋 Welcome to DoubleG Studio",
            "At DoubleG Studio, we make Roblox games with ideas from players like you. We’re building **You Asked For This!**\n\n"
            "🌐 **[Visit doubleg.cc](https://doubleg.cc)** • [Contract Lab](https://doubleg.cc/lab) • [Play Contract Chaos](https://doubleg.cc/contracts) or [hear the crew](https://doubleg.cc/crew).\n[Apply to playtest](https://doubleg.cc/playtest) • [Private inbox](https://doubleg.cc/inbox) • [Service status](https://doubleg.cc/status)\n\n"
            "Imagine you ask for a simple job. Catch one chicken. Easy, right? Then your friend adds a dinosaur to the supermarket. Now you have to survive the idea you both picked. That’s where the name comes from.\n\n"
            "👑 **Thac and Mint** run the studio. Seven AI teammates help us plan, make and test the game. The founders decide what goes into an update.",
            0x547DFF,
        ),
        (
            "🛗 How a round works",
            "A **contract** is a job you have to finish before the lift doors close. Here’s the first floor we’re testing.\n\n"
            "**1 · Read the job.** Catch a bird in the supermarket. You usually have 45 seconds. In Overtime you only get 25!\n"
            "**2 · Find the bird.** Run to the far end of the shop. Use the button that pops up to catch it. Watch out for red. It sends you back.\n"
            "**3 · Get out.** Make it back to the green lift before time runs out. One teammate can finish the job for everyone.\n\n"
            "**What we’re building towards**\nOne to six players fill in the blanks together. `Catch a ___ in a ___ while dodging a ___.` Playing alone? You’ll get to fill more than one blank. The dinosaur is an example of a future idea.",
            0xEA9945,
        ),
        (
            "🛒 How your idea could become an update",
            "Say you suggest a shopping cart that chases noisy players. Here’s how the team could work on it.\n\n"
            "❄️ **Yuki** saves your idea so the team can find it and see who else likes it.\n"
            "🧭 **Atlas** turns it into small jobs. How does the cart hear you? How can you escape?\n"
            "🎨 **Mira** plans how it looks and moves. Maybe the wheels flash before it charges.\n"
            "🛠️ **Nova** helps write the code that makes it chase you and stop when you stand still.\n"
            "🧪 **Echo** helps test it. Can you still win alone? What if two carts block the lift?\n"
            "🌿 **Sage** sums up what happened in tests so we know what to change.\n"
            "⚖️ **Isla** helps keep Discord safe while everyone shares feedback. She helps staff handle reports and appeals.\n\n"
            "The helpers can make mistakes. We check their work and try the idea before deciding whether to release it. A vote or an accepted idea doesn’t guarantee an update.",
            0x9275DB,
        ),
        (
            "💡 Try it yourself",
            f"**Pitch one idea.** Chat in {link('suggestions')} or send it privately with `/submit_ticket`. Pick a kind and describe your idea in 250 characters or fewer. For example, pick **enemy** and write this.\n"
            "> A cart chases you when you run. Its wheels flash yellow first. Stand still to make it lose you.\n\n"
            f"**Pick a favourite.** Vote in {link('community-voting')}. Use `/my_tickets` to check your ideas.\n\n"
            f"**Try a new floor.** Pick Playtest Alerts in {link('roles')}. If something breaks, tell us what you did, what you expected and what happened in {link('bug-reports')}.\n\n"
            f"**Need help?** Read {link('rules')} and use `/new` for private help or to report someone. Keep passwords and personal details out of chat.\n\n"
            f"Follow {link('patch-notes')} to see what made it into the game. What would you put in the lift?",
            0x38AC92,
        ),
    ]
    cards = [discord.Embed(title=title, description=body, colour=colour) for title, body, colour in sections]
    cards[-1].set_footer(text="DoubleG Studio  •  You Asked For This!")
    return cards


async def publish_panels(g):
    failed = []
    for slug, (title, body) in PANELS.items():
        c = room(g, slug)
        if not c:
            failed.append(slug)
            continue
        msgid = read(b.db, "panel:" + str(c.id))
        kw = {"embed": public(title, body), "view": Alerts() if slug == "roles" else None}
        if slug == "about-us":
            kw = {"embeds": studio_guide(g)}
        elif slug in ("meet-the-developers", "faq"):
            kw["embed"].description += "\n\n📖 Start here • " + channel_link(g, "about-us")
        try:
            if msgid:
                try:
                    await c.get_partial_message(int(msgid)).edit(**kw)
                except discord.NotFound:
                    msgid = ""
            if not msgid:
                m = await c.send(**kw)
                save(b.db, "panel:" + str(c.id), m.id)
            save(b.db, "feed:" + slug, c.id)
        except discord.HTTPException:
            failed.append(slug)
    welcome = room(g, "welcome")
    if welcome:
        save(b.db, "feed:welcome", welcome.id)
        key = "panel:" + str(welcome.id)
        old = read(b.db, key)
        if old and "roles" not in failed:
            try:
                # Only the former alert panel tracked by this deployment may be retired.
                msg = await welcome.fetch_message(int(old))
                if (
                    msg.author.id == b.client.user.id
                    and msg.embeds
                    and "Clock in" in (msg.embeds[0].title or "")
                ):
                    await msg.delete()
                else:
                    failed.append("review old welcome panel")
            except discord.NotFound:
                pass
            except discord.HTTPException:
                failed.append("old welcome panel")
            if not any("old welcome" in x for x in failed):
                save(b.db, key, "")
    else:
        failed.append("welcome")
    if v7core.get(b.db, "support-on"):
        import service

        failed.extend(await service.refresh_guides(g))
    return failed


class Onboard(discord.ui.View):
    @discord.ui.button(label="Post or refresh panels", style=discord.ButtonStyle.primary)
    async def send(self, i, button):
        if not b.is_founder(i):
            return await b.denied(i)
        self.stop()
        await i.response.edit_message(
            embed=b.card("Preparing the elevator", "Updating the studio guide…"), view=None
        )
        async with PUBLISH:
            failed = await publish_panels(i.guild)
        await i.edit_original_response(
            embed=b.card(
                "Studio guide updated",
                (
                    "Check these channels and retry • " + ", ".join(failed)
                    if failed
                    else "Roles, rules, FAQ, seven-bot team and community guides refreshed. Welcome is for arrivals and departures."
                ),
                b.GOLD if failed else b.GREEN,
            )
        )


def support(db, msg, user):
    with db:
        row = db.execute(
            "SELECT ticket FROM polls JOIN tickets ON ticket=id WHERE msg=? AND state='pending'",
            (str(msg),),
        ).fetchone()
        if not row:
            return None
        changed = db.execute("INSERT OR IGNORE INTO votes VALUES(?,?)", (row[0], str(user))).rowcount
        return changed, db.execute("SELECT count(*) FROM votes WHERE ticket=?", row).fetchone()[0]


class Vote(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Support", emoji="👍", custom_id="yuki:vote", style=discord.ButtonStyle.primary)
    async def vote(self, i, button):
        if i.guild_id != b.guild.id:
            return
        await self.cast(i, True)

    @discord.ui.button(label="Oppose", emoji="👎", custom_id="v7:oppose")
    async def oppose(self, i, button):
        if i.guild_id == b.guild.id:
            await self.cast(i, False)

    async def cast(self, i, up):
        import community

        result = community.vote(b.db, i.message.id, i.user.id, up)
        if not result:
            return await b.reply(i, b.card("Voting closed", "This poll is closed."))
        changed, yes, no = result
        await b.reply(i, b.card("Vote updated" if changed else "Already recorded", f"👍 {yes}  ·  👎 {no}"))


class PublishVote(discord.ui.View):
    def __init__(self, ticket, summary):
        super().__init__(timeout=120)
        self.ticket = ticket
        self.summary = summary

    @discord.ui.button(label="Post public vote", style=discord.ButtonStyle.primary)
    async def send(self, i, button):
        if not b.authorised(i):
            return await b.denied(i)
        await i.response.defer()
        async with PUBLISH:
            c = room(i.guild, "community-voting")
            if (
                not c
                or not b.db.execute(
                    "SELECT 1 FROM tickets WHERE id=? AND state='pending' AND id NOT IN (SELECT ticket FROM polls)",
                    (self.ticket,),
                ).fetchone()
            ):
                return await i.edit_original_response(
                    embed=b.card(
                        "Cannot post", "Check the channel and ticket. Each pending idea gets one poll."
                    ),
                    view=None,
                )
            try:
                m = await c.send(embed=public(f"🗳️ Idea #{self.ticket}", b.clean(self.summary)), view=Vote())
            except discord.HTTPException:
                return await i.edit_original_response(
                    embed=b.card("Posting failed", "Check the voting channel permissions."), view=None
                )
            with b.db:
                b.db.execute("INSERT INTO polls VALUES(?,?)", (self.ticket, str(m.id)))
                b.db.execute(
                    "INSERT OR REPLACE INTO published(n,summary,stage) VALUES(?,?,'pending')",
                    (self.ticket, self.summary),
                )
            try:
                thread = await m.create_thread(name=f"Idea {self.ticket} • Discussion")
                with b.db:
                    b.db.execute("UPDATE published SET thread=? WHERE n=?", (thread.id, self.ticket))
            except discord.HTTPException:
                pass
            await i.edit_original_response(embed=b.card("Vote published", m.jump_url), view=None)


@tasks.loop(minutes=15)
async def housekeeping():
    refresh(b.db)
    await controls.notify(b)


@housekeeping.before_loop
async def ready():
    await b.client.wait_until_ready()


def start(client):
    client.add_view(Alerts())
    client.add_view(Vote())
    if not housekeeping.is_running():
        housekeeping.start()


def detect(text, slug):
    if len(text) > 250 or len(text.split()) < 3:
        return None
    if slug == "bug-reports" or re.search(
        r"\b(bug|glitch|crashes|broken|softlock|freezes|stuck|doesn't work)\b", text, re.I
    ):
        return "bug"
    if slug == "suggestions" and not re.search(
        r"\b(add|idea|could|should|imagine|what if|suggest|please|make|would|need|can we)\b", text, re.I
    ):
        return None
    return FEEDS.get(slug)


def community_ai():
    return os.getenv("YUKI_PUBLIC_AI") == "1"


def greeting_card(g, user, joining):
    def link(slug):
        channel = room(g, slug)
        return f"<#{channel.id}>" if channel else "#" + slug

    if joining:
        e = public(
            "🛗 Welcome to " + b.clean(g.name) + "!",
            f"Welcome aboard, <@{user.id}>! Your first shift starts here.\n\n📖 Explore DoubleG Studio in {link('about-us')}\n📜 Read {link('rules')}\n🎭 Pick your alerts in {link('roles')}\n💬 Meet your crew in {link('general')}\n\nUse /new for support or to reach Isla’s moderation team.\n\nIf the chicken asks for your keycard, say no.",
        )
        e.colour = 0x548FFF
    else:
        e = public(
            "🌙 End of shift",
            f"**{b.clean(user.display_name)}** has stepped out of the elevator.\n\nThanks for riding with us. I'll save you a spot on the next shift.",
        )
        e.colour = 0x9371D6
    custom = v7core.get(b.db, "welcome8" if joining else "farewell8")
    if custom:
        e.description = custom.replace(
            "{user}", f"<@{user.id}>" if joining else v7core.safe(user.display_name)
        ).replace("{server}", b.clean(g.name))
    if g.member_count is not None:
        e.set_footer(text=f"{g.member_count:,} members • You Asked For This!")
    return e


async def greeting(g, user, joining):
    c = room(g, "welcome")
    if not active(c, "welcome"):
        return
    e = greeting_card(g, user, joining)
    name = "welcome.gif" if joining else "farewell.gif"
    try:
        with closing(discord.File("assets/" + name)) as gif:
            await c.send(embed=e.set_image(url="attachment://" + name), file=gif)
    except (discord.HTTPException, OSError):
        await c.send(embed=e.set_image(url=None))


def register(app):
    global b
    b = app
    migrate(b.db)
    controls.register(b)
    tree = b.tree
    guild = b.guild

    @b.client.event
    async def on_member_join(member):
        if (
            v7core.get(b.db, "pause") == "1"
            or not b.intents.members
            or member.guild.id != guild.id
            or member.bot
        ):
            return
        await greeting(member.guild, member, True)

    @b.client.event
    async def on_raw_member_remove(payload):
        if (
            v7core.get(b.db, "pause") != "1"
            and b.intents.members
            and payload.guild_id == guild.id
            and not payload.user.bot
        ):
            g = b.client.get_guild(guild.id)
            if g:
                await greeting(g, payload.user, False)

    @b.client.event
    async def on_message(m):
        import service

        if not m.guild or m.guild.id != guild.id or v7core.get(b.db, "pause") == "1":
            return
        if not m.author.bot and not m.webhook_id:
            await service.message(m)
        if (
            not b.intents.message_content
            or not m.guild
            or m.guild.id != guild.id
            or m.author.bot
            or m.webhook_id
            or not m.content.strip()
        ):
            return
        if await social.listen(b.client, m, "yuki", b.db, guild.id, b.owner):
            return
        if (
            os.getenv("YUKI_LISTEN") != "1"
            or m.content.startswith(("!", "<@", v7core.get(b.db, "alias:yuki", "!")))
            or v7core.get(b.db, "chat:yuki", "1") == "0"
        ):
            return
        slug = next((s for s in [*FEEDS, "talk-to-yuki"] if active(m.channel, s)), None)
        if not slug or room(m.guild, slug) != m.channel:
            return
        uid = str(m.author.id)
        now = time.monotonic()
        if now - last.get(uid, -100) < 10:
            return
        if len(last) > 5000:
            last.clear()
        last[uid] = now
        if slug == "talk-to-yuki":
            if not configured() or not community_ai():
                return
            msg = await generate(PERSONA, m.content[:500])
            if msg:
                await m.reply(embed=public("❄️ Yuki", b.clean(msg)[:3000]), mention_author=False)
        else:
            kind = detect(m.content, slug)
            if kind:
                num, state, n = submit(b.db, kind, m.content, uid)
                await m.reply(
                    content=f"📥 Saved as **#{num}** · {kind} · {n} supporter(s)", mention_author=False
                )

    @tree.command(
        guild=guild, description="Founder • Refresh roles, guides and team, then link the welcome channel"
    )
    async def onboard(i: discord.Interaction):
        if not b.is_founder(i):
            return await b.denied(i)
        await b.reply(
            i,
            b.card(
                "Publish the studio guide?",
                "Refresh the DoubleG Studio guide, 👑 Thac and Mint, all seven bots, guides and configured support panels. Move alerts to roles and remove only Yuki’s tracked old Clock in panel from welcome. Member posts stay in place.\n\n"
                + ", ".join(PANELS)
                + "\n\nWith YUKI_LISTEN enabled this also activates feedback collection and public AI chat if YUKI_PUBLIC_AI=1. See /status.",
            ),
            Onboard(timeout=180),
        )

    @tree.command(guild=guild, description="Pick updates and playtest notifications")
    async def alerts(i: discord.Interaction):
        await b.reply(
            i,
            b.card("🔔 Notification roles", "Tap once to subscribe. Tap again to unsubscribe."),
            Alerts(),
        )

    @tree.command(guild=guild, description="Founder • Check optional features and command availability")
    async def status(i: discord.Interaction):
        if not b.authorised(i):
            return await b.denied(i)
        flags = {
            "AI credentials configured": configured(),
            "Public AI access": community_ai(),
            "Prefix chat": social.enabled(),
            "Feedback listener": os.getenv("YUKI_LISTEN") == "1",
            "Join and leave messages": b.intents.members,
            "Welcome channel linked": bool(active(room(i.guild, "welcome"), "welcome")),
            "Manage Roles": i.guild.me.guild_permissions.manage_roles,
        }
        await b.reply(
            i,
            b.card(
                "❄️ Yuki 9.0 • Systems",
                "\n".join(("🟢 " if v else "⚪ ") + k for k, v in flags.items())
                + f"\nPanels registered • {sum(bool(read(b.db,'feed:'+s)) for s in PANELS)}/{len(PANELS)}\nOpenAI spend and controls • `/budget`",
            ),
        )

    @tree.command(
        guild=guild,
        description="Private AI chat • sent to the studio AI provider • 24h memory • no personal data",
    )
    @app_commands.checks.cooldown(4, 60)
    async def ask(i: discord.Interaction, question: app_commands.Range[str, 1, 500]):
        await i.response.defer(ephemeral=True, thinking=True)
        if not community_ai() and not b.authorised(i):
            return await b.reply(
                i,
                b.card(
                    "Private testing",
                    "AI chat is currently founder-only. Isla handles moderation. Use /new for support or appeals and /submit_ticket for development feedback.",
                ),
            )
        uid = str(i.user.id)
        before = read(b.db, "forget:" + uid)
        msg = await generate(PERSONA, question, recall(b.db, uid))
        if not msg:
            return await b.reply(i, offline())
        if before == read(b.db, "forget:" + uid):
            remember(b.db, uid, question, msg)
        await b.reply(i, b.card("❄️ Yuki", b.clean(msg)[:3200]))

    @tree.command(guild=guild, description="Erase your saved Yuki chat memory from this bot")
    async def forget(i: discord.Interaction):
        uid = str(i.user.id)
        with b.db:
            b.db.execute("DELETE FROM history WHERE uid=?", (uid,))
        save(b.db, "forget:" + uid, time.time_ns())
        await b.reply(
            i,
            b.card(
                "Memory cleared",
                "Private chat context removed from Yuki. Tickets, votes, Discord messages and provider records are separate.",
                b.GREEN,
            ),
        )

    @tree.command(guild=guild, description="See your latest ten supported ideas and their progress")
    async def my_tickets(i: discord.Interaction):
        refresh(b.db)
        rows = b.db.execute(
            """SELECT id,kind,coalesce(stage,state) FROM votes JOIN tickets ON votes.ticket=id LEFT JOIN jobs ON jobs.ticket=id WHERE voter=? ORDER BY id DESC LIMIT 10""",
            (str(i.user.id),),
        ).fetchall()
        await b.reply(
            i,
            b.card(
                "🎟️ Your tickets",
                "\n".join(f"**#{n}** · {k.title()} · {s.title()}" for n, k, s in rows)
                or "Use `/submit_ticket` to start.",
            ),
        )

    @tree.command(guild=guild, description="Founder • Preview a public vote using only your summary")
    async def poll(i: discord.Interaction, ticket: int, summary: app_commands.Range[str, 5, 240]):
        if not b.authorised(i):
            return await b.denied(i)
        if not b.db.execute("SELECT 1 FROM tickets WHERE id=? AND state='pending'", (ticket,)).fetchone():
            return await b.reply(i, b.card("Pending ticket required", "Use /queue to select an open idea."))
        await b.reply(
            i,
            b.card(f"Public vote preview • #{ticket}", b.clean(summary)),
            PublishVote(ticket, summary),
        )
