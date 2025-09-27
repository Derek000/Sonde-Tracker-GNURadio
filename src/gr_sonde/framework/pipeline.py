
import logging, pathlib, json, time
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Callable

import structlog

logger = structlog.get_logger("gr_sonde.pipeline")

@dataclass
class ChannelConfig:
    freq: float
    label: str = ""

@dataclass
class DemodConfig:
    type: str = "fsk_gfsk"
    fsk_deviation: float = 4800.0
    baud: float = 4800.0
    afc: bool = True
    soft_bits: bool = False

@dataclass
class OutputConfig:
    jsonl_path: Optional[str] = None
    nmea_udp: Optional[dict] = None

@dataclass
class RadioConfig:
    driver: str = "osmosdr"
    device_args: str = "rtl=0"
    sample_rate: float = 2_400_000
    center_freq: float = 402_700_000
    gain: float = 35
    ppm: float = 0
    agc: bool = True

@dataclass
class TrackerConfig:
    radio: RadioConfig
    channels: List[ChannelConfig]
    demod: DemodConfig
    decoders: List[str]
    output: OutputConfig
    scan_enabled: bool = True


@dataclass
class UploaderConfig:
    enabled: bool = False
    callsign: str = "UNKNOWN"
    endpoint: str = "https://api.v2.sondehub.org/sondes/telemetry"
    upload_rate: float = 2.0

@dataclass
class WebUIConfig:
    enabled: bool = False
    bind_host: str = "127.0.0.1"
    bind_port: int = 8080

class SondeTrackerPipeline:

    """OO wrapper to assemble a per-channel GNU Radio flowgraph and decoder chain."""
    def __init__(self, cfg: TrackerConfig):
        self.cfg = cfg
        self.tb = None  # built later to avoid hard dependency during testing
        self.decoders: Dict[str, Callable] = {}
        self._uploader = None
        self._webapp = None
        self._uvicorn = None
        self._jsonl_fp = None

    def register_decoder(self, name: str, handler: Callable):
        self.decoders[name] = handler
        logger.info("decoder_registered", name=name)

    def _open_output(self):
        path = self.cfg.output.jsonl_path
        if path:
            self._jsonl_fp = open(path, "a", buffering=1)

    def _write_jsonl(self, obj: dict):
        if self._jsonl_fp:
            self._jsonl_fp.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def build(self):
        # Lazy import to allow unit tests without GNU Radio installed.
        from gnuradio import gr, blocks as gr_blocks, filter as gr_filter, analog, digital
        import osmosdr

        self.tb = gr.top_block()

        # Radio source
        src = osmosdr.source(self.cfg.radio.device_args)
        src.set_sample_rate(self.cfg.radio.sample_rate)
        src.set_center_freq(self.cfg.radio.center_freq)
        src.set_gain(self.cfg.radio.gain)
        src.set_freq_corr(self.cfg.radio.ppm)
        src.set_dc_offset_mode(0)
        if self.cfg.radio.agc:
            agc = analog.agc3_cc(1e-1, 1.0, 1.0)
            agc.set_max_gain(65536)
        else:
            agc = None

        # For simplicity we start with single-channel path; channelizer can be added.
        # Translate to baseband for first channel
        chan = self.cfg.channels[0] if self.cfg.channels else ChannelConfig(freq=self.cfg.radio.center_freq, label="primary")
        xlate = gr_filter.freq_xlating_fir_filter_ccf(
            decimation=1,
            taps=gr_filter.firdes.low_pass(1.0, self.cfg.radio.sample_rate, self.cfg.demod.baud*4, self.cfg.demod.baud*2),
            center_freq=(self.cfg.radio.center_freq - chan.freq),
        )

        # FSK demod
        from .fsk_runtime import build_fsk_chain
        demod, bit_queue = build_fsk_chain(self.cfg.radio.sample_rate, self.cfg.demod)

        # Wire
        if agc:
            self.tb.connect(src, agc, xlate, demod)
        else:
            self.tb.connect(src, xlate, demod)

        # Bits sink -> Python callback
        def on_bits(bits: bytes):
            ts = time.time()
            for name, dec in self.decoders.items():
                try:
                    msg = dec(bits)
                    if msg:
                        msg.setdefault("channel", chan.label)
                        msg.setdefault("rx_freq_hz", chan.freq)
                        msg.setdefault("ts", ts)
                        logger.info("frame", decoder=name, **{k: v for k, v in msg.items() if k != "raw"})
                        self._write_jsonl(msg)
                        if _bus is not None:
                            _bus.push(msg)
                        if self._uploader is not None:
                            self._uploader.add(msg)
                except Exception as e:
                    logger.warning("decode_error", decoder=name, err=str(e))

        # Use a message debug to call back; in practice, implement a custom sink.
        sink = gr_blocks.message_debug()
        # Placeholder: connect bit_queue to sink if implemented via message passing
        # The fsk_runtime returns a tagged stream of packed bits; we add a Python sink
        # For brevity, we provide a Stream to PDU + Python callback in the fsk chain

        self._open_output()
        logger.info("pipeline_built", sample_rate=self.cfg.radio.sample_rate, center_freq=self.cfg.radio.center_freq, channel=chan.label)

    def start(self):
        if self.tb is None:
            self.build()
        self.tb.start()
        # start uploader if configured
        if hasattr(self.cfg, 'uploader') and getattr(self.cfg.uploader, 'enabled', False) and SondeHubUploader:
            self._uploader = SondeHubUploader(callsign=self.cfg.uploader.callsign,
                                              endpoint=self.cfg.uploader.endpoint,
                                              upload_rate=getattr(self.cfg.uploader, 'upload_rate', 2.0))
            self._uploader.start()
        # start web ui if configured
        if hasattr(self.cfg, 'webui') and getattr(self.cfg.webui, 'enabled', False) and create_app:
            import uvicorn
            self._webapp = create_app()
            self._uvicorn = uvicorn.Server(uvicorn.Config(self._webapp,
                                                          host=self.cfg.webui.bind_host,
                                                          port=self.cfg.webui.bind_port,
                                                          log_level="warning"))
            import threading
            threading.Thread(target=self._uvicorn.run, daemon=True).start()
        logger.info("pipeline_started")

    def stop(self):
        if self.tb:
            self.tb.stop()
        if self._uploader:
            try:
                self._uploader.stop()
            except Exception:
                pass
            self._uploader = None
        if self._uvicorn:
            try:
                self._uvicorn.should_exit = True
            except Exception:
                pass
            self._uvicorn = None
            self.tb.wait()
            logger.info("pipeline_stopped")
        if self._jsonl_fp:
            self._jsonl_fp.close()
            self._jsonl_fp = None


# --- Integrations: SondeHub uploader and Web UI bus ---
try:
    from gr_sonde.adapters.sondehub import SondeHubUploader
except Exception:
    SondeHubUploader = None

try:
    from gr_sonde.webui.app import create_app, bus as _bus
except Exception:
    create_app = None
    _bus = None
