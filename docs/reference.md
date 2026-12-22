# Reference
<!-- agent-hint
covers: each configuration key, environment variable, close code and endpoint
source: hivemind_websocket_protocol/__init__.py, hivemind_websocket_protocol/health.py
generated: no
verify: python3 -c "import re,glob,sys;s=''.join(open(f).read() for f in glob.glob('hivemind_websocket_protocol/*.py'));[sys.exit(k) for k in re.findall(r'^\| \x60([A-Za-z_]+)\x60',open('docs/reference.md').read(),re.M) if chr(34)+k+chr(34) not in s]"
see: architecture.md
-->

This page lists the settings and the behaviour that a client can see.

## Configuration keys

Keys go in the `hivemind-websocket-plugin` block of `server.json`.

| Key | Environment variable | Default | Effect |
| :--- | :--- | :--- | :--- |
| `host` | none | see below | Listen address. |
| `port` | none | see below | Listen port. |
| `ssl` | none | `false` | Serve `wss://`. |
| `cert_dir` | none | `$XDG_DATA_HOME/hivemind` | Directory of the certificate and the key. |
| `cert_name` | none | `hivemind` | Base file name of `<name>.crt` and `<name>.key`. |
| `trusted_proxy_cidrs` | `HIVEMIND_TRUSTED_PROXY_CIDRS` | none | Proxy addresses that may name the client address. A string with commas or a list. |
| `trusted_client_ip_headers` | `HIVEMIND_TRUSTED_CLIENT_IP_HEADERS` | `x-forwarded-for,x-real-ip` | Headers to read, in order. |
| `websocket_ping_interval` | `HIVEMIND_WEBSOCKET_PING_INTERVAL` | `30.0` | Seconds between WebSocket pings. `0` stops them. |
| `websocket_ping_timeout` | `HIVEMIND_WEBSOCKET_PING_TIMEOUT` | `20.0` | Seconds to wait for a pong before the server closes. |

hivemind-core writes `0.0.0.0` and `5678` to `server.json` on the first run. When the block has no `host`, the transport uses the `default_master` of the server identity, then `0.0.0.0`. When it has no `port`, it uses `default_port`, then `5678`.

A ping value that is negative or not a number gives a warning, and the default applies.

## Client address behind a proxy

The server reads headers only when the direct peer is in `trusted_proxy_cidrs`. It reads the headers in order. In a list of addresses, it reads from right to left and takes the first one that is not a trusted proxy. It ignores an entry that is not an IP address. It ignores a CIDR that is not valid and logs a warning.

## Close codes

| Code | Reason | Cause |
| :--- | :--- | :--- |
| 1008 | `invalid authorization` | The `authorization` parameter is missing or is not base64 of `name:key`. |
| 1008 | `invalid api key` | The database has no client with this key. |
| 1008 | `password below strength policy` | The saved password of the client is too weak. |
| 1008 | `invalid message` | A frame did not decode. |
| 1011 | `client database unavailable` | The server could not read the client database. |

hivemind-core closes connections for its own reasons too. The server cuts a long close reason to 123 bytes.

## Health probe

`GET /_healthz` returns `204` to a caller on a loopback address, and `404` to any other caller. It shows that the listener loop answers. It opens no HiveMind session.

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5678/_healthz
```

```text
204
```

---
[← Security](security.md) · [Home](index.md) · [Architecture →](architecture.md)
