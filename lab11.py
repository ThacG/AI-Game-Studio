"""Private blind drafts, weekly entries and verified event counters."""

import secrets, re
from arcade import one, day, monday, pay
from v7core import require, now


def migrate(d):
    d.executescript("""
 CREATE TABLE IF NOT EXISTS lifts11(code TEXT PRIMARY KEY,owner INTEGER UNIQUE,expiry INTEGER,phase TEXT);
 CREATE TABLE IF NOT EXISTS seats11(code TEXT,u INTEGER UNIQUE,seat INTEGER,pick TEXT,PRIMARY KEY(code,seat));
 CREATE TABLE IF NOT EXISTS gallery11(week INTEGER,u INTEGER,card TEXT,PRIMARY KEY(week,u),UNIQUE(week,card));
 CREATE TABLE IF NOT EXISTS votes11(week INTEGER,u INTEGER,card TEXT,PRIMARY KEY(week,u));
 CREATE TABLE IF NOT EXISTS events11(id INTEGER PRIMARY KEY,title TEXT,kind TEXT,start INTEGER,end INTEGER,goal INTEGER,reward INTEGER,closed INTEGER DEFAULT 0,UNIQUE(title,start));
 CREATE TABLE IF NOT EXISTS ballots11(event INTEGER,u INTEGER,ticket INTEGER,PRIMARY KEY(event,u,ticket));
 CREATE TABLE IF NOT EXISTS awards11(u INTEGER,event INTEGER,title TEXT,PRIMARY KEY(u,event));
 CREATE TABLE IF NOT EXISTS hits11(event INTEGER,u INTEGER,n INTEGER,PRIMARY KEY(event,u));
 CREATE TABLE IF NOT EXISTS blocks11(u INTEGER,other INTEGER,PRIMARY KEY(u,other));
 CREATE TABLE IF NOT EXISTS topics11(u INTEGER,topic TEXT,PRIMARY KEY(u,topic));
 CREATE TRIGGER IF NOT EXISTS mute11 AFTER INSERT ON inbox9 WHEN EXISTS(
 SELECT 1 FROM topics11 WHERE u=NEW.uid AND topic=CASE WHEN NEW.note LIKE '+%' THEN 'Rewards' WHEN NEW.note LIKE 'Idea%' THEN 'Ideas' WHEN NEW.note LIKE 'Ticket%' THEN 'Tickets' WHEN NEW.note LIKE 'Event%' THEN 'Events' ELSE 'Social' END)
 BEGIN DELETE FROM inbox9 WHERE id=NEW.id; END;
 CREATE TABLE IF NOT EXISTS flags11(u INTEGER,day INTEGER,n INTEGER,reviewed INTEGER DEFAULT 0,PRIMARY KEY(u,day));
 """)


def blocked(d, u, b):
    return one(d, "SELECT 1 FROM blocks11 WHERE (u=? AND other=?) OR (u=? AND other=?)", u, b, b, u)


