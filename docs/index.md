# hivemind-websocket-protocol documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/, hivemind_websocket_protocol/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

Connect HiveMind satellites to hivemind-core over one WebSocket, plain or with TLS.

```mermaid
flowchart LR
    S[Satellite] -- "ws:// or wss://, port 5678" --> C[hivemind-core]
    C --> A[Agent plugin]
```

## Quickstart

```bash
uv pip install --prerelease=allow hivemind-core
hivemind-core listen
```

The server log holds `ws listener started`. The [README](../README.md) tells why the install needs the flag. Then [connect a client](connect.md).

## Pages

| Page | What you get there |
| :--- | :--- |
| [Configure](configure.md) | the `server.json` block, TLS and a reverse proxy |
| [Connect a client](connect.md) | a satellite identity and a message from Python |
| [Security](security.md) | what protects the link, what the transport cannot do |
| [Reference](reference.md) | each configuration key, close code and endpoint |
| [Architecture](architecture.md) | the life of one connection and how to write a transport plugin |
