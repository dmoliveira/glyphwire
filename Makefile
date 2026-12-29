PYTHON ?= python3
VENV := .venv/bin
export TIKTOKEN_CACHE_DIR ?= $(CURDIR)/.local/bpe
export UV_CACHE_DIR ?= $(CURDIR)/.local/uv

.PHONY: setup demo test lint counts quick check live-smoke verify proof dashboard reports replay site site-check

setup:
	uv sync --locked --extra tokens --extra dev --python 3.12

demo:
	$(PYTHON) -m examples.session
	$(PYTHON) -m glyphwire menu --prompt-only < examples/menu.json
	$(PYTHON) -m glyphwire resolve < examples/reply.json
	$(PYTHON) -m glyphwire edit-preview < examples/edit-review.json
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

# Recompute the main paired comparison without downloading a model or tokenizer.
proof:
	$(PYTHON) -m bench.focus results/selection
	$(PYTHON) -m bench.focus results/records
	$(PYTHON) -m bench.focus results/holdout

reports:
	@for path in results/*/config.json; do $(VENV)/python -m bench.report "$$(dirname "$$path")" || exit 1; done
	$(VENV)/python -m bench.focus results/edit --family edit --candidate code --out results/edit/expression-secondary.json
	$(VENV)/python -m bench.echo results/instructions --out results/instructions/echo.json
	$(VENV)/python -m bench.echo results/guided --out results/guided/echo.json
	$(MAKE) dashboard
	$(MAKE) site

dashboard:
	$(VENV)/python -m bench.dashboard

site:
	$(PYTHON) -m bench.pages --bundle dist/glyphwire-report.zip

site-check:
	$(PYTHON) -m bench.pages --check

verify:
	$(VENV)/python -m bench.verify
	$(VENV)/python -m bench.pages --check

replay:
	$(VENV)/python -m bench.audit $(patsubst %/config.json,%,$(wildcard results/*/config.json))
