"""Local, deterministic routing. No classification request or automatic paid retries."""

import re
from typing import NamedTuple

LUNA, SOL, ASTRA = "gpt-6-luna", "gpt-6.2-sol", "gpt-6.3-astra"


class Choice(NamedTuple):
    model: str
    effort: str
    reason: str


def choose(db, role, prompt, style="auto"):
    if style in ("journal", "meeting"):
        return Choice(LUNA, "low", "Sage journal" if style == "journal" else "Studio meeting")
    pin = db.execute("SELECT model FROM ai_models WHERE role=?", (role,)).fetchone()
    if style == "quick" or (role == "yuki" and style != "standard"):
        choice = Choice(LUNA, "low", "short answer")
    elif style == "standard":
        choice = Choice(SOL, "medium", "standard")
    elif style == "deep":
        choice = Choice(ASTRA, "high", "explicit deep review")
    else:
        t = prompt.casefold()
        if re.search(
            r"architecture|race condition|data loss|desync|intermittent|replication|multi.?system|deadlock|inverse kinematics|procedural rig|complex|persisten(t|ce)|cross.server|production migration|架构|同步问题",
            t,
        ):
            choice = Choice(ASTRA, "medium", "complex dependencies")
        elif re.search(
            r"typo|minor|small (bug|fix)|rename|grammar|spelling|summari[sz]|reword|palette|briefly|one.line|小问题|错别字|总结",
            t,
        ):
            choice = Choice(LUNA, "low", "small change")
        elif role == "sage" and len(t) < 220:
            choice = Choice(LUNA, "low", "short analysis")
        else:
            choice = Choice(SOL, "medium" if len(t) > 250 or role == "atlas" else "low", "standard task")
    row = db.execute("SELECT v FROM v7 WHERE k=?", ("effort:" + role,)).fetchone()
    if row and row[0] in ("low", "medium", "high"):
        choice = Choice(choice.model, row[0], "studio reasoning override")
    if pin:
        return Choice(pin[0], choice.effort, "pinned model")
    return choice
