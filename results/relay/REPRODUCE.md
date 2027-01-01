# Reproduce Study 17

Run at the root of the research checkout. Python 3.12 is the tested environment. For a fast offline replay the standard library is enough.

```sh
git clone --single-branch --branch research/shared-vocabulary https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -m bench.relay
python3 -m bench.relay --case 3-33 --format letters --reply B
python3 -m bench.relay.verify
python3 -m unittest discover -s tests -p test_relay.py
```

The first command after entering the checkout replays a recorded selection. The next supplies an incorrect manual proposal, which must result in a deferral. Verification recomputes each structured summary from archived responses. This includes ordered schedules, original page fingerprints, tool results, positional mappings, full model usage and paired analyses, including the 100,000-draw timing sensitivity check. It also checks every recorded group answer with an independent typed implementation. No models or credentials are needed.

## Transport and fault checks

```sh
python3 -m bench.relay.verify --checks
```

Add the optional tokenizers for the complete historical and transfer sweeps. Rebuild the five heterogeneous menus from the [pinned Study 16 wheels](../../bench/transfer_names/pins.json). The scanner reads their Python sources without importing them. The first run may download the two tokenizer tables.

```sh
make setup
mkdir -p runs/name-transfer runs/relay runs/dispatch
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch --platform any --python-version 3.12 rich==14.0.0 black==25.1.0 django==5.2.2 markdown-it-py==3.0.0 networkx==3.5
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
.venv/bin/python -m bench.transfer_names.prepare
.venv/bin/python -m bench.relay.verify --checks --tokens
.venv/bin/python -m bench.relay.timing > runs/relay/my-timing.json
```

The optional timing command measures new local samples. Compare distributions. No timing replay should be expected to match byte for byte. The [source files](../../bench/relay/data.py) and [replication archive](fresh.jsonl) are pinned. The optional collector obtains a different time-dependent sample and writes under runs/relay. It needs GitHub CLI access to public Actions endpoints. It does not overwrite the pinned archive. Never silently substitute a different sample when comparing results.

## Live runs

Fresh inference consumes quota. The recorded client used Codex CLI 0.180.0, a signed-in account with GPT-6 Luna and GPT-6.1 Terra, low reasoning effort, isolated threads and a read-only tool. Do not enable model fallback. Each output file resumes after completed records. Choose new paths for independent runs. Scripts below leave published observations untouched.

```sh
mkdir -p runs/relay
.venv/bin/python -m bench.relay.study runs/relay/new-input.jsonl
.venv/bin/python -m bench.relay.report runs/relay/new-input.jsonl
.venv/bin/python -m bench.relay.references runs/relay/new-output.jsonl
.venv/bin/python -m bench.relay.report --references runs/relay/new-output.jsonl
.venv/bin/python -m bench.relay.transfer runs/relay/new-transfer.jsonl
.venv/bin/python -m bench.relay.report --fresh runs/relay/new-transfer.jsonl
.venv/bin/python -m bench.relay.handoff runs/relay/new-receivers.jsonl
.venv/bin/python -m bench.relay.chain runs/relay/new-receivers.jsonl
```

The last pair always consumes the original pinned sender replies, including their recorded costs. A fresh sender experiment is a different study and must explicitly pin its own source.

## Publish locally

```sh
.venv/bin/python -m bench.relay.publish
node bench/contracts/export.cjs relay
node bench/relay/check.cjs
```

The last two commands need Playwright and Chromium. The dashboard embeds its data and the repo's bundled D3 subset and runs offline. The check exercises the controls at widths 360, 768 and 1220.
