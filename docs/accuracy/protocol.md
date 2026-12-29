# When can a small vocabulary reduce errors?

In [0.4.0](../reads/reproduce.md) all 80 hand-written requests were held by the approved phrase list. Two model routers made errors on that set. A model also converted a verified ID into absence on the same job twice. These are different failures. The following tests must keep routing, evaluating a lookup and returning its result separate.

## What counts as progress

- A correct release is the **requested** typed answer or a justified absence. Incorrect data, an unsupported release and a false absence all count as errors. A hold is unanswered. A hold on a request that could have been answered is a missed opportunity. Count that case even when a follow-up might be easy.
- Keep arbitrary free text out of the authority path. The caller supplies the full original question, approves the rules and vouches for the snapshot. Never execute an answer. Hold when an interpretation is missing, contradictory or outside the registered domain.
- Keep every 0.4.0 study unchanged. Report each test population separately. Do not count a rerun as an independent question. Never report a conditional error rate for a policy with no replies.

## Test one · controlled questions

Recognize complete requests by combining reviewed fragments. Allow finite alternatives, reject unconsumed text, collect every matching interpretation and require all of them to agree on the answer. Keep explicit blocks stronger than approvals. Handle the original wording and punctuation conservatively. Test against a slow, independent enumerator, including overlapping phrases, collisions, unsupported requests and bad data.

The 499 original labels, familiar and mixed sets, and 80 [hand-written probes](../../bench/read_challenge.py) have all been seen. Treat results on them as development diagnostics. Compare the previous whole phrase policy, the factored 0.4.0 policy and the new grammar. For release require no new wrong answer and no previously correct answer lost on these probes. Use a separate stress test with new questions, more varied job histories, near misses, explicit conflicts and damaged inputs. Freeze its code before scoring. Require no wrong answers, an increase in correct answers over the previous policy, and no lost correct answer. Count held requests and report exclusions. Synthetic phrasing shares assumptions with the policy.

## Test two · independent wording

Use the authors’ [Repository data](https://zenodo.org/records/11121853), from the [ESEM study](https://das-concordia.github.io/pdf/abdellatif_ESEM2024.pdf) building on [Abdellatif et al.](https://doi.org/10.1109/TSE.2021.3078384). The original training questions and the headings of the old platform results informed dataset selection. Only the training split, format and label definitions are available for policy design. Use the later release’s labeled test file once the implementation is committed. Use every test utterance. Strip annotation markup. The predictors see the original words without gold entity types, values supplied separately or intent labels. Do not redistribute people’s questions. Publish aggregate counts and the checksum of the source archive.

Measure intent suggestions, **not** answers to repository questions. The subjects differ from the CI task. We know these requests belong to one of ten categories. That is a substantial advantage. Compare exact reuse, an always-answer similarity method, a selective control and a more constrained policy. Report per-class results, abstentions, prior successes lost and exact training overlaps. Also test whether small, invalidating changes to requests are rejected. A candidate must have zero incorrect suggestions, at least 50% correct coverage and no releases on the negative controls to qualify for further study. Even passing this diagnostic would not authorize open-ended model routing. No tuning on the held-out set.

## Test three · returning the result

Direct application display is the strongest control when the host already knows the request. When the client requires a model turn, compare copying an ID against selecting a status. The application keeps the original result, accepts a single reply for that request, and returns only its own typed data on agreement. A wrong status or an unrecognized reply must hold. Do not silently replace a refusal. Compare with a literal equality check as well. Test both status mismatches and stale handles, including the original one-letter failure.

Use all 400 earlier questions as regression tests. Freeze a new cohort and prompt before fresh model inference. Separate model mistakes before validation, wrong releases, missed answers and direct answers. Report tokens, wall time, p50, p95, p99 and extra turns on matched pairs. Keep both orders for timing. Require no wrong releases, no prior successes lost and no additional turns to pass the reliability gate on the new cohort. Call it a speed improvement only with lower totals and a positive lower paired 95% time-saving bound, on all attempts and pairs correct under both policies.

## Borrowed ideas and limits

[Building a Semantic Parser Overnight](https://aclanthology.org/P15-1129/) motivates composing a small set of meanings and surface forms. Here people specify finite alternatives directly. [CheckList](https://aclanthology.org/2020.acl-main.442/) and [contrast sets](https://aclanthology.org/2020.findings-emnlp.117/) motivate changing one feature of a valid request and checking the changed behavior. [Selective QA](https://aclanthology.org/2020.acl-main.503/) motivates reporting error and coverage separately on unfamiliar wording. The [prior protocol](../read-protocol.md) explains the connection to certain answers under uncertainty. These are engineering adaptations, with no claim of a new general language model or a universal error bound.

### Frozen model run

[Generator and prompts](../../bench/finish_cases.py) · [Collector](../../bench/finish_run.py)

Replay the 400 previous lookup questions as a regression cohort. Separately take 200 new lookups from each of three fixed seeds. Use the real Codex MCP client locally with one trusted test tool, a fixed lookup chosen by the application, the same user request in every path and no hosted inference. A pinned local Qwen2.5 Coder 1.5B Q4 model generates the last message for the first two paths. Use one constrained generation per model path, no retry, temperature zero and no prompt cache. Hold an invalid response. The direct path uses zero model turns. All paths receive the same bytes from MCP. The tool verifies the query, run, inventory and expected content. Exclude separately recorded preparation, process startup and warm-up.

1. Copy. Use the original 0.4.0 instruction, JSON result, ID vocabulary and STOP for absence. Score a literal agreement check separately in replay on the exact same generations.
2. Reference. Keep the value in the host. Send just the status as tool content and ask for A to show a confirmed answer, M to report a confirmed absence or H to hold. Consume the request exactly once. This tests one small status protocol and its prompt together.
3. Direct. Return the typed tool result directly after decoding. This is also the recommended path when no model turn is required.

Use the same shuffled complete blocks and opposite second-sweep order as the previous experiment. Verify task identities, grammar, prompt, token accounting, timings and final replies on replay. Count system and tool messages. Include a trivial always-A control offline. No unresolved tool result is sent to a model. Separately test the host’s handling of stale input and mismatches under all reply codes. This task omits tool selection, free-form generation and permission decisions.
