"""Run with python -m unittest test_yuki."""

import os
import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace
import discord

with patch.dict(os.environ, GUILD_ID="123", OWNER_ID="456", DB_PATH=":memory:"):
    import bot as b
    import atlas as a
    import launch


class Entity:
    def __init__(self, name, **kwargs):
        self.id = id(self)
        self.name = name
        self.managed = False
        self.__dict__.update(kwargs)

    def overwrites_for(self, role):
        return self.overwrites[role]


class Server:
    def __init__(self):
        self.default_role = Entity("@everyone")
        self.me = Entity("Yuki", guild_permissions=discord.Permissions.all())
        self.owner_id = b.owner
        self.roles = []
        self.channels = []

    async def fetch_channels(self):
        return self.channels

    async def fetch_roles(self):
        return self.roles

    async def create_role(self, **kwargs):
        self.roles.append(Entity(**kwargs))
        return self.roles[-1]

    async def create_voice_channel(self, name, category, **kwargs):
        self.channels.append(
            Entity(name, type=discord.ChannelType.voice, category=category, category_id=category.id, **kwargs)
        )
        return self.channels[-1]

    async def create_category(self, name, **kwargs):
        obj = Entity(name, type=discord.ChannelType.category, **kwargs)
        self.channels.append(obj)
        return obj

    async def create_text_channel(self, name, category, **kwargs):
        self.channels.append(
            Entity(name, type=discord.ChannelType.text, category=category, category_id=category.id, **kwargs)
        )
        return self.channels[-1]


