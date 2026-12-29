# Native CLI timing protocol

This companion study tests a released adapter in a cold client. The main 29-study archive remains fixed. The host is Claude Code 2.1.358 in bare mode and the inference engine is a local Qwen3 4B Instruct 2507 Q4_K_M on llama.cpp b13368. No hosted model, paid request, cloud credentials or real project data are involved. The test supplies one read-only MCP tool, disables built-in tools and permits only that synthetic read. It does not grant file, shell or edit access.

## Question and comparisons

Can the installed filter reduce the time to propose a valid, narrowly bounded Python repair? The primary comparison is `raw` → `labels`. Both have exactly the same task prompt and submit a comparison operator or `STOP`. The client process and the tool server start fresh for every attempt. The local inference server stays warm with one slot, 8,192 context tokens, no prompt caching, seed 72, temperature zero, up to 128 generated tokens per request and three model turns per task.

| Arm | Tool delivery | Requested reply for a repair |
|---|---|---|
| `raw` | Direct MCP, original test log | Comparison operator |
| `tsv` | Direct MCP, same fields and values in a tab-separated table | Comparison operator |
| `labels` | Glyphwire 0.2.1 MCP wrapper, reversible `labels` | Comparison operator |
| `code` | Same reversible log | Two letters from GT, GE, LT, LE |
| `line` | Same reversible log | Complete unindented return statement |

All arms use `STOP` for a correct function. Secondary contrasts are TSV → labels, line → labels, line → code and labels → code. They test a simple source-side control and whether giving the model a smaller answer vocabulary helps once the tool data has been compacted. Report each separately, without choosing a winner across hypotheses. Show the primary split by 24 versus 48 tests as descriptive context only.

## Cases and order

Use `bench/native.py`, seed 620113, with case digest `123fd72c1fe9d302bfca2bff51685a0cfb45d050e9d9db0a1c5af4eb4fd6ac01`. There are 32 distinct Python predicates, each with a unique integer threshold and test set. All 16 combinations of starting and intended operator appear once at each size. Each test set contains the threshold, its two neighbors and additional shuffled values. Eight functions already pass. The client sees the source, the allowable edit and a request to call the checks tool. It receives neither the target operator nor a suggested answer. One preflight case from seed 4401 tests connectivity in every format and never counts toward the result. A preflight showed that a two-letter reply can be wrong even when the familiar operator works.

Run two sweeps. Shuffle tasks and formats in complete task blocks. Reverse the format order within each task on the second sweep. Keep all 320 attempts, including misses, malformed replies, extra calls and timeouts of the turn budget. Do not stop early for significance. A transport failure or counter mismatch invalidates the incomplete timing run. Retain and describe any interruption before restarting. Do not use a subset for a headline.

## Scoring and measurements

* To pass, a client must call exactly one tool with the expected name, empty arguments and matched ID. The next model request must contain the exact expected tool result. The local relay checks this in memory. An unexpected packet, failure to deliver it, or a missing call fails the trial.
* Compare the stripped final answer with the declared vocabulary. Every change has a fixed variable and integer. A typed edit slot checks the original source and the proposed return expression. A truth table defines the target independently. Verify a proposed change over every integer from −128 through 1,024, including all boundaries. No generated code is executed or written to a project. A valid edit on a passing function counts as an unnecessary proposal.
* Record elapsed time from subprocess launch through exit, including CLI startup, MCP launch, conversion, local relay, inference and shutdown. Fixture generation, project setup, initial settings generation, preflight and grading are outside the timer. Server timings and the CLI duration are diagnostics only. The relay buffers each response before delivery in every arm. It removes device metadata and fixes generation settings without rewriting user, system or tool content.
* Count actual input and generated tokens over all model requests. Cross-check request usage with llama.cpp timings and the CLI totals. Track turns even on equal or improved accuracy. Save packet and task hashes, numeric counters and allowlisted answers. Store only a digest for an unrecognized reply. Do not publish client prompts, credentials, home directories, raw streams or model deliberation.
* Use `bench.stats.compare` and `scripts/evaluate_efficiency.py`. Report lost and gained passes, extra turns at equal or better accuracy, new unnecessary proposals, p50/p95/p99 latency, total tokens and elapsed time over all pairs and joint successes. Resample whole tasks with both orders together, 4,000 times with seed 821. Report percentile 95% intervals for the relative change in summed elapsed time. Tail percentiles with 64 attempts can reflect a single observation.
* A positive comparison requires zero lost passes, zero new unnecessary proposals and zero extra turns at equal or better accuracy. Tokens and time must both fall on all attempts and on joint successes, with both lower timing bounds above zero. Flag failures even if averages improve. Effect sizes are conditional on this workload, model and machine.

## Reproduction

Start from the [pinned setup](reproducing.md), install the [0.2.1 CLI with its tokenizer](https://github.com/dmoliveira/glyphwire/blob/v0.2.1/docs/install.md) and install Claude Code 2.1.358. Run each block in a separate terminal at the repository root. The public model download is approximately 2.5 GB. The benchmark communicates with the model only on loopback.

```sh
MODEL="$(scripts/fetch-model.sh instruct)" scripts/serve.sh --temp 0 --seed 72 --metrics --jinja --predict 128 --log-disable
```

```sh
make setup
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
.venv/bin/python -m bench.native_run --smoke
.venv/bin/python -m bench.native_run --out runs/native-cli
```

Use `--cli /absolute/path/to/glyphwire` and `--claude /absolute/path/to/claude` if needed. Keep the port for this test only. A successful smoke test establishes transport. It need not answer every case correctly.

The [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference) describes the client modes. The [gateway guide](https://code.claude.com/docs/en/llm-gateway) covers the custom base URL. The [llama.cpp server reference](https://github.com/ggml-org/llama.cpp/blob/7b923e60a/tools/server/README.md) covers local Messages support.
