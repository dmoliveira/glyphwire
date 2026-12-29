# Request filter experiment

The main study combines vocabulary and tool representation. This separate check isolates the shipped preprocessor in a chat message history. Plan fixed before running the new model calls.

```sh
python -m bench.live --layout records --n 12 --seed 767 --out results/records
```

Use 12 synthetic test-result tables and 12 office directories of 8–20 records. A request asks for the ID of a failed check or the ID of the office in a specified city. Four requests have no match. All 24 cases run in three formats and both orders, 144 scored attempts. The server sees an identical system instruction and user request, a prior assistant tool call and a named tool message. Every arm has the same ID or STOP grammar and one formatting retry. No choice grants authority. The original test run or directory lookup is already complete, so its cost is outside this measurement.

| Arm | Tool content |
|---|---|
| brief | Minified array of JSON objects |
| columns | Model-ready column JSON constructed directly from rows |
| wire | Same minified objects as brief, then the actual named-tool request filter |

Charge every arm for preparing the record data, serializing and reading the request envelope, generating the grammar, inference and validating an answer. Charge the wire arm for its own filter work, including exact round-trip checks. The filter estimates relative content costs using `o200k_base` locally. It makes no extra calls to the model. The server measures actual Qwen prompt and reply tokens. History length, wrapping and stopping tokens can affect counts. When columns and wire reach the model as identical messages, compare prompt fingerprints and attribute any timing difference with caution.

Apply the [paired quality and time gate](experiment.md) to **wire against brief** across all 24 cases. Also report **wire against columns** and both task families separately. The direct control can show whether a tool producer could achieve the same savings by emitting a standard JSON layout itself. These are intentionally small extraction tasks. A deterministic lookup is sufficient if an application has already identified the criterion and the field to match.
