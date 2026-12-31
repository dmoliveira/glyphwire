# Can a tool send eight Git reads once?

## Protocol fixed before timing

Take the last 120 first-parent commits ending at `17248fdb33bc81a1ee20063d6f486ce6dc1a2e2b` in chronological order. Divide them into 15 disjoint windows of eight. Test three read patterns on each window using tracked paths across the whole repository.

* **Inventory** returns the complete file list at each revision.
* **Review** returns the paths differing from the parent of the first revision at each step.
* **Activity** returns the paths differing from each revision's own first parent. This is the low-repetition control.

Use Git with rename detection disabled. Keep empty sets, additions, deletions, repeats and reversions. Compare eight separate local Codex MCP calls, one plain JSON batch, and one self-contained batch that selects among full lists, adjacent repeats and a path dictionary with step membership. Use the shorter representation measured by o200k_base including format markers. Also score cl100k_base and report simple repeat and dictionary controls. No prior batch or model memory is available. Reject a missing or mismatched scope or an invalid reference. Verify the decoded lists against all eight original answers. Altered but well-formed answers require trusted source comparison.

Run two sweeps, reversing task and arm order. Count request JSON and result text separately from the actual client time, including encoding and host decoding. Use identical preloaded data for all three. Exclude Git collection, discovery, warmup and offline grading. Bootstrap paired summed time by window. Do not infer model accuracy or speed from these calls. The compact batch needs zero mismatches, at least 20% token savings on both tokenizers and a 95% lower time saving bound above 10% against plain batching within a workload to qualify for further speed testing. Report regressions. No stable changes.

Also measure the cost of handing **just the last complete list** to a downstream reader after host decoding. Compare against a direct last-only request. No claim that an LLM can interpret compressed history.

Add a fourth arm before collecting measurements. It picks the shortest UTF-8 payload from the same three encodings, avoiding live tokenization. Measure any token penalty against the exact selector. Reconstruct the complete history on the host, including for this arm. Randomize all four arms together.

## Follow-up protocol

The first timing intervals cross zero for the byte selector. It picked the bitmap in every inventory and review window. Freeze a cheaper rule before testing another repository. For inventory and cumulative review, build the bitmap directly. Leave activity as plain JSON. Compare this rule to plain batching and byte selection on Glyphwire and the last 80 first-parent commits at [Caveman](https://github.com/JuliusBrussee/caveman/tree/84cc3c14fa1e10182adaced856e003406ccd250d). Use only Git path metadata. This measures transfer across histories and does not evaluate the Caveman product. Use six shuffled orders and their reversals per project, with each possible arm order represented equally for each window. Apply the original thresholds for each workload separately. Retain slow observations. Treat Glyphwire as development. A transferable speed result needs to pass on both repositories. Also report tail latency.
