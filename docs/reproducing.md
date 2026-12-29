# Reproduce and inspect the experiments

Start at the repository root. The codec and comparison of saved results require only Python 3.11 or newer. No access to production prompts is needed.

## Quick paths

```sh
make demo
make test
make proof
python3 -m bench.focus results/selection --base bare
python3 -m bench.focus results/confirmation --family edit
python3 -m bench.echo results/instructions
```

`make demo` uses scripted replies, including a boundary-checked edit preview. `make proof` recomputes paired outcomes, task-level timing intervals and the quality gate from recorded observations. It does not re-time model calls. To look at individual attempts without Python, open `results/index.html` locally in a browser. It carries the data, CSS and rendering code inside the file. It does not need a server.

## Tokenizer and integrity checks

[uv](https://docs.astral.sh/uv/) can install the pinned test environment from `uv.lock`.

```sh
make setup
make check
make verify
. .venv/bin/activate
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m bench.inspect_run results/holdout repair-15
python -m bench.inspect_run results/confirmation edit-02 --arm wire --json
python -m bench.inspect_run results/selection source-00 --arm brief
python -m bench.preprocess --cycles 5
```

`make quick` runs the unit tests and two tokenizer probes. `make check` adds lint, formatting and the named-tool example. The first count downloads [tiktoken](https://github.com/openai/tiktoken) vocabularies if necessary. `make replay` verifies every scored agent trace using its original responses. `make verify` also recomputes the summaries, reports, secondary edit comparison, two tokenizer tables and HTML. Offline verification checks stored accounting for consistency. Reproducing server timing and Qwen tokenization requires a live server. `make reports` regenerates derived files from complete runs in `results`. Use separate paths in `runs` to keep new runs independent of the archive.

Inspect an arm across one family and run the same matched evaluator used during development.

```sh
mkdir -p runs
python -m bench.focus results/edit --family edit --candidate code --export runs/pairs.json
python scripts/evaluate_efficiency.py --input runs/pairs.json --brief --by-order
```

The [vendored evaluator](../scripts/NOTICE.md) may exit 1 to signal a regression. Read the diagnostics. The separate Glyphwire gate also lists extra turns at equal or better per-pair accuracy, including when aggregate coverage changes. A script exit of zero alone cannot establish a gain. Bootstrap intervals use 4,000 draws with seed 821 and sample **distinct tasks**, keeping both orders. The same data can be paired differently with `--base`, `--candidate` and `--family`. Partial coverage is rejected.

For an installable CLI and library, use `uv build --wheel` at the repository root. Install the resulting wheel in a project environment. The base package has no mandatory runtime dependencies. The `tokens` extra enables token counting and the automatic filter. The research harness, skill, scripts and evidence stay in the checkout.

## Local inference

The archived experiments used Qwen3 4B Instruct 2507, Q4_K_M, with llama.cpp build `b13368-7b923e60a` on a shared Apple Silicon Mac. The [download script](../scripts/fetch-model.sh) pins the [GGUF repository](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF), revision, filename and checksum. The first download is about 2.5 GB. Review the model's license before use. The repository contains no weights, server keys or private user data.

Install [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) with `llama-server` on the path, and use a separate terminal for the server. The recorded server used Metal, one slot, 8,192 context tokens, no web UI, no reasoning channel, no prompt reuse by default and a loopback-only API key stored in `.local/bench.key`. The script runs in the foreground until interrupted.

```sh
MODEL="$(scripts/fetch-model.sh instruct)" scripts/serve.sh
```

Use a second terminal in the same directory. To use a different available port, set the same `PORT` in both terminals. Use the model exclusively during timing runs. No production service or paid API is needed.

```sh
. .venv/bin/activate
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m examples.local_route
python -m examples.local_pick
python -m examples.local_edit
make live-smoke
python -m bench.offline --local --rounds 250 --cold 5 --out runs/offline.json
```

The live examples use synthetic data. The edit example can decline with a nonzero exit when independent checks fail. A smoke test exercises the agent loop. It is much too small for a performance claim. Stop the server with Ctrl+C when done. The client is limited to `127.0.0.1` and does not follow redirects. If your llama.cpp build lacks a flag, record the changed settings in a distinct run.

## Full commands

The following commands write to fresh directories. They include earlier designs and negative results. Do not run model jobs concurrently. A run stores its configuration, generation parameters, ordered case digest and per-attempt records. To resume an interrupted run, repeat its exact command with `--resume` after checking that the last line is complete. A malformed partial record requires a separate fresh run.

```sh
python -m bench.live --out runs/primary --n 12
python -m bench.live --layout bound --arms brief wire --n 4 --out runs/bound-dev
python -m bench.live --layout linked --arms brief wire --n 4 --out runs/linked-dev
python -m bench.live --layout combined --start 12 --n 10 --out runs/holdout
python -m bench.live --layout combined --start 12 --n 5 --arms brief wire --free --out runs/free
python -m bench.live --layout combined --start 12 --n 8 --families repair --cache --out runs/cached
python -m bench.live --layout delta --n 36 --seed 211 --out runs/edit
python -m bench.live --layout expression --n 36 --seed 6041 --out runs/confirmation
python -m bench.live --layout selection --n 20 --seed 1453 --out runs/selection
python -m bench.live --layout records --n 12 --seed 767 --out runs/records
python -m bench.live --layout selection --n 20 --seed 2671 --arms brief bare skill wire --free --out runs/instructions
python -m bench.live --layout repository --n 24 --seed 3267 --out runs/repository
python -m bench.live --layout guided --free --n 20 --seed 9059 --out runs/guided
```

After any run, audit and report it. Replace `runs/selection` below with the run you want to inspect. To build a local comparison viewer for your own runs, generate a report per directory using the same directory names as above. The viewer includes each registered suite that has a summary.

```sh
python -m bench.audit runs/selection
python -m bench.report runs/selection --export runs/selection-pairs.json
python -m bench.dashboard --root runs
```

The saved preparation microbenchmark uses `python -m bench.preprocess --cycles 5 --out runs/preparation.json`. The two echo replays use `python -m bench.echo runs/instructions` and `python -m bench.echo runs/guided`. Neither command generates new model completions.

The optional browser test in `scripts/check-dashboard.cjs` targets the completed archived dashboard. It requires Playwright with Chromium installed and visible to Node. It exercises each comparison, outcome filters and narrow viewports, and rejects outbound HTTP requests. The HTML viewer itself has no dependency on Node.

## Measurement limits

- The server reports prompt, cached and completion tokens, and prefill and generation time. Counts include in-band instructions, all repeated context and format retries. Grammar bytes are stored separately. The model stays resident. Two warm-ups precede each run.
- Time starts before each task's first prompt is built and ends after its checks. Model load, tokenizer startup, offline fixture generation and disk logging are excluded. Local request transfer and grammar construction are included. A local tool lookup, in-memory patch or synthetic test can be much cheaper than a real tool.
- Temperature zero and a fixed seed improve repeatability. Cache state, backend versions, hardware contention and generation differences can still change results. The machine was heavily loaded. Reversed ordering and intervals reduce some uncertainty. They do not isolate the GPU or guarantee a specific latency.
- The task sets are hand-designed. Repeating a case in both orders measures sensitivity to execution order. It does not create two independent examples. Results on nominally held-out cases remain specific to their families. There is no correction for exploring several formats and subgroups.
- `results/instruction-pilot.jsonl` and `results/menu-pilot.jsonl` record early prompt development separately. They do not contribute to scored totals. No hidden reasoning is collected.
