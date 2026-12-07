# Changelog

## 2.12.0

- Initial release in `megakid/ha-apps` pinned to `ghcr.io/ozark-connect/network-optimizer:2.12.0`.
- Exposed web UI via Home Assistant Ingress (sidebar panel) using an internal nginx reverse proxy + Blazor Server ingress shim while keeping direct port `8042` access intact.
- Stored persistent app data (`/app/data`, `/app/ssh-keys`, `/app/logs`) under Home Assistant's natively backed-up `/data` volume instead of `/share` and `/ssl`.
- Added typed app options for `iperf3_enabled`, `openspeedtest_port`, `openspeedtest_host`, `openspeedtest_https`, and `trusted_proxies`.
