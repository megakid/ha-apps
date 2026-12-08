#!/bin/bash
set -euo pipefail

OPTIONS_FILE="/data/options.json"

opt() {
    local key="$1"
    local default="$2"
    if [ -f "$OPTIONS_FILE" ]; then
        jq -r --arg k "$key" --arg d "$default" 'if (.[$k] == null) then $d else (.[$k] | tostring) end' "$OPTIONS_FILE"
    else
        printf '%s' "$default"
    fi
}

# Prepare persistent directories under Home Assistant's backed-up /data volume
mkdir -p /data/app-data /data/ssh-keys /data/logs /data/agent-tls
chown -R app:app /data/app-data /data/ssh-keys /data/logs

# Persistent self-signed TLS cert for the On-Site/On-Gateway Agent HTTPS/gRPC endpoint (:8443)
if [ ! -f /data/agent-tls/cert.pem ] || [ ! -f /data/agent-tls/key.pem ]; then
    openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 3650 \
        -subj "/CN=network-optimizer" \
        -keyout /data/agent-tls/key.pem \
        -out /data/agent-tls/cert.pem 2>/dev/null
    chmod 600 /data/agent-tls/key.pem
    echo "Generated persistent self-signed TLS certificate for agent endpoint (:8443)"
fi

# Translate Home Assistant add-on options into Network Optimizer environment variables
export Iperf3Server__Enabled="$(opt iperf3_enabled true)"
export OPENSPEEDTEST_PORT="$(opt openspeedtest_port 3005)"

ost_host="$(opt openspeedtest_host "")"
if [ -n "$ost_host" ]; then
    export OPENSPEEDTEST_HOST="$ost_host"
fi

ost_https="$(opt openspeedtest_https false)"
if [ "$ost_https" = "true" ]; then
    export OPENSPEEDTEST_HTTPS="true"
fi

# Always trust the local ingress proxy and HA Supervisor so X-Forwarded-* headers apply
extra_proxies="$(opt trusted_proxies "")"
if [ -n "$extra_proxies" ]; then
    export TRUSTED_PROXIES="127.0.0.1,172.30.32.2,${extra_proxies}"
else
    export TRUSTED_PROXIES="127.0.0.1,172.30.32.2"
fi

# Bind the Ingress reverse proxy to the hassio bridge IP when available (unreachable from LAN)
if ip -4 addr show | grep -q '172\.30\.32\.1/'; then
    LISTEN_ADDR="172.30.32.1:8044"
else
    LISTEN_ADDR="8044"
fi

sed "s|__LISTEN_ADDR__|${LISTEN_ADDR}|g" /etc/nginx/ingress.conf > /tmp/nginx-ingress.conf
nginx -t -c /tmp/nginx-ingress.conf
nginx -c /tmp/nginx-ingress.conf
echo "Home Assistant Ingress proxy listening on ${LISTEN_ADDR} -> 127.0.0.1:8042"

# Hand off PID 1 to the upstream Network Optimizer entrypoint
exec /entrypoint.sh "$@"
