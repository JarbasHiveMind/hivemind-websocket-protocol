# AGENTS.md: hivemind-websocket-protocol

The WebSocket transport of hivemind-core: a `NetworkProtocol` plugin with the entry point name `hivemind-websocket-plugin` in the group `hivemind.network.protocol`. hivemind-core depends on this package and enables it by default.

## Map

| Path | Content |
| :--- | :--- |
| `hivemind_websocket_protocol/__init__.py` | the plugin and the Tornado handler |
| `hivemind_websocket_protocol/_client_ip.py` | the client address behind a proxy |
| `hivemind_websocket_protocol/_self_signed.py` | the self-signed certificate and its lock |
| `hivemind_websocket_protocol/health.py` | the loopback `/_healthz` probe |
| `tests/`, `tests/e2e/` | unit tests, and tests against a real hivemind-core (hivescope) |
| `docs/` | user and developer pages, start at `docs/index.md` |
| `docs/check_examples.py` | compares the tables in the pages with the source |

## Test and lint

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/pytest tests -v          # .github/workflows/build-tests.yml
uvx ruff check .                   # .github/workflows/lint.yml
python3 docs/check_examples.py     # run it after a change to a key, default or close code
```

The `test` extra sets a floor of `hivescope>=0.8.6a1`. Do not lower it.

## Rules that the tests enforce

- A refused key closes with code `1008` and a reason. A client reads that code as a refused identity and stops.
- A database fault closes with code `1011`, so the client tries again.
- The transport does not log the `authorization` value of a request to `/`, or a password.
- Do not render a message payload for a log when the debug level is off.
- The server does not replace a certificate or a key of the operator. Only the owner can read a key file that the server writes.
- A close reason fits in one close frame (123 bytes).
- `stop()` closes the port and each connection, and `run()` returns.

## Rules for changes

- Do not break a deployed client. The frame format, the `authorization` query parameter and the message flow are the wire.
- Admission, receive and disconnect run on one Tornado event loop. Do not block there. Keep log arguments lazy.
- Do not add a bus message type here.
- This package is Apache-2.0.
- Do not edit `version.py`. The release workflows write it.
