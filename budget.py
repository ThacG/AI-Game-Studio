"""Owner-only Discord controls for the shared OpenAI budget."""

import re
import time
from datetime import datetime, timezone
from typing import Literal

import discord
from discord import app_commands
import ai_hub as hub
import v7core


def dollars(amount):
    return f"${amount/1_000_000:.4f}" if 0 < amount < 1000000 else f"${amount/1_000_000:.2f}"


def parse(amount, expiry):
    if not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,2})?", amount):
        raise ValueError("Enter a USD amount like 74.35, without a currency symbol.")
    whole, _, part = amount.partition(".")
    cents = int(whole) * 100 + int(part.ljust(2, "0"))
    try:
        end = int(datetime.strptime(expiry, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        raise ValueError("Use YYYY-MM-DD for the UTC expiry date.") from None
    if not 100 <= cents <= 50000 or not time.time() < end <= time.time() + 32 * 86400:
        raise ValueError("Use $1–500 and a future expiry within 32 days.")
    return cents, end


def dashboard(b):
    db = b.db
    period = hub.current(db)
    if hub.mode() != "openai":
        return b.card(
            "Studio V9 • OpenAI inactive",
            "Legacy calls are outside this ledger. Use STUDIO_AI_MODE=openai to enable the budget controls.",
            b.GOLD,
        )
    live = hub.configured()
    status = "🟢 OpenAI key present" if live else "⚪ Add STUDIO_OPENAI_KEY in Railway"
    credit = 0
    totals = {}
    if period:
        pid, end, credit, paused = period
        totals = hub.stats(db, pid)
        total = sum(v[0] for v in totals.values())
        held = sum(v[2] for v in totals.values())
        state = "Expired" if time.time() >= end else "Paused" if paused else "Active" if live else "No key"
        status += f"\n**{state}** · Ends <t:{end}:f>\n**{dollars(total)} / {dollars(hub.cap(credit))}** allocated · includes {dollars(held)} held\n5% safety buffer · Grant entered {dollars(credit)}"
        latest = db.execute(
            "SELECT role,status,model,effort FROM ai_calls LEFT JOIN ai_routes ON ai_calls.id=ai_routes.call WHERE period=? ORDER BY ai_calls.id DESC LIMIT 1",
            (pid,),
        ).fetchone()
        if latest:
            status += (
                f"\nLast request · {latest[0].title()} · {latest[1]} · {latest[2]} · {latest[3] or 'legacy'}"
            )
        status += "\nUse `/budget action:pause` or `resume`. In-flight calls may finish."
    if not period or period[1] <= time.time():
        status += "\n**Paid calls locked** · Use `/budget_start` only after verifying your available credits."
    card = b.card("💳 Studio V9 • AI budget", status)
    for role, (_, weight) in hub.TEAM.items():
        total, n, held = totals.get(role, (0, 0, 0))
        limit = hub.role_limit(db, credit, role)
        percent = (100 * total // limit) if limit else 0
        bar = "🟠" if percent >= 75 else "🔵" if percent >= 50 else "⚪"
        pin = db.execute("SELECT model FROM ai_models WHERE role=?", (role,)).fetchone()
        model = pin[0] if pin else "Auto"
        weight = v7core.get(db, "quota:" + role, weight)
        value = f"`{model}` · {weight}% share"
        if period:
            value += f"\n{dollars(total)} / {dollars(limit)} · {percent}% · {n} calls"
            if held:
                value += f" · {dollars(held)} held"
        review = hub.pending(db, role)
        if review:
            value += "\n" + (
                "Approved • retry identical request"
                if review[1]
                else f"Review {dollars(review[0])} • `/budget_approve bot:{role}`"
            )
        card.add_field(name=f"{bar} {role.title()}", value=value, inline=False)
    card.set_footer(
        text="Private • Conservative USD estimates, not your provider balance. Check API Billing before renewal."
    )
    return card


class Confirm(discord.ui.View):
    def __init__(self, b, cents, end):
        super().__init__(timeout=120)
        self.b, self.cents, self.end = b, cents, end

    @discord.ui.button(label="Activate this period", style=discord.ButtonStyle.green)
    async def confirm(self, i, button):
        if not self.b.authorised(i):
            return await self.b.denied(i)
        if hub.mode() != "openai" or not hub.configured():
            return await self.b.reply(i, self.b.card("Missing key", "Check Railway."))
        try:
            hub.activate(self.b.db, self.cents, self.end)
        except ValueError as e:
            return await self.b.reply(i, self.b.card("Cannot activate", str(e)))
        self.stop()
        await i.response.edit_message(embed=dashboard(self.b), view=None)


def register(b):
    hub.migrate(b.db)

    @b.tree.command(
        guild=b.guild, description="Founder • Check estimated spend or pause and resume OpenAI calls"
    )
    async def budget(i: discord.Interaction, action: Literal["show", "pause", "resume"] = "show"):
        if not b.authorised(i):
            return await b.denied(i)
        if action in ("pause", "resume") and hub.mode() == "openai":
            with b.db:
                b.db.execute(
                    "UPDATE ai_period SET paused=? WHERE expires>?",
                    (int(action == "pause"), int(time.time())),
                )
                b.db.execute("DELETE FROM ai_review")
        await b.reply(i, dashboard(b))

    @b.tree.command(
        guild=b.guild,
        description="Founder • Allow the last held request once, up to $0.20. Retry it within five minutes of submission.",
    )
    async def budget_approve(i: discord.Interaction, bot: Literal["atlas", "nova", "mira", "echo", "sage"]):
        if not b.authorised(i):
            return await b.denied(i)
        row = hub.approve(b.db, bot)
        if row:
            await b.reply(
                i,
                b.card(
                    "Approved once",
                    f"{bot.title()} • {dollars(row[0])} maximum reservation. Repeat the same question within five minutes of the original request.",
                ),
            )
        else:
            await b.reply(i, b.card("Nothing pending", "Check /budget or shorten your question."))

    @b.tree.command(
        guild=b.guild,
        description="Founder • Preview an allowance for the current grant. No automatic renewal.",
    )
    @app_commands.describe(
        usd="Verified remaining credits or less, e.g. 70.25",
        expires="Stop at 00:00 UTC on YYYY-MM-DD, on or before the credit expiry",
    )
    async def budget_start(i: discord.Interaction, usd: str, expires: str):
        if not b.authorised(i):
            return await b.denied(i)
        if hub.mode() != "openai" or not hub.configured():
            return await b.reply(
                i, b.card("No OpenAI key", "Set STUDIO_OPENAI_KEY in Railway. Never enter a key here.")
            )
        try:
            cents, end = parse(usd, expires)
        except ValueError as e:
            return await b.reply(i, b.card("Check your allowance", str(e)))
        period = hub.current(b.db)
        if period and period[1] > time.time():
            return await b.reply(
                i,
                b.card("Already set", "Use /budget to review or pause. Existing spend cannot be reset."),
            )
        await b.reply(
            i,
            b.card(
                "Activate OpenAI for the studio?",
                f"Up to **{dollars(hub.cap(cents*10000))}** estimated total until <t:{end}:f>.\n"
                "Confirm the grant in API Billing first. Calls can consume paid balance if available. This does not check credits or buy any. You cannot reset the period early.",
            ),
            Confirm(b, cents, end),
        )

    @b.tree.command(
        guild=b.guild,
        description="Founder • Switch one bot's OpenAI model without resetting its allowance",
    )
    async def ai_model(
        i: discord.Interaction,
        bot: Literal["yuki", "atlas", "nova", "mira", "echo", "sage"],
        model: Literal["auto", "gpt-6-luna", "gpt-6.2-sol", "gpt-6.3-astra"],
    ):
        if not b.authorised(i):
            return await b.denied(i)
        with b.db:
            b.db.execute("DELETE FROM ai_review WHERE role=?", (bot,))
            if model == "auto":
                b.db.execute("DELETE FROM ai_models WHERE role=?", (bot,))
            else:
                b.db.execute("INSERT OR REPLACE INTO ai_models VALUES(?,?)", (bot, model))
        await b.reply(i, dashboard(b))


async def notify(b):
    period = hub.current(b.db)
    if not period or period[1] <= time.time() or hub.mode() != "openai":
        return
    rows = b.db.execute(
        "SELECT scope,max(level) FROM ai_alert WHERE period=? AND sent=0 GROUP BY scope", (period[0],)
    ).fetchall()
    if not rows:
        return
    try:
        owner = b.client.get_user(b.owner) or await b.client.fetch_user(b.owner)
        await owner.send(
            embed=b.card(
                "🟠 Studio V9 • Budget alert",
                "\n".join(
                    f"**{scope.title()}** reached {level}% of its estimated limit." for scope, level in rows
                )
                + "\nReview /budget in your server. Use /budget action:pause to stop new OpenAI calls.",
                b.GOLD,
            )
        )
    except discord.HTTPException:
        return
    with b.db:
        b.db.executemany(
            "UPDATE ai_alert SET sent=1 WHERE period=? AND scope=? AND level<=?",
            [(period[0], scope, level) for scope, level in rows],
        )
