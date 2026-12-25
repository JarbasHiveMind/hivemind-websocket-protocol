# Configure the transport in hivemind-core
<!-- agent-hint
covers: how to enable and set up the WebSocket transport in server.json
source: hivemind_websocket_protocol/__init__.py
generated: no
verify: python3 -c "import re,json,sys;s=open('hivemind_websocket_protocol/__init__.py').read();[sys.exit(k) for b in re.findall(r'\x60{3}json\n(.*?)\x60{3}',open('docs/configure.md').read(),re.S) for k in json.loads(b)['network_protocol']['hivemind-websocket-plugin'] if chr(34)+k+chr(34) not in s]"
see: connect.md
-->

This page shows the `server.json` block of the transport, TLS, and a reverse proxy in front of the server.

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

```text
... hivemind_core.service:run - INFO - Network protocol: HiveMindWebsocketProtocol
... hivemind_websocket_protocol:start_listener - INFO - ws listener started
```

Each key of `network_protocol` is the entry point name of a transport. hivemind-core starts each one, so several transports run at the same time. Do not add a `module` key here. hivemind-core reads it as a transport named `module` and logs this error:

```text
ERROR - network transport 'module' is enabled in server.json (network_protocol) but is not installed: install the package that provides it, or remove 'module' from network_protocol. The other transports still start.
```

To change only the listen address, run `hivemind-core set-bind-host <address>`.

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

The server reads `<cert_dir>/<cert_name>.crt` and `<cert_dir>/<cert_name>.key` when it starts. When neither file exists, the server makes a self-signed RSA certificate of 2048 bits that is valid for 10 years. When only one of the two files exists, the listener does not start, and the server does not change the file.

```text
... start_listener - INFO - generating self-signed SSL certificate
... start_listener - INFO - wss listener started
```

To use a certificate from a certificate authority, copy the certificate chain and the key to those two paths before the start. To replace them, copy the replacement files and restart hivemind-core.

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

This nginx server block sends the WebSocket upgrade and the satellite address to hivemind-core:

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

The environment variables `HIVEMIND_TRUSTED_PROXY_CIDRS` and `HIVEMIND_TRUSTED_CLIENT_IP_HEADERS` set the same two values. A key in `server.json` has priority over its variable.

## Restrict access

The default address is `0.0.0.0`, which accepts connections on every interface. Limit the port with a firewall, for example `ufw allow from 192.168.0.0/16 to any port 5678`.

---
[Home](index.md) · [Connect a client →](connect.md)
