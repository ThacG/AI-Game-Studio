import unittest, os, json
from types import SimpleNamespace as O
from unittest.mock import patch
from aiohttp import ClientSession
import test_v7, web_portal as web, v7core as v, ai_hub, launch


class Portal(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        test_v7.Checks.setUp(self)
        self.g.member_count = 5
        for m in self.people.values():
            m.display_avatar = O(url="https://cdn.discordapp.com/avatar")
            m.display_name = str(m.id)
            m.pending = False
        self.d.execute("CREATE TABLE web_audit(who TEXT,action TEXT,at INTEGER)")

    def post(self, user, action, **data):
        web.change(self.d, self.g, self.people[user], {"action": action, "guild": "123", **data})

    def panel(self, n):
        return json.loads(json.dumps(web.panel(self.d, self.g, self.people[n])))

    def test_roles(self):
        self.d.executemany(
            "INSERT INTO helpdesk (kind,uid,channel) VALUES(?,88,?)",
            [("general", 1), ("appeal", 2), ("business", 3)],
        )
        self.assertNotIn("queue", self.panel(88))
        self.assertEqual(len(self.panel(88)["tickets"]), 3)
        self.assertEqual(self.panel(77)["queue"][0]["kind"], "general")
        self.assertNotIn("cases", self.panel(77))
        self.assertEqual(self.panel(66)["queue"][0]["kind"], "appeal")
        self.assertNotIn("usage", self.panel(66))
        self.assertEqual(len(self.panel(55)["queue"]), 3)
        for n in [66, 77, 88]:
            for action in ["model", "setting", "approval", "budget"]:
                with self.assertRaises(ValueError):
                    self.post(n, action, key="xp", value="0")
        with self.assertRaises(ValueError):
            self.post(55, "setting", guild="999", key="xp", value="0")
        with self.assertRaises(ValueError):
            self.post(55, "setting", key="limit", value="100")
        self.post(55, "setting", key="xp", value="0")
        self.assertEqual(v.get(self.d, "xp"), "0")
        self.post(55, "model", key="nova", value=next(iter(ai_hub.RATES)))
        self.assertIn("nova", self.panel(55)["pins"])
        self.post(456, "model", key="nova", value="auto")
        self.assertEqual(len(self.panel(55)["audit"]), 3)
        self.people[55].roles = []
        self.assertNotIn("audit", self.panel(55))

    def test_votes(self):
        self.post(88, "pitch", kind="enemy", body="Loud shopping cart")
        self.assertEqual(len(self.panel(88)["ideas"]), 1)
        self.assertFalse(self.panel(77)["ideas"])
        self.d.execute("INSERT INTO polls VALUES(1,'222')")
        with self.assertRaises(ValueError):
            self.post(88, "vote", id=1, value=False)
        with self.d:
            self.d.execute("INSERT INTO published(n,summary) VALUES(1,'Cart')")
        self.post(88, "vote", id=1, value=False)
        self.assertEqual(self.panel(77)["polls"][0]["downs"], 1)
        self.post(88, "vote", id=1, value=True)
        self.assertEqual(self.panel(77)["polls"][0]["downs"], 0)
        self.assertEqual(self.panel(77)["polls"][0]["ups"], 1)

        self.post(55, "review", id=1, value="accepted")
        self.assertFalse(self.panel(77)["polls"])
        self.assertEqual(self.panel(88)["ideas"][0]["state"], "accepted")

    def test_budget(self):
        ai_hub.activate(self.d, 1000, v.now() + 7200)
        panel = self.panel(55)
        self.assertEqual(panel["cap"], ai_hub.cap(panel["period"][2]))
        self.post(55, "budget", id=panel["period"][0], value=True)
        self.assertTrue(ai_hub.current(self.d)[3])
        with self.assertRaises(ValueError):
            self.post(55, "setting", key="mode", value="enforce")

    async def test_http(self):
        secret = "s" * 40
        client = O(get_guild=lambda n: self.g, is_ready=lambda: True)
        with patch.dict(os.environ, STUDIO_BRIDGE_SECRET=secret, PORT="0"):
            await web.start(O(client=client, db=self.d, guild=self.g))
        self.addAsyncCleanup(client.web_runner.cleanup)
        url = "http://127.0.0.1:" + str(client.web_runner.addresses[0][1])
        async with ClientSession() as s:
            self.assertEqual((await s.post(url + "/studio", json={"uid": 55})).status, 401)
            self.assertTrue((await (await s.get(url + "/health")).json())["ready"])
            res = await s.post(
                url + "/studio", json={"uid": 55}, headers={"Authorization": "Bearer " + secret}
            )
            self.assertTrue((await res.json())["founder"])
        jobs = list(launch.workers(dict(YUKI_TOKEN="y", ATLAS_TOKEN="a", STUDIO_BRIDGE_SECRET=secret)))
        self.assertIn("STUDIO_BRIDGE_SECRET", jobs[0][1])
        self.assertNotIn("STUDIO_BRIDGE_SECRET", jobs[1][1])
