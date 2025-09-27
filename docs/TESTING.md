
# Testing

- `pytest -q` runs unit tests.
- Provide decoder fixtures: store small hex/bit frame samples under `tests/vectors/` and parse them in tests.
- Avoid requiring GNU Radio in unit tests by keeping imports lazy.
