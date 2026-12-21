import base64
import os
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock, Mock, patch
import discord
import development as dev
import social as s
import studio
from logic import connect, review, submit
import workflows as w
import pipeline
from test_yuki import Server, b


class V6(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.enterContext(patch.dict(os.environ, {"STUDIO_CHAT": "1"}, clear=True))
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        self.enterContext(patch.object(b, "db", self.db))
        studio.migrate(self.db)
        w.migrate(self.db)
        pipeline.migrate(self.db)
        dev.migrate(self.db)
        self.guild = g = Server()
        g.name = "Double 6"
        g.id = b.guild.id
        g.member_count = 34
        await b.create_missing(g, await b.inventory(g))
        g.text_channels = [c for c in g.channels if c.type == discord.ChannelType.text]
        for c in g.text_channels:
            c.guild = g
            c.send = AsyncMock(return_value=Obj(id=44))
            c.get_partial_message = Mock(return_value=Obj(edit=AsyncMock()))
        self.c = studio.room(g, "welcome")
        self.r = studio.room(g, "roles")
        self.client = Obj(user=Obj(id=g.me.id, display_avatar=Obj(url="https://example.invalid")))
        self.enterContext(patch.object(b, "client", self.client))
        self.n = submit(self.db, "bug", "secret ticket", 17)[0]
        review(self.db, self.n, "accepted", 1, 1)
        pipeline.decide(self.db, self.n, ("proposed", 0), "assign")

    async def test_old_panel_and_roles(self):
        old = Obj(
            author=self.client.user,
            embeds=[discord.Embed(title="🛗 Clock in at You Asked For This!")],
            delete=AsyncMock(),
        )
        self.c.fetch_message = AsyncMock(return_value=old)
        studio.save(self.db, "panel:" + str(self.c.id), 777)
        self.assertEqual(await studio.publish_panels(self.guild), [])
        old.delete.assert_awaited_once()
        self.assertIsInstance(self.r.send.await_args.kwargs["view"], studio.Alerts)
        self.c.send.assert_not_called()
        await studio.publish_panels(self.guild)
        self.r.send.assert_awaited_once()
        old.delete.assert_awaited_once()
        team = studio.room(self.guild, "meet-the-developers")
        for role in s.DESK:
            self.assertIn(role.title(), team.send.await_args.kwargs["embed"].description)

    async def test_role_failure_preserves_guide(self):
        studio.save(self.db, "panel:" + str(self.c.id), 777)
        self.guild.text_channels.remove(self.r)
        self.assertIn("roles", await studio.publish_panels(self.guild))
        self.assertEqual(studio.read(self.db, "panel:" + str(self.c.id)), "777")

    async def test_about_upgrade(self):
        g = self.guild
        c = studio.room(g, "about-us")
        c.name = "📖・about-doubleg"
        c.edit = AsyncMock()
        studio.save(self.db, "panel:" + str(c.id), 777)
        plan = await b.inventory(g)
        self.assertIs(plan[4], c)
        self.assertTrue(b.preview(g, plan)[1])
        self.assertFalse(plan[1])
        c.edit.assert_not_awaited()
        await b.create_missing(g, plan)
        c.edit.assert_awaited_once()
        c.name = c.edit.await_args.kwargs["name"]
        self.assertEqual(c.name, "📖・about-us")
        self.assertIsNone((await b.inventory(g))[4])
        await studio.publish_panels(g)
        c.send.assert_not_awaited()
        c.get_partial_message.assert_called_with(777)

    async def test_studio_guide(self):
        c = studio.room(self.guild, "about-us")
        self.assertFalse(c.overwrites_for(self.guild.default_role).send_messages)
        for _ in range(2):
            self.assertEqual(await studio.publish_panels(self.guild), [])
        c.send.assert_awaited_once()
        cards = c.send.await_args.kwargs["embeds"]
        self.assertEqual(len(cards), 4)
        self.assertLess(sum(map(len, cards)), 6000)
        body = " ".join(card.description for card in cards)
        for term in (
            "https://doubleg.cc",
            "DoubleG Studio",
            "Thac and Mint",
            "You Asked For This!",
            "Yuki",
            "Isla",
            "Nova",
            "Atlas",
            "Mira",
            "Sage",
            "Echo",
            "/submit_ticket",
            "/new",
            f"<#{self.r.id}>",
        ):
            self.assertIn(term, body)
        self.assertEqual(c.get_partial_message.return_value.edit.await_args.kwargs["embeds"], cards)
        self.assertIn(f"<#{c.id}>", studio.greeting_card(self.guild, Obj(id=15), True).description)

    async def test_join_farewell(self):
        u = Obj(id=12, display_name="Chicken", bot=False)
        await studio.publish_panels(self.guild)
        for joining, name in [(True, "welcome.gif"), (False, "farewell.gif")]:
            await studio.greeting(self.guild, u, joining)
            kwargs = self.c.send.await_args.kwargs
            self.assertEqual(kwargs["file"].filename, name)
            self.assertEqual(kwargs["embed"].image.url, "attachment://" + name)
            if joining:
                self.assertIn(f"<#{self.r.id}>", kwargs["embed"].description)
            else:
                self.assertIn("Chicken", kwargs["embed"].description)
            with open("assets/" + name, "rb") as gif:
                self.assertEqual(gif.read(6), b"GIF89a")

    def test_aliases(self):
        for r in s.DESK:
            for text in ("!" + r + " hi", "!" + r[0] + " hi", "<@!123> hi"):
                self.assertEqual(s.parse(text, r, 123), "hi")
            self.assertIsNone(s.parse("<@888> hi", r, 123, True))
            self.assertEqual(s.parse("hello", r, 123, reply=True), "hello")
        self.assertIsNone(s.parse("!yuki hi", "nova", 123, True))
        self.assertIsNone(s.parse("!budget", "echo", 123))
        self.assertIsNone(s.parse("hello", "nova", 123))
        self.assertTrue(s.intents().message_content)

    async def test_public_never_returns_budget(self):
        c = studio.room(self.guild, "general")
        m = Obj(
            content="!budget",
            channel=c,
            author=Obj(bot=False, id=12),
            guild=self.guild,
            webhook_id=None,
            reference=None,
            mentions=[],
        )
        self.assertTrue(await s.listen(self.client, m, "yuki", self.db, self.guild.id, b.owner))
        self.assertNotIn("period", c.send.await_args.kwargs["embed"].description)
        m.author.bot = True
        self.assertFalse(await s.listen(self.client, m, "yuki", self.db, self.guild.id, b.owner))

    async def test_public_dashboard_and_repeat(self):
        c = studio.room(self.guild, "currently-building")
        s.put(self.db, "board:currently-building", c.id)
        await s.boards(b, self.guild)
        await s.boards(b, self.guild)
        c.send.assert_awaited_once()
        self.assertNotIn("secret", c.send.await_args.kwargs["embed"].description)
        await s.boards(b, self.guild, True)
        c.get_partial_message.return_value.edit.assert_awaited_once()

    async def test_no_access_when_public(self):
        c = studio.room(self.guild, "studio-hq")
        s.put(self.db, "user:yuki", self.guild.me.id)
        self.assertTrue(s.private(self.db, c, b.owner))
        c.overwrites[self.guild.default_role].view_channel = True
        self.assertFalse(s.private(self.db, c, b.owner))

    async def test_meeting(self):
        c = studio.room(self.guild, "studio-discussion")
        self.guild.get_channel = lambda uid: c
        s.begin(self.db, c.id, "art direction")
        with (
            patch("social.linked", return_value="studio-discussion"),
            patch("ai_hub.post", new_callable=AsyncMock) as api,
        ):
            for role in ["echo", "mira", "nova", "atlas", "atlas"]:
                await s.meeting_turn(None, role, self.db, self.guild, b.owner)
            self.assertEqual(c.send.await_count, 3)
            api.assert_not_called()
            self.assertEqual(s.get(self.db, "meeting"), "")

    def create_patch(self):
        with self.db:
            self.db.execute(
                """INSERT INTO patches(ticket,version,path,brief,base,blob,source,context,depth,stage,stamp,branch)
        VALUES(1,1,'src/shared/Contract.lua','Change 30 to 45','abc','123','return 30','return 30','quick','queued',1,'studio/demo')"""
            )

    async def test_end_to_end_patch(self):
        self.create_patch()
        with patch(
            "ai_hub.respond", AsyncMock(side_effect=['{"old":"30","new":"45"}', "PASS: test timeout"])
        ) as ai:
            await dev.work(self.db, "nova")
            await dev.work(self.db, "echo")
            await dev.work(self.db, "nova")
            self.assertEqual(ai.await_count, 2)
        p = dev.find(self.db, 1)
        self.assertEqual(p["stage"], "ready")
        self.assertIn("+return 45", dev.diff(p))
        req = AsyncMock(
            side_effect=[{"object": {"sha": "abc"}}, None, {}, {"commit": {"sha": "def"}}, {"number": 4}]
        )
        self.assertEqual(await dev.open_pr(req, p), (4, "def"))
        self.assertEqual(req.await_args_list[3].args[2]["branch"], "studio/demo")
        self.assertEqual(base64.b64decode(req.await_args_list[3].args[2]["content"]), b"return 45")

    async def test_invalid_edit_and_stale(self):
        self.create_patch()
        p = dev.find(self.db, 1)
        for raw in ["[]", '{"old":"missing","new":"a"}', '{"old":"30","new":"30"}']:
            with self.assertRaises(ValueError):
                dev.edit(p, raw)
        w.note_build(self.db, 1, "other", "superseded")
        await dev.work(self.db, "nova")
        self.assertEqual(dev.find(self.db, 1)["stage"], "stale")

    async def test_mismatch_blocks_merge(self):
        p = dict(pr=4, base="aaa", head="bbb", branch="demo")
        req = AsyncMock(return_value={"state": "open", "head": {"sha": "different"}})
        with self.assertRaises(ValueError):
            await dev.verify(req, p)

    async def test_pause_not_retried(self):
        self.create_patch()
        with patch("ai_hub.respond", AsyncMock(return_value=None)) as ai:
            for _ in range(3):
                await dev.work(self.db, "nova")
            ai.assert_awaited_once()
        self.assertEqual(dev.find(self.db, 1)["stage"], "queued paused")

    async def test_link_scopes(self):
        from test_yuki import Entity
        import time

        g = self.guild
        users = {r: Entity(r, bot=True) for r in s.DESK}
        users["yuki"] = g.me
        g.me.bot = True
        for r, m in users.items():
            s.put(self.db, "user:" + r, m.id)
            s.put(self.db, "beat:" + r, int(time.time()))
        g.fetch_member = AsyncMock(side_effect=lambda uid: next(m for m in users.values() if m.id == uid))
        for c in g.text_channels:
            c.set_permissions = AsyncMock()
            c.overwrites_for = lambda m, c=c: c.overwrites.get(m, discord.PermissionOverwrite())
        i = Obj(
            guild=g,
            guild_id=g.id,
            user=Obj(id=b.owner),
            response=Obj(defer=AsyncMock(), is_done=lambda: True),
            followup=Obj(send=AsyncMock()),
        )
        cmd = b.tree.get_command("connect_studio", guild=b.guild)
        await cmd.callback(i, confirm=True)
        for role, slug in s.DESK.items():
            c = studio.room(g, slug)
            self.assertEqual(s.get(self.db, "link:" + str(c.id)), slug)
            if role != "yuki":
                self.assertEqual(c.set_permissions.await_args.args[0], users[role])
                c.set_permissions.assert_awaited_once()
        self.assertEqual(studio.room(g, "studio-discussion").set_permissions.await_count, 5)
        studio.room(g, "studio-hq").send.assert_awaited_once()
        for slug in s.PUBLIC:
            studio.room(g, slug).send.assert_not_awaited()
        self.assertTrue(i.followup.send.await_args.kwargs["ephemeral"])

    async def test_no_source_fallback_or_logging(self):
        import ai_hub as hub

        with (
            patch.dict(os.environ, STUDIO_OPENAI_KEY="example"),
            patch("ai_hub.reserve", return_value=hub.FALLBACK),
            patch("ai_hub.local_fallback", new_callable=AsyncMock) as fallback,
        ):
            self.assertIsNone(
                await hub.respond(self.db, "NOVA_", [dict(role="user", content="example")], patch=True)
            )
            fallback.assert_not_called()
        with (
            patch.dict(os.environ, STUDIO_OPENAI_KEY="example"),
            patch("ai_hub.reserve", return_value=(1, "gpt-6-luna")),
            patch("ai_hub.settle"),
            patch(
                "ai_hub.post",
                AsyncMock(
                    return_value=(
                        200,
                        dict(
                            status="completed",
                            output=[
                                dict(
                                    type="message", content=[dict(type="output_text", text="source excerpt")]
                                )
                            ],
                        ),
                    )
                ),
            ),
        ):
            self.assertEqual(
                await hub.respond(self.db, "NOVA_", [dict(role="user", content="example")], patch=True),
                "source excerpt",
            )
            self.assertFalse(
                self.db.execute("SELECT * FROM activity WHERE detail LIKE '%source excerpt%'").fetchone()
            )

    async def test_unrelated_message_is_preserved(self):
        old = Obj(author=Obj(id=91), embeds=[discord.Embed(title="Clock in")], delete=AsyncMock())
        self.c.fetch_message = AsyncMock(return_value=old)
        studio.save(self.db, "panel:" + str(self.c.id), 777)
        self.assertIn("review old welcome panel", await studio.publish_panels(self.guild))
        old.delete.assert_not_awaited()

    async def test_gif_upload_fallback(self):
        await studio.publish_panels(self.guild)
        self.c.send.side_effect = [
            discord.HTTPException(Obj(status=403, reason="Forbidden"), "Attach files"),
            None,
        ]
        await studio.greeting(self.guild, Obj(id=999, display_name="Chicken"), True)
        self.assertEqual(self.c.send.await_count, 2)
        self.assertNotIn("file", self.c.send.await_args.kwargs)
        self.assertIsNone(self.c.send.await_args.kwargs["embed"].image.url)
