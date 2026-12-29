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

## What happened

All 768 pairs of first prompt hashes, tool packet bytes and order positions matched across checkpoints. Run `python -m bench.replication` on the archive to verify that claim. Counts are per format and include 48 tasks in two orders. Lost and gained refer to individual decisions that changed correctness. Positive percentages are savings.

| Workload | Model | Correct / 96 | Lost / gained | Tokens saved | Time saved | 95% time interval |
|---|---|---:|---:|---:|---:|---:|
| [Logs](../results/logclient/report.md) | Qwen3 4B | 96 → 96 | 0 / 0 | 67.0% | 56.0% | 47.7 to 62.2% |
| [Logs](../results/coder-logs/report.md) | Coder 1.5B | 58 → 58 | 4 / 4 | 66.7% | 36.9% | 20.8 to 49.8% |
| [Lookup](../results/lookclient/report.md) | Qwen3 4B | 96 → 96 | 0 / 0 | 45.3% | 28.8% | 21.0 to 35.9% |
| [Lookup](../results/coder-lookup/report.md) | Coder 1.5B | 42 → 34 | 20 / 12 | 45.0% | 27.6% | 17.1 to 37.5% |
| [Git](../results/symbols/report.md) | Qwen3 4B | 92 → 92 | 4 / 4 | 31.3% | 23.9% | 15.7 to 30.7% |
| [Git](../results/coder-git/report.md) | Coder 1.5B | 46 → 48 | 10 / 12 | 31.0% | −99.8% | −133.5 to −71.8% |

**No tested format cleared the rule on both models.** No extra model turns occurred in this group. Each run was a single constrained answer after a driver-initiated tool call. The smaller model made unsafe proposals on all 24 no-match log cases and all 24 no-match lookup cases in both formats. It guessed less often on absent Git names with compact JSON (24 → 12 proposals), yet lost ten previous successes. Timings include scheduler noise. The Git slowdown occurred in both orders on this shared machine. Repeating in isolation would better characterize the effect.

### Where simple controls win

- In lookup, unrestricted rows used 28,732 tokens on Qwen3 versus 39,220 checked. Raw speed came with two wrong guesses that the checked format avoided. On Coder 1.5B both compact choices got the same 34 right. Checked rows used 35.9% more tokens and 6.6% more time than unrestricted rows. That timing interval spans zero.
- For Git, short text achieved 90/96 on the 4B model at 30,720 tokens. Compact JSON scored 92/96 at 38,112 tokens, losing two and gaining four relative to text. On 1.5B, short text led on both correctness and token count at 56/96 and 31,200 tokens. Compact JSON lost sixteen of those correct answers and gained eight, using 23.7% more tokens and 17.9% more time.

If the application already has a literal condition, try [direct ID lookup](integration.md) or [exact symbol lookup](symbol-tool.md) first. These answer narrower questions and bypass generation. For a semantic choice, validate the model on representative cases, especially misses and ambiguity. Keep the original accessible.
