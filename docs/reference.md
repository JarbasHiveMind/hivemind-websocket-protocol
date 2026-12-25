# Reference
<!-- agent-hint
covers: each configuration key, environment variable, close code and endpoint
source: hivemind_websocket_protocol/__init__.py, hivemind_websocket_protocol/_client_ip.py, hivemind_websocket_protocol/health.py
generated: no
verify: python3 docs/check_examples.py
see: architecture.md
-->

This page lists the settings of the transport and the behaviour that a client can see.

## Configuration keys

Keys go in the `hivemind-websocket-plugin` block of `server.json`.

| Key | Environment variable | Default | Effect |
| :--- | :--- | :--- | :--- |
| `host` | none | `0.0.0.0` | Listen address. |
| `port` | none | `5678` | Listen port. |
| `ssl` | none | `false` | Serve `wss://`. |
| `cert_dir` | none | `$XDG_DATA_HOME/hivemind` | Directory of the certificate and the key. |
| `cert_name` | none | `hivemind` | Base file name of `<name>.crt` and `<name>.key`. |
| `trusted_proxy_cidrs` | `HIVEMIND_TRUSTED_PROXY_CIDRS` | none | Proxy networks that can name the client address. |
| `trusted_client_ip_headers` | `HIVEMIND_TRUSTED_CLIENT_IP_HEADERS` | `x-forwarded-for,x-real-ip` | Headers to read, in order. |
| `websocket_ping_interval` | `HIVEMIND_WEBSOCKET_PING_INTERVAL` | `30.0` | Seconds between WebSocket pings. `0` stops them. |
| `websocket_ping_timeout` | `HIVEMIND_WEBSOCKET_PING_TIMEOUT` | `20.0` | Seconds to wait for a pong before the server closes. `0` sets no limit. |

- hivemind-core writes `0.0.0.0` and `5678` to `server.json` when the file does not exist. When the block has no `host`, the transport uses the `default_master` of the server identity, then the default in the table. When it has no `port`, it uses `default_port` of the identity, then the default.
- `$XDG_DATA_HOME` is `~/.local/share` when the variable is not set.
- A key in `server.json` has priority over its environment variable.
- The two trusted keys take a list, or one string with commas.
- A ping value that is negative or not a finite number gives a warning, and the default applies. Tornado cuts a timeout that is longer than the interval to the interval.

## Client address behind a proxy

The server reads headers only when the direct peer is in `trusted_proxy_cidrs`. It reads the headers in order. In a list of addresses, it reads from right to left and takes the first one that is not a trusted proxy. It ignores an entry that is not an IP address. When no header gives such an address, the address of the direct peer stays.

The server ignores a network that is not valid and logs a warning. The log uses the client address, and hivemind-core uses it to limit failed handshakes.

## Close codes

The transport closes a connection with these codes:

| Code | Reason | Cause |
| :--- | :--- | :--- |
| 1001 | `server shutdown` | The server stops. |
| 1008 | `invalid authorization` | The `authorization` parameter is missing or is not base64 of `name:key`. |
| 1008 | `invalid api key` | The database has no client with this key. |
| 1008 | `password below strength policy` | The saved password of the client is too weak. |
| 1008 | `invalid message` | hivemind-core refused a frame. |
| 1011 | `client database unavailable` | The server could not read the client database. |

hivemind-core refuses a frame that is not a valid Noise message, and a cleartext message other than HELLO or HANDSHAKE. It also refuses a malformed frame before the Noise session exists, and a malformed HELLO or HANDSHAKE at any time. It drops each other malformed message in an established session, and the connection stays open.

Tornado, the web library below the transport, sends a close code for two more causes. When a pong does not arrive in time, it sends the code `1000` and the reason `ping timed out`. When a message is above 10 MiB, it sends the code `1009` and the reason `message too big`, then drops the connection.

hivemind-core closes connections for its own reasons too. For example, `1013` means that the handshake was not complete in time. The server cuts a long close reason to 123 bytes.

When the server stops, it gives the clients 2 seconds to answer the close frame.

## Health probe

`GET /_healthz` returns `204` to a caller on a loopback address, and `404` to each other caller. It does not read the proxy headers. A `204` shows that the listener loop answers. The probe opens no HiveMind session, and the log does not record a successful probe.

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5678/_healthz
```

```text
204
```

With `ssl` set to `true`, use `https://` and the `-k` option of curl for a self-signed certificate.

---
[← Security](security.md) · [Home](index.md) · [Architecture →](architecture.md)
