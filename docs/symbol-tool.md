# Exact Python names across coding clients

## Why add another option?

In [experiment 25](git-experiment.md) the compressed symbol table got 92/96 correct, matching the direct JSON total. Four previously successful calls failed. On both sweeps the model guessed a definition for the absent `restore_events`. The short text control made the same mistake. If the host already knows the exact name, choosing a row is unnecessary.

The optional `find_symbol` server handles one narrow request. A caller supplies an exact Python identifier. The operator chooses an explicit list of files when launching the server. It returns a top-level function or class location, or an explicit absence or ambiguity within that snapshot. No general query parser, filesystem tool or model-based translator is involved.

## Check fixed before implementation

1. Reuse the source revision, scopes and 36 exact-name prompts already defined in the Git trial. Pass only the requested name as a structured argument. Count all nine exact-name cases per scope, including the three misses. Exclude the twelve responsibility questions because no literal name is available. Disclose the subset. Add two queries for `run` in the adapter scope where two files define the same name. Both must report ambiguity.
2. Test an installed package in a clean directory. Extract the named Python files from the frozen revision without executing their code. Check all discovered definitions independently against the archived Git index. Verify each returned path, line, kind and status through both the Codex MCP client and the official TypeScript MCP SDK. Include missing and ambiguous results. Include a negative request for a path outside the interface.
3. Compare response **content** tokens under `o200k_base` and `cl100k_base` with the same full minified JSON, full short index lines, and a simple exact filter over those lines. For a tie on no matches the simple filter prints `missing`. It keeps every matching line on ambiguity. The strongest short control can be smaller. Keep that result. This is a targeted query versus a complete index, with different response contracts. No end-to-end speed or model-quality claim follows from the count.
4. Measure the actual per-call time through warmed clients and the one-time setup separately. Do not compare startup across different tools as if they did the same work. Retain results on all requests. No model calls, model-generated question or billed API use. The additional checks are separate from the model studies.
