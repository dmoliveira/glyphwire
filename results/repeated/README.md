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

## Follow-up design after inspecting early routing errors

Test a separate local method on the same development data. The producer receives a tuple of individual questions with one scope. Use complete approved list patterns and literal API names to map each item to a canonical filter. Defer vague deadlines. Bind each recognized query to the current attempt and job inventory. Encode outcomes as F, S, C, K, T and holds as H. Check the exact ordered vector against a trusted batch kept outside the message. Return lists locally. The vector carries no authority and cannot identify a request by itself. A different request or altered job data must fail. Do not split arbitrary prose.

Report direct coverage, wrong lists, correct empty lists, unsupported cases and tamper checks. Also test a separate wording set with unseen positive and negative patterns. Count token costs for the vector versus terse space-separated filters and the original questions, including a one-time legend sensitivity check, using two local tokenizers. These are payload counts for a cooperating host, separate from measured inference. A local call needs no text transport. This extension was written after seeing the fixture vocabulary. It does not demonstrate generalization to real user wording.

For transfer, freeze 15 positive questions absent from the development draws and 15 negatives. Use each once on each of 30 additional public attempts from Python, Node.js and Ruff. Select the first five completed push runs and the first five additional failed runs per project, retaining partial pages as unavailable. Shuffle the 30 questions per attempt and group into batches of six. Use the existing list grammar as control. No new model runs for this transfer.

## Local processing hypothesis

For a batch entirely within one trusted process, retain an immutable sorted copy of the current job IDs and outcomes, scoped to the original run and attempt. Validate and compare the entire delivered inventory once, then group by conclusion. Compare against binding and verifying every question separately with the identical extended grammar. No shared state between batches. Both must return identical codes, holds, ordered IDs and empty lists. Require the same rejection checks. This trades retained local data for avoiding repeated job parsing. Neither control uses a model. Compare all 180 development batches plus 150 transfer batches separately with randomized order reversed on the second sweep. Time binding through verified delivery. Bootstrap by workflow. No minimum latency claim for sub-millisecond operations.
