PYTHON ?= python3
VENV := .venv/bin
export TIKTOKEN_CACHE_DIR ?= $(CURDIR)/.local/bpe
export UV_CACHE_DIR ?= $(CURDIR)/.local/uv

.PHONY: setup demo test lint counts quick check live-smoke verify

setup:
	uv sync --locked --extra tokens --extra dev --python 3.12

demo:
	$(PYTHON) -m examples.session
	printf '%s\n' 'RA 20 40' | $(PYTHON) -m glyphwire decode

test:
	$(PYTHON) -m unittest discover -s tests -q

lint:
	$(VENV)/ruff check .
	$(VENV)/ruff format --check glyphwire bench examples tests

counts:
	$(VENV)/python -m bench.offline

quick: test counts

check: quick lint
	$(VENV)/python -m glyphwire request --tool checks --stats < examples/request.json

live-smoke:
	$(VENV)/python -m bench.live --out runs/smoke-$$(date +%Y%m%dT%H%M%S) --layout combined --arms brief wire --families route repair --n 1

verify:
	$(VENV)/python -m bench.audit $(patsubst %/config.json,%,$(wildcard results/*/config.json))
