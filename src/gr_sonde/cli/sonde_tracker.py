
import argparse, yaml, logging.config, os
import structlog

from gr_sonde.framework.pipeline import (SondeTrackerPipeline, TrackerConfig, RadioConfig,
                                         DemodConfig, ChannelConfig, OutputConfig, UploaderConfig, WebUIConfig)
from gr_sonde.decoders import rs41 as rs41_dec, m10 as m10_dec, dfm09 as dfm09_dec

def setup_logging():
    cfg_path = os.environ.get("GR_SONDE_LOG_CFG", "configs/logging.yaml")
    if os.path.exists(cfg_path):
        import yaml as _y
        with open(cfg_path) as fp:
            logging.config.dictConfig(_y.safe_load(fp))
    else:
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        structlog.configure(processors=[structlog.processors.JSONRenderer()])

def main():
    parser = argparse.ArgumentParser(description="GNU Radio Sonde Tracker")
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

    radio = RadioConfig(**c.get("radio", {}))
    demod = DemodConfig(**c.get("demod", {}))
    channels = [ChannelConfig(**ch) for ch in c.get("scan", {}).get("channels", [])]
    output = OutputConfig(**c.get("output", {}))
    decs = c.get("decoders", {}).get("enabled", ["rs41"])

    uploader = UploaderConfig(**c.get('uploader', {}))
    webui = WebUIConfig(**c.get('webui', {}))
    cfg = TrackerConfig(radio=radio, channels=channels, demod=demod, decoders=decs, output=output)
    cfg.uploader = uploader
    cfg.webui = webui

    pipe = SondeTrackerPipeline(cfg)
    # Register decoders
    if "rs41" in decs: pipe.register_decoder("rs41", rs41_dec.decode)
    if "m10" in decs:  pipe.register_decoder("m10", m10_dec.decode)
    if "dfm09" in decs: pipe.register_decoder("dfm09", dfm09_dec.decode)

    pipe.build()
    try:
        pipe.start()
        # Run until Ctrl+C
        import signal, threading
        e = threading.Event()
        signal.signal(signal.SIGINT, lambda *_: e.set())
        signal.signal(signal.SIGTERM, lambda *_: e.set())
        e.wait()
    finally:
        pipe.stop()

if __name__ == "__main__":
    main()
