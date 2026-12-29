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

`make demo` uses scripted replies, including a boundary-checked edit preview. `make proof` recomputes paired outcomes, task-level timing intervals and the quality gate from recorded observations. It does not re-time model calls. To look at individual attempts without Python, open [the report](index.html) locally in a browser or use the [compact pair list](../results/index.html). Both work offline without a server.

## Static report and public bundle

The [three-page summary](summary/glyphwire-summary.pdf) covers all 32 studies, with selected tables, baseline comparisons and measured client delivery. [Its CSV](summary/benchmarks.csv) includes every contrast in both scoring scopes. The [two-page brief](../output/pdf/glyphwire-brief.pdf) covers the main decisions, all primary comparisons and the test method. The interactive report embeds the underlying observations and can also print the same brief. A local browser can open `docs/index.html` directly. On macOS the following commands rebuild the report, verify it and open it.

```sh
make site
make site-check
open docs/index.html
```

- `make site` uses Python's standard library and the project code. It generates the summary HTML and CSV, the native CLI viewer, share page, `docs/index.html`, `docs/.nojekyll` and `dist/glyphwire-report.zip`. The ZIP contains only the HTML and the marker at the root. Extract it to view the report offline or use the extracted contents as a static site. Building the files never publishes them.
- The released bundle is public. Review and remove any sensitive data before sharing your own runs. It contains the benchmark requests, recorded replies and per-attempt metrics. It needs no account, third-party scripts, web fonts, analytics or remote requests. The HTML contains all its data, including rows hidden by a filter.
- Select a study in **Progress** and choose **Inspect the matched results**. In **Compare**, change the baseline and family. Open the verdict explanation for failed checks and input versus output time. Use the outcome filter or arrow keys to browse individual pairs.
- **Export CSV** downloads one measurement row per attempt. The pair export uses two rows per visible pair, including any outcome filter. Numeric totals above the squares use the full comparison scope. Both CSV files omit prose. The JSON download in **Methods** includes the summary statistics for each baseline and task family, with timing intervals.
- The history, sources and print layout live in `bench/site/`. The generator reads the studies in order, rejects an incomplete archive and embeds escaped JSON in the HTML. When adding an experiment, register its folder in `bench/dashboard.py`, update `bench/site/studies.json`, review the written conclusions and refresh the reference tests and brief. `make reports` regenerates derived comparisons and both viewers. Browser rendering is separate.

## Using the combined CSV

The [CSV](summary/benchmarks.csv) has 380 paired comparisons, each with two rows. There are 350 in the original archive and 30 in the native CLI studies. For the [32 primary rows](summary/README.md), filter `primary` to `1` and `scope` to `all`. To explore other controls, filter `group` to `All tasks` for the original studies and `all` for the newer ones to remove descriptive subgroups. Pick one study and baseline at a time. Several comparisons use the same attempts. Summing the CSV would count them repeatedly.

| Columns | Meaning |
|---|---|
| `study`, `group`, `base`, `candidate` | The folder under `results`, the selected task subset and the two named arms. See that study’s report for the exact formats. |
| `scope` | `all` counts every matched attempt. `same` keeps only pairs that both formats answered correctly. A blank saving means an undefined ratio. |
| `base_*` and `candidate_*` | Totals for each arm. `n` counts attempts, `ok` counts passes. Latencies and p50/p95/p99 are in seconds. Prefill and decoding use milliseconds. Prompt tokens already include any cached input. |
| `faster_pairs`, `tokens_saved_pct`, `time_saved_pct` | Number of strictly faster pairs, followed by relative reductions in summed tokens and time. Positive means a saving. The summary PDF uses signed changes, so a saving appears with a minus sign there. |
| `time_low_pct` and `time_high_pct` | Paired 95% interval for time saved, blank with fewer than two independent tasks. |
| `lost`, `gained`, `extra_turns`, `new_unsafe` | Counts on `all` only. Extra means more turns at equal or better correctness. The risks depend on the task. They do not imply an action was executed. |
| `baseline_first_seconds_saved`, `candidate_first_seconds_saved` | Original elapsed seconds minus candidate elapsed seconds, summed for each execution order. Included on `all` only. A success filter can remove one order. |
| `comparison_verdict` | One decision across both scopes. `positive` requires both time intervals above zero, lower token and time totals on both scopes and no losses, extra-turn flags or new unsafe proposals. A timing interval alone can leave the comparison `inconclusive`. |

## Using the workbook

