"""The client gets the reason of the first close, not of a later one."""
import contextlib

import pybase64
import websocket as ws_client
from hivemind_bus_client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from json_database import JsonStorage

from hivemind_websocket_protocol import HiveMindTornadoWebSocket

from .test_tornado_transport import _client, _wait, _wait_clients


def test_a_changed_node_key_is_refused_with_that_reason(tornado_server, tmp_path):
    _client(tornado_server, useragent="pinned-node").close()
    _wait_clients(tornado_server, 0)
    # the Noise key lies beside the identity file: another folder, another node
    identity = NodeIdentity(identity_file=JsonStorage(str(tmp_path / "other.json")))
    other = HiveMessageBusClient(
        key=tornado_server.api_key, password=tornado_server.password,
        host=tornado_server.host, port=tornado_server.port,
        useragent="other-node", identity=identity,
        self_signed=False, compress=False, binarize=False)

    reasons = []
    other.emitter.on("auth_rejected", reasons.append)
    # the refusal can arrive during connect() or directly after it
    with contextlib.suppress(ConnectionRefusedError):
        other.connect()
    assert _wait(lambda: reasons), "the client saw no refusal"
    other.close()

    assert "contradicts the pinned key" in reasons[0]


def test_a_frame_after_the_disconnect_does_not_change_the_reason(
        tornado_server, monkeypatch):
    handlers = []
    original_open = HiveMindTornadoWebSocket.open

    def capture_open(self, *args, **kwargs):
        result = original_open(self, *args, **kwargs)
        handlers.append(self)
        return result

    monkeypatch.setattr(HiveMindTornadoWebSocket, "open", capture_open)
    auth = pybase64.b64encode(f"e2e:{tornado_server.api_key}".encode()).decode()
    sock = ws_client.create_connection(
        f"{tornado_server.url}/?authorization={auth}", timeout=5)
    try:
        sock.recv()  # the server's HELLO
        assert _wait(lambda: handlers and getattr(handlers[0], "client", None))
        handler = handlers[0]

        def refuse_then_receive():
            handler.client.disconnect(1008, "the real reason")
            handler.on_message("a frame that was on its way")

        handler.loop.add_callback(refuse_then_receive)

        frame = sock.recv_frame()
        while frame.opcode != ws_client.ABNF.OPCODE_CLOSE:
            frame = sock.recv_frame()
    finally:
        sock.close()

    assert int.from_bytes(frame.data[:2], "big") == 1008
    assert frame.data[2:] == b"the real reason"
