import unittest, time, json
from unittest.mock import patch
import test_web, arcade as a, controls, v7core as v, community, ai_hub, logic


class Arcade(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        test_web.Portal.setUp(self)

    def do(self, action, u=88, **data):
        return a.interact(self.d, u, dict(action=action, **data))

    def test_money(self):
        for i in range(3):
            self.do("clock")
        self.assertEqual(a.balance(self.d, 88), 25)
        with self.assertRaises(ValueError):
            self.do("buy", item="cyan")
        with self.d:
            a.pay(self.d, 88, "test", 500)
        self.do("buy", item="cyan")
        with self.assertRaises(ValueError):
            self.do("buy", item="cyan")
        self.assertEqual(a.balance(self.d, 88), 275)
        self.assertEqual(community.score(self.d, 88), 0)

    def test_shifts(self):
        with patch.object(a.secrets, "randbelow", return_value=3 + 50 + 1500 - 1):
            r = self.do("launch", mode="shift", hero=0)
        self.assertEqual(r["code"], "30130")
        log = "7" * 20 + "0" * 99 + "3" * 17
        with self.assertRaises(ValueError):
            self.do("finish", keys=log, nonce=r["nonce"])
        with patch.object(a.time, "time", return_value=time.time() + 13):
            with self.assertRaises(ValueError):
                self.do("finish", keys="000", nonce=r["nonce"], score=999999)
            win = self.do("finish", keys=log, nonce=r["nonce"])
            self.assertEqual(win["phase"], "won")
            with self.assertRaises(ValueError):
                self.do("finish", keys=log, nonce=r["nonce"])
            with self.assertRaises(ValueError):
                self.do("next", perk=33, nonce=win["nonce"])
            self.do("bank", nonce=win["nonce"])
            with self.assertRaises(ValueError):
                self.do("bank", nonce=win["nonce"])
            self.assertEqual(a.balance(self.d, 88), win["pot"] + 15)
            self.assertEqual(a.hub(self.d, 88)["weekly"][0]["tag"], "Private")

    def test_creator(self):
        with self.assertRaises(ValueError):
            self.do("publish", code="30130")
        r = self.do("launch", mode="workshop", code="30130")
        with patch.object(a.time, "time", return_value=time.time() + 13):
            self.do("finish", keys="7" * 20 + "0" * 99 + "3" * 17, nonce=r["nonce"])
        self.do("publish", code="30130")
        with self.assertRaises(ValueError):
            self.do("star", code="30130")
        for u in range(5):
            self.do("star", u, code="30130")
        self.do("star", 2, code="30130")
        self.do("star", 2, code="30130")
        self.assertEqual(a.balance(self.d, 88), 100)
        self.assertFalse(a.hub(self.d, 88)["weekly"])

    def test_private(self):
        for u in (88, 55):
            self.do("share", u, visible=True)
        tag = a.card(self.d, 55)["tag"]
        self.do("friend", tag=tag)
        self.do("friend", 55, tag=a.card(self.d, 88)["tag"])
        self.assertTrue(a.hub(self.d, 88)["friends"][0][2])
        self.do("share", visible=False)
        self.assertFalse(a.hub(self.d, 55)["friends"])
        self.assertNotIn("uid", a.card(self.d, 55))

    def test_limit(self):
        with self.assertRaises(ValueError):
            self.do("launch", mode="shift", hero=4)
        with self.assertRaises(ValueError):
            self.do("launch", mode="workshop", code="00000;")
        for key in ("0" * 1081, "!", ""):
            with self.assertRaises(ValueError):
                a.play({}, key)

    def test_config(self):
        def change(n, **kw):
            controls.edit(self.d, self.g, self.people[n], kw)

        for u in (66, 77, 88):
            with self.assertRaises(ValueError):
                change(u, action="configure", changes={"cool": "15"})
        with self.assertRaises(ValueError):
            change(55, action="configure", changes={"mod": "88"})
        change(55, action="configure", changes={"quota:nova": "0", "cool": "29"})
        self.assertEqual(ai_hub.role_limit(self.d, 100000, "nova"), 0)
        change(55, action="restore", id=1)
        self.assertEqual(ai_hub.role_limit(self.d, 100000, "nova"), 38000)
        self.assertEqual(v.get(self.d, "cool"), "60")

    def test_approval(self):
        with self.assertRaises(ValueError):
            controls.edit(
                self.d,
                self.g,
                self.people[88],
                dict(action="moderate", kind="warn", body="test", target="77"),
            )
        controls.edit(
            self.d, self.g, self.people[66], dict(action="moderate", kind="warn", body="test", target="77")
        )
        self.assertEqual(self.d.execute("SELECT state FROM requests").fetchone()[0], "pending")

    def test_bonus(self):
        n = logic.submit(self.d, "enemy", "test", 88)[0]
        logic.review(self.d, n, "accepted", self.people[55], 456)
        self.do("clock")
        self.do("clock")
        self.assertEqual(a.balance(self.d, 88), 275)
