# Network Optimizer InfluxDB (2.x)

Companion [InfluxDB 2.x](https://hub.docker.com/_/influxdb) database for **Network Optimizer** SNMP and telemetry monitoring.

- Stores all data and config under Home Assistant's natively backed-up `/data/influxdb2` volume.
- Auto-bootstraps organization `network-optimizer` with buckets `network_monitoring` (90-day retention) and `network_monitoring_longterm` (365-day retention) on first start.
- Exposes InfluxDB HTTP API/UI on port `8086`.
