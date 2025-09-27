
# Deployment

## Docker
```bash
docker build -t gr-sonde-suite .
docker run --device /dev/bus/usb -p 8080:8080 -v $(pwd):/app gr-sonde-suite
```

## Systemd (example)
Create `/etc/systemd/system/horus-chase.service`:
```
[Unit]
Description=Horus Binary v2 Chase
After=network-online.target

[Service]
WorkingDirectory=/opt/gr-sonde-suite
Environment="PYTHONUNBUFFERED=1"
ExecStart=/opt/gr-sonde-suite/.venv/bin/python -m gr_sonde.cli.horus_chase --profile amateur --gain-profile rural
Restart=always

[Install]
WantedBy=multi-user.target
```
