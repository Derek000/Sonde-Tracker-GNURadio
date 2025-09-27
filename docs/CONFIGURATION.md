
# Configuration Guide

All runtime settings are in YAML. You can run with either:
- a full config file (`--config`), or
- a profile (`--profile met|amateur`) plus optional overrides and `--gain-profile`.

## Common keys
```yaml
radio:
  driver: osmosdr
  device_args: "rtl=0,buflen=262144,agc=0"
  sample_rate: 2400000
  gain: 38
  ppm: 0
scan:
  enabled: true
  channels:
    - {freq: 434200000, label: "Horus_Primary"}
demod:
  type: fsk_gfsk
  baud: 4800
  fsk_deviation: 4800
output:
  jsonl_path: telemetry.jsonl
uploader:
  enabled: true
  callsign: "VK5XXX"
  endpoint: "https://api.v2.sondehub.org/amateur/telemetry"
webui:
  enabled: true
  bind_host: "127.0.0.1"
  bind_port: 8080
```
