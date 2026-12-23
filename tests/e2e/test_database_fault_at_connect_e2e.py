"""A client that connects while the database cannot be read comes back."""
import threading
from unittest.mock import patch

import pybase64
import pytest
import websocket
from hivemind_bus_client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from json_database import JsonStorage


@pytest.fixture
def fault(tornado_server):
    """The first two reads of an access key fail."""
    db = tornado_server.master.hm_protocol.db
    read = db.get_client_by_api_key
    healed = threading.Event()
    failures = []

    def fail_twice(key):
        if len(failures) < 2:
            failures.append(key)
            raise OSError("disk I/O error")
        healed.set()
        return read(key)

    with patch.object(db, "get_client_by_api_key", fail_twice):
        yield healed


def test_the_close_code_is_1011(tornado_server, fault):
    auth = pybase64.b64encode(
        f"raw:{tornado_server.api_key}".encode()).decode()
    sock = websocket.create_connection(
        f"ws://127.0.0.1:{tornado_server.port}/?authorization={auth}",
        timeout=5)

    opcode, data = sock.recv_data(control_frame=True)

    assert opcode == websocket.ABNF.OPCODE_CLOSE
    assert int.from_bytes(data[:2], "big") == 1011
    assert data[2:] == b"client database unavailable"


def test_a_real_client_connects_after_the_fault(tornado_server, fault, tmp_path):
    client = HiveMessageBusClient(
        key=tornado_server.api_key, password=tornado_server.password,
        host=tornado_server.host, port=tornado_server.port,
        useragent="kitchen", self_signed=False,
        identity=NodeIdentity(
            identity_file=JsonStorage(str(tmp_path / "kitchen.json"))))
    threading.Thread(target=client.connect, daemon=True).start()
    try:
        assert fault.wait(60)
        assert client.handshake_event.wait(30)
        assert client._auth_rejected is None
    finally:
        client.close()
