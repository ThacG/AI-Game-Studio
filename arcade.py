"""V8. All economy writes use a serialised SQLite transaction. No client scores."""

import datetime, json, re, secrets, time, math
from pathlib import Path
import quickjs
import v7core as v
import discord

RULES = Path(__file__).with_name("engine.mjs").read_text().replace("export ", "")
SITE = "https://doubleg.cc"
TEAM = "Yuki Atlas Nova Mira Echo Sage Isla".split()
ROLES = {
    "first": "🐣 First Day",
    "chicken": "🐔 Chicken Negotiator",
    "rex": "🦖 Dinosaur Survivor",
    "century": "🛗 Elevator Enthusiast",
    "oops": "💀 Occupational Hazard",
    "fast": "⚡ Speedrunner",
    "perfect": "👻 Untouchable",
    "rare": "🎰 Against All Odds",
    "weekly": "🏆 Employee of the Week",
    "ceo": "👑 CEO of Chaos",
    "raid": "🐲 Lift Defender",
    "streak": "🔥 On a Roll",
    "early": "🌟 Day Zero",
    "violet": "Violet Shift",
    "gold": "Golden Shift",
}
SHOP = {
    "cyan": 250,
    "banner": 500,
    "violet": 750,
    "frame": 1000,
    "title": 1500,
    "skin": 2000,
    "motion": 3000,
    "gold": 5000,
    "legend": 10000,
    "plate": 25000,
}


def migrate(d):
    d.executescript("""
 CREATE TABLE IF NOT EXISTS raid10(week INTEGER,uid INTEGER,hits INTEGER,PRIMARY KEY(week,uid));
 CREATE TABLE IF NOT EXISTS players(uid INTEGER UNIQUE,num INTEGER PRIMARY KEY AUTOINCREMENT,tag TEXT UNIQUE,stats TEXT,visible INTEGER DEFAULT 0,dirty INTEGER DEFAULT 1);
 CREATE TABLE IF NOT EXISTS credits(uid INTEGER,ref TEXT,delta INTEGER,at INTEGER,PRIMARY KEY(uid,ref));
 CREATE TABLE IF NOT EXISTS shifts(uid INTEGER PRIMARY KEY,body TEXT);
 CREATE TABLE IF NOT EXISTS records(uid INTEGER,day INTEGER,mode TEXT,score INTEGER,floor INTEGER,PRIMARY KEY(uid,day,mode));
 CREATE TABLE IF NOT EXISTS builds(code TEXT PRIMARY KEY,uid INTEGER,at INTEGER);
 CREATE TABLE IF NOT EXISTS stars(code TEXT,uid INTEGER,PRIMARY KEY(code,uid));
 CREATE TABLE IF NOT EXISTS friends(a INTEGER,b INTEGER,challenge TEXT,PRIMARY KEY(a,b));
 CREATE TABLE IF NOT EXISTS comments8(id INTEGER PRIMARY KEY,n INTEGER,uid INTEGER,body TEXT,at INTEGER,state TEXT DEFAULT 'pending');
 CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY,at INTEGER,body TEXT);
 CREATE INDEX IF NOT EXISTS winners ON records(day,mode,score);
 """)

    import console9

    console9.migrate(d)
    import mission11

    mission11.migrate(d)


def one(d, q, *args, default=None):
    row = d.execute(q, args).fetchone()
    return row[0] if row else default


def day():
    return v.now() // 86400


def monday(n):
    return n - (n + 3) % 7


def codeof(n):
    out = ""
    for k in [5, 10, 10, 10, 6]:
        out += str(n % k)
        n //= k
    return out


def daily(n):
    return (n * 48271 + 1337) % 2147483646 + 1


def profile(d, u):
    return json.loads(one(d, "SELECT stats FROM players WHERE uid=?", u, default="{}"))


def init(d, u):
    if not one(d, "SELECT 1 FROM players WHERE uid=?", u):
        d.execute("INSERT INTO players(uid,tag,stats) VALUES(?,?,?)", (u, secrets.token_hex(5), "{}"))


def balance(d, u):
    return one(d, "SELECT coalesce(sum(delta),0) FROM credits WHERE uid=?", u)


def pay(d, u, ref, amount):
    return d.execute("INSERT OR IGNORE INTO credits VALUES(?,?,?,unixepoch())", (u, ref, amount)).rowcount


