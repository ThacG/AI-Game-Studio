"""One separately authenticated Discord client per studio specialist."""

import io
import pipeline
import journal
import os
import time
from typing import Literal
import social
import discord
from discord import app_commands
from logic import connect
from studio import configured, generate
import workflows as w


def safe(value, limit=600):
    text = discord.utils.escape_markdown(discord.utils.escape_mentions(str(value)))
    return text if len(text) <= limit else text[: limit - 1] + "…"


def field(e, name, text):
    e.add_field(name=name, value=text[:1024] or "—", inline=False)


def board(db, role, n):
    icon, title, colour, motto, _ = w.TEAM[role]
    e = discord.Embed(colour=colour, title=f"{icon} {title}", description=motto)
    if role == "sage":
        rows, stages, people, (batches, runs, completed, escaped) = w.stats(db)
        field(
            e,
            "Community • all time",
            f"**{sum(r[1] for r in rows)}** tickets  ·  **{people}** supporters  ·  **{sum(r[2] for r in rows)}** votes",
        )
        field(
            e,
            "Where votes went",
            "\n".join(f"**{k.title()}**  ·  {c} tickets  ·  {v} votes" for k, c, v in rows)
            or "Waiting for the first suggestion.",
        )
        field(e, "Pipeline", "  ·  ".join(f"{s.title()} {c}" for s, c in stages) or "No tickets yet.")
        if runs:
            field(
                e,
                f"Playtests • {runs:,} manual runs in {batches} batches",
                f"Completed **{completed/runs:.1%}** ({completed:,})\nExtracted **{escaped/runs:.1%}** ({escaped:,})\nBoth percentages use all recorded runs.",
            )
        else:
            field(e, "Playtests", "No data yet. Record aggregate results with `/sage_log`.")
        field(
            e, "Next step", "Use `/sage_batches` for recent entries. Export strips player identifiers."
        )
    else:
        row = w.job(db, n)
        if not row:
            field(
                e,
                "No active assignment",
                "Accept a ticket in Yuki’s `/queue`, then open this desk again.",
            )
            return e
        kind, body, stage, brief = row
        e.title += f"  ·  #{n}"
        field(e, f"{kind.title()}  ·  {stage.title()}", safe(body, 290))
        build = w.build(db, n)
        art = w.art(db, n)
        state, tests = w.qa(db, n)
        if role == "nova":
            field(e, "01  /  Acceptance target", w.SPECIFIC.get(kind, w.SPECIFIC["idea"]))
            field(
                e,
                "02  /  Implementation",
                (
                    safe(brief, 350)
                    if brief
                    else "Keep the objective on the server. Validate interactions, handle timeout and reset twice."
                ),
            )
            field(
                e,
                "03  /  Build",
                (
                    f"**{safe(build[0])}** · {safe(build[1],260)}"
                    if build
                    else "Use `/nova_build` when a testable revision exists."
                ),
            )
            field(e, "Dependencies", f"Art • {art[3] if art else 'No brief'}  ·  QA • {state}")
        elif role == "mira":
            if art:
                k, p, concept, status = art
                pivot, tri, clips, guide = w.SPECS[k]
                field(e, f"{k.title()}  •  {status.title()}", safe(concept, 320))
                field(e, f"Palette  /  {p.title()}", "  ".join(f"`{c}`" for c in w.PALETTES[p]))
                field(
                    e,
                    "Blender notes",
                    f"Pivot • {pivot}\nTarget • {tri:,} triangles\nClips • {', '.join(clips)}\n{guide}",
                )
            else:
                field(
                    e,
                    "Start a concept",
                    "Use `/mira_design` for a prop, creature, room or tool. Choose a palette to see pivot, triangle and animation guidance.",
                )
        elif role == "echo":
            field(
                e,
                f"Build  ·  {safe(build[0],60) if build else 'Unassigned'}",
                f"**{state}**  ·  {len(tests)}/{len(w.CHECKS)} recorded\nManual evidence only.",
            )
            for key, line in w.cases(kind).items():
                result, evidence = tests.get(key, ("untested", ""))
                marker = {"untested": "⬜", "pass": "🟩", "fail": "🟥", "blocked": "🟨"}[result]
                field(
                    e,
                    marker + " " + key.title() + "  ·  " + result.title(),
                    line + ("\n" + safe(evidence, 160) if evidence else ""),
                )
            if not build:
                field(e, "Before testing", "Register a build using Nova’s `/nova_build`.")
    return e


