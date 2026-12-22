import unittest
from unittest.mock import AsyncMock
from types import SimpleNamespace as O
import test_web, console9 as c, arcade, v7core as v, ai_hub


class Console(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        test_web.Portal.setUp(self)

    def act(self, u, a, **kw):
        c.action(self.d, self.g, self.people[u], {"action": a, "guild": "123", **kw})

    def panel(self, u):
        return c.panel(self.d, self.g, self.people[u])

    def save(self, u, bot, **changes):
        self.act(
            u, "bot9", bot=bot, changes=changes, previous={k: c.settings(self.d, bot).get(k) for k in changes}
        )

    def test_permissions(self):
        self.assertEqual(len(self.panel(55)["botConfig"]), 7)
        self.assertFalse(self.panel(77)["botConfig"])
        self.act(55, "delegate9", bot="nova", value="support")
        self.assertEqual(set(self.panel(77)["botConfig"]["nova"]), c.DELEGATE)
        self.save(77, "nova", chat="0", alias="?", delay="6")
        for u, b, k in [
            (77, "mira", "chat"),
            (77, "nova", "quota"),
            (88, "nova", "chat"),
            (66, "nova", "chat"),
        ]:
            with self.assertRaises(ValueError):
                self.save(u, b, **{k: "1"})
        self.people[77].roles = []
        with self.assertRaises(ValueError):
            self.save(77, "nova", chat="1")
        with self.assertRaises(ValueError):
            self.act(55, "applications9", value=True, guild="1")
        self.assertNotIn("history9", self.panel(88))

    def test_settings(self):
        self.save(55, "yuki", minxp="4", maxxp="9", model="gpt-6-luna", welcome8="Hello {user}")
        self.assertEqual(ai_hub.select_model(self.d, "yuki"), "gpt-6-luna")
        self.assertEqual(v.get(self.d, "minxp"), "4")
        with self.assertRaises(ValueError):
            self.act(55, "bot9", bot="yuki", changes={"minxp": "3"}, previous={"minxp": "5"})
        for b, patch in [
            ("isla", {"mode": "enforce"}),
            ("mira", {"quota": "101"}),
            ("yuki", {"maxxp": "2"}),
            ("nova", {"activity": "@everyone"}),
            ("yuki", {"support": "88"}),
            ("isla", {"filter": "[3]"}),
        ]:
            with self.assertRaises(ValueError):
                self.save(55, b, **patch)
        self.assertEqual(len(self.panel(55)["history9"]), 1)
        self.save(55, "isla", filter='["TEST","test"]')
        self.assertEqual(v.get(self.d, "filter"), '["test"]')

    async def test_delivery(self):
        self.act(88, "notify9", value=True)
        arcade.interact(self.d, 88, {"action": "clock"})
        arcade.interact(self.d, 88, {"action": "clock"})
        self.assertEqual(len(self.panel(88)["inbox"]), 1)
        self.assertFalse(self.panel(55)["inbox"])
        for _ in range(2):
            await c.deliver(self.d, self.g)
        self.people[88].send.assert_awaited_once()
        self.act(88, "read9", id=100)
        self.assertTrue(self.panel(88)["inbox"][0][3])
        self.act(55, "retry9", id="88")
        with self.assertRaises(ValueError):
            self.act(88, "retry9", id="88")

    def test_playtest(self):
        data = dict(device="Android", note="Test the lift on a phone")
        with self.assertRaises(ValueError):
            self.act(88, "apply9", **data)
        self.act(55, "applications9", value=True)
        self.act(88, "apply9", **data)
        with self.assertRaises(ValueError):
            self.act(88, "apply9", **data)
        self.assertNotIn("applicants", self.panel(77))
        self.act(55, "review9", id="88", value="accepted")
        self.assertEqual(self.panel(88)["application"], "accepted")
        self.assertIn("accepted", self.panel(88)["inbox"][0][1])
        with self.assertRaises(ValueError):
            self.act(55, "review9", id="88", value="declined")

    async def test_activity(self):
        client = O(change_presence=AsyncMock())
        self.save(55, "echo", activity="Testing floor 3")
        await c.presence(client, self.d, "echo")
        await c.presence(client, self.d, "echo")
        client.change_presence.assert_awaited_once()

    async def test_bridge(self):
        import os, web_portal
        from unittest.mock import patch
        from aiohttp import ClientSession

        secret = "s" * 40
        client = O(get_guild=lambda n: self.g, is_ready=lambda: True)
        with patch.dict(os.environ, STUDIO_BRIDGE_SECRET=secret, PORT="0"):
            await web_portal.start(O(client=client, db=self.d, guild=self.g))
        self.addAsyncCleanup(client.web_runner.cleanup)
        url = "http://127.0.0.1:" + str(client.web_runner.addresses[0][1]) + "/studio"
        async with ClientSession(headers={"Authorization": "Bearer " + secret}) as s:

            async def post(**x):
                response = await s.post(url, json=x)
                return await response.json()

            status=await post(action="status9")
            self.assertEqual(set(status), {"at", "status","release"})
            self.assertEqual(status["release"],11)
            self.assertIn("error",await post(uid="88",action="v11",op="board",guild="123"))
            self.assertIn("jobs",await post(uid="55",action="v11",op="board",guild="123"))
            self.assertEqual(await post(action="road9"), {"items": []})
            data = dict(action="bot9", guild="123", bot="nova", changes={"chat": "0"}, previous={"chat": "1"})
            self.assertIn("error", await post(uid="88", **data))
            result = await post(uid="55", **data)
            self.assertEqual(result["botConfig"]["nova"]["chat"], "0")
            self.assertEqual(result["history9"][0]["who"], "55")

    async def test_bug_attachment(self):
        import controls, service, base64
        from unittest.mock import patch

        with patch.object(service, "create", new_callable=AsyncMock) as create:
            x = dict(action="open", kind="bug", body="Missing lift", image="bm90IGFuIGltYWdl")
            with self.assertRaises(ValueError):
                await controls.ticket(self.d, self.g, self.people[88], x)
            create.assert_not_awaited()
            x["image"] = base64.b64encode(b"\xff\xd8\xffimage\xff\xd9").decode()
            await controls.ticket(self.d, self.g, self.people[88], x)
            self.assertEqual(create.await_args.kwargs["screenshot"].filename, "bug.jpg")
