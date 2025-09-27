
# SECURITY

This project follows secure-by-default practices aligned to OWASP ASVS and CIS Controls.

- **Least privilege**: run as non-root; limit device access to SDR only.
- **Config hygiene**: `configs/*.yml` loaded read-only, environment overrides supported.
- **Logging**: Structured JSON logs via `structlog`. PII minimised. No RF recordings persisted unless enabled.
- **Network**: API/UI disabled by default. When enabled, binds to `127.0.0.1` unless a whitelist is set.
- **Updates**: Dependencies pinned with floor versions; review regularly.
- **Supply chain**: Optional signature checks for decoder plugins (future).

See `docs/THREATS.md` for a lightweight threat model.
