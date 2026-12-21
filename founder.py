"""Founder inbox and local recovery points."""

import asyncio, json, sqlite3, time, os, discord, io, hashlib
from typing import Literal
import ai_hub, pipeline, v7core as v, social


def inbox(d):
    lines = [
        f"**#{n}** {k} · <@{a}> · <t:{t}:R>"
        for n, k, a, t in d.execute(
            "SELECT id,kind,actor,at FROM requests WHERE state='pending' AND at>unixepoch()-86400 ORDER BY id LIMIT 10"
        )
    ]
    for n, s, _ in pipeline.queue(d):
        if s in ("review", "proposed"):
            lines.append(f"Ticket {n} • {s} • /proposal")
    for n, s in d.execute(
        "SELECT id,stage FROM patches WHERE stage IN ('ready','opened','queued paused','review paused') LIMIT 8"
    ):
        lines.append(f"Patch {n} • {s} • /patch")
    for r in ai_hub.TEAM:
        if ai_hub.pending(d, r):
            lines.append(f"{r} • /budget_approve")
    return "\n".join(lines)[:3000] or "You're caught up."


def screen(d, page):
    if page == "Approvals":
        return inbox(d)
    if page == "Development":
        return social.queue_text(d) + "\n/patch · /proposal · /patch_notes · /announcement"
    if page == "AI budget":
        return social.content(d, "ai-expenses") + "\n/budget · /route · /budget_approve"
    if page == "Security":
        return f"Local filters • {v.get(d,'mode','off')}\n/isla · /diagnose · /automod\n" + v.lines(
            d, "SELECT id,action,status FROM cases ORDER BY id DESC LIMIT 7"
        )
    if page == "Community":
        return (
            v.lines(
                d,
                "SELECT kind,count(*) FROM helpdesk WHERE stage IN ('open','paused','waiting') GROUP BY kind",
            )
            + "\n/support_queue · /award · /trending · /ticket_settings"
        )
    if page == "Settings":
        return f"XP • {v.get(d,'xp','1')} · Weekly voting • {v.get(d,'weekly','0')}\nLast verified backup • {v.get(d,'backup','none')}\n/studio_setting · /backup · /restore_preview · /emergency"
    if page == "History":
        return v.lines(d, "SELECT id,kind,state,result FROM requests ORDER BY id DESC LIMIT 12")
    live = [r for r in social.DESK if v.now() - float(social.get(d, "beat:" + r) or 0) < 120]
    if v.now() - int(v.get(d, "heartbeat", 0)) < 120:
        live.append("isla")
    total = d.execute("SELECT count(*) FROM helpdesk WHERE stage IN ('open','paused','waiting')").fetchone()[
        0
    ]
    pending = d.execute("SELECT count(*) FROM tickets WHERE state='pending'").fetchone()[0]
    return (
        ("⏸ Automation paused\n" if v.get(d, "pause") == "1" else "")
        + f"**{len(live)}/7** online · {', '.join(x.title() for x in live)}\n🎫 {total} support cases · 💡 {pending} feedback items\n\n**Founder inbox**\n"
        + inbox(d)
    )


class Console(discord.ui.View):
    def __init__(self, d):
        super().__init__(timeout=600)
        for label in (
            "Overview",
            "Approvals",
            "Development",
            "AI budget",
            "Community",
            "Security",
            "Settings",
            "History",
        ):
            x = discord.ui.Button(
                label=label,
                style=discord.ButtonStyle.primary if label == "Approvals" else discord.ButtonStyle.secondary,
            )

            async def show(i, name=label):
                if not v.owner(i):
                    return
                await i.response.edit_message(embed=v.card("🏢 " + name, screen(d, name)), view=Console(d))

            x.callback = show
            self.add_item(x)
        choices = [
            discord.SelectOption(label=f"#{n} • {k}", value=str(n))
            for n, k in d.execute(
                "SELECT id,kind FROM requests WHERE state='pending' AND at>unixepoch()-86400 ORDER BY id LIMIT 25"
            )
        ]
        if choices:
            select = discord.ui.Select(placeholder="Review a request", options=choices)

            @v.guard
            async def pick(i):
                await review(d, i, int(i.data["values"][0]))

            select.callback = pick
            self.add_item(select)


async def review(d, i, n):
    v.require(v.owner(i))
    item = v.one(d, "SELECT * FROM requests WHERE id=?", n)
    body = json.loads(item["body"])
    text = "\n".join(f"**{k}** • {v.safe(val)}" for k, val in body.items())
    view = discord.ui.View(timeout=180)
    for yes in (True, False):
        btn = discord.ui.Button(
            label="Approve" if yes else "Deny",
            style=discord.ButtonStyle.success if yes else discord.ButtonStyle.danger,
        )

        @v.guard
        async def decide(j, approve=yes):
            v.require(v.owner(j))
            if approve:
                v.active(d)
            v.choose(d, n, approve, j.user.id)
            await j.response.edit_message(
                embed=v.card(
                    f"#{n}",
                    "Approved • Check /control → History after the worker runs." if approve else "Denied.",
                ),
                view=None,
            )

        btn.callback = decide
        view.add_item(btn)
    if body.get("action") == "softban":
        text += "\n⚠ Deletes 24 hours of messages. Unban can fail."
    v.require(len(text) < 3650, "Too long for a safe review.")
    await v.reply(
        i,
        f"#{n} • {item['kind']} • {item['state']}",
        f"By <@{item['actor']}>\n" + text,
        view=view if item["state"] == "pending" else None,
    )


