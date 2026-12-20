"""Local studio operations. No Discord credentials, network access or executable user text."""

import csv
import io
import json
import time

TEAM = {
    "nova": (
        "🛠",
        "Engineering",
        0xF48C39,
        "Ship small. Check the edge cases.",
        "Practical, precise Luau lead. Give a module boundary, server checks, mobile handling, cleanup and measurable tests. Treat this as advice, not an executed change.",
    ),
    "mira": (
        "🎨",
        "Art direction",
        0xE56AA7,
        "Make it readable from across the elevator.",
        "Warm imaginative low-poly artist. Return silhouette, colour hexes, materials, rig and animation beats, and a short Blender build plan. No claims of generated media.",
    ),
    "echo": (
        "🧪",
        "Quality assurance",
        0xDB4455,
        "Evidence first. The chicken can wait.",
        "Concise skeptical QA lead. Specify reproduction steps, expected observations, multiplayer edge cases and regression tests. No fabricated results.",
    ),
    "sage": (
        "📊",
        "Analytics",
        0x23A679,
        "Small samples deserve a second look.",
        "Calm data analyst. Separate observed values from hypotheses. Use only the supplied aggregate numbers. Identify denominators, bias and one measurable experiment.",
    ),
}
PALETTES = {
    "arcade": ["#253058", "#5578F5", "#FFB447", "#FFF1C9"],
    "midnight": ["#11182F", "#604D95", "#64DCD3", "#F6EAFD"],
    "hazard": ["#252D37", "#F15A40", "#FFCF49", "#F2F3EA"],
    "garden": ["#163C3F", "#408D73", "#B6D97B", "#FFDEAB"],
}
SPECS = {
    "prop": (
        "Base at floor contact",
        1200,
        ["idle", "interact"],
        "Use one strong silhouette and a clear grab point.",
    ),
    "creature": (
        "Root between feet",
        6000,
        ["idle", "chase", "telegraph", "stun"],
        "Keep limbs separate for posing. Signal danger before the attack.",
    ),
    "room": (
        "Centre of entry threshold",
        12000,
        ["door_open", "door_close"],
        "Build repeatable wall pieces. Keep a clear extraction route.",
    ),
    "tool": (
        "Grip centre",
        1800,
        ["equip", "use", "cooldown"],
        "Keep the aiming direction visible from first person.",
    ),
}
CHECKS = {
    "solo": "Finish alone • no second player required",
    "team": "Six players • one shared completion and no duplicate rewards",
    "mobile": "Touch controls • grab and extract without a keyboard",
    "leave": "Carrier disconnect • recover target and continue",
    "reset": "Reset twice • no old objects, timers or listeners",
    "specific": "Ticket-specific acceptance test",
}
SPECIFIC = {
    "enemy": "Telegraph the attack and verify a solo player can evade it.",
    "location": "Validate spawn points, traversable paths and a reachable exit.",
    "objective": "Check success, timeout and duplicate completion attempts.",
    "modifier": "Remove the effect on respawn and at end of round.",
    "bug": "Reproduce the original failure, then repeat the same steps on the fix.",
    "idea": "Check the requested behaviour against the approved brief.",
}


