
# Operations (Field Use)

## Horus chase (AREG)
```bash
python -m gr_sonde.cli.horus_chase --profile amateur --gain-profile rural
```
- Local map: `http://127.0.0.1:8080/`
- Wenet: drop images into `wenet_images/`

## Met radiosondes
```bash
python -m gr_sonde.cli.sonde_tracker --profile met --gain-profile urban
```

## Troubleshooting
- If uploads stall, check mobile backhaul and system time sync.
- If no frames, verify antenna, gain, and that horusdemodlib is receiving UDP audio.