class TicketPicker(discord.ui.Select):
    def __init__(self, rows):
        options = [
            discord.SelectOption(label=f"#{n}  ·  {kind.title()}", value=str(n), description=body[:90])
            for n, kind, body in rows
        ]
        super().__init__(placeholder="Choose another active ticket", options=options)

    async def callback(self, i):
        await self.view.open(i, int(self.values[0]))


class Desk(discord.ui.View):
    def __init__(self, app, n):
        super().__init__(timeout=600)
        self.app, self.n = app, n
        rows = app.db.execute(
            """SELECT id,kind,body FROM tickets LEFT JOIN jobs ON id=ticket
            WHERE state='accepted' AND coalesce(stage,'backlog')!='released' ORDER BY id DESC LIMIT 25"""
        ).fetchall()
        if app.role != "sage" and rows:
            self.add_item(TicketPicker(rows))
        if app.role == "sage" or not n:
            self.remove_item(self.starter)
        elif app.role == "mira":
            self.starter.label = "Blender palette"
            self.starter.disabled = not w.art(app.db, n)
        elif app.role == "echo":
            self.starter.label = "Studio test"
        self.download.label = {
            "nova": "Handoff",
            "mira": "Art manifest",
            "echo": "Test report",
            "sage": "Export CSV",
        }[app.role]
        if app.role != "sage" and not n:
            self.remove_item(self.download)
        if app.role == "echo" and n and w.build(app.db, n):
            self.add_item(CheckPicker(w.build(app.db, n)[0]))

    async def interaction_check(self, i):
        return await self.app.guard(i)

    async def open(self, i, n):
        e, v = self.app.render(n)
        await i.response.edit_message(embed=e, view=v)
        self.stop()

    @discord.ui.button(label="Refresh", emoji="🔄", style=discord.ButtonStyle.secondary, row=0)
    async def refresh(self, i, button):
        await self.open(i, self.n)

    @discord.ui.button(label="Export", style=discord.ButtonStyle.primary, row=0)
    async def download(self, i, button):
        name, content = w.export(self.app.db, self.app.role, self.n)
        await self.app.file(i, name, content)

    @discord.ui.button(label="Luau starter", style=discord.ButtonStyle.success, row=0)
    async def starter(self, i, button):
        if self.app.role == "mira":
            return await self.app.file(i, f"Mira_{self.n}.py", w.materials(self.app.db, self.n))
        if self.app.role == "echo":
            return await self.app.file(i, f"Test_{self.n}.server.luau", w.smoke_test(self.n))
        await self.app.file(i, f"Contract_{self.n}.luau", w.scaffold(self.n))

    @discord.ui.button(label="Guide", row=3)
    async def help(self, i, button):
        tips = {
            "nova": "**1** Choose an accepted ticket. Download its JSON handoff or reusable server-side Luau starter.\n**2** Verify the change in Studio. Register the revision with `/nova_build` so Echo can start.\n**3** Check progress in Atlas’s `/crew`.",
            "mira": "**1** Use `/mira_design` with an accepted ID. Each ticket holds one current art brief.\n**2** Pick an asset type and palette. Submit again to update it.\n**3** Download the manifest and a Blender script that creates four materials in a project.",
            "echo": "**1** Nova registers a revision.\n**2** Test it in Studio. Pick a check below the card and record what you observed.\n**3** Download the report. The Studio test only checks Nova’s starter. No automatic passes or publishing.",
            "sage": "**1** Ticket counts are automatic.\n**2** Use `/sage_log` for non-overlapping playtest batches and `/sage_batches` to review.\n**3** Fix mistakes with `/sage_remove`, then export totals.",
        }
        await self.app.send(
            i,
            self.app.card(
                "Quick guide",
                tips[self.app.role]
                + "\n\nAI advice only receives your question. Omit personal details and secrets.",
            ),
        )

    async def on_error(self, i, error, item):
        await self.app.problem(i, error)


