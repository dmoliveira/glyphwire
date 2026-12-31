# Does a shorter test log speed up a fix?

**Both models repaired every issue. A lossless summary cut total tokens by 30.0%, yet uncached input grew 14.1% and total time grew 2.4%.** Only seven of 16 paired repairs were faster. We would keep this format experimental.

[Share card](card.png) · [PDF](card.pdf) · [Balanced follow-up](../paths/) · [Interactive D3 report](index.html) · [Study plan](PROTOCOL.md) · [Primary observations](trials.jsonl) · [Follow-up observations](pilot.jsonl) · [Paired metrics](summary.json) · [Source](../../bench/agents)

![Full and compact logs compared on SQL repairs](preview.png)

Download the HTML and open it locally. Switch **Measure** from total tokens to uncached input, then to total seconds. In **Inspect a repair**, pick Luna and Daily. Notice the request to read `daily` before the agent discovers `reports/daily.sql`.

## What changed

In the [previous experiment](../repair/), agents chose an operator from a fixed list. Here they received an issue with no file name. In an isolated Codex session each model could list files, inspect SQL, replace any report with a query it wrote and run the public suite. We required reproduction before editing and a final passing test run. The model chose the tool sequence.

Each workspace contained a schema and eight SQLite reports. Every issue started with one broken report. The tasks covered counting zero-order customers, repeated purchases on one day, top spenders, duplicate amounts, latest orders, prospects, regional counts and running balances. Each test run used four small synthetic databases and a separate Python oracle. The grader used twelve more databases that the agent could never query. It compared column names, types and ordered rows for all eight reports. Every starting bug failed on both suites.

The **full** tool returned 32 JSON records. The **compact** tool named the four fixtures and eight reports once, kept each failure verbatim and marked all other pairs passed. We replayed all 64 primary test calls through an independent encoder and checked that decoding restored the original JSON exactly. On o200k_base the test text fell from 31,300 to 9,580 tokens, a 69.4% reduction. The whole session includes much more than the test log.

## Primary comparison

Each row sums eight fresh sessions. All passed all 32 public and 96 withheld checks per session. This gives 32 verified runs on eight distinct issues. Seven reports per issue began correct. The withheld checks include regression checks on those reports.

| Model | Test output | Total tokens | Cached input | Uncached input | Output | Requests | Tool calls | Seconds | p95 seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GPT-6 Luna | Full | 53,643 | 21,300 | 30,933 | 1,410 | 52 | 44 | 103.02 | 19.90 |
| GPT-6 Luna | Compact | 38,626 | 0 | 37,187 | 1,439 | 55 | 47 | 100.54 | 15.82 |
| GPT-6.1 Terra | Full | 50,673 | 18,741 | 30,693 | 1,239 | 50 | 42 | 87.91 | 13.56 |
| GPT-6.1 Terra | Compact | 34,359 | 0 | 33,139 | 1,220 | 50 | 42 | 95.05 | 13.57 |

| Compact vs full | Tokens saved | Uncached input change | Time saved | 95% interval for time saved | Faster | Extra requests at equal accuracy |
|---|---:|---:|---:|---:|---:|---:|
| Luna | 28.0% | +20.2% | 2.4% | −12.3% to 14.9% | 4/8 | 4 pairs |
| Terra | 32.2% | +8.0% | −8.1% | −23.0% to 3.3% | 3/8 | 0 pairs |

**Why the reversal?** Across the full sessions, the provider reported 40,041 tokens read from cache. Compact sessions reported zero. Removing 31,331 total tokens therefore still left more uncached input. The counters establish the difference in reuse. They cannot establish the provider's cache policy, the cost on a particular plan or how much of the timing difference came from caching.

Luna tried an invalid path in four compact sessions, Daily, Ledger, Prospects and Recency. Each took one extra request. One fewer request on Activity offset one of these in the total. Terra made no invalid path requests. Neither model cleared the [predefined adoption criteria](PROTOCOL.md). Both timing intervals cross zero.

## Exploratory follow-up · Put the failing file beside the error

We attached the exact current path and source of each failing report once to the compact log. The models still wrote their own fixes. Both passed every issue again. This time all 16 sessions used valid file paths.

