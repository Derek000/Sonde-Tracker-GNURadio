
from typing import Optional, Dict

# Minimal RS41 frame finder/decoder (placeholder). Real implementation should deinterleave,
# whitening, BCH/CRC checks, and parse GPS/met payloads.
SYNC = bytes.fromhex("2483")  # placeholder sync

def decode(bits_packed: bytes) -> Optional[Dict]:
    # naive: look for sync in packed bytes
    data = bits_packed
    if SYNC in data and len(data) > 64:
        # Parse placeholder fields
        # In production, implement full RS41 as per spec
        return {
            "type": "RS41",
            "lat": None,
            "lon": None,
            "alt_m": None,
            "frame_len": len(data),
            "raw": data[:120].hex(),
        }
    return None
