# Experiment 20 · Keep changing field labels in logs

A row in the second log design can say `00Z I mailbox retry`. A reader must use the line pattern above it to tell which part is a worker ID. That layout lost previously correct answers on ordered events. Can we leave `worker=I` and `event=retry` intact and save tokens elsewhere?

## Rule fixed before scoring

On LF-terminated, equal-width, single-space records, share only words that are identical in every row, recording their zero-based positions. A common date and minute prefix of the first word can move into a `time=` header. The remaining terms retain their full key and value, in order. Adjacent identical lines may carry a repeat count. No event search or field ranking is allowed. The encoder sees only the log. The alternative is exact run encoding. The smaller lossless candidate must save eight or more tokens on the fixed counter, or leave the source untouched.

This is a restricted application of shared values, repeated runs and log templates. See the [sources and distinctions](prior-art.md), the [encoder](../glyphwire/labels.py) and the [tests](../tests/test_labels.py). It stays experimental until evaluated. Restoring the text exactly does not guarantee the model will use it correctly.

## Matched comparison

Use a new seed 10837 with the four log families from [the component protocol](component-experiment.md), 12 tasks per family, two reversed orders and 96 matched attempts per comparison. Each family contains three absent targets. Original text is primary. Re-run the previous row template, both Caveman components and RTK OSS log on the very same inputs. No recovery call. Time covers the model decision and validation after all six texts have been prepared. Apply the [same decision rule](transfer-experiment.md#decision-rule) to each comparison and show the total plus each family. No cross-study timing comparisons.

The first [conversion](../results/control-inputs/labellogs.jsonl) supplies every prompt. The [second conversion](../results/control-inputs/label-replication.json) checks byte stability without selecting more favorable output.

```sh
python -m bench.live --layout labellogs --n 12 --seed 10837 --out runs/labellogs
python -m bench.audit runs/labellogs
python -m bench.report runs/labellogs
python -m bench.focus runs/labellogs --base trim
```
