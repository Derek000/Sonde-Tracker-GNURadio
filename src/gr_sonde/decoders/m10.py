
from typing import Optional, Dict
SYNC = bytes.fromhex("aaff")  # placeholder

def decode(bits_packed: bytes) -> Optional[Dict]:
    data = bits_packed
    if SYNC in data and len(data) > 64:
        return {
            "type": "M10",
            "lat": None,
            "lon": None,
            "alt_m": None,
            "frame_len": len(data),
            "raw": data[:120].hex(),
        }
    return None