| With source | Correct | Total tokens | Uncached input | Requests | Seconds | Tokens saved vs full | Time saved vs full | Faster vs full |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Luna | 8/8 | 30,841 | 29,588 | 44 | 79.72 | 42.5% | 22.6% | 7/8 |
| Terra | 8/8 | 30,591 | 29,464 | 44 | 78.15 | 39.6% | 11.1% | 7/8 |

The follow-up used **41.1% fewer total tokens, 4.2% less uncached input and 17.3% less elapsed time** than the full logs. Against the compact grid alone, it used 15.8% fewer total tokens and 19.3% less time. It needed 88 model requests, down from 102 with the full logs and 105 with the compact grid. No paired repair required an extra request.

These are observations on reused issues. We chose the format after seeing the path errors and ran it last in every comparison. Service load and order could affect timing. The per-model 95% intervals for time saved against full logs were 8.2% to 38.3% and 0.7% to 21.9%. Resampling tasks cannot correct order bias. The pilot does not qualify for rollout.

**What did the agents use?** Calls to list files fell from 16 in each original format to four with source. Both models reopened the exact SQL they had just received in all 16 sessions. The instruction to inspect the file may have encouraged that. A path alone may be enough to save navigation. In an offline replay, adding only a list of failing paths to the compact payload cost 168 extra o200k_base tokens across those sessions. Adding paths and SQL cost 750. We did not measure model behavior with paths alone.

[The follow-up](../paths/) compares paths alone, paths with source and full logs in rotated order on fresh projects. Keep the same correctness and extra-request checks, and track uncached input separately. Send source only when the caller already has permission to read it.

## How to reproduce

From the research branch with Python 3.12 and uv, use the following to verify the recorded data without calling a model. The first tokenizer load may need network access.

```sh
make setup
.venv/bin/python -m unittest discover -s tests -p test_agent_repairs.py
.venv/bin/python -m bench.agents.report --pilot results/agents/pilot.jsonl \
  --html runs-replay.html > runs-replay.json
cmp runs-replay.json results/agents/summary.json
cmp runs-replay.html results/agents/index.html
```

The verifier checks the archive hashes, schedule, tool response hashes and repair results. It recomputes the summaries from reported token and timing counters. Replaying cannot reproduce provider latency or independently validate those counters. The archive omits credentials, thread IDs, model reasoning and final prose. It retains tool names, arguments, result hashes, elapsed seconds and usage counters.

To collect new observations, use an authenticated Codex CLI with access to both model IDs. Live runs use account quota. Choose fresh output paths. A rerun of the collector resumes an existing schedule prefix.

```sh
mkdir -p runs/new
.venv/bin/python -m bench.agents.study runs/new/trials.jsonl
.venv/bin/python -m bench.agents.study --pilot runs/new/pilot.jsonl
.venv/bin/python -m bench.agents.report runs/new/trials.jsonl \
  --pilot runs/new/pilot.jsonl --html runs/new/index.html > runs/new/summary.json
```

Codex CLI 0.180.0 ran with low effort, ephemeral threads, four isolated tools and model fallback disabled. Only the file map and in-memory SQLite databases were available to the models. The harness checks query size, SQLite operations, functions and work limits. No shell or operating-system file tool was offered. Use this as a controlled benchmark, never as a general sandbox for untrusted code.

Each model saw four pairs in each order, reversed across models. Each arm ran once per issue. Time covers turn submission to completion including tool work, excluding thread setup and withheld grading. One request is one provider usage step. We used [the matched evaluator](../../scripts/evaluate_efficiency.py) and 4,000 paired bootstrap samples of eight issues per model. For eight observations the nearest-rank p95 equals the maximum. These short, single-file tasks cannot establish reliability on larger codebases or other models. The protocol concerns visible tool responses. It makes no claims about internal model reasoning.

## Trying the codec

[The experimental adapter](../../bench/agents/grid.py) takes the expected fixture and report lists from the test runner. It accepts a complete, ordered grid only. Its optional `choose` function preserves the original text when the JSON fails a byte-for-byte round trip or a supplied tokenizer shows no savings. Never infer a pass from an absent row in partial, interrupted, skipped or filtered test output. In the live study the runner built the complete grid directly. The fallback adapter was tested offline.
