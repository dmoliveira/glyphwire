# Readiness for a public benchmark notebook

**Status · Hold.** The source, archive, negative results and interactive report are public. Hugging Face and Kaggle publication remains on hold. These are proposed criteria for that separate decision. They are stricter than the pass rule for a single comparison.

## December update on shorter replies

The [0.5.0 study](https://dmoliveira.github.io/glyphwire/accuracy/) still falls short of a public notebook. SmolLM2 improved on one synthetic comparison after a development screen, but the other model lost 46 correct answers. With a short literal as the control, SmolLM2 saved only 3.06% and 2.68% of tokens on the two public workflow samples. Most requests took longer. The independent language test covered 43.8% of repository questions. We have not established the effect on a second machine or in long sessions.

Use direct display only for a narrow, authorized read with trusted evidence. Before a new deployment claim, freeze the workload mix and an ordinary, short, checked baseline. Keep the screen and retrieval costs. Test other model families on untouched projects, include non-answerable questions, and verify both the tool output and the final user-visible answer. Treat the existing cohorts as development data in any follow-up.

## What would support a headline claim?

| Question | Proposed minimum |
|---|---|
| Can someone else reproduce the measurements? | A clean, pinned notebook executes twice without network access or credentials, recovers every summary from recorded attempts, checks artifact hashes, and passes on a second machine. |
| Does the effect survive new cases? | Freeze a target contract, primary comparison, stronger simple baseline and stopping rule. Run three new task seeds, at least 200 distinct held-out cases per contract in total and at least two independent model families. Include misses, ambiguous rows, unfamiliar wording and malformed data. |
| Is the correct work preserved? | No previously passed task is lost, no new unsafe proposal appears and no extra turns occur at equal or better accuracy. Calculate a one-sided 95% upper bound on the lost-success rate using independent cases. Require it below 2%. Repeated sweeps by themselves do not increase the independent sample count. |
| Is the saving worthwhile? | Require at least 20% fewer total model tokens and a lower 95% bound above 10% elapsed time saved in each qualifying model and workload. Apply the checks to both all attempts and joint successes. Include tool transport, conversion, any recovery calls, instructions and retries. |
| Are waits predictable? | Report cold starts separately, collect p50, p95 and p99 with enough calls to assess the tail, and require no more than a 5% p95 slowdown. Confirm order sensitivity, repeat on less loaded hardware and explain outliers. |
| Does it help an actual agent? | Include at least one complete read-only workflow where an agent chooses and calls tools, checks its result and stops. Include a representative programming task independently graded by tests. Publish failures, scope, token accounting and actual costs when available. |
| Is it safe to share? | Retain only owned or redistributable inputs. Exclude credentials, customer data and private paths. Re-check citations and dependency licenses. Have another person reproduce the headline numbers. |

At zero losses the one-sided binomial bound is `1 − 0.05^(1/n)` for `n` independent opportunities. For 48 independent cases this is about 6.1%. Correlated cases sharing a template can provide even less evidence. A perfect score twice on the same 48 items cannot certify the 2% target.

## What reproduced in 0.3.0

A private notebook replayed the [32-study archive](summary/README.md) twice with Python 3.12 on macOS. Both executions gave identical outputs. A third run on Debian 13 with Python 3.13 on the same physical machine recovered the same 380 comparisons in both scoring scopes. It also verified the checksums of all 32 observation files and 32 summaries. The replay reused recorded timings and answers. It made zero model calls.

| Evidence | What remains open |
|---|---|
| The [CI workflow](workflow.md) preserved 96/96 answers and cut tokens by 23.9%. | The lower bound on time saved was 4.1%, below the proposed 10% threshold. There were only 48 distinct queries. |
| The [Codex MCP log check](../results/logclient/report.md) met the performance criteria on Qwen3 4B. | [Repeating the inputs](replication.md) on Qwen2.5 Coder 1.5B lost four passes and gained four. None of the three cross-model tests passed on both checkpoints. |
| The [Ruff trial](diagnostics.md) cut tokens by 68.1% and caught more duplicate names. | The timing interval included a slowdown. A duplicate was still missed twice. Ruff concise used fewer tokens. |

The clock boundaries and workloads differ. The intervals apply separately to each paired comparison. They do not correct for multiple comparisons or estimate a general speedup. The next useful test is to freeze one specific workload with a strong simple control and run fresh questions on another model family and less loaded hardware.

## Current limits

The first studies use one local Qwen3 checkpoint. The coding-model comparison changes scale and training within Qwen. Both use the same busy computer. Timing intervals are conditional on these cases. A Git symbol lookup exercises a real command but the benchmark initiates the tool call. In the [CI test](workflow.md) a model chooses a tool itself. The fixtures contain deliberate faults and end with a job ID. In the [cold CLI trial](native-results.md), a local model used Claude Code to propose a narrowly specified Python edit. Independent checks flagged six lost correct answers under compact logs. The [code navigation companion](navigation.md) uses pinned repository files. A complete repository change independently graded by a project test suite remains outstanding. Both the mixed workflow and Git index expose answer regressions hidden by aggregate ties.

Release only the claims that clear the criteria on their declared workloads. A good result on logs cannot justify claims about arbitrary repositories, edits, provider billing or private reasoning.

## Why the 0.4.0 read study is still on hold

The [new results](reads/reproduce.md) give strong evidence for direct, exact reads. The controlled phrase policy met both adjusted limits in both generators. On 300 commit comparisons from three unrelated repositories the frozen Git reader answered 1,194 of 1,200 fixed questions correctly, held six and returned no incorrect answers.

Four gaps still matter for a general benchmark notebook.

1. The approved vocabulary refused all 80 hand-written probes, including 32 answerable questions. Calibrated model routing produced 17 wrong replies with SmolLM2 and 25 with Qwen on those probes.
2. In the fresh Codex MCP study the copied result lost an earlier success in each order. Blocking the error in replay is useful but does not restore the missing success. The application had already selected the exact filter.
3. Both direct paths scored 800/800 with no model calls. The 95% interval for the direct time saving included zero. Verified delivery has no demonstrated speed advantage over that stronger baseline.
4. Debian and macOS reproduced the decisions and Git totals on one physical computer. New model families, independent operators, different hardware and genuinely autonomous work would answer different questions.

No public notebook has been submitted to Hugging Face or Kaggle.
