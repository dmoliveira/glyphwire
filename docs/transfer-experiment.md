# Experiment 14 · Tool data in six settings

This protocol is fixed before the scored model calls. The original 13 studies remain unchanged. Before registration, a tokenizer probe verified the generated fixtures, compaction and exact reconstruction. The probe is a size measurement, with no model answers or timings.

## Paired test

Use the same pinned Qwen3 4B Instruct 2507 Q4_K_M, local llama.cpp server, single warm slot, temperature zero, no cache, and output grammar for one letter or STOP. No use of hosted assistants, private user data or chain of thought. The tool result is precomputed. Include constructing the request, validation, all filter work, local inference and retries in the elapsed total.

Run the following from the locked environment, with the server in the [reproduction guide](reproducing.md).

```sh
python -m bench.transfer_counts --out runs/transfer-counts.json
python -m bench.live --layout transfer --n 16 --seed 4099 --out runs/transfer
python -m bench.audit runs/transfer
python -m bench.report runs/transfer --export runs/transfer-pairs.json
python scripts/evaluate_efficiency.py --input runs/transfer-pairs.json --brief --by-order
```

Pair the unmodified result (`brief`) against the opt-in filter (`wire`). Both get the same serialized envelope with the previous assistant tool call, same data, question, ID grammar and optional retry. The format is selected from the trusted tool name only. JSON is minified in both controls. For JSON Lines, the control is one minified object per line. Log repeats are contiguous by design, so results may differ substantially on logs carrying timestamps. The filter requires at least eight tokens saved under `o200k_base`, including the columns or repetition key. The server measures its own tokenizer on the complete prompt and reply.

| Family | Task | Input | Variation |
|---|---|---|---|
| Issues | Find the blocked review | JSON result in a paginated envelope | Nested author object |
| Inventory | Find the pickup site by city | JSON items | Nested location and stock objects |
| Events | Identify a rollback | JSON Lines | Service, region, duration and event type |
| Logs | Find a failed worker | Raw text | 3 to 7 identical lines per worker |
| Search | Match pt-BR in two document collections | Nested JSON | Distractors include pt-PT |
| Tiny | Select the entry with a true flag | One JSON object | Negative control. No payload change expected |

There are 16 independent generated cases per family, four with no matching target. Each runs twice per format with reversed order. That gives 96 distinct cases, 192 pairs and 384 scored attempts. The seed is 4099 and the case digest is `6c9acc8d17ded6c038f7357cec1bf3b469aa94413405e602edca75373b974f95`. Two unscored warmups precede the trial. The tested data is synthetic and intentionally regular.

## Decision rule

The primary comparison includes all six families. Use the same [quality and timing criteria](experiment.md) as the earlier study. No lost successes, no additional unsafe proposals, no extra turns at equal or better outcomes, positive token and time savings on all pairs and on paired successes, and a positive lower 95% time-saving bound for both. Bootstrap 4,000 draws over the 96 tasks, keeping both sweeps together per task. Show individual families descriptively and flag slower tails or failed questions. Do not select the best family as the main result or infer a speedup across arbitrary tools, hosts or providers.
