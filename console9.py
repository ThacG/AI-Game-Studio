"""Guild-local controls, independent of bot credentials. No ACLs in snapshots."""

import lab11

import json, re
import discord
import v7core as v
import ai_hub, arcade

BOTS = (*ai_hub.TEAM, "isla")
COMMON = {"alias": "!", "activity": "", "chat": "1"}
DELEGATE = {"alias", "chat", "delay"}


def migrate(d):
    d.executescript("""
    CREATE TABLE IF NOT EXISTS edits9(id INTEGER PRIMARY KEY, who INTEGER, bot TEXT, at INTEGER, before TEXT, after TEXT);
    CREATE TABLE IF NOT EXISTS testers9(uid INTEGER PRIMARY KEY,device TEXT,note TEXT,state TEXT,at INTEGER);
    CREATE TABLE IF NOT EXISTS inbox9(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,note TEXT,at INTEGER,seen INTEGER DEFAULT 0,dm INTEGER DEFAULT 0);
    CREATE INDEX IF NOT EXISTS mine9 ON inbox9(uid,id);
    CREATE TABLE IF NOT EXISTS prefs9(uid INTEGER PRIMARY KEY,dm INTEGER);
    CREATE TRIGGER IF NOT EXISTS payout9 AFTER INSERT ON credits WHEN NEW.delta>0
    BEGIN INSERT INTO inbox9(uid,note,at) VALUES(NEW.uid,'+'||NEW.delta||' GG • '||NEW.ref,unixepoch()); END;
    CREATE TRIGGER IF NOT EXISTS ticket9 AFTER UPDATE OF stage ON helpdesk WHEN NEW.uid IS NOT NULL AND NEW.stage!=OLD.stage
    BEGIN INSERT INTO inbox9(uid,note,at) VALUES(NEW.uid,'Ticket #'||NEW.id||' • '||NEW.stage,unixepoch()); END;
    CREATE TRIGGER IF NOT EXISTS feedback9 AFTER UPDATE OF state ON tickets WHEN NEW.state!=OLD.state
    BEGIN INSERT INTO inbox9(uid,note,at) SELECT uid,'Idea #'||NEW.id||' • '||NEW.state,unixepoch() FROM creators WHERE n=NEW.id; END;
    CREATE TRIGGER IF NOT EXISTS challenge9 AFTER UPDATE OF challenge ON friends WHEN NEW.challenge IS NOT NULL AND NEW.challenge IS NOT OLD.challenge
    BEGIN INSERT INTO inbox9(uid,note,at) VALUES(NEW.b,'New friend challenge • '||NEW.challenge,unixepoch()); END;
    """)


def settings(d, bot):
    cfg = COMMON.copy()
    if bot != "isla":
        cfg.update(delay="3", limitAI="0", ai="1")
    cfg = {k: v.get(d, k + ":" + bot, val) for k, val in cfg.items()}
    if bot in ai_hub.TEAM:
        cfg.update(
            model=arcade.one(d, "SELECT model FROM ai_models WHERE role=?", bot, default="auto"),
            effort=v.get(d, "effort:" + bot, "auto"),
            quota=v.get(d, "quota:" + bot, str(ai_hub.TEAM[bot][1])),
        )
    if bot == "yuki":
        for k, val in dict(
            xp="1",
            weekly="0",
            limit="2",
            cooldown="60",
            idle="48",
            cool="60",
            minxp="5",
            maxxp="10",
            welcome8="",
            farewell8="",
            intake8="",
            early="1",
        ).items():
            cfg[k] = v.get(d, k, val)
    if bot == "isla":
        cfg.update(mode=v.get(d, "mode", "off"), watch=v.get(d, "watch"), filter=v.get(d, "filter", "[]"))
    return cfg


def access(d, m, bot):
    return v.founder(m) or any(
        group == v.get(d, "delegate:" + bot) and v.staff(d, m, group) for group in ("mod", "support")
    )


def status(d):
    import social

    return {
        k: int(float(social.get(d, "beat:" + k) or 0)) if k != "isla" else int(v.get(d, "heartbeat", 0))
        for k in BOTS
    }


