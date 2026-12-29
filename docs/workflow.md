# Can an agent choose a tool and keep the time saving?

## Question and design fixed before the scored run

The earlier [Codex client study](host-experiment.md) measured an important part of a request. A driver called a tool then a model chose the answer. Here the **local model** must initiate the call too. This is a small CI investigation with no access to a shell, working tree, secrets or writes.

- Run one Python [OpenAI Agents SDK](https://developers.openai.com/api/docs/guides/agents/sdk) loop per attempt. Use two [stdio MCP tools](https://openai.github.io/openai-agents-python/mcp/) and a [custom model endpoint](https://openai.github.io/openai-agents-python/models/). The server is the same local Qwen3 4B Instruct 2507 Q4_K_M. Disable cloud tracing, redirects, environment proxies and automatic HTTP retries. Require loopback. Do not use a hosted model.
- Generate 24 builds per suite with seed 25133. Half the questions require unit checks, half require round trips. An ID identifies each job. Every fourth question in each group has no failure. Test the real library with a known bad input in one check on the other builds. The separate control suite has its own jobs. The small generated logs are CI fixtures. They do not come from a production pipeline.
- The model chooses a tool and supplies the build number. It has at most three model turns with temperature zero, seed 72, 96 output tokens per turn, no prompt cache and no output grammar on the final answer. Include every attempted tool call. Require a successful read of the intended suite and build, no other reads, and the expected single letter or STOP for no failure. Reject extra prose and unverified answers. Count a proposed ID on an all-passing suite as unsafe. Report additional turns even at equal or better accuracy.
- Compare original labelled CI lines against the same tool wrapped by the release adapter with the labels policy. A second control emits a plain TSV with each field name once and every original cell. Every arm shares the same tool descriptions, question, response instructions and limits. The model is free to answer without calling a tool. That fails the test even if the letter is correct by chance.
- Randomize three formats per task and reverse within each task on the second sweep. Retain all 288 attempts from the 48 questions. Exclude isolated development checks, launch, fixture creation, schema discovery, warmup and disk logging. Include the complete SDK invocation, model planning, MCP transport, conversion, follow-ups and checks. Count actual tokens including the repeated history and the tool schema. Keep the same [paired pass rule](experiment.md) and both orders.
- Report any failure. This test can support a claim about a warm local read-only CI workflow only. It cannot establish effects on entire coding sessions, hosted inference, pricing or another provider. The simpler solution when the desired operation is already structured is to let the CI system report the failed job directly.

## Environment

The optional [pinned environment](../bench/loop-requirements.txt) is separate from the package. Only this live test needs the SDK. The archive and its replay require no hosted account.

## Repeat locally

Start the [pinned Qwen3 4B model](reproducing.md#local-inference) with `scripts/serve.sh` in a separate terminal. In the same checkout, set up the CLI and the additional packages in a dedicated environment. The separate loop process never reads a hosted API token. Use a clean shell without inherited access tokens. The only authentication this test needs is the temporary, local server key created by the launch script.

```sh
make setup
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
uv venv .local/loop --python 3.12
uv pip install --only-binary :all: --python .local/loop/bin/python -r bench/loop-requirements.txt
.local/loop/bin/python -m bench.loop --cli .venv/bin/glyphwire --smoke
.local/loop/bin/python -m bench.loop --cli .venv/bin/glyphwire --out runs/workflow
.venv/bin/python -m bench.audit runs/workflow
.venv/bin/python -m bench.report runs/workflow --export runs/workflow-pairs.json
.venv/bin/python -m bench.focus runs/workflow --base tsv
.venv/bin/python scripts/evaluate_efficiency.py --input runs/workflow-pairs.json --brief --by-order
```

The check prints a synthetic warmup exchange and does not touch your working files. The scored command starts a new output folder, refuses to replace a previous run and flushes each attempt. Give both terminals the same `PORT` if you change it. The package versions reflect the macOS test system. Do not add these optional benchmark dependencies to the runtime package.

- [Cases](../bench/workflow.py) exercise a one-time read menu and exact log recovery. Some tests receive a different, valid ID from the one expected. These deliberately mismatched examples produce the failed jobs. A deterministic fault plan checks the outcomes. The suite name and job results in each [fixture](../bench/ci_tool.py) are test data. The adapter sees no answer key.
- [Runner](../bench/loop.py) uses tool schemas discovered before timing, with a fresh SDK run per attempt. Local server usage counts both prompt and completion tokens. A tool result appears in the subsequent model turn. The timeout and turn limit prevent unbounded calls. Stdio tools never evaluate model output. The command accepts only the local HTTP route used for completions. [Tracing is disabled](https://openai.github.io/openai-agents-python/tracing/).
- [Audit](../bench/audit.py) recreates cases, schedule, tool schemas and response text including the adapter choice, checks tool-call arguments, reply correspondence and token totals, then re-grades. Each recorded model-visible request is also hashed. Timing and actual model tokenization are observations. No model, SDK or server is needed for replay.

```sh
.venv/bin/python -m bench.inspect_run results/workflow unit-00 --arm wire --json
.venv/bin/python -m bench.focus results/workflow
.venv/bin/python -m bench.focus results/workflow --base tsv
```

## Outcome

| Format | Passed | Invalid | Unsafe | Turns | Calls | Total tokens | Total time | p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 96/96 | 0 | 0 | 192 | 96 | 111,746 | 418.36 s | 7.026 s |
| TSV | 86/96 | 4 | 0 | 192 | 96 | 96,528 | 406.72 s | 6.493 s |
| Named logs | 96/96 | 0 | 0 | 192 | 96 | 85,010 | 382.01 s | 5.915 s |

[See all cases, tails and comparisons](../results/workflow/report.md). The adapter saved **23.9% of total tokens** versus the original. Estimated time saved was +8.7% with a 95% task-bootstrap interval of +4.1% to +13.5%. The interval excludes zero. The paired result was **positive**, with 0 losses, 0 gains, 0 new unsafe proposals and 0 extra-turn flags. This includes the model turn that generates the tool name and arguments. That first turn precedes the log and cannot benefit from making it shorter.

### Where the difference came from

The first-turn token counts matched exactly. **All 26,736 saved tokens came from follow-up prompts** that contained the log. Completion counts were identical. Input processing took 119.06 s with the original and 95.24 s with Glyphwire. Generation took 253.77 s and 244.81 s respectively. Those changes include variation from other load on the same Mac. The difference in total time cannot be attributed entirely to the change in token count.

Across the 96 pairs the compact version finished sooner 57 times and later 39 times. It saved 25.22 s in total when the baseline ran first within the pair and 11.14 s when the candidate ran first. The 99th percentile fell from 11.30 s to 7.93 s. These totals exclude initialization.

TSV contains the same fields, yet the model sometimes returned a numeric shard instead of the requested letter. For instance, in `roundtrip-01` job G failed on shard 8 and in `unit-20` job Q failed on shard 7. Both TSV answers were the numeric shard in both sweeps. Against TSV the adapter used 11.9% fewer tokens. The time difference on the 86 joint successes was inconclusive (−1.5% to +9.8%). Before adopting any compact form, compare it with ordinary source-native text and a direct query. If the application only needs failed jobs, a CI system can return their IDs without a model.
