import os
import time
import tempfile
import unittest
from unittest.mock import patch, AsyncMock
from pathlib import Path
from types import SimpleNamespace

import studio, journal, routing, bridge, pipeline as flow, ai_hub as hub, workflows as w
from logic import connect, submit, review
from test_crew import user
from headquarters import Panel


class V5(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = self.tmp + "/studio.db"
        self.enterContext(patch.dict(os.environ, {"DB_PATH": self.path}, clear=True))
        d = self.db = connect(self.path)
        self.addCleanup(d.close)
        w.migrate(d)
        flow.migrate(d)
        journal.migrate(d)
        self.n = submit(d, "enemy", "private player content", 88)[0]
        review(d, self.n, "accepted", 9, 9)
        self.post = self.enterContext(patch.object(hub, "post", new_callable=AsyncMock))
        self.post.return_value = (
            200,
            {
                "status": "completed",
                "usage": {"input_tokens": 180, "output_tokens": 83},
                "output": [{"type": "message", "content": [{"type": "output_text", "text": "Result"}]}],
            },
        )

    def enable(self):
        os.environ["STUDIO_OPENAI_KEY"] = "test"
        hub.activate(self.db, 10000, int(time.time()) + 3000)

    async def test_tier_and_reasoning_reach_wire(self):
        self.enable()
        for question, depth, model, effort in [
            ("minor bug fix", "auto", routing.LUNA, "low"),
            ("ordinary task", "auto", routing.SOL, "low"),
            ("complex rig", "auto", routing.ASTRA, "medium"),
            ("small change", "deep", routing.ASTRA, "high"),
            ("minor desync", "auto", routing.ASTRA, "medium"),
        ]:
            self.assertEqual(
                await studio.generate("rules", question, database=self.db, prefix="NOVA_", style=depth),
                "Result",
            )
            args = self.post.await_args.args[2]
            self.assertEqual((args["model"], args["reasoning"]["effort"]), (model, effort))
        self.assertEqual(self.db.execute("SELECT count(*) FROM ai_routes").fetchone()[0], 5)

    async def test_memory_is_scoped(self):
        self.enable()
        with self.db:
            self.db.executemany(
                "INSERT INTO studio_rules(scope,body) VALUES(?,?)",
                [("all", "shared rule"), ("nova", "engineering rule"), ("echo", "private QA")],
            )
        await studio.generate("instructions", "minor fix", prefix="NOVA_", database=self.db)
        sent = str(self.post.await_args)
        self.assertIn("engineering rule", sent)
        self.assertIn("shared rule", sent)
        self.assertNotIn("private QA", sent)
        await studio.generate("instructions", "chat", database=self.db)
        self.assertNotIn("shared rule", str(self.post.await_args))

    async def test_pinned_model_and_summary_override(self):
        self.enable()
        with self.db:
            self.db.execute("INSERT INTO ai_models VALUES('sage',?)", (routing.ASTRA,))
        self.assertEqual(routing.choose(self.db, "sage", "stats").model, routing.ASTRA)
        self.assertTrue(await journal.close_session(self.db, True))
        self.assertEqual(self.post.await_args.args[2]["model"], routing.LUNA)
        self.assertNotIn("private player content", str(self.post.await_args))
        self.assertFalse(await journal.close_session(self.db, True))
        self.post.assert_awaited_once()
        self.assertIn("Luna summary", journal.path().read_text())

    async def test_idle_boundaries_durable(self):
        with self.db:
            self.db.execute("UPDATE activity SET at=at-3600")
            self.db.execute("INSERT INTO activity VALUES(NULL,unixepoch(),'Next round')")
        self.assertTrue(await journal.close_session(self.db))
        self.assertFalse(await journal.close_session(self.db))
        self.assertTrue(await journal.close_session(self.db, True))
        self.post.assert_not_called()
        self.assertEqual(journal.path().read_text().count("Local summary"), 2)
        original = journal.path().read_text()
        journal.path().unlink()
        another = connect(self.path)
        self.addCleanup(another.close)
        self.assertEqual(journal.materialise(another).read_text(), original)

    def test_end_to_end(self):
        db, n = self.db, self.n
        flow.decide(db, n, ("proposed", 0), "assign")
        self.assertEqual(flow.status(db, n)[2], ["mira", "nova"])
        with self.assertRaises(ValueError):
            flow.decide(db, n, ("proposed", 0), "assign")
        w.art_spec(db, n, "prop", "hazard", "lamp", "ready")
        w.note_build(db, n, "A", "Added")
        self.assertEqual(flow.status(db, n)[2], ["echo"])
        w.log_check(db, n, "A", "team", "fail", "collisions")
        self.assertEqual(flow.status(db, n)[2], ["nova"])
        w.note_build(db, n, "B", "fix")
        for k in w.CHECKS:
            w.log_check(db, n, "B", k, "pass", "Evidence")
        self.assertFalse(flow.can_release(db, n))
        stamp = flow.status(db, n)[:2]
        flow.decide(db, n, stamp, "clear")
        self.assertTrue(flow.can_release(db, n))
        w.log_check(db, n, "B", "team", "fail", "retest failed")
        self.assertFalse(flow.can_release(db, n))
        self.assertEqual(flow.queue(db, "nova")[0][0], n)

    async def test_drill_and_owner_buttons(self):
        a = SimpleNamespace(
            db=self.db, authorised=lambda i: i.user.id == 9, denied=AsyncMock(), card=lambda *args: None
        )
        with self.db:
            self.db.execute("INSERT INTO drills VALUES(1,'bug_fix',0)")
        before = self.db.execute("SELECT count(*) FROM activity").fetchone()[0]
        for step in range(5):
            panel = Panel(a, 1, True)
            await panel.children[0].callback(user(33))
            await panel.children[0].callback(user())
            with self.assertRaises(ValueError):
                flow.advance(self.db, 1, step)
        self.assertEqual(a.denied.await_count, 5)
        self.assertEqual(self.db.execute("SELECT count(*) FROM activity").fetchone()[0], before)
        self.assertFalse(self.db.execute("SELECT * FROM decisions").fetchall())
        self.post.assert_not_called()

    async def test_pr_writes_only_markdown(self):
        request = AsyncMock(
            side_effect=[[], None, {"object": {"sha": "abc"}}, {}, None, {}, {"html_url": "pr-url"}]
        )
        self.assertEqual(await bridge.publish(1, "owner draft", request), "pr-url")
        writes = [c.args for c in request.await_args_list if c.args[0] != "GET"]
        self.assertEqual(writes[1][1], "/contents/docs/tasks/1.md")
        self.assertNotEqual(writes[1][2]["branch"], "main")
        self.assertTrue(writes[-1][2]["draft"])
        request = AsyncMock(return_value=[{"html_url": "existing"}])
        self.assertEqual(await bridge.publish(1, "owner draft", request), "existing")
        request.assert_awaited_once()

    async def test_timeout_keeps_local_history(self):
        self.enable()
        self.post.side_effect = TimeoutError
        self.assertTrue(await journal.close_session(self.db, True))
        self.assertIn("Local summary", journal.path().read_text())
        self.assertGreater(hub.stats(self.db, 1)["sage"][2], 0)

    def test_rework_keeps_evidence(self):
        db, n = self.db, self.n
        w.note_build(db, n, "abc", "old")
        flow.decide(db, n, ("proposed", 0), "return")
        for event in ["reopen", "assign"]:
            flow.decide(db, n, flow.status(db, n)[:2], event)
        self.assertEqual(w.build(db, n)[0], "abc")
        self.assertIn("nova", flow.status(db, n)[2])

    def test_rejected_ticket_leaves_active_desks(self):
        flow.decide(self.db, self.n, ("proposed", 0), "reject")
        self.assertEqual(flow.queue(self.db), [])
        with self.assertRaises(ValueError):
            w.note_build(self.db, self.n, "unexpected", "out of order")

    async def test_manual_handoff_and_sage_export(self):
        import crew

        app = crew.Specialist("sage", self.db, 8, 9)
        async with app:

            async def run(command, *args):
                i = user()
                await app.tree.get_command(command, guild=app.server).callback(i, *args)
                return i

            await run("sage_note", "Keep extraction short.")
            await run("sage_close")
            result = await run("sage_journal")
            opts = result.followup.send.await_args.kwargs
            self.assertTrue(opts["ephemeral"])
            file = opts["file"]
            self.assertEqual(file.filename, "StudioSessions.md")
            self.assertIn(b"Keep extraction short.", file.fp.read())
            file.close()
