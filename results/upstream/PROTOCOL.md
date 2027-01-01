# Study 19 · Do the savings survive a stronger baseline?

Frozen before inference. The preceding [terminal patch experiment](../finish-line/) used seeded mutations and measured the cost of a closing acknowledgment. Here all conditions already end with a patch. Give each model the affected function, symptoms and a compact reproduction up front. Is there still a measurable gain?

## Eligibility and evidence

Ten purposefully selected, historical Python bugs from five unrelated open-source projects. Each has an identified parent, maintainer change and an independently authored regression test with no external service requirement. These are localized problems and a convenience sample. We inspected the fixes while building the tasks. Public code may occur in model training data. We use the OrderedMultiDict method only for the iterator case, excluding a second copy in the URL module. No method, issue or result is held out for training an optimizer.

The [pinned excerpts](pins.json) come from anonymous public downloads. Only the failing function with original line numbers, a researcher-written description and [distinct reproduction examples](probes.json) go to the model. No proposed edits, commit identifiers, maintainer patches or upstream test files appear in prompts. The host verifies each excerpt against its public parent before a live run. All 27 examples differ between parent and fixed code. Separately, run each fixed revision's original test file and select a relevant class or name with pytest on both revisions. Require identical test IDs, at least one failure per parent and none on the fixed revision. The [preflight](preflight.json) recorded 23 failing checks out of 148. The regression suite comes from the projects. The prompt examples are generated locally, including expected behavior obtained from the reference revisions.

## Comparison

Each issue and model runs once under each condition. Use 80 isolated tool-free Codex CLI sessions, low effort, GPT-6 Luna and GPT-6.1 Terra. Rotate four balanced orders. Each condition occupies each position five times. No retries, no selection among answers, no provider fallback. All conditions use exactly the same JSON line replacement language. The model writes new Python and selects the absolute line numbers. There is no multiple-choice answer set.

| Condition | Failure examples | Source |
|---|---|---|
| whole | One tuple per case | Complete function |
| group | Adjacent identical outcomes grouped where shorter in bytes | Complete function |
| body | One tuple per case | Omit docstring, blank and standalone comment lines |
| both | Grouped where shorter | Omit the same prose |

Grouping must decode to the exact case sequence. Removing prose is lossy. Restrict this experiment to the ten pinned functions. A question might depend on the omitted material. Keep unchanged prompts as controls, including the bucket constructor. Count every run.

## Grading and measurements

A response is a nonempty JSON list of unique [absolute line number, replacement text] pairs within the target body. Apply simultaneously, including empty replacement for deletion. Any malformed or out-of-bounds edit, syntax error or change outside the function is a failed repair. Preserve the signature. Review distinct code changes locally before executing anything generated. Pin the reviewed candidates by digest and grade all executable candidates, including known wrong answers. Start a fresh interpreter and pytest run in a disposable copy, with the selected upstream tests and parent sources. No correctness feedback reaches the model. Record passes, regressions among previously green tests, and matching the upstream AST as a separate metric. The upstream tests are the primary grading rule. They are not a proof of equivalence.

Primary contrast is whole to both. Report per-model token and uncached input savings, generation latency (thread creation through final patch plus prompt preparation), and test-inclusive time as the sum of measured generation and separately measured validation for each scheduled repair. File preparation, server startup, manual review and package installation are excluded. Measured test time includes a new pytest process per valid response. Never interpret a skipped check as faster completion. Include a same-success subset. Match by issue and model, flag extra requests at equal or better accuracy with scripts/evaluate_efficiency.py. Require no lost passes, no extra requests and lower total tokens and uncached input on each model. A speed claim also requires lower time on each model and a positive 95% paired bootstrap lower bound on completed pairs. Cluster by issue across both models. Use 100,000 resamples, seed 1919, and report whole-project leave-one-out checks. Treat the other contrasts as exploratory. No change to default behavior follows from this small experiment.
