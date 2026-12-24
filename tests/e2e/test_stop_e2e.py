"""``stop()`` ends a real listener and tells its clients."""
import asyncio
import base64
import socket
import threading
import time

import pytest
from hivescope.node import MasterNode
from tornado.websocket import websocket_connect

import hivemind_websocket_protocol
from hivemind_websocket_protocol import (LOCAL_HEALTH_PATH,
                                         HiveMindWebsocketProtocol)


@pytest.fixture
def listener():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    master = MasterNode.create("M0", require_crypto=False, handshake_enabled=True)
    master.db.add_client("S0", "key", password="correct horse battery staple 91")
    protocol = HiveMindWebsocketProtocol(
        config={"host": "127.0.0.1", "port": port}, hm_protocol=master.hm_protocol)
    protocol.port = port
    protocol.gone = []
    disconnected = master.hm_protocol.handle_client_disconnected

    def record(client):
        protocol.gone.append(client.key)
        disconnected(client)

    master.hm_protocol.handle_client_disconnected = record
    yield protocol
    protocol.stop()


def _start(protocol):
    thread = threading.Thread(target=protocol.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not _listens(protocol.port):
        assert time.monotonic() < deadline
        time.sleep(0.02)
    return thread


def _listens(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


async def _connect(protocol):
    auth = base64.b64encode(b"S0:key").decode()
    ws = await websocket_connect(f"ws://127.0.0.1:{protocol.port}/?authorization={auth}")
    await ws.read_message()  # the HELLO of the server
    return ws


def _silent_client(protocol, key="key"):
    """A connected client that never answers the close frame."""
    auth = base64.b64encode(f"S0:{key}".encode()).decode()
    silent = socket.create_connection(("127.0.0.1", protocol.port), 5)
    silent.sendall((f"GET /?authorization={auth} HTTP/1.1\r\nHost: x\r\n"
                    "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                    "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
                    "Sec-WebSocket-Version: 13\r\n\r\n").encode())
    assert b"101" in silent.recv(4096)
    return silent


def test_stop_closes_the_port_and_each_client(listener):
    thread = _start(listener)

    async def scenario():
        ws = await _connect(listener)
        listener.stop()
        listener.stop()
        while await ws.read_message() is not None:
            pass
        return ws.close_code, ws.close_reason

    assert asyncio.run(asyncio.wait_for(scenario(), 10)) == (1001, "server shutdown")
    thread.join(5)
    assert not thread.is_alive()
    assert not _listens(listener.port)
    assert listener.gone == ["key"]
    assert not listener._sockets


def test_a_client_that_does_not_answer_does_not_hold_the_stop(listener, monkeypatch):
    monkeypatch.setattr(hivemind_websocket_protocol, "CLOSE_TIMEOUT", 0.3)
    thread = _start(listener)
    with _silent_client(listener) as silent:
        listener.stop()
        thread.join(3)

        assert not thread.is_alive()
        assert listener.gone == ["key"]
        silent.settimeout(3)
        while silent.recv(4096):  # ends when the server closed the socket
            pass


def test_the_wait_for_a_silent_client_admits_nobody(listener, monkeypatch):
    monkeypatch.setattr(hivemind_websocket_protocol, "CLOSE_TIMEOUT", 1.5)
    thread = _start(listener)
    with _silent_client(listener):
        # a server that is slow to accept, as on a busy machine
        paused = threading.Event()
        listener._loop.add_callback(lambda: (paused.set(), time.sleep(0.5)))
        assert paused.wait(5)
        half_sent = socket.create_connection(("127.0.0.1", listener.port), 5)
        # an answer shows that the server holds this connection
        half_sent.sendall(f"GET {LOCAL_HEALTH_PATH} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
        assert half_sent.recv(4096).startswith(b"HTTP/1.1 ")
        half_sent.settimeout(1)
        half_sent.sendall(b"GET / HTTP/1.1\r\n")
        started = time.monotonic()
        listener.stop()

        try:
            while half_sent.recv(4096):  # times out when it stays open
                pass
        except ConnectionResetError:
            pass  # closed too, with the half-sent request unread
        assert not _listens(listener.port)
        assert thread.is_alive()
        thread.join(5)
        assert time.monotonic() - started >= 1.5
        half_sent.close()


def test_an_error_for_one_client_does_not_hide_the_others(listener, monkeypatch):
    monkeypatch.setattr(hivemind_websocket_protocol, "CLOSE_TIMEOUT", 0.3)
    listener.hm_protocol.db.add_client("S1", "key2", password="correct horse battery staple 92")
    gone = []

    def fail(client):
        gone.append(client.key)
        raise RuntimeError("no")

    listener.hm_protocol.handle_client_disconnected = fail
    thread = _start(listener)
    with _silent_client(listener), _silent_client(listener, "key2"):
        listener.stop()
        thread.join(5)

    assert not thread.is_alive()
    assert sorted(gone) == ["key", "key2"]


def test_run_returns_at_once_after_a_stop(listener):
    listener.stop()
    thread = threading.Thread(target=listener.run, daemon=True)
    thread.start()
    thread.join(5)

    assert not thread.is_alive()
    assert not _listens(listener.port)