def room(d, u, x):
    op = x["op"]
    d.execute("DELETE FROM lifts11 WHERE expiry<=unixepoch()")
    d.execute("DELETE FROM seats11 WHERE code NOT IN (SELECT code FROM lifts11)")
    if op in ("create", "join"):
        require(not one(d, "SELECT 1 FROM seats11 WHERE u=?", u), "Leave your current lift first.")
        code = str(x.get("code", "")).upper()
        if op == "create":
            code = secrets.token_hex(4).upper()
            d.execute("INSERT INTO lifts11 VALUES(?,?,unixepoch()+1200,'open')", (code, u))
        seats = d.execute("SELECT u,seat FROM seats11 WHERE code=?", (code,)).fetchall()
        require(
            one(d, "SELECT 1 FROM lifts11 WHERE code=? AND phase='open'", code)
            and len(seats) < 5
            and not any(blocked(d, u, b) for b, _ in seats),
            "Lift unavailable or full.",
        )
        seat = min(set(range(5)) - {s for _, s in seats})
        d.execute("INSERT INTO seats11 VALUES(?,?,?,NULL)", (code, u, seat))
    row = d.execute(
        "SELECT code,owner,expiry,phase,seat,pick FROM lifts11 JOIN seats11 USING(code) WHERE u=?", (u,)
    ).fetchone()
    if not row:
        require(op == "room", "Lift expired. Start a new one.")
        return {}
    code, owner, expiry, phase, seat, pick = row
    if op == "leave":
        if u == owner or phase != "open":
            d.execute("DELETE FROM lifts11 WHERE code=?", (code,))
            d.execute("DELETE FROM seats11 WHERE code=?", (code,))
        else:
            d.execute("DELETE FROM seats11 WHERE u=?", (u,))
        return {}
    members = d.execute("SELECT u,seat,pick FROM seats11 WHERE code=? ORDER BY seat", (code,)).fetchall()
    if op == "start":
        require(owner == u and phase == "open" and len(members) >= 2, "Wait for at least two players.")
        phase = "draft"
        d.execute("UPDATE lifts11 SET phase='draft' WHERE code=?", (code,))
    slots = [i for i in range(5) if members[i % len(members)][0] == u]
    if op == "lock":
        pick = x["pick"]
        require(
            phase == "draft"
            and not row[-1]
            and isinstance(pick, str)
            and len(pick) == len(slots)
            and re.fullmatch("[0-9]+", pick),
            "Check your blanks or refresh the lift.",
        )
        d.execute("UPDATE seats11 SET pick=? WHERE u=?", (pick, u))
        return room(d, u, {"op": "room"})
    ready = sum(bool(p) for _, _, p in members)
    card = (
        "".join(members[i % len(members)][2][i // len(members)] for i in range(5))
        if ready == len(members)
        else ""
    )
    return dict(
        code=code,
        host=owner == u,
        expiry=expiry,
        phase=phase,
        count=len(members),
        slots=slots,
        locked=bool(pick),
        ready=ready,
        card=card,
    )


def gallery(d, u, x):
    w = monday(day())
    card = x.get("card", "")
    if x["op"] in ("enter", "star"):
        require(isinstance(card, str) and re.fullmatch("[0-9]{5}", card))
        if x["op"] == "enter":
            require(
                d.execute("INSERT OR IGNORE INTO gallery11 VALUES(?,?,?)", (w, u, card)).rowcount,
                "One entry each week. Identical cards share a slot.",
            )
        else:
            creator = one(d, "SELECT u FROM gallery11 WHERE week=? AND card=?", w, card)
            require(creator and creator != u and not blocked(d, u, creator), "Vote for another player.")
            d.execute("INSERT OR REPLACE INTO votes11 VALUES(?,?,?)", (w, u, card))
    return dict(
        entries=d.execute(
            """SELECT g.card,g.u=?,count(v.u),coalesce(max(v.u=?),0) FROM gallery11 g LEFT JOIN votes11 v ON v.week=g.week AND v.card=g.card WHERE g.week=? AND g.u NOT IN (SELECT other FROM blocks11 WHERE u=? UNION SELECT u FROM blocks11 WHERE other=?) GROUP BY g.card ORDER BY 3 DESC,g.rowid LIMIT 100""",
            (u, u, w, u, u),
        ).fetchall(),
        last=one(
            d,
            "SELECT card FROM votes11 WHERE week=? GROUP BY card ORDER BY count(*) DESC,card LIMIT 1",
            w - 7,
        ),
    )


def hit(d, u, kind, ticket=0):
    t = now()
    if kind == "clear":
        d.execute("INSERT INTO flags11 VALUES(?,?,1,0) ON CONFLICT(u,day) DO UPDATE SET n=n+1", (u, day()))
    for i, mode, goal, reward in d.execute(
        "SELECT id,kind,goal,reward FROM events11 WHERE closed=0 AND start<=? AND end>?", (t, t)
    ).fetchall():
        if mode != kind and not (mode in ("solo", "season") and kind == "clear"):
            continue
        if (
            mode == "poll"
            and not d.execute("INSERT OR IGNORE INTO ballots11 VALUES(?,?,?)", (i, u, ticket)).rowcount
        ):
            continue
        d.execute("INSERT INTO hits11 VALUES(?,?,1) ON CONFLICT(event,u) DO UPDATE SET n=n+1", (i, u))
        n = one(d, "SELECT n FROM hits11 WHERE event=? AND u=?", i, u)
        total = one(d, "SELECT sum(n) FROM hits11 WHERE event=?", i)
        if n == 1:
            d.execute(
                "INSERT INTO inbox9(uid,note,at) SELECT ?,'Event • '||title||' · First contribution recorded',unixepoch() FROM events11 WHERE id=?",
                (u, i),
            )
        if mode in ("solo", "season"):
            if n == goal and mode == "season":
                d.execute("INSERT OR IGNORE INTO awards11 SELECT ?,id,title FROM events11 WHERE id=?", (u, i))
            if n == goal:
                pay(d, u, "event:" + str(i), reward)
        elif total == goal:
            d.execute(
                "INSERT OR IGNORE INTO credits SELECT u,?,?,unixepoch() FROM hits11 WHERE event=?",
                ("event:" + str(i), reward, i),
            )
        elif total > goal and n == 1:
            pay(d, u, "event:" + str(i), reward)


async def announce(d, g):
    import studio, discord
    from v7core import get

    c = studio.room(g, "announcements")
    if not c:
        return
    for i, title, kind, start, end, goal, reward in d.execute(
        "SELECT id,title,kind,start,end,goal,reward FROM events11 WHERE closed=0 AND start<=unixepoch() AND end>unixepoch()"
    ):
        with d:
            if not d.execute("INSERT OR IGNORE INTO v7 VALUES(?,'1')", ("eventpost:" + str(i),)).rowcount:
                continue
        try:
            await c.send(
                f"**{discord.utils.escape_markdown(title)}** • {goal} {dict(chat='eligible messages',solo='personal clears',clear='team clears',season='seasonal clears',xp='eligible messages with double XP',playtest='applications',poll='votes')[kind]} · {reward} GG · Ends <t:{end}:R>\nhttps://doubleg.cc/events",
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            with d:
                d.execute("DELETE FROM v7 WHERE k=?", ("eventpost:" + str(i),))


def playtest(d):
    return bool(
        one(
            d,
            "SELECT 1 FROM events11 WHERE kind='playtest' AND closed=0 AND start<=unixepoch() AND end>unixepoch()",
        )
    )
