# Glyphwire · All primary comparisons

[Three-page summary](https://dmoliveira.github.io/glyphwire/summary/) · [PDF](glyphwire-summary.pdf) · [Excel](glyphwire-results.xlsx) · [CSV](benchmarks.csv) · [Original experiments](https://dmoliveira.github.io/glyphwire/) · [Native CLI trials](https://dmoliveira.github.io/glyphwire/native/) · [Install](https://dmoliveira.github.io/glyphwire/install/)

**32 studies** · 10,876 attempts · 13,288 model turns · 5,628,657 total tokens. Each attempt counts once in this inventory. It includes every arm, repetition and failure, excluding warm-ups, scripted checks and direct commands.

**The clearest use case is repeated data.** With a local Qwen3 4B model choosing a CI tool, the compact log used 23.9% fewer tokens and took 8.7% less time. Both formats scored 96/96. When the task changed to proposing a Python repair, the compact log lost six correct answers.

| Passed | Timing unclear | Failed |
|---:|---:|---:|
| 7 | 3 | 22 |

A pass requires fewer tokens and less time across all pairs **and** pairs correct in both formats. The lower 95% bound on time saved must be positive in both sets. A lost pass, a new unsafe proposal or an extra turn at equal or better correctness fails the comparison. A timing interval that includes zero can leave an otherwise passing result unclear.

### What a token count misses

| Check on the complete runs | Primary comparisons |
|---|---:|
| Fewer tokens | 30 of 32 |
| Less elapsed time | 30 of 32 |
| Both totals fell | 28 of 32 |
| Both fell but an answer, risk or turn check failed | 18 of 28 |

**21 studies lost a previously correct answer.** In 8 of them, total accuracy stayed the same or improved because different questions passed. In the full archive, 6 studies had extra turns at equal or better accuracy and 8 had a new risky reply. These counts overlap. A risky reply is a scoring flag. It does not mean a tool ran.

The signed percentages below refer to changes in total tokens and elapsed time. **A minus sign means a reduction.** The last numeric column gives the paired 95% interval for the elapsed change. Lost and gained count individual passes that changed. Extra counts flagged pairs. The studies overlap in tasks and use different timing boundaries. Their pass count does not estimate success on a new workflow.

## 01–29 · Original archive

These rows use the primary `brief` comparison for each study. Studies 7 and 8 use the designated edit subset. The routing comparison against English in the PDF is secondary. In studies 23 and 24 the benchmark initiated the MCP call. In study 29 the model chose the tool.

| # | Study | Correct | Lost / gained | Extra | Tokens | Time | 95% interval | Result |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | [Fixed commands](../../results/primary/report.md) | 78 → 56 / 96 | 22 / 0 | 0 | −27.1% | −26.3% | −36.6% to −15.5% | Failed |
| 2 | [Local labels](../../results/bound-dev/report.md) | 20 → 14 / 32 | 12 / 6 | 2 | −26.0% | +2.0% | −20.2% to +33.7% | Failed |
| 3 | [Revised prompts](../../results/linked-dev/report.md) | 24 → 18 / 32 | 6 / 0 | 0 | −5.8% | −28.3% | −46.4% to −11.5% | Failed |
| 4 | [Mixed agent](../../results/holdout/report.md) | 56 → 56 / 80 | 8 / 8 | 6 | +8.8% | −11.6% | −27.9% to +7.4% | Failed |
| 5 | [No grammar](../../results/free/report.md) | 16 → 28 / 40 | 6 / 18 | 6 | −5.3% | −24.8% | −50.2% to +12.9% | Failed |
| 6 | [Cached repairs](../../results/cached/report.md) | 8 → 10 / 16 | 0 / 2 | 2 | +15.1% | −39.6% | −63.0% to −5.5% | Failed |
| 7 | [Selected line](../../results/edit/report.md) | 72 → 56 / 72 | 16 / 0 | 0 | −16.0% | −51.0% | −60.9% to −39.7% | Failed |
| 8 | [Fresh edits](../../results/confirmation/report.md) | 58 → 40 / 72 | 18 / 0 | 0 | −14.4% | −44.8% | −52.5% to −35.7% | Failed |
| 9 | [Read-only routing](../../results/selection/report.md) | 92 → 96 / 96 | 0 / 4 | 0 | −6.9% | −17.5% | −27.3% to −6.1% | Passed |
| 10 | [Tool data filter](../../results/records/report.md) | 48 → 48 / 48 | 0 / 0 | 0 | −38.2% | −23.4% | −30.5% to −15.5% | Passed |
| 11 | [Menu without grammar](../../results/instructions/report.md) | 42 → 52 / 96 | 12 / 22 | 0 | −15.5% | −16.8% | −34.5% to +4.7% | Failed |
| 12 | [Project navigation](../../results/repository/report.md) | 46 → 46 / 56 | 4 / 4 | 0 | −6.8% | −9.8% | −21.5% to +5.5% | Failed |
| 13 | [Short instruction](../../results/guided/report.md) | 66 → 62 / 96 | 18 / 14 | 2 | −23.4% | −32.2% | −45.6% to −16.7% | Failed |
| 14 | [Six tool settings](../../results/transfer/report.md) | 188 → 180 / 192 | 8 / 0 | 0 | −40.7% | −12.4% | −20.9% to −3.2% | Failed |
| 15 | [Only two tools](../../results/selective/report.md) | 284 → 284 / 288 | 0 / 0 | 0 | −25.5% | −4.0% | −11.0% to +3.7% | Unclear |
| 16 | [ID vectors](../../results/grids/report.md) | 96 → 50 / 96 | 46 / 0 | 0 | −57.3% | −34.9% | −41.3% to −28.0% | Failed |
| 17 | [Log templates](../../results/journal/report.md) | 94 → 86 / 96 | 8 / 0 | 0 | −62.8% | −50.2% | −57.0% to −42.0% | Failed |
| 18 | [IDs with values](../../results/rowgrids/report.md) | 96 → 96 / 96 | 0 / 0 | 0 | −61.4% | −33.4% | −38.7% to −27.6% | Passed |
| 19 | [Rows of values](../../results/rowlogs/report.md) | 88 → 88 / 96 | 6 / 6 | 0 | −75.8% | −38.1% | −49.5% to −25.3% | Failed |
| 20 | [Keep log labels](../../results/labellogs/report.md) | 90 → 92 / 96 | 0 / 2 | 0 | −67.3% | −55.2% | −62.6% to −45.6% | Passed |
| 21 | [Real MCP client](../../results/host/report.md) | 96 → 94 / 96 | 2 / 0 | 0 | −60.7% | −42.7% | −48.2% to −36.8% | Failed |
| 22 | [Numeric guard](../../results/guarded/report.md) | 96 → 94 / 96 | 2 / 0 | 0 | −48.9% | −25.4% | −33.5% to −17.0% | Failed |
| 23 | [Structured logs](../../results/logclient/report.md) | 96 → 96 / 96 | 0 / 0 | 0 | −67.0% | −56.0% | −62.2% to −47.7% | Passed |
| 24 | [Typed lookup](../../results/lookclient/report.md) | 96 → 96 / 96 | 0 / 0 | 0 | −45.3% | −28.8% | −35.9% to −21.0% | Passed |
| 25 | [Git navigation](../../results/symbols/report.md) | 92 → 92 / 96 | 4 / 4 | 0 | −31.3% | −23.9% | −30.7% to −15.7% | Failed |
| 26 | [1.5B · Logs](../../results/coder-logs/report.md) | 58 → 58 / 96 | 4 / 4 | 0 | −66.7% | −36.9% | −49.8% to −20.8% | Failed |
| 27 | [1.5B · Lookup](../../results/coder-lookup/report.md) | 42 → 34 / 96 | 20 / 12 | 0 | −45.0% | −27.6% | −37.5% to −17.1% | Failed |
| 28 | [1.5B · Git](../../results/coder-git/report.md) | 46 → 48 / 96 | 10 / 12 | 0 | −31.0% | +99.8% | +71.8% to +133.5% | Failed |
| 29 | [CI agent loop](../../results/workflow/report.md) | 96 → 96 / 96 | 0 / 0 | 0 | −23.9% | −8.7% | −13.5% to −4.1% | Passed |

## 30–32 · Fresh CLI processes

A local Qwen3 4B model used Claude Code in bare mode. The timer includes startup and shutdown. The comparisons start with an original test log, a full JSON symbol index and original Ruff JSON, respectively.

| # | Study | Correct | Lost / gained | Extra | Tokens | Time | 95% interval | Result |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 30 | [Repair](../native-results.md) | 22 → 16 / 64 | 6 / 0 | 3 | −32.4% | −9.4% | −17.2% to +0.2% | Failed |
| 31 | [Code search](../navigation.md) | 72 → 74 / 74 | 0 / 2 | 0 | −33.9% | −6.7% | −14.1% to +1.5% | Unclear |
| 32 | [Ruff diagnostics](../diagnostics.md) | 42 → 46 / 48 | 0 / 4 | 0 | −68.1% | −3.7% | −12.6% to +6.0% | Unclear |

## Can the model use a smaller vocabulary?

The host offered a menu of files or help topics. With an output grammar, the model could emit only an allowed response. Without one, the host allowed a single retry. The second trial reused the questions with different menus. Compare rows within each trial.

| Grammar | Reply format | Correct | Retries | Turns | Tokens | Elapsed |
|---|---|---:|---:|---:|---:|---:|
| On | English action | 96/96 | 0 | 96 | 12,242 | 107.58 s |
| On | JSON action | 90/96 | 0 | 96 | 16,362 | 141.66 s |
| On | Terse command | 92/96 | 0 | 96 | 10,630 | 67.33 s |
| On | Item ID only | 94/96 | 0 | 96 | 9,874 | 63.00 s |
| On | Two letters | 96/96 | 0 | 96 | 9,898 | 55.54 s |
| Off | Terse command | 42/96 | 56 | 152 | 18,456 | 113.78 s |
| Off | Item ID only | 30/96 | 64 | 160 | 18,666 | 124.77 s |
| Off | Two letters | 52/96 | 42 | 138 | 15,604 | 94.67 s |
| Off | Two letters + skill | 82/96 | 4 | 100 | 19,976 | 50.90 s |

With the grammar on, the single ID used 24 fewer tokens overall than the two-letter command and missed two questions. With the grammar off, prepending the skill saved retries but used 28.0% more tokens than the two-letter menu alone. It gained 38 answers and lost eight. A host still needs to check every proposal.

[Constrained replies](../../results/selection/report.md) · [Instruction-only replies](../../results/instructions/report.md)

## Did running order matter?

For each task we ran both format orders. Each column below sums candidate time minus original time across the pairs in that order. A minus sign means the candidate took less time. For the CI workflow the saving appeared in both orders, but its size changed. The two orders contain the same tasks. They are not independent replications.

| Comparison | Pairs per order | Original ran first | Candidate ran first | Combined change |
|---|---:|---:|---:|---:|
| CI · model chose tool | 48 | −25.22 s | −11.14 s | −36.36 s |
| Codex MCP · logs | 48 | −44.26 s | −46.00 s | −90.27 s |
| Codex MCP · lookup | 48 | −17.36 s | −16.94 s | −34.29 s |
| Claude Code · repair | 32 | −18.40 s | −12.83 s | −31.22 s |
| Claude Code · search | 37 | −22.46 s | −6.15 s | −28.61 s |
| Claude Code · lint | 24 | −16.72 s | −8.58 s | −25.30 s |

## Explore the controls

The [CSV](benchmarks.csv) has 380 comparisons in two scopes. Filter `primary` to `1` and `scope` to `all` to reproduce these tables. CSV savings use the opposite sign, with positive values for savings. See the [column definitions](../reproducing.md#using-the-combined-csv).

[Client delivery checks](../delivery.md) measure scripted requests without inference. [Readiness criteria](../stability.md) explain why these findings remain local and task-specific.
