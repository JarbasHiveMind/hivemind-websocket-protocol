# Security
<!-- agent-hint
covers: what protects a WebSocket link and what this transport does not do
source: hivemind_websocket_protocol/__init__.py, hivemind_websocket_protocol/_client_ip.py
generated: no
verify: grep -q 'def check_origin' hivemind_websocket_protocol/__init__.py && grep -q 'UNAUTHENTICATED_REJECTION_BUDGET = 10' hivemind_websocket_protocol/__init__.py && grep -q '10 refusals' docs/security.md
see: reference.md
-->

This page states what protects the link and where the protection stops.

## Layers

- **Noise session.** HiveMind protocol v3 encrypts the messages between the satellite and the server. The password gives the pre-shared key. The satellite pins the server key on first contact.
- **TLS (`wss://`).** Optional. It hides the URL, which holds the access key, and the handshake frames. hivemind-bus-client accepts a self-signed certificate by default, so TLS alone does not prove the identity of the server.
- **Access rules.** The server reads the permissions of the client from its database at connection time. hivemind-core checks each message against them.

## Credentials in logs

The access key is in the URL. The transport removes the query string from its own request log and error log. A reverse proxy writes the full URL to its access log by default. The access key identifies a client, like a user name. The password is never in the URL.

## Refused connections

The server records refused connections for the operator. hivemind-core keeps a short list of rejections, so the transport limits what an unauthenticated caller can add to it: 10 refusals in 60 seconds, and one for each address. The limit does not stop the close of the connection or the log line.

## What this transport cannot do

- It cannot reach a server that has no open inbound port. Use a broker transport such as [MQTT](https://github.com/JarbasHiveMind/hivemind-mqtt-protocol) for that.
- It does not store messages for a satellite that is offline.
- It does not limit the rate of connection attempts. Use a firewall or a proxy for that.
- It accepts a connection from any browser origin.
- It does not reload a certificate without a restart.
- One WebSocket message has a limit of 10 MiB, the default of Tornado. No configuration key changes it.

---
[← Connect a client](connect.md) · [Home](index.md) · [Reference →](reference.md)
