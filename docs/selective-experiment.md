# Experiment 15 · Filter only two named tools

This is a follow-up to the [six-setting trial](transfer-experiment.md). Early results there showed a problem. Rebuilding every value did not guarantee the model would answer correctly on issue pages or search hits. The two largest isolated token savings came from JSON Lines and repeated log lines. Both are line-oriented tools whose records are easy to isolate.

## Frozen decision

Only the tool named `events` (JSON Lines) and the tool named `logs` (plain text with identical neighboring lines) can be changed in the candidate. Keep all four JSON tools untouched, including inventory and the tiny control. This is a host policy chosen using experiment 14. No tooling can see the right answer or change policy based on the current question. Test it on a separate seed and range of case IDs with the same generator and schemas.

| Arm | Allowed changes |
|---|---|
| `brief` | Original data, including already minified JSON rows |
| `alltools` | The opt-in filter from experiment 14 for every tool |
| `wire` | The same filter restricted to the two tools above |

The primary comparison is `wire` against `brief` over all six families, including the four with no expected prompt change. Secondary comparisons with `alltools` and individual families describe the trade-off. Expect fewer tokens on the primary comparison. Timing may be noisy. A slower tail or any extra turns at equal or better outcomes must be disclosed.

Use the same [decision rule](transfer-experiment.md#decision-rule), ID grammar, STOP option, timing boundaries and local model as experiment 14. Shuffle the order of the three formats per task and reverse it for the second sweep. Include 24 generated cases per family, six with no match. This gives 144 cases, 288 pairs per comparison and 864 scored attempts. The seed is 7307. Indices are 20 through 43. The case digest is `c1e07a3e13f5e9a207d602889802365d7faded9c2c33174bb66d61bb5974740b`.

```sh
python -m bench.live --layout selective --n 24 --start 20 --seed 7307 --out runs/selective
python -m bench.audit runs/selective
python -m bench.report runs/selective --export runs/selective-pairs.json
python scripts/evaluate_efficiency.py --input runs/selective-pairs.json --brief --by-order
```

The templates and answer vocabulary are familiar. Some trivial control payloads repeat. Success here could support an allowlist for these generators on this model. It cannot establish a safe default for other tools, real logs, long chats or a hosted coding assistant.