def panel(d, g, m):
    u = m.id
    root = v.founder(m)
    cfg = {}
    for bot in BOTS:
        if access(d, m, bot):
            cfg[bot] = {k: val for k, val in settings(d, bot).items() if root or k in DELEGATE}
    out = dict(
        v9=True,
        botConfig=cfg,
        beats=status(d),
        serverTime=v.now(),
        inbox=d.execute(
            "SELECT id,note,at,seen,dm FROM inbox9 WHERE uid=? ORDER BY id DESC LIMIT 50", (u,)
        ).fetchall(),
        notify=bool(arcade.one(d, "SELECT dm FROM prefs9 WHERE uid=?", u)),
        applying=(v.get(d, "applications", "0") == "1" or lab11.playtest(d)),
        application=arcade.one(d, "SELECT state FROM testers9 WHERE uid=?", u),
    )
    if root:
        out.update(
            delegates={b: v.get(d, "delegate:" + b, "off") for b in BOTS},
            baseModels={k: val[0] for k, val in ai_hub.TEAM.items()},
            applicants=d.execute(
                "SELECT cast(uid AS TEXT),device,note,state,at FROM testers9 ORDER BY state='pending' DESC,at DESC LIMIT 80"
            ).fetchall(),
            retries=d.execute(
                "SELECT cast(uid AS TEXT),dirty FROM players WHERE dirty>0 ORDER BY dirty LIMIT 40"
            ).fetchall(),
            history9=[
                dict(id=i, who=str(w), bot=b, at=t, before=json.loads(old), after=json.loads(new))
                for i, w, b, t, old, new in d.execute(
                    "SELECT id,who,bot,at,before,after FROM edits9 ORDER BY id DESC LIMIT 15"
                )
            ],
            chatEnabled=__import__("social").enabled(),
            usage9=d.execute(
                "SELECT role,date(at,'unixepoch'),count(*),sum(amount),sum(coalesce(inputs,0)+coalesce(outputs,0)) FROM ai_calls WHERE at>=unixepoch()-2592000 GROUP BY 1,2"
            ).fetchall(),
        )
    return out


BOUNDS = dict(
    delay=(1, 120),
    limitAI=(0, 10000),
    quota=(0, 100),
    minxp=(1, 10),
    maxxp=(1, 10),
    cool=(15, 600),
    limit=(1, 5),
    cooldown=(15, 3600),
    idle=(12, 720),
)


def check(d, g, key, val):
    v.require(isinstance(val, str), "Enter a text value.")
    if key in BOUNDS:
        lo, hi = BOUNDS[key]
        v.require(
            re.fullmatch("[0-9]{1,5}", val) and lo <= int(val) <= hi, f"Choose a number from {lo} to {hi}."
        )
        return str(int(val))
    if key in ("chat", "ai", "xp", "weekly", "early"):
        v.require(val in ("0", "1"))
    elif key == "alias":
        v.require(val in ("!", "?", "."), "Choose !, ? or .")
    elif key == "activity" or key.endswith("8"):
        v.require(
            len(val) <= (80 if key == "activity" else 650)
            and "@" not in val
            and "<" not in val
            and (key != "activity" or "\n" not in val),
            "Remove mentions or shorten the message.",
        )
        v.no_secret(val)
    elif key == "watch":
        ids = val.split()
        v.require(len(ids) <= 60, "Select at most 60 public rooms.")
        for i in ids:
            c = g.get_channel(int(i))
            v.require(
                isinstance(c, discord.TextChannel) and c.permissions_for(g.default_role).view_channel,
                "Choose public text channels only.",
            )
    elif key == "filter":
        words = json.loads(val)
        v.require(
            isinstance(words, list)
            and len(words) <= 100
            and all(isinstance(w, str) and 3 <= len(w.strip()) <= 70 for w in words),
            "Use up to 100 terms of 3–70 characters.",
        )
        return json.dumps(list(dict.fromkeys(w.strip().casefold() for w in words)), ensure_ascii=False)
    elif key == "mode":
        v.require(val in ("off", "observe", "enforce"))
        if val != "off":
            v.require(
                v.room(d, g, "security-alerts") and int(v.get(d, "heartbeat", 0)) > v.now() - 150,
                "Check /setup_v9 and Isla’s connection first.",
            )
    elif key == "effort":
        v.require(val in ("auto", "low", "medium", "high"))
    elif key == "model":
        v.require(val == "auto" or val in ai_hub.RATES)
    else:
        raise ValueError("Unsupported setting.")
    return val


def save(d, g, m, x):
    bot = x["bot"]
    v.require(bot in BOTS and access(d, m, bot), "Ask a founder for access to this bot.")
    cfg = settings(d, bot)
    changes = x["changes"]
    v.require(
        isinstance(changes, dict) and changes and changes.keys() <= cfg.keys(), "Choose valid settings."
    )
    v.require(v.founder(m) or changes.keys() <= DELEGATE)
    before = {k: cfg[k] for k in changes}
    v.require(x.get("previous") == before, "These settings changed. Refresh and review them again.")
    after = {k: check(d, g, k, val) for k, val in changes.items()}
    values = cfg | after
    if bot == "yuki":
        v.require(int(values["minxp"]) <= int(values["maxxp"]), "Minimum XP cannot exceed maximum XP.")
    for k, val in after.items():
        if k == "model":
            d.execute("DELETE FROM ai_models WHERE role=?", (bot,))
            if val != "auto":
                d.execute("INSERT INTO ai_models VALUES(?,?)", (bot, val))
        else:
            key = k + ":" + bot if k in ("delay", "limitAI", "ai", "quota", "effort", *COMMON) else k
            d.execute("INSERT OR REPLACE INTO v7 VALUES(?,?)", (key, val))
    if {"model", "effort", "quota", "ai", "limitAI"} & after.keys():
        d.execute("DELETE FROM ai_review WHERE role=?", (bot,))
    d.execute(
        "INSERT INTO edits9(who,bot,at,before,after) VALUES(?,?,unixepoch(),?,?)",
        (m.id, bot, json.dumps(before), json.dumps(after)),
    )
    d.execute("DELETE FROM edits9 WHERE id NOT IN (SELECT id FROM edits9 ORDER BY id DESC LIMIT 30)")
    return bot + " • " + ", ".join(after)


