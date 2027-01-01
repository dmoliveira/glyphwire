# When can Python skip the model?

[Protocol](PROTOCOL.md) · [Offline dashboard](index.html) · [Card](card.png) · [Eight studies](glyphwire-studies.pdf) · [Observations](trials.jsonl) · [Matched results](summary.json) · [Source](../../bench/unique_binding)

**Local binding saved 47.6% of model tokens and 51.7% of elapsed time on a workload deliberately split 50/50 between unique and ambiguous repairs.** Both methods passed all 16 first attempts. The tool handled eight attempts without a model. These were four distinct mutations repeated across two model pairings.

| Tasks | Method | First correct | Final correct | Requests | Tokens | Uncached input | Time |
|---|---|---:|---:|---:|---:|---:|---:|
| All | Agent only | 16/16 | 16/16 | 75 | 44,371 | 42,681 | 200.868s |
| All | Tool first | 16/16 | 16/16 | 38 | 23,254 | 22,404 | 97.005s |
| Unique | Agent only | 8/8 | 8/8 | 37 | 21,730 | 20,911 | 104.081s |
| Unique | Tool first | 8/8 | 8/8 | 0 | 0 | 0 | 0.245s |
| Fallback | Agent only | 8/8 | 8/8 | 38 | 22,641 | 21,770 | 96.787s |
| Fallback | Tool first | 8/8 | 8/8 | 38 | 23,254 | 22,404 | 96.759s |

### Savings on the balanced workload

| Model | Total tokens | Uncached input | Elapsed time | Extra-request pairs |
|---|---:|---:|---:|---:|
| GPT-6 Luna | 51.7% | 51.7% | 53.1% | 1 |
| GPT-6.1 Terra | 39.0% | 38.7% | 50.1% | 1 |

The local path took a median 31 ms. It avoided all 37 requests used by agents on those cases. The combined 95% bootstrap interval for elapsed savings was 41.9% to 59.6% under the fixed workload mix. No cache reads were reported.

**The experiment missed a rollout criterion.** The fallback group used the same number of model requests in aggregate, but Terra made an extra request on the two-label Pydantic repair and Luna made one on the two-label pytest repair. Two other pairs made fewer requests. Fallback token use increased 2.7%. Elapsed time was nearly flat, with a wide interval from a 38.0% slowdown to a 20.1% saving. Fresh agent sessions vary, so this difference cannot be attributed entirely to the local check.

The distribution matters. If only 10% of jobs were locally resolvable and both groups kept their observed averages, projected savings would be **7.2% of tokens and 10.7% of elapsed time**. These are scenario estimates. The next useful measurement is the actual fraction of incoming repairs that qualify before any optimization is applied.

![Agent-only versus local binding with model fallback](card.png)

## Try it without a model

From this branch with Python 3.12, run `python3 -m bench.unique_binding.demo`. The first example returns a repaired string. The second returns null. Neither modifies a file.

Suppose a trusted task says that exactly the keyword labels may be changed. The caller is `draw(row, slot1=ink)`. If the declaration is `draw(row, *, color, width=1)`, only `color` can replace `slot1`. Choosing `width` would leave the required `color` missing. If both have defaults, either name could bind and the tool declines.

The [previous preview](../dispatch/) needed exactly one unused name. This version tests every unused keyword-only name with Python's signature binding rules. It requires exactly one unknown keyword and one legal substitution. The resolver compiles the proposed source in memory and checks that its syntax tree differs only at that label. It never executes candidate code or checks the reference file to choose an answer.

Use only with an explicit label-restoration contract, an accurate diagnostic range, and current authorized caller and dependency snapshots. The [resolver](../../bench/unique_binding/resolve.py) inherits the static checks from [study 06](../focused/). The host must provide a trusted revision. The checks cannot establish runtime behavior, user intent or whether another kind of edit is needed. A missing argument, an incorrect value, a dynamically rebound function or a changed API may need a different repair.

## How much real code qualifies?

The [source scan](scan.json) covers 55 sibling modules from the four pinned package slices in [study 07](../dispatch/). It found 613 calls containing keyword arguments or unpacking. Only 44 used a simple directly imported relative name. Seven met the stricter eligibility checks. At those sites, changing one keyword at a time produced 21 mutations. The old preview restored 18. The new rule restored 20 and abstained once. This is a static coverage check. Actual error frequency is unknown.

A separate [finite check](audit.json) covered 4,030 generated cases with one to five keyword-only parameters, all required and optional combinations, subsets of known labels and zero to two unknown labels. We excluded completely empty calls. An independent set-based oracle enumerated legal completions under a one-label substitution. The new rule returned all 676 unique answers, matching the expected source bytes. The previous preview suggested 258. These cases test the binding rule within a fixed grammar. They are not independent real bugs.

## How we measured

We used one call each from pytest, Typer, Pydantic and Hugging Face Hub, with two different mutations per call. Four tasks have a unique solution. Three mask two labels, and one masks an optional label with multiple valid replacements. **The 50% local share is a design choice.** The workload slider projects other shares using the two observed group means. It cannot predict performance on arbitrary repository tasks.

Each task ran on GPT-6 Luna and GPT-6.1 Terra in both conditions. The agent-only baseline uses the model-specific context from study 07. The tool-first path tries local binding and starts a fresh agent on abstention, with the same model, prompt, available tools and context rules. Each path ran once per model and task, reversing order across models. There were 24 isolated low-effort Codex CLI 0.180.0 sessions and eight local checks on four distinct mutations. We retained all outcomes.

Time starts with the prepared task and includes local resolution, any thread setup, tool work and completion. Shared fixture loading, server startup and offline scoring are excluded. We score exact original-file restoration. Agent sessions must also reproduce the failure, inspect the call, save a fix, verify it publicly and stay within 12 tool calls. Input counts include cache reads unless marked uncached. Total tokens include model output. Local checks count as zero requests and zero tokens.

The [matched evaluator](../../scripts/evaluate_efficiency.py) requires positive turn counts and runs on the fallback pairs. The [study report](../../bench/unique_binding/report.py) checks all pairs, including local results, for extra requests and lost accuracy. Timing intervals resample four call sites 4,000 times, keeping both models and mutations together. With only four sites and one run per condition, the estimates are exploratory.

## Reproduce the checks

Download the pinned wheels as data without installing them. Skip the download if they are already present in the study 07 directory.

```sh
mkdir -p runs/dispatch runs/unique-binding
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch pytest==8.3.5 typer==0.16.0 pydantic==2.11.7 huggingface-hub==0.32.4
python3 -m bench.unique_binding.report > runs/unique-binding/replay.json
cmp runs/unique-binding/replay.json results/unique-binding/summary.json
python3 -m unittest discover -s tests -p test_unique_binding.py
```

The tests reproduce both offline scans, check the archive against tool response digests and reject altered observations. Usage counters and timings are recorded measurements. To rebuild the dashboard and card, use `python3 -m bench.unique_binding.dashboard` and `python3 -m bench.unique_binding.card`. With Playwright and Chromium installed, run `node bench/contracts/export.cjs unique-binding` for PDF and PNG export.

For a fresh live experiment with both models and Codex quota, run `python3 -m bench.unique_binding.study runs/unique-binding/new.jsonl` followed by `python3 -m bench.unique_binding.report runs/unique-binding/new.jsonl`.
