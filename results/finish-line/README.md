# 18 · What if the patch was the last reply?

[Offline interactive dashboard](index.html) · [Share card](card.png) · [All 18 studies](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Reproduce](REPRODUCE.md) · [Source](../../bench/finish_line/)

**51.1% fewer total tokens, 33.2% less uncached input and 28.4% less elapsed time.** The models read the affected Python functions and proposed a repair. The host applied it in memory and ran the tests. When a patch passed the public checks, the host could finish without asking the model to say “PASS.”

The comparison covers eight seeded issues in this repository, each run on GPT-6 Luna and GPT-6.1 Terra in two orders. Both workflows passed all 32 matched runs. Each issue came with the affected function names. The agent had to locate the faulty operator in the source. This benchmark measures bounded edits to existing functions. Open-ended repository navigation, general code generation, deployment and autonomous approval remain untested.

## The result in two blocks

| Matched repairs | Total tokens | Uncached input | Model requests | Elapsed | First try | Final pass | Original bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 95,785 | 67,946 | 102 | 208.62 s | 30/32 | 32/32 | 29/32 |
| Group failures and finish with a patch | **46,827** | **45,367** | **64** | **149.34 s** | **32/32** | 32/32 | 32/32 |

The host reproduced failures before each repair. Each path then gave the model a batched source read, a multi-function edit and the same test budget. The baseline submitted its patch through a tool and acknowledged the result. The combined path used the last assistant response for the patch. Grouped failures preserve every example, including duplicates, and store each common expected and observed outcome once. The submit tool schema, response encoding and acknowledgment all change together. We measured their joint effect.

| Block | Pairs | Tokens saved | Uncached input saved | Time saved | 95% interval for time savings | Faster |
|---|---:|---:|---:|---:|---:|---:|
| First | 16 | 51.1% | 34.6% | 33.1% | 23.2% to 41.3% | 15/16 |
| Reversed | 16 | 51.1% | 31.8% | 24.3% | 16.3% to 32.1% | 13/16 |
| Together | 32 | 51.1% | 33.2% | 28.4% | 20.8% to 35.9% | 28/32 |

[First protocol](PROTOCOL.md) · [First observations](trials.jsonl) · [First results](summary.json) · [Repeat plan](REPEAT.md) · [Repeat observations](repeat.jsonl) · [Repeat results](repeat.json) · [Paired analysis](combined.json)

We froze the second block while the first was running, after seeing interim results. It repeated the same issues and reversed which path went first in each pair. Both blocks passed the stated token, timing and quality checks. Both models used less total time, fewer total tokens and less uncached input. The [matched evaluator](../../scripts/evaluate_efficiency.py) found no additional requests at equal or better final accuracy for the combined path. This is evidence of repeatability on **eight distinct tasks**. Treating 32 pairs as independent projects would overstate precision.

### How the two models differed

| Model | Baseline → combined tokens | Saved | Uncached input saved | Seconds | Saved |
|---|---:|---:|---:|---:|---:|
| GPT-6 Luna | 44,591 → 23,527 | 47.2% | 30.4% | 101.68 → 77.99 | 23.3% |
| GPT-6.1 Terra | 51,194 → 23,300 | 54.5% | 35.8% | 106.94 → 71.35 | 33.3% |

The baseline received 25,575 cached input tokens, while the combined path received zero. Total token savings overstate the savings in uncached input. Neither counter is a direct measure of dollars. Across 32 runs per path, median time moved from 6.07 to 4.18 seconds. The 95th percentile moved from 11.07 to 7.79 seconds. The host used 68 tool calls in the baseline, including the two retries, and 32 in the combined path.

## Which change did the work?

The first block tested all four combinations. Each row includes 16 scheduled runs. Both models read the same affected functions. Test runs are real comparisons with the untouched functions, with synthetic cases and separately withheld inputs.

| Workflow | Tokens | Uncached input | Requests | Seconds | Final checks | Original bytes |
|---|---:|---:|---:|---:|---:|---:|
| One tuple per failure, then submit and confirm | 47,880 | 34,671 | 51 | 98.14 | 16/16 | 15/16 |
| Group failures only | 40,317 | 31,304 | 48 | 94.13 | 16/16 | 16/16 |
| Return the patch only | 26,140 | 25,364 | 32 | 68.73 | 16/16 | 14/16 |
| Both changes | **23,405** | **22,683** | **32** | **65.65** | 16/16 | 16/16 |

**Ending with the patch accounts for most of the gain.** When both sides already grouped failures, returning the patch saved 41.9% of total tokens and 30.3% of time. Neither side retried. Conversely, when both sides already returned a final patch, grouping saved 10.5% of tokens. Its 4.5% time saving had an interval from −12.4% to +19.5%.

Grouping alone reduced the [issue text](diagnostics.json) from 2,952 to 2,282 o200k_base tokens across eight inputs. The input grew on two issues where each failure was different. On cl100k_base the total fell from 2,900 to 2,271. These local counts exclude tool descriptions, later prompts and generation. The tables above use the full CLI measurements.

### Is timing sensitive to one run?

