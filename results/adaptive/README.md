# Can a list of commit numbers beat filtering?

## Protocol frozen before inference

Test the same [historical question](../evidence/README.md) on all ten disjoint eight-commit windows from the [pinned Caveman history](https://github.com/JuliusBrussee/caveman/tree/84cc3c14fa1e10182adaced856e003406ccd250d). Its path metadata was used for an earlier transport experiment. These are new model questions. This exercise does not run Caveman or compare products.

For each window select five real paths, favoring repeated touches, plus one absent near match. Shuffle them. Alternate two base conditions. Even windows start immediately after the shared base. Odd windows use a base four commits further back, favoring a path already different when the window starts. Count touches only within the selected eight commits. Keep the same question and JSON answer schema for every format and both models.

* **Filtered** sends the requested paths in two lists per step.
* **Bits** sends two eight-character membership strings per path.
* **Adaptive** sends ordered step numbers for each path's individual touches. Use the first touch as the first difference only after checking equality for all six paths against the common-base comparisons. Otherwise include the separate first-difference column. Use filtered lists if the proposed packet is no smaller in UTF-8. Hold if the evidence is incomplete. Do not infer relevance from arbitrary prompts.

Run GPT-6 Luna and GPT-6.1 Terra through isolated low-effort Codex threads. Each model sees each format once per window. Alternate the leading model and reverse format order across models. Balance relative order across ten windows. No answer retries. Time model turns including the tool's format selection and serialization, excluding Git loading, integrity audit and thread creation. Preserve token usage including cache reads. A reference host can answer the fixed query directly, with zero model calls. Evaluate that control separately.

Compare adaptive with filtered and with bits on matched tasks and on joint successes. Report per-path accuracy, lost answers, request counts and 95% paired bootstrap intervals over windows. Apply the earlier speed criteria to each model. Require no lost tasks or path answers and no extra requests, at least 20% lower total tokens, lower time saving bound above 10% and no more than 5% p95 regression on both populations. No speed or reliability claim beyond this pilot.
