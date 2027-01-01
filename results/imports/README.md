# Should the test tool volunteer a signature?

[Protocol](PROTOCOL.md) · [Offline dashboard](index.html) · [Card](card.png) · [Five studies](glyphwire-studies.pdf) · [Observations](trials.jsonl) · [Matched scores](summary.json) · [Source](../../bench/imports)

**Automatic signatures saved 20.6% of elapsed time and 18.4% of total tokens across eight matched two-file repairs.** Both formats restored every file on the first pass. Uncached input fell just 1.7% overall and rose 2.7% for Luna. The prototype remains experimental.

| Two-file repairs | First passes | Final passes | Lookups | Requests | Total tokens | Uncached input | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Both, on demand | 8/8 | 8/8 | 12 | 68 | 67,096 | 29,617 | 95.80 |
| Both, automatic | 8/8 | 8/8 | 2 | 58 | 54,773 | 29,120 | 76.07 |
| Luna, on demand | 4/4 | 4/4 | 6 | 34 | 33,383 | 14,718 | 50.69 |
| Luna, automatic | 4/4 | 4/4 | 1 | 29 | 27,370 | 15,119 | 39.75 |
| Terra, on demand | 4/4 | 4/4 | 6 | 34 | 33,713 | 14,899 | 45.11 |
| Terra, automatic | 4/4 | 4/4 | 1 | 29 | 27,403 | 14,001 | 36.32 |

The automatic format finished sooner in all eight primary pairs. It avoided ten lookups and ten model requests. No matched pair required extra requests. Cached input dropped by 11,522 tokens, accounting for 93.5% of the 12,323 total tokens saved. An estimate of cost savings would need separate rates for cache reads, other input and output.

**Neither model met all predefined criteria.** Both fell short of 20% total token savings and tied on first-pass accuracy. Luna used more uncached input and its 95% bootstrap interval for elapsed time savings was 8.3% to 35.1%. Terra saved 6.0% of uncached input with a time savings interval of 18.6% to 20.2%. These intervals resample only four tasks per model and cannot quantify variation across repeated runs.

The eight control sessions produced no automatic signatures. Both arms used 24 requests and 16,220 input tokens on controls. Their 3.9% timing difference illustrates run variability. Across all 24 sessions, total tokens fell 14.7% and elapsed time fell 16.5%. All final checks passed.

![Two-file keyword repairs](card.png)

## What changed since study 04?

In [study 04](../contracts/), agents could read a dependency file to discover a missing signature. Here they could ask for that signature directly. The baseline got a path, line and failure, plus on-demand lookup. The automatic arm also received a short signature when a single call spanned that line and a matching direct relative import led to one undecorated top-level function. Duplicate signatures appeared just once per response.

We seeded errors at ten real Python call sites by replacing keyword names with numbered placeholders. Both models saw imports and up to 29 lines around each affected call. They could only rename keyword labels in order. The check compared the whole file with the original after every repair. It never ran model code. This is a constrained restoration exercise, without open-ended debugging or the upstream projects’ full test suites.

| Task | Affected callers | What the automatic format offered at first |
|---|---|---|
| Scope | Rich console and traceback | The traceback call exposed the shared render_scope signature |
| Config | Glyphwire diagnostics and CLI | The diagnostics call exposed the shared render signature |
| Rows | Glyphwire lookup and MCP | One copy of the shared compact signature |
| Checks | Glyphwire diagnostics and compact | Only row_choices qualified. The other call shared its line with a method call |
| Nested and Decode | One CLI call each | Neither qualified because calls overlapped |

These snapshots come from [Glyphwire at 1ef65fa](https://github.com/dmoliveira/glyphwire/tree/1ef65fa/glyphwire) and [Rich 13.9.4](https://github.com/Textualize/rich/tree/v13.9.4/rich). We ran one isolated low-effort Codex CLI 0.180.0 session per model, task and format. We reversed order across models. Requests count usage updates. Elapsed time covers submission through completion, including tool work. Total tokens include cache reads and output. Uncached input excludes both. Neither measures a bill.

## Can we offer hints more often?

A [follow-up static scan](coverage.json) counted 6,683 call expressions in 118 top-level modules across the two packages. Among calls matching the supported import and definition shapes, 182 qualified using the starting line alone. An exact call span could identify 337 candidates, including 18 calls with keywords versus 11 using only the line.

These are syntactic candidates. A name can be shadowed or rebound at runtime. Before expanding coverage, test exact diagnostic spans and reject shadowed names. Measure incorrect hints and cost separately. The scan gives no evidence of speed gains on those extra sites.

## Reproduce

Use the research checkout with Python 3.12. Download the wheel as a source archive. The runner verifies its SHA-256 and reads Python text without installing or importing Rich.

```sh
mkdir -p runs/imports
python3 -m pip download --only-binary=:all: --no-deps rich==13.9.4 -d runs/imports
python3 -m bench.imports.report > runs/imports/replay.json
cmp runs/imports/replay.json results/imports/summary.json
python3 -m bench.imports.coverage > runs/imports/scan.json
cmp runs/imports/scan.json results/imports/coverage.json
python3 -m unittest discover -s tests -p test_import_study.py
```

Replay checks the schedule and every tool response digest, compares underlying evidence, compiles restored files and recomputes scores. Timings and usage counters are recorded observations. Rebuild the offline D3 report and card with `python3 -m bench.imports.dashboard` and `python3 -m bench.imports.card`. For PNG and PDF export, run `node bench/contracts/export.cjs imports` with Playwright and Chromium available.

For a new live comparison use `python3 -m bench.imports.study runs/imports/new.jsonl` and then `python3 -m bench.imports.report runs/imports/new.jsonl`. This uses signed-in Codex quota and requires access to both models.
