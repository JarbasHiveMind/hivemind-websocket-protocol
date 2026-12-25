# Architecture
<!-- agent-hint
covers: the classes, the life of one connection, the tests, and how to write a transport plugin
source: hivemind_websocket_protocol/__init__.py, hivemind_websocket_protocol/health.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: index.md
-->

This page is for a developer of this transport or of another one.

## Classes

`HiveMindWebsocketProtocol` is the `NetworkProtocol` plugin with the entry point name `hivemind-websocket-plugin`. Its `run()` method blocks. It makes an event loop and a Tornado application with two routes, `/` and `/_healthz`. When the listener cannot start, `run()` raises the error.

`stop()` ends `run()`. You can call it from any thread, before `run()`, and more than once. It closes the port and sends each client a close frame with code `1001`. It gives the clients 2 seconds to answer, then closes the connections that remain.

hivemind-core calls `stop()` when it shuts down. hivemind-bus-client connects again after the code `1001`.

`HiveMindTornadoWebSocket` handles one connection. `ClientDatabaseSync` joins the database syncs of all connections.

## One connection

1. `open()` sets `TCP_NODELAY`, so a small frame does not wait for the acknowledgement of the frame before it.
2. `_client_ip()` finds the client address.
3. `decode_auth()` reads the `authorization` parameter. A bad value closes with `1008`.
4. The server looks up the key. When the key is not there, the server calls `db.sync()` and looks again, so a client that you add while the server runs can connect. All connections share one sync for each second.
5. When a lookup or the sync fails, the server closes with `1011`. When the key is still missing, the server calls `hm_protocol.handle_invalid_key_connected()` and closes with `1008`.
6. The server copies the permissions of the client to the connection, checks the saved password, and calls `hm_protocol.handle_new_client()`.
7. `on_message()` decodes each frame and calls `hm_protocol.handle_message()`. When the decode of hivemind-core raises, for example for a frame that is not a valid Noise message, the transport closes the connection with `1008`. When the decode returns `None`, `handle_message()` is not called, and the connection stays open. `None` means a part of a longer message, or a malformed message inside an established session. A malformed HELLO or HANDSHAKE is different: the decode raises for it. After the server asks for a close, it ignores later frames. When `handle_message()` raises, the transport logs the error and keeps the connection open.
8. `on_pong()` calls `hm_protocol.update_last_seen()`.
9. `on_close()` calls `hm_protocol.handle_client_disconnected()`. It does not make this call for a connection that step 3 refused, because that connection has no client object.

All connections share one event loop. A slow call in one of these steps delays each satellite.

## Write a transport plugin

Make a subclass of `NetworkProtocol` from `hivemind_plugin_manager.protocols`:

```python
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from hivemind_plugin_manager.protocols import ClientCallbacks, NetworkProtocol
from hivemind_core.protocol import HiveMindListenerProtocol


@dataclass
class MyProtocol(NetworkProtocol):
    config: Dict[str, Any] = field(default_factory=dict)
    hm_protocol: Optional[HiveMindListenerProtocol] = None
    callbacks: ClientCallbacks = field(default_factory=ClientCallbacks)

    def run(self):
        ...  # block and serve

    def stop(self):
        ...  # make run() return; hivemind-core calls this at shutdown
```

Register it in `pyproject.toml`:

```toml
[project.entry-points."hivemind.network.protocol"]
"my-transport-plugin" = "my_package:MyProtocol"
```

## Tests

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/pytest tests
```

The tests in `tests/e2e/` run a real hivemind-core in the same process with [hivescope](https://github.com/JarbasHiveMind/hivescope).

---
[← Reference](reference.md) · [Home](index.md)
