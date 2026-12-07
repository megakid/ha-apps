ARG BUILD_FROM=docker.io/library/influxdb:2.10.1-alpine
FROM ${BUILD_FROM}

RUN apk add --no-cache openssl

COPY rootfs/ /
RUN chmod a+x /usr/local/bin/ha-entrypoint.sh /docker-entrypoint-initdb.d/01-longterm-bucket.sh

LABEL \
    org.opencontainers.image.title="Home Assistant App: Network Optimizer InfluxDB" \
    org.opencontainers.image.description="InfluxDB 2.x companion database for Network Optimizer SNMP monitoring." \
    org.opencontainers.image.source="https://github.com/megakid/ha-apps"

ENTRYPOINT ["/usr/local/bin/ha-entrypoint.sh"]
CMD ["influxd"]
