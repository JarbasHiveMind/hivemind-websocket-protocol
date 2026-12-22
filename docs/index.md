# hivemind-websocket-protocol documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

Connect HiveMind satellites to hivemind-core over one WebSocket, plain or with TLS.

```mermaid
flowchart LR
    S[Satellite] -- "ws:// or wss://, port 5678" --> C[hivemind-core]
    C --> A[Agent bus]
```

## Quickstart

```bash
uv pip install --prerelease=allow hivemind-core
hivemind-core listen
```

```text
... hivemind_websocket_protocol:start_listener - INFO - ws listener started
```

Then [connect a client](connect.md).

## Pages

| Page | What you get there |
| :--- | :--- |
| [Configure](configure.md) | the `server.json` block, TLS and a reverse proxy |
| [Connect a client](connect.md) | a satellite identity, a message round trip |
| [Security](security.md) | what protects the link, what the transport cannot do |
| [Reference](reference.md) | each configuration key, close code and endpoint |
| [Architecture](architecture.md) | the connection lifecycle and how to write a transport plugin |
