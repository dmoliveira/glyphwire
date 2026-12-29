# Experiments 18 and 19 · Keep the identifier beside the value

**Why change it?** The ID-vector representation lost 46 of 96 previously correct answers on fresh tables. A model needs to associate a value with the right ID. A vector can make it count across distant positions. This is a proposed explanation, not an established mechanism. A follow-up tests a simpler way to preserve that association.

The [preceding component protocol](component-experiment.md) still applies, including its limitations. Both candidate algorithms were implemented before selecting any replies in these new trials. Each receives only the original payload. The tokenizer can choose a separator or a representation. It receives neither the question nor the expected answer. Neither experiment selects a subset of questions after scoring.

## Representation

**Tables.** Require unique string IDs and a uniform, ID-first sequence of fields. Use one row per record. Compare comma, tab, space and vertical bar after testing that the delimiter is absent from every encoded cell. Compare the full table with a version that moves globally constant fields into the header at their exact zero-based positions. Cells are unquoted word strings or canonical JSON scalars. Record the number of rows. Uncertain input stays unchanged. See [rowwise.py](../glyphwire/rowwise.py) and [prior work](prior-art.md).

**Logs.** Split equal-width LF-terminated lines on literal spaces, equals signs and colons. Keep every shared segment verbatim in a pattern. Write the varying segments in order on one line per record or consecutive run. Each asterisk is one cell. An asterisk in the original rules out the pattern. The header declares the original length and whether a leading count is present. Also consider the original repeated-line codec. Validate byte-for-byte before use. No language model decides which lines to retain.

Both candidates require at least eight tokens saved with the frozen counter. Retain source JSON values and key order or the entire original log text. The comprehension measurement uses the local model's own tokenization of full prompts and replies.

## Predeclared tests

| Layout | Seed | Alternatives alongside original and candidate | Paired attempts per control |
|---|---:|---|---:|
| `rowgrids` | 8407 | CSV, TOON, prior ID vectors | 96 |
| `rowlogs` | 9571 | RTK OSS log, Caveman Engine, trim-2, prior JSON template | 96 |

These are new generated instances of familiar schemas. Reuse the same distribution of sizes, 12 cases per family, including three no-match tasks, and two reversed sweeps. Do not compare raw times across different studies. The full group is primary. The prior codec is re-run in each block to check the revision. The primary comparison is against original data. CSV and TOON are the competitive controls for tables. Compare logs separately with every tool even when one returns only a summary. A claim of a win over any control requires meeting the same [per-comparison rule](transfer-experiment.md#decision-rule) against it. Report all losses and uncertain results. The local decision clock excludes format preparation on every arm.

The [table packets](../results/control-inputs/rowgrids.jsonl) produce case digest `25d1eaae2183cb1ac125a45da5acc3564ada999c63ca6fc9d83864290f4c1178`. The [log packets](../results/control-inputs/rowlogs.jsonl) produce `c5b13166ca6bf022c87ba4a19f55becf068b2c0d8aff550d928b7f048b565314`. A [second conversion](../results/control-inputs/row-replication.json) is recorded for reproducibility. The first conversion is used throughout.

```sh
python -m bench.live --layout rowgrids --n 12 --seed 8407 --out runs/rowgrids
python -m bench.live --layout rowlogs --n 12 --seed 9571 --out runs/rowlogs
for name in rowgrids rowlogs; do
  python -m bench.audit "runs/$name"
  python -m bench.report "runs/$name" --export "runs/$name-pairs.json"
  python scripts/evaluate_efficiency.py --input "runs/$name-pairs.json" --brief --by-order
done
```
