# Study 20 · Can one retry protect a shorter prompt?

**24.8% fewer tokens, 2.2% more measured time.** Starting with the shorter function passed **44 of 48** repairs. Starting with the full function passed **46**. One extra attempt rescued only two of seven failures. Keep the full function as the default. The strongest candidate for a larger test is GPT-6.1 Terra, which kept all 24 passes while using 29.2% fewer tokens.

[Download the offline dashboard and share kit](https://github.com/dmoliveira/glyphwire/raw/635bb02957f31f62a94ed778e03a744b52d16733/results/fallback/glyphwire-20.zip) · [Detailed tables](TABLES.md) · [Twenty studies](glyphwire-studies.pdf) · [Share graphic](card.png) · [LinkedIn draft](linkedin.txt) · [Reproduce](REPRODUCE.md)

[![Two prompt orders on 12 real bugs, including actual second attempts](card.png)](card.pdf)

## From a replay to a live experiment

[Study 19](../upstream/) paired two independently recorded answers after the fact. A short prompt followed by a full one on failure would have passed every case in that sample. This time we ran the policy live on **12 different bugs in six new Python projects**. The model had to generate the second patch when the first failed.

Both policies got the affected function, a problem description and one example. Both used the same line-edit language. The short view hid docstrings, standalone comments and blank lines. We verified that each shorter view preserved the executable syntax tree. We kept the actual source file intact apart from the suggested edits.

1. Start with either the complete function or the short view.
2. Run the proposed patch against the reproducer and checks of prior working behavior in a fresh WebAssembly guest.
3. On failure, start a fresh thread with the other view and the original symptom. No previous answer or diagnostic goes into the main retry. Stop after this attempt.
4. After all model calls in both blocks, grade each attempt against the held-out cases. The last patch must pass both sets of checks.

We [fixed the protocol](PROTOCOL.md) before live inference. The 96 jobs pair two policies on GPT-6 Luna and GPT-6.1 Terra. The second block reverses the first scheduling order. We counted all 103 calls, including failed edits and retries. The 48 matched pairs share 12 issues and are correlated.

## What did the second chance cost?

| First view | First pass | Retries | Recovered | Final pass | Calls | Total tokens |
|---|---:|---:|---:|---:|---:|---:|
| Full | 45/48 | 3 | 1 | 46/48 | 51 | 42,779 |
| Short | 43/48 | 4 | 1 | 44/48 | 52 | 32,167 |

Both policies passed the same 44 jobs. Full first solved two more. Neither solved the last two. One short-first repair took an extra turn to reach the same passing grade. This misses our [reliability criteria](PROTOCOL.md).

The initial answers cost 40,359 tokens with full first and 29,118 with short first. Retrying cost another 2,420 and 3,049 respectively. Short-first savings fell from 27.9% on initial answers alone to **24.8%** after retries.

**Where the savings came from.** Input fell from 39,606 to 28,177 tokens, with zero cache reads. Output rose from 3,173 to 3,990. The 11,429 input tokens saved paid for 817 extra output tokens, leaving a net saving of 10,612. This experiment changed source presentation and control flow. It cannot tell us how a model reasons internally.

| Model | Full first | Short first | Tokens, full → short | Fewer tokens | More time |
|---|---:|---:|---:|---:|---:|
| GPT-6 Luna | 22/24 | 20/24 | 21,935 → 17,408 | 20.6% | 2.3% |
| GPT-6.1 Terra | 24/24 | 24/24 | 20,844 → 14,759 | 29.2% | 2.2% |

Each block produced 23 passes for full first and 22 for short first. Token savings were 23.5% in the first block and 26.1% in the reverse block. Across just the 44 pairs that passed both ways, short first saved 27.8% of tokens and took 1.2% longer.

## Timing and reliability

The measured clock starts at prompt construction and ends at the host decision, summed over actual attempts. It includes fresh inference threads, the source copy, syntax and scope checks and guest startup. Setup, log writes between attempts and independent grading are excluded.

| Component across 48 jobs | Full first | Short first |
|---|---:|---:|
| Prompt and generation | 221.74 s | 236.07 s |
| Local checks | 434.43 s | 434.64 s |
| Total | 656.18 s | 670.70 s |

Generation took 6.5% longer in aggregate. Host load changed substantially. For example, checking four patches to the same path-joining function took about 11 seconds each in block one and 18–40 seconds in block two. Timing on a less loaded host may differ. The second block reversed the schedule to reduce sensitivity to order.

We resampled whole issues 100,000 times, keeping the two models and two blocks together. The 95% bootstrap interval for token savings was **16.3% to 33.5%**. Leaving out any one project still gave 18.2% to 26.8% savings. For total time the interval ranged from **17.5% slower to 11.8% faster**. We have no reliable evidence of a speedup. [Timing distributions and sensitivity checks](TABLES.md)

## What failed and why

**The host accepted a broken patch.** In job 82, Luna changed how `pydash.replace` handles a regular expression at the end of a string. It forced a negative replacement count to one. The example and all local checks passed, so the retry never ran. This held-out case caught the regression.

```python
p.replace('42', re.compile(r'\d*'), '!', from_end=True, count=-1)
# Expected '42'. The proposed patch returned '!'.
```

**One loss happened on identical prompts.** There was nothing to trim in two functions. In job 9, Luna produced windows that were too wide in Funcy’s `_cut_iter`. The second attempt also failed. The matched full-first run passed on byte-identical input. The models passed 8/8 versus 7/8 on these controls and 38/40 versus 37/40 where the prompt actually changed. We cannot attribute both losses to trimming.

**A second try repeated the same error.** In both blocks, Luna failed the rounding example with either starting view. Changing the decimal shift still missed the integer case `ceil(300000, -5)`. Terra recovered a rounding failure on its second attempt. The other recovery was Luna’s edit for Greek final sigma in job 18.

## Two small follow-ups

We [specified these after seeing early failures](FOLLOWUP.md). Neither changed a primary grade. The follow-ups are exploratory and use selected failures.

**Does a compact vocabulary help after failure?** We selected the first initial failure for each issue and model. We made eight new calls, giving the model its previous answer and the same diagnostic facts in either plain English or compact rows. The original retry is included for context. These costs cover the second call only.

| Retry message | Input | Output | Total tokens | Passed |
|---|---:|---:|---:|---:|
| Original, no feedback | 2,672 | 356 | 3,028 | 2/4 |
| English | 3,025 | 479 | 3,504 | 4/4 |
| Compact rows | 3,005 | 353 | 3,358 | 3/4 |

The compact format saved only **20 input tokens** across four calls. It lost Luna’s rounding repair. On the three repairs that passed both ways, total cost was 2,389 tokens in English and 2,384 with compact rows. A five-token difference on three successes gives little reason to teach the agent a new error vocabulary.

**Can the host fix formatting locally?** In job 18, converting quoted decimal line numbers to integers made the original patch pass every check. That could have avoided an 864-token retry. In job 25, removing one surplus bracket made the response valid JSON, but the patch still failed the rounding example. The [parser replay](normalized.json) credits no savings to the live trial.

## What we would change next

Test three changes separately on new projects. First, accept a quoted line number only when it has a canonical positive decimal representation and passes all existing edit checks. Second, check more boundary values for behavior the patch must preserve, including zero and negative counts. Third, send the exact failing example and observed result in plain English when a second attempt is necessary. Reserve separate tests for grading, and count the extra checks and messages in both time and tokens.

For Terra, repeat the short-first comparison on more distinct bugs under steadier load. For Luna, run identical-input controls alongside the new checks so we can estimate how often repeated generation alone changes the outcome.

## Evidence and limits

Each issue has one supplied example and several local checks. We reserved 65 additional cases adapted from maintainer regression tests. The [case guide](CASES.md) links each change, test source and relevant research. The original versions differed from the fixes on all twelve public examples and 48 of the 65 held-out cases. All 41 prior-behavior controls agreed on both versions.

We deliberately chose local repairs and inspected the historical changes. The independent tests are small API-level subsets of the projects’ suites. Public source may be present in training. Some prompts reveal most of the required behavior. A successful grade does not establish correctness on every input, safety of an arbitrary patch, or savings during repository search and multi-file changes. No production default changed.

- [Live attempts](live.jsonl) · [Independent outcomes](grades.jsonl) · [Paired analysis](summary.json) · [Cost and latency tables](TABLES.md)
- [New feedback calls](feedback.jsonl) · [Feedback outcomes](feedback-grades.jsonl) · [Parser replay](normalized.json) · [Combined audit](audit.json)
- [Pinned revisions](pins.json) · [Preflight](preflight.json) · [Source notices](licenses/) · [Code](../../bench/fallback/) · [Reproduction guide](REPRODUCE.md)

Run `python3 -m bench.fallback --job 18` for a recorded retry or `python3 -m bench.fallback.verify --quick` to check the archive with the standard library. To explore without installing anything, extract the ZIP and open `index.html`.
