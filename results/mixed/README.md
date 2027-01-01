# 10 · One less round trip

[Offline D3 explorer](https://raw.githubusercontent.com/dmoliveira/glyphwire/research/mixed-repairs/results/mixed/index.html) · [Ten studies](glyphwire-studies.pdf) · [Protocol](PROTOCOL.md) · [Primary trials](trials.jsonl) · [Controls](controls.jsonl) · [Metrics](summary.json)

**The cheapest path used ordinary keyword names.** Supplying the failure report upfront removed one model request per repair. We tested whether two additional steps helped, resolving unique cases locally and asking the agent to choose A or B for the rest.

| Path | Passed first try | Requests | Uncached input | Output | Total tokens | Elapsed |
|---|---:|---:|---:|---:|---:|---:|
| Inspect first | 8/8 | 24 | 7,465 | 362 | 7,827 | 38.41 s |
| Report upfront | 8/8 | 16 | 5,080 | 229 | 5,309 | 31.57 s |
| Local + names | 8/8 | 16 | 4,630 | 215 | **4,845** | 32.55 s |
| Local + A/B | 8/8 | 16 | 4,772 | 220 | 4,992 | **22.22 s** |

## Primary experiment

Four small synthetic Python tasks each contain two independent broken calls. For example, a delivery task needs a weight keyword and a time unit. The host knows the requested repair class. Each model can only select approved labels. The harness compiles and executes the fixed fixture functions in memory with three input values, checks the expected tuples, rolls back unsuccessful edits and reruns all tests at the end. This measures a complete bounded repair. It omits repository exploration, arbitrary patch generation and natural-language routing.

| Inspect first → local + A/B | Tokens | Elapsed | First-pass losses | Extra requests at equal or better accuracy |
|---|---:|---:|---:|---:|
| GPT-6 Luna | 3,937 → 2,508 | 22.11 → 11.56 s | 0 | 0 |
| GPT-6.1 Terra | 3,890 → 2,484 | 16.30 → 10.67 s | 0 | 0 |

The combined approach used **36.2% fewer tokens and 42.1% less wall time**. All eight pairs were faster. Time includes preparation, thread setup, model calls, edits, validation and retries. The shared server startup is excluded. No live retry was needed. The matched evaluator found no extra requests or accuracy losses. The primary result met the criteria for a larger pilot.

## Which change helped?

The two middle rows were added as a second batch after the primary run started. Each batch balances order within model. One run per cell leaves timing sensitive to service conditions. Comparisons across batches are exploratory.

- **Report upfront** used 32.2% fewer tokens than inspecting first. It provided the same evidence and omitted the inspection tool and its schema.
- **Local + names** used another 8.7% fewer tokens than upfront alone, with 3.1% more elapsed time. Only two of eight distinct sites had a unique binding. Each local result passed the fixture tests before adoption.
- **A/B labels** added 147 tokens relative to local + names, including 142 input tokens. The instructions for the short vocabulary have a cost. These short identifiers left little room to recover it. The faster A/B batch cannot establish a latency benefit from the vocabulary.

## Reliability checks

Both local paths reused 12 unchanged test results each. Each also ran 52 site checks through the cache plus four direct local validations, versus 48 checks in the baseline. Reuse avoided some repeated work within the local path. It did not reduce total checks below baseline.

Offline tests exercise all 16 two-site label combinations across the four tasks, deliberate wrong and malformed proposals followed by recovery, and 16 stale caller or dependency edits. Changes invalidate affected cached evidence and block stale submissions. Cache scope is one job with fixed tests and two files per site. Broader builds need dependency and environment tracking.

The next experiment should compare conventional names with short labels on longer identifiers and independently selected projects, with all paths interleaved. Measure how often the harness can supply a fresh report without an extra tool call.

## Replay

From this branch with Python 3.12 and uv, replay every recorded action and check final file revisions, test outcomes and usage totals.

```sh
make setup
.venv/bin/python -m bench.mixed.report > /tmp/glyphwire-mixed-replay.json
cmp /tmp/glyphwire-mixed-replay.json results/mixed/summary.json
.venv/bin/python -m unittest discover -s tests -p test_mixed.py
.venv/bin/python -m bench.mixed.publish
```

Optional fresh runs use a signed-in Codex CLI with both models available and consume quota. We used CLI 0.180.0 with isolated tools and low reasoning effort. Use a fresh directory to avoid resuming old observations.

```sh
out=$(mktemp -d)
.venv/bin/python -m bench.mixed.study "$out/trials.jsonl"
.venv/bin/python -m bench.mixed.study "$out/controls.jsonl" --controls
.venv/bin/python -m bench.mixed.report "$out"
```

![Matched repair results for four paths](card.png)
