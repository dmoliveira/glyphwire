# Should the context format depend on the model?

[Protocol](PROTOCOL.md) · [Offline D3 report](index.html) · [Share card](card.png) · [Seven studies](glyphwire-studies.pdf) · [32 sessions](trials.jsonl) · [Paired comparisons](summary.json) · [Source](../../bench/dispatch)

**Choosing context by model saved 16.7% of total tokens versus always giving the signature, and 4.6% versus always giving the call and keyword names.** All 32 sessions restored the original code on the first pass. In round two the compact format alone used fewer tokens than routing, so the router stays experimental.

| Policy | Correct first edits | Final repairs | Requests | Total tokens | Uncached input | Time |
|---|---:|---:|---:|---:|---:|---:|
| Always Auto | 16/16 | 16/16 | 80 | 53,504 | 51,845 | 138.34s |
| Always Keys | 16/16 | 16/16 | 76 | 46,719 | 43,972 | 147.30s |
| Routed | 16/16 | 16/16 | 74 | 44,554 | 43,033 | 134.81s |

### Savings from routing

Positive values mean routing used less. The intervals are for elapsed time savings.

| Round | Compared with | Total tokens | Uncached input | Time | 95% interval | Extra-request pairs |
|---|---|---:|---:|---:|---|---:|
| Combined | Always Auto | 16.7% | 17.0% | 2.5% | -6.7% to 11.2% | 0 |
| Combined | Always Keys | 4.6% | 2.1% | 8.5% | 3.8% to 11.9% | 0 |
| First | Always Auto | 16.7% | 17.0% | 1.0% | -10.3% to 12.8% | 0 |
| First | Always Keys | 11.2% | 6.9% | 10.4% | 2.8% to 18.1% | 0 |
| Second | Always Auto | 16.7% | 17.0% | 4.5% | -1.9% to 10.6% | 0 |
| Second | Always Keys | -2.9% | -3.2% | 5.7% | 0.2% to 12.0% | 0 |

### Effect of switching each model from Auto to Keys

| Model | Token savings | Uncached input savings | Time savings | Faster pairs | Extra-request pairs |
|---|---:|---:|---:|---:|---:|
| GPT-6 Luna | -8.1% | -3.6% | -17.9% | 2/8 | 2 |
| GPT-6.1 Terra | 33.5% | 34.0% | 5.1% | 5/8 | 0 |

### What repeated?

Against Auto, routing saved 17.0% of uncached input in both rounds. No routed pair added a model request. Terra accounted for all savings against that baseline. On Luna, the compact format added requests on two first-round tasks and none in round two.

**The policy missed the predefined criteria.** In round two routing used 2.9% more total tokens and 3.2% more uncached input than always using Keys. For example, Luna's Pydantic repair went from 3,344 tokens with Auto to 3,454 with Keys in round one, then from 3,364 to 2,607 in round two. The combined time interval against Auto also includes a slowdown. A production default needs more evidence across tasks and repeated runs.

The next comparison should test a narrower rule. For Terra, try Keys when the call site is verified. For Luna, test whether including the relevant surrounding lines in the first response can avoid a second read without adding redundant context.

![Two fixed formats and a preselected model-specific policy](card.png)

## What the agent saw

In [study 06](../focused/), Luna often asked for surrounding source even after receiving the exact call. Terra sometimes skipped a read when the failure included the call and the available keyword names. We froze the following rule before this study.

| Policy | GPT-6 Luna | GPT-6.1 Terra |
|---|---|---|
| Always Auto | Line signature | Line signature |
| Always Keys | Exact call and names | Exact call and names |
| Routed | Line signature | Exact call and names |

Auto includes a function signature on a supported, unambiguous failure line. The agent reads the caller before editing. Keys includes the expression and keyword-only names when a precise location resolves safely under the study's static checks. Agents in both formats can request surrounding code or look up a full signature. A call supplied in the failure counts as inspection.

We measured each format twice for both models on each task. Each policy uses 16 of the 32 measured observations. Routed reuses exactly eight observations from each fixed policy. Against Auto, only Terra's observations change. Against Keys, only Luna's observations change. We never pick the faster run after seeing the scores. The dashboard shows both measured formats, marks the selected row and lets you change token weights.

## Real source, seeded failures

We screened downloadable Python packages for compatible direct relative imports, then chose one supported caller from each of four projects outside the prior live task set. They are handpicked examples. The models may already know these packages.

