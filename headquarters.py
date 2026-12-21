"""Mobile command centre and owner decisions."""

from typing import Literal
import discord
from discord import app_commands
import workflows as w
import ai_hub as hub
import routing
import bridge
import pipeline as flow


class Panel(discord.ui.View):
    def __init__(self, a, n, practice=False):
        super().__init__(timeout=300)
        self.a = a
        self.n = n
        if practice:
            name, step = a.db.execute("SELECT scenario,step FROM drills WHERE id=?", (n,)).fetchone()
            title, body = flow.STEPS[step]
            self.embed = a.card(
                f"🧪 Practice #{n} • {name}",
                f"**{title}**\n{body}\n\nIsolated simulation • No API calls",
            )
            self.stamp = step
            if step < 5:
                self.add(
                    ["Approve", "Test", "Request fix", "Retest", "Clear rehearsal"][step], "next", True
                )
                self.add("Reject", "reject", True)
            return
        state, version, roles = flow.status(a.db, n)
        self.stamp = (state, version)
        kind, body, stage, brief = w.job(a.db, n)
        votes = a.db.execute("SELECT count(*) FROM votes WHERE ticket=?", (n,)).fetchone()[0]
        self.embed = a.card(
            f"📋 #{n} • {state.title()}",
            f"**{kind}** · {votes} votes\n{a.clean(body)}\n\n"
            + a.clean(
                brief
                or "Prepare the smallest change, check solo play and six players, then record evidence."
            )[:1200],
        )
        build = w.build(a.db, n)
        if build:
            qa, checks = w.qa(a.db, n)
            self.embed.add_field(
                name="Current build",
                value=f"{a.clean(build[0])} · {qa} ({len(checks)}/{len(w.CHECKS)})",
                inline=False,
            )
        planned = ["nova"] + ([] if kind in ("bug", "modifier") else ["mira"])
        next_steps = {
            "proposed": "Assign "
            + " and ".join(x.title() for x in planned)
            + ", then Echo. No paid calls.",
            "changes": "Update the brief and reopen for review.",
            "review": "Check /crew and confirm the tested revision.",
            "rejected": "Closed by the owner.",
            "cleared": "Cleared for manual release. No Roblox publication.",
        }
        self.embed.add_field(
            name="Next",
            value=next_steps.get(state)
            or " · ".join(
                {
                    "nova": "Nova /nova_build",
                    "mira": "Mira /mira_design → ready",
                    "echo": "Echo /echo_check",
                }[r]
                for r in roles
            ),
        )
        notes = a.db.execute(
            "SELECT target,note FROM studio_notes WHERE ticket=? ORDER BY id DESC LIMIT 3", (n,)
        ).fetchall()
        if notes:
            self.embed.add_field(
                name="Team notes",
                value="\n".join(f"**{r.title()}** {a.clean(note)}" for r, note in notes)[:1000],
                inline=False,
            )
        for action in {
            "proposed": ["assign", "return", "reject"],
            "assigned": ["return"],
            "changes": ["reopen"],
            "review": ["clear", "return"],
        }.get(state, []):
            self.add(
                {
                    "assign": "Approve & assign",
                    "return": "Request changes",
                    "reject": "Reject",
                    "reopen": "Reopen",
                    "clear": "Approve revision",
                }[action],
                action,
                False,
            )

    def add(self, label, action, practice):
        button = discord.ui.Button(
            label=label,
            style=(
                discord.ButtonStyle.danger
                if action == "reject"
                else discord.ButtonStyle.secondary if action == "return" else discord.ButtonStyle.success
            ),
        )

        async def callback(i):
            if not self.a.authorised(i):
                return await self.a.denied(i)
            try:
                if practice:
                    flow.advance(self.a.db, self.n, self.stamp, action == "reject")
                else:
                    flow.decide(self.a.db, self.n, self.stamp, action)
                if action == "reject" and not practice:
                    await i.response.edit_message(
                        embed=self.a.card(
                            f"#{self.n} • Rejected", "Removed from the development queue."
                        ),
                        view=None,
                    )
                    self.stop()
                    return
                v = Panel(self.a, self.n, practice)
                await i.response.edit_message(embed=v.embed, view=v if v.children else None)
                self.stop()
            except ValueError as e:
                await self.a.reply(i, self.a.card("Refresh needed", str(e)))

        button.callback = callback
        self.add_item(button)


