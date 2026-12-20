"""Run with python -m unittest test_yuki."""

import os
import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace
import discord

with patch.dict(os.environ, GUILD_ID="123", OWNER_ID="456", DB_PATH=":memory:"):
    import bot as b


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

    async def create_category(self, name, **kwargs):
        obj = Entity(name, type=discord.ChannelType.category, **kwargs)
        self.channels.append(obj)
        return obj

    async def create_text_channel(self, name, category, **kwargs):
        self.channels.append(
            Entity(name, type=discord.ChannelType.text, category=category, category_id=category.id, **kwargs)
        )


class Tests(unittest.IsolatedAsyncioTestCase):
    async def test_setup(self):
        s = Server()
        items = await b.inventory(s)
        e, ready = b.preview(s, items)
        self.assertTrue(ready)
        self.assertLess(len(e), 6000)
        self.assertFalse(s.channels)
        await b.create_missing(s, items)
        self.assertEqual(len(s.roles), 8)
        self.assertTrue(all(r.permissions.value == 0 for r in s.roles))
        self.assertEqual(len(s.channels), 38)
        self.assertEqual(len({b.key(c.name) for c in s.channels}), 38)
        for ch in s.channels:
            cat = getattr(ch, "category", ch)
            ow = ch.overwrites[s.default_role]
            self.assertEqual(ow.view_channel, cat.name != b.PRIVATE)
            if cat.name in (b.INFO, b.LIVE):
                self.assertFalse(ow.send_messages)
        self.assertEqual(await b.inventory(s), ([], [], []))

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
        self.assertEqual(len([cmd.to_dict(b.tree) for cmd in b.tree.get_commands(guild=b.guild)]), 6)
