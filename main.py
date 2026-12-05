#!/usr/bin/env python3 

import asyncio

from aiohttp import web
import websockets

from date_feed import DateFeed

url = 'localhost'
port = 7878
socket_port = 8020

async def index(request):
    return web.FileResponse('index.html')

async def main():
    feed = DateFeed()
    asyncio.create_task(feed.run())
    await websockets.serve(feed.handle_client, url, socket_port)
    
    app = web.Application()
    app.router.add_get('/', index)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, url, port)
    await site.start()
    print(f'HTTP server is running on http://{url}:{port}')
    print(f'Websocket server is running on ws://{url}:{socket_port}')

    while True:
        await asyncio.sleep(3600)

asyncio.run(main())