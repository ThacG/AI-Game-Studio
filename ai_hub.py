"""Studio V9. Ledger amounts are integer micro-USD. No plaintext prompt or credential logging."""

import asyncio
import hashlib
import math
import routing
import json
import os
import time

import aiohttp

# Conservative short-context rates per million, including a premium for cache writes.
# No tools, priority tier or extended caching. Round each request upward.
RATES = {"gpt-6-luna": (0.25, 0.5), "gpt-6.2-sol": (5, 10), "gpt-6.3-astra": (20, 40)}
TEAM = {
    "yuki": ("gpt-6-luna", 5),
    "atlas": ("gpt-6.2-sol", 10),
    "nova": ("gpt-6.3-astra", 40),
    "mira": ("gpt-6.3-astra", 30),
    "echo": ("gpt-6.2-sol", 10),
    "sage": ("gpt-6-luna", 5),
}
ENDPOINT = "https://api.openai.com/v1/responses"
LIMIT = 1600
FALLBACK = object()
LOCK = asyncio.Semaphore(2)


def mode():
    return os.getenv("STUDIO_AI_MODE", "openai").strip().lower()


def configured(prefix=""):
    if mode() == "openai":
        return bool(os.getenv("STUDIO_OPENAI_KEY", "").strip())
    return (
        mode() == "legacy"
        and os.getenv(prefix + "AI_URL", "").startswith("https://")
        and all(os.getenv(prefix + k) for k in ("AI_KEY", "AI_MODEL"))
    )


