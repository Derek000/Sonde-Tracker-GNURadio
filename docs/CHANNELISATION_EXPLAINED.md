
# Channelisation Explained

- **Retune-scan:** hop the tuner across frequencies; simple but may miss frames.
- **PFB channeliser:** sample a wider chunk once and split into multiple narrow channels in DSP for simultaneous decode.
- For Horus prim/sec (434.200/434.210 MHz) the current RF→UDP bridge covers both; PFB is an optional optimisation for N>2.
