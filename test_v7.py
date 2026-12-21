import os, asyncio, tempfile, unittest, sqlite3
from types import SimpleNamespace as O
from unittest.mock import patch, Mock, AsyncMock
from pathlib import Path
import discord
from test_yuki import b, a, Entity, Server
import logic, studio, community, service, founder, v7core as v, crew, launch, social, workflows, pipeline, development

ENV = dict(OWNER_ID="456", GUILD_ID="123", DB_PATH=":memory:", FOUNDER_ROLE_ID="333", STUDIO_CHAT="1")
with patch.dict(os.environ, ENV):
    import isla


class Checks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, ENV, clear=True))
        self.d = d = logic.connect(":memory:")
        self.addCleanup(d.close)
        for module in (studio, workflows, pipeline, development):
            module.migrate(d)
        for module, key in ((b, "db"), (a, "db"), (isla, "d"), (service, "d")):
            self.enterContext(patch.object(module, key, d))
        self.g = g = Server()
        g.id = 123
        g.owner_id = 456
        g.name = "Studio"
        g.me.bot = True
        g.me.top_role = 80
        self.f = Entity("Founder", id=333, permissions=discord.Permissions.none())
        self.mod = Entity("Moderator", id=334, permissions=discord.Permissions.none())
        self.support = Entity("Support", id=335, permissions=discord.Permissions.none())
        g.roles = [self.f, self.mod, self.support]
        g.get_role = lambda x: next((r for r in g.roles if r.id == x), None)
        g.get_channel = lambda x: next((r for r in g.channels if r.id == x), None)
        self.people = {}
        for n, roles, h in [
            (456, [], 90),
            (55, [self.f], 85),
            (66, [self.mod], 60),
            (77, [self.support], 50),
            (88, [], 1),
        ]:
            self.people[n] = Entity(
                "User",
                id=n,
                guild=g,
                roles=roles,
                top_role=h,
                bot=False,
                guild_permissions=discord.Permissions.none(),
                send=AsyncMock(),
                timeout=AsyncMock(),
                kick=AsyncMock(),
                is_timed_out=lambda: False,
            )
        g.fetch_member = AsyncMock(side_effect=lambda n: self.people[n])
        g.get_member = self.people.get
        g.ban = AsyncMock()
        v.put(d, "mod", 334)
        v.put(d, "support", 335)

    def interaction(self, num, channel=None):
        return O(
            guild=self.g,
            guild_id=123,
            user=self.people[num],
            channel=channel,
            response=O(is_done=lambda: True, defer=AsyncMock(), edit_message=AsyncMock()),
            followup=O(send=AsyncMock()),
        )

    def test_launcher(self):
        names = [*social.DESK, "isla"]
        env = {**ENV, **{k.upper() + "_TOKEN": k for k in names}, "ATLAS_GAME_PAT": "example"}
        jobs = list(launch.workers(env))
        self.assertEqual(len(jobs), 7)
        for name, (file, settings) in zip(names, jobs):
            self.assertEqual(settings["FOUNDER_ROLE_ID"], "333")
            self.assertEqual([x for x in settings if x.endswith("_TOKEN")], [name.upper() + "_TOKEN"])
            self.assertEqual("ATLAS_GAME_PAT" in settings, name == "atlas")
        self.assertEqual(jobs[-1][0], "isla.py")

    async def test_access_all_seven(self):
        for n in (456, 55, 66, 77, 88):
            i = self.interaction(n)
            for fn in (a.authorised, b.authorised, b.is_founder, v.owner):
                self.assertEqual(bool(fn(i)), n in (456, 55))
            for r in workflows.TEAM:
                self.assertEqual(bool(await crew.Specialist(r, self.d, 123, 456).guard(i)), n in (456, 55))
            self.assertEqual(await isla.tree.interaction_check(i), n in (456, 55, 66))
            self.assertEqual(service.helper(i.user, "general"), n in (456, 55, 77))
            self.assertEqual(service.helper(i.user, "appeal"), n in (456, 55, 66))
            self.assertEqual(service.helper(i.user, "purchase"), n in (456, 55))

    def test_impostors(self):
        i = self.interaction(55)
        i.user.roles = [Entity("Founder", id=111)]
        self.assertFalse(v.owner(i))
        i.user.roles = [self.f]
        self.f.managed = True
        self.assertFalse(v.owner(i))
        self.f.managed = False
        for val in ("", "123", "abcdef"):
            with patch.dict(os.environ, FOUNDER_ROLE_ID=val):
                self.assertFalse(v.owner(i))
        i.guild_id = 234
        self.assertFalse(a.authorised(i))

    def test_decisions(self):
        n = logic.submit(self.d, "idea", "test", 44)[0]
        b.decide_ticket(n, "accepted", self.people[66])
        self.assertEqual(logic.top(self.d, "pending")[0][0], n)
        b.decide_ticket(n, "accepted", self.people[55])
        self.assertEqual(logic.top(self.d, "accepted")[0][0], n)

    def test_founder_private(self):
        c = Entity("hq", guild=self.g, overwrites=b.rules(self.g, b.PRIVATE))
        self.assertTrue(c.overwrites[self.f].view_channel)
        v.put(self.d, "user:yuki", self.g.me.id)
        social.put(self.d, "user:yuki", self.g.me.id)
        self.assertTrue(social.private(self.d, c, 456))
        c.overwrites[self.mod] = discord.PermissionOverwrite(view_channel=True)
        self.assertFalse(social.private(self.d, c, 456))

    def test_activity_persists(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = tmp + "/test.db"
            d = logic.connect(path)
            self.assertTrue(community.activity(d, 1, "A chicken has arrived!", 119))
            d.close()
            d = logic.connect(path)
            self.assertFalse(community.activity(d, 1, "Another floor opened", 120))
            self.assertFalse(community.activity(d, 1, "Another floor opened", 178))
            self.assertTrue(community.activity(d, 1, "Another floor opened", 179))
            self.assertFalse(community.activity(d, 1, "a CHICKEN has ARRIVED!!!! 242", 240))
            self.assertEqual(community.score(d, 1), 18)
            self.assertNotIn("chicken", str(d.execute("SELECT * FROM chat_levels").fetchall()))
            d.close()

    async def test_xp_delivery(self):
        c = Entity("general", guild=self.g, id=72, permissions_for=lambda _: O(view_channel=True))
        v.put(self.d, "watch", "72 73")
        v.put(self.d, "support-on", 1)
        m = O(
            guild=self.g,
            channel=c,
            author=self.people[55],
            webhook_id=None,
            attachments=[],
            mention_everyone=False,
            raw_mentions=[],
            content="k",
        )
        with (
            patch.object(b, "intents", O(message_content=True)),
            patch.object(community, "roles", new_callable=AsyncMock) as sync,
            patch.object(social, "listen", new_callable=AsyncMock, return_value=True),
        ):
            await b.client.on_message(m)
            self.assertEqual(community.score(self.d, 55), 5)
            self.assertIn("Next award", community.xp_status(b, c, 55))
            m.content = "A different message"
            c.id = 73
            await b.client.on_message(m)
            self.assertEqual(community.score(self.d, 55), 5)
            self.d.execute("UPDATE chat_levels SET last=0,total=561")
            self.d.commit()
            await b.client.on_message(m)
            self.assertEqual(community.score(self.d, 55), 570)
            self.assertEqual(sync.await_count, 2)
            c.id = 74
            self.assertIn("no XP", community.xp_status(b, c, 55))

    def test_progressive_levels(self):
        starts = [v.level_start(level) for level in range(1, 101)]
        self.assertEqual(starts[-1], 1062567)
        costs = [b - a for a, b in zip(starts, starts[1:])]
        self.assertTrue(all(b > a for a, b in zip(costs, costs[1:])))
        for level, total in enumerate(starts, 1):
            self.assertEqual(community.rank(total)[0], level)
            if level > 1:
                self.assertEqual(community.rank(total - 1)[0], level - 1)
        self.d.execute("INSERT INTO chat_levels VALUES(88,99,0,'')")
        self.d.commit()
        self.assertEqual(community.activity(self.d, 88, "abcdefghijklmnopqrst", 100), 10)
        card = community.profile(self.d, 88)
        self.assertIn("Level 2", card)
        self.assertIn("9 / 123 XP", card)
        self.assertIn("114 XP to Level 3", card)

    def test_legacy_xp_conversion(self):
        with self.d:
            self.d.execute("DELETE FROM v7 WHERE k IN ('progressive-xp-v1','progressive-xp-v2')")
            self.d.execute("INSERT INTO chat_levels VALUES(88,409,321,'abc')")
        for _ in range(2):
            v.migrate(self.d)
            self.assertEqual(
                self.d.execute("SELECT total,last,hashes FROM chat_levels").fetchone(), (571, 321, "abc")
            )

    def test_progressive_migration(self):
        with self.d:
            self.d.execute("DELETE FROM v7 WHERE k='progressive-xp-v2'")
            self.d.execute("INSERT INTO chat_levels VALUES(88,472,321,'abc')")
            self.d.execute("INSERT INTO chat_levels VALUES(89,138045,321,'abc')")
        for _ in range(2):
            v.migrate(self.d)
            self.assertEqual(community.score(self.d, 88), 571)
            self.assertEqual(community.score(self.d, 89), 1062577)

    def test_no_daily_limit(self):
        for n in range(300):
            self.assertEqual(community.activity(self.d, 88, "hello" + chr(97 + n % 26), 60 * n + 60), 6)
        self.assertFalse(community.activity(self.d, 88, "too soon", 18001))
        self.assertEqual(community.score(self.d, 88), 1800)

    def test_past_last_role(self):
        self.d.execute("INSERT INTO chat_levels VALUES(88,?,0,'')", (v.level_start(101) - 1,))
        self.d.commit()
        self.assertEqual(community.activity(self.d, 88, "abcdefghijklmnopqrst", 100), 10)
        self.assertEqual(community.rank(community.score(self.d, 88)), (101, 100))
        card = community.profile(self.d, 88)
        self.assertIn("Elevator Legend", card)
        self.assertIn("9 / 32,100 XP", card)
        self.assertIn("XP to Level 102", card)
        self.assertEqual(community.rank(v.level_start(1000000)), (1000000, 100))

    def test_xp_scaling(self):
        for uid, (text, points) in enumerate(
            [
                ("123 🎉", 0),
                ("k", 5),
                ("好", 5),
                ("你好", 5),
                ("hey!!", 5),
                ("abcd", 6),
                ("abcdefg", 6),
                ("abcdefgh", 7),
                ("abcdefghijk", 7),
                ("abcdefghijkl", 8),
                ("abcdefghijklmno", 8),
                ("abcdefghijklmnop", 9),
                ("abcdefghijklmnopqrs", 9),
                ("abcdefghijklmnopqrst", 10),
                ("a" * 300, 0),
                (
                    "the quick brown fox jumps over the lazy dog and then a chicken followed the elevator into a different supermarket today",
                    10,
                ),
            ]
        ):
            self.assertEqual(community.activity(self.d, uid, text, 100), points)

    async def test_closed_delete(self):
        n = service.book(self.d, 88, "general")
        c = Entity(
            "support",
            id=670,
            category_id=56,
            guild=self.g,
            topic=f"Double6 support #{n} • private",
            overwrites={self.g.default_role: discord.PermissionOverwrite(view_channel=False)},
            delete=AsyncMock(),
            send=AsyncMock(),
        )
        service.update(n, stage="open", channel=c.id)
        v.put(self.d, "category:cases", 56)
        await service.handle(self.interaction(55, c), "delete", "confirm")
        c.delete.assert_not_called()
        with patch.object(service, "refresh", new_callable=AsyncMock):
            await service.close(c, service.ticket(c), 88)
        view = c.send.await_args.kwargs["view"]
        self.assertTrue(view.is_persistent())
        await service.handle(self.interaction(77, c), "delete", "confirm")
        c.delete.assert_not_called()
        i = self.interaction(55, c)
        await view.children[0].callback(i)
        confirm = i.followup.send.await_args.kwargs["view"]
        service.update(n, stage="open", closed=None)
        await confirm.children[0].callback(i)
        c.delete.assert_not_called()
        service.update(n, stage="closed", closed=v.now())
        await service.handle(i, "delete")
        await i.followup.send.await_args.kwargs["view"].children[0].callback(i)
        c.delete.assert_awaited_once()
        self.assertEqual(
            self.d.execute("SELECT uid,channel,stage FROM helpdesk").fetchone(), (None, None, "expired")
        )

    async def test_deleted_evidence(self):
        g = self.g
        g.filesize_limit = 10 * 1024**2
        source = Entity("general", id=71, guild=g, permissions_for=lambda _: O(view_channel=True))
        log = Entity(
            "message-logs",
            id=72,
            guild=g,
            send=AsyncMock(),
            overwrites={g.default_role: discord.PermissionOverwrite(view_channel=False)},
        )
        g.channels.extend([source, log])
        v.put(self.d, "watch", "71")
        v.put(self.d, "room:message-logs", 72)
        a = O(filename="cat.png", id=32, size=4, read=AsyncMock(return_value=b"abcd"))
        m = O(
            guild=g,
            channel=source,
            id=1234,
            author=self.people[88],
            webhook_id=None,
            content="**hello** @everyone\n你好  " * 100,
            attachments=[a],
        )
        await isla.on_message(m)
        with patch.object(isla.client, "get_guild", return_value=g):
            await isla.on_raw_message_delete(
                O(guild_id=123, channel_id=71, message_id=m.id, cached_message=m)
            )
            files = log.send.await_args.kwargs["files"]
            self.assertEqual([f.fp.read() for f in files], [m.content.encode(), b"abcd"])
            self.assertTrue(files[1].spoiler)
            self.assertFalse(isla.uploads)
            a.read.assert_awaited_once_with()
            await isla.on_raw_bulk_message_delete(
                O(guild_id=123, channel_id=71, message_ids={22, 23}, cached_messages=[])
            )
            self.assertEqual(log.send.await_count, 3)
            self.assertIn("unavailable", log.send.await_args.kwargs["embed"].description)
            log.overwrites[g.default_role].view_channel = True
            await isla.deleted(g, 71, m.id, m)
            self.assertEqual(log.send.await_count, 3)
            log.overwrites[g.default_role].view_channel = False
            source.permissions_for = lambda _: O(view_channel=False)
            await isla.deleted(g, 71, m.id, m)
            self.assertEqual(log.send.await_count, 3)

    def test_leveling(self):
        for text in (
            "!help can I have some XP",
            "aaa",
            "hellohellohellohello",
            "https://phishing.test",
            "FREE NITRO LINK",
            "<:fancyname:1111111>",
        ):
            self.assertFalse(community.activity(self.d, 1, text, 701))
        for key in ("accepted", "released", "playtest", "event", "bug", "help"):
            community.badge(self.d, 1, key + ":5")
        self.assertEqual(community.score(self.d, 1), 0)
        self.assertNotIn("<@1>", community.leaders(self.d))
        self.assertIn("Inventor", community.profile(self.d, 1))
        self.assertEqual(community.rank(562), (5, 5))
        self.assertEqual(community.rank(1062567), (100, 100))

    def test_private_export(self):
        data = service.render(42, [("<img>", "2026", "<script>hello</script>&")])
        self.assertIn(b"&lt;script&gt;", data)
        self.assertNotIn(b"<img>", data)

    def test_limits(self):
        n = service.book(self.d, 11, "general")
        with self.assertRaises(ValueError):
            service.book(self.d, 11, "general")
        v.put(self.d, "cooldown", 0)
        service.book(self.d, 11, "appeal")
        with self.assertRaises(ValueError):
            service.book(self.d, 11, "report")
        service.update(n, stage="closed")
        self.assertGreater(service.book(self.d, 11, "report"), n)

    def test_filters(self):
        m = O(
            content="You should come over",
            attachments=[],
            raw_mentions=[],
            raw_role_mentions=[],
            author=O(id=2222),
        )
        isla.recent.clear()
        self.assertEqual([isla.detect(m, n) for n in range(3)], [None, None, "repeat"])
        m.content = "discord.gg/example"
        self.assertEqual(isla.detect(m, 4), "invite")
        m.raw_mentions = list(range(6))
        self.assertEqual(isla.detect(m, 5), "mass mentions")
        self.assertEqual(v.get(self.d, "mode", "off"), "off")

    async def test_founder_approval_once(self):
        await isla.dispatch(self.people[66], "ban", self.people[88], "Reason here")
        self.g.ban.assert_not_called()
        self.assertIsNone(v.take(self.d, "moderation"))
        v.choose(self.d, 1, True, 55)
        with self.assertRaises(ValueError):
            v.choose(self.d, 1, False, 456)
        self.assertEqual(v.get(self.d, "decision:1"), "55")
        for _ in range(2):
            await v.consume(self.d, "moderation", self.g, lambda b, a: isla.approved(self.g, b, a))
        self.g.ban.assert_awaited_once()
        self.assertIn("Reason here", isla.details(1))
        self.assertIn("done", isla.details(1))

    async def test_revocation(self):
        for who in (55, 66):
            await isla.dispatch(self.people[66], "kick", self.people[88], "Check roles")
            n = self.d.execute("SELECT max(id) FROM requests").fetchone()[0]
            v.choose(self.d, n, True, 55)
            with patch.object(self.people[who], "roles", []):
                await v.consume(self.d, "moderation", self.g, lambda b, a: isla.approved(self.g, b, a))
            self.people[88].kick.assert_not_called()
            self.assertEqual(
                self.d.execute("SELECT state FROM requests WHERE id=?", (n,)).fetchone()[0], "inspect"
            )

    async def test_protection_and_pause(self):
        for who in (55, 456, 66):
            with self.assertRaises(ValueError):
                await isla.dispatch(self.people[66], "kick", self.people[who], "Issue")
        v.put(self.d, "pause", 1)
        with self.assertRaises(ValueError):
            await isla.dispatch(self.people[66], "warn", self.people[88], "Issue")
        self.assertEqual(self.d.execute("SELECT count(*) FROM cases").fetchone()[0], 0)

    async def test_ticket_permission_and_handoff(self):
        c = Entity("bug", id=777, guild=self.g, send=AsyncMock(return_value=O(id=1)))
        service.book(self.d, 88, "bug")
        service.update(1, channel=c.id, stage="open")
        await service.handle(self.interaction(66, c), "claim")
        self.assertIsNone(service.ticket(c)["agent"])
        await service.handle(self.interaction(77, c), "claim")
        self.assertEqual(service.ticket(c)["agent"], 77)
        await service.handle(self.interaction(55, c), "handoff_bug", "Chicken escapes elevator")
        self.assertEqual(service.ticket(c)["linked"], 1)
        self.assertEqual(logic.top(self.d, "pending")[0][2], "Chicken escapes elevator")

    async def test_forms(self):
        for kind in service.FORMS:
            modal = service.Form(kind)
            self.assertLessEqual(len(modal.children), 5)
            self.assertLessEqual(len(modal.title), 45)
        for panel in [service.Panel(), service.Controls(), studio.Vote()]:
            self.assertTrue(panel.is_persistent())
        self.assertIn("👑 **Thac and Mint**", studio.PANELS["meet-the-developers"][1])
        for k in ("rules", "faq", "meet-the-developers"):
            self.assertIn("Isla", studio.PANELS[k][1])

    def test_feedback(self):
        d = self.d
        logic.submit(d, "bug", "private words", 44)
        with d:
            d.execute("INSERT INTO polls VALUES(1,'9')")
            d.execute("INSERT INTO published(n,summary) VALUES(1,'Safe summary')")
        self.assertEqual(community.vote(d, 9, 44, False), (1, 0, 1))
        self.assertIn("Safe summary", community.trending(d))
        self.assertIsNotNone(b.QueueView("pending").render()[1])
        self.assertEqual(community.vote(d, 9, 44, True), (1, 1, 0))
        logic.review(d, 1, "accepted", 456, 456)
        self.assertIsNone(community.vote(d, 9, 44, True))
        with self.assertRaises(ValueError):
            community.patch_text(d, "1.0", [1])
        with d:
            d.execute("INSERT INTO jobs(ticket,stage) VALUES(1,'released')")
        self.assertNotIn("private words", community.patch_text(d, "1.0", [1]))
        self.assertEqual(community.source_rows(d)[0][2], "released")

    async def test_console(self):
        n = v.enqueue(self.d, "publish", 55, {"text": "Sample"})
        self.assertIn("#1", founder.screen(self.d, "Approvals"))
        i = self.interaction(55)
        await founder.review(self.d, i, n)
        view = i.followup.send.await_args.kwargs["view"]
        await view.children[0].callback(i)
        self.assertEqual(v.take(self.d, "publish")[0], n)
        for page in (
            "Overview",
            "Approvals",
            "Development",
            "AI budget",
            "Community",
            "Security",
            "Settings",
            "History",
        ):
            self.assertTrue(founder.screen(self.d, page))

    def test_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "data.sqlite"
            db = logic.connect(path)
            v.put(db, "setting", "sample")
            founder.copy_db(path, path.with_suffix(".bak"))
            second = logic.connect(path.with_suffix(".bak"))
            self.assertEqual(v.get(second, "setting"), "sample")
            db.close()
            second.close()

    def test_isla_schema(self):
        for cmd in isla.tree.get_commands(guild=isla.G):
            dto = cmd.to_dict(isla.tree)
            self.assertTrue(1 <= len(dto["description"]) <= 100)

    async def test_provision_repeat_and_guide(self):
        g = self.g
        g.categories = []
        g.text_channels = []

        async def category(name, overwrites):
            cat = Mock(spec=discord.CategoryChannel)
            cat.id = id(cat)
            cat.name = name
            cat.channels = []
            cat.overwrites = overwrites
            g.channels.append(cat)
            g.categories.append(cat)
            return cat

        async def room(name, category, overwrites, **kw):
            c = Entity(
                name,
                guild=g,
                category=category,
                category_id=category.id,
                overwrites=overwrites,
                topic=kw.get("topic"),
            )
            c.mention = f"<#{c.id}>"
            c.send = AsyncMock(return_value=O(id=c.id + 1))
            c.get_partial_message = Mock(return_value=O(edit=AsyncMock()))
            c.set_permissions = AsyncMock()
            g.channels.append(c)
            g.text_channels.append(c)
            category.channels.append(c)
            return c

        g.create_category = category
        g.create_text_channel = room
        self.people[999] = Entity("Isla", id=999, bot=True)
        v.put(self.d, "isla", 999)
        for _ in range(2):
            await service.provision(g, self.mod, self.support)
        self.assertEqual(len(g.categories), 4)
        self.assertEqual(len(g.text_channels), len(v.PUBLIC + v.MOD + v.SUPPORT))
        self.assertEqual(await service.refresh_guides(g), [])
        c = g.get_channel(service.config("room:open-a-ticket", 0))
        c.send.assert_awaited_once()
        self.assertEqual(c.get_partial_message.return_value.edit.await_count, 2)
        self.assertIn(self.people[999], v.room(self.d, g, "security-alerts").overwrites)
        v.put(self.d, "cooldown", 0)
        v.put(self.d, "limit", 6)
        for k in service.FORMS:
            i = self.interaction(88)
            await service.create(i, k, [("Question", "secret")])
            c = g.text_channels[-1]
            self.assertFalse(c.overwrites[g.default_role].view_channel)
            self.assertIn(self.f, c.overwrites)
            self.assertIn(self.people[88], c.overwrites)
            self.assertEqual(self.mod in c.overwrites, k in ("appeal", "report"))
            self.assertEqual(self.support in c.overwrites, k in ("general", "bug"))
            self.assertNotIn(self.people[999], c.overwrites)
            self.assertEqual(service.ticket(c)["kind"], k)
        self.assertEqual(self.d.execute("SELECT count(*) FROM tickets").fetchone()[0], 0)

    async def test_lock_roundtrip(self):
        c = Entity("general", guild=self.g, id=786, mention="general")
        c.permissions_for = lambda r: O(view_channel=True)
        c.overwrites = {
            self.g.default_role: discord.PermissionOverwrite(send_messages=True, read_message_history=True)
        }

        async def change(role, overwrite, reason):
            c.overwrites[role] = overwrite

        c.set_permissions = change
        v.put(self.d, "watch", 786)
        await isla.channel_action(self.people[66], c, "lock")
        self.assertFalse(c.overwrites_for(self.g.default_role).send_messages)
        await isla.channel_action(self.people[55], c, "unlock")
        p = c.overwrites_for(self.g.default_role)
        self.assertTrue(p.send_messages and p.read_message_history)
        self.assertIsNone(p.send_messages_in_threads)

    async def test_no_actions_observe(self):
        c = Entity("general", id=661, mention="general", guild=self.g)
        c.permissions_for = lambda r: O(view_channel=True)
        v.put(self.d, "watch", 661)
        v.put(self.d, "mode", "observe")
        u = Mock(spec=discord.Member)
        u.id = 88
        u.roles = []
        u.guild = self.g
        u.bot = False
        u.guild_permissions = discord.Permissions.none()
        u.top_role = 1
        m = O(
            guild=self.g,
            channel=c,
            webhook_id=None,
            id=332,
            content="discord.gg/example",
            raw_mentions=[],
            raw_role_mentions=[],
            author=u,
            attachments=[],
            delete=AsyncMock(),
        )
        await isla.inspect_message(m)
        m.delete.assert_not_called()
        self.assertIn("1 flagged", isla.metric())
        v.put(self.d, "mode", "enforce")
        await isla.inspect_message(m)
        m.delete.assert_awaited_once()
        self.assertIn("1 blocked", isla.metric())

    async def test_release_badges_no_xp(self):
        d = self.d
        n = logic.submit(d, "idea", "anonymous test", 88)[0]
        logic.review(d, n, "accepted", 456, 456)
        self.g.text_channels = []
        with d:
            d.execute("INSERT INTO jobs(ticket,stage) VALUES(1,'released')")
        await community.periodic(b, self.g)
        self.assertEqual(community.score(d, 88), 0)
        self.assertIn("Inventor", community.profile(d, 88))
