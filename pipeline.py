"""Durable studio assignments and isolated practice runs."""

import workflows as w


def migrate(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS decisions(ticket INTEGER PRIMARY KEY, state TEXT, revision INTEGER DEFAULT 0, reviewed TEXT);
    CREATE TABLE IF NOT EXISTS rework(ticket INTEGER PRIMARY KEY, old_build TEXT);
    CREATE TABLE IF NOT EXISTS studio_notes(id INTEGER PRIMARY KEY,ticket INTEGER,target TEXT,note TEXT);
    CREATE TABLE IF NOT EXISTS drills(id INTEGER PRIMARY KEY, scenario TEXT, step INTEGER);
    CREATE TABLE IF NOT EXISTS handoffs(ticket INTEGER PRIMARY KEY, url TEXT);
    CREATE TRIGGER IF NOT EXISTS studio_decided AFTER UPDATE ON decisions
    BEGIN INSERT INTO activity VALUES(NULL,unixepoch(),'Atlas • #'||new.ticket||' '||new.state); END;
    CREATE TRIGGER IF NOT EXISTS studio_new_build AFTER INSERT ON engineering
    BEGIN DELETE FROM rework WHERE ticket=new.ticket AND old_build!=new.build; UPDATE decisions SET state='assigned', reviewed=NULL, revision=revision+1 WHERE ticket=new.ticket AND state IN ('assigned','cleared'); END;
    CREATE TRIGGER IF NOT EXISTS studio_new_check AFTER INSERT ON checks
    BEGIN UPDATE decisions SET state='assigned', reviewed=NULL, revision=revision+1 WHERE ticket=new.ticket AND state IN ('assigned','cleared'); END;
    CREATE TRIGGER IF NOT EXISTS studio_new_art AFTER INSERT ON artwork
    BEGIN UPDATE decisions SET state='assigned', reviewed=NULL, revision=revision+1 WHERE ticket=new.ticket AND state IN ('assigned','cleared'); END;
    """)


def status(db, n):
    kind, body, stage, brief = w.require_job(db, n)
    row = db.execute("SELECT state,revision FROM decisions WHERE ticket=?", (n,)).fetchone()
    state, version = row or ("proposed", 0)
    roles = []
    if state == "assigned":
        art = w.art(db, n)
        if kind not in ("bug", "modifier") and (not art or art[-1] != "ready"):
            roles.append("mira")
        qa, _ = w.qa(db, n)
        if (
            qa in ("Failed", "Blocked", "No build")
            or db.execute("SELECT 1 FROM rework WHERE ticket=?", (n,)).fetchone()
        ):
            roles.append("nova")
        elif qa != "All recorded checks passed":
            roles.append("echo")
        if not roles:
            state = "review"
    return state, version, roles


def decide(db, n, stamp, action):
    with db:
        db.execute("BEGIN IMMEDIATE")
        state, version, roles = status(db, n)
        if (state, version) != stamp:
            raise ValueError("The ticket changed. Reopen /proposal.")
        allowed = {
            "proposed": {"assign": "assigned", "return": "changes", "reject": "rejected"},
            "changes": {"reopen": "proposed"},
            "review": {"clear": "cleared", "return": "changes"},
            "assigned": {"return": "changes"},
        }
        new = allowed.get(state, {}).get(action)
        if not new:
            raise ValueError("This decision is unavailable.")
        db.execute("INSERT OR IGNORE INTO decisions(ticket,state) VALUES(?,'proposed')", (n,))
        ref = w.build(db, n)
        db.execute(
            "UPDATE decisions SET state=?,revision=revision+1,reviewed=? WHERE ticket=?",
            (new, ref[0] if ref else None, n),
        )
        if action == "reject":
            db.execute(
                "INSERT INTO jobs(ticket,stage) VALUES(?,'rejected') ON CONFLICT(ticket) DO UPDATE SET stage='rejected'",
                (n,),
            )
        if action == "assign":
            db.execute(
                "INSERT INTO jobs(ticket,stage) VALUES(?,'building') ON CONFLICT(ticket) DO UPDATE SET stage='building'",
                (n,),
            )
        if action == "return":
            db.execute("UPDATE jobs SET stage='backlog' WHERE ticket=?", (n,))
            # The old build's evidence stays available, but cannot clear the revision.
            if ref:
                db.execute("INSERT OR REPLACE INTO rework VALUES(?,?)", (n, ref[0]))


def queue(db, role=None):
    items = []
    for (n,) in w.active_jobs(db):
        state, _, roles = status(db, n)
        if state == "rejected":
            continue
        if role and role not in roles:
            continue
        items.append((n, state, roles))
    return items


def can_release(db, n):
    row = db.execute("SELECT state,reviewed FROM decisions WHERE ticket=?", (n,)).fetchone()
    ref = w.build(db, n)
    return bool(
        row and ref and row == ("cleared", ref[0]) and w.qa(db, n)[0] == "All recorded checks passed"
    )


STEPS = [
    (
        "Yuki • Suggestion received",
        "Atlas proposes a small implementation. Approve to assign Nova and Mira.",
    ),
    ("Nova + Mira • Assigned", "A demo build and mock art direction are ready. Send to Echo."),
    ("Echo • Failed", "The second player cannot extract. Return the build to Nova."),
    ("Nova • Revision B", "Team progress now survives a disconnect. Send to Echo again."),
    ("Echo • Passed", "Six simulated checks passed. Owner decision required."),
    ("Sage • Complete", "Mock spend $0.42 · Actual spend $0. No release or live records changed."),
    ("Atlas • Rejected", "Practice ended. Nothing was assigned or published."),
]


def advance(db, num, step, reject=False):
    if step not in range(5):
        raise ValueError("Practice complete.")
    with db:
        if not db.execute(
            "UPDATE drills SET step=? WHERE id=? AND step=?", (6 if reject else step + 1, num, step)
        ).rowcount:
            raise ValueError("This step was already completed.")