def migrate(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS ai_period(
        id INTEGER PRIMARY KEY, started INTEGER, expires INTEGER, credit INTEGER, paused INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS ai_calls(
        id INTEGER PRIMARY KEY, period INTEGER, role TEXT, model TEXT, at INTEGER,
        amount INTEGER, status TEXT, inputs INTEGER, outputs INTEGER
    );
    CREATE INDEX IF NOT EXISTS ai_by_period ON ai_calls(period,role,at);
    CREATE TABLE IF NOT EXISTS ai_alert(
        period INTEGER, scope TEXT, level INTEGER, sent INTEGER DEFAULT 0,
        PRIMARY KEY(period,scope,level)
    );
    CREATE TABLE IF NOT EXISTS ai_review(
        role TEXT PRIMARY KEY, period INTEGER, fingerprint TEXT, expires INTEGER,
        amount INTEGER, approved INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS ai_routes(call INTEGER PRIMARY KEY, effort TEXT, reason TEXT);
    CREATE TABLE IF NOT EXISTS studio_rules(id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT, body TEXT);
    CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY AUTOINCREMENT, at INTEGER, detail TEXT);
    CREATE TABLE IF NOT EXISTS ai_models(role TEXT PRIMARY KEY, model TEXT);
    """)


def current(db):
    return db.execute("SELECT id,expires,credit,paused FROM ai_period ORDER BY id DESC LIMIT 1").fetchone()


def activate(db, cents, expires):
    now = int(time.time())
    if not 100 <= cents <= 50000 or not now < expires <= now + 32 * 86400:
        raise ValueError("Enter $1–500 and an expiry within the next 32 days.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        period = current(db)
        if period and period[1] > now:
            raise ValueError("This period is still active. Pausing preserves the ledger.")
        db.execute(
            "INSERT INTO ai_period(started,expires,credit) VALUES(?,?,?)", (now, expires, cents * 10000)
        )


def select_model(db, role):
    row = db.execute("SELECT model FROM ai_models WHERE role=?", (role,)).fetchone()
    return row[0] if row else TEAM[role][0]


def cost(model, inputs, outputs):
    a, b = RATES[model]
    return math.ceil(a * inputs + b * outputs)


def role_limit(db, credit, role):
    import v7core

    return credit * 95 * int(v7core.get(db, "quota:" + role, TEAM[role][1])) // 10000


def cap(credit, role=None):
    return credit * 95 * (TEAM[role][1] if role else 100) // 10000


def stats(db, pid):
    rows = db.execute(
        """SELECT role,sum(amount),count(*),
        sum(CASE WHEN status IN ('pending','unknown') THEN amount ELSE 0 END)
        FROM ai_calls WHERE period=? GROUP BY role""",
        (pid,),
    )
    return {r: (total, n, held) for r, total, n, held in rows}


def reserve(db, role, prefix, messages, route=None):
    # Serialise across the six processes, never hold a write lock during HTTP.
    with db:
        db.execute("BEGIN IMMEDIATE")
        now = int(time.time())
        p = current(db)
        if not p or p[3] or p[1] <= now + 90:
            return
        pid, _, credit, _ = p
        model = route.model if route else select_model(db, role)
        encoded = json.dumps(messages, ensure_ascii=False).encode()
        size = len(encoded) + 512
        if model not in RATES or size > 24000:
            return
        hold = cost(model, size, LIMIT)
        # No large autonomous jobs. A public chat cannot authorise a higher ceiling.
        if hold > 200000 or (hold > 100000 and role == "yuki"):
            return
        daily = os.getenv(prefix + "AI_DAILY_LIMIT", "50")
        count = db.execute(
            "SELECT count(*) FROM ai_calls WHERE role=? AND at>=?", (role, now - now % 86400)
        ).fetchone()[0]
        import v7core

        hard = int(v7core.get(db, "limitAI:" + role, 0))
        if v7core.get(db, "ai:" + role, "1") == "0" or (hard and count >= hard):
            return
        if not daily.isdecimal() or len(daily) > 6 or count >= int(daily):
            return
        totals = stats(db, pid)
        if sum(t[0] for t in totals.values()) + hold > cap(credit):
            return
        if totals.get(role, (0,))[0] + hold > role_limit(db, credit, role):
            # Only the role cap may trigger a separately authorised local fallback.
            return FALLBACK
        if hold > 100000:
            fingerprint = hashlib.sha256(
                model.encode() + (route.effort.encode() if route else b"") + encoded
            ).hexdigest()
            approved = db.execute(
                "DELETE FROM ai_review WHERE role=? AND period=? AND fingerprint=? AND expires>? AND approved=1",
                (role, pid, fingerprint, now),
            ).rowcount
            if not approved:
                db.execute(
                    "INSERT OR REPLACE INTO ai_review(role,period,fingerprint,expires,amount) VALUES(?,?,?,?,?)",
                    (role, pid, fingerprint, now + 300, hold),
                )
                return
        cid = db.execute(
            """INSERT INTO ai_calls(period,role,model,at,amount,status)
            VALUES(?,?,?,?,?,'pending')""",
            (pid, role, model, now, hold),
        ).lastrowid
        if route:
            db.execute("INSERT INTO ai_routes VALUES(?,?,?)", (cid, route.effort, route.reason))
        return cid, model


def pending(db, role):
    return db.execute(
        """SELECT amount,approved FROM ai_review JOIN ai_period ON period=ai_period.id
    WHERE role=? AND ai_review.expires>? AND ai_period.expires>? AND paused=0""",
        (role, int(time.time()), int(time.time())),
    ).fetchone()


def approve(db, role):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = pending(db, role)
        if row:
            db.execute("UPDATE ai_review SET approved=1 WHERE role=?", (role,))
        return row


def settle(db, cid, data, state):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT period,role,model,amount FROM ai_calls WHERE id=? AND status='pending'", (cid,)
        ).fetchone()
        if not row:
            return
        pid, role, model, hold = row
        usage = data.get("usage") if isinstance(data, dict) else None
        i = o = None
        amount = hold
        if (
            isinstance(usage, dict)
            and all(
                type(usage.get(k)) is int and 0 <= usage[k] <= 10**8
                for k in ("input_tokens", "output_tokens")
            )
            and usage["input_tokens"] > 0
        ):
            i, o = usage["input_tokens"], usage["output_tokens"]
            amount = cost(model, i, o)
        elif state in ("rejected", "credits exhausted"):
            amount = 0
        else:
            state = "unknown"
        db.execute(
            "UPDATE ai_calls SET amount=?,status=?,inputs=?,outputs=? WHERE id=?",
            (amount, state, i, o, cid),
        )
        if state == "credits exhausted" or amount > hold:
            db.execute("UPDATE ai_period SET paused=1 WHERE id=?", (pid,))
        credit = db.execute("SELECT credit FROM ai_period WHERE id=?", (pid,)).fetchone()[0]
        totals = stats(db, pid)
        for scope, spent in [(role, totals[role][0]), ("studio", sum(t[0] for t in totals.values()))]:
            ceiling = cap(credit) if scope == "studio" else role_limit(db, credit, role)
            for level in (50, 75, 90):
                if spent * 100 >= level * ceiling:
                    db.execute(
                        "INSERT OR IGNORE INTO ai_alert(period,scope,level) VALUES(?,?,?)",
                        (pid, scope, level),
                    )


async def post(url, key, payload):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
        async with session.post(
            url, headers={"Authorization": "Bearer " + key}, json=payload, allow_redirects=False
        ) as r:
            return r.status, await r.json()


async def local_fallback(db, prefix, messages):
    # Never forward community chat, owner history or the OpenAI credential.
    if not prefix or os.getenv(prefix + "LOCAL_FALLBACK") != "1":
        return
    url, key, model = (os.getenv(prefix + "LOCAL_" + k, "").strip() for k in ("URL", "KEY", "MODEL"))
    if (
        not url.startswith("https://")
        or not key
        or not model
        or key == os.getenv("STUDIO_OPENAI_KEY", "").strip()
    ):
        return
    day = int(time.time()) // 86400
    with db:
        db.execute("BEGIN IMMEDIATE")
        p = current(db)
        if not p or p[3] or p[1] <= time.time() + 90:
            return
        k = f"local:{prefix}:{day}"
        row = db.execute("SELECT v FROM config WHERE k=?", (k,)).fetchone()
        count = int(row[0]) if row else 0
        if count >= 10:
            return
        db.execute("INSERT OR REPLACE INTO config VALUES(?,?)", (k, str(count + 1)))
    try:
        status, data = await post(url, key, dict(model=model, messages=messages, max_tokens=500))
        if status == 200:
            text = data["choices"][0]["message"]["content"]
            if isinstance(text, str) and text.strip():
                return "Local fallback • " + text.strip()[:2550]
    except (aiohttp.ClientError, TimeoutError, ValueError, IndexError, TypeError, KeyError):
        return


async def respond(db, prefix, messages, style="auto", *, patch=False):
    role = prefix.rstrip("_").lower() or "yuki"
    import v7core

    if v7core.get(db, "hold11:" + role) == "1":
        return
    import v7core

    if v7core.get(db, "pause") == "1" or role not in TEAM or not configured(prefix) or mode() != "openai":
        return
    async with LOCK:
        route = routing.choose(db, role, messages[-1]["content"], style)
        if role != "yuki" and style not in ("journal", "meeting"):
            rules = db.execute(
                "SELECT body FROM studio_rules WHERE scope IN ('all',?) ORDER BY id DESC LIMIT 6",
                (role,),
            ).fetchall()
            if rules:
                messages = [
                    dict(
                        messages[0],
                        content=messages[0]["content"]
                        + "\nOwner design constraints: "
                        + " | ".join(x[0] for x in rules)[:800],
                    ),
                    *messages[1:],
                ]
        reservation = reserve(db, role, prefix, messages, route)
        if reservation is FALLBACK:
            if patch or style in ("journal", "meeting"):
                return None
            return await local_fallback(db, prefix, messages)
        if not reservation:
            return
        cid, model = reservation
        data = None
        state = "unknown"
        try:
            payload = dict(
                model=model,
                input=messages,
                max_output_tokens=LIMIT,
                store=False,
                reasoning={"effort": route.effort},
                service_tier="default",
            )
            status, data = await post(ENDPOINT, os.environ["STUDIO_OPENAI_KEY"].strip(), payload)
            if not isinstance(data, dict):
                return
            if status != 200:
                if status in (400, 401, 403, 404, 422, 429):
                    state = "rejected"
                    error = data.get("error")
                    if isinstance(error, dict) and error.get("code") in (
                        "credit_balance_exhausted",
                        "insufficient_quota",
                    ):
                        state = "credits exhausted"
                    print(f"Studio V9 • {role} • API HTTP {status} • {state}", flush=True)
                return
            if data.get("status") != "completed":
                state = "incomplete"
                return
            text = "\n".join(
                part["text"]
                for item in data["output"]
                if item.get("type") == "message"
                for part in item["content"]
                if part.get("type") == "output_text" and isinstance(part.get("text"), str)
            ).strip()
            if text:
                state = "ok"
                if not patch and style not in ("journal", "meeting") and role != "yuki":
                    with db:
                        db.execute(
                            "INSERT INTO activity(at,detail) VALUES(unixepoch(),?)",
                            (
                                f"{role.title()} prepared advice ({model}, {route.effort}). "
                                + (
                                    " ".join(text.split())[:240]
                                    if os.getenv("STUDIO_LOG_ADVICE", "1") == "1"
                                    else ""
                                ),
                            ),
                        )
                return text[:2600]
        except (aiohttp.ClientError, TimeoutError, ValueError, TypeError, KeyError, AttributeError):
            return
        finally:
            settle(db, cid, data, state)