- The first analysis used 4,000 paired bootstrap draws with the issue as the sampling unit. Both models and both blocks stay together. Repeating with 100,000 draws and a second seed gave **21.0% to 35.5%** time savings. An exploratory two-sided sign-flip test across the eight issue totals gave p = 0.0078. Model service load and caching can still vary.
- Removing any one issue left 24.7% to 30.7% savings in time. The 16 baseline-first pairs saved 28.3%, and the 16 combined-first pairs saved 28.5%. On four individual pairs the combined path took longer. Inspect those cells in the dashboard.
- Dropping both pairs in which the baseline retried leaves 30 pairs with 47.4% fewer tokens and 23.3% less time. This is a diagnostic check. The headline includes every retry.
- The single-file tasks saved 44.1% of tokens and 25.2% of time. The two-file tasks saved 54.4% and 30.7%. Complexity and prompt length also differed between those subsets.

## What the host actually checks

Each issue names one or two functions. A batch read returns numbered lines from a [pinned public MIT fixture](public.json) with one synthetic operator change per function. For example, the agent can propose the following repair for a duplicate-ID check.

```json
[["_valid_value",16,"!=","=="]]
```

The host validates the entire array before changing anything. It requires an observed function, an integer line, an exact old token and a permitted replacement. It rejects duplicate functions, missing edits and ambiguous occurrences. It only runs variants built locally from trusted functions and fixed operator families. It never compiles model text. The host discards the workspace after grading. A publicly failing or invalid submission permits one fresh attempt. Withheld results and byte equality cannot trigger a retry.

Of the 96 scheduled repairs across all conditions, 91 exactly restored the source. All five other repairs changed `len(runs) != n` to `len(runs) < n`. Every group contains at least one line, so the group count is at most the line count. The two expressions agree on this domain. We still count these as different source text. The untouched reference is available in this experiment because we seeded the bugs. A real issue rarely provides a known correct patch.

### How passing tests could mislead us

We tried **all 208 permitted single-function edits** against public and withheld checks. Of the 19 that passed the public suite, 12 were exact and seven were different. We found counterexamples to three of the seven. These were offline alternatives, never final live repairs.

| Alternative | Original public checks | Withheld checks | Follow-up witness |
|---|---|---|---|
| Lookup with `>=` instead of equality | Passed | Failed | An unrelated larger value changes an exact match. |
| Keep only exceptions that sort above the default | Passed | Passed | An exception of A under default B disappears. |
| Compare an ID list to its sorted set with `<=` | Passed | Passed | `[1,1,2]` is accepted despite a duplicate. |

The extra conditions were **designed after inspecting surviving edits**. We tested all positions in a three-value lookup, sparse exceptions above and below the default, and all 120 nonempty lists of up to four items over three IDs. Selected pre-existing repository tests caught the first two alternatives and missed the third. A [new regression test](../../tests/test_operator_regressions.py) now checks internal duplicates and each component of a dotted field path. The latter missed seed was at helper level. A later check can still reject that malformed path.

All four other differences have specific reasons to agree on valid inputs. Unique names cannot outnumber input names, a sequential handle allocation stops at its first missing index, a grouped nonempty field has at least one distinct value, and adjacent runs cannot outnumber lines. No general equivalence procedure is implied.

[Edit matrix](audit.json) · [Pre-existing test results](existing.json) · [Property checks](../../bench/finish_line/audit.py) · [Test runner](../../bench/finish_line/regression.py)

### A tiny grammar for two observed errors

Both retries involved Terra submitting correct operators for `_factor` and `lookup`. It used single quotes in one run and unquoted function names in the other. The JSON parser correctly rejected both. The retry sessions consumed 7,092 tokens and six model requests, all included above.

After collecting the observations, we built a finite [recognizer](../../bench/finish_line/spellings.py) for three spellings of the same edit array. We enumerated 9,360 forms including both edit orders. It maps only complete words back to previously allowed edits and preserves valid JSON escapes. In [offline replay](spellings.json) it retained the meaning of all 96 valid submissions and recovered both rejected ones. The two recovered patches passed the checks and matched the original bytes. We designed this grammar after seeing the errors. No live savings or reliability claim follows from the replay. The recognizer does not authorize a patch.

## Scope and prior work

We measured **98 physical Codex sessions, 246 model requests and 209,069 tokens** across the full study. The 32 paired comparisons above exclude the two intermediate first-block conditions. Wall time covers public reproduction, isolated thread creation, model service, tools, tests and grading. It excludes one shared server startup, public fixture retrieval and compilation of the trusted menu. The repository-wide test run was separate from the measured checks and overlapped the second block. The host machine and service were not exclusively reserved.

The agent interface is an experimental variable, as in Yang et al.’s [SWE-agent](https://arxiv.org/abs/2405.15793). Smith et al.’s [program repair study](https://people.cs.umass.edu/~brun/pubs/pubs/Smith15fse.pdf) motivates separate tests for patches that satisfy visible examples. The additional relation checks draw on [metamorphic testing](https://www.cs.hku.hk/data/techreps/document/TR-2017-04.pdf). We used our own bounded fixtures. This is neither a SWE-bench score nor a comparison with other coding assistants.

The next useful test is an unrelated project with naturally occurring defects, a fast baseline that already terminates on a tool result, and a grading suite written independently of the original fixes. Until then, keep this outside default agent behavior.

![Study 18 comparison](card.png)
