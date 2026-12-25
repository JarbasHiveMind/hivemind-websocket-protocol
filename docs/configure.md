# Configure the transport in hivemind-core
<!-- agent-hint
covers: how to set up the WebSocket transport in server.json, with TLS and behind a proxy
source: hivemind_websocket_protocol/__init__.py, hivemind_websocket_protocol/_self_signed.py, hivemind_websocket_protocol/_client_ip.py
generated: no
verify: python3 docs/check_examples.py
see: reference.md
-->

This page shows the `server.json` block of the transport, TLS, a reverse proxy and the firewall.

## Example

The file is `~/.config/hivemind-core/server.json`.

```json
{
  "network_protocol": {
    "hivemind-websocket-plugin": {
      "host": "0.0.0.0",
      "port": 5678
    }
  }
}
```

The server reads the file when it starts. The log then holds `Network protocol: HiveMindWebsocketProtocol` and `ws listener started`.

Each key of `network_protocol` is the entry point name of a transport. hivemind-core starts each one, so several transports run at the same time. Do not add a `module` key here. hivemind-core reads it as a transport with the name `module`, and logs that this transport is not installed. The other transports still start.

To change only the listen address, run `hivemind-core set-bind-host <address>`. The command changes the WebSocket and HTTP transports in the file. Restart hivemind-core after it.

## TLS

```json
{
  "network_protocol": {
    "hivemind-websocket-plugin": {
      "host": "0.0.0.0",
      "port": 5678,
      "ssl": true,
      "cert_dir": "/etc/hivemind/ssl",
      "cert_name": "hivemind"
    }
  }
}
```

The server uses `<cert_dir>/<cert_name>.crt` and `<cert_dir>/<cert_name>.key`.

- When neither file exists, the server makes a self-signed certificate. It is an RSA certificate of 2048 bits, valid for 10 years, with the host name of the machine as common name. The log holds `generating self-signed SSL certificate`, then `wss listener started`. Only the owner can read the key file.
- When only one of the two files exists, the listener does not start. The error names both paths, and the server does not change the file. The one exception is an interrupted write of a self-signed pair.
- A file can be a link, for example to a file of certbot. The server treats a link as your file. When it cannot read a file or the target of a link, the listener does not start, and the error names the file.

To use a certificate from a certificate authority, copy the certificate chain and the key to those two paths. Then restart hivemind-core.

[hivemind-http-protocol](https://github.com/JarbasHiveMind/hivemind-http-protocol) has the same default paths, and its release 0.0.25a1 and later releases use the same lock.

While the server writes a self-signed pair, it holds the lock file `<cert_name>.lock`. Thus two listeners that start together use one pair. The server writes the two files with the suffix `.new`, then renames them, the key first. When a start stops between the two renames, the next start finishes the pair. The lock file stays. You can delete it when no listener runs.

## Behind a reverse proxy

Behind a proxy, each connection comes from the address of the proxy. Name the proxy as trusted, and the server reads the satellite address from a header.

```json
{
  "network_protocol": {
    "hivemind-websocket-plugin": {
      "host": "127.0.0.1",
      "port": 5678,
      "trusted_proxy_cidrs": ["127.0.0.1/32"],
      "trusted_client_ip_headers": ["x-forwarded-for"]
    }
  }
}
```

This nginx configuration sends the WebSocket upgrade and the satellite address to hivemind-core:

```nginx
map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}

server {
    listen 443 ssl;
    server_name hivemind.example.com;

    ssl_certificate     /etc/letsencrypt/live/hivemind.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/hivemind.example.com/privkey.pem;

    location = /_healthz { return 404; }

    location / {
        proxy_pass http://127.0.0.1:5678;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }
}
```

A proxy on the same host calls from a loopback address, so the [health probe](reference.md#health-probe) answers each request that the proxy sends. The `location = /_healthz` line stops that path at the proxy.

A satellite then connects with the host `wss://hivemind.example.com` and the port `443`.

The environment variables `HIVEMIND_TRUSTED_PROXY_CIDRS` and `HIVEMIND_TRUSTED_CLIENT_IP_HEADERS` set the same two values. A key in `server.json` has priority over its variable.

## Restrict access

The default address is `0.0.0.0`, which accepts connections on each IPv4 interface. Use a firewall to limit who can reach the port. With a firewall that denies incoming connections by default, this rule opens the port to one network:

```bash
ufw allow from 192.168.0.0/16 to any port 5678
```

---
[Home](index.md) · [Connect a client →](connect.md)