def register(a):
    d = a.db

    @a.tree.command(guild=a.guild, description="Founder • Studio control panel and decisions")
    async def control(i: discord.Interaction):
        v.require(v.owner(i))
        await v.reply(i, "🏢 DoubleG Studio", screen(d, "Overview"), view=Console(d))

    @a.tree.command(guild=a.guild, description="Founder • Review a single moderation or publication request")
    async def approval(i: discord.Interaction, number: int):
        await review(d, i, number)

    @a.tree.command(guild=a.guild, description="Founder • Toggle weekly votes, chat XP or automatic backup")
    async def studio_setting(
        i: discord.Interaction, setting: Literal["weekly", "xp", "daily_backup"], enabled: bool
    ):
        v.require(v.owner(i))
        v.put(d, setting, int(enabled))
        await v.reply(i, setting, str(enabled))

    @a.tree.command(
        guild=a.guild,
        description="Founder • Pause bot automation and budget. Native Discord rules stay independent",
    )
    async def emergency(i: discord.Interaction, action: Literal["pause", "resume"], confirm: bool = False):
        v.require(
            v.owner(i) and confirm,
            "Confirm to change studio automation. In-flight calls and native Discord rules can continue.",
        )
        with d:
            d.execute("INSERT OR REPLACE INTO v7 VALUES('pause',?)", (str(int(action == "pause")),))
            if action == "pause":
                d.execute("UPDATE ai_period SET paused=1")
                d.execute("DELETE FROM ai_review")
                d.execute(
                    "UPDATE requests SET state='denied',result='Emergency stop' WHERE state IN ('pending','approved')"
                )
                d.execute("UPDATE config SET v='' WHERE k='v6:meeting'")
                d.execute("UPDATE patches SET stage=stage||' paused' WHERE stage IN ('queued','review')")
        await v.reply(
            i,
            "Automation • " + action,
            "Resume the AI budget separately with /budget. Unlock channels with /unlockdown. Check /native_filters separately.",
        )


def snapshot(g):
    return dict(
        guild=g.id,
        at=v.now(),
        roles=[
            dict(
                id=r.id,
                name=r.name,
                permissions=str(r.permissions.value),
                position=r.position,
                colour=r.colour.value,
            )
            for r in g.roles
        ],
        channels=[
            dict(
                id=c.id,
                name=c.name,
                category=c.category_id,
                position=c.position,
                type=str(c.type),
                topic=getattr(c, "topic", None),
                permissions=[
                    (t.id, str(p.pair()[0].value), str(p.pair()[1].value)) for t, p in c.overwrites.items()
                ],
            )
            for c in g.channels
        ],
    )


def copy_db(path, out):
    tmp = out.with_suffix(".tmp")
    try:
        with sqlite3.connect(path) as source, sqlite3.connect(tmp) as dest:
            source.backup(dest)
            v.require(dest.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "Integrity check failed.")
        dest.close()
        source.close()
        os.chmod(tmp, 0o600)
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


backup_lock = asyncio.Lock()


async def backup(d, g):
    async with backup_lock:
        path = d.execute("PRAGMA database_list").fetchone()[2]
        v.require(path, "Persistent database required.")
        key = str(v.now())
        base = v.store_dir()
        data = json.dumps(snapshot(g), ensure_ascii=False, indent=2)
        await asyncio.to_thread(copy_db, path, base / (key + ".sqlite"))
        (base / (key + ".json")).write_text(data)
        v.put(d, "backup", key)
        for old in sorted(base.glob("[0-9]*.sqlite"))[:-3]:
            old.unlink()
            old.with_suffix(".json").unlink(missing_ok=True)
        return key


def recovery(b):
    @b.tree.command(
        guild=b.guild,
        description="Founder • Save a private verified SQLite backup and server layout on the volume",
    )
    async def backup_now(i: discord.Interaction):
        v.require(v.owner(i))
        await i.response.defer(ephemeral=True, thinking=True)
        key = await backup(b.db, i.guild)
        await v.reply(
            i,
            "Recovery point • " + key,
            "Integrity check passed. Last three copies retained on the same volume. Keep a separate Railway backup.",
        )

    @b.tree.command(
        guild=b.guild, description="Founder • Compare the saved structure with Discord without changing it"
    )
    async def restore_preview(i: discord.Interaction, number: str = None):
        v.require(v.owner(i))
        key = number or v.get(b.db, "backup")
        v.require(key.isdecimal() and len(key) <= 12, "Use /backup first.")
        p = v.store_dir() / (key + ".json")
        v.require(p.exists(), "Snapshot unavailable.")
        previous = json.loads(p.read_text())
        current = json.loads(json.dumps(snapshot(i.guild)))
        v.require(previous["guild"] == i.guild.id)
        report = []
        for name in ("roles", "channels"):
            before = {a["id"]: a for a in previous[name]}
            after = {a["id"]: a for a in current[name]}
            for n in before.keys() | after.keys():
                if before.get(n) != after.get(n):
                    report.append(
                        f"{name} • {n} • "
                        + ("missing" if n not in after else "new" if n not in before else "changed")
                    )
        await v.reply(
            i, "Preview • " + key, "\n".join(report) or "Layout matches.", file=discord.File(str(p))
        )
