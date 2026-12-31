# Which test results are worth sending to a coding agent?

**Luna and Terra recovered all ten original operators with 22 selected examples instead of 90.** That cut total model tokens by 40% compared with verbose unittest output and by 11% compared with a concise table. Neither comparison established a reliable speedup. A deterministic search also found every fix without a model because the allowed changes were finite and the public tests were sufficient.

[Interactive experiment](index.html) · [60 live trials](trials.jsonl) · [Paired results](summary.json) · [Implementation](../../bench/repair)

![Results for both models and the test selection controls](preview.png)

Download the HTML file and open it locally. In the default example, switch from **Failures only** to **Selected tests**. Three failures leave seven plausible changes. One failure and two passing tests isolate the correct one.

## Results

Each row represents ten isolated Codex runs. Every model response recovered the original edit. Every row passed all 90 public and 198 withheld checks, with one tool call and two model requests per task. There were no retries or reported cache reads. Both models worked on the same ten seeded bugs. The 60 successful trials are repeated comparisons of ten tasks.

| Model | Diagnostics | Input | Output | Total tokens | Seconds | Exact repairs |
|---|---|---:|---:|---:|---:|---:|
| GPT-6 Luna | Verbose unittest | 12,727 | 527 | 13,254 | 55.16 | 10/10 |
| GPT-6 Luna | All test rows | 8,484 | 445 | 8,929 | 51.81 | 10/10 |
| GPT-6 Luna | Selected tests | 7,491 | 441 | **7,932** | 51.69 | 10/10 |
| GPT-6.1 Terra | Verbose unittest | 12,727 | 221 | 12,948 | 51.05 | 10/10 |
| GPT-6.1 Terra | All test rows | 8,484 | 221 | 8,705 | 51.84 | 10/10 |
| GPT-6.1 Terra | Selected tests | 7,491 | 221 | **7,712** | 46.12 | 10/10 |

The tool text alone fell from 5,653 tokens in the verbose logs to 1,410 in the tables and 417 in the selected examples on o200k_base. The larger totals above include the source, request, tool definitions, model replies and repeated context. Compressing just the tool text by 92.6% reduced the full model workload by about 40%.

| Selected tests against | Fewer tokens | Time saved | 95% interval for time saved | Faster tasks | p95 seconds before → after |
|---|---:|---:|---:|---:|---:|
| Luna, all rows | 11.2% | 0.2% | −26.8 to 20.6% | 6/10 | 10.53 → 8.24 |
| Terra, all rows | 11.4% | 11.0% | −14.0 to 33.1% | 4/10 | 10.89 → 10.39 |
| Luna, verbose | 40.2% | 6.3% | −16.4 to 24.2% | 7/10 | 10.08 → 8.24 |
| Terra, verbose | 40.4% | 9.7% | −13.1 to 29.2% | 6/10 | 6.92 → 10.39 |

For routine test reporting, start with the concise table. The smaller selection is worth considering when test outcomes for alternative edits are already available. Generating that matrix for an unrestricted codebase may cost more than the context saved.

## Why a passing test matters

Consider a broken comparison that should accept values up to and including 3. An input of 3 should pass but fails. Both `x <= 3` and `x == 3` repair this example. A passing input of 2 is what rules out the equality patch. Returning only failures would discard that distinction.

The live tool evaluated the host's allowed edits against each public example. It tried removing the longest rows first. It kept a removal only when at least one original failure remained and every edit ruled out by the complete public suite was still ruled out. A final check recomputed the surviving set. This is a greedy form of test suite reduction using a test-by-variant matrix. It preserves which edits fit within this fixed menu. It cannot guarantee that an unlisted repair would behave correctly.

There were **143 allowed edits** across the ten broken functions. Failure-only evidence left more than one fit for seven functions. For example, the three failures in `_number` allowed seven different edits. The selected set used one failure and two passing examples to leave only one. The live selection used 22 of 90 public examples across all ten functions. Neither the model nor the selector received a withheld example.

## Try the standalone reducer

The [standalone tool](../../bench/repair/reduce.py) accepts an existing test matrix. It reads JSON on standard input and writes a decision, original zero-based test indices and the selected evidence. It never runs the supplied candidates, changes files or installs hooks. From this branch, try the [small comparison example](../../bench/repair/matrix.json).

```sh
python3 -m bench.repair.reduce < bench/repair/matrix.json
```

Each test has a caller-supplied `evidence` value, a boolean `current_pass` and a complete boolean `passes` array in candidate order. The example retains tests 0 and 1. It identifies `x <= 3` as the only listed fit. No failure, zero fits or multiple fits yield a hold. Malformed data is rejected. The caller must provide trustworthy outcomes and preserve the same candidate order throughout.

