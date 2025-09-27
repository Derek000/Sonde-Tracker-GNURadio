
# Threat Model (Lightweight)

- **Abuse of RF recordings**: default off; if enabled, ensure storage quotas and retention.
- **Untrusted decoder plugins**: only built-ins enabled by default. Future: signature checks.
- **Exposed API**: API disabled by default, binds to localhost when enabled.
- **Privileged device access**: run as non-root; use udev rules to grant SDR access.
- **Supply chain**: pin dependency floors and review regularly.
