#!/bin/sh
set -eu

DATA_DIR="/data/influxdb2"
mkdir -p "${DATA_DIR}/engine"

export INFLUXD_BOLT_PATH="${DATA_DIR}/influxd.bolt"
export INFLUXD_ENGINE_PATH="${DATA_DIR}/engine"
export INFLUX_CONFIGS_PATH="${DATA_DIR}/influx-configs"

# First-run bootstrap: initialize org, primary bucket (90d), and operator token.
# The longterm bucket (365d) is created by /docker-entrypoint-initdb.d/01-longterm-bucket.sh.
if [ ! -f "${INFLUXD_BOLT_PATH}" ]; then
    ADMIN_PASS="$(openssl rand -base64 24 | tr -dc 'A-Za-z0-9' | head -c 24)"
    ADMIN_TOKEN="$(openssl rand -hex 32)"

    export DOCKER_INFLUXDB_INIT_MODE="setup"
    export DOCKER_INFLUXDB_INIT_USERNAME="admin"
    export DOCKER_INFLUXDB_INIT_PASSWORD="${ADMIN_PASS}"
    export DOCKER_INFLUXDB_INIT_ORG="network-optimizer"
    export DOCKER_INFLUXDB_INIT_BUCKET="network_monitoring"
    export DOCKER_INFLUXDB_INIT_RETENTION="90d"
    export DOCKER_INFLUXDB_INIT_ADMIN_TOKEN="${ADMIN_TOKEN}"

    umask 077
    cat > "${DATA_DIR}/.bootstrap-credentials" <<EOF
INFLUX_ORG=network-optimizer
INFLUX_USERNAME=admin
INFLUX_PASSWORD=${ADMIN_PASS}
INFLUX_TOKEN=${ADMIN_TOKEN}
EOF
    echo "First boot: bootstrapping InfluxDB 2.x org 'network-optimizer' (credentials stored in /data/influxdb2/.bootstrap-credentials)"
fi

exec /entrypoint.sh "$@"
