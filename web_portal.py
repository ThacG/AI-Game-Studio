"""Optional web bridge on Yuki's event loop. Netlify verifies the user's provider identity."""

import hmac, os, time, json, logging
from collections import defaultdict
from aiohttp import web
import discord
import arcade, controls, console9
import ai_hub, logic, community, v7core as v

LOG = logging.getLogger("doubleg.web")


def rows(d, sql, *args):
    cursor = d.execute(sql, args)
    keys = [x[0] for x in cursor.description]
    return [dict(zip(keys, r)) for r in cursor]


def panel(d, g, m):
    uid = m.id
    total = community.score(d, uid)
    level, step = community.rank(total)
    root = v.founder(m)
    mod = v.staff(d, m, "mod")
    support = v.staff(d, m, "support")
    info = dict(
        name=m.display_name,
        uid=str(uid),
        avatar=str(m.display_avatar.url),
        server=g.name,
        guild=str(g.id),
        members=g.member_count,
        founder=root,
        moderator=mod,
        support=support,
        level=level,
        rank=v.LEVELS[step],
        xp=total,
        start=v.level_start(level),
        target=v.level_start(level + 1),
        badges=rows(
            d,
            "SELECT DISTINCT substr(source,1,instr(source,':')-1) badge FROM xp WHERE uid=? AND source NOT LIKE 'lookup:%' LIMIT 20",
            uid,
        ),
        tickets=rows(
            d,
            "SELECT id,kind,stage,cast(channel AS TEXT) channel FROM helpdesk WHERE uid=? ORDER BY id DESC LIMIT 40",
            uid,
        ),
        ideas=rows(
            d,
            "SELECT t.id,t.kind,t.body,t.state FROM tickets t JOIN creators c ON c.n=t.id WHERE c.uid=? ORDER BY t.id DESC LIMIT 50",
            uid,
        ),
        polls=rows(
            d,
            "SELECT p.n,p.summary,(SELECT count(*) FROM votes WHERE ticket=p.n) ups,(SELECT count(*) FROM against WHERE n=p.n) downs FROM published p JOIN polls q ON q.ticket=p.n JOIN tickets t ON t.id=p.n WHERE t.state='pending' ORDER BY p.n DESC LIMIT 40",
        ),
        leaders=[
            dict(name=u.display_name if (u := g.get_member(i)) else "Employee", xp=x, level=v.level_for(x))
            for i, x in d.execute("SELECT uid,total FROM chat_levels ORDER BY total DESC,uid LIMIT 20")
        ],
    )
    if support or mod:
        kinds = (["bug", "general"] if support else []) + (["appeal", "report"] if mod else [])
        info["queue"] = [
            t
            for t in rows(
                d,
                "SELECT id,kind,stage,priority,cast(channel AS TEXT) channel FROM helpdesk WHERE channel IS NOT NULL ORDER BY id DESC LIMIT 200",
            )
            if root or t["kind"] in kinds
        ]
    if mod:
        info["cases"] = rows(
            d, "SELECT id,action,cast(target AS TEXT) target,status,at FROM cases ORDER BY id DESC LIMIT 50"
        )
    if root:
        period = ai_hub.current(d)
        info.update(
            settings={
                k: v.get(d, k, default)
                for k, default in [
                    ("xp", "1"),
                    ("weekly", "0"),
                    ("limit", "2"),
                    ("cooldown", "60"),
                    ("idle", "48"),
                    ("mode", "off"),
                ]
            },
            team=list(ai_hub.TEAM),
            models=list(ai_hub.RATES),
            pins=dict(d.execute("SELECT role,model FROM ai_models")),
            period=period,
            cap=ai_hub.cap(period[2]) if period else 0,
            engine=ai_hub.mode(),
            configured=bool(ai_hub.configured()),
            usage=rows(
                d,
                "SELECT role,model,status,count(*) calls,sum(amount) amount,sum(inputs) inputs,sum(outputs) outputs FROM ai_calls WHERE period=? GROUP BY role,model,status",
                period[0] if period else -1,
            ),
            daily=rows(
                d,
                "SELECT date(at,'unixepoch') day,count(*) calls,sum(amount) amount FROM ai_calls WHERE at>unixepoch()-2592000 GROUP BY day ORDER BY day",
            ),
            approvals=rows(
                d,
                "SELECT id,kind,body,at FROM requests WHERE state='pending' AND at>unixepoch()-86400 ORDER BY id DESC LIMIT 30",
            ),
            audit=rows(d, "SELECT who,action,at FROM web_audit ORDER BY rowid DESC LIMIT 30"),
            tasks=rows(
                d, "SELECT id,kind,body,state FROM tickets WHERE state='pending' ORDER BY id DESC LIMIT 30"
            ),
        )
    info.update(controls.panel(d, g, m))
    info.update(console9.panel(d, g, m))
    return info


