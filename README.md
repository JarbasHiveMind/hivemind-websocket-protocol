# hivemind-websocket-protocol
<!-- agent-hint
covers: what the package is, how to install it and how to make a first connection
source: hivemind_websocket_protocol/__init__.py, pyproject.toml
generated: no
verify: grep -q '"hivemind-websocket-plugin"' pyproject.toml && sed '1,/-->/d' README.md | grep -q 'hivemind-websocket-plugin'
see: docs/index.md
-->

The WebSocket transport of [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core). A satellite holds one `ws://` or `wss://` connection to the server, and all HiveMind messages go over it. hivemind-core installs this package as a dependency. It enables it by default under the name `hivemind-websocket-plugin`.

## Install

```bash
uv pip install --prerelease=allow hivemind-core
```

hivemind-core 5 needs Python 3.11 or later.

## Quickstart

On the server, add a client and start hivemind-core. The default agent plugin needs an OpenVoiceOS message bus on `127.0.0.1:8181`.

```bash
hivemind-core add-client --name my-satellite --access-key my-key \
    --password 'correct-horse-battery-staple-42' --allow recognizer_loop:utterance
hivemind-core listen
```

On the satellite:

```bash
hivemind-client --app my-satellite set-identity --key my-key \
    --password 'correct-horse-battery-staple-42' --host 192.0.2.10 --port 5678
hivemind-client --app my-satellite test-identity
```

```text
== Identity successfully connected to HiveMind!
```

`192.0.2.10` is an example address. Use the address of your server.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Configure](docs/configure.md) | the `server.json` block, TLS and a reverse proxy |
| [Connect a client](docs/connect.md) | a satellite identity, a message round trip |
| [Security](docs/security.md) | what protects the link, what the transport cannot do |
| [Reference](docs/reference.md) | each configuration key, close code and endpoint |
| [Architecture](docs/architecture.md) | the connection lifecycle and how to write a transport plugin |

## License

Apache-2.0. See [LICENSE.md](LICENSE.md).
