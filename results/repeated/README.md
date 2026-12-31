# Can four questions share a smaller vocabulary?

## Frozen design

A read-only host gets four independent job-list requests scoped to one GitHub Actions run attempt. Compare the cost of routing the questions. The host alone handles disclosure. No edits, network reads or writes during inference.

Use all 180 archived workflows across nine projects in the [three recorded samples](../accuracy/), including unsupported pages. Keep the original denominators. Three new seeds draw a shuffled mix of two recognized list requests, one valid paraphrase outside the released grammar and one out-of-contract question per workflow. Outcomes can repeat. The questions are synthetic. The existing workflow records are development data. The model sees only the questions. Its task is to suggest filters, independent of the observed job outcomes.

- **Single** sends each question separately and gets a short outcome label or hold.
- **Words** sends four questions together and gets four labels separated by spaces.
- **Letters** uses the same batch and spacing with a six-letter legend.
- **Split** resolves exact list requests using the released grammar and uses the single-question model for the rest.

Primary comparisons are words vs single, letters vs words and split vs single. Also compare split against words. One turn per model call, no retries, no shared history or cache. Run temperature zero, seed 72, one local slot, Qwen2.5 Coder 1.5B and SmolLM2 1.7B at Q4_K_M. Shuffle tasks and methods, then reverse both. Count input and output tokens, elapsed time including prompt construction, local inference and verified list delivery, excluding model startup, warmup, archive reading, grading and logging. No model needs to copy IDs.

Score all four classifications together, plus question errors, formerly correct answers lost, wrong suggestions, extra turns, and actual ID lists returned. A suggestion alone never authorizes delivery. Require a match with the released list grammar on the original wording and a checked binding for the approved attempt. Compare each returned list independently with the original job records. Empty lists count. An unresolved question stays unresolved even when the proposal was correct. Report a direct local control separately.

Use paired checks on all batches and joint successes with 4,000 bootstrap samples clustered by workflow. Require no lost batch or question, no new unsafe proposal or extra turn at equal or better accuracy, 20% fewer total tokens, a lower 95% time saving above 10% and p95 regression at most 5%. Any wrong delivery fails. A useful automatic route also needs at least 90% coverage of answerable requests. These tests cannot establish a whole-session speedup.
