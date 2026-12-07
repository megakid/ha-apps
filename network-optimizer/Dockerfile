ARG BUILD_FROM=ghcr.io/ozark-connect/network-optimizer:2.12.0
FROM ${BUILD_FROM}

# Install nginx (for Home Assistant Ingress reverse proxy) and jq (for /data/options.json)
RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx jq iproute2 \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/nginx/sites-enabled/default

# Store all persistent state under Home Assistant's private /data directory
# so it is automatically included in native Home Assistant backups and never
# pollutes /share or /ssl.
RUN rm -rf /app/data /app/ssh-keys /app/logs \
    && ln -s /data/app-data /app/data \
    && ln -s /data/ssh-keys /app/ssh-keys \
    && ln -s /data/logs /app/logs

COPY rootfs/ /
RUN chmod a+x /usr/local/bin/ha-entrypoint.sh

LABEL \
    org.opencontainers.image.title="Home Assistant App: Network Optimizer" \
    org.opencontainers.image.description="Ozark-Connect Network Optimizer wrapped with Home Assistant Ingress and /data persistence." \
    org.opencontainers.image.source="https://github.com/megakid/ha-apps"

ENTRYPOINT ["/usr/local/bin/ha-entrypoint.sh"]
