
from typing import Dict, List, Optional
import time
import threading
import queue
import requests

# Minimal SondeHub uploader for radiosonde telemetry (v2 API).
# Uses /sondes/telemetry (met sonde) by default; can switch to /amateur/telemetry if needed.
# See: https://github.com/projecthorus/sondehub-infra/wiki/SondeHub-Telemetry-Format (unofficial mirror).

class SondeHubUploader:
    def __init__(self, callsign: str, station: Optional[Dict]=None,
                 endpoint: str = "https://api.v2.sondehub.org/sondes/telemetry",
                 upload_rate: float = 2.0, session: Optional[requests.Session]=None, timeout: float=10.0):
        self.callsign = callsign
        self.station = station or {}
        self.endpoint = endpoint
        self.upload_rate = upload_rate
        self.timeout = timeout
        self._q: "queue.Queue[Dict]" = queue.Queue(maxsize=1000)
        self._stop = threading.Event()
        self._thr = threading.Thread(target=self._worker, daemon=True)
        self._session = session or requests.Session()

    def start(self):
        self._thr.start()

    def stop(self):
        self._stop.set()
        self._thr.join(timeout=2.0)

    def add(self, telemetry: Dict):
        try:
            self._q.put_nowait(telemetry)
        except queue.Full:
            # drop oldest
            try:
                self._q.get_nowait()
            except Exception:
                pass
            self._q.put_nowait(telemetry)

    def _worker(self):
        batch: List[Dict] = []
        last = time.time()
        while not self._stop.is_set():
            try:
                item = self._q.get(timeout=self.upload_rate)
                batch.append(item)
            except queue.Empty:
                pass
            now = time.time()
            if batch and (now - last >= self.upload_rate):
                try:
                    # SondeHub expects a JSON array of telemetry objects.
                    r = self._session.put(self.endpoint, json=batch, timeout=self.timeout,
                                          headers={"User-Agent": f"gr-sonde-suite/{self.callsign}"})
                    r.raise_for_status()
                except Exception as e:
                    # For robustness, we ignore errors in the uploader path; consider logging upstream.
                    pass
                batch = []
                last = now
