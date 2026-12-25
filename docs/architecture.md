# Architecture
<!-- agent-hint
covers: the classes, the life of one connection, the tests, and how to write a transport plugin
source: hivemind_websocket_protocol/__init__.py
generated: no
verify: for f in open on_message on_close decode_auth _client_ip; do grep -q "def $f" hivemind_websocket_protocol/__init__.py || exit 1; grep -q "$f" docs/architecture.md || exit 1; done
see: index.md
-->

This page is for a developer of this transport or of another one.

## Classes

`HiveMindWebsocketProtocol` is the `NetworkProtocol` plugin. Its `run()` method blocks. It builds a Tornado application with two routes, `/` and `/_healthz`, and starts the listener on its own event loop. When the listener cannot start, `run()` raises the error.

`HiveMindWebsocketProtocol.stop()` ends `run()`. It closes the port, sends each client a close frame with code `1001`, and gives the clients 2 seconds to answer. Then it closes the connections that remain.

`HiveMindTornadoWebSocket` handles one connection.

## One connection

1. `open()` turns off Nagle's algorithm (`TCP_NODELAY`), so a small frame does not wait for the acknowledgement of the frame before it.
2. `_client_ip()` finds the client address.
3. `decode_auth()` reads the `authorization` parameter.
4. The server looks up the key. When it is not there, the server calls `db.sync()` and looks again, so a client that you add while the server runs can connect. All connections share one sync for each second. When a lookup or the sync fails, the server closes with code `1011`. When the key is still missing, it closes with code `1008`.
5. The server copies the permissions of the client to the connection and calls `hm_protocol.handle_new_client()`.
6. `on_message()` decodes each frame and calls `hm_protocol.handle_message()`.
7. `on_close()` calls `hm_protocol.handle_client_disconnected()`.

All connections share one event loop. A slow call in one of these steps delays every satellite.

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
```

Register it in `pyproject.toml`:

```toml
[project.entry-points."hivemind.network.protocol"]
"my-transport-plugin" = "my_package:MyProtocol"
```

## Tests

```bash
uv venv --python 3.11
uv pip install --prerelease=allow -e ".[test]"
uv run pytest tests/
```

The tests in `tests/e2e/` run a real hivemind-core in the same process with [hivescope](https://github.com/JarbasHiveMind/hivescope).

---
[← Reference](reference.md) · [Home](index.md)
