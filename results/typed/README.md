# Should a model say LF or List Failed?

## Design frozen before generation

Ask two local models to propose a typed read for an already scoped GitHub Actions attempt. The first field selects List (return all matching IDs) or Count. The second selects Failed, Passed, Skipped, Canceled or Timeout. Hold is a separate response. No writes or shell commands. The user wording is unchanged. The proposal is never trusted to choose a source or expand the original request.

The 120 cases assign generated questions to distinct archived public workflow attempts in three seeded groups. Per group there are 15 lists, 15 counts and 10 out-of-contract requests. Templates repeat. These are development workloads. The cases exercise the limited existing list compiler and the released count grammar. Counts are distinct from lists even when both refer to no matching jobs.

Compare **words** (List Failed), **initials** (LF) and **retry**. Both representations use the same description and order of choices. Only the last instruction and constrained output vocabulary change. In retry, start with initials. If the output is malformed or differs from the host's verified request type, make one fresh words call and use its response. For unrecognized text the host expects Hold. A retry never grants permission. If the page alone is unavailable, do not retry for that reason. A proposal can release a list or count only if the complete original wording is recognized, the typed proposal agrees and the scoped inventory and result verify. Hold on all other inputs.

Primary comparison is words to initials. Compare words to retry and initials to retry separately. Score exact suggestions, wrong initial or final proposals, correct holds, actual verified deliveries, lost successes, new wrong proposals, extra turns at equal or better accuracy, total tokens and elapsed time. Include validation, checking and retries. Exclude model startup, warmup, fixture loading, scoring and disk writes. Randomize order and reverse it on a second sweep. Use pinned Q4_K_M Qwen2.5 Coder 1.5B and SmolLM2 1.7B with one slot, seed 72, temperature zero and no prompt caching. Use paired bootstrap intervals clustered by request. Report a sensitivity check grouped by wording.

Require zero wrong deliveries, no lost successes or new wrong proposals and no extra turns at equal or better accuracy. Target at least 90% coverage on answerable inputs, at least 20% fewer total tokens, a lower 95% time saving above 10% on all pairs and joint successes, and at most 5% p95 regression. Compare with the separate model-free control. Treat any unrecognized answerable request as unresolved even if the suggestion is correct.

## Separate follow-up after seeing the direct coverage ceiling

The frozen host recognized 60 of the 90 valid requests, with complete evidence on 56. It was particularly weak on counts. Test a local extension that uses the same predicates and adjectives under explicit count phrases. Never interpret a vague request for a total or an extra condition by itself. The model study above continues to use the unchanged original verifier.

Treat the original 120 inputs as development examples. Freeze the extension before writing a new count-only wording challenge. Test for wrong type, wrong predicate, dropped earlier answers, and changed page acceptance. Include unfamiliar wording, time or branch conditions, negation, combined requests, lists and non-count questions. Report distinct phrasings separately from repeated page checks. Keep the same 90% target. Do not retune on the new results.
