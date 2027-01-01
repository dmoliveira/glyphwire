# How much context does a repair need?

[Protocol](PROTOCOL.md) · [Interactive report](index.html) · [Share card](card.png) · [Six studies](glyphwire-studies.pdf) · [36 observations](trials.jsonl) · [Matched comparisons](summary.json) · [Source](../../bench/focused)

**The same hint cut total tokens by 43.0% for Terra and increased them by 3.9% for Luna.** Both models restored every file on the first pass. Across 36 sessions on six seeded repairs, showing exact calls and keyword names saved 19.1% of total tokens, 16.0% of uncached input and 15.4% of elapsed time versus the line-based hint. Neither model met all rollout criteria.

| Format | First passes | Final passes | Requests | Wider reads | Lookups | Total tokens | Uncached input | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Auto | 12/12 | 12/12 | 83 | 20 | 7 | 73,721 | 47,173 | 151.27 |
| Calls | 12/12 | 12/12 | 88 | 18 | 14 | 78,569 | 47,519 | 155.26 |
| Keys | 12/12 | 12/12 | 76 | 12 | 8 | 59,664 | 39,634 | 128.05 |

### Keys compared with Auto

Positive percentages are reductions. Negative values mean the new format used more.

| Model | Token savings | Uncached input savings | Time savings | 95% time savings interval | Faster | Pairs with extra requests | All criteria met |
|---|---:|---:|---:|---|---:|---:|---|
| GPT-6 Luna | -3.9% | -1.0% | 5.9% | -1.1% to 11.6% | 3/6 | 2 | No |
| GPT-6.1 Terra | 43.0% | 33.0% | 25.7% | 12.7% to 33.5% | 5/6 | 1 | No |

| Tasks | Token savings | Uncached input savings | Time savings |
|---|---:|---:|---:|
| Two-file | 16.1% | 8.7% | 13.0% |
| Nested | 28.9% | 29.3% | 19.4% |
| All | 19.1% | 16.0% | 15.4% |

**What helped?** Giving just the failing calls increased requests from 83 to 88. Adding keyword names to those calls brought requests down to 76. Both models used fewer total tokens with names than with calls alone. The reduction against the stronger line-based baseline came entirely from Terra.

**Why keep the feature experimental?** Compared with Auto, Keys added a request on Config for both models and on Rows for Luna. That alone disqualified Terra. Luna also missed the token, uncached input and time interval thresholds. In the Keys condition Luna requested the surrounding source for all ten files, Terra for just two. The next test should repeat these comparisons on unseen callers and check how often agents request the surrounding code anyway.

Use the dashboard's weighted units option to vary the relative importance of cached input and output. The sliders are illustrative, with one uncached input token as the unit.

![Three ways to deliver context for a Python repair](card.png)

## One nested call

A line in Glyphwire's CLI contains several calls. The previous approach skipped its automatic hint because the line alone was ambiguous. The new experiment supplies the location of the affected expression. Here is the exact call after we replaced a keyword label.

```python
edit_frame(load(data), slot1=args.command == "edit-preview")
```

The first two formats available in the dashboard are Auto and Calls. Auto uses the [previous study’s](../imports/) line-based signature rule and separate reads of the code. Calls includes the failing expression when its exact span matches a supported import. Keys adds the declaration's keyword-only names, here just `review`. All formats offer the same wider source window and full signature lookup on demand. They carry identical failure paths, line numbers and errors.

The prompts and tools are identical up to the first tool response. Keys sends each list once within an isolated task, so later steps can refer back to it. We preserve the shared prefix and measure provider cache counters. We cannot force the provider to reuse a prefix. Total tokens include cached input, uncached input and output. Uncached input alone excludes generated tokens. No billing rate is assumed.

## What was tested

