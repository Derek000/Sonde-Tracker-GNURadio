
# gr-sonde-suite

A flexible, stable, and extensible GNU Radio–based tracking suite for common
radiosondes (RS41, M10, DFM09/DFM17), designed for reliability and scale.

- **Why**: Provide a robust, local-first alternative to web-only trackers,
  built to operate at scale, in RF-contested environments, and with Australian field needs.
- **Who**: RF hobbyists, researchers, and operational teams (e.g., Madrock Advisory) needing
  predictable, testable pipelines.
- **What**: A modular OO pipeline that demodulates, decodes, quality-checks, and streams
  radiosonde telemetry to JSON/NMEA, optional SondeHub-style APIs, and a local web UI.

> Baseline: GNU Radio 3.10+ with RTL-SDR, Airspy, or LimeSDR. Python blocks for portability;
> C++ accelerators optional.

## Features

- Multi-sonde, multi-channel scanning (channelizer + per-channel pipeline).
- Generic 2-FSK/GFSK demod (quadrature demod + MM clock recovery + soft/firm slicing).
- Protocol decoders: RS41, M10, DFM09 (extensible registry).
- AFC/Doppler compensation loop using symbol-timing error and pilot fields.
- Structured logging (JSON) and metrics endpoints.
- Configuration via YAML; secure-by-default (no external binds unless enabled).
- Tests (pytest) for decoders and frame integrity.
- Example GRC flowgraph for quick start.

## Quick Start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
# Edit configs/default.yml then:
python -m gr_sonde.cli.sonde_tracker --config configs/default.yml
```

## Security & Safety

- Run as non-root; restrict USB/UDev permissions only.
- Config and secrets loaded read-only; env overrides allowed.
- No inbound network ports by default; local-only unless `enable_api: true`.
- OWASP ASVS, CIS L1 hardening notes in `SECURITY.md`.
- Telemetry upload (e.g., SondeHub) is **opt-in** and signed if configured.

## Licence

MIT


## Horus Binary v2 (AREG) chase mode

1) Install `horusdemodlib` in your Python environment (or system path).  
2) Plug in your RTL/SDR; edit `configs/horus_adl.yml` for callsign, SDR args, and verify primary/secondary freqs.  
3) Run:
```bash
python -m gr_sonde.cli.horus_chase --config configs/horus_adl.yml
```
This starts:
- A small RF→UDP bridge (per channel) feeding `horusdemodlib` via UDP audio.
- A SondeHub-Amateur uploader (batched PUTs).
- The local map UI at `http://127.0.0.1:8080/`.

### Wenet images (local only)
- Run your existing Wenet receiver (e.g., `wenet_rx`) that writes JPGs into `wenet_images/`.
- Browse `http://127.0.0.1:8080/images/` for the gallery link (simple folder view).

> Adjust the Horus demod invocation in `gr_sonde/adapters/horus_process.py` to match your install/CLI flags for horusdemodlib.


## Profiles and Gain Presets

You can now run with a single switch and apply environment-appropriate gain:

**Met radiosondes (RS41, etc.):**
```bash
python -m gr_sonde.cli.sonde_tracker --profile met --gain-profile rural
# or override with your own config file on top:
python -m gr_sonde.cli.sonde_tracker --profile met --gain-profile urban --config configs/default.yml
```

**AREG Horus Binary v2 (SondeHub-Amateur):**
```bash
python -m gr_sonde.cli.horus_chase --profile amateur --gain-profile rural
```

Presets live in `configs/profiles/`:
- `urban`  → lower gain (strong signals / higher noise floor, city)
- `rural`  → balanced default for field chases
- `quiet`  → higher gain for weak-signal rural sites

You can still set an explicit `radio.gain` in your YAML; that value overrides presets.


## CI
GitHub Actions runs `pytest` on each push/PR. See `.github/workflows/ci.yml`.