def change(d, g, m, x):
    action = x.get("action", "view")
    if action == "view":
        return
    v.require(x.get("guild") == str(g.id), "Server mismatch.")
    uid = m.id
    if action == "pitch":
        v.active(d)
        v.require(
            x.get("kind") in ("idea", "enemy", "modifier", "objective", "bug", "location")
            and isinstance(x.get("body"), str)
            and 1 <= len(x["body"].strip()) <= 250,
            "Check idea type and length.",
        )
        v.no_secret(x["body"])
        v.require(
            d.execute(
                "SELECT count(*) FROM web_audit WHERE who=? AND action='pitch' AND at>unixepoch()-60",
                (str(uid),),
            ).fetchone()[0]
            < 3,
            "Try again in a minute.",
        )
        logic.submit(d, x["kind"], x["body"], uid)
    elif action == "vote":
        v.active(d)
        v.require(isinstance(x.get("value"), bool))
        poll = v.one(d, "SELECT msg FROM polls JOIN published ON n=ticket WHERE n=?", int(x["id"]))
        v.require(community.vote(d, poll["msg"], uid, x["value"] is True), "Voting has closed.")
    else:
        v.require(v.founder(m), "Founder access required.")
        key = x.get("key")
        val = x.get("value")
        if action == "setting":
            v.require(isinstance(val, str) and key in ("xp", "weekly", "limit", "cooldown", "idle", "mode"))
            if key == "mode":
                v.require(val in ("off", "observe", "enforce"))
                if val != "off":
                    v.require(v.room(d, g, "security-alerts"), "Run /setup_v7 with Isla online first.")
            elif key in ("xp", "weekly"):
                v.require(val in ("1", "0"))
            else:
                low, high = {"limit": (1, 5), "cooldown": (15, 3600), "idle": (12, 720)}[key]
                v.require(val.isdigit() and low <= int(val) <= high)
            v.put(d, key, val)
        elif action == "model":
            v.require(key in ai_hub.TEAM and (val == "auto" or val in ai_hub.RATES))
            with d:
                d.execute("DELETE FROM ai_review WHERE role=?", (key,))
                if val == "auto":
                    d.execute("DELETE FROM ai_models WHERE role=?", (key,))
                else:
                    d.execute("INSERT OR REPLACE INTO ai_models VALUES(?,?)", (key, val))
        elif action == "budget":
            v.require(ai_hub.mode() == "openai", "OpenAI ledger is inactive.")
            v.require(isinstance(val, bool))
            if not val:
                v.active(d)
            with d:
                v.require(
                    d.execute(
                        "UPDATE ai_period SET paused=? WHERE id=? AND expires>unixepoch()",
                        (int(val), int(x["id"])),
                    ).rowcount,
                    "Budget expired.",
                )
        elif action == "review":
            v.require(val in ("accepted", "declined"))
            v.active(d)
            v.require(logic.review(d, int(x["id"]), val, m, g.owner_id), "Already reviewed or missing.")
        elif action == "approval":
            v.require(isinstance(val, bool))
            if val:
                v.active(d)
            v.choose(d, int(x["id"]), val, uid)
        else:
            raise ValueError("Unknown action.")
        action += f" {key if action in ('setting','model') else int(x['id'])} → {val}"
    with d:
        d.execute("INSERT INTO web_audit VALUES(?,?,unixepoch())", (str(uid), action))
        d.execute("DELETE FROM web_audit WHERE at<unixepoch()-2592000")