def save(d, u, s):
    d.execute("UPDATE players SET stats=?,dirty=1 WHERE uid=?", (json.dumps(s), u))


def stamp(s, key):
    if key not in s.setdefault("badges", []):
        s["badges"].append(key)


def earned(d, u, s):
    if v.get(d, "early", "1") == "1":
        stamp(s, "early")
    for n, kind, state in d.execute(
        'SELECT id,kind,state FROM tickets JOIN creators ON n=id WHERE uid=? AND state="accepted"', (u,)
    ):
        pay(d, u, "accepted:" + str(n), 100 if kind == "bug" else 250)
    if one(d, "SELECT 1 FROM sqlite_master WHERE name='jobs'"):
        for (n,) in d.execute(
            "SELECT n FROM creators JOIN jobs ON n=ticket WHERE uid=? AND stage='released'", (u,)
        ):
            pay(d, u, "shipped:" + str(n), 1000)


def play(opts, keys):
    v.require(isinstance(keys, str) and re.fullmatch("[0-9a-z]{1,1080}", keys), "Invalid input log.")
    c = quickjs.Context()
    c.set_memory_limit(12_000_000)
    c.set_time_limit(0.55)
    c.eval(RULES)
    c.set("options", json.dumps(opts))
    c.set("keys", keys)
    try:
        return json.loads(c.eval("JSON.stringify(outcome(JSON.parse(options),keys))"))
    except quickjs.JSException:
        raise ValueError("Replay failed. Refresh your pass.")


def floor(r):
    n = r["floor"]
    seed = (r["base"] + 7919 * (n - 1)) % 2147483646 + 1 if n > 1 else r["base"]
    code = r["custom"] or codeof(seed)
    if r["perks"][9] and n > 1:
        code = code[:3] + str((int(code[3]) + 5) % 10) + code[4]
    r.update(
        seed=seed,
        code=code,
        phase="play",
        at=time.time(),
        nonce=secrets.token_hex(12),
        offers=[(seed + i) % 10 for i in (0, 3, 7)],
    )


