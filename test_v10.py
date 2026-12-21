import unittest, test_web, arcade as a
from unittest.mock import patch


class Raid(unittest.TestCase):
    def setUp(self):
        test_web.Portal.setUp(self)

    def test_week(self):
        d = self.d
        s = {}
        with d, patch.object(a, "day", return_value=21003):
            a.raid_hit(d, 88, s, False)
            for _ in range(20):
                a.raid_hit(d, 22, {}, True)
            self.assertEqual(a.balance(d, 88), 250)
            self.assertEqual(a.balance(d, 22), 250)
            a.raid_hit(d, 44, {}, False)
            self.assertEqual(a.balance(d, 44), 250)
            self.assertEqual(a.balance(d, 88), 250)
            self.assertEqual(a.raid(d, 88)["total"], 102)
        with patch.object(a, "day", return_value=21010):
            self.assertEqual(a.raid(d, 88)["total"], 0)

    def test_streak(self):
        s = {}
        for i in [0, 0, 1, 2]:
            with patch.object(a, "day", return_value=21003 + i):
                a.raid_hit(self.d, 88, s, True)
        self.assertEqual(s["streak"], 3)
        self.assertEqual(set(s["badges"]), {"streak", "raid"})

    def test_daily_race_requires_mutual_visible_friend(self):
        d = self.d
        for uid in (88, 22):
            a.interact(d, uid, dict(action="share", visible=True))
        with d:
            d.execute("INSERT INTO friends(a,b) VALUES(88,22)")
            d.execute("INSERT INTO records VALUES(22,?,'daily',500,1)", (a.day(),))
            self.assertFalse(a.hub(d, 88)["races"])
            d.execute("INSERT INTO friends(a,b) VALUES(22,88)")
            self.assertEqual(list(a.hub(d, 88)["races"].values()), [500])
        a.interact(d, 22, dict(action="share", visible=False))
        self.assertFalse(a.hub(d, 88)["races"])

    def test_rules(self):
        opts = dict(version=10, seed=1553, code="30130", hero=0, floor=1, perks=[0] * 10)
        self.assertEqual(a.play(opts, "7" * 20 + "0" * 99 + "3" * 17)["done"], "won")