class Tests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = b.connect(":memory:")
        b.studio.migrate(self.db)
        swap = patch.object(b, "db", self.db)
        swap.start()
        self.addCleanup(swap.stop)
        self.addCleanup(self.db.close)

    async def test_setup(self):
        s = Server()
        items = await b.inventory(s)
        e, ready = b.preview(s, items)
        self.assertTrue(ready)
        self.assertLess(len(e), 6000)
        self.assertFalse(s.channels)
        await b.create_missing(s, items)
        self.assertEqual(len(s.roles), 33)
        self.assertTrue(all(r.permissions.value == 0 for r in s.roles))
        self.assertEqual(len(s.channels), 84)
        self.assertEqual(len({b.key(c.name) for c in s.channels}), 84)
        for ch in s.channels:
            cat = getattr(ch, "category", ch)
            ow = ch.overwrites[s.default_role]
            if ch.type == discord.ChannelType.voice:
                self.assertEqual(ow.view_channel, cat.name not in (b.PRIVATE, b.LIVE))
                self.assertEqual(ow.connect, ow.view_channel)
                if cat.name in (b.PRIVATE, b.LIVE):
                    ids = {t.name for t, v in ch.overwrites.items() if v.connect}
                    self.assertEqual(
                        ids,
                        (
                            {"Founder", "Moderator"}
                            if cat.name == b.PRIVATE
                            else {"Founder", "Moderator", "Alpha Tester"}
                        ),
                    )
                    self.assertFalse(ow.speak)
                continue
            self.assertEqual(
                ow.view_channel,
                cat.name not in (b.PRIVATE, b.social.DEPT)
                and b.V7_SECTIONS.get(cat.name, "public") == "public",
            )
            if cat.name in (b.INFO, b.LIVE) or cat.name in b.V7_SECTIONS:
                self.assertFalse(ow.send_messages)
        self.assertEqual((await b.inventory(s))[:3], ([], [], []))
        voice = next(
            c for c in s.channels if c.type == discord.ChannelType.voice and c.category.name == b.PRIVATE
        )
        voice.overwrites[s.default_role].view_channel = True
        self.assertIn(voice.name, (await b.inventory(s))[2])

    async def test_v7_upgrade(self):
        s = Server()
        legacy = {
            name: color
            for name, color in b.ROLES.items()
            if name not in b.RANK_KEYS and name != "Support Staff"
        }
        s.roles.append(Entity("Employee"))
        with patch.dict(b.ROLES, legacy, clear=True), patch.object(b.service, "SECTIONS", ()):
            await b.create_missing(s, await b.inventory(s))
        items = await b.inventory(s)
        self.assertEqual(len(items[0]), 8)
        await b.create_missing(s, items)
        get = lambda k: b.v7core.get(self.db, k)
        self.assertFalse(get("rank:10"))
        self.assertFalse(get("support"))
        self.assertFalse(get("mod"))
        for name, k in b.RANK_KEYS.items():
            if name != "Employee":
                self.assertEqual(get(k), str(b.match(s.roles, name)[0].id))
        for group, title, names in b.service.SECTIONS:
            cat = next(c for c in s.channels if c.name == title)
            self.assertEqual(get("category:" + group), str(cat.id))
            for name in names:
                self.assertEqual(get("room:" + name), str(next(c.id for c in s.channels if c.name == name)))
        self.assertEqual((await b.inventory(s))[:3], ([], [], []))
        room = next(c for c in s.channels if c.name == "ticket-logs")
        s.channels.remove(room)
        repair = await b.inventory(s)
        self.assertEqual([j[2] for j in repair[1]], [["ticket-logs"]])
        await b.create_missing(s, repair)
        self.assertNotEqual(get("room:ticket-logs"), str(room.id))
        b.v7core.put(self.db, "room:ticket-logs", 0)
        self.assertEqual((await b.inventory(s))[:3], ([], [], ["ticket-logs"]))

    async def test_existing(self):
        s = Server()
        s.channels.append(Entity("general", type=discord.ChannelType.text, category_id=None))
        s.me.guild_permissions = discord.Permissions.none()
        items = await b.inventory(s)
        self.assertFalse(b.preview(s, items)[1])
        self.assertEqual(items[2], ["💬・general"])
        self.assertFalse(b.is_founder(SimpleNamespace(guild=s, guild_id=123, user=Entity("outsider"))))

    async def test_review(self):
        b.submit(b.db, "idea", "A", 1)
        b.submit(b.db, "idea", "B", 2)
        b.submit(b.db, "idea", "b", 3)
        e, v = b.QueueView("pending").render()
        self.assertEqual(e.description, "B")
        interaction = SimpleNamespace(user=SimpleNamespace(id=b.owner), response=AsyncMock())
        await v.change(interaction, state="accepted")
        self.assertEqual(interaction.response.edit_message.await_args.kwargs["embed"].description, "A")
        self.assertEqual(b.QueueView("accepted").render()[0].description, "B")
        self.assertEqual(len([cmd.to_dict(b.tree) for cmd in b.tree.get_commands(guild=b.guild)]), 71)
        self.assertIsNotNone(b.tree.get_command("raid", guild=b.guild))
        self.assertIsNotNone(b.tree.get_command("setup_v9", guild=b.guild))

    async def test_existing_v2(self):
        s = Server()
        with patch.dict(b.VOICE, {}, clear=True):
            await b.create_missing(s, await b.inventory(s))
        plan = await b.inventory(s)
        self.assertEqual(sum(len(ns) for _, _, ns in plan[1]), 8)
        s.roles.append(Entity("Moderator"))
        self.assertFalse(b.preview(s, await b.inventory(s))[1])
        with self.assertRaises(ValueError):
            await b.create_missing(s, plan)

    async def test_poll_tasks(self):
        d = self.db
        num, _, _ = b.submit(d, "enemy", "Shark", 1)
        d.execute("INSERT INTO polls VALUES(?,?)", (num, "123"))
        self.assertEqual(b.studio.support(d, 123, 1), (0, 1))
        self.assertEqual(b.studio.support(d, 123, 2), (1, 2))
        self.assertFalse(a.task_data(d, num))
        b.decide_ticket(num, "accepted", b.owner)
        self.assertIsNone(b.studio.support(d, 123, 3))
        row = a.task_data(d, num)
        self.assertEqual(row[2], "backlog")
        self.assertIn("Shark", a.template(num, row))
        bug, _, _ = b.submit(d, "bug", "shark broken", 1)
        self.assertEqual(a.rank(d)[0][0], bug)
        self.assertTrue(b.studio.Vote().is_persistent())
        self.assertTrue(b.studio.Alerts().is_persistent())

    async def test_memory(self):
        for n in range(6):
            b.studio.remember(self.db, "1", str(n), "reply")
        self.assertEqual(len(b.studio.recall(self.db, "1")), 3)
        self.assertEqual(b.studio.recall(self.db, "2"), [])
        with patch("studio.time.time", return_value=10**10):
            self.assertEqual(b.studio.recall(self.db, "1"), [])
        with patch.dict(os.environ, AI_DAILY_LIMIT="1"):
            self.assertTrue(b.studio.take_budget(self.db))
            self.assertFalse(b.studio.take_budget(self.db))

    async def test_capture(self):
        self.assertIsNone(b.studio.detect("hi everyone here", "suggestions"))
        self.assertEqual(b.studio.detect("add a chicken cannon", "suggestions"), "idea")
        self.assertEqual(b.studio.detect("the elevator freezes again", "enemy-ideas"), "bug")
        self.assertIsNone(b.studio.detect("hi", "suggestions"))
        b.submit(self.db, "enemy", "microwave monster", 1)
        self.assertIn("#1", b.studio.related(self.db, 2, "enemy", "microwave monsters"))

    async def test_panels(self):
        s = Server()
        await b.create_missing(s, await b.inventory(s))
        s.text_channels = [c for c in s.channels if c.type == discord.ChannelType.text]
        for c in s.text_channels:
            c.send = AsyncMock(return_value=Entity("sent"))
            c.get_partial_message = lambda i: SimpleNamespace(edit=AsyncMock())
        self.assertFalse(await b.studio.publish_panels(s))
        self.assertFalse(await b.studio.publish_panels(s))
        self.assertEqual(sum(c.send.await_count for c in s.text_channels), len(b.studio.PANELS))
        self.assertTrue(b.studio.active(b.studio.room(s, "welcome"), "welcome"))

    async def test_distinct_bots(self):
        yuki = {cmd.name for cmd in b.tree.get_commands(guild=b.guild)}
        atlas = {cmd.to_dict(a.tree)["name"] for cmd in a.tree.get_commands(guild=a.guild)}
        self.assertEqual(
            atlas,
            {
                "control",
                "approval",
                "studio_setting",
                "emergency",
                "atlas",
                "task",
                "brief",
                "plan",
                "crew",
                "studio",
                "simulate",
                "proposal",
                "remember",
                "memory",
                "forget_rule",
                "route",
                "game_pr",
                "develop",
                "patch",
                "handoff",
            },
        )
        self.assertFalse(yuki & atlas)
        self.assertIsNot(b.client, a.client)
        self.assertTrue(a.client.intents.guilds)
        self.assertFalse(a.client.intents.members)
        i = SimpleNamespace(guild_id=a.guild.id, user=Entity("member"), response=AsyncMock())
        i.response.is_done = lambda: False
        await a.atlas.callback(i)
        self.assertEqual(i.response.send_message.await_args.kwargs["embed"].title, "Founder only")

    async def test_token_isolation(self):
        env = {
            "YUKI_TOKEN": " first ",
            "DB_PATH": "/data/relay.db",
            "AI_KEY": "one",
            "ATLAS_AI_KEY": "two",
            "GUILD_ID": "123",
        }
        self.assertEqual(list(dict(launch.workers(env))), ["bot.py"])
        self.assertEqual(len(dict(launch.workers(dict(env, ATLAS_TOKEN="first")))), 1)
        bots = dict(launch.workers(dict(env, ATLAS_TOKEN="second")))
        self.assertEqual(bots["bot.py"]["DB_PATH"], bots["atlas.py"]["DB_PATH"])
        self.assertEqual(bots["bot.py"]["YUKI_TOKEN"], "first")
        self.assertNotIn("ATLAS_TOKEN", bots["bot.py"])
        self.assertNotIn("ATLAS_AI_KEY", bots["bot.py"])
        self.assertNotIn("YUKI_TOKEN", bots["atlas.py"])
        self.assertNotIn("AI_KEY", bots["atlas.py"])
        self.assertEqual(bots["atlas.py"]["ATLAS_TOKEN"], "second")

    async def test_shared_database(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as folder:
            path = folder + "/relay.db"
            y = b.connect(path)
            second = b.connect(path)
            try:
                b.studio.migrate(y)
                num, *_ = b.submit(y, "enemy", "Chicken", 1)
                b.review(y, num, "accepted", b.owner, b.owner)
                a.migrate(second)
                self.assertEqual(a.task_data(second, num)[2], "backlog")
                with second:
                    second.execute("UPDATE jobs SET stage='testing',brief='Keep me' WHERE ticket=?", (num,))
                b.studio.migrate(y)
                self.assertEqual(y.execute("SELECT stage,brief FROM jobs").fetchone(), ("testing", "Keep me"))
                self.assertEqual(a.rank(second)[0][0], num)
                with patch.object(a, "db", second):
                    self.assertIn("Atlas", a.report().title)
            finally:
                y.close()
                second.close()

    async def test_independent_ai(self):
        with patch.dict(
            os.environ,
            {
                "STUDIO_AI_MODE": "legacy",
                "AI_URL": "https://example.invalid",
                "AI_KEY": "foo",
                "AI_MODEL": "bar",
            },
            clear=True,
        ):
            self.assertTrue(b.studio.configured())
            self.assertFalse(b.studio.configured("ATLAS_"))
            self.assertIsNone(await a.generate("test", "test"))