class CheckPicker(discord.ui.Select):
    def __init__(self, ref):
        self.ref = ref
        super().__init__(
            placeholder="Record a test result",
            options=[discord.SelectOption(label=k.title(), value=k) for k in w.CHECKS],
        )

    async def callback(self, i):
        await i.response.send_modal(CheckForm(self.view.app, self.view.n, self.ref, self.values[0]))


class CheckForm(discord.ui.Modal):
    verdict = discord.ui.TextInput(label="Result • pass, fail or blocked", max_length=7)
    evidence = discord.ui.TextInput(
        label="What did you observe?", style=discord.TextStyle.paragraph, max_length=350
    )

    def __init__(self, app, n, ref, case):
        super().__init__(title=f"Test #{n} • {case}"[:45])
        self.app, self.n, self.ref, self.case = app, n, ref, case

    async def on_submit(self, i):
        if not await self.app.guard(i):
            return
        w.log_check(
            self.app.db,
            self.n,
            self.ref,
            self.case,
            self.verdict.value.strip().lower(),
            self.evidence.value,
        )
        e, v = self.app.render(self.n)
        await i.response.edit_message(embed=e, view=v)

    async def on_error(self, i, error):
        await self.app.problem(i, error)


class Specialist(discord.Client):
    def __init__(self, role, db, guild, owner):
        super().__init__(intents=social.intents(), allowed_mentions=discord.AllowedMentions.none())
        self.role, self.db, self.server, self.owner = role, db, discord.Object(id=guild), owner
        self.prefix = role.upper() + "_"
        self.tree = app_commands.CommandTree(self)
        w.migrate(db)
        pipeline.migrate(db)
        self.register()
        if role == "sage":
            journal.register(self)

    async def setup_hook(self):
        await self.tree.sync(guild=self.server)
        if self.role == "sage" and self.user is not None:
            self.writer = journal.start(self)

    async def close(self):
        if hasattr(self, "writer"):
            self.writer.cancel()
        await super().close()

    async def on_message(self, message):
        await social.listen(self, message, self.role, self.db, self.server.id, self.owner)

    async def on_ready(self):
        social.ready(self, self.role, self.db, self.server.id, self.owner)
        print(f"{self.role.title()} online • {w.TEAM[self.role][1]}", flush=True)

    def brand(self, e):
        if self.user:
            e.set_author(name=self.role.title(), icon_url=self.user.display_avatar.url)
        else:
            e.set_author(name=self.role.title())
        e.set_footer(
            text=f"Owner only  •  /{self.role}_ask for advice  •  AI {'configured' if configured(self.prefix) else 'off'}"
        )
        return e

    def card(self, title, body):
        return self.brand(discord.Embed(title=title, description=body, colour=w.TEAM[self.role][2]))

    async def send(self, i, e, v=None):
        opts = {"embed": e, "ephemeral": True}
        if v is not None:
            opts["view"] = v
        if i.response.is_done():
            return await i.followup.send(**opts)
        await i.response.send_message(**opts)

    async def guard(self, i):
        if i.guild_id == self.server.id and i.user.id == self.owner:
            return True
        await self.send(
            i,
            self.card(
                "🔒 Owner workspace", "Use Yuki’s `/submit_ticket` to report an issue or send an idea."
            ),
        )
        return False

    def render(self, n=None):
        if self.role == "sage":
            n = 0
        elif not n:
            rows = w.active_jobs(self.db)
            n = rows[0][0] if rows else 0
        if n and not w.job(self.db, n):
            raise ValueError("Choose an accepted ticket. Check its number in /queue.")
        e = board(self.db, self.role, n)
        note = self.db.execute(
            "SELECT answer FROM specialist_notes WHERE role=? AND ticket=?", (self.role, n)
        ).fetchone()
        if note:
            field(e, "Last AI suggestion • unverified", safe(note[0], 280))
        return self.brand(e), Desk(self, n)

    async def file(self, i, name, content):
        await i.response.send_message(
            file=discord.File(io.BytesIO(content.encode()), filename=name), ephemeral=True
        )

    async def problem(self, i, error):
        exc = getattr(error, "original", error)
        if isinstance(exc, ValueError):
            msg = str(exc)[:300]
        elif isinstance(exc, app_commands.CommandOnCooldown):
            msg = "Wait a minute before asking again."
        else:
            print(self.role, "command error", type(exc).__name__, flush=True)
            msg = "Check permissions or Railway logs. Reopen the dashboard if a button expired."
        await self.send(i, self.card("One more thing", msg))

    def register(self):
        tree, server, role = self.tree, self.server, self.role
        tree.error(self.problem)

        def command(name, desc):
            return tree.command(guild=server, name=name, description=desc)

        if role != "sage":

            @command(
                role, "Owner • Open " + w.TEAM[role][1] + " for an accepted ticket, or show the latest"
            )
            async def desk(i: discord.Interaction, ticket: app_commands.Range[int, 1, 999999999] = None):
                if await self.guard(i):
                    tasks = pipeline.queue(self.db, self.role)
                    if ticket is None and tasks:
                        ticket = tasks[-1][0]
                    e, v = self.render(ticket)
                    if ticket:
                        notes = self.db.execute(
                            "SELECT note FROM studio_notes WHERE ticket=? AND target=? ORDER BY id DESC LIMIT 3",
                            (ticket, role),
                        ).fetchall()
                        if notes:
                            field(e, "Latest handoff", "\n".join(safe(row[0], 300) for row in notes))
                    if tasks:
                        field(e, "Atlas assignments", " · ".join(f"#{n}" for n, _, _ in tasks[:12]))
                    await self.send(i, e, v)

        else:

            @command("sage", "Owner • See real ticket counts and manually logged playtest rates")
            async def stats(i: discord.Interaction):
                if await self.guard(i):
                    await self.send(i, *self.render())

        @command(
            role + "_ask",
            "Owner • Send your own sanitised question to " + role.title() + "’s optional AI provider",
        )
        @app_commands.checks.cooldown(3, 60)
        async def ask(
            i: discord.Interaction,
            question: app_commands.Range[str, 4, 700],
            ticket: app_commands.Range[int, 1, 999999999] = None,
            depth: Literal["auto", "quick", "standard", "deep"] = "auto",
            share: bool = False,
        ):
            if not await self.guard(i):
                return
            if share and not social.linked(self.db, i.channel, self.owner):
                raise ValueError("Share answers only in a linked, restricted studio room.")
            if role == "sage" and ticket:
                raise ValueError("Sage uses aggregate questions. Leave the ticket blank.")
            if ticket:
                w.require_job(self.db, ticket)
            if not configured(self.prefix):
                return await self.send(
                    i,
                    self.card(
                        "AI is optional",
                        f"Check Yuki’s `/budget` and STUDIO_OPENAI_KEY. Legacy only • {self.prefix}AI_KEY. /{role} already works.",
                    ),
                )
            await i.response.defer(ephemeral=True, thinking=True)
            system = (
                f"You are {role.title()} for You Asked For This!, a Roblox co-op elevator contract game for one to six. "
                + w.TEAM[role][4]
                + " Reply in the user's language with short headings, under 170 words. Never claim access to tools or hidden project data."
            )
            if ticket:
                notes = self.db.execute(
                    "SELECT note FROM studio_notes WHERE ticket=? AND target=? ORDER BY id DESC LIMIT 2",
                    (ticket, role),
                ).fetchall()
                if notes:
                    system += "\nOwner handoff: " + " | ".join(row[0] for row in notes)
            result = await generate(system, question, database=self.db, prefix=self.prefix, style=depth)
            if not result:
                return await self.send(
                    i,
                    self.card(
                        "No draft returned",
                        "Check Yuki’s `/budget` and the daily limit. No saved advice changed.",
                    ),
                )
            if ticket:
                with self.db:
                    self.db.execute(
                        "INSERT OR REPLACE INTO specialist_notes VALUES(?,?,?,?,?)",
                        (role, ticket, question, result, int(time.time())),
                    )
            if share and social.linked(self.db, i.channel, self.owner):
                await i.channel.send(embed=social.card(role, safe(result, 3700)))
                return await i.followup.send("Posted in this room.", ephemeral=True)
            await self.send(
                i,
                self.card(
                    f"{w.TEAM[role][0]} {role.title()} • Advice"
                    + (f" saved to #{ticket}" if ticket else ""),
                    safe(result, 3700),
                ),
            )

        if role == "nova":

            @command(
                "nova_build", "Owner • Register a new revision for Echo and set Atlas’s task to testing"
            )
            async def revision(
                i: discord.Interaction,
                ticket: int,
                build: app_commands.Range[str, 1, 48],
                changes: app_commands.Range[str, 4, 350],
            ):
                if not await self.guard(i):
                    return
                w.note_build(self.db, ticket, build, changes)
                await self.send(i, *self.render(ticket))

        elif role == "mira":

            @command(
                "mira_design",
                "Owner • Save or replace this ticket’s art direction and preview the asset manifest",
            )
            async def design(
                i: discord.Interaction,
                ticket: int,
                asset: Literal["prop", "creature", "room", "tool"],
                palette: Literal["arcade", "midnight", "hazard", "garden"],
                concept: app_commands.Range[str, 4, 350],
                stage: Literal["concept", "modelling", "review", "ready"] = "concept",
            ):
                if not await self.guard(i):
                    return
                w.art_spec(self.db, ticket, asset, palette, concept, stage)
                await self.send(i, *self.render(ticket))

        elif role == "echo":

            @command("echo_check", "Owner • Record or update a manual QA result on Nova’s current build")
            async def check(
                i: discord.Interaction,
                ticket: int,
                build: app_commands.Range[str, 1, 48],
                scenario: Literal["solo", "team", "mobile", "leave", "reset", "specific"],
                outcome: Literal["pass", "fail", "blocked"],
                evidence: app_commands.Range[str, 1, 350],
            ):
                if not await self.guard(i):
                    return
                w.log_check(self.db, ticket, build, scenario, outcome, evidence)
                await self.send(i, *self.render(ticket))

        elif role == "sage":

            @command(
                "sage_log", "Owner • Log a unique batch of playtest runs, without player identifiers"
            )
            @app_commands.describe(
                batch="Unique label, e.g. alpha-01",
                started="Total runs started",
                completed="Runs completing the objective",
                extracted="Runs with at least one player extracted",
            )
            async def record(
                i: discord.Interaction,
                batch: app_commands.Range[str, 1, 50],
                started: int,
                completed: int,
                extracted: int,
            ):
                if not await self.guard(i):
                    return
                w.sample(self.db, batch, started, completed, extracted)
                await self.send(i, *self.render())

            @command("sage_batches", "Owner • Review the latest ten manual playtest batches")
            async def batches(i: discord.Interaction):
                if not await self.guard(i):
                    return
                rows = self.db.execute(
                    "SELECT sample,started,completed,extracted FROM sessions ORDER BY rowid DESC LIMIT 10"
                )
                text = "\n".join(
                    f"**{safe(k)}** • {n} runs · {c} completed · {e} extracted" for k, n, c, e in rows
                )
                await self.send(
                    i, self.card("📒 Playtest log", text or "No manual playtests yet. Use /sage_log.")
                )

            @command("sage_remove", "Owner • Remove a mistaken manual batch by its exact label")
            async def remove(
                i: discord.Interaction, batch: app_commands.Range[str, 1, 50], confirm: bool
            ):
                if not await self.guard(i):
                    return
                if not confirm:
                    raise ValueError("Nothing deleted. Select True to confirm.")
                with self.db:
                    if not self.db.execute(
                        "DELETE FROM sessions WHERE sample=?", (batch.strip().casefold(),)
                    ).rowcount:
                        raise ValueError("Batch not found. Check /sage_batches.")
                await self.send(i, *self.render())


if __name__ == "__main__":
    role = os.environ["STUDIO_ROLE"]
    app = Specialist(
        role,
        connect(os.getenv("DB_PATH", "relay.db")),
        int(os.environ["GUILD_ID"]),
        int(os.environ["OWNER_ID"]),
    )
    app.run(os.environ[role.upper() + "_TOKEN"])
