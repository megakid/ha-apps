# Network Optimizer for UniFi

Home Assistant App wrapping [Ozark-Connect Network Optimizer](https://github.com/Ozark-Connect/NetworkOptimizer) with:

- **Home Assistant Ingress** (sidebar panel + proxy on internal hassio bridge port `8044`, while keeping direct access on port `8042`, agent tunnel on `8043`, and iperf3 on `5201`).
- **Native HA backup storage**: `/app/data`, `/app/ssh-keys`, and `/app/logs` are stored under the app's private `/data` directory so Home Assistant backups automatically capture the database, credentials, DataProtection keys, floor plans, reports, and SSH keys without cluttering `/share` or `/ssl`.
- **Manual version control**: pinned to an explicit upstream release in `config.yaml` and `build.yaml`.

See [DOCS.md](./DOCS.md) for configuration details.
