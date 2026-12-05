"""Periodic date updates for connected WebSocket clients."""

import asyncio
import json
from datetime import datetime

from websockets.exceptions import ConnectionClosed


def date_message(now: datetime) -> str:
    return json.dumps({"type": "date", "data": now.strftime("%Y-%m-%d %H:%M:%S")})


class DateFeed:
    def __init__(self):
        self._clients = set()

    async def handle_client(self, websocket):
        self._clients.add(websocket)
        try:
            await websocket.wait_closed()
        finally:
            self._clients.discard(websocket)

    async def broadcast(self, message: str):
        for client in self._clients.copy():
            try:
                await client.send(message)
            except (ConnectionClosed, OSError):
                self._clients.discard(client)

    async def run(self):
        while True:
            await self.broadcast(date_message(datetime.now()))
            await asyncio.sleep(1)
