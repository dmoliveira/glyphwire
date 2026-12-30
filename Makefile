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
	$(PYTHON) -m glyphwire edit-select < examples/edit-select.json
	printf '%s\n' 'RA 20 40' | $(PYTHON) -m glyphwire decode

test:
	$(PYTHON) -m unittest discover -s tests -q

lint:
	$(VENV)/ruff check .
	$(VENV)/ruff format --check glyphwire bench examples tests scripts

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
	$(PYTHON) -m bench.focus results/transfer
	$(PYTHON) -m bench.focus results/selective
	$(PYTHON) -m bench.focus results/rowgrids --base csv
	$(PYTHON) -m bench.focus results/rowlogs --base trim
	$(PYTHON) -m bench.focus results/labellogs --base trim
	$(PYTHON) -m bench.focus results/host
	$(PYTHON) -m bench.focus results/logclient
	$(PYTHON) -m bench.focus results/lookclient
	$(PYTHON) -m bench.focus results/symbols
	$(PYTHON) -m bench.focus results/symbols --base text
	$(PYTHON) -m bench.focus results/coder-logs
	$(PYTHON) -m bench.focus results/coder-lookup
	$(PYTHON) -m bench.focus results/coder-git
	$(PYTHON) -m bench.focus results/workflow
	$(PYTHON) -m bench.focus results/workflow --base tsv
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
	$(PYTHON) -m bench.accuracy_page
	$(PYTHON) -m bench.read_page
	$(PYTHON) -m bench.native_page
	$(PYTHON) -m bench.summary
	$(PYTHON) -m bench.pages --bundle dist/glyphwire-report.zip
	$(PYTHON) -m bench.press

site-check:
	$(PYTHON) -m bench.accuracy_page --check
	$(PYTHON) -m bench.read_page --check
	$(PYTHON) -m bench.native_page --check
	$(PYTHON) -m bench.summary --check
	$(PYTHON) -m bench.pages --check
	$(PYTHON) -m bench.press --check

verify:
	$(VENV)/python -m bench.read_page --check
	$(VENV)/python -m bench.check_diagnostics
	$(VENV)/python -m bench.verify
	$(VENV)/python -m bench.replication
	$(VENV)/python -m bench.exact --check
	$(VENV)/python scripts/check-scored-views.py
	$(VENV)/python -m bench.native_page --check
	$(VENV)/python -m bench.summary --check
	$(VENV)/python -m bench.delivery_report
	$(VENV)/python -m bench.pages --check
	$(VENV)/python -m bench.press --check

replay:
	$(VENV)/python -m bench.audit $(patsubst %/config.json,%,$(wildcard results/*/config.json))

.PHONY: reads-quick reads-verify

# Bounded examples and protocol checks. No network, model or optional tokenizer.
reads-quick:
	$(PYTHON) -m glyphwire read --demo
	$(PYTHON) -m unittest -q tests.test_reads tests.test_read_server tests.test_read_receipts tests.test_read_experiments tests.test_read_applications

# Complete replay from retained observations. Use 'make setup' for Ruff and tiktoken.
reads-verify: reads-quick
	$(VENV)/python -m bench.read_audit
	$(VENV)/python -m bench.read_inventory
	$(VENV)/python -m bench.read_receipts
	$(VENV)/python -m bench.read_vocabulary
	$(VENV)/python -m bench.read_tools
	$(VENV)/python -m bench.read_git
	$(VENV)/python -m bench.read_external
	$(VENV)/python -m bench.read_report
	$(VENV)/python -m bench.read_paired_report
	$(VENV)/python -m bench.read_page --check

.PHONY: accuracy-quick accuracy-verify

# Exercise the request, evidence and reply checks with no models or accounts.
accuracy-quick:
	$(PYTHON) -m examples.ci_questions
	$(PYTHON) -m glyphwire read --bind examples/read-ci-binding.json < examples/read-history.json
	$(PYTHON) -m unittest -q tests.test_accuracy tests.test_actions_read tests.test_grammar tests.test_ci_questions tests.test_binding tests.test_finish tests.test_job_replies tests.test_reply_profile tests.test_timing_split tests.test_job_page tests.test_list_delivery tests.test_list_holdout tests.test_source_cost

# Validate the public observations without fresh inference. External intent
# data is separately licensed and can be checked with bench.intent_eval.
accuracy-verify: accuracy-quick
	$(VENV)/python -m bench.language_report
	$(VENV)/python -m bench.actions_report
	$(VENV)/python -m bench.actions_report --transfer
	$(VENV)/python -m bench.binding_actions
	$(VENV)/python -m bench.source_cost
	$(VENV)/python -m bench.source_cost --read results/accuracy/source-repeat.jsonl
	$(VENV)/python -m bench.source_cost --read results/accuracy/source-debian.jsonl
	$(VENV)/python -m bench.list_holdout --replay
	$(VENV)/python -m bench.binding_delivery
	$(VENV)/python -m bench.binding_delivery --lists
	$(VENV)/python -m bench.finish_report --model coder
	$(VENV)/python -m bench.finish_report --model smol
	$(VENV)/python -m bench.echo_report --model coder
	$(VENV)/python -m bench.echo_report --model smol
	$(VENV)/python -m bench.job_report --model coder
	$(VENV)/python -m bench.job_report --model smol
	$(VENV)/python -m bench.profile_replies --model coder
	$(VENV)/python -m bench.profile_replies --model smol
	$(VENV)/python -m bench.job_report --transfer --model coder
	$(VENV)/python -m bench.job_report --transfer --model smol
	$(VENV)/python -m bench.accuracy_page --check
