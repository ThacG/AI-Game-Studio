"""Shared SQLite state and explicit Discord access checks for V9."""

import asyncio, discord, json, time, os, hashlib, sqlite3, re
from pathlib import Path
from bisect import bisect_right

# Index zero is the start of level 1. Each next threshold adds the full cost.
OLD_STARTS = [0]
for n in range(99):
    OLD_STARTS.append(OLD_STARTS[-1] + 100 + 10 * n + n * n // 4)


def level_start(level):
    """Sum the first level-1 costs of 100 + 20n + 3n² with integer arithmetic."""
    n = level - 1
    return 100 * n + 10 * n * (n - 1) + n * (n - 1) * (2 * n - 1) // 2


def level_for(points):
    low, high = 1, 2
    while level_start(high) <= points:
        low, high = high, high * 2
    while high - low > 1:
        mid = (high + low) // 2
        if level_start(mid) <= points:
            low = mid
        else:
            high = mid
    return low


def upgrade_total(total):
    level = bisect_right(OLD_STARTS, total)
    return level_start(level) + total - OLD_STARTS[level - 1]


def migrate(d):
    d.executescript("""
 CREATE TABLE IF NOT EXISTS timedroles(uid INTEGER,role INTEGER,expiry INTEGER,PRIMARY KEY(uid,role));
 CREATE TABLE IF NOT EXISTS v7(k TEXT PRIMARY KEY,v TEXT);
 CREATE TABLE IF NOT EXISTS helpdesk(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,kind TEXT,at INTEGER,channel INTEGER UNIQUE,stage TEXT DEFAULT 'opening',agent INTEGER,priority TEXT DEFAULT 'normal',updated INTEGER,reminded INTEGER DEFAULT 0,rating INTEGER,linked INTEGER,msg INTEGER,closed INTEGER);
 CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY,n INTEGER,author INTEGER,body TEXT,at INTEGER);
 CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY AUTOINCREMENT,action TEXT,actor INTEGER,target INTEGER,reason TEXT,at INTEGER,status TEXT,until INTEGER,original TEXT);
 CREATE TABLE IF NOT EXISTS evidence(id INTEGER PRIMARY KEY,uid INTEGER,actor INTEGER,body TEXT,at INTEGER);
 CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY,kind TEXT,uid INTEGER,channel INTEGER,at INTEGER);
 CREATE INDEX IF NOT EXISTS incident_time ON incidents(at);
 CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT,actor INTEGER,body TEXT,at INTEGER,state TEXT DEFAULT 'pending',result TEXT);
 CREATE TABLE IF NOT EXISTS chat_levels(uid INTEGER PRIMARY KEY,total INTEGER,last INTEGER,hashes TEXT);
 CREATE TABLE IF NOT EXISTS xp(uid INTEGER,source TEXT,points INTEGER,at INTEGER,PRIMARY KEY(uid,source));
 CREATE TABLE IF NOT EXISTS creators(n INTEGER PRIMARY KEY,uid INTEGER);
 CREATE TABLE IF NOT EXISTS published(n INTEGER PRIMARY KEY,summary TEXT,stage TEXT DEFAULT '',thread INTEGER);
 CREATE TABLE IF NOT EXISTS against(n INTEGER,uid INTEGER,PRIMARY KEY(n,uid));
 CREATE TABLE IF NOT EXISTS notices(n INTEGER,uid INTEGER,stage TEXT,PRIMARY KEY(n,uid,stage));
 CREATE TABLE IF NOT EXISTS config(k TEXT PRIMARY KEY,v TEXT);
 """)

    # All seven workers can start together. Claim and convert in the same transaction.
    with d:
        d.execute("BEGIN IMMEDIATE")
        if d.execute("INSERT OR IGNORE INTO v7 VALUES('progressive-xp-v1','1')").rowcount:
            # Preserve old level and exact within-level XP, including surplus at cap.
            d.create_function(
                "level_credit",
                1,
                lambda total: OLD_STARTS[min(total // 100, 99)] - min(total // 100, 99) * 100,
            )
            d.execute("UPDATE chat_levels SET total=total+level_credit(total) WHERE total>=200")
            d.create_function("level_credit", 1, None)
        if d.execute("INSERT OR IGNORE INTO v7 VALUES('progressive-xp-v2','1')").rowcount:
            d.create_function("upgrade_total", 1, upgrade_total)
            d.execute("UPDATE chat_levels SET total=upgrade_total(total) WHERE total>=210")
            d.create_function("upgrade_total", 1, None)


def get(d, k, default=""):
    r = d.execute("SELECT v FROM v7 WHERE k=?", (k,)).fetchone()
    return r[0] if r else default


def put(d, k, v):
    with d:
        d.execute("INSERT OR REPLACE INTO v7 VALUES(?,?)", (k, str(v)))


def now():
    return int(time.time())


def uid(k):
    return int(os.environ[k + "_ID"])


def home(g):
    return g and g.id == uid("GUILD") and g.owner_id == uid("OWNER")


def founder_id():
    raw = os.getenv("FOUNDER_ROLE_ID", "").strip()
    return int(raw) if raw.isdecimal() and len(raw) <= 20 else 0


def founder_role(g):
    rid = founder_id()
    if not rid or not g or rid == g.id:
        return None
    role = g.get_role(rid)
    return role if role and not role.managed and role != g.default_role else None


def privileged(m, owner_id):
    if getattr(m, "bot", False):
        return False
    if m.id == owner_id:
        return True
    g = getattr(m, "guild", None)
    if not g or g.owner_id != owner_id:
        return False
    role = founder_role(g)
    return bool(role and role in m.roles)


def founder(m):
    return home(m.guild) and privileged(m, m.guild.owner_id)


def owner(i):
    return home(i.guild) and privileged(i.user, i.guild.owner_id)


def grants(g, perms):
    role = founder_role(g)
    if role:
        perms[role] = discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
            attach_files=True,
            embed_links=True,
        )
    return perms


def founder_grant(g, target):
    role = founder_role(g)
    return bool(role and role.id == target.id)


async def still_founder(g, member_id):
    return founder(await g.fetch_member(member_id))


def staff(d, m, group):
    return home(m.guild) and (
        privileged(m, m.guild.owner_id)
        or any(str(r.id) == get(d, group) for r in m.roles if r != m.guild.default_role and not r.managed)
    )


def safe(x):
    return discord.utils.escape_mentions(discord.utils.escape_markdown(str(x)))


def card(title, body, gold=False):
    return discord.Embed(
        title=title[:250],
        description=str(body)[:3900] or "Nothing here yet.",
        colour=0xE6AD36 if gold else 0x658BFE,
    ).set_footer(text=("⚖  Isla   •   Security" if gold else "❄  DoubleG Studio   •   V9"))


async def reply(i, title, body="", **kwargs):
    send = i.followup.send if i.response.is_done() else i.response.send_message
    return await send(embed=card(title, body or "Done.", kwargs.pop("gold", False)), ephemeral=True, **kwargs)


def require(ok, reason="You don't have access to this action."):
    if not ok:
        raise ValueError(reason)


def one(d, q, *args):
    cur = d.execute(q, args)
    r = cur.fetchone()
    require(r, "Record unavailable. Check the number or refresh.")
    return dict(zip([x[0] for x in cur.description], r))


def lines(d, q, args=()):
    return (
        "\n".join(" · ".join(safe(x) if x is not None else "—" for x in row) for row in d.execute(q, args))
        or "Nothing here yet."
    )


def secure(c, ids):
    return (
        c
        and c.overwrites_for(c.guild.default_role).view_channel is False
        and all(t.id in ids or not p.view_channel for t, p in c.overwrites.items())
    )


def room(d, g, k):
    if not home(g):
        return
    c = g.get_channel(int(get(d, "room:" + k, 0)))
    if not c:
        return
    allowed = {g.owner_id, g.me.id, int(get(d, "yuki", 0)), int(get(d, "isla", 0))}
    if founder_role(g):
        allowed.add(founder_id())
    if k.startswith("mod") or k in MOD:
        allowed.add(int(get(d, "mod", 0)))
    if k in SUPPORT:
        allowed.add(int(get(d, "support", 0)))
    if secure(c, allowed):
        return c


async def log(d, g, k, title, body):
    route = get(d, "log11")
    if (route in ("mod", "both") and k in MOD) or (route in ("support", "both") and k in SUPPORT):
        with d:
            d.execute("INSERT INTO incidents VALUES(NULL,?,0,0,unixepoch())", ("log:" + k,))
    c = room(d, g, k)
    if c:
        try:
            await c.send(embed=card(title, body, k in MOD))
        except discord.HTTPException:
            print("Log permission failure", k, flush=True)


async def board(d, c, k, e, view=None, force=False):
    if not c:
        return
    key = f"msg:{c.id}:{k}"
    digest = hashlib.sha256(str(e.to_dict()).encode()).hexdigest()
    mid = get(d, key)
    if mid and get(d, key + "hash") == digest and not force:
        return
    if mid:
        try:
            await c.get_partial_message(int(mid)).edit(embed=e, view=view)
        except discord.NotFound:
            mid = ""
    if not mid:
        put(d, key, (await c.send(embed=e, view=view)).id)
    put(d, key + "hash", digest)


def enqueue(d, kind, actor, body):
    with d:
        return d.execute(
            "INSERT INTO requests(kind,actor,body,at) VALUES(?,?,?,unixepoch())",
            (kind, actor, json.dumps(body)),
        ).lastrowid


def choose(d, n, approve, actor):
    with d:
        d.execute("INSERT OR REPLACE INTO v7 VALUES(?,?)", ("decision:" + str(n), str(actor)))
        require(
            d.execute(
                "UPDATE requests SET state=? WHERE id=? AND state='pending' AND at>unixepoch()-86400",
                ("approved" if approve else "denied", n),
            ).rowcount,
            "Request expired or already decided.",
        )


def take(d, kind):
    with d:
        d.execute("BEGIN IMMEDIATE")
        d.execute(
            "UPDATE requests SET state='expired' WHERE state IN ('approved','pending') AND at<=unixepoch()-86400"
        )
        row = d.execute(
            "SELECT id,body,actor FROM requests WHERE state='approved' AND kind=? ORDER BY id LIMIT 1",
            (kind,),
        ).fetchone()
        if row:
            d.execute("UPDATE requests SET state='running' WHERE id=?", (row[0],))
            return row[0], json.loads(row[1]), row[2]


async def consume(d, kind, g, fn):
    if get(d, "pause") == "1":
        return
    req = take(d, kind)
    if not req:
        return
    n, body, actor = req
    try:
        reviewer = int(get(d, "decision:" + str(n), 0))
        require(reviewer and await still_founder(g, reviewer), "Reviewer no longer authorised.")
        active(d)
        out = await fn(body, actor)
        status = "done"
    except Exception as exc:
        status = "inspect"
        out = str(exc)[:180] if isinstance(exc, ValueError) else type(exc).__name__
    with d:
        d.execute("UPDATE requests SET state=?,result=? WHERE id=?", (status, out, n))


def active(d):
    require(get(d, "pause") != "1", "Studio automation paused in /control.")


def guard(fn):
    async def run(i, *args, **kwargs):
        try:
            return await fn(i, *args, **kwargs)
        except ValueError as e:
            return await reply(i, "Check this step", str(e)[:500])
        except discord.HTTPException as e:
            return await reply(
                i,
                "Discord couldn't complete that",
                f"Error {e.code} • Check permissions, role order and channel access before retrying.",
            )

    return run


async def loop(client, fn, delay=30):
    while not client.is_closed():
        try:
            if client.is_ready():
                g = client.get_guild(uid("GUILD"))
                if home(g):
                    await fn(g)
        except Exception as e:
            print("V9", fn.__name__, type(e).__name__, flush=True)
        await asyncio.sleep(delay)


def spawn(client, fn):
    if not hasattr(client, "v7tasks"):
        client.v7tasks = {}
    task = client.v7tasks.get(fn.__name__)
    if not task or task.done():
        client.v7tasks[fn.__name__] = asyncio.create_task(loop(client, fn))


SUPPORT = "ticket-logs ticket-transcripts support-dashboard".split()
MOD = "moderation-dashboard moderation-logs security-alerts punishment-logs message-logs member-logs appeals staff-discussion".split()
PUBLIC = "open-a-ticket support-faq ticket-guidelines".split()
LEVELS = {
    1: "Intern",
    5: "Junior Employee",
    10: "Employee",
    20: "Senior Employee",
    35: "Supervisor",
    50: "Executive",
    75: "Company Veteran",
    100: "Elevator Legend",
}


def watched(d, c):
    return c and str(c.id) in get(d, "watch").split() and c.permissions_for(c.guild.default_role).view_channel


def no_secret(s):
    require(
        not re.search(
            r"(?i)github_pat_|ghp_|sk-\w{8}|bearer |password[ =]|token[ =]|<[@#]|https?://|\b\d{12,}\b|\S+@\S+\.\S+",
            s,
        ),
        "Remove links, IDs, credentials and personal data.",
    )
    return s


def store_dir():
    path = Path(os.getenv("DB_PATH", "relay.db")).resolve().parent / "studio-v7"
    path.mkdir(mode=0o700, exist_ok=True)
    return path
