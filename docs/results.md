# What saved tokens, time and correct answers?

Use the smallest language that preserves the **decision**. In these tests the most useful change was to transmit repeated field names once. Two-letter action codes also helped a read-only router with an explicit menu and output grammar. They were unreliable as a general substitute for English. The local model, workload and grammar matter.

Start with the [three-page summary](https://dmoliveira.github.io/glyphwire/summary/), [printable tables](summary/glyphwire-summary.pdf) or [all 760 CSV rows](summary/benchmarks.csv). The [interactive report](index.html) follows the experiments in order. Open it locally after cloning, or start with the [two-page brief](../output/pdf/glyphwire-brief.pdf). The [pair list](../results/index.html) lets you scan several responses at once. The tables below give the original comparisons, including failures. Each study links its raw observations, configuration, aggregate metrics, p50/p95/p99 wall times, regression list and per-order breakdown.

The 29 scored runs contain **10,020 attempts** and **11,566 model calls**. They consumed 4,215,868 prompt tokens including cached input and 52,170 completion tokens. The inventory counts every format and repeated sweep. It excludes warm-ups, separate demos and early pilots. **7 of 29** primary comparisons passed every check. Several studies reuse questions, so this is a development record. There is no pooled speed claim.

**Companion studies.** [Interactive CLI report](https://dmoliveira.github.io/glyphwire/native/) · [Python repair](native-results.md) · [Code search](navigation.md) · [Local selection](edit-selection.md) · [Ruff diagnostics](diagnostics.md). The 856 extra Claude Code attempts use a local Qwen model, a fresh client per attempt and separate protocols. They are outside the totals for the 29 studies below. The primary repair comparison lost six correct answers. Keep the original logs for this task.

## How to read the evidence

- We used Qwen3 4B Instruct 2507 for 1–25 and 29 and Qwen2.5 Coder 1.5B for 26–28. Both used Q4_K_M on one local llama.cpp slot at temperature zero. Each query ran in independent sessions under two opposite format orders. Repetitions test order sensitivity. E.g., 96 attempts per format means 48 questions asked twice.
- Time is the sum of per-task elapsed time, including in-band menus, local transport, validation and retries. The model and tokenizer were warm. The laptop was under heavy concurrent load. Compare arms **within** a study only. 95% intervals resample task IDs with both orders together. They describe the tested cases and conditions.
- Total tokens include prompt, repeated history, cached prompt tokens and output. The candidate must reduce total tokens and elapsed time on all attempts and on paired successes. We also reject lost baseline successes, extra turns on equal or better outcomes, and newly unsafe proposals. Both timing intervals must exclude zero for a positive result. Unsafe counts a proposal that should have been held or an attempted success claim after a failed test. No live filesystem edit or external action followed a proposal.
- The results do not establish universal quality equivalence or cost savings on a hosted model. All work was local, with synthetic inputs or a small source index from this repository. The [protocol](experiment.md) and [reproduction commands](reproducing.md) specify what is measured.

## New workloads and complete client paths

Each row compares a candidate against its primary original representation. A positive percentage means fewer total tokens or less time. Negative time saved means the candidate took longer. Click a study for all controls, percentiles and the paired-success results.

| Study | Correct | Lost / gained | Tokens saved | Time saved | Decision |
|---|---:|---:|---:|---:|---|
| 14 · [Six tool settings](../results/transfer/report.md) | 188 → 180 of 192 | 8 / 0 | +40.7% | +12.4% | failed |
| 15 · [Only two tools](../results/selective/report.md) | 284 → 284 of 288 | 0 / 0 | +25.5% | +4.0% | inconclusive |
| 16 · [ID vectors](../results/grids/report.md) | 96 → 50 of 96 | 46 / 0 | +57.3% | +34.9% | failed |
| 17 · [Log templates](../results/journal/report.md) | 94 → 86 of 96 | 8 / 0 | +62.8% | +50.2% | failed |
| 18 · [IDs with values](../results/rowgrids/report.md) | 96 → 96 of 96 | 0 / 0 | +61.4% | +33.4% | positive |
| 19 · [Rows of values](../results/rowlogs/report.md) | 88 → 88 of 96 | 6 / 6 | +75.8% | +38.1% | failed |
| 20 · [Keep log labels](../results/labellogs/report.md) | 90 → 92 of 96 | 0 / 2 | +67.3% | +55.2% | positive |
| 21 · [Real MCP client](../results/host/report.md) | 96 → 94 of 96 | 2 / 0 | +60.7% | +42.7% | failed |
| 22 · [Numeric guard](../results/guarded/report.md) | 96 → 94 of 96 | 2 / 0 | +48.9% | +25.4% | failed |
| 23 · [Structured logs](../results/logclient/report.md) | 96 → 96 of 96 | 0 / 0 | +67.0% | +56.0% | positive |
| 24 · [Typed lookup](../results/lookclient/report.md) | 96 → 96 of 96 | 0 / 0 | +45.3% | +28.8% | positive |
| 25 · [Git navigation](../results/symbols/report.md) | 92 → 92 of 96 | 4 / 4 | +31.3% | +23.9% | failed |
| 26 · [1.5B · Logs](../results/coder-logs/report.md) | 58 → 58 of 96 | 4 / 4 | +66.7% | +36.9% | failed |
| 27 · [1.5B · Lookup](../results/coder-lookup/report.md) | 42 → 34 of 96 | 20 / 12 | +45.0% | +27.6% | failed |
| 28 · [1.5B · Git](../results/coder-git/report.md) | 46 → 48 of 96 | 10 / 12 | +31.0% | -99.8% | failed |
| 29 · [CI agent loop](../results/workflow/report.md) | 96 → 96 of 96 | 0 / 0 | +23.9% | +8.7% | positive |

### What the controls change

- **14–15** include preprocessing. A blanket change lost eight prior successes. Restricting the policy to logs and event streams avoided new losses on fresh cases. The time interval still included zero.
- **16–20** time a model decision after each conversion. Separating IDs and values lost 46 correct answers. Restoring their proximity preserved all 96 decisions on new tables. In the log test, named fields scored 92/96 versus 90/96 for Caveman Engine and trim-2, and 58/96 for the RTK OSS log command. The candidate used 36.6% fewer tokens than trim-2 and **60.2% more** than RTK. The earlier line template was smaller still than the named format and scored 92/96, with different answers. These compare specific [components and versions](prior-art.md), independently of broader workflow claims.
- **21–25** use a real [Codex MCP client](host-experiment.md), then a local Qwen3 4B decision. The [Git test](git-experiment.md) runs a read-only command per call. In 23, direct and adapted named logs scored 96/96. In 24, explicit lookup checked the condition before choosing a format. A direct predicate is simpler when only the ID is needed.
- **26–28** repeat the exact tasks and first prompts on [Qwen2.5 Coder 1.5B](replication.md). All three lost prior successes. On Git the model used 31% fewer tokens and took 99.8% more time. Short text outscored both JSON forms.
- **29** lets a local model choose a test tool, send a build number and answer through a real [Agents SDK loop](workflow.md). The time includes planning, the MCP round trip, follow-up inference and validation. These are generated CI fixtures with deliberate faults, not public production traces.

An [exact-name test](symbol-tool.md) also checks 78 source locations and 38 replies through two clients. It has no model calls and contributes no attempts to the table.

## Where the time went

| Workload and comparison | Server reading input | Server generating output | Whole task time |
|---|---:|---:|---:|
| [Tool tables, JSON rows → automatic columns](../results/records/summary.json) | 36.79 → 25.84 s | 3.21 → 4.46 s | 41.77 → 31.99 s |
| [Read-only menus, terse commands → codes](../results/selection/summary.json) | 25.75 → 25.23 s | 38.60 → 26.95 s | 67.33 → 55.54 s |

For tables, removing repeated keys reduced the time spent reading input by 10.94 seconds. Generation actually took 1.25 seconds longer. In routing, input processing changed by only 0.52 seconds. The larger change was in output, where the model generated 192 tokens instead of 276 and spent 11.64 fewer seconds. These are totals over paired requests. Whole task time also includes the host and transport. The shared hardware and variation in throughput prevent attributing all elapsed differences to token counts.

## Tool messages

The [filter trial](../results/records/report.md) used 12 test-result tables and 12 office directories, each with 8–20 rows, including four missing targets. Each prompt included the earlier assistant tool call and tool response. The only variation was the tool payload. All 48 attempts per format were correct with one turn each.

| Format | Tokens | Wall s | p50 s | p95 s | p99 s |
|---|---:|---:|---:|---:|---:|
| Minified JSON rows | 28,862 | 41.77 | 0.870 | 1.240 | 1.928 |
| Direct JSON columns | 17,846 | 32.44 | 0.623 | 1.162 | 1.425 |
| Automatic request filter | 17,846 | 31.99 | 0.602 | 1.099 | 1.582 |

The filter cut **38.2% of tokens and 23.4% of elapsed time** against rows. The timing interval was 15.5–30.5% less time. Eight of 48 individual requests were slower, and the high percentiles worsened. The filter chose the standard column layout every time. All 48 prompt fingerprints matched the direct control. Its 1.4% timing difference from direct columns was uncertain (−9.4% to +10.2% saved). The new line-based format had no advantage here.

Use `columns(rows)` for known, eligible large tables. Use the filter when a producer's schema or payload size varies. If matching a single structured criterion is already deterministic in your application, a host lookup can avoid an inference call entirely.

### How expensive is preparation?

The [warm preparation measurements](../results/preparation.json) start with typed rows from those same 24 cases. They alternate random and reversed order for five cycles, with 240 timings per path. The direct encoder validates the data. The automatic path serializes to JSON, parses, counts tokens with `o200k_base`, compares formats and verifies restoration. It returned exactly the same payload as the direct encoder in every check. This separate benchmark measures only host work.

| Host path | Median CPU | p95 CPU | Median elapsed | p95 elapsed |
|---|---:|---:|---:|---:|
| Minified objects | 40 µs | 119 µs | 43 µs | 5.52 ms |
| Direct columns | 186 µs | 456 µs | 192 µs | 51.29 ms |
| Automatic | 1.918 ms | 3.126 ms | 19.97 ms | 182.86 ms |

Elapsed time includes scheduling delays on the shared machine. Avoid starting a new Python process and loading a tokenizer per message. Five earlier cold CLI runs with cached vocabulary files took 2.04–3.96 seconds. Use a resident process, the Python API, or `glyphwire stream`.

## Read-only vocabulary

The [shortlist](../results/selection/report.md) used 20 source questions, 20 help queries and eight absent targets. A constrained decoder offered the same choices in each arm. The model still had to match meaning. Each reply was checked against the current menu and the host's reference answer.

| Format | Example | Correct / 96 | Total tokens | Wall s |
|---|---|---:|---:|---:|
| English | `Read file B.` | 96 | 12,242 | 107.58 |
| Minified JSON | `{"op":"read","ref":"B"}` | 90 | 16,362 | 141.66 |
| Terse | `read B` | 92 | 10,630 | 67.33 |
| Bare ID | `B` | 94 | 9,874 | 63.00 |
| Two-letter command | `RB` | 96 | 9,898 | 55.54 |

The preselected comparison against terse commands saved **6.9% of total tokens and 17.5% of elapsed time** (time interval 6.1–27.3%). On 92 paired successes the time saving was 14.6% (3.7–25.0%). The model used 96 turns and 80 in-memory lookups in both arms. Codes were faster in 59 of 96 pairs. The four additional successes were appropriate holds. Compared with English at identical accuracy, tokens fell 19.1% and time fell 48.4%. Bare IDs had the smallest token count, beating codes by 24 tokens across 96 attempts. Do not assume a specialized vocabulary always beats an item ID.

### When the labels change

A [separate live demo](../results/examples.jsonl) chose `src/users.py` for a discount-voucher question even though `src/coupons.py` was offered. The command was legal and wrong. No file was opened. The demo keeps that example and prints the reference. A grammar can enforce membership, never semantic correctness.

For [repository navigation](../results/repository/report.md), 24 questions used real files and symbol names from this project. Four more asked about absent features. Menus included 12–23 files. The host allocated IDs before showing the model any labels. It skipped J, Q and Z for read commands because at least one tokenizer split those pairs. The new codes used **14,074 tokens**, equal to bare IDs, down from 14,176 with ordinary alphabetical codes and 15,102 with terse verbs. All 56 candidate replies used two server-counted output tokens, including stopping overhead. Ten alphabetical-code replies used three.

The optimized codes passed 46/56, matching terse commands but losing four correct answers and gaining four others. The time reduction versus terse commands was 9.8% with an interval spanning zero (−5.5% to +21.5%). Relative to unoptimized codes the candidate used 0.7% fewer tokens and took 3.3% longer. That timing difference was also uncertain. Matching isolated token lengths is useful for allocation, insufficient for deciding which alphabet to deploy.

## Can instructions alone teach the code?

In [the free-generation run](../results/instructions/report.md) we changed the distractors and ordering for the 48 shortlist questions and removed output constraints. This reused the topic set. It does not isolate the effect of the grammar alone. One format retry was allowed. Every call paid for the actual instructions sent to the local model.

| Prompt | Correct / 96 | Attempts with invalid output | Turns | Tokens | Wall s |
|---|---:|---:|---:|---:|---:|
| Terse | 42 | 56 | 152 | 18,456 | 113.78 |
| Bare ID | 30 | 64 | 160 | 18,666 | 124.77 |
| Two-letter menu | 52 | 42 | 138 | 15,604 | 94.67 |
| Same menu with skill | 82 | 4 | 100 | 19,976 | 50.90 |

The skill sharply reduced retries, improving the total score and time. It used 28.0% more tokens than just the menu. It also lost eight successes the menu had, gained 38, and took an extra turn in two pairs with equal or better outcomes. On the 44 pairs where both worked it took 23.3% longer. This comparison prepended the entire skill file to every independent system message. It does not measure Codex's own loading policy.

### A shorter formatting cue

A [third menu run](../results/guided/report.md) supplied a format example and instructed the model to return just the code before the separator. It reused the questions with fresh distractors. All five arms ran together with no grammar. The short cue scored 62/96, versus 44 for the original code menu, 46 for bare IDs, 66 for terse commands with the same cue and 78 for the full skill. Against the terse control the candidate used 23.4% fewer tokens and 32.2% less time, but it lost 18 successes, gained 14, and needed extra turns on two pairs with equal or better outcomes. The result fails the quality gate.

### Replaying exact copies

Some replies like `CD | Change a reservation` were correct selections but invalid under the code-only grammar. The [first replay](../results/instructions/echo.json) tests accepting the exact full text of an offered read-only row. All 42 first-response format failures in the two-letter arm copied the exact correct row. Accepting them projects 94/96 successes, 96 turns and 10,118 tokens instead of 15,604. Bare IDs also project 94/96 with 10,228 tokens. Under the same rule, terse commands would introduce **two additional proposals when a hold was required**. Keep the normal decoder strict. Never extract a command from arbitrary prose or silently correct an answer. Projected values omit observed retry calls only. No wall-time gain is claimed.

The [second replay](../results/guided/echo.json) applied the same exact-row policy without changing it after seeing these outputs. The original menu rose from 44 to a projected 96/96 at 10,158 retained tokens, and terse commands rose from 66 to a projected 96/96 at 11,490 tokens. The short two-letter cue rose from 62 to 86. Those projections show why the prompt and the parser should be evaluated together. The task set and server traces are fixed. This was not a second live timing experiment.

## Complex tasks and editing

| Experiment | Baseline → candidate passes | Finding |
|---|---:|---|
| [First mixed agent](../results/primary/report.md) | 78 → 56 of 96 | 27.1% fewer tokens, but 22 previously successful attempts failed. Early exits shortened some runs. |
| [Held-out mixed agent](../results/holdout/report.md) | 56 → 56 of 80 | Eight successes lost and eight gained. Turns rose 124 → 134 and tool calls 52 → 64. Total tokens rose 27,436 → 29,864. |
| [Free mixed agent](../results/free/report.md) | 16 → 28 of 40 | Lost six successes and took extra turns in six pairs at equal or better outcomes. |
| [Cached repairs](../results/cached/report.md) | 8 → 10 of 16 | Six additional turns overall and two extra-turn pairs. Tokens rose 8,368 → 9,634 including cached input. |
| [Selected-line discovery](../results/edit/report.md) | 72 → 56 of 72 supported | Omitting the variable (`>=18`) lost 16 successes. Letter codes such as `GE18` scored 48/72. |
| [Fresh supported edits](../results/confirmation/report.md) | 58 → 40 of 72 | Repeating the variable saved 14.4% of tokens but lost 18 successes. |

In the held-out run, the two-context handoff fell from 16 to 10 of 20. The coding loop rose from 8 to 14 of 20 but used 18 additional model turns. Six pairs had extra turns at equal or better outcomes. Lookup and routing each kept 16 of 20. The overall time interval spanned zero. These disagreements matter more than pooled accuracy.

A [secondary discovery result](../results/edit/expression-secondary.json) initially looked promising. The full compact expression `x>=18` matched 72 of 72 terse patches with 14.4% fewer tokens and 22.8% less time. The fresh confirmation above shows why we kept the second test. All four formats proposed edits in all 18 unsupported confirmation attempts. The benchmark blocked them using its scoring reference. That reference is unavailable in production. The later checked-preview demo uses host-supplied examples and is not a safety or correctness guarantee.

## Tokenizer probes

[Recorded counts](../results/offline.json) measure isolated strings and explicit primers, without inference. Ten fixed action examples took 29 tokens on each measured tokenizer, compared with 36 for terse verbs, 64 for controlled English and 108 for minified objects. The raw skill took 92 tokens on `o200k_base`, 93 on `cl100k_base` and 95 on Qwen. At seven saved tokens per ten-example set, one load requires about **14 sets** to recover the cost in this toy calculation. That excludes wrappers, cache effects and any accuracy change.

| Text | o200k_base | cl100k_base | Qwen3 4B |
|---|---:|---:|---:|
| `read 7 20 40` | 7 | 7 | 9 |
| `R 7 20 40` | 7 | 7 | 9 |
| `RA 20 40` | 5 | 5 | 7 |
| `RA` | 1 | 1 | 1 |
| `GE18` or `>=18` | 2 | 2 | 3 |
| `x>=18` | 3 | 3 | 4 |

The range example assumes a host can assign a new handle A to resource 7 before the call. That mapping has a cost if it is not already available. Spelling a word with one letter need not save a token.

## Audit trail

The [first protocol](experiment.md), [revision](second-design.md), [edit study](edit-experiment.md), [shortlist study](selection-experiment.md), [filter study](filter-experiment.md) and [navigation study](navigation-experiment.md) record the design decisions. Early [instruction](../results/instruction-pilot.jsonl) and [menu](../results/menu-pilot.jsonl) trials, [bound-label pilot](../results/bound-dev/report.md) and [revised pilot](../results/linked-dev/report.md) remain available. Avoid pooling results across them.

The table layout is a standard structural simplification. The [TOON specification](https://github.com/toon-format/spec) is a related approach to compact structured data. The [LLMLingua-2 paper](https://arxiv.org/abs/2403.12968) describes learned prompt compression. Neither is an evaluated baseline here. Glyphwire leaves the free-text request alone and uses a deterministic adapter for typed data.
