
# Architecture Overview

## Goals
- Stable, modular pipeline for radiosonde and Horus tracking.
- SDR-agnostic via OsmoSDR/Soapy device strings.
- Secure-by-default, with local-only UI unless enabled.

## Key packages
- `gr_sonde.framework.pipeline` – builds per-channel graphs, logging, outputs.
- `gr_sonde.blocks.fsk_runtime` – reusable 2-FSK/GFSK demod chain (quad demod + MM clock recovery).
- `gr_sonde.adapters.sondehub` – SondeHub uploader.
- `gr_sonde.adapters.horus_process` – bridges GNU Radio UDP audio to `horusdemodlib`.
- `gr_sonde.webui.app` – FastAPI + Leaflet map + WebSocket bus + static Wenet images.

## CLIs
- `gr_sonde.cli.sonde_tracker` – met radiosondes (RS41 etc.).
- `gr_sonde.cli.horus_chase` – Horus Binary v2 chase (AREG), SondeHub-Amateur uploader.

## Dataflow (Horus mode)
SDR → (freq xlate, quad demod, resample) → UDP audio → horusdemodlib → JSON frames → uploader + WebSocket → UI + SondeHub-Amateur.
