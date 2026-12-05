import asyncio
import json
import unittest
from datetime import datetime
from unittest.mock import AsyncMock

from date_feed import DateFeed, date_message


class ClientStub:
    def __init__(self):
        self.connected = asyncio.Event()
        self.closed = asyncio.Event()
        self.send = AsyncMock()

    async def wait_closed(self):
        self.connected.set()
        await self.closed.wait()


class DateMessageTests(unittest.TestCase):
    def test_wire_format(self):
        message = date_message(datetime(2024, 2, 29, 3, 4, 5))
        self.assertEqual(json.loads(message), {
            "type": "date",
            "data": "2024-02-29 03:04:05",
        })


class DateFeedTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.feed = DateFeed()

    async def connect(self):
        client = ClientStub()
        handler = asyncio.create_task(self.feed.handle_client(client))
        self.addAsyncCleanup(asyncio.wait_for, handler, timeout=2)
        self.addCleanup(client.closed.set)
        await asyncio.wait_for(client.connected.wait(), timeout=2)
        return client, handler

    async def test_only_connected_clients_receive_updates(self):
        first, handler = await self.connect()
        second, _ = await self.connect()
        await self.feed.broadcast("first update")
        first.send.assert_awaited_once_with("first update")
        second.send.assert_awaited_once_with("first update")

        first.closed.set()
        await handler
        await self.feed.broadcast("next update")
        first.send.assert_awaited_once()
        second.send.assert_awaited_with("next update")

    async def test_send_failure_then_handler_cleanup(self):
        failed, handler = await self.connect()
        healthy, _ = await self.connect()
        failed.send.side_effect = OSError("connection lost")
        await self.feed.broadcast("first update")
        failed.closed.set()
        await handler
        await self.feed.broadcast("next update")
        failed.send.assert_awaited_once()
        self.assertEqual(healthy.send.await_count, 2)

    async def test_handler_cleanup_during_send(self):
        client, handler = await self.connect()

        async def close_during_send(message):
            client.closed.set()
            await handler
            raise OSError("connection lost")

        client.send.side_effect = close_during_send
        await self.feed.broadcast("first update")
        await self.feed.broadcast("next update")
        client.send.assert_awaited_once()

    async def test_unexpected_error_is_visible(self):
        client, _ = await self.connect()
        client.send.side_effect = ValueError("invalid message")
        with self.assertRaises(ValueError):
            await self.feed.broadcast("bad update")
