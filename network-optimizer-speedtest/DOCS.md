# Home Assistant App: Network Optimizer Speedtest

Runs the customized OpenSpeedTest container (`ghcr.io/ozark-connect/speedtest`) paired with **Network Optimizer**.

## Port Configuration

By default this app maps container port `3000/tcp` to host port `3005/tcp`, matching Network Optimizer's default `OPENSPEEDTEST_PORT`.

If another app on your Home Assistant host already uses port `3005` (for example Plex Media Server), change the host port under **Configuration -> Network** (e.g. to `3006`) and set `openspeedtest_port` in the **Network Optimizer** app to the same value.

This app intentionally does **not** use Home Assistant Ingress because speed tests should run directly over HTTP/1.1 without reverse-proxy buffering.
