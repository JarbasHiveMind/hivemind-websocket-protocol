# Connect a client
<!-- agent-hint
covers: how a satellite connects and exchanges a message over the WebSocket
source: hivemind_websocket_protocol/__init__.py:HiveMindTornadoWebSocket.open
generated: no
verify: grep -q '"invalid api key"' hivemind_websocket_protocol/__init__.py && grep -q 'invalid api key' docs/connect.md && grep -q 'get_query_argument("authorization"' hivemind_websocket_protocol/__init__.py
see: security.md
-->

This page connects a satellite with [hivemind-bus-client](https://github.com/JarbasHiveMind/hivemind-websocket-client), which hivemind-core also installs.

## Add the client on the server

```bash
hivemind-core add-client --name my-satellite --access-key my-key \
    --password 'correct-horse-battery-staple-42' --allow recognizer_loop:utterance
```

A client starts with an empty list of allowed message types. `--allow` adds one type. Without it, the server denies each message of the client. The server also refuses a weak password.

## Save the identity on the satellite

```bash
hivemind-client --app my-satellite set-identity --key my-key \
    --password 'correct-horse-battery-staple-42' --host 192.0.2.10 --port 5678
hivemind-client --app my-satellite test-identity
```

```text
== Identity successfully connected to HiveMind!
```

The identity goes to `~/.config/hivemind/my-satellite/_identity.json`. For TLS, write the host as `wss://192.0.2.10`. A host without a scheme uses `ws://`.

## Send a message

```bash
hivemind-client --app my-satellite send-mycroft --msg recognizer_loop:utterance \
    --payload '{"utterances": ["from the CLI"]}'
```

```text
== connected to HiveMind
```

## Round trip in Python

```python
import threading

from ovos_bus_client import Message
from hivemind_bus_client.client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity

client = HiveMessageBusClient(identity=NodeIdentity(app_name="my-satellite"),
                              host="ws://192.0.2.10", port=5678)
done = threading.Event()


def on_speak(message):
    print("satellite got:", message.data["utterance"])
    done.set()


client.connect(handshake_max_retries=6)
client.on_mycroft("speak", on_speak)
client.emit_mycroft(Message("recognizer_loop:utterance", {"utterances": ["hello"]}))
done.wait(60)
client.close()
```

With an agent that answers each utterance with `you said <utterance>`, the output ends with:

```text
satellite got: you said hello
```

`handshake_max_retries` bounds the wait. Without it, `connect()` retries without a limit.

## The wire, for other clients

A client opens `ws://host:port/?authorization=<base64 of "name:key">`. The name is free text that identifies the program. The key is the access key. The server then sends HELLO and HANDSHAKE, and the two sides run the protocol v3 Noise handshake with the password. A client that cannot run that handshake cannot connect.

The server closes a refused connection at once:

```text
unknown key -> opcode 8 code 1008 invalid api key
not base64 -> opcode 8 code 1008 invalid authorization
```

When the server key changes after a reinstall, the client refuses it. `hivemind-client --app my-satellite forget-server` removes the saved key.

---
[← Configure](configure.md) · [Home](index.md) · [Security →](security.md)
