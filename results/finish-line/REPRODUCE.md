# Reproduce Study 18

Use CPython 3.12 from the repository root. The regular reproduction path has no third-party dependencies, API requests or model charges. The archived responses and all fixture snippets are in the checkout.

```sh
git clone --single-branch --branch research/verified-finish https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -m bench.finish_line
python3 -m bench.finish_line --patch '[["_valid_value",16,"!=","<="]]'
python3 -m bench.finish_line.verify
python3 -m unittest tests.test_finish_line tests.test_finish_spellings tests.test_operator_regressions
```

The first demonstration supplies a known repair. The second is a deliberate error. It passes the original checks but fails the independent sorted-ID check. The demonstration uses a known reference and reports `defer`. It writes no files.

The verifier rebuilds the broken functions from this revision, checks the pinned fixture hashes, replays the exact reads and patches, re-runs business logic on public and withheld inputs and checks every recorded grade and retry decision. It recomputes the token and time statistics from the archived counters and timings. It also reproduces the 208-variant audit and the finite spelling replay. It cannot reproduce historical provider measurements independently.

## Extra checks

```sh
python3 -m bench.finish_line.verify --existing
make setup
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
.venv/bin/python -m bench.finish_line.verify --tokens
make check demo PYTHON=.venv/bin/python
```

Run `--existing` as its own process. It temporarily substitutes precompiled variants into trusted function objects, runs selected in-process test classes and restores the functions in a finally block. It excludes command-line subprocess tests that would import the original code. Run `--tokens` with the optional dependencies, including tiktoken. The first run may download tokenizer data. The two flags can be combined.

## Run the live protocol

Fresh inference consumes account quota. We used a signed-in Codex CLI 0.180.0 supporting gpt-6-luna and gpt-6.1-terra. The client requests isolated dynamic tools, read-only ephemeral threads, low effort and no model fallback. The provenance check anonymously downloads the nine public MIT source files from the pinned GitHub revision and compares them with the exact checkout. The read tool serves only the approved, synthetically altered snippets. The source preview is in [public.json](public.json). No private project inputs are needed.

```sh
mkdir -p runs/finish-line
python3 -m bench.finish_line.public
python3 -m bench.finish_line.study runs/finish-line/new.jsonl
python3 -m bench.finish_line.study runs/finish-line/new-repeat.jsonl --repeat
python3 -m bench.finish_line.report runs/finish-line/new.jsonl > runs/finish-line/new.json
python3 -m bench.finish_line.report runs/finish-line/new-repeat.jsonl --repeat > runs/finish-line/new-repeat.json
```

Use new file names for independent runs. Existing paths resume at the first unrecorded scheduled task. Run blocks consecutively and retain all attempts. The operator catalog is an in-memory research harness. Avoid pointing it at private source or installing it as a global editor hook.

The first block has 64 scheduled repairs. The reversed comparison has 32. Each permits one additional session after an invalid or public failing submission. For each record the CLI reports input and cache counters per request plus total output. Each tool response has a reproducible digest. The elapsed time includes setup for each thread and local grading. A change to the schedule, underlying source or fixture language requires a separate experiment.

## Share files

Open [index.html](index.html) from disk. It includes all chart data and a licensed subset of D3. To rebuild from the archived data, run the following commands. The optional exports require Node.js, Playwright and a compatible headless Chromium.

```sh
python3 -m bench.finish_line.publish
mkdir -p runs/finish-line
npm install --prefix .local/finish-ui --no-save playwright
.local/finish-ui/node_modules/.bin/playwright install chromium
export NODE_PATH="$PWD/.local/finish-ui/node_modules"
node bench/contracts/export.cjs finish-line
node bench/finish_line/check.cjs
```

The dashboard check exercises 45 metric selections and 32 patch combinations at each of three widths with browser networking disabled. PDF metadata and font rendering may differ across platforms.
