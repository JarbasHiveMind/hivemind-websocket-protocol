# Security
<!-- agent-hint
covers: what protects a WebSocket link and what this transport does not do
source: hivemind_websocket_protocol/__init__.py, hivemind_websocket_protocol/health.py
generated: no
verify: python3 docs/check_examples.py
see: reference.md
-->

This page states what protects the link and where the protection stops.

## Layers

- **Noise session.** HiveMind protocol v3 encrypts the messages between the satellite and the server. The password gives the pre-shared key. The satellite pins the server key on first contact.
- **TLS (`wss://`).** Optional. It hides the URL, which holds the access key. It also hides the handshake frames. hivemind-bus-client does not check the server certificate by default, so TLS alone does not prove the identity of the server.
- **Access rules.** The transport copies the permissions of the client from the server database to the connection. hivemind-core checks each message against the permissions.

## Credentials

The access key is an identifier, like a user name. The password is the secret. The URL holds the access key, not the password.

For a request to the WebSocket path `/`, the request log and the uncaught error log of the transport hold the path without the query string. A reverse proxy can write the full URL to its access log.

## Weak passwords

The transport checks the saved password of a client when the client connects. When the password is below the strength floor, it closes with code `1008` and the reason `password below strength policy`.

hivemind-core sets the floor with `min_password_bits` in `server.json`, and the default is 40. To turn off this check, set `runtime_password_strength_check` to `false`, or set `HIVEMIND_DISABLE_PASSWORD_STRENGTH_CHECK=1`.

## What this transport cannot do

- It needs a server port that the satellite can reach.
- It does not store messages for a satellite that is offline.
- It does not limit the rate of connections. hivemind-core limits failed handshakes. For a connection limit, use a firewall or a proxy.
- It does not check the origin of a browser. It accepts a connection from any web page.
- It does not accept a WebSocket message above 10 MiB, the default of Tornado. No configuration key changes this limit.

---
[← Connect a client](connect.md) · [Home](index.md) · [Reference →](reference.md)
