# Study 22 · What should a source tool send back?

**Trimming numbered source saved 34.0% of all model tokens.** Both GPT-6 Luna and GPT-6.1 Terra restored the original module on every primary job. The agents were fixing deliberate one-line changes in known files. They had little opportunity to demonstrate an accuracy difference. Speed remains uncertain.

[Offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/e8c0347c71c6db3eb16648e42478e172309a39d4/results/workflow22/glyphwire-22.zip) · [All 22 studies](glyphwire-studies.pdf) · [Detailed tables](TABLES.md) · [Graphic](card.png) · [LinkedIn draft](linkedin.txt) · [Run locally](REPRODUCE.md)

[![Study 22 compares full modules, trimmed modules and a second example. All three workflows passed 16 of 16 jobs.](card.png)](card.pdf)

Extract the ZIP and open `index.html`. Compare both models, see the costs before and after the source read, inspect every prompt and patch, then check which original project tests detected each planted defect.

## What changed from the last study?

In [Study 21](../edits/), the agent received a function directly. Here a fresh Codex CLI thread gets a symptom and examples. It must **call a source tool, read a complete Python module view, identify the affected lines and return an edit**. The checker applies the proposal in memory. A separate CPython guest executes the module, including its other functions. A second pass runs the reserved checks. The host knows the module and enforces the allowed function boundary without revealing line numbers in the initial problem.

We [froze the protocol and fixtures](https://github.com/dmoliveira/glyphwire/commit/35bd2e8bf0b325d185bfc535dff31937334b4b34) before the first call. The four projects were outside the previous three repair samples. We introduced two defects per project and used the unmodified upstream version to establish expected behavior. Every planted defect failed both demonstration inputs and at least one reserved input.

| Source sent by the tool | Jobs passed | Model turns | Total tokens | Savings vs full | Elapsed |
|---|---:|---:|---:|---:|---:|
| Full numbered module | 16/16 | 32 | 31,767 | — | 235.7 s |
| Trimmed numbered module | 16/16 | 32 | 20,978 | 34.0% | 246.7 s |
| Trimmed plus second example | 16/16 | 32 | 21,909 | 31.0% | 226.9 s |

Across the 48 jobs there were 48 source reads and 96 model turns. No input cache reads were reported. All 48 final modules matched the original source bytes. The combined workflow also specified an explicit line range on retry. **No retry was triggered**, so this trial tells us nothing about the effectiveness of that feature.

| Model | Full tokens | Trimmed | Combined |
|---|---:|---:|---:|
| GPT-6 Luna | 15,913 | 10,518 | 10,985 |
| GPT-6.1 Terra | 15,854 | 10,460 | 10,924 |

## Where the savings came from

The agent wrote almost the same amount in every workflow. Output totals were 607, 606 and 609 tokens. The saving came from shortening the source the model read. The filter retains original line numbers and inline comments. It hides docstrings, standalone comments and blank lines after checking the executable syntax tree. Four files went from 218, 135, 115 and 54 lines to 110, 52, 31 and 30 visible lines.

The second example cost **931 tokens** on top of trimming across 16 repairs. It appeared twice in context, once when requesting the tool and once when reading its answer. This sample had no remaining failures to recover. The [earlier, deliberately difficult sample](../edits/CONTRAST-RESULTS.md) recorded gains from an extra example. Save that budget for cases where a second example expresses a different requirement.

## What if the host already knows the file?

In a [separate follow-up](PREFETCH.md) we removed the request for the one known file. The host put the same trimmed module and both examples in the first message. Each model tried each defect in a fresh thread. The comparator is the first Combined attempt on the same bug and model.

| Source delivery | Passes | Model turns | Tokens | Session seconds |
|---|---:|---:|---:|---:|
| Read tool | 16/16 | 32 | 21,909 | 104.5 |
| Supplied directly | 16/16 | 16 | 14,918 | 77.6 |

Direct input saved **31.9%** against Combined in aggregate and used fewer tokens on all 16 pairs. Fifteen replies restored the original bytes. One used different quotation marks, and its module passed all ten checks in the guest. The identical modules reused their recorded reference outcomes. The inline sessions finished sooner on 13/16 pairs, with 25.7% less total session time. They ran later under different load. Session time omits the host checker and differs from the main elapsed clock.

Against the full-source tool total, inline input used **53.0% fewer tokens**. That descriptive comparison changes three things at once. It combines trimming, a second example and direct delivery. It assumes the file is always necessary. Sending an unnecessary file would waste its entire input cost.

All told, the primary and follow-up experiments covered **64 sessions, 112 model turns and 89,572 tokens**. The 16 inline sessions are excluded from the primary totals.

## Did the upstream tests detect these regressions?

We added a separate replay after the main study began. We used **one test file per project** from the same revisions. All 70 test cases passed on their original modules. They caught 5/8 planted bugs. The other three demonstrate why the host should first check whether a test actually fails on the faulty version.

| Module | Original tests passed | Seeded change | Tests that failed |
|---|---:|---|---:|
| pytimeparse | 53/53 | Reversed sign check · wrong handling of clock fields | 48 · 2 |
| h11 | 6/6 | Allowed non-ASCII text · dropped named groups | 1 · 1 |
| Pillow | 3/3 | Ignored read offset · reversed byte order | 0 · 1 |
| ItsDangerous | 8/8 | Kept base64 padding · ignored requested text encoding | 0 · 0 |

For example, base64 with padding still round-trips correctly. A round-trip test alone cannot require an unpadded representation. The direct example for `base64_encode("a")` checks the bytes the caller actually receives.

The guest loaded the four pinned test files from memory. An adapter implements the expected-exception and parameterization features used in those files. Identical module bytes share a single upstream outcome. These are selected files, with no claim about complete upstream suites. [Per-test observations](upstream.json) · [Mapping to jobs](upstream-summary.json) · [Pinned tests](upstream-tests.json) · [Notices and sources](NOTICES.md)

## What the results support

Trimming used fewer tokens in all 16 matched pairs. Across 256 ordered resamples of the four projects, the 95% interval for savings was 22.5% to 40.7%. Leaving one project out at a time gave 30.9% to 37.8%. The combined workflow also saved tokens across all 16 pairs, with a 95% interval of 18.0% to 37.9%.

Both workflows cleared the [predeclared criteria](PROTOCOL.md) for a larger trial. Neither established speed. Trim took 4.7% more elapsed time than Full, with an interval from 18.4% slower to 3.8% faster. Combined took 3.7% less time, with an interval from 9.1% slower to 14.7% faster. The host was heavily loaded. These intervals describe a selected sample of four projects, with repeated observations within each project.

Our sample is small and the defects are controlled. Real sessions must often identify the right file, make several changes and preserve behavior described only in prose. Past studies found cases where trimming lost a valid repair. The results measure visible agent communication and host checking. They cannot establish savings inside a model's private reasoning.

**Use the filter as an experiment.** The read-only [local command](REPRODUCE.md#try-the-view-on-your-code) shows the exact numbered text that a host could supply. Production defaults are unchanged. The next useful comparison is on historical multi-file failures where the host has to decide whether it knows enough to supply a file directly. Charge incorrect guesses, recovered context, additional tool calls and failed attempts.

[Study design](PROTOCOL.md) · [Follow-up design](PREFETCH.md) · [Implementation](../../bench/workflow22/) · [Replay and validation](REPRODUCE.md)