This follow-up implementation minimizes the UTF-8 size of the selected evidence array by tracking which candidates have been ruled out. It switches to greedy deletion above 2,048 states. The model experiment used the greedy version throughout. We have no model timing for the minimum-byte version.

### What happens with fewer tests?

An [offline audit](subsets.json) tried every nonempty subset of each public suite. We encoded each test triple as text to preserve boundary integers beyond the interoperable JSON range. The reducer checked 5,366 subsets against direct evaluation of their candidate columns.

| Outcome | Subsets | Decision |
|---|---:|---|
| Single fit with a failing example | 3,324 | Identify the matching edit |
| Multiple fits | 1,322 | Hold |
| No current failure | 720 | Hold |

Every unique fit matched the original edit. These subsets overlap and all include the intended edit in the candidate menu. They test the reducer's mechanics and do not estimate how often arbitrary bugs can be solved. The host control used the public tests alone to select exactly one fix for all ten functions. All ten passed the withheld checks with zero model calls. It still had to enumerate candidates and evaluate their behavior.

## Measurement boundary

These are seeded mutations in real functions, not independent bug reports. The source prompt marks edit sites and specifies the finite operator families. A proposal is a JSON pair such as `[7,"<="]`. The host resolves it to a previously built variant. The unmodified code is the behavioral oracle. Return values use their JSON representation and errors use the exception class. This test does not check error messages. The accuracy measure excludes arbitrary code edits, free-form debugging and localization outside the marked sites.

Each isolated Codex thread used one read-only tool. The verbose control uses Python unittest with test descriptions containing arguments, expected values and observed values. File paths and suite duration are normalized. Consequently the log includes repeated information. The concise table is the stronger control. We timed the model and tool response, including the re-evaluation of candidates in the selected format, after preparing the source, original public outcomes and baseline log. Candidate compilation, thread creation and final grading are outside the timer. Slow observations are retained. One machine ran other work concurrently.

The paired evaluator scores all tasks and the subset successful in both formats. Order was balanced across functions. Each model saw one trial per function per format. The intervals resample functions, are descriptive and have no adjustment for multiple comparisons. With ten samples the nearest-rank p95 is the maximum. A second machine and less constrained repairs would be needed for broader claims.

## Protocol before model runs

Seed one operator regression in each of ten repository functions. Number all editable operators in source order. Give each model the same marked source and allowed operator families. Ask for one JSON edit consisting of slot number and replacement. Compile only host-authored substitutions in the fixed source before scoring. Model output is a lookup key and is never run as code. Keep the working files untouched.

Each task has public and withheld test inputs. The unmodified function supplies expected return values or exception classes. Compare the following tool replies on the same public cases.

* **Log** contains a normalized verbose Python unittest transcript with the arguments and expected and observed values in each test description.
* **Rows** contains just those triples in source order.
* **Witnesses** retains a subset of triples that rules out every allowed edit the public suite rules out, plus at least one failing example. Check identical surviving edit sets before delivery. Fall back to rows if the shorter form offers no size benefit. Never use withheld inputs for selection.

Run GPT-6 Luna and GPT-6.1 Terra at low effort in separate ephemeral Codex threads, one tool request and one final answer per task, no retries. Randomize task order and balance relative format order for each model across tasks. Use all 60 trials. Require an authorized edit, one tool call and all visible and withheld tests passing. Report exact recovery separately from behavioral success. Score a deterministic host control that selects a patch only for a unique public fit, holding otherwise. Never select a patch using hidden results.

Count total model input including cache reads plus output. Time model turns with the tool's evidence processing, excluding thread setup, original test collection and grading. Compare paired total time and tokens on all tasks and joint successes, pairing by function. Report lost successes, extra requests, p95 and 4,000 paired bootstrap resamples. For a speed claim require no lost repairs or extra requests, at least 20% total token savings, lower 95% bound above 10% time savings and p95 regression at most 5% on both populations for each model. Treat the row comparison as primary. These are bounded mutations on one project.

## Reproduce

The locked Python environment and o200k_base tokenizer data are required for the full replay. The original run used Python 3.12.16 and Codex CLI 0.180.0. Other Python versions may render traceback details differently. The replay runs the fixed local variants and does not contact a model.

```sh
make setup
mkdir -p runs
export PATH="$PWD/.venv/bin:$PATH"
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m unittest tests.test_repair -q
python -m bench.repair.audit > runs/subsets.json
cmp results/repair/subsets.json runs/subsets.json
python -m bench.repair.report --html runs/repair.html > runs/repair.json
cmp results/repair/summary.json runs/repair.json
cmp results/repair/index.html runs/repair.html
```

The optional live run consumes signed-in Codex usage. It requires access to both models, isolated dynamic tools, and a new output file.

```sh
python -m bench.repair.study runs/new-repairs.jsonl
python -m bench.repair.report runs/new-repairs.jsonl --html runs/new.html > runs/new.json
```
