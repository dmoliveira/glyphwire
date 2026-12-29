# Readiness for a public benchmark notebook

**Status · Hold.** The source, archive, negative results and interactive report are public. Hugging Face and Kaggle publication remains on hold. These are proposed criteria for that separate decision. They are stricter than the pass rule for a single comparison.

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

## Current limits

The first studies use one local Qwen3 checkpoint. The coding-model comparison changes scale and training within Qwen. Both use the same busy computer. Timing intervals are conditional on these cases. A Git symbol lookup exercises a real command but the benchmark initiates the tool call. In the [CI test](workflow.md) a model chooses a tool itself. The fixtures contain deliberate faults and end with a job ID. A complete programming task graded by tests remains outstanding. Both the mixed workflow and Git index expose answer regressions hidden by aggregate ties.

Release only the claims that clear the criteria on their declared workloads. A good result on logs cannot justify claims about arbitrary repositories, edits, provider billing or private reasoning.