async def start(b):
    secret = os.getenv("STUDIO_BRIDGE_SECRET", "")
    if not secret:
        return
    if len(secret) < 32 or not secret.isascii():
        LOG.error("Web bridge disabled. Use a random ASCII secret of at least 32 characters.")
        return
    d = b.db
    with d:
        d.execute("CREATE TABLE IF NOT EXISTS web_audit(who TEXT,action TEXT,at INTEGER)")
    rate = defaultdict(int)

    async def handle(req):
        if not hmac.compare_digest(
            req.headers.get("Authorization", "").encode(), ("Bearer " + secret).encode()
        ):
            return web.json_response({"error": "Bridge authentication failed."}, status=401)
        g = b.client.get_guild(b.guild.id)
        if not b.client.is_ready() or not v.home(g):
            return web.json_response({"error": "Yuki is reconnecting."}, status=503)
        try:
            x = await req.json()
            v.require(isinstance(x, dict))
            if x.get("action") == "road9":
                return web.json_response(
                    {
                        "items": rows(
                            d,
                            "SELECT p.n,p.summary,coalesce(j.stage,t.state) stage,exists(SELECT 1 FROM polls q WHERE q.ticket=t.id) AND t.state='pending' voting FROM published p JOIN tickets t ON t.id=p.n LEFT JOIN jobs j ON j.ticket=t.id ORDER BY p.n DESC LIMIT 80",
                        )
                    }
                )
            if x.get("action") == "status9":
                return web.json_response(
                    {
                        "status": {
                            k: (v.now() - t < 150 if t else None) for k, t in console9.status(d).items()
                        },
                        "release":11,
                        "at": v.now(),
                    }
                )
            if x.get("action") == "public":
                u = arcade.one(d, "SELECT uid FROM players WHERE visible=1 AND tag=?", str(x.get("tag", "")))
                return web.json_response({"card": arcade.card(d, u) if u else None})
            uid = int(x["uid"])
            minute = int(time.time() // 60)
            if len(rate) > 1000:
                for k in list(rate):
                    if k[0] != minute:
                        del rate[k]
            rate[minute, uid] += 1
            v.require(rate[minute, uid] <= 40, "Wait a minute before trying again.")
            member = await g.fetch_member(uid)
            v.require(not member.bot and not member.pending, "Complete Discord membership screening.")
            a = x.get("action", "view")
            if a != "view":
                v.require(x.get("guild") == str(g.id), "Refresh your selected server.")
            if a == "v11":
                import mission11

                return web.json_response(mission11.run(d, member, x), headers={"Cache-Control": "no-store"})
            if a in ("bot9", "delegate9", "notify9", "read9", "apply9", "review9", "applications9", "retry9"):
                console9.action(d, g, member, x)
            elif a == "view" and x.get("clockIn") is True and v.get(d, "pause") != "1":
                arcade.interact(d, uid, {"action": "clock"})
            elif a in (
                "clock",
                "launch",
                "finish",
                "next",
                "bank",
                "share",
                "friend",
                "challenge",
                "remove",
                "buy",
                "dress",
                "publish",
                "star",
            ):
                v.active(d)
                arcade.interact(d, uid, x)
            elif a in (
                "open",
                "ticket",
                "comment",
                "moderate",
                "resolve",
                "snapshot",
                "restore",
                "configure",
            ):
                if a in ("open", "ticket"):
                    await controls.ticket(d, g, member, x)
                else:
                    controls.edit(d, g, member, x)
                with d:
                    d.execute(
                        "INSERT INTO web_audit VALUES(?,?,unixepoch())",
                        (str(uid), a + " " + str(x.get("kind", ""))[:20] + " " + str(x.get("id", ""))[:20]),
                    )
            else:
                change(d, g, member, x)
            return web.json_response(panel(d, g, member), headers={"Cache-Control": "no-store"})
        except discord.NotFound:
            return web.json_response({"error": "Join the DoubleG Discord to sync your account."}, status=403)
        except (ValueError, TypeError, KeyError, OverflowError) as exc:
            return web.json_response(
                {"error": str(exc) if type(exc) is ValueError and str(exc) else "Check your request."},
                status=400,
            )
        except Exception:
            LOG.exception("Web bridge error")
            return web.json_response(
                {"error": "Unable to refresh. Check Discord before retrying."}, status=503
            )

    app = web.Application(client_max_size=1100000)
    app.router.add_post("/studio", handle)

    async def health(req):
        return web.json_response(
            {"ready": bool(b.client.is_ready() and v.home(b.client.get_guild(b.guild.id)))}
        )

    app.router.add_get("/health", health)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "8080"))).start()
    b.client.web_runner = runner
