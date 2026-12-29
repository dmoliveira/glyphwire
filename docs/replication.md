# Second checkpoint, same inputs

## Protocol fixed before running the smaller model

A small coding model may react differently to abbreviated data. Test the exact client workloads on **Qwen2.5 Coder 1.5B Instruct Q4_K_M**, using the [pinned download](../scripts/fetch-model.sh) and the same server build. This changes the generation, scale, tokenizer and training of the model together. The two checkpoints belong to the same model family.

Run the following workloads in this order, with fresh local state and the same controls in each pair. Leave the input, task ordering, sampling settings, tool servers and decision rules unchanged. Keep every scored response, timeout and invalid output. This is a **sensitivity check** on already designed tasks. These are not independent questions or an unseen test set.

| Workload | Control | Candidate | Extra control | Scored attempts |
|---|---|---|---|---:|
| Named log fields | Original | `labels` | — | 192 |
| Typed condition | Original | `lookup` | Unrestricted rows from the reference adapter | 288 |
| Repository symbols | Minified JSON | `json` | Short text | 288 |

Require the **same task fingerprint, same arm order, same tool bytes and same model-visible message text through the first decision** as the 4B run. Check completion counts, scores, unsafe proposals, extra turns, task-level timing intervals and both tail percentiles independently. A cross-model win must pass the existing within-run rule for each checkpoint against the primary baseline, with no case dropped. Report every regression against the extra controls. A change in relative time is not evidence of a hardware or model speed ranking.

All reads go through the real Codex MCP client. This tests a warm local inference path. The model receives the tool result and picks an ID or stops. The driver initiates each read. A network model, freely acting assistant and full work session are outside this comparison.

## Repeat

Use a full clone, the [locked environment](reproducing.md), the [reference adapter](host-experiment.md) in `.local/ref-21` and the original [Git revision](git-experiment.md). In one terminal start an otherwise idle model server.

```sh
MODEL="$(scripts/fetch-model.sh coder)" scripts/serve.sh
```

In a second terminal with the same server port and working directory, run these commands sequentially. Use new output directories.

```sh
. .venv/bin/activate
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m bench.host --layout logclient --out runs/coder/logclient
python -m bench.host --layout lookclient --baseline-cli .local/ref-21/bin/glyphwire --out runs/coder/lookclient
python -m bench.host --layout symbols --out runs/coder/symbols
for job in logclient lookclient symbols; do
  python -m bench.audit "runs/coder/$job"
  python -m bench.report "runs/coder/$job"
  python -m bench.focus "runs/coder/$job"
done
```