def register(a):
    db = a.db
    flow.migrate(db)

    def command(desc):
        return a.tree.command(guild=a.guild, description="Founder • " + desc)

    async def show(i, n, practice=False):
        panel = Panel(a, n, practice)
        await i.response.send_message(embed=panel.embed, view=panel, ephemeral=True)

    @command("Review studio assignments, decisions and estimated spend")
    async def studio(i: discord.Interaction, page: app_commands.Range[int, 1, 100000] = 1):
        if not a.authorised(i):
            return await a.denied(i)
        items = flow.queue(db)
        total = db.execute("SELECT count(*) FROM tickets WHERE state='pending'").fetchone()[0]
        e = a.card(
            "🛗 Studio HQ",
            f"**{total}** pending in /queue · **{len(items)}** accepted, unreleased\nTap /proposal with a ticket number. Use /simulate to rehearse.",
        )
        rows = items[(page - 1) * 10 : page * 10]
        e.add_field(
            name=f"Assignments • page {page}",
            value="\n".join(
                f"**#{n}** {state} · {', '.join(r.title() for r in roles) or 'Atlas'}"
                for n, state, roles in rows
            )
            or "Nothing here yet.",
            inline=False,
        )
        p = hub.current(db)
        if p:
            amount = sum(t[0] for t in hub.stats(db, p[0]).values())
            e.add_field(
                name="Latest period • includes holds",
                value=f"${amount/1e6:.3f} of ${hub.cap(p[2])/1e6:.2f} · /budget",
            )
        e.add_field(
            name="Tools",
            value="/route · /memory · /sage_journal · /game_pr\n/develop · /patch · /connect_studio",
            inline=False,
        )
        await a.reply(i, e)

    @command("Review an accepted ticket, assign work or clear an observed build")
    async def proposal(i: discord.Interaction, ticket: int):
        if not a.authorised(i):
            return await a.denied(i)
        await show(i, ticket)

    @command("Practise a failed QA cycle with no live changes or model costs")
    async def simulate(
        i: discord.Interaction,
        scenario: Literal["new_enemy", "bug_fix"] = "new_enemy",
        resume: int = None,
    ):
        if not a.authorised(i):
            return await a.denied(i)
        if resume is None:
            with db:
                resume = db.execute(
                    "INSERT INTO drills(scenario,step) VALUES(?,0)", (scenario,)
                ).lastrowid
        if not db.execute("SELECT 1 FROM drills WHERE id=?", (resume,)).fetchone():
            raise ValueError("Unknown practice ID.")
        await show(i, resume, True)

    @command("Pass an instruction to an assigned desk and Sage’s permanent journal")
    async def handoff(
        i: discord.Interaction,
        ticket: int,
        desk: Literal["nova", "mira", "echo"],
        note: app_commands.Range[str, 3, 240],
    ):
        if not a.authorised(i):
            return await a.denied(i)
        w.require_job(db, ticket)
        with db:
            db.execute(
                "INSERT INTO studio_notes(ticket,target,note) VALUES(?,?,?)", (ticket, desk, note)
            )
            db.execute(
                "INSERT INTO activity VALUES(NULL,unixepoch(),?)",
                (f"#{ticket} → {desk.title()} • {note}",),
            )
        await a.reply(
            i, a.card("Note delivered", f"Open /{desk} ticket:{ticket} for the updated brief.")
        )

    @command("Save a short non-sensitive design rule for future AI advice")
    async def remember(
        i: discord.Interaction,
        rule: app_commands.Range[str, 3, 220],
        scope: Literal["all", "atlas", "nova", "mira", "echo", "sage"] = "all",
    ):
        if not a.authorised(i):
            return await a.denied(i)
        with db:
            n = db.execute("INSERT INTO studio_rules(scope,body) VALUES(?,?)", (scope, rule)).lastrowid
            db.execute(
                "INSERT INTO activity VALUES(NULL,unixepoch(),?)", (f"Rule #{n} added for {scope}",)
            )
        await a.reply(
            i, a.card(f"Rule #{n} • {scope}", "Saved. Use /memory to review or /forget_rule to remove.")
        )

    @command("Review shared studio memory")
    async def memory(i: discord.Interaction, page: app_commands.Range[int, 1, 100000] = 1):
        if not a.authorised(i):
            return await a.denied(i)
        items = db.execute(
            "SELECT id,scope,body FROM studio_rules ORDER BY id DESC LIMIT 6 OFFSET ?", ((page - 1) * 6,)
        )
        await a.reply(
            i,
            a.card(
                f"📖 Studio memory • {page}",
                "\n\n".join(f"**#{n} · {scope}** {a.clean(rule)}" for n, scope, rule in items)
                or "Use /remember to add a design constraint.",
            ),
        )

    @command("Remove one studio rule from future requests")
    async def forget_rule(i: discord.Interaction, number: int):
        if not a.authorised(i):
            return await a.denied(i)
        with db:
            result = db.execute("DELETE FROM studio_rules WHERE id=?", (number,))
        await a.reply(i, a.card("Studio memory", "Removed." if result.rowcount else "No matching rule."))

    @command("Preview an OpenAI route for free")
    async def route(
        i: discord.Interaction,
        bot: Literal["yuki", "atlas", "nova", "mira", "echo", "sage"],
        task: app_commands.Range[str, 1, 700],
        depth: Literal["auto", "quick", "standard", "deep"] = "auto",
    ):
        if not a.authorised(i):
            return await a.denied(i)
        model, effort, reason = routing.choose(db, bot, task, depth)
        await a.reply(
            i,
            a.card(
                f"🧭 {bot.title()} • {reason}",
                f"**{model}** · {effort} reasoning\nFree preview · normal budget checks still apply.",
            ),
        )

    @command("Create a game branch and draft PR with only your approved Markdown brief")
    async def game_pr(
        i: discord.Interaction,
        ticket: int,
        brief: app_commands.Range[str, 10, 900],
        confirm: bool = False,
    ):
        if not a.authorised(i):
            return await a.denied(i)
        if flow.status(db, ticket)[0] not in ("assigned", "review", "cleared"):
            raise ValueError("Approve the proposal first.")
        if not confirm:
            return await a.reply(
                i,
                a.card(
                    "Review before sending to GitHub",
                    a.clean(brief)
                    + "\nRepeat with confirm=True. Repository readers will see this text.",
                ),
            )
        await i.response.defer(ephemeral=True, thinking=True)
        url = await bridge.handoff(ticket, brief)
        with db:
            db.execute("INSERT OR REPLACE INTO handoffs VALUES(?,?)", (ticket, url))
        await a.reply(i, a.card("Game handoff", url))
