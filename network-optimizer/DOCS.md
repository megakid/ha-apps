# Home Assistant App: Network Optimizer

Runs [Ozark-Connect Network Optimizer](https://github.com/Ozark-Connect/NetworkOptimizer) inside Home Assistant with Ingress support and per-app persistent storage.

## First-Time Login

On first startup, Network Optimizer generates an initial `admin` password and prints it in the app **Log** tab.

Open the UI from the Home Assistant sidebar (**Network Optimizer**) or directly at `http://<home-assistant-host>:8042`.

## Data & Backups

All persistent data (SQLite databases, `.credential_key`, ASP.NET DataProtection `keys/`, floor plans, PDF reports, SSH keys, and logs) is stored inside the app's private `/data` volume:

- `/data/app-data` -> `/app/data`
- `/data/ssh-keys` -> `/app/ssh-keys`
- `/data/logs` -> `/app/logs`

Home Assistant automatically includes `/data` in app and full system backups.

## Paired Speedtest App

Install **Network Optimizer Speedtest** from the same repository for LAN browser speed tests. If port `3005` is already used on your host (for example by Plex), remap the speedtest app's host port (e.g. to `3006`) and set `openspeedtest_port` here to match.

## Configuration Options

- **`iperf3_enabled`** (`true`): Enable the built-in iperf3 server on TCP/UDP port `5201`.
- **`openspeedtest_port`** (`3005`): Host port where the companion OpenSpeedTest service is reachable.
- **`openspeedtest_host`** (`""`): Optional hostname/IP override for speedtest links.
- **`openspeedtest_https`** (`false`): Set to `true` only if OpenSpeedTest is behind an external TLS proxy.
- **`trusted_proxies`** (`""`): Additional comma-separated trusted proxy IPs/CIDRs (`127.0.0.1` and `172.30.32.2` are always trusted for Ingress).
