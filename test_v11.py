import test_web, unittest, mission11 as m, lab11, arcade, asyncio, json
from unittest.mock import patch


class Release(unittest.TestCase):
    def setUp(self):
        test_web.Portal.setUp(self)

    def call(self, u, op, **x):
        return json.loads(json.dumps(m.run(self.d, self.people[u], dict(op=op, **x))))

    def test_lift(self):
        code = self.call(88, "create")["code"]
        self.call(77, "join", code=code)
        with self.assertRaises(ValueError):
            self.call(77, "start")
        self.call(88, "start")
        self.call(88, "lock", pick="024")
        self.assertNotIn("024", str(self.call(77, "room").get("card")))
        with self.assertRaises(ValueError):
            self.call(88, "lock", pick="555")
        self.assertEqual(self.call(77, "lock", pick="13")["card"], "01234")
        self.assertEqual(self.call(88, "room")["card"], "01234")

    def test_vote(self):
        self.call(88, "enter", card="01234")
        with self.assertRaises(ValueError):
            self.call(88, "star", card="01234")
        for _ in range(2):
            self.assertEqual(self.call(77, "star", card="01234")["entries"][0][2], 1)

    def test_jobs(self):
        for u in [88, 77, 66]:
            with self.assertRaises(ValueError):
                self.call(u, "board")
        self.call(55, "draft", ticket=0, role="nova", brief="Design a lift", priority=2, depends=0)
        j = self.call(55, "board")["jobs"][0]
        self.call(55, "job", id=j["id"], rev=0, step="approve")
        with self.assertRaises(ValueError):
            self.call(55, "job", id=j["id"], rev=0, step="cancel")
        with patch("ai_hub.respond", return_value="draft"):
            asyncio.run(m.work(self.d, "nova"))
        self.assertEqual(self.call(55, "board")["jobs"][0]["state"], "review")

    def test_hit(self):
        self.call(
            55, "event", title="Shift", start=m.now(), end=m.now() + 3600, goal=2, reward=40, kind="clear"
        )
        self.call(77, "topic", topic="Rewards", enabled=False)
        self.call(77, "topic", topic="Events", enabled=False)
        for u in (77, 88, 88, 66):
            lab11.hit(self.d, u, "clear")
        self.d.commit()
        for u in (77, 88, 66):
            self.assertEqual(arcade.balance(self.d, u), 40)
        self.assertFalse(self.call(77, "export")["records"]["inbox9"])

    def test_expiry(self):
        self.call(55, "draft", ticket=0, role="atlas", brief="Break down", priority=1, depends=0)
        self.call(55, "job", id=1, rev=0, step="approve")
        with self.d:
            self.d.execute("UPDATE work11 SET state='working',until=1")
        with patch("ai_hub.respond") as respond:
            asyncio.run(m.work(self.d, "atlas"))
            respond.assert_not_called()
        self.assertEqual(self.call(55, "board")["jobs"][0]["state"], "failed")

    def test_cancel(self):
        self.call(55, "draft", ticket=0, role="echo", brief="Review", priority=1, depends=0)
        self.call(55, "job", id=1, rev=0, step="approve")

        async def cancel(*args, **kwargs):
            self.call(55, "job", id=1, rev=2, step="cancel")
            return "late reply"

        with patch("ai_hub.respond", cancel):
            asyncio.run(m.work(self.d, "echo"))
        self.assertEqual(self.call(55, "board")["jobs"][0]["state"], "cancelled")

    def test_restore(self):
        import sqlite3

        code = self.call(88, "create")["code"]
        old = self.d
        self.d = sqlite3.connect(":memory:")
        old.backup(self.d)
        m.migrate(self.d)
        self.assertEqual("ok", self.d.execute("PRAGMA integrity_check").fetchone()[0])
        self.assertEqual(self.call(88, "room")["code"], code)
        self.d.close()

    def test_proposal(self):
        import logic

        n, _, _ = logic.submit(self.d, "idea", "Lift goes sideways", 88)
        self.assertTrue(logic.review(self.d, n, "accepted", self.people[55], 456))
        self.call(55, "decision", id=n, state="proposed", revision=0, step="assign")
        self.assertEqual(self.call(55, "board")["tickets"][0]["proposal"][0], "assigned")
        with self.assertRaises(ValueError):
            self.call(55, "decision", id=n, state="proposed", revision=0, step="reject")

    def test_policy(self):
        for op in ["desk", "event", "pause", "config", "draft", "decision", "diff", "alert", "bind"]:
            with self.assertRaises(ValueError):
                self.call(88, op)
        cfg = self.call(55, "board")["settings"]
        self.call(55, "config", before=cfg, **{**cfg, "desk11": "staff"})
        self.assertEqual(self.call(66, "desk")["response"], [])
        with self.assertRaises(ValueError):
            self.call(55, "config", before=cfg, **cfg)

    def test_party_sizes(self):
        for size in range(2, 6):
            group = [55, 66, 77, 88, 456][:size]
            code = self.call(55, "create")["code"]
            for u in group[1:]:
                self.call(u, "join", code=code)
            self.call(55, "start")
            for u in group:
                slots = self.call(u, "room")["slots"]
                r = self.call(u, "lock", pick="".join(map(str, slots)))
                self.assertEqual(r["card"], "01234" if u == group[-1] else "")
            self.call(55, "leave")

    def test_polls(self):
        for k in ("poll", "season", "playtest", "xp"):
            self.call(55, "event", title=k, start=m.now(), end=m.now() + 500, kind=k, goal=1, reward=10)
        self.assertTrue(lab11.playtest(self.d))
        with self.d:
            for _ in range(3):
                lab11.hit(self.d, 88, "poll", 8)
                lab11.hit(self.d, 88, "clear")
        self.assertEqual(arcade.balance(self.d, 88), 20)
        self.assertEqual(len(self.call(88, "events")["awards"]), 1)
        self.assertEqual(m.one(self.d, "SELECT n FROM hits11 WHERE event=1"), 1)

    def test_block(self):
        with self.d:
            for u in (88, 77):
                arcade.init(self.d, u)
            self.d.execute("UPDATE players SET visible=1")
        tag = m.one(self.d, "SELECT tag FROM players WHERE uid=77")
        self.call(88, "block", tag=tag)
        with self.assertRaises(ValueError):
            arcade.interact(self.d, 88, dict(action="friend", tag=tag))
        self.call(88, "erase", confirm="DELETE")
        self.assertFalse(m.one(self.d, "SELECT visible FROM players WHERE uid=88"))
