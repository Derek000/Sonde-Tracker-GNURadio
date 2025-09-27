
# Contributing to gr-sonde-suite

Thanks for your interest in contributing. We aim for a robust, field-ready radiosonde/Horus tracking stack.

## Development setup
```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .[dev]
pytest -q
```

## Code style
- Python ≥3.10, type hints where practical.
- Keep GNU Radio imports **lazy** inside functions to allow CI/unit tests without GNURadio installed.
- Prefer small, composable functions and OO seams (pipelines, adapters, decoders).

## Tests
- Add unit tests for decoders using captured frames (hex/bit dumps).
- Avoid SDR/device access in tests; mock sources or use small vectors.

## Security
- No secrets in repo.
- Default to localhost-only services.
- Follow `SECURITY.md` and `docs/THREATS.md`.
