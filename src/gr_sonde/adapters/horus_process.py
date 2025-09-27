
import subprocess, threading, json, queue, time, sys
from typing import Optional, Callable, List

class HorusDemodProcess:
    """Spawn horusdemodlib as a subprocess that reads UDP audio and prints JSON telemetry per line.
    We parse those lines and invoke a callback with dicts. Edit the command to match your horusdemodlib install.
    """
    def __init__(self, name: str, udp_port: int, callsign: str, on_telemetry: Callable[[dict], None],
                 python_bin: str = sys.executable, extra_args: Optional[List[str]] = None):
        self.name = name
        self.udp_port = udp_port
        self.callsign = callsign
        self.on_telemetry = on_telemetry
        self.python_bin = python_bin
        self.extra_args = extra_args or []
        self.proc = None
        self._thr = None
        self._stop = False

    def start(self):
        # NOTE: Replace the module/args below with the correct horusdemodlib invocation.
        # Example placeholder: python -m horusdemodlib.recv --udp 127.0.0.1:7355 --json --callsign VK5XXX
        cmd = [self.python_bin, "-m", "horusdemodlib.recv", "--udp", f"127.0.0.1:{self.udp_port}", "--json", "--callsign", self.callsign]
        cmd += self.extra_args
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        self._thr = threading.Thread(target=self._reader, daemon=True)
        self._thr.start()

    def _reader(self):
        if not self.proc or not self.proc.stdout:
            return
        for line in self.proc.stdout:
            if self._stop: break
            line = line.strip()
            if not line: continue
            try:
                data = json.loads(line)
                if isinstance(data, dict):
                    self.on_telemetry(data)
            except Exception:
                # ignore non-JSON lines (status, logs)
                pass

    def stop(self):
        self._stop = True
        try:
            if self.proc:
                self.proc.terminate()
        except Exception:
            pass