We repeated six known tasks from study 05 using the same [Glyphwire](https://github.com/dmoliveira/glyphwire/tree/1ef65fa/glyphwire) and [Rich](https://github.com/Textualize/rich/tree/v13.9.4/rich) snapshots. Four tasks span two callers each, and two involve nested calls in one file. Each model received every task once per format in an isolated Codex CLI 0.180.0 session at low effort. Each of the six possible format orders occurred once per model. The models saw opposite orders on each task. The two subgroups are too small to balance all six orders separately.

We changed keyword labels to numbered placeholders. The benchmark knows which call it changed, so it can supply a precise range when only one call with keywords starts on that line. In a real harness a trusted diagnostic would have to supply the range. No model could execute arbitrary code or edit outside the affected labels. Each final repair had to restore the original files exactly, reproduce the issue, receive the relevant call before editing, verify the fix, and use at most 12 tools. First pass counts a task only when every file's first saved labels were correct.

The primary comparison is Keys versus Auto. We also compare Calls versus Auto and Keys versus Calls. The first changes both source delivery and signature availability. Only the second isolates the extra keyword names. Per-model intervals resample six tasks 4,000 times. With one run per condition they cannot measure run-to-run variation or support claims about unrestricted repository work. The nearest-rank p95 is the maximum. The [matched evaluator](../../scripts/evaluate_efficiency.py) flags extra requests at equal or better final accuracy.

## Offline checks on the same two packages

In a separate [scan of 18 keyword call sites](coverage.json) with supported imports and definitions, the line rule covered 11. The exact-range rule with stricter eligibility covered 13. Eight matched both, five qualified only by range, three only by line, and two neither. These are syntactic checks. Static names can be rebound at runtime.

The [optional adapter](../../bench/focused/adapter.py) takes a failed keyword diagnostic, the caller and dependency text already approved for the recipient, a snapshot digest and the expression's location. Python AST lines start at one and UTF-8 byte columns at zero. The end is exclusive. A trusted host must capture the digest when it creates the diagnostic. The adapter rejected all 36 checks after changing either file. It skips unsupported imports, common shadowing patterns and ambiguous arguments. It opens no supplied file paths. It has no cross-session cache. The live benchmark used the same extraction function with in-memory fixtures and deduplicated names within a session.

### Can we avoid guessing?

After the live study started, we added a separate [offline preview](preview.json). We changed one label at a time, leaving every other label in place. A suggestion requires exactly one unknown label and exactly one unused keyword-only name. The tool never applies a change.

- Across 33 mutations at 18 sites, the preview suggested 21 repairs and abstained 12 times. All 21 restored the original bytes.
- Six correct suggestions came from sites outside the live task set. All suggestions were in Glyphwire. The preview abstained on all Rich examples. Nine successes came from one call.
- These constrained mutations assume the function and values were already correct. An actual failure might need a different function or removal of an argument. We measured neither model performance nor financial savings in this preview.

## Reproduce

Use Python 3.12 from the research checkout. Download the pinned wheel once. The reader verifies its digest and parses its Python text without importing Rich.

```sh
mkdir -p runs/imports runs/focused
python3 -m pip download --only-binary=:all: --no-deps rich==13.9.4 -d runs/imports
python3 -m bench.focused.adapter --example nested
python3 -m bench.focused.report > runs/focused/replay.json
cmp runs/focused/replay.json results/focused/summary.json
python3 -m bench.focused.audit > runs/focused/scan.json
cmp runs/focused/scan.json results/focused/coverage.json
python3 -m bench.focused.preview > runs/focused/preview.json
cmp runs/focused/preview.json results/focused/preview.json
python3 -m unittest discover -s tests -p test_focused_study.py
```

Replay checks the schedule, response digests, underlying failure evidence, exact calls, keyword lists and file restoration. Recorded usage and elapsed time remain observations. Rebuild the standalone D3 dashboard and share card with `python3 -m bench.focused.dashboard` and `python3 -m bench.focused.card`. With Playwright and Chromium installed, use `node bench/contracts/export.cjs focused` for image and PDF export.

New sessions require both models and use Codex quota. Run `python3 -m bench.focused.study runs/focused/new.jsonl` and then `python3 -m bench.focused.report runs/focused/new.jsonl`.
