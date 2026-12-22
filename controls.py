"""Shared V8 management controls. Credentials and access grants are excluded from snapshots."""

import json, discord
from types import SimpleNamespace
import v7core as v, arcade, ai_hub, service
from arcade import one


def rows(d, q, *args):
    c = d.execute(q, args)
    return [dict(zip([k[0] for k in c.description], r)) for r in c]


def config(d):
    return {
        k: v.get(d, k, default)
        for k, default in dict(
            welcome8="",
            farewell8="",
            intake8="",
            filter="[]",
            cool="60",
            minxp="5",
            maxxp="10",
            early="1",
            watch="",
            **{"quota:" + k: str(n) for k, (_, n) in ai_hub.TEAM.items()},
            **{"effort:" + k: "auto" for k in ai_hub.TEAM},
        ).items()
    }


def panel(d, g, m):
    import social

    p = dict(
        arc=arcade.hub(d, m.id),
        road=rows(
            d,
            "SELECT n,summary,coalesce(j.stage,t.state) stage FROM published JOIN tickets t ON id=n LEFT JOIN jobs j ON j.ticket=n ORDER BY n DESC LIMIT 80",
        ),
        discussion=rows(
            d, "SELECT id,n,body FROM comments8 WHERE state='approved' ORDER BY id DESC LIMIT 120"
        ),
    )
    if v.founder(m):
        p.update(
            config8=config(d),
            rooms=[
                [str(c.id), c.name]
                for c in getattr(g, "text_channels", [])
                if hasattr(c, "permissions_for") and c.permissions_for(g.default_role).view_channel
            ],
            links={k: v.get(d, k) for k in ["mod", "support"]},
            roles8=[[str(r.id), r.name] for r in g.roles if not r.managed and r != g.default_role],
            backups=rows(d, "SELECT id,at FROM snapshots ORDER BY id DESC LIMIT 10"),
            beats={k: int(float(social.get(d, "beat:" + k) or 0)) for k in ai_hub.TEAM}
            | {"isla": int(v.get(d, "heartbeat", 0))},
            reviews=rows(d, "SELECT id,n,body FROM comments8 WHERE state='pending' ORDER BY id LIMIT 40"),
            events=rows(d, "SELECT at,detail FROM activity ORDER BY id DESC LIMIT 40"),
        )
    return p