def migrate(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS config(k TEXT PRIMARY KEY,v TEXT);
    CREATE TABLE IF NOT EXISTS jobs(ticket INTEGER PRIMARY KEY,stage TEXT DEFAULT 'backlog',brief TEXT);
    CREATE TABLE IF NOT EXISTS engineering(ticket INTEGER PRIMARY KEY,build TEXT,note TEXT);
    CREATE TABLE IF NOT EXISTS artwork(ticket INTEGER PRIMARY KEY,kind TEXT,palette TEXT,concept TEXT,stage TEXT);
    CREATE TABLE IF NOT EXISTS checks(ticket INTEGER,build TEXT,scenario TEXT,outcome TEXT,evidence TEXT,at INTEGER,
        PRIMARY KEY(ticket,build,scenario));
    CREATE TABLE IF NOT EXISTS sessions(sample TEXT PRIMARY KEY,started INTEGER,completed INTEGER,extracted INTEGER,at INTEGER);
    CREATE TABLE IF NOT EXISTS specialist_notes(role TEXT,ticket INTEGER,question TEXT,answer TEXT,at INTEGER,
        PRIMARY KEY(role,ticket));
    """)


def job(db, n):
    return db.execute(
        """SELECT kind,body,COALESCE(stage,'backlog'),brief FROM tickets LEFT JOIN jobs ON ticket=id
                 WHERE id=? AND state='accepted'""",
        (n,),
    ).fetchone()


def active_jobs(db):
    return db.execute("""SELECT id FROM tickets LEFT JOIN jobs ON id=ticket
    WHERE state='accepted' AND COALESCE(stage,'backlog') NOT IN ('released','rejected') ORDER BY id DESC""").fetchall()


def require_job(db, n):
    row = job(db, n)
    if not row or row[2] in ("released","rejected"):
        raise ValueError("Choose an accepted, unreleased ticket. Review it in Yuki’s /queue first.")
    return row


def build(db, n):
    return db.execute("SELECT build,note FROM engineering WHERE ticket=?", (n,)).fetchone()


def note_build(db, n, ref, note):
    ref = ref.strip()
    if not ref or not note.strip():
        raise ValueError("Include a build label and short change summary.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        require_job(db, n)
        if db.execute("SELECT 1 FROM checks WHERE ticket=? AND build=?", (n, ref)).fetchone():
            raise ValueError("That build already has test records. Use a new label for new changes.")
        db.execute("INSERT OR REPLACE INTO engineering VALUES(?,?,?)", (n, ref, note))
        db.execute(
            """INSERT INTO jobs(ticket,stage) VALUES(?,'testing') ON CONFLICT(ticket) DO UPDATE SET stage='testing'""",
            (n,),
        )


def art(db, n):
    return db.execute("SELECT kind,palette,concept,stage FROM artwork WHERE ticket=?", (n,)).fetchone()


def art_spec(db, n, kind, palette, concept, stage):
    require_job(db, n)
    if (
        not concept.strip()
        or kind not in SPECS
        or palette not in PALETTES
        or stage not in ("concept", "modelling", "review", "ready")
    ):
        raise ValueError("Choose an asset type, palette, description and art stage.")
    with db:
        db.execute(
            "INSERT OR REPLACE INTO artwork VALUES(?,?,?,?,?)", (n, kind, palette, concept, stage)
        )


def cases(kind):
    return dict(CHECKS, specific=SPECIFIC.get(kind, SPECIFIC["idea"]))


def log_check(db, n, ref, scenario, outcome, note):
    if scenario not in CHECKS or outcome not in ("pass", "fail", "blocked") or not note.strip():
        raise ValueError("Select a test, result and observed evidence.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        require_job(db, n)
        current = build(db, n)
        if not current or current[0] != ref:
            raise ValueError("Build changed or missing. Open /echo and check Nova’s current build.")
        db.execute(
            "INSERT OR REPLACE INTO checks VALUES(?,?,?,?,?,?)",
            (n, ref, scenario, outcome, note, int(time.time())),
        )


def qa(db, n):
    current = build(db, n)
    if not current:
        return "No build", {}
    tests = {
        k: (v, note)
        for k, v, note in db.execute(
            "SELECT scenario,outcome,evidence FROM checks WHERE ticket=? AND build=?", (n, current[0])
        )
    }
    outcomes = [v[0] for v in tests.values()]
    if "fail" in outcomes:
        return "Failed", tests
    if "blocked" in outcomes:
        return "Blocked", tests
    if outcomes.count("pass") == len(CHECKS):
        return "All recorded checks passed", tests
    return "Incomplete", tests


def sample(db, name, started, completed, extracted):
    name = name.strip().casefold()
    if not name or not (
        0 < started <= 10000000 and 0 <= completed <= started and 0 <= extracted <= started
    ):
        raise ValueError("Use a unique batch label. Each count must be between zero and runs started.")
    with db:
        if not db.execute(
            "INSERT OR IGNORE INTO sessions VALUES(?,?,?,?,?)",
            (name, started, completed, extracted, int(time.time())),
        ).rowcount:
            raise ValueError(
                "That batch already exists. No counts were added. Use /sage_remove to correct a batch."
            )


def stats(db):
    rows = db.execute(
        """SELECT kind,count(DISTINCT id),count(voter) FROM tickets LEFT JOIN votes ON id=ticket
        GROUP BY kind ORDER BY 3 DESC,1"""
    ).fetchall()
    stages = db.execute(
        """SELECT coalesce(stage,state),count(*) FROM tickets LEFT JOIN jobs ON id=ticket
        GROUP BY coalesce(stage,state) ORDER BY 1"""
    ).fetchall()
    people = db.execute("SELECT count(DISTINCT voter) FROM votes").fetchone()[0]
    total = db.execute(
        "SELECT count(*),coalesce(sum(started),0),coalesce(sum(completed),0),coalesce(sum(extracted),0) FROM sessions"
    ).fetchone()
    return rows, stages, people, total


def csv_report(db):
    rows, stages, people, total = stats(db)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["metric", "group", "count"])
    w.writerow(["unique_supporters", "all", people])
    for k, count, votes in rows:
        w.writerow(["tickets", k, count])
        w.writerow(["support", k, votes])
    for state, count in stages:
        w.writerow(["stage", state, count])
    for key, value in zip(("batches", "runs", "completed", "extracted"), total):
        w.writerow([key, "manual", value])
    return out.getvalue()


def bundle(db, n):
    row = job(db, n)
    if not row:
        raise ValueError("Choose an accepted ticket.")
    return {
        "id": n,
        "kind": row[0],
        "stage": row[2],
        "player_report_untrusted": row[1],
        "atlas_brief": row[3],
        "build": build(db, n),
        "art": art(db, n),
        "qa": qa(db, n),
        "acceptance_checks": cases(row[0]),
    }


def export(db, role, n):
    if role == "sage":
        return "sage-summary.csv", csv_report(db)
    info = bundle(db, n)
    if role == "mira":
        if not info["art"]:
            raise ValueError("Use /mira_design to save an art brief first.")
        k, p, concept, stage = info["art"]
        pivot, budget, clips, guide = SPECS[k]
        info = {
            "ticket": n,
            "asset": k,
            "concept": concept,
            "status": stage,
            "palette": PALETTES[p],
            "pivot": pivot,
            "triangle_target": budget,
            "animation_plan": clips,
            "direction": guide,
            "source_file": f"asset_{n}.blend",
            "export": f"asset_{n}.fbx",
        }
    if role == "echo":
        info = {k: info[k] for k in ("id", "build", "qa", "acceptance_checks")}
        info["evidence_source"] = "Owner-recorded, latest observation per check on current build"
    saved = db.execute(
        "SELECT question,answer FROM specialist_notes WHERE role=? AND ticket=?", (role, n)
    ).fetchone()
    if saved:
        info["last_advice_unverified"] = saved
    return f"{role}-{n}.json", json.dumps(info, indent=2, ensure_ascii=False)


def scaffold(n):
    # Interpolate only a validated integer. Player text never becomes code.
    if type(n) != int or n < 1:
        raise ValueError("Invalid ticket ID.")
    return f"""-- Server-only ModuleScript. Ticket {n}, lifecycle starter only.
-- Connect this to your own server-validated objective and reward services.
local Contract = {{}}
Contract.__index = Contract
Contract.Id = "Contract_{n}"

function Contract.new()
    return setmetatable({{ state = "idle", cleanup = {{}} }}, Contract)
end

function Contract:Start(seconds)
    assert(self.state == "idle" and seconds > 0 and seconds <= 900)
    self.deadline = time() + seconds
    self.state = "active"
end

function Contract:Track(cleanup)
    assert(self.state == "active" and type(cleanup) == "function")
    table.insert(self.cleanup, cleanup)
end

function Contract:Stop()
    if self.state == "stopped" then return end
    self.state = "stopped"
    for index = #self.cleanup, 1, -1 do
        local ok, err = pcall(self.cleanup[index])
        if not ok then warn(err) end
    end
    table.clear(self.cleanup)
end

-- Pass a server-only predicate. Never trust a client's success flag.
function Contract:TryComplete(checkObjective)
    if self.state ~= "active" then return false end
    if time() >= self.deadline then self:Stop() return false end
    if checkObjective() ~= true then return false end
    if self.state ~= "active" or time() >= self.deadline then return false end
    self:Stop()
    return true
end

return Contract
"""


def smoke_test(n):
    if type(n) != int or n < 1:
        raise ValueError("Invalid ticket ID.")
    return f"""-- Studio-only smoke test. Put this Script beside Nova's Contract_{n} ModuleScript.
if not game:GetService("RunService"):IsStudio() then return end
local Contract = require(script.Parent:WaitForChild("Contract_{n}", 5))
local contract = Contract.new()
local cleanups = 0
contract:Start(60)
contract:Track(function() cleanups = cleanups + 1 end)
assert(not contract:TryComplete(function() return false end), "Rejected a failed objective")
assert(contract:TryComplete(function() return true end), "Expected a completed objective")
assert(not contract:TryComplete(function() return true end), "Prevent duplicate completion")
contract:Stop()
assert(cleanups == 1, "Cleanup must run exactly once")
local expired = Contract.new()
expired:Start(60)
expired.deadline = time() - 1
assert(not expired:TryComplete(function() return true end), "A late submission succeeded")
assert(expired.state == "stopped", "Timed out contract was left active")
print("Contract_{n} lifecycle checks passed. Gameplay still requires a separate playtest.")
"""


def materials(db, n):
    if type(n) != int or n < 1:
        raise ValueError("Invalid ticket ID.")
    spec = art(db, n)
    if not spec:
        raise ValueError("Save a palette with /mira_design first.")
    # Only fixed palette constants are embedded. Never interpolate the description.
    colours = PALETTES[spec[1]]
    return f"""# Blender Scripting workspace. Adds four named materials, leaving existing data intact.
import bpy
def linear(byte):
    v = byte/255
    return v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4

for swatch in {colours!r}:
    name = "Mira_{n}_" + swatch[1:]
    if bpy.data.materials.get(name) is None:
        material = bpy.data.materials.new(name=name)
        material.diffuse_color = tuple(linear(x) for x in bytes.fromhex(swatch[1:])) + (1.0,)
        material.use_fake_user = True
"""
