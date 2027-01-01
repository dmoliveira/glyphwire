# 16 · Does matching names transfer?

[Offline D3 dashboard](index.html) · [Share card](card.png) · [16-study PDF](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Protocol](PROTOCOL.md)

**37.2% fewer tokens and one previously correct answer lost.** The [Study 15](../verification/) result partly replicated. The local rule recovered all 26 matching names correctly, yet the smaller model batch lost a NetworkX answer. The frozen reliability criterion failed. Keep this research out of automatic code edits.

## A fresh comparison

We masked the first keyword of ambiguous calls with multiple legal choices. We froze five packages before scanning. Black contributed 3 sites, Django 12, NetworkX 25 and Rich 6. Markdown-it-py yielded none. No package exceeded the cap of 28. These are new packages for this live experiment series. Model training exposure is unknown.

Full agreement requires Luna and Terra to return the same non-null label. Names first fills bare variable or final attribute names that appear on the legal menu, then applies agreement to the rest. Both paths retain original IDs and hints. Invalid answers and disagreements go to review. We also evaluated each model separately using the same responses.

| Workflow | Correct / 46 | Wrong | Review | Tokens | Requests | Sequential seconds |
|---|---:|---:|---:|---:|---:|---:|
| Both, full | 44 | 0 | 2 | 5,830 | 10 | 40.19 |
| Both, names first | 43 | 0 | 3 | 3,662 | 10 | 35.13 |
| Luna, full | 45 | 0 | 1 | 3,044 | 5 | 23.84 |
| Luna, names first | 43 | 0 | 3 | 1,927 | 5 | 18.11 |
| Terra, full | 44 | 0 | 2 | 2,786 | 5 | 16.36 |
| Terra, names first | 45 | 0 | 1 | 1,735 | 5 | 17.02 |

The combined path took 12.6% less sequential time, faster in four of five batches. The 95% paired bootstrap interval for savings was 2.2% to 25.4% using 4,000 batch resamples. That clears our timing criterion on these five batches only. One was shared and two came from NetworkX. Each distinct prompt ran once per model, so service variation and sampling remain plausible contributors. Terra alone took 4.1% longer on the smaller input. No path added requests to its matched baseline.

The local rule handled 26 sites, leaving 20 for the models. At [NetworkX line 269](https://github.com/networkx/networkx/blob/networkx-3.5/networkx/algorithms/tree/tests/test_branchings.py#L269), both models supplied `default` on the full batch. Luna abstained on the smaller batch. Terra kept the correct label. On a Black call, the models swapped which one abstained. Both declined one Rich call. Rich had no local matches so we reused the full observations.

The [raw log](trials.jsonl) covers 20 physical requests consuming 9,320 input and output tokens, including two stress requests. The table reuses observations and charges each workflow for the calls it requires. Timing includes routing, prompt rendering, thread setup and validation. It excludes shared scanning, server startup and manual review. The [analysis](summary.json) includes all site transitions, matched comparisons and batch costs.

## Why agreement cannot prove intent

Consider two valid uses of a function with optional keywords `source` and `destination`.

```python
copy(source=source)
copy(destination=source)
```

After hiding the keyword both become the same packet. A deterministic decoder that commits to either label must fail on the other original. We tested eight such pairs, each with one shared prediction per model. Luna, Terra and the local rule all selected the matching name every time. Each method recovered 8 of the 16 possible originals and missed 8. This is a constructed boundary case. Its 50% error rate says nothing about the frequency of misleading names in real repositories.

## A different task where a compact vocabulary works

For tool-to-tool handoffs, the sender may already know the answer. We tested an exploratory [mixed-radix encoder](../../bench/transfer_names/codec.py) using the [standard positional representation](https://web.ece.ucsb.edu/~parhami/pubs_folder/parh00-text-arith-im-v2-w02.pdf#page=52). Both tools must already share the ordered site IDs and keyword menus. Each menu supplies the radix for one index. For two menus of sizes 3 and 2, indexes 2 and 1 become the decimal string `5` because 2 × 2 + 1 = 5. Repeated division reverses the packing.

| Answer payload across five batches | o200k_base | cl100k_base |
|---|---:|---:|
| Compact JSON label arrays | 128 | 126 |
| Compact JSON index arrays | 97 | 97 |
| Index digits with widths inferred from menus | 17 | 17 |
| Mixed radix, one decimal string per batch | 10 | 10 |

[All 46 original labels round-tripped](codec.json), as did all 256 possible binary vectors for the eight synthetic sites. Compared with the compact digit baseline this saves **seven tokens**. These are payload counts only. No model generated or decoded the numbers. The comparison excludes menus, framing, version binding and integrity checks. An in-range substitution or mismatched menu can silently decode to the wrong label. Before adoption, measure the complete envelope and reject stale menu versions. This method cannot recover a missing fact.

## Reproduce

Use Python 3.12, run `make setup` at the repo root and download the [pinned wheels](../../bench/transfer_names/pins.json) without installing them. The scanner reads source from each archive. Replay verifies the sample digest and request hashes. The tokenizer control needs cached encodings or network access on first use.

```sh
mkdir -p runs/dispatch runs/name-transfer
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch --platform any --python-version 3.12 rich==14.0.0 black==25.1.0 django==5.2.2 markdown-it-py==3.0.0 networkx==3.5
.venv/bin/python -m bench.transfer_names.prepare
.venv/bin/python -m bench.transfer_names.report > runs/name-transfer/replay.json
cmp runs/name-transfer/replay.json results/name-transfer/summary.json
.venv/bin/python -m bench.transfer_names.codec > runs/name-transfer/codec.json
cmp runs/name-transfer/codec.json results/name-transfer/codec.json
.venv/bin/python -m unittest discover -s tests -p test_name_transfer.py
.venv/bin/python -m bench.transfer_names.publish
```

For an optional quota-consuming rerun, use a signed-in Codex CLI with both models. We used 0.180.0 and isolated threads. A new filename starts a fresh run.

```sh
.venv/bin/python -m bench.transfer_names.study runs/name-transfer/new.jsonl
.venv/bin/python -m bench.transfer_names.report runs/name-transfer/new.jsonl
```

![Study 16 token savings and review costs](card.png)
