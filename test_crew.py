import asyncio
import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from logic import submit, review, connect
import crew
import workflows as w
from launch import workers


def user(uid=9, guild=8):
    return SimpleNamespace(
        user=SimpleNamespace(id=uid),
        guild_id=guild,
        response=SimpleNamespace(
            send_message=AsyncMock(), edit_message=AsyncMock(), is_done=lambda: False, defer=AsyncMock()
        ),
        followup=SimpleNamespace(send=AsyncMock()),
    )


class Specialists(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        w.migrate(self.db)
        self.n = submit(self.db, "enemy", "Microwave monster <@123>", 56)[0]
        review(self.db, self.n, "accepted", 9, 9)

    def app(self, role):
        return crew.Specialist(role, self.db, 8, 9)

    def test_tokens_and_disabled(self):
        env = {"DISCORD_TOKEN": "only-yuki", "DB_PATH": "store", "ATLAS_TOKEN": "atlas"}
        self.assertEqual(len(list(workers(env))), 2)
        for name in w.TEAM:
            env[name.upper() + "_TOKEN"] = name
            env[name.upper() + "_AI_KEY"] = "api" + name
        entries = list(workers(env))
        self.assertEqual(len(entries), 6)
        for path, settings in entries[2:]:
            name = settings["STUDIO_ROLE"]
            self.assertEqual(path, "crew.py")
            self.assertEqual([v for k, v in settings.items() if k.endswith("_TOKEN")], [name])
            self.assertEqual([v for k, v in settings.items() if k.endswith("_AI_KEY")], ["api" + name])
            self.assertEqual(settings["DB_PATH"], "store")
        env["ECHO_TOKEN"] = "nova"
        self.assertEqual(len(list(workers(env))), 5)

    async def test_independent_registration(self):
        names = set()
        for role in w.TEAM:
            app = self.app(role)
            async with app:
                app.tree.sync = AsyncMock()
                await app.setup_hook()
                app.tree.sync.assert_awaited_once_with(guild=app.server)
                self.assertEqual(app.intents.value, 0)
                for c in app.tree.get_commands(guild=app.server):
                    obj = c.to_dict(app.tree)
                    self.assertTrue(obj["name"].startswith(role))
                    self.assertNotIn(c.name, names)
                    names.add(c.name)
                e, v = app.render()
                self.assertLess(len(e), 6000)
                self.assertTrue(v.to_components())
                self.assertTrue(
                    any(
                        isinstance(x, crew.discord.ui.Button) and x.label == "Guide" for x in v.children
                    )
                )
                self.assertEqual(e.colour.value, w.TEAM[role][2])
                v.stop()
        self.assertEqual(len(names), 14)

    async def test_owner_checks(self):
        for role in w.TEAM:
            app = self.app(role)
            e, v = app.render()
            for i in (user(uid=10), user(guild=72)):
                self.assertFalse(await v.interaction_check(i))
                self.assertTrue(i.response.send_message.await_args.kwargs["ephemeral"])
                self.assertIn("Owner", i.response.send_message.await_args.kwargs["embed"].title)
            self.assertTrue(await v.interaction_check(user()))
            v.stop()

    async def test_real_callbacks(self):
        for role in w.TEAM:
            app = self.app(role)
            i = user()
            await app.tree.get_command(role, guild=app.server).callback(i)
            opts = i.response.send_message.await_args.kwargs
            self.assertTrue(opts["ephemeral"])
            self.assertIsInstance(opts["view"], crew.Desk)
            opts["view"].stop()
            j = user()
            await app.tree.get_command(role + "_ask", guild=app.server).callback(
                j, "How can we improve?"
            )
            self.assertIn(
                role.upper() + "_AI_KEY", j.response.send_message.await_args.kwargs["embed"].description
            )

    async def test_provider_scope(self):
        app = self.app("nova")
        i = user()
        with patch("crew.configured", return_value=True), patch(
            "crew.generate", new=AsyncMock(return_value="Check extraction.")
        ) as gen:
            await app.tree.get_command("nova_ask", guild=app.server).callback(
                i, "Plan light test", self.n
            )
            self.assertEqual(gen.await_args.kwargs["prefix"], "NOVA_")
            self.assertNotIn("Microwave", str(gen.await_args))
        self.assertIn("Check extraction.", w.export(self.db, "nova", self.n)[1])
        self.assertNotIn("Check extraction.", w.export(self.db, "echo", self.n)[1])

    async def test_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            dbs = [connect(tmp + "/d.db") for _ in range(4)]
            try:
                for db in dbs:
                    w.migrate(db)
                n = submit(dbs[0], "location", "Store", 2)[0]
                with self.assertRaises(ValueError):
                    w.note_build(dbs[1], n, "a", "Test")
                review(dbs[0], n, "accepted", 9, 9)
                w.art_spec(dbs[0], n, "room", "arcade", "Shop", "ready")
                w.note_build(dbs[1], n, "abc", "Update")
                self.assertEqual(w.job(dbs[2], n)[2], "testing")
                w.log_check(dbs[2], n, "abc", "team", "fail", "Disconnected")
                self.assertEqual(w.qa(dbs[3], n)[0], "Failed")
                self.assertEqual(w.stats(dbs[3])[1], [("testing", 1)])
                self.assertIn("Shop", w.export(dbs[1], "nova", n)[1])
            finally:
                for db in dbs:
                    db.close()

    async def test_new_revision(self):
        d, n = self.db, self.n
        w.note_build(d, n, "1", "Initial")
        self.assertEqual(w.qa(d, n)[0], "Incomplete")
        w.log_check(d, n, "1", "team", "blocked", "Waiting for devices")
        self.assertEqual(w.qa(d, n)[0], "Blocked")
        for case in w.CHECKS:
            w.log_check(d, n, "1", case, "pass", "manual evidence")
        self.assertEqual(w.qa(d, n)[0], "All recorded checks passed")
        self.assertNotEqual(w.job(d, n)[2], "released")
        w.note_build(d, n, "2", "Next")
        self.assertEqual(w.qa(d, n), ("Incomplete", {}))
        with self.assertRaises(ValueError):
            w.log_check(d, n, "1", "solo", "fail", "stale")
        with self.assertRaises(ValueError):
            w.note_build(d, n, "1", "Reuse")
        e, v = self.app("echo").render(n)
        self.assertTrue(any(isinstance(x, crew.CheckPicker) for x in v.children))
        self.assertTrue(v.to_components())
        v.stop()

    def test_analytics(self):
        w.sample(self.db, "Beta", 10, 7, 5)
        w.sample(self.db, "Late", 20, 10, 14)
        self.assertEqual(w.stats(self.db)[-1], (2, 30, 17, 19))
        self.assertNotIn("Microwave", w.csv_report(self.db))
        with self.assertRaises(ValueError):
            w.sample(self.db, "beta ", 2, 1, 0)
        with self.assertRaises(ValueError):
            w.sample(self.db, "new", 2, 3, 1)

    def test_exports(self):
        self.assertNotIn("Microwave", w.scaffold(self.n))
        with self.assertRaises(ValueError):
            w.scaffold("1; print()")
        with self.assertRaises(ValueError):
            w.export(self.db, "mira", self.n)
        w.art_spec(self.db, self.n, "creature", "midnight", "Blue bird", "concept")
        manifest = json.loads(w.export(self.db, "mira", self.n)[1])
        self.assertEqual(manifest["palette"], w.PALETTES["midnight"])
        self.assertIn("chase", manifest["animation_plan"])

    async def test_tall_card_and_selection(self):
        for i in range(30):
            n = submit(self.db, "idea", str(i) + "*" * 240, 2)[0]
            review(self.db, n, "accepted", 9, 9)
        w.note_build(self.db, n, "latest", "details")
        for scenario in w.CHECKS:
            w.log_check(self.db, n, "latest", scenario, "pass", "*" * 350)
        e, v = self.app("echo").render()
        self.assertLess(len(e), 6000)
        self.assertEqual(
            len(next(x for x in v.children if isinstance(x, crew.TicketPicker)).options), 25
        )
        v.stop()

    def test_script_exports(self):
        w.art_spec(self.db, self.n, "room", "garden", "arbitrary user description", "concept")
        source = w.materials(self.db, self.n)
        self.assertNotIn("arbitrary user description", source)
        compile(source, "mira.py", "exec")
        self.assertIn("IsStudio", w.smoke_test(self.n))
        self.assertIn("Contract_1", w.smoke_test(self.n))
        with self.assertRaises(ValueError):
            w.smoke_test("bad")

    async def test_atlas_handoff(self):
        with patch.dict(os.environ, GUILD_ID="8", OWNER_ID="9", DB_PATH=":memory:"):
            import atlas
        w.note_build(self.db, self.n, "v1", "solo")
        w.log_check(self.db, self.n, "v1", "solo", "fail", "Stuck")
        i = user(uid=atlas.owner, guild=atlas.guild.id)
        with patch.object(atlas, "db", self.db):
            await atlas.crew.callback(i, self.n)
        card = i.response.send_message.await_args.kwargs["embed"]
        self.assertIn("Failed", card.fields[2].value)
