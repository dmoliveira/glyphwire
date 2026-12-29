# Finding a Python definition by name

[Interactive results](https://dmoliveira.github.io/glyphwire/native/#lookup) · [Predeclared comparison](https://github.com/dmoliveira/glyphwire/blob/2a1f7eb10a3aa270ba252110913ab600c1783a8d/docs/navigation-protocol.md) · [Run records](../results/native-navigation/observations.jsonl) · [Full statistics](../results/native-navigation/summary.json)

**An exact name narrowed the search.** A local Qwen3 4B model using Claude Code answered all 74 attempts correctly with the installed Glyphwire server. It used 33.9% fewer tokens than with the full JSON index. Its elapsed time fell by 6.7%, with a 95% interval ranging from a 1.5% slowdown to a 14.1% saving. Timing remains inconclusive.

**If a plain lookup already returns the exact text you need, keep it.** The in-memory exact-text control got all 74 right and used 716 fewer tokens across the entire run. The comparison tested four different tools. Two sent a full index to the model. Two accepted the exact identifier. Only the Glyphwire server parsed the selected files during each timed invocation.

## Complete client runs

| MCP tool | Correct | Total tokens | Total time | p50 | p95 | p99 |
|---|---:|---:|---:|---:|---:|---:|
| Full JSON index | 72/74 | 88,826 | 426.50 s | 5.383 s | 9.176 s | 12.766 s |
| Full text index | 72/74 | 69,716 | 388.60 s | 4.759 s | 8.279 s | 13.183 s |
| Exact text lookup | 74/74 | 57,998 | 392.64 s | 5.083 s | 8.835 s | 10.147 s |
| Installed `find_symbol` | 74/74 | 58,714 | 397.89 s | 5.056 s | 10.223 s | 13.860 s |

These are 37 queries repeated in reverse format order. Every attempt took two model turns and one tool call. All 296 delivered the expected payload and all four formats repeated their replies across sweeps. In both sweeps the name `run` had two definitions. The full JSON response elicited an invalid answer. The text index elicited a location where the client needed `AMBIGUOUS`. Both exact lookups handled this correctly. There were no lost passes, added turns or new potentially unsafe replies for Glyphwire.

| Starting tool → installed Glyphwire | Token saving | Time saving · 95% interval | Pairs both correct | Time saving on those pairs |
|---|---:|---:|---:|---:|
| Full JSON index | 33.9% | 6.7% · −1.5 to 14.1% | 72 | 6.3% · −1.8 to 14.4% |
| Full text index | 15.8% | −2.4% · −9.7 to 4.6% | 72 | −3.0% · −10.5 to 4.4% |
| Exact text lookup | −1.2% | −1.3% · −8.3 to 5.6% | 74 | −1.3% · −8.3 to 5.6% |

Negative savings indicate an increase. The two secondary comparisons failed the efficiency rule. The 95th percentile wait increased against all three baselines. The server, tool and client started fresh for every attempt. The model stayed warm. Other work was running on the same Mac, so these intervals describe one shared environment. The 99th percentile is the maximum in each group.

## When the caller already knows the exact name

```sh
glyphwire symbols --name Cart src/cart.py
glyphwire config --host codex --name project-api --symbols src/cart.py
```

The first command returns the result directly. The second prints a server entry for later agent queries. Use a real project-relative file. The [direct path](../results/native-navigation/direct.jsonl) matched all 37 expected JSON results with no model calls. The sum across fresh processes was 16.25 seconds, with 0.406 s median, 0.768 s p95 and 0.956 s p99. These are different operations from a model reading a user request and choosing a tool.

The underlying [Git revision](https://github.com/dmoliveira/glyphwire/tree/971217be10dff2bbfcbf20ba105d3f690c9ad393) supplied 78 real definitions in four scopes. The inventory was verified with both Git and the Python syntax tree. This reuses earlier exact names. It cannot establish performance on a new repository, on a description without a name, on arbitrary syntax or in hosted Claude sessions.

Replay the archived observations with `python -m bench.native_report --navigation --check`. The [protocol](navigation-protocol.md) describes the live setup, including the required full Git history.