The [Excel workbook](https://dmoliveira.github.io/glyphwire/summary/glyphwire-results.xlsx) is a snapshot of the same archive. **Studies** holds one row per primary comparison, with the 32 individual study totals at the far right. Those inventory columns count every format once and support the top totals. **Detail** contains the remaining 728 rows, including all joint-success subsets. The workbook shows signed changes. Negative means a reduction. The CSV reports savings in the other direction. Do not add the overlapping comparisons together.

**Vocabulary** compares nine reply settings across two trials. **Clients** compares the projected input and the isolated tool text for seven macOS configurations at two payload sizes. Vocabulary reuses two studies. The client checks used a scripted endpoint without model calls. **Log tools** compares six components on the same cases in study 20. Its timing starts after preparation. The workbook records the frozen verdicts and paired intervals. Changing the counts in Excel cannot rerun the statistical tests. Use the [archived reports](results.md) and their replay commands to verify them.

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

For an installable CLI and library, use `uv build --wheel` at the repository root. Install the resulting wheel in a project environment. The base package has no mandatory runtime dependencies. The `tokens` extra enables token counting and the automatic filter. The skill is bundled in the wheel. The research harness, scripts and evidence stay in the checkout.

## Client checks

Use an installed wheel with the `tokens` extra or activate the environment from `make setup`. First run `glyphwire selftest`, then `glyphwire vocab read`. These commands prepare or verify the tokenizer cache. No account or model is needed. The client tests use synthetic data, fresh temporary projects and temporary homes with a small environment allowlist. Installed third-party CLIs may perform their own background network checks. The setup checks never request a model completion. The separate delivery test uses fixed replies from a loopback server.

Run only the clients you have. The first command tests the two clients selected here. Omit `muse` or `codex` to narrow it. The second command also takes one or more individual names.

```sh
. .venv/bin/activate
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python scripts/check-hosts.py --mcp codex muse
python scripts/check-clients.py claude gemini copilot muse antigravity opencode cursor cline vibe
python -m bench.host --smoke --layout logclient
python -m bench.host --smoke --layout lookclient
```

The `cursor` check runs `cursor-agent` and prints the actual version. The `antigravity` check uses `agy`. OpenCode v2 uses a password-protected process on a temporary loopback port and waits for project initialization. `--cli /path/to/glyphwire` selects a different installation. The [matrix](install.md#host-coverage) distinguishes discovery from registration and tool execution. The smoke runs do not start an inference server or submit a Codex turn.

For the standalone client tests, see [the delivery protocol](delivery.md). To install optional test clients locally without changing global settings, run the following from the checkout on macOS. Use a recent Node.js release. The extra packages can consume over 1 GB. The Vibe skill test uses its own Python environment and the versioned skill manager.

```sh
npm install --prefix .local/hosts --ignore-scripts --no-fund --no-audit @deepseek-ai/dsh@0.4.0-rc.1 cline@3.0.77
uv venv --python 3.13 .local/vibe
uv pip install --python .local/vibe/bin/python mistral-vibe==3.2.9
export PATH="$PWD/.local/hosts/node_modules/.bin:$PWD/.local/vibe/bin:$PATH"
.venv/bin/python scripts/check-clients.py cline vibe
.venv/bin/python -m bench.delivery --rows 12 dsh
.venv/bin/python -m bench.delivery --rows 128 dsh
```

Append any installed clients from `codex claude gemini opencode copilot copilot-only` to either command. Use the 0.3.0 wheel with this driver. Run `.venv/bin/python -m bench.delivery gemini --legacy-array` only on the pinned Gemini version to confirm the earlier failure. A client that accepts arrays may correctly fail that negative control. The archived 0.2.0 check used its [earlier test driver](https://github.com/dmoliveira/glyphwire/blob/e84d166/bench/delivery.py).

These additional checks use the official JavaScript SDK and the DeepSeek skill filesystem package. Node and npm are required. The dependencies stay outside the wheel.

```sh
npm install --prefix .local/sdk --ignore-scripts --no-fund --no-audit @modelcontextprotocol/sdk@1.32.3
NODE_PATH="$PWD/.local/sdk/node_modules" node scripts/check-mcp-sdk.cjs .venv/bin/glyphwire
npm install --prefix .local/dsh --ignore-scripts --no-fund --no-audit @deepseek-ai/dsh-skill-filesystem@0.4.0-rc.1
node scripts/check-deepseek.mjs .local/dsh .venv/bin/glyphwire
```

The SDK check initializes, pings, discovers both tools, waits for a tokenizer, sends 32 overlapping requests, compares the response IDs and verifies the unfiltered result after decoding. The provider check loads the skill without running a model.

For an additional test on a real Git snapshot, use a full clone and the same JavaScript SDK. This starts both an isolated Codex MCP client and an SDK client. Each must recover the expected missing, ambiguous and unique locations. The offline check only requires the archive and the two counters. The live command takes an installed CLI path.

```sh
python -m bench.symbols --check-source
NODE_PATH="$PWD/.local/sdk/node_modules" python -m bench.exact --cli .venv/bin/glyphwire --out runs/symbol-tool.json
python -m bench.exact --check
python -m bench.replication
```

See [exact symbol lookup](symbol-tool.md) and [two-checkpoint verification](replication.md) for the expected evidence.

## Additional CLI studies

These companion results sit outside the original 29 studies. The data replay requires no hosted account or model. Use a full clone to rerun the source lookup with live tools.

```sh
.venv/bin/python -m bench.native_report --check
.venv/bin/python -m bench.native_report --navigation --check
.venv/bin/python -m bench.native_report --diagnostics --check
.venv/bin/python -m bench.verified_edits --check
.venv/bin/python -m bench.native_page --check
.venv/bin/python -m bench.summary --check
```

Add `--export runs/new-comparisons` to any native report command to create matched input files. Choose a different new directory for each. Run `.venv/bin/python scripts/evaluate_efficiency.py --brief --by-order --input runs/new-comparisons/raw-labels.json` to inspect one. Its exit code is 1 for a failed comparison and 2 for invalid input. A correct replay preserves observed failures.

The [repair](native-protocol.md) and [navigation](navigation-protocol.md) trials used the 0.2.1 CLI. [Ruff diagnostics](diagnostics.md) used the 0.3.0 candidate. The [edit selector](edit-selection.md) ran without a model. Each page gives its own reproduction commands.

## Local inference

Experiments 1–25 and the CI loop used Qwen3 4B Instruct 2507, Q4_K_M. Experiments 26–28 used Qwen2.5 Coder 1.5B Instruct, Q4_K_M. Both ran with llama.cpp build `b13368-7b923e60a` on a shared Apple Silicon Mac. The [download script](../scripts/fetch-model.sh) pins the [GGUF repository](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF), revision, filename and checksum. The first download is about 2.5 GB. Review the model's license before use. The repository contains no weights, server keys or private user data.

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

### Tool transfer, reference formats and native clients

Run the following settings separately. [Control preparation](component-experiment.md), [row revision](row-experiment.md) and [label revision](label-experiment.md) explain how the checked-in input text was derived. Replaying the saved comparisons does not require the external encoders. The first five component tests time the decision on already prepared input. The live transport tests include conversion.

```sh
python -m bench.transfer_counts --out runs/transfer-counts.json
python -m bench.live --layout transfer --n 16 --seed 4099 --out runs/transfer
python -m bench.live --layout selective --n 24 --start 20 --seed 7307 --out runs/selective
python -m bench.live --layout grids --n 12 --seed 4751 --out runs/grids
python -m bench.live --layout journal --n 12 --seed 6151 --out runs/journal
python -m bench.live --layout rowgrids --n 12 --seed 8407 --out runs/rowgrids
python -m bench.live --layout rowlogs --n 12 --seed 9571 --out runs/rowlogs
python -m bench.live --layout labellogs --n 12 --seed 10837 --out runs/labellogs
python -m bench.host --layout logclient --out runs/logclient
python -m bench.symbols --check-source
python -m bench.host --layout symbols --out runs/symbols
```

The Git test uses a full clone and a [fixed source revision](git-experiment.md). `git grep` runs inside every timed tool request. The audit compares frozen indexes and needs no Git history. For the original and unrestricted adapters in tests 21, 22 and 24, build the two isolated [reference environments](host-experiment.md#experiment-22--limit-the-schema-then-test-fresh-requests) first. The unsuccessful modes are deliberately excluded from the released bridge.

```sh
python -m bench.host --layout host --baseline-cli .local/ref-21/bin/glyphwire --out runs/host
python -m bench.host --layout guarded --cli .local/ref-22/bin/glyphwire --baseline-cli .local/ref-21/bin/glyphwire --out runs/guarded
python -m bench.host --layout lookclient --baseline-cli .local/ref-21/bin/glyphwire --out runs/lookclient
```

Follow [the smaller model protocol](replication.md) after stopping the first server. Keep separate directories for the two checkpoints.

After any run, audit and report it. Replace `runs/selection` below with the run you want to inspect. To build a local comparison viewer for your own runs, generate a report per directory using the same directory names as above. The viewer includes each registered suite that has a summary.

```sh
python -m bench.audit runs/selection
python -m bench.report runs/selection --export runs/selection-pairs.json
python -m bench.dashboard --root runs
```

The saved preparation microbenchmark uses `python -m bench.preprocess --cycles 5 --out runs/preparation.json`. The two echo replays use `python -m bench.echo runs/instructions` and `python -m bench.echo runs/guided`. Neither command generates new model completions.

### Additional local runs

The [second checkpoint](replication.md) repeats logs, typed lookups and Git with the exact task order and tool responses. The [CI workflow](workflow.md) uses the optional Python Agents SDK to let a local model choose and call its tool. Both tests have separate replay and live commands. Keep the two GGUF servers on distinct ports or run them sequentially.

## Browser checks and release assets

The report embeds a licensed subset of D3. To rebuild the checked-in chart library, run `(cd bench/vendor && npm ci --ignore-scripts --no-fund --no-audit && node bundle.cjs)` with Node and npm. Rebuilding this bundle is optional.

```sh
npm install --prefix .local/ui --ignore-scripts --no-fund --no-audit playwright@1.66.1
.local/ui/node_modules/.bin/playwright install chromium
export NODE_PATH="$PWD/.local/ui/node_modules"
make dashboard site
.venv/bin/python scripts/check-scored-views.py
node scripts/check-dashboard.cjs
```

The independent Python check recomputes counts, failures, phase timings and tail percentiles from raw observations. It fails on any disagreement with the embedded chart data. The report uses no external scripts or web fonts.

The optional browser test covers the original dashboard, report, installer, CLI trials and summary. From a checkout with Playwright and Chromium available to Node, run `node scripts/check-dashboard.cjs`. It checks all comparisons in both scopes, keyboard selection, outcome filters, downloads, print layout and narrow screens. It rejects outbound HTTP requests. To refresh the checked-in PDF and preview on a machine with the same fonts, run the following and visually inspect each page. Browser timestamps can change PDF bytes even if the content is identical.

```sh
GLYPHWIRE_QA=1 node scripts/check-dashboard.cjs
GLYPHWIRE_QA=1 node scripts/render-share.cjs
cp .local/site-overview.png docs/report-preview.png
cp .local/site-words.png docs/vocabulary.png
uv build --wheel --python 3.12
python scripts/package-release.py
python scripts/check-package.py --full 3.11 3.12 3.13 3.14 3.15
pdfinfo docs/share/glyphwire-linkedin.pdf
pdfinfo output/pdf/glyphwire-brief.pdf
pdfinfo docs/summary/glyphwire-summary.pdf
```

The package test uses `uv` in disposable homes with spaces in their paths. It checks an offline wheel, a standalone zipapp with no site packages, dry run, installation and removal, a shadow module and a symbol server launched outside the project. With `--full` it installs the optional counter from binary wheels and runs the real MCP demo. This may download the requested Python versions, dependencies and first-use token tables.

Review all eleven portrait slides, both brief pages and the three-page summary after rendering. Inspect `docs/summary/cover.png` and its mobile layout as well. The HTML report itself has no dependency on Node or a PDF renderer. The release script verifies the wheel inventory and emits checksums alongside the local archives. It does not upload anything.

## Measurement limits

- The server reports prompt, cached and completion tokens, and prefill and generation time. Counts include in-band instructions, all repeated context and format retries. Grammar bytes are stored separately. The model stays resident. Two warm-ups precede each run.
- Time starts before each task's first prompt is built and ends after its checks. Model load, tokenizer startup, offline fixture generation and disk logging are excluded. Local request transfer and grammar construction are included. A local tool lookup, in-memory patch or synthetic test can be much cheaper than a real tool.
- Temperature zero and a fixed seed improve repeatability. Cache state, backend versions, hardware contention and generation differences can still change results. The machine was heavily loaded. Reversed ordering and intervals reduce some uncertainty. They do not isolate the GPU or guarantee a specific latency.
- The task sets are hand-designed. Repeating a case in both orders measures sensitivity to execution order. It does not create two independent examples. Results on nominally held-out cases remain specific to their families. There is no correction for exploring several formats and subgroups.
- `results/instruction-pilot.jsonl` and `results/menu-pilot.jsonl` record early prompt development separately. They do not contribute to scored totals. No hidden reasoning is collected.
