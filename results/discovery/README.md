# 13 · When identical rows disagree

[Offline D3 explorer](https://raw.githubusercontent.com/dmoliveira/glyphwire/research/signature-discovery/results/discovery/index.html) · [Thirteen studies](glyphwire-studies.pdf) · [Protocol](PROTOCOL.md) · [Primary trials](trials.jsonl) · [Replay](summary.json) · [Follow-up](followup.json)

**A function signature uniquely determined 315 of 5,407 hidden labels. All 315 matched the original source.** Reusing a model answer on seemingly identical ambiguous calls saved 26.1% of total tokens, but introduced two errors. We rejected automatic answer reuse.

## Where static discovery works

Study 12 supplied the allowed names from the original calls. Here we withheld the first explicit keyword and used the function definition, positional count and remaining keyword names to find legal replacements. No original label went into the binding calculation.

| Stage | Calls | Share of all explicit keyword calls |
|---|---:|---:|
| Explicit keyword present | 5,407 | 100% |
| Direct names without argument spreads | 2,370 | 43.8% |
| Exactly one legal replacement | 315 | 5.8% |
| Multiple legal replacements | 81 | 1.5% |
| Outside the supported cases | 5,011 | 92.7% |

The last three rows partition the 5,407 calls. We scanned 652 files across 15 pinned wheels. Among the 315 unique cases, 274 definitions were in the caller's file and 41 were in sibling modules. A [second check](masked.json) physically replaced the 396 supported labels with placeholders in memory and rebuilt the index. All candidate sets matched. Restoring unique labels and returning deferred labels to their original spelling reproduced all 97 affected files byte for byte. The files compiled. No upstream code was executed.

This is static evidence for a specific restoration contract. It assumes one missing label, correct remaining arguments and an unchanged function definition. Python can change bindings at runtime. The scanner deliberately skips many cases including methods, decorators, variadic functions and potential shadowing. The packages and their source patterns are correlated. These results cannot establish a general error rate or the frequency of actual bugs.

## Can identical reports share an answer?

The 81 ambiguous calls yielded 54 distinct rows within six batches. We supplied the file, callee, value expression, remaining keyword names and candidate labels. The baseline requested one answer per call. Reuse requested one answer per distinct row within each archive and batch, then expanded the answers back into source order.

| Method | Correct labels | Perfect batches | Requests | Input + output | Wall time |
|---|---:|---:|---:|---:|---:|
| Every row | 155/162 | 7/12 | 12 | 7,319 | 55.36 s |
| Reuse identical rows | 157/162 | 8/12 | 12 | 5,406 | 52.66 s |
| Extra context, exploratory | 156/162 | 7/12 | 12 | 8,163 | 79.86 s |

Each model saw the same 81 sites. The primary comparison alternated the order of the two methods within each model. No retry or extra request was needed. Time includes packing, thread setup, response validation and expansion, with shared archive discovery and server startup excluded. The primary method was faster in 6/12 pairs. The exploratory 95% batch bootstrap range for time saved was −11.1% to +22.3%. No reliable speedup was demonstrated.

| Model | Full → reuse tokens | Full → reuse correct | Full → reuse time |
|---|---:|---:|---:|
| GPT-6 Luna | 3,848 → 2,895 | 76 → 79 | 33.87 → 28.80 s |
| GPT-6.1 Terra | 3,471 → 2,511 | 79 → 78 | 21.49 → 23.86 s |

Four predictions improved and two regressed. Counting only perfect batches would miss those regressions. The paired evaluator and site-level comparisons are both in the [summary](summary.json).

## The counterexample

Two calls in Pydantic 2.11.7's `_internal/_decorators.py` have the same callee, keyword value, remaining keyword list and legal choices. The first positional argument and surrounding expression were absent from both primary layouts.

| Line | Value | Original keyword |
|---|---|---|
| 259 | `False` | `unwrap_partial` |
| 704 | `False` | `unwrap_class_static_method` |

Sharing one prediction makes it impossible to restore both. Even an ideal model could score at most 80/81 under this reuse rule. The [follow-up trials](context.jsonl) included a masked expression and enclosing function for values without an exact bare-name hint. Only bare-name matches could share predictions. Both models now got line 704 right, but both still missed line 259. This later experiment used the same sample and includes on-demand source parsing. Its timing is exploratory.

## Can agreement substitute for verification?

| Method | Matching model answers | Wrong agreements |
|---|---:|---:|
| Every row | 77/81 | 1 |
| Reuse | 77/81 | 0 |
| Extra context | 79/81 | 2 |

A separate spelling filter proposed 36 bare-name matches, or 39 including final attribute names. All matched these original labels, leaving 42 unanswered under the broader rule. The [deliberate swap from Study 12](../routing/) explains why spelling remains a review signal. Model agreement also failed to establish correctness.

**Engineering decision.** Cache source evidence with its revision and location. Keep a distinct answer slot for every ambiguous call. A future test should share the repeated description while preserving the individual call sites and an explicit option to abstain.

## Reproduce

Run from the research checkout with uv and Python 3.12. The [study 07 manifest](../../bench/dispatch/pins.json), [study 12 manifest](../../bench/routing/pins.json) and [additional package list](../../bench/routing/holdout.json) pin the wheel hashes. No model account is needed to replay.

```sh
make setup
mkdir -p runs/dispatch runs/discovery
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch anyio==4.9.0 attrs==25.3.0 click==8.2.1 fastapi==0.115.12 flask==3.1.1 httpcore==1.0.9 httpx==0.28.1 jinja2==3.1.6 packaging==25.0 starlette==0.46.2 werkzeug==3.1.3 pytest==8.3.5 typer==0.16.0 pydantic==2.11.7 huggingface-hub==0.32.4
.venv/bin/python -m bench.discovery.scan
.venv/bin/python -m bench.discovery.verify > runs/discovery/masked.json
.venv/bin/python -m bench.discovery.report > runs/discovery/summary.json
.venv/bin/python -m bench.discovery.followup > runs/discovery/followup.json
for name in masked summary followup; do cmp runs/discovery/$name.json results/discovery/$name.json; done
.venv/bin/python -m unittest discover -s tests -p test_discovery.py
.venv/bin/python -m bench.discovery.publish
```

Optional fresh trials consume quota. We used Codex CLI 0.180.0 with low reasoning effort and isolated threads. Existing observation paths resume the frozen schedule.

```sh
.venv/bin/python -m bench.discovery.study runs/discovery/new.jsonl
.venv/bin/python -m bench.discovery.report runs/discovery/new.jsonl
.venv/bin/python -m bench.discovery.context runs/discovery/new-context.jsonl
```

![Study 13 source discovery and repeated answers](card.png)
