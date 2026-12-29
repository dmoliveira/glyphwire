# Exact Python names across coding clients

## Why add another option?

In [experiment 25](git-experiment.md) the compressed symbol table got 92/96 correct, matching the direct JSON total. Four previously successful calls failed. On both sweeps the model guessed a definition for the absent `restore_events`. The short text control made the same mistake. If the host already knows the exact name, choosing a row is unnecessary.

The optional `find_symbol` server handles one narrow request. A caller supplies an exact Python identifier. The operator chooses an explicit list of files when launching the server. It returns a top-level function or class location, or an explicit absence or ambiguity within that snapshot. No general query parser, filesystem tool or model-based translator is involved.

## Check fixed before implementation

1. Reuse the source revision, scopes and 36 exact-name prompts already defined in the Git trial. Pass only the requested name as a structured argument. Count all nine exact-name cases per scope, including the three misses. Exclude the twelve responsibility questions because no literal name is available. Disclose the subset. Add two queries for `run` in the adapter scope where two files define the same name. Both must report ambiguity.
2. Test an installed package in a clean directory. Extract the named Python files from the frozen revision without executing their code. Check all discovered definitions independently against the archived Git index. Verify each returned path, line, kind and status through both the Codex MCP client and the official TypeScript MCP SDK. Include missing and ambiguous results. Include a negative request for a path outside the interface.
3. Compare response **content** tokens under `o200k_base` and `cl100k_base` with the same full minified JSON, full short index lines, and a simple exact filter over those lines. For a tie on no matches the simple filter prints `missing`. It keeps every matching line on ambiguity. The strongest short control can be smaller. Keep that result. This is a targeted query versus a complete index, with different response contracts. No end-to-end speed or model-quality claim follows from the count.
4. Measure the actual per-call time through warmed clients and the one-time setup separately. Do not compare startup across different tools as if they did the same work. Retain results on all requests. No model calls, model-generated question or billed API use. The additional checks are separate from the model studies.

## Use it

With the installed CLI in this repository, these commands look up the same name and print an optional Codex server configuration.

```sh
glyphwire symbols --name Selection glyphwire/actions.py glyphwire/selection.py
glyphwire config --host codex --name api --symbols glyphwire/actions.py glyphwire/selection.py
```

The first command returns `{"status":"found","path":"glyphwire/selection.py","line":9,"kind":"class"}`. Substitute your own files. Review and merge the second command's output once in the host configuration. The host can call `find_symbol` with `{"name":"Selection"}`. It cannot request a path, a command, or an expression. The standalone CLI supports both commands without a tokenizer. No command edits your settings.

Only use explicitly chosen, trusted source files in a stable checkout. The server parses UTF-8 Python without importing it and indexes only direct top-level functions, async functions and classes. Decorated functions report the definition line. A nested function, method, imported alias or dynamically assigned name is outside this contract. Use the exact identifier as exposed by Python's AST. Missing means absent from this snapshot. Ambiguous means more than one matching declaration. A source edit needs a **server restart**. Check the source again before any change.

Paths are relative to the project and must point to regular `.py` files. The command checks for path traversal, symlinks, junctions and duplicate files. It caps input at 128 files, 1 MiB per file, 8 MiB combined and 4,096 definitions. It does not sandbox Python's parser or protect against a concurrent filesystem adversary. Paths can be sensitive even without code. Use a restricted workspace and never expose this tool to untrusted files or clients.

## Observed results

The [captured replies and timings](../results/symbol-tool.json) are from an installed 0.2.0 wheel. The AST agreed with the Git snapshot on **78 definitions across 13 files**. Both clients passed all 38 lookups, including 24 hits, 12 misses and two checks for the same duplicate. Both rejected an unexpected path field and answered a subsequent query. This uses no language model.

| Counter | Full JSON | Short index | Exact line filter | Structured lookup |
|---|---:|---:|---:|---:|
| o200k_base | 17,082 | 7,740 | **259** | 554 |
| cl100k_base | 16,992 | 7,668 | **258** | 552 |

For the 36 literal requests, returning just the structured answer removed 96.8% of the full JSON content tokens. The line filter used less than half the structured answer's tokens. Prefer a simple filter when it already meets the contract. Structured results explicitly distinguish missing and ambiguous and return named fields. These counts exclude tool schemas, calls and the rest of a session.

| Client | Setup across four scopes | Median | p95 | p99 |
|---|---:|---:|---:|---:|
| Codex CLI 0.180.0 | 4.575 s | 1.82 ms | 19.94 ms | 44.38 ms |
| TypeScript SDK 1.32.3 | 6.007 s | 9.95 ms | 49.15 ms | 50.97 ms |

Each timing row uses 38 requests and one startup on a busy shared Mac. Treat the tails as descriptive. The JavaScript client starts servers differently from Codex. For a single lookup, run the direct CLI.

## Reproduce

Use a full clone, `make setup`, Codex CLI and the [SDK installation](reproducing.md). Use the path to a fresh wheel installation for the last command. The first two checks inspect the archived results and original Git objects.

```sh
. .venv/bin/activate
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m bench.exact --check
python -m bench.symbols --check-source
NODE_PATH="$PWD/.local/sdk/node_modules" python -m bench.exact --cli .venv/bin/glyphwire --out runs/symbol-tool.json
```
