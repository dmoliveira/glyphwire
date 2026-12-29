# Can an agent safely skip reading the entire table?

This experiment follows [the 32 original studies](summary/README.md). The old measurements and the rules for [notebook publication](stability.md) remain in force. We study **read-only answers about one supplied snapshot**. We exclude edits, free-form summaries, authorizations and actions. A response is a data value. Never run it.

## What failed before

- [Smaller model](replication.md). Compressing a table preserved every byte but one lookup test lost 20 passes. The model still had to do the search.
- [Two-letter replies](selection-experiment.md). A grammar admits a well-formed wrong choice.
- [Repairs](native-results.md). The same reversible log that worked on a CI read lost six working repairs. Keep the original for edits.
- [Verified edits](edit-selection.md). All examples can agree inside a limited grammar while a different rule outside that grammar would fail. State the boundary and include counterexamples.

## Proposed rule

The caller supplies a complete, fixed table, a projected ID field and typed equality tests. Some tests are always required. Any subset of the explicitly optional tests might also be required. Compute the distinct IDs with **all** optional tests and with **none**. Read only when both sets are identical. An intermediate conjunction can only remove rows from the broad set and cannot remove a strict match. Projection to distinct IDs preserves both inclusions. The equality therefore covers every declared combination, even with duplicate attempts. This argument does not apply to negation, ranking, ordering, arbitrary disjunctions or changing sources.

If one ID is requested, defer on more than one distinct ID. Absence is an answer only for a complete, validated snapshot. For several plausible registered questions require every question to agree on the same typed answer, within one snapshot and ID space. Escalate an unsupported question, uncertain answer or unresolved scope. Keep the original evidence in the host. A missing value and a refusal to decide must have different wire messages.

Example: the only unsuccessful job is B. An older failing attempt and a final failing attempt agree on B. If the final attempt passed, a question that may mean “ever failed” or “still failing” now has two answers. The short response must stop. If the caller knows the intended scope it can give a required condition instead.

## Before looking at new results

**Registered reads.** Compare against independent enumeration of every interpretation. Test valid, missing, ambiguous, repeated and malformed records, partial pages and changed field types. Use at least 10,000 new generated tables across three fixed seeds (31013, 31019 and 31033). Include repeated IDs and up to eight optional filters. Compare a broad-only read, a strict-only read, rejecting any uncertain scope and exhaustive execution. Freeze the generator and independent scorer before scoring the implementation. Report incorrect releases, valid answers returned, necessary abstentions and unnecessary ones. A deferral is never a successful answer. Separately test wrong caller declarations that the code cannot detect. Keep deterministic lookups distinct from live model decisions.

**Natural questions.** A second experiment uses the same menu of registered choices for all methods. The model has to identify the user's question. It never gets a target key, expected value or hit position. Compare original data, reversible compaction, one proposed key, and a set of plausible keys with an agreement check. Include an ordinary string baseline. Count local computation and inference. Test Qwen2.5 Coder 1.5B Instruct and SmolLM2 1.7B Instruct in separate runs. Further fix the prompts, sampling schedule, held-out questions, control methods and score definitions before the first scored call. Development requests must stay disjoint. Use the same actual questions for the two models.

**Failure target.** Aim for a one-sided 95% upper bound at or below 1% wrong answers among released answers and at least 75% of answerable cases answered correctly. Report by system and model. A point estimate of zero alone does not pass. Use exact binomial bounds only under the stated independent generator assumption. Do not double the sample count for repeated orders. Report mistaken answers, abstentions, extra turns, lost passes and negative controls even if the target fails. The threshold is a research goal for this experiment, not a production assurance. Keep the stricter historical paired checks separately. Do not pool unlike measurements.

## Ideas and attribution

| Source | What we take from it |
|---|---|
| Libkin, [How to Define Certain Answers](https://ijcai.org/proceedings/2015/609) and Feng et al., [Efficient Uncertainty Tracking](https://arxiv.org/abs/2102.11796) | Represent uncertainty explicitly. We bound answers over optional **conditions on fixed records**. We do not implement their database engines. |
| Bhaskar et al., [AmbiQT](https://aclanthology.org/2023.emnlp-main.436/) | One sentence can legitimately describe different queries. Supply the allowed interpretations at the application boundary. |
| Zhong et al., [Semantic Evaluation for Text-to-SQL with Distilled Test Suites](https://aclanthology.org/2020.emnlp-main.29/) | Change the data to expose coincidental agreement. A result can be correct on one snapshot without the two questions being equivalent. |
| Gao et al., [PAL](https://arxiv.org/abs/2211.10435) and Anthropic, [Code execution with MCP](https://www.anthropic.com/research/code-execution-with-mcp) | Do deterministic work near the data. Our evaluator has a finite set of operations and accepts no executable model output. |
| Geifman and El-Yaniv, [Selective Classification](https://arxiv.org/abs/1705.08500) | Measure error and coverage together. A system that never answers should never win. |
| Angelopoulos and Bates, [Introduction to Conformal Prediction](https://arxiv.org/abs/2107.07511) and Ren et al., [Robots That Ask For Help](https://arxiv.org/abs/2307.01928) | Calibrate sets of plausible choices on separate examples and ask for help when needed. We also check whether different choices imply the same result. Marginal set coverage under exchangeability does not bound error conditional on answering. |
| [NIST binomial intervals](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) | Invert the binomial lower tail for a one-sided error limit. For zero errors in 100 released answers the upper bound is about 2.95%. |
| Hou and Yang, [Control Under Compression](https://arxiv.org/abs/2608.01056), and Satish et al., [Beyond Token Savings](https://arxiv.org/abs/2609.32961), preprints | Keep control instructions intact. Inspect individual lost successes and the time of actual execution for each model. |

This is an application of established ideas to compact agent reads. We make no priority claim. See [prior work](prior-art.md) for the other controls.
