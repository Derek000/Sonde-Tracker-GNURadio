
.PHONY: venv install test lint run-horus run-met

venv:
	python -m venv .venv

install: venv
	. .venv/bin/activate && pip install -e .[dev]

test:
	. .venv/bin/activate && pytest -q

run-horus:
	. .venv/bin/activate && python -m gr_sonde.cli.horus_chase --profile amateur --gain-profile rural

run-met:
	. .venv/bin/activate && python -m gr_sonde.cli.sonde_tracker --profile met --gain-profile urban