def raid(d, u):
    week = monday(day())
    total, players = d.execute(
        "SELECT coalesce(sum(hits),0),count(*) FROM raid10 WHERE week=?", (week,)
    ).fetchone()
    mine = one(d, "SELECT hits FROM raid10 WHERE week=? AND uid=?", week, u, default=0)
    return dict(
        week=week,
        goal=100,
        total=total,
        mine=mine,
        players=players,
        name=["Checkout Rex", "The Lift Kraken", "Captain Cluck"][(week // 7) % 3],
    )


def raid_hit(d, u, s, boss):
    today = day()
    if s.get("lastClear") != today:
        s["streak"] = s.get("streak", 0) + 1 if s.get("lastClear") == today - 1 else 1
        s["lastClear"] = today
        if s["streak"] >= 3:
            stamp(s, "streak")
    week = monday(today)
    d.execute(
        "INSERT INTO raid10 VALUES(?,?,?) ON CONFLICT(week,uid) DO UPDATE SET hits=hits+excluded.hits",
        (week, u, 5 if boss else 1),
    )
    state = raid(d, u)
    if state["mine"] >= 10:
        stamp(s, "raid")
    # Include early contributors as well as people joining after victory.
    if state["total"] - (5 if boss else 1) >= state["goal"]:
        if state["mine"] == (5 if boss else 1):
            pay(d, u, "raid:" + str(week), 250)
    elif state["total"] >= state["goal"]:
        d.execute(
            "INSERT OR IGNORE INTO credits(uid,ref,delta,at) SELECT uid,?,250,unixepoch() FROM raid10 WHERE week=?",
            ("raid:" + str(week), week),
        )


def run(d, u, s, x):
    a = x["action"]
    now = time.time()
    today = day()
    week = monday(today)
    r = json.loads(one(d, "SELECT body FROM shifts WHERE uid=?", u, default="{}"))
    if a == "launch":
        v.require(x.get("version", 10) == 10, "Refresh to use the current game engine.")
        v.require(now - r.get("at", 0) > 1, "Wait a moment.")
        mode = x["mode"]
        v.require(mode in ("daily", "shift", "workshop"))
        hero = x.get("hero", 0)
        v.require(
            type(hero) == int and 0 <= hero <= min(6, s.get("wins", 0) // 3), "Unlock this employee first."
        )
        custom = x.get("code", "") if mode == "workshop" else ""
        if mode == "workshop":
            v.require(isinstance(custom, str) and re.fullmatch("[0-4][0-9]{3}[0-5]", custom))
        base = (
            daily(today)
            if mode == "daily"
            else (int(custom) + 1) * 7919 if custom else secrets.randbelow(2147483645) + 1
        )
        r = dict(
            version=10,
            base=base,
            mode=mode,
            hero=0 if mode == "daily" else hero,
            floor=1,
            perks=[0] * 10,
            custom=custom,
            pot=0,
            points=0,
            day=today,
        )
        floor(r)
    else:
        v.require(
            r and r["nonce"] == x.get("nonce") and now - r["at"] < 900,
            "Run expired or already submitted. Refresh.",
        )
        if a == "finish":
            v.require(r.get("version", 10) == x.get("version", 10), "Engine changed. Reload the saved run.")
            v.require(r["phase"] == "play")
            result = play(
                {k: r[k] for k in ("seed", "code", "hero", "floor", "perks", "version") if k in r}, x["keys"]
            )
            v.require(
                result["done"] and now - r["at"] + 0.5 >= result["t"] / 12,
                "Incomplete or implausibly fast replay.",
            )
            r.update(phase=result["done"], nonce=secrets.token_hex(12), at=now)
            if r["phase"] == "lost":
                s["clean"] = 0
                s["losses"] = s.get("losses", 0) + 1
                if s["losses"] >= 100:
                    stamp(s, "oops")
                r["pot"] = 0
            else:
                n = r["floor"]
                code = r["code"]
                boss = n % 5 == 0
                if r["custom"]:
                    s["proof"] = code
                else:
                    raid_hit(d, u, s, boss)
                    import lab11

                    lab11.hit(d, u, "clear")
                    pts = 100 + max(0, 480 - result["t"]) + 50 * (result["damage"] == 0) + 200 * boss
                    r["points"] += pts
                    mult = next(
                        m
                        for f, m in [(30, 20), (20, 10), (15, 7), (10, 4), (5, 2), (3, 1.5), (1, 1)]
                        if n >= f
                    )
                    r["pot"] += int(
                        (20 + int(code[0]) * 5 + int(code[4]) * 4 + 100 * boss)
                        * mult
                        * (1 + 0.2 * r["perks"][8] + 0.5 * result["bonus"])
                    )
                    s["best"] = max(s.get("best", 0), n)
                    s["clean"] = s.get("clean", 0) + 1 if result["damage"] == 0 else 0
                    for k, z in [
                        ("wins", 1),
                        ("chickens", result["got"] if code[1] == "0" else 0),
                        ("rex", int(code[3] == "0")),
                        ("bosses", int(boss)),
                        (TEAM[r["hero"]], 1),
                    ]:
                        s[k] = s.get(k, 0) + z
                    for k, yes in [
                        ("first", True),
                        ("perfect", s["clean"] >= 5),
                        ("fast", result["t"] <= 120 and r["mode"] == "daily"),
                        ("century", s["wins"] >= 100),
                        ("chicken", s["chickens"] >= 100),
                        ("rex", s["rex"] >= 50),
                        ("ceo", n >= 50),
                        ("rare", int(code[0]) + int(code[4]) + int(code[3]) // 3 >= 12),
                    ]:
                        if yes:
                            stamp(s, k)
                    for k, date, count, amount in [("daily", today, 3, 150), ("week", week, 20, 500)]:
                        s[k] = [date, (s.get(k, [0, 0])[1] if s.get(k, [0])[0] == date else 0) + 1]
                        if s[k][1] >= count:
                            pay(d, u, k + str(date), amount)
                    if (
                        one(
                            d,
                            "SELECT count(*) FROM credits WHERE uid=? AND ref LIKE 'find:%' AND at>=?",
                            u,
                            today * 86400,
                        )
                        < 10
                    ):
                        pay(d, u, "find:" + code, 15)
                    d.execute(
                        "INSERT INTO records VALUES(?,?,?,?,?) ON CONFLICT(uid,day,mode) DO UPDATE SET score=max(score,excluded.score),floor=max(floor,excluded.floor)",
                        (u, r["day"], r["mode"], r["points"], n),
                    )
        else:
            v.require(r["phase"] == "won" and not r["custom"])
            if a == "bank":
                amount = max(
                    0,
                    min(
                        3000
                        - one(
                            d,
                            "SELECT coalesce(sum(delta),0) FROM credits WHERE uid=? AND ref LIKE 'bank:%' AND at>=?",
                            u,
                            today * 86400,
                        ),
                        r["pot"],
                    ),
                )
                pay(d, u, "bank:" + r["nonce"], amount)
                r.update(phase="banked", paid=amount)
            else:
                idx = x["perk"]
                v.require(type(idx) == int and idx in r["offers"])
                r["perks"][idx] += 1
                r["floor"] += 1
                floor(r)
    d.execute("INSERT OR REPLACE INTO shifts VALUES(?,?)", (u, json.dumps(r)))
    return r


def card(d, u):
    row = d.execute("SELECT num,tag,stats FROM players WHERE uid=?", (u,)).fetchone()
    if not row:
        return {}
    num, tag, body = row
    s = json.loads(body)
    return dict(
        num=num,
        tag=tag,
        **{
            k: s[k]
            for k in [
                "wins",
                "best",
                "badges",
                "outfit",
                "hero",
                "rex",
                "bosses",
                "chickens",
                "losses",
                *TEAM,
            ]
            if k in s
        },
    )


def board(d, start, mode=None, end=None):
    return [
        dict(tag=t, score=p, floor=f)
        for t, p, f in d.execute(
            'SELECT CASE WHEN visible THEN tag ELSE "Private" END,max(score),max(floor) FROM records JOIN players USING(uid) WHERE day BETWEEN ? AND ? AND (? IS NULL OR mode=?) GROUP BY uid ORDER BY max(score) DESC,uid LIMIT 20',
            (start, end or day(), mode, mode),
        )
    ]


def settle(d):
    end = monday(day())
    for w in range(end - 7 * 12, end + 1, 7):
        if w == end or one(d, "SELECT 1 FROM records WHERE day BETWEEN ? AND ?", w - 7, w - 1):
            settle_week(d, w)


def settle_week(d, w):
    if one(d, "SELECT 1 FROM v7 WHERE k=?", "winner:" + str(w)):
        return
    u = one(
        d,
        "SELECT uid FROM records WHERE day BETWEEN ? AND ? GROUP BY uid ORDER BY max(score) DESC,uid LIMIT 1",
        w - 7,
        w - 1,
    )
    d.execute("INSERT INTO v7 VALUES(?,?)", ("winner:" + str(w), str(u or 0)))
    if u:
        pay(d, u, "weekly:" + str(w), 2000)
        s = profile(d, u)
        stamp(s, "weekly")
        save(d, u, s)


def hub(d, u):
    s = profile(d, u)
    today = day()
    return dict(
        raid=raid(d, u),
        races=dict(
            d.execute(
                """SELECT p.tag,coalesce(r.score,0) FROM friends f JOIN players p ON p.uid=f.b
           LEFT JOIN records r ON r.uid=p.uid AND r.day=? AND r.mode='daily'
           WHERE f.a=? AND p.visible AND EXISTS(SELECT 1 FROM friends b WHERE b.a=f.b AND b.b=f.a) LIMIT 120""",
                (today, u),
            )
        ),
        personal=one(
            d, "SELECT score FROM records WHERE uid=? AND day=? AND mode='daily'", u, today, default=0
        ),
        me=card(d, u),
        stats=s,
        visible=bool(one(d, "SELECT visible FROM players WHERE uid=?", u)),
        balance=balance(d, u),
        ledger=d.execute(
            "SELECT ref,delta,at FROM credits WHERE uid=? ORDER BY rowid DESC LIMIT 12", (u,)
        ).fetchall(),
        shop=SHOP,
        roles=ROLES,
        day=today,
        week=monday(today),
        daily=codeof(daily(today)),
        today=board(d, today, "daily"),
        weekly=board(d, monday(today)),
        monthly=board(d, today - (datetime.date(1970, 1, 1) + datetime.timedelta(days=today)).day + 1),
        builds=d.execute(
            'SELECT b.code,CASE WHEN visible THEN tag ELSE "Private" END,(SELECT count(*) FROM stars WHERE code=b.code),exists(SELECT 1 FROM stars WHERE code=b.code AND uid=?) FROM builds b JOIN players USING(uid) ORDER BY 3 DESC,b.at DESC LIMIT 80',
            (u,),
        ).fetchall(),
        friends=d.execute(
            'SELECT p.tag,CASE WHEN f.a=? THEN "outgoing" ELSE "incoming" END,exists(SELECT 1 FROM friends WHERE a=f.b AND b=f.a),f.challenge FROM friends f JOIN players p ON p.uid=CASE WHEN f.a=? THEN f.b ELSE f.a END WHERE (f.a=? OR f.b=?) AND visible LIMIT 120',
            (u, u, u, u),
        ).fetchall(),
        active=json.loads(one(d, "SELECT body FROM shifts WHERE uid=?", u, default="null")),
    )


def interact(d, u, x):
    a = x["action"]
    res = {}
    with d:
        d.execute("BEGIN IMMEDIATE")
        init(d, u)
        s = profile(d, u)
        if a in ("launch", "finish", "next", "bank"):
            res = run(d, u, s, x)
        elif a == "clock":
            pay(d, u, "login:" + str(day()), 25)
            earned(d, u, s)
        elif a == "buy":
            k = x["item"]
            v.require(
                k in SHOP and k not in s.setdefault("owned", []) and balance(d, u) >= SHOP[k],
                "Already owned or insufficient credits.",
            )
            pay(d, u, "shop:" + k, -SHOP[k])
            s["owned"].append(k)
            if k in ROLES:
                stamp(s, k)
        elif a == "dress":
            k = x["item"]
            v.require(k in s.get("owned", []))
            out = s.setdefault("outfit", [])
            out.remove(k) if k in out else out.append(k)
        elif a == "share":
            v.require(type(x["visible"]) == bool)
            d.execute("UPDATE players SET visible=? WHERE uid=?", (int(x["visible"]), u))
            if not x["visible"]:
                d.execute("DELETE FROM friends WHERE a=? OR b=?", (u, u))
        elif a == "publish":
            code = s.get("proof")
            v.require(code and code == x["code"], "Clear this workshop floor first.")
            v.require(
                one(d, "SELECT count(*) FROM builds WHERE uid=? AND at>unixepoch()-86400", u) < 5,
                "Five publications per day.",
            )
            v.require(
                d.execute("INSERT OR IGNORE INTO builds VALUES(?,?,unixepoch())", (code, u)).rowcount,
                "Already published.",
            )
        elif a == "star":
            code = x["code"]
            creator = one(d, "SELECT uid FROM builds WHERE code=?", code)
            v.require(creator and creator != u, "Only other creators can receive your stars.")
            if d.execute("INSERT OR IGNORE INTO stars VALUES(?,?)", (code, u)).rowcount:
                if one(d, "SELECT count(*) FROM stars WHERE code=?", code) == 5:
                    pay(d, creator, "popular:" + code, 100)
            else:
                d.execute("DELETE FROM stars WHERE code=? AND uid=?", (code, u))
        elif a in ("friend", "remove", "challenge"):
            other = one(d, "SELECT uid FROM players WHERE visible=1 AND tag=?", x["tag"])
            v.require(
                other and other != u and one(d, "SELECT visible FROM players WHERE uid=?", u),
                "Both profiles must be shared.",
            )
            import lab11

            v.require(not lab11.blocked(d, u, other), "Friend connection unavailable.")
            if a == "remove":
                d.execute("DELETE FROM friends WHERE (a=? AND b=?) OR (a=? AND b=?)", (u, other, other, u))
            elif a == "friend":
                v.require(one(d, "SELECT count(*) FROM friends WHERE a=?", u) < 60)
                d.execute("INSERT OR IGNORE INTO friends(a,b) VALUES(?,?)", (u, other))
            else:
                v.require(
                    one(d, "SELECT 1 FROM builds WHERE code=?", x["code"])
                    and one(d, "SELECT 1 FROM friends WHERE a=? AND b=?", other, u)
                )
                v.require(
                    d.execute(
                        "UPDATE friends SET challenge=? WHERE a=? AND b=?", (x["code"], u, other)
                    ).rowcount
                )
        else:
            raise ValueError("Unknown arcade command.")
        save(d, u, s)
    return res


async def sync(d, m):
    import community

    g = m.guild
    if not g.me.guild_permissions.manage_roles:
        return
    s = profile(d, m.id)
    pending = False
    for key in s.get("badges", []):
        r = g.get_role(int(v.get(d, "medal:" + key, 0)))
        if not community.cosmetic(g, r, ROLES[key]) or str(r.id) in (
            v.get(d, "support"),
            v.get(d, "mod"),
            v.get(d, "inventor"),
        ):
            pending = True
            continue
        if r not in m.roles:
            await m.add_roles(r, reason="Contract Chaos achievement")
    with d:
        d.execute(
            "UPDATE players SET dirty=? WHERE uid=? AND stats=?",
            (v.now() + 600 if pending else 0, m.id, json.dumps(s)),
        )


def raid_text(d, u):
    a = raid(d, u)
    return (
        f"**{a['name']}** · {a['total']}/{a['goal']} hits · {a['players']} players\n"
        "One hit per verified shift or daily clear, five per boss. Everyone who contributes earns 250 GG at 100 hits. Resets Monday UTC."
    )


def register(b):
    d = b.db

    @b.tree.command(
        guild=b.guild,
        name="raid",
        description="Weekly studio boss • Check damage, rewards and your contribution",
    )
    async def raid_status(i: discord.Interaction):
        v.require(v.home(i.guild))
        v.active(d)
        a = raid(d, i.user.id)
        await v.reply(
            i,
            "Weekly studio raid",
            raid_text(d, i.user.id) + f"\nYour hits **{a['mine']}** · [Play]({SITE}/contracts)",
        )

    @b.tree.command(
        guild=b.guild,
        name="arcade",
        description="Contract Chaos • Play, collect credits and sync your achievement roles",
    )
    async def arcade(i: discord.Interaction):
        v.require(v.home(i.guild))
        v.active(d)
        await i.response.defer(ephemeral=True)
        interact(d, i.user.id, {"action": "clock"})
        await sync(d, i.user)
        s = profile(d, i.user.id)
        await v.reply(
            i,
            "🛗 Contract Chaos",
            f"**{balance(d,i.user.id)} GG** · {s.get('wins',0)} clears · Best floor {s.get('best',0)}\n[Play a shift]({SITE}/contracts) · [My locker]({SITE}/hub) · [Workshop]({SITE}/workshop)",
        )


async def upkeep(d, g):
    import studio

    if v.get(d, "pause") == "1":
        return
    import console9

    import lab11

    with d:
        d.execute("DELETE FROM lifts11 WHERE expiry<=unixepoch()")
        d.execute("DELETE FROM seats11 WHERE code NOT IN (SELECT code FROM lifts11)")
        d.execute("DELETE FROM flags11 WHERE day<?", (day() - 90,))
        d.execute("DELETE FROM gallery11 WHERE week<?", (day() - 90,))
        d.execute("DELETE FROM votes11 WHERE week<?", (day() - 90,))
    await lab11.announce(d, g)
    await console9.deliver(d, g)
    with d:
        settle(d)
    # Lease up to ten syncs. Failed grants rotate behind new work and retry later.
    for (u,) in d.execute(
        "SELECT uid FROM players WHERE dirty>0 AND dirty<=unixepoch() ORDER BY dirty,rowid LIMIT 10"
    ).fetchall():
        with d:
            d.execute("UPDATE players SET dirty=unixepoch()+600 WHERE uid=?", (u,))
        m = g.get_member(u)
        if m:
            try:
                await sync(d, m)
            except discord.HTTPException:
                pass
    if int(v.get(d, "arcTime", 0)) + 300 > v.now():
        return
    v.put(d, "arcTime", v.now())
    for slug, title, results in [
        ("leaderboards", "Weekly leaders", board(d, monday(day()))),
        (
            "hall-of-fame",
            "Last week • 2,000 GG for first place",
            board(d, monday(day()) - 7, end=monday(day()) - 1),
        ),
        ("daily-contracts", "Daily challenge • UTC", []),
    ]:
        c = studio.room(g, slug)
        if studio.active(c, slug):
            body = "\n".join(
                f"**{i}.** {r['tag']} · {r['score']} pts" for i, r in enumerate(results[:10], 1)
            ) or (
                "Same layout and Yuki for everyone. Code **" + codeof(daily(day())) + "**"
                if slug == "daily-contracts"
                else "No verified runs yet."
            )
            if slug == "daily-contracts":
                body += "\n\n" + raid_text(d, 0)
            await v.board(
                d, c, "arc-live", v.card(title, body + f"\n[Play Contract Chaos]({SITE}/contracts)")
            )
