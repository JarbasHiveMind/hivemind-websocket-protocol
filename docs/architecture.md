# Architecture

## Class hierarchy

```
hivemind_plugin_manager.protocols.NetworkProtocol  (abstract)
        │
        └─ hivemind_websocket_protocol.HiveMindWebsocketProtocol
                │
                └─ HiveMindTornadoWebSocket  (per-connection handler)
```

`HiveMindWebsocketProtocol.run()` is the blocking server entry point called by
`hivemind-core`. It builds a Tornado `Application`, optionally wraps it in TLS,
and starts the `IOLoop`.

`HiveMindWebsocketProtocol.stop()` ends `run()`. It closes the port, sends each client a
close frame with code `1001`, and gives the clients 2 seconds to answer. Then it closes the
connections that remain. A client that lost its server in this way connects again as usual.

`HiveMindTornadoWebSocket` extends `tornado.websocket.WebSocketHandler` and
manages one WebSocket connection per instance.

## Handler lifecycle

### `open()`

0. Turn Nagle's algorithm off for the connection (`_enable_nodelay()`, `TCP_NODELAY`). Tornado
   leaves it on for a websocket, so a small frame written right after another waits for the
   peer's ACK (40 ms on Linux with a delayed ACK, 200 ms or more on embedded stacks). The
   client side needs nothing: `websocket-client` sets `TCP_NODELAY` on every connection.
1. Resolve the real client IP via `_client_ip()` (see [IP resolution](#ip-resolution-flow)).
2. Read the `?authorization=` query parameter from the URL.
3. Decode it with `decode_auth()` — Base64, format `name:key`. Reject with
   close code `1008` if decoding fails or credentials are empty.
4. Look up the API key in `hm_protocol.db`. On a miss, call `db.sync()` once and look the
   key up again, so a key added while the server was running is picked up. The sync is
   debounced by `ClientDatabaseSync` (1 second, shared by every connection), so a burst
   of unknown keys is one sync, and a sync that failed is not retried inside the window.
   When a lookup or the sync fails: close with `1011` and reason
   `client database unavailable`, and the client tries again. When the key is still
   missing: report an invalid key and close with `1008`, which tells the client to stop.
5. Populate `HiveMindClientConnection` with permissions from the database record
   (`allowed_types`, `can_broadcast`, `can_escalate`, `can_propagate`, `is_admin`,
   `crypto_key`, `pswd_handshake` if a password is set).
6. Check crypto requirements: if `require_crypto` is enabled and no pre-shared key
   or handshake is available, reject.
7. Call `hm_protocol.handle_new_client(client)`.

### `on_message()`

Decodes the raw WebSocket frame via `client.decode()`, then dispatches to
`hm_protocol.handle_message(message, client)`. Binary audio frames
(`recognizer_loop:b64_audio` inside a `BUS` message) are logged separately.

### `on_close()`

Guards against connections that never completed `open()` (where `self.client`
was never set), then calls `hm_protocol.handle_client_disconnected(client)`.

### `ask_alive(timeout, answer)`

A satellite that loses its Wi-Fi leaves its old connection open on the server. When the satellite
connects again, `hivemind-core` can ask the old connection if the peer is still there. `open()`
sets the method on the client connection as `client.ask_alive`.

The method sends a WebSocket ping to the peer and returns at once. Any thread can call it. It then
calls `answer` exactly once, on the IOLoop, so `answer` must not block:

- `answer(True)` on the first pong or complete message from the peer. A message that is still on
  its way does not count.
  What arrives after the server asked to disconnect the peer does not count either.

- `answer(False)` when nothing arrives in `timeout` + 0.1 seconds, or when the connection is
  closed. A blocked IOLoop makes this answer later.

In the last 0.1 seconds, the IOLoop reads data that reached the socket while the loop was busy.
Each call is a separate question, also when two calls use the same `answer`.

The caller selects `timeout`, in seconds. This plugin has no setting for it. The method does not
close the connection: `hivemind-core` decides what to do with it.

## Authorization

Clients connect with a URL query parameter:

```
ws://host:port/?authorization=<base64(name:key)>
```

`decode_auth()` decodes the Base64 value and splits on the first `:`. Both
`name` and `key` must be non-empty; otherwise the connection is rejected with
close code `1008`.

The `name` component is the client's display name (user agent). The `key`
component is the API key that `hivemind-core` provisioned via `add-client`.

## IP resolution flow

When hivemind-core runs behind a reverse proxy, the connection's `remote_ip`
is the proxy address, not the satellite's real IP. The plugin resolves the
real IP as follows:

1. If `trusted_proxy_cidrs` is not configured, return `remote_ip` unchanged.
2. If `remote_ip` is not in any trusted CIDR, return `remote_ip` unchanged
   (not a proxy hop we trust).
3. Iterate `trusted_client_ip_headers` left-to-right. For each header present,
   split on commas and walk the addresses **right-to-left** (rightmost hop is
   the closest, most-trusted proxy in the chain).
4. Return the first address that is not in `trusted_networks`.
5. Fall back to `remote_ip` if all candidates are trusted or headers are absent.

IPv4 and IPv6 are both handled. Tokens that are not valid IP addresses
(e.g. `unknown`, port-suffixed values like `10.0.0.1:1234`) are silently
skipped per RFC 7239 intent.

`parse_networks()` uses `strict=False` so host bits in a CIDR are silently
masked (e.g. `192.168.1.5/24` is treated as `192.168.1.0/24`).

## TLS

When `ssl=true`, the plugin wraps the Tornado listener with
`ssl_options={"certfile": ..., "keyfile": ...}`. If neither file
exists, `create_self_signed_cert()` generates a 2048-bit RSA self-signed
certificate valid for 10 years. The certificate is written to
`<cert_dir>/<cert_name>.crt` and the key to `<cert_dir>/<cert_name>.key`.

hivemind-http-protocol has the same default paths. `write_pair_once()` holds the lock
file `<cert_name>.lock` while it writes, so two listeners that start together use one
pair. It writes the two files with the suffix `.new` and then renames them, the key
first. After a start that was killed between the two renames, the next start finishes
the pair. The lock file stays, and it is safe to delete it when no listener runs.

A file can be a link, for example to a certificate of certbot. When the target of a
link is missing or cannot be read, the listener stops with an error that names the
link, and the link stays.

For production, replace the auto-generated files with a properly signed
certificate. The plugin reads the files on startup and uses whatever is there;
it does not hot-reload on file change.

## Authoring a transport plugin

Implement `NetworkProtocol` from `hivemind_plugin_manager.protocols`:

```python
from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from hivemind_plugin_manager.protocols import NetworkProtocol, ClientCallbacks
from hivemind_core.protocol import HiveMindListenerProtocol

@dataclass
class MyProtocol(NetworkProtocol):
    config: Dict[str, Any] = field(default_factory=dict)
    hm_protocol: Optional[HiveMindListenerProtocol] = None
    callbacks: ClientCallbacks = field(default_factory=ClientCallbacks)

    def run(self):
        # blocking server loop
        ...
```

Register it under `hivemind.network.protocol` in `pyproject.toml`:

```toml
[project.entry-points."hivemind.network.protocol"]
"my-transport-plugin" = "my_package:MyProtocol"
```

`NetworkProtocolFactory.create("my-transport-plugin")` discovers and
instantiates it.

---
[Home](index.md) · [Configuration →](configuration.md)
