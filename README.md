# Home Assistant Apps (`megakid/ha-apps`)

Personal Home Assistant Apps repository with manual version control.

## Apps

| App | Description |
| --- | --- |
| [Network Optimizer](./network-optimizer) | [Ozark-Connect Network Optimizer](https://github.com/Ozark-Connect/NetworkOptimizer) for UniFi Networks, with Home Assistant Ingress support and native `/data` backup storage. |
| [Network Optimizer Speedtest](./network-optimizer-speedtest) | Companion OpenSpeedTest service for Network Optimizer. |
| [Network Optimizer InfluxDB](./network-optimizer-influxdb) | Companion InfluxDB 2.x time-series database for Network Optimizer SNMP monitoring, stored in `/data`. |
| [Minecraft Geyser Server](./minecraft-geyser) | Paper Minecraft server supporting Java & Bedrock (Geyser/Floodgate) clients with BlueMap Ingress and scheduled backups. |
| [Port Redirect](./port_redirect) | Permanent HTTP redirect from an old Home Assistant port to a new one with per-hit request logging. |

## Installation

1. In Home Assistant, open **Settings -> Apps -> App Store -> ... -> Repositories**.
2. Add `https://github.com/megakid/ha-apps`.
3. Install **Network Optimizer** (and optionally **Network Optimizer Speedtest**).

## Controlling Updates

Upstream image versions are pinned explicitly and never auto-updated on a schedule.

To bump to a new release (stable, preview, or an exact tag):

- **GitHub Actions**: Run the **Bump Network Optimizer** (`workflow_dispatch`) workflow and pick `stable`, `preview`, or an explicit version tag. By default it opens a PR for review.
- **Locally**:

```bash
python3 scripts/bump-version.py --channel stable
python3 scripts/bump-version.py --channel preview
python3 scripts/bump-version.py --version 2.12.0
```
