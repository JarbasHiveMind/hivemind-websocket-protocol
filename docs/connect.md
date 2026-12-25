# Connect a client
<!-- agent-hint
covers: how a satellite connects and exchanges a message over the WebSocket
source: hivemind_websocket_protocol/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: security.md
-->

This page connects a satellite with [hivemind-bus-client](https://github.com/JarbasHiveMind/hivemind-websocket-client). The [README](../README.md#install) has the install command.

## Add the client on the server

```bash
hivemind-core add-client --name my-satellite --access-key my-key \
    --password 'correct-horse-battery-staple-42' --allow recognizer_loop:utterance
```

A client that you add has an empty list of allowed message types. `--allow` adds one type. Without it, the server denies each message of the client. `add-client` also refuses a weak password.

## Save the identity on the satellite

```bash
hivemind-client --app my-satellite set-identity --key my-key \
    --password 'correct-horse-battery-staple-42' --host 192.0.2.10 --port 5678
hivemind-client --app my-satellite test-identity
```

```text
== Identity successfully connected to HiveMind!
```

The identity goes to `~/.config/hivemind/my-satellite/_identity.json`. A host without a scheme uses `ws://`. For TLS, write the host as `wss://192.0.2.10`.

## Send a message

```bash
hivemind-client --app my-satellite send-mycroft --msg recognizer_loop:utterance \
    --payload '{"utterances": ["from the CLI"]}'
```

The command prints:

```text
== connected to HiveMind
```

## Send and receive in Python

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

The script prints the text of a `speak` message that comes back. The agent behind hivemind-core decides the text. `handshake_max_retries` limits the wait. Without it, `connect()` can wait without a limit.

## The wire, for other clients

A client opens `ws://host:port/?authorization=<value>`. The value is the standard base64 form of `name:key`. Percent-encode the value for the URL: write each `+` as `%2B`. The name is free text that identifies the program, without a colon. The key is the access key.

The server then sends HELLO and HANDSHAKE, and the two sides run the protocol v3 Noise handshake with the password. A client that cannot run that handshake cannot connect.

The server closes a refused connection with a code and a reason:

| Code | Reason | Cause |
| :--- | :--- | :--- |
| 1008 | `invalid authorization` | The value is missing or is not base64 of `name:key`. |
| 1008 | `invalid api key` | The server has no client with this key. |

The [reference](reference.md#close-codes) lists each close code of the transport. The Python client stops after a `1008` that refuses its identity.

The client keeps the server key from the first contact. When the server key changes, for example after a reinstall, the client refuses the server. `hivemind-client --app my-satellite forget-server` removes the saved key.

---
[← Configure](configure.md) · [Home](index.md) · [Security →](security.md)