def edit(d, g, m, x):
    a = x["action"]
    v.active(d)
    if a == "comment":
        body = x["body"].strip()
        v.require(2 <= len(body) <= 200 and one(d, "SELECT 1 FROM published WHERE n=?", int(x["id"])))
        v.no_secret(body)
        v.require(
            not one(d, "SELECT 1 FROM comments8 WHERE uid=? AND at>unixepoch()-30", m.id),
            "One comment per 30 seconds.",
        )
        with d:
            d.execute("INSERT INTO comments8(n,uid,body,at) VALUES(?,?,?,unixepoch())", (x["id"], m.id, body))
        return
    if a == "moderate":
        v.require(v.staff(d, m, "mod") and x["kind"] in ("warn", "timeout", "untimeout", "kick", "ban"))
        reason = x["body"].strip()
        v.require(2 <= len(reason) <= 240)
        target = int(x["target"])
        v.require(0 < target < 2**63 and target not in (g.owner_id, m.id))
        v.enqueue(
            d,
            "moderation",
            m.id,
            dict(
                action=x["kind"],
                target=target,
                reason=v.no_secret(reason),
                seconds=300 if x["kind"] == "timeout" else 0,
            ),
        )
        return
    v.require(v.founder(m))
    if a == "resolve":
        with d:
            d.execute(
                "UPDATE comments8 SET state=? WHERE id=?",
                ("approved" if x["value"] is True else "hidden", int(x["id"])),
            )
        return
    cfg = config(d)
    if a == "restore":
        v.require(x.get("before", cfg) == cfg, "Settings changed. Refresh before restoring.")
        changes = json.loads(v.one(d, "SELECT body FROM snapshots WHERE id=?", int(x["id"]))["body"])
    elif a == "snapshot":
        changes = {}
    else:
        changes = x["changes"]
    v.require(isinstance(changes, dict) and changes.keys() <= cfg.keys())
    cfg.update(changes)
    for k, val in changes.items():
        v.require(isinstance(val, str))
        if k == "filter":
            terms = json.loads(val)
            if isinstance(terms, list):
                terms = [w for w in terms if not isinstance(w, str) or w.strip()]
            v.require(
                isinstance(terms, list)
                and len(terms) <= 100
                and all(isinstance(w, str) and 3 <= len(w.strip()) <= 70 for w in terms),
                "Use at most 100 terms of 3–70 characters.",
            )
            changes[k] = json.dumps([w.strip().casefold() for w in terms])
        elif k == "watch":
            for i in val.split():
                c = g.get_channel(int(i))
                v.require(
                    isinstance(c, discord.TextChannel) and c.permissions_for(g.default_role).view_channel
                )
        elif k.endswith("8"):
            v.require(len(val) <= 650 and "@" not in val and "<" not in val)
            v.no_secret(val)
        elif k.startswith("effort:"):
            v.require(val in ("auto", "low", "medium", "high"))
        else:
            lo, hi = {"early": (0, 1), "cool": (15, 600), "minxp": (1, 10), "maxxp": (1, 10)}.get(k, (0, 100))
            v.require(
                val.isascii() and val.isdigit() and lo <= int(val) <= hi, "Value outside allowed range."
            )
    v.require(int(cfg["minxp"]) <= int(cfg["maxxp"]), "Minimum exceeds maximum.")
    with d:
        d.execute("INSERT INTO snapshots(at,body) VALUES(unixepoch(),?)", (json.dumps(config(d)),))
        d.execute(
            "DELETE FROM snapshots WHERE id NOT IN (SELECT id FROM snapshots ORDER BY id DESC LIMIT 10)"
        )
        d.executemany("INSERT OR REPLACE INTO v7 VALUES(?,?)", changes.items())
        if any(k.startswith("effort:") for k in changes):
            d.execute("DELETE FROM ai_review")


async def ticket(d, g, m, x):
    v.active(d)

    class Proxy:
        async def defer(self, **kw):
            pass

        async def send(self, **kw):
            embed = kw.get("embed")
            if embed and ("Check this step" in embed.title or "couldn't" in embed.title):
                raise ValueError(embed.description)

    i = SimpleNamespace(guild=g, user=m, response=Proxy(), followup=Proxy())
    i.response.is_done = lambda: True
    if x["action"] == "open":
        body = x["body"].strip()
        v.require(x["kind"] in service.FORMS and 3 <= len(body) <= 600)
        fields = [("Website request", v.no_secret(body))]
        if x.get("image"):
            import base64, io

            v.require(x["kind"] == "bug" and isinstance(x["image"], str))
            data = base64.b64decode(x["image"], validate=True)
            v.require(
                len(data) <= 700000 and data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"),
                "Attach a JPEG up to 700 KB.",
            )
            return await service.create(
                i, "bug", fields, screenshot=discord.File(io.BytesIO(data), filename="bug.jpg")
            )
        return await service.create(i, x["kind"], fields)
    t = v.one(d, "SELECT * FROM helpdesk WHERE id=?", int(x["id"]))
    i.channel = g.get_channel(t["channel"]) if t["channel"] else None
    v.require(
        i.channel and i.channel.overwrites_for(g.default_role).view_channel is False,
        "Ticket channel unavailable.",
    )
    op = x["kind"]
    text = x.get("body", "")
    v.require(
        op
        in (
            "assign",
            "claim",
            "unclaim",
            "pause",
            "resume",
            "close",
            "reopen",
            "request_info",
            "staff_note",
            "reply",
            "priority",
            "rate",
        )
    )
    if op == "assign":
        v.require(v.founder(m))
        return await service.handle(i, op, member=await g.fetch_member(int(text)))
    if op in ("staff_note", "reply"):
        v.require(2 <= len(text) <= 500)
        v.no_secret(text)
    elif op == "priority":
        v.require(text in ("normal", "high", "critical"))
    elif op == "rate":
        v.require(text in ("1", "2", "3", "4", "5"))
    else:
        text = ""
    await service.handle(i, op, text)
