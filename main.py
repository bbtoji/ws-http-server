#!/usr/bin/env python3

import asyncio
from pathlib import Path

import websockets
from aiohttp import web

from date_feed import DateFeed

HOST = "localhost"
HTTP_PORT = 7878
WEBSOCKET_PORT = 8020
INDEX_FILE = Path(__file__).resolve().with_name("index.html")


async def index(request):
    return web.FileResponse(INDEX_FILE)


async def main():
    feed = DateFeed()
    app = web.Application()
    app.router.add_get("/", index)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        async with websockets.serve(feed.handle_client, HOST, WEBSOCKET_PORT):
            await web.TCPSite(runner, HOST, HTTP_PORT).start()
            print(f"HTTP server is running on http://{HOST}:{HTTP_PORT}")
            print(f"Websocket server is running on ws://{HOST}:{WEBSOCKET_PORT}")
            await feed.run()
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
