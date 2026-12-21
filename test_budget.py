import os
import time
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import ai_hub as h
import budget
import launch
import studio
from logic import connect

with patch.dict(os.environ, GUILD_ID="123", OWNER_ID="456", DB_PATH=":memory:"):
    import bot as b


def result():
    return 200, dict(
        status="completed",
        usage=dict(input_tokens=77, output_tokens=121),
        output=[
            dict(type="reasoning"),
            dict(type="message", content=[dict(type="output_text", text="Draft")]),
        ],
    )


class BudgetTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"STUDIO_OPENAI_KEY": "test-only"}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        studio.migrate(self.db)
        self.end = int(time.time()) + 3600
        self.post = self.enterContext(patch.object(h, "post", new_callable=AsyncMock))
        self.post.return_value = result()

    async def call(self, prefix="NOVA_"):
        return await studio.generate("rules", "idea", database=self.db, prefix=prefix)

    async def test_default_off_and_no_downgrade(self):
        self.assertIsNone(await self.call())
        h.activate(self.db, 10000, self.end)
        del os.environ["STUDIO_OPENAI_KEY"]
        os.environ.update(NOVA_AI_URL="https://example.invalid", NOVA_AI_KEY="other", NOVA_AI_MODEL="x")
        self.assertIsNone(await self.call())
        self.post.assert_not_called()

    async def test_six_workers(self):
        env = {name.upper() + "_TOKEN": name for name in h.TEAM}
        env.update(STUDIO_OPENAI_KEY="shared", NOVA_LOCAL_KEY="local")
        bots = list(launch.workers(env))
        self.assertEqual(len(bots), 6)
        for _, settings in bots:
            name = settings.get("STUDIO_ROLE", "yuki")
            self.assertEqual(settings["STUDIO_OPENAI_KEY"], "shared")
            self.assertEqual("NOVA_LOCAL_KEY" in settings, name == "nova")
            self.assertEqual([v for k, v in settings.items() if k.endswith("_TOKEN")], [name])

    async def test_models_and_cost(self):
        h.activate(self.db, 10000, self.end)
        for role, (model, weight) in h.TEAM.items():
            model = {
                "atlas": "gpt-6.2-sol",
                "nova": "gpt-6.2-sol",
                "mira": "gpt-6.2-sol",
                "echo": "gpt-6.2-sol",
                "yuki": "gpt-6-luna",
                "sage": "gpt-6-luna",
            }[role]
            prefix = "" if role == "yuki" else role.upper() + "_"
            self.assertEqual(await self.call(prefix), "Draft")
            url, key, payload = self.post.await_args.args
            self.assertEqual(url, "https://api.openai.com/v1/responses")
            self.assertEqual(payload["model"], model)
            self.assertFalse(payload["store"])
            self.assertEqual(h.stats(self.db, 1)[role], (h.cost(model, 77, 121), 1, 0))
        self.assertEqual(h.cost("gpt-6.3-astra", 77, 121), 6380)
        self.assertEqual(h.cap(100_000_000, "nova"), 38_000_000)

    async def test_expiry_pause_and_duplicate(self):
        h.activate(self.db, 100, self.end)
        with self.assertRaises(ValueError):
            h.activate(self.db, 200, self.end)
        with self.db:
            self.db.execute("UPDATE ai_period SET paused=1")
        self.assertIsNone(await self.call())
        with self.db:
            self.db.execute("UPDATE ai_period SET paused=0, expires=1")
        self.assertIsNone(await self.call())
        self.post.assert_not_called()
        h.activate(self.db, 200, self.end)
        self.assertEqual(h.current(self.db)[0], 2)

    async def test_escaped_errors(self):
        h.activate(self.db, 10000, self.end)
        self.post.side_effect = TimeoutError
        self.assertIsNone(await self.call())
        total, n, held = h.stats(self.db, 1)["nova"]
        self.assertGreater(total, 0)
        self.assertEqual(total, held)
        self.post.side_effect = None
        self.post.return_value = 429, {"error": {"code": "credit_balance_exhausted"}}
        self.assertIsNone(await self.call())
        self.assertTrue(h.current(self.db)[3])
        self.assertEqual(h.stats(self.db, 1)["nova"], (total, 2, held))
        self.assertIsNone(await self.call())
        self.assertEqual(self.post.await_count, 2)

    async def test_unknown_usage(self):
        h.activate(self.db, 10000, self.end)
        self.post.return_value = (200, {"status": "completed", "output": []})
        self.assertIsNone(await self.call())
        self.assertGreater(h.stats(self.db, 1)["nova"][2], 0)

    async def test_fallback_only_when_enabled(self):
        with self.db:
            self.db.execute("INSERT INTO ai_models VALUES(?,?)", ("nova", "gpt-6.3-astra"))
        h.activate(self.db, 100, self.end)
        for _ in range(5):
            h.reserve(self.db, "nova", "NOVA_", [])
        self.assertIsNone(await self.call())
        self.post.assert_not_called()
        os.environ.update(
            NOVA_LOCAL_FALLBACK="1",
            NOVA_LOCAL_KEY="local-only",
            NOVA_LOCAL_URL="https://local.invalid",
            NOVA_LOCAL_MODEL="local",
        )
        self.post.return_value = (200, {"choices": [{"message": {"content": "ok"}}]})
        self.assertEqual(await self.call(), "Local fallback • ok")
        self.assertEqual(self.post.await_args.args[1], "local-only")
        self.assertEqual(h.stats(self.db, 1)["nova"][1], 5)

    async def test_daily_and_size_limits(self):
        h.activate(self.db, 10000, self.end)
        os.environ["NOVA_AI_DAILY_LIMIT"] = "1"
        self.assertFalse(h.reserve(self.db, "nova", "NOVA_", ["x" * 5000]))
        self.assertTrue(await self.call())
        self.assertIsNone(await self.call())
        self.post.assert_awaited_once()

    def test_concurrent_process_connections(self):
        with tempfile.TemporaryDirectory() as folder:
            path = folder + "/db"
            db = connect(path)
            h.activate(db, 100, self.end)
            db.close()

            def reserve(_):
                d = connect(path)
                try:
                    return h.reserve(d, "nova", "NOVA_", [])
                finally:
                    d.close()

            with ThreadPoolExecutor(6) as pool:
                list(pool.map(reserve, range(12)))
            db = connect(path)
            total, n, held = h.stats(db, 1)["nova"]
            self.assertEqual(n, 5)
            self.assertLessEqual(total, h.cap(1_000_000, "nova"))
            self.assertEqual(total, held)
            db.close()

    async def test_owner_commands_and_confirmation(self):
        i = SimpleNamespace(
            guild_id=b.guild.id, user=SimpleNamespace(id=b.owner + 1), response=AsyncMock()
        )
        i.response.is_done = lambda: False
        commands = {cmd.name: cmd.callback for cmd in b.tree.get_commands(guild=b.guild)}
        with patch.object(b, "db", self.db):
            await commands["budget"](i, "pause")
            self.assertIn("Founder only", i.response.send_message.await_args.kwargs["embed"].title)
            await commands["ai_model"](i, "nova", "gpt-6-luna")
            self.assertEqual(h.select_model(self.db, "nova"), "gpt-6.3-astra")
            i.user.id = b.owner
            expiry = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 2 * 86400))
            await commands["budget_start"](i, "74.35", expiry)
            self.assertIsNone(h.current(self.db))
            view = i.response.send_message.await_args.kwargs["view"]
            await view.children[0].callback(i)
            self.assertEqual(h.current(self.db)[2], 74_350_000)
            await commands["budget"](i, "pause")
            self.assertTrue(h.current(self.db)[3])
            await commands["ai_model"](i, "nova", "gpt-6-luna")
            self.assertEqual(h.select_model(self.db, "nova"), "gpt-6-luna")
            self.assertTrue(i.response.send_message.await_args.kwargs["ephemeral"])
            self.assertNotIn("test-only", str(budget.dashboard(b).to_dict()))

    async def test_notification_dedupe(self):
        h.activate(self.db, 100, self.end)
        for _ in range(5):
            cid, _ = h.reserve(self.db, "nova", "NOVA_", [])
            h.settle(self.db, cid, None, "unknown")
        owner = AsyncMock()
        with patch.object(b, "db", self.db), patch.object(b.client, "get_user", return_value=owner):
            await budget.notify(b)
            await budget.notify(b)
            owner.send.assert_awaited_once()

    def test_invalid_inputs(self):
        for amount in ("-1", "NaN", "12.333", "501", "0", ""):
            with self.assertRaises(ValueError):
                budget.parse(amount, "2020-01-01")

    def test_one_time_approval_binds_model_and_prompt(self):
        h.activate(self.db, 10000, self.end)
        request = ["x" * 2000]

        def send(msg):
            return h.reserve(self.db, "nova", "NOVA_", msg)

        self.assertIsNone(send(request))
        self.assertTrue(h.approve(self.db, "nova"))
        self.assertIsNone(send(["y" * 2000]))
        self.assertIsNone(send(request))
        self.assertTrue(h.approve(self.db, "nova"))
        self.assertTrue(send(request))
        self.assertIsNone(send(request))
        with patch.object(h.time, "time", return_value=time.time() + 301):
            self.assertIsNone(h.approve(self.db, "nova"))

    async def test_public_off_by_default(self):
        self.assertFalse(studio.community_ai())
        i = SimpleNamespace(
            guild_id=b.guild.id,
            user=SimpleNamespace(id=b.owner + 1),
            response=AsyncMock(),
            followup=AsyncMock(),
        )
        i.response.is_done = lambda: True
        await b.tree.get_command("ask", guild=b.guild).callback(i, "hi")
        self.assertEqual(i.followup.send.await_args.kwargs["embed"].title, "Private testing")
        self.post.assert_not_called()

    def test_all_yuki_command_lengths(self):
        for command in b.tree.get_commands(guild=b.guild):
            self.assertLessEqual(len(command.description), 100)
            for option in command.to_dict(b.tree).get("options", []):
                self.assertLessEqual(len(option["description"]), 100)
