
# SondeHub Telemetry API

Two families:
- Radiosondes: `https://api.v2.sondehub.org/sondes/telemetry`
- Amateur (Horus/HAB): `https://api.v2.sondehub.org/amateur/telemetry`

Upload method: HTTP PUT with a JSON array of telemetry objects. The uploader batches frames on a short interval.

> Set your station callsign in `uploader.callsign`. Ensure timestamps (Unix seconds) and lat/lon/alt are included when available.
