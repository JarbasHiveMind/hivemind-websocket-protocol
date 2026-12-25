# hivemind-websocket-protocol
<!-- agent-hint
covers: what the package is, how to install it and how to make a first connection
source: hivemind_websocket_protocol/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

The WebSocket transport of [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core). A satellite holds one `ws://` or `wss://` connection to the server. Its HiveMind messages go over that connection. hivemind-core depends on this package and enables it by default under the name `hivemind-websocket-plugin`.

## Install

On the server, install hivemind-core. It installs this package too.

```bash
uv pip install --prerelease=allow hivemind-core
```

The flag is necessary. The stable hivemind-core 4 takes a version of this package below 1.0.0, and these pages describe the 1.x releases.

On each satellite, install the client:

```bash
uv pip install --prerelease=allow hivemind-bus-client
```

The server accepts only protocol v3, and only the prereleases of hivemind-bus-client speak it.

## Quickstart

On the server, add a client and start hivemind-core. Use your own password in place of the example.

```bash
hivemind-core add-client --name my-satellite --access-key my-key \
    --password 'correct-horse-battery-staple-42' --allow recognizer_loop:utterance
hivemind-core listen
```

The default agent plugin connects to an OpenVoiceOS message bus on `127.0.0.1:8181`. The server log holds `ws listener started` when the transport accepts connections.

On the satellite, save the identity and test it. `192.0.2.10` is an example address.

```bash
hivemind-client --app my-satellite set-identity --key my-key \
    --password 'correct-horse-battery-staple-42' --host 192.0.2.10 --port 5678
hivemind-client --app my-satellite test-identity
```

The last command prints:

```text
== Identity successfully connected to HiveMind!
```

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Configure](docs/configure.md) | the `server.json` block, TLS and a reverse proxy |
| [Connect a client](docs/connect.md) | a satellite identity and a message from Python |
| [Security](docs/security.md) | what protects the link, what the transport cannot do |
| [Reference](docs/reference.md) | each configuration key, close code and endpoint |
| [Architecture](docs/architecture.md) | the life of one connection and how to write a transport plugin |
| [Network transports](https://jarbashivemind.github.io/HiveMind-community-docs/server/transports/) (HiveMind community docs) | all HiveMind transports and how to enable each one |

## License

Apache-2.0. See [LICENSE.md](LICENSE.md).