| Task | Pinned package | Original call site |
|---|---|---|
| Setup | [pytest 8.3.5](https://pypi.org/project/pytest/8.3.5/) | `_pytest/config/__init__.py` line 1239 |
| Completion | [Typer 0.16.0](https://pypi.org/project/typer/0.16.0/) | `typer/completion.py` line 59 |
| Hints | [Pydantic 2.11.7](https://pypi.org/project/pydantic/2.11.7/) | `pydantic/_internal/_decorators.py` line 795 |
| Shards | [Hugging Face Hub 0.32.4](https://pypi.org/project/huggingface-hub/0.32.4/) | `huggingface_hub/serialization/_tensorflow.py` line 62 |

We read sibling modules from [verified wheels](../../bench/dispatch/pins.json), giving each directory a short virtual package path. We replaced all three or four keyword labels in one call with numbered placeholders. The harness knows the affected call. It only accepts replacement labels. The checks compare the entire repaired file with the pinned source, compile restored files on replay, and never execute model code. The benchmark does not run upstream test suites or measure unrestricted debugging.

Each isolated Codex session ran at low effort, with the same instructions, tool definitions and 12-call budget. Each round balanced which format came first. We reversed the format order for each pair on the second round. Success requires reproducing the failure, receiving the call before editing, restoring the file exactly and verifying the result. First-pass success checks the first saved edit. No trial was excluded.

Total tokens include output and all input. Uncached input excludes cache reads and output. Time spans turn submission through completion, including tools. The [matched evaluator](../../scripts/evaluate_efficiency.py) compares model requests and flags increases at equal or better accuracy. Each combined 95% interval resamples four tasks 4,000 times, keeping models and repeats from the same task together. The sample cannot establish a general speed guarantee.

## Deterministic preview

We separately tested one unknown label at a time. When exactly one keyword-only name was unused, the preview proposed it. **15 of 18 mutations received a suggestion, all 15 restored the original bytes.** The three remaining mutations were in the TensorFlow caller, which allowed another unused name. The preview also abstained on all six clean calls and all four multi-label failures. [Case-level results](preview.json) include five mutations from two extra Pydantic and Hugging Face Hub sites.

These are narrow syntax checks. A real error could require removing an argument or changing the call target. The preview never writes files. No deterministic savings enter the model comparisons.

## Try the local router

These demos run without a model, account, network or external wheel. The first two select context. The last returns a single proposed label change.

```sh
python3 -m bench.dispatch.route --example gpt-6-luna
python3 -m bench.dispatch.route --example gpt-6.1-terra
python3 -m bench.dispatch.route --example gpt-6-luna --single
```

The [experimental router](../../bench/dispatch/route.py) also reads one JSON object from stdin. Use a trusted host to supply the exact model ID, a failed keyword diagnostic, caller and dependency text the agent may already read, a snapshot digest computed at diagnosis, and the precise expression range. See `example()` for the packet. The digest binds the evidence to the supplied text. It cannot verify the host's permissions or detect runtime rebinding. Unrecognized models fall back to unchanged feedback after the deterministic check. Stale and unsupported packets get no hint. The adapter has no global hook. Its outputs on all four live tasks are checked against the harness.

## Reproduce

From the study checkout with Python 3.12, download the four source wheels without installing them. Replay verifies schedule, evidence, scores and tool-result digests. Timings and provider token counters remain observations.

```sh
mkdir -p runs/dispatch
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch pytest==8.3.5 typer==0.16.0 pydantic==2.11.7 huggingface-hub==0.32.4
python3 -m bench.dispatch.report > runs/dispatch/replay.json
cmp runs/dispatch/replay.json results/dispatch/summary.json
python3 -m bench.dispatch.preview > runs/dispatch/preview.json
cmp runs/dispatch/preview.json results/dispatch/preview.json
python3 -m unittest discover -s tests -p test_dispatch_study.py
```

Rebuild the report and share card with `python3 -m bench.dispatch.dashboard` and `python3 -m bench.dispatch.card`. To export the PNG and PDFs use `node bench/contracts/export.cjs dispatch` with Playwright and Chromium installed. New live runs use Codex quota and require both model IDs. Run `python3 -m bench.dispatch.study runs/dispatch/new.jsonl` and `python3 -m bench.dispatch.report runs/dispatch/new.jsonl`.
