# AGENTS.md: hivemind-websocket-protocol

The WebSocket transport of hivemind-core: a `NetworkProtocol` plugin with the entry point name `hivemind-websocket-plugin` in the group `hivemind.network.protocol`. hivemind-core depends on this package and enables it by default.

## Map

| Path | Content |
| :--- | :--- |
| `hivemind_websocket_protocol/__init__.py` | the plugin and the Tornado handler |
| `hivemind_websocket_protocol/_client_ip.py` | the client address behind a proxy |
| `hivemind_websocket_protocol/health.py` | the loopback `/_healthz` probe |
| `tests/`, `tests/e2e/` | unit tests, and tests against a real hivemind-core (hivescope) |
| `docs/` | user and developer pages, start at `docs/index.md` |

## Setup and test

```bash
uv venv --python 3.11
uv pip install --prerelease=allow -e ".[test]"
uv run pytest tests/
```

The `test` extra sets a floor of `hivescope>=0.8.6a1`. Below it, each end-to-end test fails at handshake setup. Do not lower it.

## Rules that the code and tests enforce

- Do not break a deployed client. The frame format, the `authorization` query parameter and the message flow are the wire.
- A refused key closes with code 1008 and a reason. A bare close looks like a network fault, and the client retries without end.
- Admission, receive and disconnect run on one Tornado event loop. Do not block there. Keep log arguments lazy.
- The credential never goes to a log.
- This package is Apache-2.0.
- Do not add a bus message type here.
