#!/bin/sh
set -eu

# Create the 365-day long-term retention bucket expected by Network Optimizer
influx bucket create \
    --org "${DOCKER_INFLUXDB_INIT_ORG}" \
    --name "network_monitoring_longterm" \
    --retention "365d"
