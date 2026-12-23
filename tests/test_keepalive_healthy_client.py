"""A client that answers each ping stays connected."""
import asyncio
import threading

import websocket
from tornado import web
from tornado.websocket import WebSocketHandler

from hivemind_websocket_protocol import (DEFAULT_WEBSOCKET_PING_INTERVAL,
                                         DEFAULT_WEBSOCKET_PING_TIMEOUT)

SCALE = 60


def test_client_that_answers_pings_is_not_dropped():
    closed, pings = [], []

    async def serve():
        app = web.Application(
            [("/", WebSocketHandler)],
            websocket_ping_interval=DEFAULT_WEBSOCKET_PING_INTERVAL / SCALE,
            websocket_ping_timeout=DEFAULT_WEBSOCKET_PING_TIMEOUT / SCALE)
        server = app.listen(0, "127.0.0.1")
        port = next(iter(server._sockets.values())).getsockname()[1]
        client = websocket.WebSocketApp(
            f"ws://127.0.0.1:{port}/",
            on_ping=lambda *_: pings.append(1),
            on_close=lambda *_: closed.append(1))
        thread = threading.Thread(target=client.run_forever, daemon=True)
        thread.start()
        await asyncio.sleep(3)
        still_open = not closed
        client.close()
        await asyncio.to_thread(thread.join, 5)
        server.stop()
        return still_open

    assert asyncio.run(serve())
    assert len(pings) >= 3
