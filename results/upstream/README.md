# Study 19 · Same score, different bugs

**A shorter prompt saved 8,824 tokens across 40 matched pairs. It also lost a working fix.** The full and shorter views each passed 39 of 40 attempts. Inspecting the same issue on the same model exposed a loss on Luna and a gain on Terra. Neither the reliability rule nor the speed rule passed. We are keeping the full view as the default.

[Download Study 19 (.zip)](https://github.com/dmoliveira/glyphwire/raw/refs/heads/research/upstream-repairs/results/upstream/glyphwire-19.zip) · [One-page PDF](card.pdf) · [All 19 studies](glyphwire-studies.pdf) · [Share text](linkedin.txt) · [Reproduce](REPRODUCE.md)

[![One page showing the token totals, identical scores and two switches](card.png)](card.pdf)

## Can we save anything after removing the final round trip?

In [Study 18](../finish-line/), we saved the cost of a final model acknowledgment on seeded defects. Here, **every format already ends with the patch**. Each model received the affected Python function, a symptom description and small failing examples. It returned one JSON array of line replacements. We kept the original file intact outside those edits.

We ran 120 fresh, tool-free Codex threads across GPT-6 Luna and GPT-6.1 Terra. Each response produced a syntactically valid edit. There were 39 distinct proposed functions. We reviewed their diffs before running the selected project tests in fresh processes. No answer got a second attempt during measurement.

## First comparison · 80 responses

The [original protocol](PROTOCOL.md) designated the last row against the first as the primary comparison. Each format had 20 attempts. “Passed” means **every selected project test passed for the repair**. The extra cases were a later audit.

| Model view | Input | Output | Total | Saved | Passed | All checks | Generation |
|---|---:|---:|---:|---:|---:|---:|---:|
| Complete function | 11,006 | 1,240 | 12,246 | — | 20/20 | 20/20 | 89.1 s |
| Group identical example outcomes | 10,902 | 1,154 | 12,056 | 1.6% | 18/20 | 18/20 | 85.5 s |
| Remove prose only | 6,616 | 1,275 | 7,891 | 35.6% | 20/20 | 20/20 | 98.0 s |
| **Both changes** | **6,512** | **1,304** | **7,816** | **36.2%** | **17/20** | **16/20** | **90.9 s** |

Combining the changes lost one number-formatting repair and two iterator repairs. Both models used fewer tokens, yet the primary comparison failed the requirement to keep every passing repair. Grouping can reconstruct every example exactly. Even so, the model can interpret the two layouts differently. One sample per cell cannot distinguish a layout effect from model variability.

Removing prose hid the docstring, blank lines and standalone comments only in the model input. We verified the executable syntax tree on each of these ten views. A docstring can specify intended behavior. Omitting it is a lossy choice. Grouping on top saved only 75 more total tokens across all 20 attempts.

## Follow-up · 40 new responses, same issues

We chose the ungrouped shorter view after seeing the first results. We [froze the repeat](REPEAT.md) before collecting 40 new responses. We reversed issue order, model order within each issue and prompt order within each pair.

| Run | Full tokens | Short tokens | Saved | Full passed | Short passed | Lost / gained |
|---|---:|---:|---:|---:|---:|---:|
| Initial | 12,246 | 7,891 | 35.6% | 20/20 | 20/20 | 0 / 0 |
| Reversed | 12,330 | 7,861 | 36.2% | 19/20 | 19/20 | 1 / 1 |
| **Combined** | **24,576** | **15,752** | **35.9%** | **39/40** | **39/40** | **1 / 1** |

| Model across both runs | Full → short tokens | Saved | Passed | Generation time |
|---|---:|---:|---:|---:|
| GPT-6 Luna | 12,331 → 7,793 | 36.8% | 20 → 19 of 20 | 90.9 → 88.4 s |
| GPT-6.1 Terra | 12,245 → 7,959 | 35.0% | 19 → 20 of 20 | 83.8 → 91.5 s |

- **Lost on Luna.** A shorter-view `intcomma` patch handled huge integers but broke two previously passing cases for NaN and negative infinity.
- **Recovered on Terra.** The complete-function `addlist` patch still failed the iterator regression. The shorter-view patch converted the iterable to a list before checking whether it was empty.
- **38 pairs passed both ways.** Every one of the 32 changed prompts spent fewer tokens. The eight identical-input controls produced the same repaired functions. No comparison used extra turns.

Input fell from 22,012 to 13,232 tokens, a 39.9% reduction. Output fell from 2,564 to 2,520. The input difference explains 8,780 of the 8,824 saved tokens. There were no cache reads. This tests source presentation and a shared patch format. It makes no claim about changing a model’s internal computation.

## Did it get faster?

| Across 40 attempts per view | Full | Short | Change in time |
|---|---:|---:|---:|
| Generation | 174.76 s | 179.89 s | 2.9% more |
| Generation p50 / p95 / p99 | 4.16 / 6.42 / 7.63 s | 4.32 / 6.97 / 10.48 s | — |
| Project test processes | 285.66 s | 279.80 s | 2.1% less |
| Generation + tests | 460.42 s | 459.68 s | 0.2% less |

**No reliable speedup.** Generation was faster in only 16 of 40 pairs. Of the 38 that passed both ways, 22 were faster including testing. The 95% interval for time saved on those 38 pairs ranged from −13.6% to +8.0%. We measured prompt preparation and generation from thread creation through final reply, then separately timed a new pytest process per response. The sum excludes server startup, fixture setup, manual review and exploratory checks. Machine load varied during grading. These timings describe the local experiment. Deployed latency remains unmeasured.

The interval for total token savings across all pairs was **21.6% to 47.0%**. Leaving each project out in turn gave 30.8–39.8% savings in the first block and 31.3–40.0% in the second. Intervals use 100,000 paired bootstrap draws with seed 1919, sampling the ten issues and retaining both models and both run orders together. These describe sensitivity to issue mix. The same ten issues recur and the projects were deliberately selected.

## Which checks caught the errors?

| Check | Responses accepted | What it can establish |
|---|---:|---|
| Replay only the 27 examples supplied across the ten prompts | 120/120 | Every patch reproduced the visible answers |
| Selected upstream tests | 113/120 | Seven responses failed a project test |
| Additional behavior checks alone | 119/120 | One response differed from the maintainer on eight cases |
| **Require all three** | **112/120** | The extra checks caught a different failure |

The additional 145 inputs were designed after early model replies. We compared each distinct candidate with the maintainer revision for its issue. These checks complement the original tests. They missed all seven responses that failed the upstream tests. We scored repeated responses consistently by function digest. All 120 responses concern the same ten bugs.

**A small counterexample.** The `replace` function leaked padding when its input was empty. One edit dropped any `None` value. With input `[None]`, a predicate that always returns false and a window of one, the maintainer version returned `[None]` and the patch returned `[]`. All ten selected upstream tests passed. Run `python3 -m bench.upstream` to inspect that exact diff without executing it.

## What if the host asked for one more patch?

This is a retrospective replay. Start with one recorded answer and use the other recorded answer for the same model, issue and block only after a failed upstream test. Charge both requests. Count a success only if the chosen patch passes all three checks.

| Policy | Requests | Tokens | All checks |
|---|---:|---:|---:|
| Full only | 40 | 24,576 | 39/40 |
| Short only | 40 | 15,752 | 39/40 |
| Full first, short after a failure | 41 | 24,848 | 40/40 |
| **Short first, full after a failure** | **41** | **16,729** | **40/40** |

Starting short saved 32.7% compared with the opposite order at the same replayed score, or 31.9% compared with full only. The [matched comparison](audit.json) flags **one extra request** on Luna’s `intcomma` repair for short-first and one on Terra’s `addlist` repair for full-first. A live retry can give a different answer. This policy also needs independent tests able to trigger the retry. If they miss a problem, it remains undetected.

**Next test.** Freeze both orders before new data, use unseen projects and real conditional retries, and give both policies the same cap. Provide a check that existed before the fix to trigger the retry. Keep a separate, hidden maintainer suite for evaluation. Include functions whose docstrings carry requirements. Report lost passes, extra requests and actual elapsed time even when a policy saves tokens.

## Historical cases

The input contained the failing function and separate reproductions. No maintainer diff, upstream test file or commit identifier went to the model. On the parent versions 23 of 148 selected checks failed, with at least one failure per bug. On the fixed versions all 148 passed. These are subsets of the project suites.

| Project and fix | Function | Parent failures / selected tests |
|---|---|---:|
| [pytoolz/toolz · d2eba03](https://github.com/pytoolz/toolz/commit/d2eba0374a452c2b18fe188b04527e22bda3548c) | `interpose` | 1 / 2 |
| [mahmoud/boltons · c1c25da](https://github.com/mahmoud/boltons/commit/c1c25da365cf14878cf5317147e7a09b5d124df5) | `Bits.__init__` | 1 / 2 |
| [jpvanhal/inflection · f065930](https://github.com/jpvanhal/inflection/commit/f06593039c0675f8c44b7981ffe0d707062e29ae) | `camelize` | 1 / 8 |
| [more-itertools/more-itertools · 71e070b](https://github.com/more-itertools/more-itertools/commit/71e070b35d8c136484e91189719c2a4eccd36fc3) | `all_unique` | 1 / 6 |
| [python-humanize/humanize · 984526c](https://github.com/python-humanize/humanize/commit/984526c02448110a8392dde3f5e26096dfd7c729) | `intcomma` | 2 / 36 |
| [mahmoud/boltons · a1ea103](https://github.com/mahmoud/boltons/commit/a1ea1030ed85137e999c0bd9b11d16368d3ab241) | `OrderedMultiDict.addlist` | 1 / 2 |
| [more-itertools/more-itertools · 67fcf64](https://github.com/more-itertools/more-itertools/commit/67fcf640477c78605580f5ee703a54c73c1e7a8a) | `bucket.__init__` | 1 / 10 |
| [jpvanhal/inflection · 9326e91](https://github.com/jpvanhal/inflection/commit/9326e91a11676a020705e6668322d202e7eb17c2) | `parameterize` | 8 / 47 |
| [python-humanize/humanize · 08cf2c3](https://github.com/python-humanize/humanize/commit/08cf2c3026cfd7c553e397e1d91ea069eb2a4978) | `fractional` | 5 / 25 |
| [more-itertools/more-itertools · af341af](https://github.com/more-itertools/more-itertools/commit/af341af7fd98bd77246930eed7260ee64f83201e) | `replace` | 2 / 10 |

These are localized one-function repairs with a supplied location. We saw the historical fixes while preparing examples. Public code may also have appeared in training. For `OrderedMultiDict` we evaluated only the implementation in `dictutils`. Results do not establish reliability for searching a repo, changing multiple files, unseen languages or unsupervised edits.

## Related work and evidence

- [BugsInPy](https://arxiv.org/abs/2401.15481) and [SWE-bench](https://arxiv.org/abs/2310.06770) motivate using historical defects and executable project tests. We selected the cases independently. These scores apply only to this study.
- [Smith et al. on repair overfitting](https://people.cs.umass.edu/~brun/pubs/pubs/Smith15fse.pdf) motivates separating the tests used during repair from the checks used for evaluation.
- [LongCodeZip](https://arxiv.org/abs/2510.00446) studies ranking functions and blocks for long code contexts. Our comparison uses a fixed line filter on a single located function. There is no learned ranker.
- [Source revisions and hashes](pins.json) · [Original licenses](licenses/) · [Preflight](preflight.json) · [Prompt cases](probes.json) · [Experiment code](../../bench/upstream/)
- [First responses](trials.jsonl) · [Grades](grades.jsonl) · [Analysis](summary.json) · [Reversed responses](repeat.jsonl) · [Reversed grades](repeat-grades.jsonl) · [Paired results](replication.json)
- [Visible example outcomes](visible.json) · [Behavior checks](extra.json) · [Reversed checks](repeat-extra.json) · [Audit and fallback accounting](audit.json)

Extract the ZIP and open `index.html` in a browser for the offline D3 report. From a checkout, `python3 -m bench.upstream.verify --quick` checks the 120 records without a model account or an install. See the [reproduction guide](REPRODUCE.md) for the full analysis and test runs.
