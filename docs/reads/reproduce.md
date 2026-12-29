# Reproduce the verified read studies

[Interactive report](https://dmoliveira.github.io/glyphwire/reads/) · [Integration guide](README.md) · [Scoring rules and papers](../read-protocol.md) · [All observations](../../results/reads/) · [Earlier experiments](../summary/README.md)

The smallest useful test runs without a model. These commands assume the working directory is the repository root and a POSIX shell.

```sh
git clone --branch v0.4.0 https://github.com/dmoliveira/glyphwire.git
cd glyphwire
make reads-quick PYTHON=python3
```

Use Python 3.11 or later and a local Git executable. The quick check creates an isolated example repository in a temporary directory. It does not touch personal agent configuration or run inference.

## Replay every published decision

```sh
make setup
. .venv/bin/activate
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
make reads-verify PYTHON=python
python -m bench.read_git --live
```

`make setup` uses uv and the locked dependencies. The tokenizers may download their vocabulary on first use. The replay regenerates the independent oracle, deliberate faults, phrase experiments and real Ruff output. It verifies the model observations against the exact task order, prompts, recorded scores and cost accounting. The last command checks path metadata against the full local Git history. Omit it for shallow clones. No weights or provider credentials are needed for replay. The archive keeps observed timings. A replay cannot reproduce the original wall clock, call a client on your behalf or establish independent replication.

| Stage | Unit | Evidence to inspect |
|---|---|---|
| Scope agreement | 12,000 generated tables, 493,934 interpretations | [Cases and oracle](../../bench/read_cases.py) · [results](../../results/reads/registered.json) |
| Inventory then content | Two sets of 1,200 generated histories with paired variants | [Inventory](../../results/reads/inventory.json) · [reference](../../results/reads/receipts.json) |
| Tool controls | 48 earlier lookups and 24 real Ruff outputs on synthetic files | [Status and token totals](../../results/reads/tools.json) |
| Language routing | Two local models, each with 499 calibration examples, 600 requests in two orders and 80 deliberate challenges | [SmolLM2](../../results/reads/smol/report.json) · [Qwen](../../results/reads/coder/report.json) |
| Approved forms | 7,500 familiar, 7,500 mixed and 80 deliberate challenges | [Phrase counts and adjusted limits](../../results/reads/vocabulary.json) |
| Codex MCP | 48 previous and 400 fresh cases × two orders × four paths | [3,584 observations](../../results/reads/pairs/observations.jsonl) · [scores](../../results/reads/pairs/report.json) |
| Git | 64 adjacent committed changes in this project, four questions each | [First prototype](../../results/reads/git-pilot.json) · [literal paths](../../results/reads/git-names.json) · [indexed](../../results/reads/git.json) |
| Delivery | Six installed CLIs plus a second Copilot configuration, three cases each | [21 receipts](../../results/reads/clients.jsonl) |

### The last copy

The host supplied an exact predicate and a complete table. A real Codex CLI 0.180.0 app-server invoked MCP tools on behalf of the benchmark. Qwen2.5 Coder 1.5B Instruct Q4, served locally, read either the table or the verified tool answer and generated a final ID. An independent host path used the original typed lookup on the table. Another verified the inventory and source before transport and directly returned the result. The model did not select the tool. The task was synthetic. There were 307 present answers and 93 real absences in the fresh set.

| Fresh first pass | Correct | Wrong | Deferred | One-sided 95% upper error among replies |
|---|---:|---:|---:|---:|
| Full table → model | 180 | 220 | 0 | 59.179% |
| Verified → model | 399 | 1 | 0 | 1.180% |
| Verified → model → compare | 399 | 0 | 1 | 0.748% |
| Full table → local lookup | 400 | 0 | 0 | 0.746% |
| Verified → direct display | 400 | 0 | 0 | 0.746% |

The third row replays the second. The [reply check](../../examples/verified_reply.py) agrees with the predeclared equality test on every verified model attempt in both cohorts. On `fresh-144` the tool returned `N` and the model returned `STOP` in both orders. A refusal to release that reply is one unanswered case. Giving the verified result directly avoids this copy step. All limits in this table are exploratory per-policy bounds for first-pass draws from the specified generator. Repeating the order doubles the observations used for timing only.

| Same model, same local machine | Pairs | Correct before → after | Total tokens before → after | Seconds before → after | Time saved, 95% interval |
|---|---:|---:|---:|---:|---:|
| Fresh, both orders | 800 | 360 → 798 | 609,238 → 106,400 | 406.26 → 172.44 | 57.6% [55.1%, 59.8%] |
| Fresh, both correct | 358 | 358 → 358 | 290,030 → 47,622 | 197.62 → 77.26 | 60.9% [57.4%, 64.0%] |
| Earlier inputs, both orders | 96 | 46 → 96 | 74,256 → 12,690 | 36.62 → 16.68 | 54.5% [50.0%, 58.6%] |

Both sweeps of the fresh model comparison gained 440 successes in total and lost two. There were zero new unsafe proposals and zero extra turns at equal or better accuracy. The **fresh comparison failed the no-loss rule**. The old 48 cases passed under this study's instruction. Their earlier score of 42/96 used a different comparison and prompt. Do not combine them. Timing includes the tool, transport and generation. The paired intervals use 4,000 bootstrap draws clustered by case. The [timing CSV](read-speed.csv) includes p50, p95, p99 and failure flags. See [paired checks](../../bench/stats.py) and [efficiency evaluator](../../scripts/evaluate_efficiency.py).

| Fresh direct path, both orders | Correct | Model calls | Total time | Median | p95 | p99 | Tool content bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full table and local lookup | 800 | 0 | 9.52 s | 4.73 ms | 39.61 ms | 96.99 ms | 1,717,736 |
| Verify near source and display | 800 | 0 | 9.24 s | 5.52 ms | 37.73 ms | 69.17 ms | 22,754 |

The [direct-path CSV](read-direct.csv) includes bytes, elapsed time and percentiles. The direct time change was 3.0% with a 95% interval from −12.9% to +15.4%. The median rose. There was **no clear direct speed advantage**. If the application already has a typed lookup, the main reason to consider verification is correctness under unreliable delivery. Producer setup was 0.86 s for both cohorts together. Client and server startup took 1.31 s and warm-up took 1.31 s separately. The machine was shared. Neither hosted inference nor billing was measured.

### Coverage is part of the result

| Setting | Right | Wrong | Held | Right / answerable |
|---|---:|---:|---:|---:|
| SmolLM2, highest-scoring word | 398 | 26 | 176 | 398 / 447 |
| SmolLM2, calibrated set | 246 | 0 | 354 | 246 / 447 |
| Qwen, highest-scoring word | 421 | 11 | 168 | 421 / 447 |
| Qwen, calibrated set | 357 | 5 | 238 | 357 / 447 |
| Approved phrases, familiar | 5,690 | 0 | 1,810 | 5,690 / 5,690 |
| Approved phrases, mixed | 2,829 | 0 | 4,671 | 2,829 / 3,376 |
| Approved phrases, hand-written | 0 | 0 | 80 | 0 / 32 |

Calibration failed the two-part target on both models. SmolLM2's upper limit was 1.21% and useful coverage fell to 55.0%. Qwen's upper limit was 2.88%. The 80 hand-written challenges induced 17 and 25 wrong replies respectively. The full-data control was also weak. For example, on the first pass SmolLM2 correctly answered zero of 600 with JSON and one with reversible rows, so a speed ratio for common successes cannot be estimated. All three speed comparisons failed on each model. The [decision CSV](read-results.csv) contains the controls and reverse order.

The approved phrase follow-up used the 499 labeled examples to form 44 descriptions × seven host-approved frames. Literal reuse of whole question bodies returned 2,525 correct mixed answers. Recombination added 304 without observed errors. It declined all 547 answerable requests with unfamiliar phrasing. The one-sided adjusted risk ceilings were 0.077% and 0.155%. The useful coverage floors were 99.923% and 82.324%. These four bounds use a joint 95% confidence level **only for the two controlled generators with a fixed vocabulary**. See [the assumptions](../read-protocol.md). They say nothing about arbitrary requests.

### Source checks and their limits

The inventory check held 9,600 faulty variants. On fresh histories the independent content reference held all 12,000 detectable changes and accepted 4,800 equivalent presentations. It also accepted all 2,400 deliberately false originals. A reference establishes consistency with a previous value. Its producer and the original question still have to be trusted. The [fault CSV](read-integrity.csv) includes group totals and overlapping per-fault breakdowns. Do not sum both.

The Git prototype first held all 256 requests because a single menu cannot return both counts and sets. Separate menus answered 206 correctly. Literal names still excluded four comparisons involving dotfiles. A host-owned path index returned 219 correct answers with zero wrong and 37 necessary holds. Every altered delivery was rejected, four variants per comparison. We tested the correction on the same history plus separate temporary repository tests for hidden names, spaces and Unicode. This is deterministic regression coverage. [Git CSV](read-git.csv)

### Frozen test on three other projects

The [frozen reader](https://github.com/dmoliveira/glyphwire/blob/a8c936f/examples/verified_git.py) and [test plan](https://github.com/dmoliveira/glyphwire/blob/8d7f509/docs/read-protocol.md#three-unrelated-histories-frozen-before-collecting-change-data) predate collection. We used 100 first-parent comparisons ending at each release. A project needed no wrong releases, no accepted alterations and at least 95% useful coverage. No project code was checked out or executed. Only [aggregate counts, revision IDs and evaluator identities](../../results/reads/external.json) were retained.

| Public history | Changed paths across commits | Right, literal names | Right, indexed | Nonempty among right | Wrong | Held | Alterations held |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Requests v2.32.5](https://github.com/psf/requests/releases/tag/v2.32.5) | 269 | 214 | 398 | 161 | 0 | 2 | 400 / 400 |
| [Flask 3.1.2](https://github.com/pallets/flask/releases/tag/3.1.2) | 431 | 246 | 398 | 154 | 0 | 2 | 400 / 400 |
| [pytest 8.4.2](https://github.com/pytest-dev/pytest/releases/tag/8.4.2) | 369 | 326 | 398 | 149 | 0 | 2 | 400 / 400 |

The matching 398/400 scores have an explanation. Each history had two comparisons where modified Python files alone gave a different list than all changed Python paths. A separate [Git diff control](../../bench/read_external_check.py) confirmed the number of those comparisons and every per-question nonempty count. Both the original collection and the control reproduced on macOS with Git 2.98.0 and Debian 13 with Git 2.47.3 on the same physical computer.

Of 1,194 correct results, 464 were nonempty or positive and 730 were empty lists or zero counts. The count of changed paths was positive on all 300 comparisons. The `tests/` question intentionally checks only a literal directory name. It gave an empty list on every pytest comparison. This is a useful reminder to verify the **question** before trusting an answer. The [CSV](read-projects.csv) gives the counts per repository and policy. These are dependent observations on selected histories. There is no field error estimate.

The default replay checks the metadata offline. To retrieve the pinned public Git histories and recompute the decisions and their control, run both commands. Each uses fresh temporary [bare, filtered Git clones](https://git-scm.com/docs/git-clone) and needs network access. No model weights or credentials are needed.

```sh
python -m bench.read_external --fetch
python -m bench.read_external_check --fetch
```

### Timing audit

A release test found that a rounding allowance could let a synthetic zero-duration record pass for a tool call under a microsecond. The [replay check](../../bench/read_paired_report.py) now rejects nonpositive clocks, uses the recorded nanoseconds for direct reads and allows half a microsecond per rounded model clock. The [regression test](../../tests/test_read_experiments.py) covers the fast case. All 3,584 recorded observations passed the stricter check. No reported number changed.

## Repeat fresh inference

Use an isolated test environment. Install llama.cpp with `llama-server`, make the target model available under its license, and install the Codex CLI separately for the paired test. The recorded run used an Apple M5 Pro on macOS 26.4.1, llama.cpp `b13368-7b923e60a`, Python 3.12 and one loopback slot. Keep a fixed build for comparisons. The [download helper](../../scripts/fetch-model.sh) pins model revisions and checksums. Model weights are excluded from the repository.

In one terminal, from the root of the checkout, start SmolLM2. Stop it with Ctrl+C after completing the matching runs in the next block, then repeat with `coder` in place of `smol`.

```sh
export MODEL="$(scripts/fetch-model.sh smol)"
PORT=18879 scripts/serve.sh --temp 0 --seed 72 --metrics --jinja --predict 16 --log-disable --threads 2 --threads-batch 3
```

In a second terminal in the same checkout, run the corresponding line when the server is ready. The last two lines use the same Qwen server.

```sh
. .venv/bin/activate
export PORT=18879 TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m bench.read_collect smol --out runs/replica
python -m bench.read_collect coder --out runs/replica
python -m bench.read_collect pairs --out runs/replica
```

Each routing experiment uses 4,179 calls. The paired trial makes 1,792 planned model decisions and the same number of direct reads, plus setup probes. A generated grammar can require retries. Use a new directory per replication. Add `--resume` only for an interrupted run. The wrapper checks the model identity and replays the resulting records. Different machines and server builds can change scores and timings.

During development both model startups hit a stale idle connection between model verification and the first alphabet check. Both stopped before calibration. The collection wrapper now opens a fresh connection for the alphabet. In early client checks the Codex background marketplace refresh could outlive temporary-home cleanup. We limited Git protocols in the isolated client and reran the smoke checks. The recorded paired session completed without an interrupted scored call. All retained errors contribute to the scores.

## Test installed clients

Use the client setup in the [delivery guide](../delivery.md). These probes call actual client programs in temporary projects with a scripted local responder. They make no paid model calls. Pass a subset of the clients if needed. Use a fresh output path for a retest.

```sh
. .venv/bin/activate
python -m bench.read_delivery --cli "$PWD/.venv/bin/glyphwire" --out runs/check-reads.jsonl codex claude dsh gemini opencode copilot copilot-only
```

The first Codex smoke check assumed the entire request contained only the answer text. Codex supplied a separate text block. The corrected test requires one exact answer and no source marker. OpenCode issued an auxiliary request. The second Copilot configuration restricts the available tools. These tests check delivery. They cannot certify a model’s choice of tool, an editor UI, a desktop app or an autonomous workflow.

### Check or rebuild the report

```sh
npm install --prefix .local/read-tools --no-audit --no-fund @modelcontextprotocol/sdk@1.32.3 playwright@1.66.1
export NODE_PATH="$PWD/.local/read-tools/node_modules"
node scripts/check-read-sdk.cjs "$PWD/.venv/bin/glyphwire"
.local/read-tools/node_modules/.bin/playwright install chromium firefox webkit
python -m bench.read_page --check
node scripts/check-reads.cjs --all
```

To regenerate the report, run `python -m bench.read_page`, then `node scripts/render-reads.cjs`. Run the browser checks again. The HTML embeds all chart data and the D3 subset. Rendering uses local fonts. PDF byte hashes can change with browser version, fonts and creation time. Directly compare the release checksums for downloaded files.