def action(d, g, m, x):
    a = x["action"]
    u = m.id
    v.require(x.get("guild") == str(g.id) and v.home(g))
    with d:
        d.execute("BEGIN IMMEDIATE")
        detail = ""
        if a == "read9":
            d.execute("UPDATE inbox9 SET seen=1 WHERE uid=? AND id<=?", (u, int(x["id"])))
        elif a == "notify9":
            v.require(type(x["value"]) is bool)
            d.execute("UPDATE inbox9 SET dm=-1 WHERE uid=? AND dm=0", (u,))
            d.execute("INSERT OR REPLACE INTO prefs9 VALUES(?,?)", (u, x["value"]))
        elif a == "apply9":
            v.active(d)
            v.require((v.get(d, "applications") == "1" or lab11.playtest(d)), "Applications are closed.")
            device = x["device"]
            note = x["note"].strip()
            v.require(
                device in ("Android", "iOS", "PC", "Console") and 10 <= len(note) <= 350,
                "Choose a device and enter 10–350 characters.",
            )
            v.no_secret(note)
            v.require(
                d.execute(
                    "INSERT OR IGNORE INTO testers9 VALUES(?,?,?,'pending',unixepoch())", (u, device, note)
                ).rowcount,
                "You already applied.",
            )
            lab11.hit(d, u, "playtest")
        elif a == "bot9":
            v.active(d)
            detail = save(d, g, m, x)
        else:
            v.require(v.founder(m))
            if a == "delegate9":
                bot, group = x["bot"], x["value"]
                v.require(bot in BOTS and group in ("off", "mod", "support"))
                v.require(group == "off" or v.get(d, group), "Bind the staff role in /setup_v9 first.")
                d.execute("INSERT OR REPLACE INTO v7 VALUES(?,?)", ("delegate:" + bot, group))
                detail = bot + " → " + group
            elif a == "applications9":
                v.require(type(x["value"]) is bool)
                d.execute("INSERT OR REPLACE INTO v7 VALUES('applications',?)", (str(int(x["value"])),))
                detail = "open" if x["value"] else "closed"
            elif a == "review9":
                status = x["value"]
                v.require(status in ("accepted", "declined"))
                who = int(x["id"])
                v.require(
                    d.execute(
                        "UPDATE testers9 SET state=?,at=unixepoch() WHERE uid=? AND state='pending'",
                        (status, who),
                    ).rowcount,
                    "Already reviewed.",
                )
                d.execute(
                    "INSERT INTO inbox9(uid,note,at) VALUES(?,?,unixepoch())",
                    (who, "Playtest application • " + status),
                )
                detail = str(who) + " " + status
            elif a == "retry9":
                v.active(d)
                who = int(x["id"])
                v.require(
                    d.execute("UPDATE players SET dirty=1 WHERE uid=? AND dirty>0", (who,)).rowcount,
                    "No pending role sync.",
                )
                detail = str(who)
            else:
                raise ValueError("Unknown action.")
        d.execute("INSERT INTO web_audit VALUES(?,?,unixepoch())", (str(u), a + " " + detail))


async def deliver(d, g):
    with d:
        d.execute("DELETE FROM inbox9 WHERE at<unixepoch()-2592000")
        if arcade.one(d, "SELECT 1 FROM sqlite_master WHERE name='web_audit'"):
            d.execute("DELETE FROM web_audit WHERE at<unixepoch()-2592000")
        pending = d.execute(
            "SELECT i.uid,max(i.id),count(*) FROM inbox9 i JOIN prefs9 p ON i.uid=p.uid WHERE i.dm=0 AND p.dm=1 AND i.at>unixepoch()-86400 GROUP BY i.uid ORDER BY 2 LIMIT 4"
        ).fetchall()
    for uid, last, count in pending:
        m = g.get_member(uid)
        if not arcade.one(d, "SELECT dm FROM prefs9 WHERE uid=?", uid):
            continue
        with d:
            d.execute("UPDATE inbox9 SET dm=2 WHERE uid=? AND id<=? AND dm=0", (uid, last))
        try:
            if not m:
                m = await g.fetch_member(uid)
            await m.send(
                f"DoubleG Studio • {count} new update(s). Check your private inbox at https://doubleg.cc/inbox",
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            continue
        with d:
            d.execute("UPDATE inbox9 SET dm=1 WHERE uid=? AND id<=? AND dm=2", (uid, last))


async def presence(client, d, bot):
    label = v.get(d, "activity:" + bot)
    if label == getattr(client, "label9", ""):
        return
    await client.change_presence(activity=discord.Game(name=label) if label else None)
    client.label9 = label
