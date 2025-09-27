
import argparse, os, yaml, logging.config, structlog, threading
from typing import List
from gr_sonde.adapters.sondehub import SondeHubUploader
from gr_sonde.adapters.horus_process import HorusDemodProcess
from gr_sonde.webui.app import create_app, bus as _bus

def setup_logging():
    cfg_path = os.environ.get("GR_SONDE_LOG_CFG", "configs/logging.yaml")
    if os.path.exists(cfg_path):
        with open(cfg_path) as fp:
            logging.config.dictConfig(yaml.safe_load(fp))
    else:
        import logging
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        structlog.configure(processors=[structlog.processors.JSONRenderer()])

def build_rf_to_udp_flow(channels: List[dict], device_args: str, sample_rate: float):
    # Build a small GNU Radio flowgraph that translates each channel to audio and sends via UDP.
    from gnuradio import gr, blocks, filter as gr_filter, analog
    from gnuradio.filter import firdes

    tb = gr.top_block()

    import osmosdr
    src = osmosdr.source(device_args)
    src.set_sample_rate(sample_rate)
    # Tune to mid-point
    center = sum([ch['freq'] for ch in channels]) / len(channels)
    src.set_center_freq(center)

    # AGC
    agc = analog.agc3_cc(1e-1, 1.0, 1.0); agc.set_max_gain(65536)
    tb.connect(src, agc)

    for idx, ch in enumerate(channels):
        # Frequency translate to baseband for channel
        xlate = gr_filter.freq_xlating_fir_filter_ccf(
            1,
            firdes.low_pass(1.0, sample_rate, 12500, 5000),
            center - ch['freq']
        )
        # Quadrature demod to audio
        quad = analog.quadrature_demod_cf(1.0)
        # Resample to ~48k
        rs =  gr_filter.rational_resampler_fff(interpolation=48, decimation=int(sample_rate//1000))
        # Limit / normalize
        mult = blocks.multiply_const_ff(0.5)
        # To UDP (per-channel port)
        udp = blocks.udp_sink(itemsize=4, host="127.0.0.1", port=ch['udp_port'], payload_size=1472, eof=False)

        tb.connect(agc, xlate, quad, rs, mult, udp)
    return tb

def main():
    parser = argparse.ArgumentParser(description="Horus Binary v2 Chase (UDP bridge)")
    parser.add_argument("--config", required=False, help="YAML config path")
    parser.add_argument("--profile", choices=["met","amateur"], help="Preset profile to load")
    parser.add_argument("--gain-profile", choices=["urban","rural","quiet"], help="Gain preset to apply")
    args = parser.parse_args()

    setup_logging()

    c = {}
    if args.profile:
        with open(f"configs/profiles/{args.profile}.yml") as fp:
            c = yaml.safe_load(fp)
    if args.config:
        with open(args.config) as fp:
            user = yaml.safe_load(fp)
            # Deep merge (shallow for our keys)
            for k,v in user.items():
                if isinstance(v, dict) and k in c and isinstance(c[k], dict):
                    c[k].update(v)
                else:
                    c[k] = v
    if not c:
        raise SystemExit("No config provided. Use --profile or --config")
    # Apply gain-profile if requested
    gp = c.get("gain_profiles", {})
    if args.gain_profile and args.gain_profile in gp:
        c.setdefault("radio", {})["gain"] = gp[args.gain_profile]["gain"]

    callsign = c.get("uploader", {}).get("callsign", "UNKNOWN")
    endpoint = c.get("uploader", {}).get("endpoint", "https://api.v2.sondehub.org/amateur/telemetry")

    # Prepare uploader
    uploader = SondeHubUploader(callsign=callsign, endpoint=endpoint, upload_rate=1.0)
    uploader.start()

    # Start Web UI if enabled
    if c.get("webui", {}).get("enabled", False):
        import uvicorn
        app = create_app(images_dir=c.get("wenet", {}).get("images_dir"))
        srv = uvicorn.Server(uvicorn.Config(app, host=c['webui'].get('bind_host','127.0.0.1'),
                                            port=int(c['webui'].get('bind_port',8080)), log_level="warning"))
        threading.Thread(target=srv.run, daemon=True).start()

    # Build RF → UDP bridge
    channels = []
    base_udp = int(c.get("horus", {}).get("base_udp_port", 7355))
    for i, ch in enumerate(c.get("scan", {}).get("channels", [])):
        channels.append({"freq": ch["freq"], "udp_port": base_udp + i})

    tb = build_rf_to_udp_flow(channels, c["radio"]["device_args"], float(c["radio"]["sample_rate"]))
    tb.start()

    # Start horusdemodlib processes, one per channel
    procs = []
    def on_telemetry(d: dict):
        # Normalise a few fields and forward to UI + SondeHub
        d.setdefault("type", "HorusBinaryV2")
        if "time" not in d: d["ts"] = __import__("time").time()
        if _bus is not None:
            _bus.push(d)
        uploader.add(d)

    for i, ch in enumerate(channels):
        hp = HorusDemodProcess(name=f"horus_{i}", udp_port=ch["udp_port"], callsign=callsign, on_telemetry=on_telemetry)
        hp.start()
        procs.append(hp)

    # Wait forever
    try:
        import signal, threading
        e = threading.Event()
        signal.signal(signal.SIGINT, lambda *_: e.set())
        signal.signal(signal.SIGTERM, lambda *_: e.set())
        e.wait()
    finally:
        for p in procs:
            try: p.stop()
            except: pass
        tb.stop(); tb.wait()
        try: uploader.stop()
        except: pass

if __name__ == "__main__":
    main()
