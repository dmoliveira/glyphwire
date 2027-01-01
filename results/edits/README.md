# Study 21 · How much of a patch should an agent write?

**Keeping line numbers and hiding prose saved 23.4% of total tokens.** It preserved every repair the full prompt got right and solved three more. All 48 trimmed patches passed the local tests, but independent checks caught three errors. This format remains experimental.

[Download the interactive dashboard and share kit](https://github.com/dmoliveira/glyphwire/raw/c54e9fcabc2e2d73ad6359737dd322740313e3d3/results/edits/glyphwire-21.zip) · [All 21 studies](glyphwire-studies.pdf) · [Tables](TABLES.md) · [Share graphic](card.png) · [LinkedIn draft](linkedin.txt) · [Reproduce](REPRODUCE.md)

[![Study 21 compares full lines, trimmed lines and exact text on 24 bugs. Trimmed lines used 17,851 tokens and passed 45 of 48 repairs.](card.png)](card.pdf)

Extract the ZIP and open `index.html`. Compare any two formats, filter by model or source, and inspect the original prompt, response, diff and failed tests for every job. The dashboard works offline. The source links open GitHub.

## What did the agent see?

A pluralizer printed “1.5 hour”. The agent got the function, a symptom and one failing example. With line numbers it could replace line 291. With the exact-text format it could use a small piece of the source itself as the address. GPT-6 Luna returned this patch.

~~~json
[["math.floor(float(count))", "float(count)"]]
~~~

The host checked that the old text occurred exactly once in the visible executable body, applied the replacement in memory, checked the structure and ran tests in an isolated guest. On this example, Luna spent **438 tokens with full lines, 256 with trimmed lines and 242 with exact text**. All three passed.

Across the study we used GPT-6 Luna and GPT-6.1 Terra through Codex CLI on 24 historical Python defects in 14 projects outside our previous two samples. Each model tried all three formats once on every function in balanced orders. The host could request one correction with the complete source and a diagnostic. The [protocol](PROTOCOL.md) was [frozen before scoring](https://github.com/dmoliveira/glyphwire/commit/f0322ae).

| Format | First pass | Retries | Final pass | Local passes that failed independent checks | All tokens | Tokens per passing repair¹ | Total seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full numbered source | 41/48 | 3 | 42/48 | 4 | 23,314 | 555 | 537.55 |
| Trimmed numbered source | 45/48 | 0 | **45/48** | 3 | **17,851** | **397** | 493.70 |
| Exact text on trimmed source | 42/48 | 3 | 44/48 | 3 | 17,949 | 408 | 548.73 |

¹ All reported input and output token counts in the arm, including failures and retries, divided by the number of passing repairs. No cached input was reported. These counts measure usage in tokens.

| Model | Full | Trimmed | Exact | Trimmed savings vs full |
|---|---:|---:|---:|---:|
| GPT-6 Luna | 19/24 · 11,970 | 22/24 · 8,936 | 21/24 · 9,329 | 25.3% |
| GPT-6.1 Terra | 23/24 · 11,344 | 23/24 · 8,915 | 23/24 · 8,620 | 21.4% |

The primary comparison covers **144 jobs and 150 requests**. Trimmed lines saved tokens on 41 of 48 matched pairs. The 95% bootstrap interval for total savings was **13.8% to 32.5%**, resampling whole bugs with both models together 100,000 times. Leaving out one project at a time gave savings from 17.9% to 25.2%. The sample was selected for portable, localized repairs. These intervals describe that sample.

**Speed remains uncertain.** Trimmed lines finished faster in 28 pairs, using 8.2% less time in aggregate. The interval ran from 2.3% slower to 17.0% faster. On 42 jointly successful pairs it ran from 0.9% slower to 19.5% faster. Host load was high and variable. Time includes generation and the local checker, which accounted for 241 seconds of the trimmed run. Setup and independent grading are excluded.

## Why the shortest prompt lost its lead

Full and trimmed line edits used the same instructions. Trimming removed the docstring, blank lines and standalone comments after checking that the remaining executable syntax tree matched. On 20 functions with removable text, total savings were 26.3%. On four functions the numbered prompts were identical. Input savings were zero and total tokens still varied by 1.8%.

On the initial requests, exact text cost **16,362 tokens** against **17,851** for trimmed lines. Its three retries cost another **1,587 tokens**. It remained cheaper on 40 of the 48 individual jobs. Across all jobs it saved 778 input tokens and spent 876 more output tokens, ending **98 tokens higher**. The small difference is inconclusive. The interval for savings versus trimmed lines spans −13.9% to +9.2%.

- Both models tried to change `obj.__class__` in Jinja. It appeared four times. The host rejected the ambiguous request and both passed after an extra call. Jobs 129 and 131 needed those additional turns to tie the numbered formats.
- Job 87 mishandled cell `Z0` and then raised the wrong exception class. Ignoring exception classes would change only this final grade. The main scores keep the strict rule.
- Counting the visible messages once per bug with two different tokenizers attributed 1,938 saved tokens to omitted lines, 679 to removing the remaining line numbers and 384 to shorter instructions. This [separate calculation](TABLES.md#where-visible-prompt-tokens-went) excludes provider framing, output and retries.

## What the tests missed

Each original function failed its public example and agreed with the maintainer on six preservation tests. The 312 reserved inputs included 142 where the fix changed behavior. The seven live checks missed ten patches across all formats. **Every missed patch disagreed only on behavior that needed to change.**

| Missed behavior | Patches | What failed |
|---|---:|---|
| Packaging compatibility tags | 1 | The fix covered x86-64 and missed other architectures. |
| ISO clock parsing | 3 | A trailing colon without seconds still passed. |
| Optional arguments | 6 | Deprecation added an exclamation mark and triggered a second pair of brackets. Both models made this mistake in every format. |

This explains why adding preservation checks gave little protection here. In a [separate test with altered functions](SELECTION.md), six checks caught 73 of 104 distinct synthetic failures. Two checks selected using the original implementation caught 47, compared with 39 for the ordinary pair. Random pairs reached at least 47 in 33.4% of possible selections. **All six caught zero of the ten real misses.**

## Can a few extra tokens buy reliability?

We [froze a second comparison](CONTRAST.md) after reviewing those misses. Both models tried each prompt on all three affected functions and three previous successes. We collected 36 fresh replies without retries and graded them on **96 new inputs**. The new inputs were withheld from the prompts. The extra example and rule were chosen with knowledge of previous failures.

| Trimmed prompt | Previously affected | Controls | Total passed | Total tokens |
|---|---:|---:|---:|---:|
| Original, run again | 2/6 | 6/6 | 8/12 | 5,315 |
| One extra example | 4/6 | 6/6 | 10/12 | 5,617 |
| One short requirement | 3/6 | 6/6 | 9/12 | 5,286 |

The second example cost **302 additional tokens** over twelve jobs. Both additional passes came from Luna. Terra gained one with the short rule. A remaining clock failure involved a colon just before a time zone. One example can leave nearby behavior unspecified. This is a selected pilot with human-provided requirements. [See all matched outcomes](CONTRAST-RESULTS.md).

### What else did we try?

- **Retry instructions.** On the same six failed starts, the original diagnostic and a fresh no-feedback call each recovered 3/6. Giving the allowed body lines, protected regions and precise failure recovered 6/6 in English and 6/6 in compact fields. Fields cost 3,063 tokens against 3,085 for English. Specificity looks more promising than abbreviations. The two explicit variants ran later on selected cases.
- **Separate documentation review.** Five rejected proposals on three jobs contained valid body edits alongside docstring changes. All five bodies passed independently. A local split could have avoided 1,402 retry tokens on three first attempts. That saving is hypothetical. Silently leaving inaccurate documentation would create a different problem.
- **Counted replacements.** Allowing an exact occurrence count saved 5.5% in a 16-call pilot. Both formats passed 7/8. One previous failure improved and another broke when Terra counted five occurrences of a four-use expression. The host correctly rejected it. No protected branch changed on the two constructed controls.

[Retry and repetition results](SECONDARY.md) · [Retry design](FOLLOWUP.md) · [Counted replacement design](COUNTED.md)

## Try it without a model

~~~sh
python3 -B -S -m bench.checked_edits --job 3 --matched
python3 -B -S -m bench.checked_edits --job 25 --matched
python3 -B -S -m bench.checked_edits.verify --quick
~~~

The [local preview tool](REPRODUCE.md#try-a-local-edit-preview) supports trimmed numbered lines and exact text. It checks the source binding and produces a diff without modifying files or running the module. A separate replay reproduced all 48 trimmed diffs. Replaying the 48 exact-text proposals three times reproduced the structural decisions on all 144 attempts. Median preparation and preview together took 5.8 ms in-process. That excludes model time, process startup and behavioral tests.

## Evidence and decision

The [main ledger](live.jsonl) contains 59,114 tokens. Six controls, twelve further diagnostic calls, sixteen counted-edit calls and 36 prompt comparisons bring the complete study to **220 requests and 88,860 tokens**. Follow-ups never enter the main estimates. [Detailed results](TABLES.md) · [Source and test notices](NOTICES.md) · [Prior work](RESEARCH.md) · [Reproduction](REPRODUCE.md) · [Implementation](../../bench/checked_edits/)

A second pass through isolated guests reproduced the live observations and every archived grade for the 150 primary requests and six controls. A clean checkout reproduced the full statistical report and ZIP contents. The repository suite passed 515 tests. Headless Chromium verified 261 dashboard states at each of three widths, including all 144 jobs.

We supplied the affected function and a failing example. Adapters executed extracted functions in an isolated Python guest. We did not test repository search, full upstream suites, hidden reasoning or autonomous file changes. Public examples may be familiar from training. [Study 20](../fallback/) found lost repairs with a shorter view under a different policy. We retain that evidence.

**Keep this opt-in.** No format met the predeclared reliability screen. For the next independent trial, preserve line numbers, request a second example from trusted requirements when available and spell out the editable lines on retry. Freeze those choices before seeing any maintainer fix. Count the effort to obtain examples and test full repository behavior before recommending a default.
