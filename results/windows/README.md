# Eight Git snapshots in one payload

**Store a repeated path once and record which snapshots contain it.** Across two projects, this cut the token count of inventory payloads by 85–87% compared with a single plain JSON batch. It also preserved every path list. Only the larger Glyphwire inventory showed a clear local speed gain in the repeat study. The smaller project and the less repetitive reads remain inconclusive for speed.

![Payload savings and 95% timing intervals for two Git histories](comparison.svg)

[Initial measurements](observations.jsonl) · [Initial results](summary.json) · [Repeat measurements](transfer.jsonl) · [Repeat results](replication.json) · [Code](../../bench/windows)

## What the reader gets

Suppose `src/a.py` is present at all eight steps. Its membership number is 255. A second file present only at the first and third steps has number 5, from 1 + 4. The first bit represents the earliest step. Files with the same membership share one number. In this sample, 12 is a temporary key that identifies the project, read and window in a single trusted registry.

```json
[12,"b",[[255,["src/a.py"]],[5,["src/b.py"]]]]
```

The host rebuilds ordinary sorted lists, including empty ones. Every response can stand alone within its assigned scope. There is no earlier answer to remember, no model decoding step and no cross-session reuse. The model never has to calculate the bits. A wrong key, first-step repeat, invalid membership or duplicate path raises an error. Structural checks alone cannot detect a plausible but stale history. The experiment separately checks the complete answer against trusted Git data. A key is neither a credential nor proof of freshness.

## What replicated

The fixed rule uses the bitmap for inventories and cumulative reviews. It uses plain JSON for individual commit activity. Each row compares it with one plain batch. Payload totals count each window once. Times cover 12 orders per window, 180 paired reads per Glyphwire row and 120 per Caveman row. An interval spanning zero leaves the direction uncertain. Positive time savings mean faster delivery.

| Project and task | o200k payload before → after | Fewer tokens o200k / cl100k | Time saved and 95% interval | Median ms before → after | p95 ms before → after |
|---|---:|---:|---:|---:|---:|
| Glyphwire inventory | 318,679 → 42,388 | 86.7% / 86.7% | +58.9% [45.7, 67.5] | 6.42 → 2.93 | 65.93 → 22.87 |
| Caveman inventory | 46,107 → 6,772 | 85.3% / 85.3% | +28.8% [−8.6, 49.7] | 2.07 → 1.73 | 33.60 → 20.16 |
| Glyphwire review | 31,125 → 6,933 | 77.7% / 77.6% | +6.6% [−28.4, 31.3] | 1.93 → 1.67 | 23.00 → 15.82 |
| Caveman review | 6,911 → 2,223 | 67.8% / 67.9% | −11.1% [−72.2, 29.1] | 1.31 → 1.34 | 17.74 → 23.93 |
| Glyphwire activity | 7,789 → 7,789 | 0% / 0% | +7.6% [−24.7, 33.3] | 1.46 → 1.42 | 23.27 → 20.09 |
| Caveman activity | 2,506 → 2,506 | 0% / 0% | +6.3% [−57.1, 40.1] | 1.43 → 1.46 | 18.49 → 18.79 |

The activity controls send identical requests and responses under both labels. Their apparent timing differences illustrate machine noise. The byte selector did find modest activity savings of 7.6% and 7.5% on o200k, below the 20% threshold. The small sample of 15 and 10 windows limits inference. Windows share project history and are not independent projects. Intervals are descriptive, with 4,000 paired bootstrap draws over windows and no multiple-comparison correction.

**Accuracy and scope.** The first study used 990 scored RPCs. The repeat used 2,700. All 24,480 list comparisons matched, covering 600 distinct project, step and task combinations after removing repetitions. Empty answers count. Replays and reused windows do not add independent accuracy evidence. These are tracked path sets only. They say nothing about file contents or whether the model would make a correct edit.

## Why skip live token counting?

In the first study, exact o200k selection and byte selection picked the same representation for every inventory and cumulative review. Counting tokens during delivery made those tasks take 152.4% and 38.6% longer than plain batching. The byte selector saved 18.4% and 17.2% of elapsed time, with both intervals crossing zero. On individual changes exact selection saved only three more o200k tokens in total than choosing by bytes.

Initial response totals below exclude requests. The adjacent method replaces an unchanged list with `null`. A one-file change often forces it to repeat the rest. The last column answers a narrower question.

| Glyphwire task | Plain batch | Adjacent repeats | Bitmap | Last step only |
|---|---:|---:|---:|---:|
| Inventory | 318,454 | 289,775 | 42,163 | 41,725 |
| Review | 30,900 | 28,965 | 6,708 | 6,247 |
| Activity | 7,564 | 7,594 | 6,992 | 844 |

**If the reader needs only the last step, request it directly.** The host can emit the same `[key,7,paths]` after reconstruction, so downstream token savings against a direct last-only reply are exactly zero. Passing all eight expanded lists into a prompt would also erase the transport savings. A useful next test is an agent answering a specific historical question with only the required evidence returned in plain language.

## Measurement boundary

Codex CLI 0.180.0 used an isolated local app-server and temporary MCP server. No model turn ran. The request count uses compact JSON with the tool name and arguments. The result count uses tool text. The estimates exclude system prompts, tool schemas, JSON-RPC framing, and model tokens. The timer includes encoding, local RPC, response parsing and decoding. Startup, Git extraction, grading and replay are outside it. Slow calls remain in the data. The matched agent evaluator requires a positive model turn count, so these zero-turn measurements use the same paired window statistics directly. No billed-token, overall coding speed or agent-quality claim follows.

## Reproduce

Use a full checkout of this branch. Run from the root with the locked Python environment. The second study reads only Git metadata in the Caveman checkout. The archived hashes cover the complete fixture, ordered observations and each set of replies.

```sh
make setup
export PATH="$PWD/.venv/bin:$PATH"
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m unittest discover -s tests -p test_windows.py
python -m bench.windows.report
git clone --filter=blob:none --no-checkout https://github.com/JuliusBrussee/caveman.git runs/caveman
python -m bench.windows.report --transfer runs/caveman
python -m bench.windows.chart
```

For new local timing, install Codex CLI and use a fresh output directory. Run the report first to populate the tokenizer cache. The runner refuses to overwrite prior observations.

```sh
python -m bench.windows.study runs/new
python -m bench.windows.report runs/new
python -m bench.windows.transfer runs/caveman runs/new
python -m bench.windows.report runs/new --transfer runs/caveman
```

## Protocol fixed before timing

Take the last 120 first-parent commits ending at `17248fdb33bc81a1ee20063d6f486ce6dc1a2e2b` in chronological order. Divide them into 15 disjoint windows of eight. Test three read patterns on each window using tracked paths across the whole repository.

* **Inventory** returns the complete file list at each revision.
* **Review** returns the paths differing from the parent of the first revision at each step.
* **Activity** returns the paths differing from each revision's own first parent. This is the low-repetition control.

Use Git with rename detection disabled. Keep empty sets, additions, deletions, repeats and reversions. Compare eight separate local Codex MCP calls, one plain JSON batch, and one self-contained batch that selects among full lists, adjacent repeats and a path dictionary with step membership. Use the shorter representation measured by o200k_base including format markers. Also score cl100k_base and report simple repeat and dictionary controls. No prior batch or model memory is available. Reject a missing or mismatched scope or an invalid reference. Verify the decoded lists against all eight original answers. Altered but well-formed answers require trusted source comparison.

Run two sweeps, reversing task and arm order. Count request JSON and result text separately from the actual client time, including encoding and host decoding. Use identical preloaded data for all three. Exclude Git collection, discovery, warmup and offline grading. Bootstrap paired summed time by window. Do not infer model accuracy or speed from these calls. The compact batch needs zero mismatches, at least 20% token savings on both tokenizers and a 95% lower time saving bound above 10% against plain batching within a workload to qualify for further speed testing. Report regressions. No stable changes.

Also measure the cost of handing **just the last complete list** to a downstream reader after host decoding. Compare against a direct last-only request. No claim that an LLM can interpret compressed history.

Add a fourth arm before collecting measurements. It picks the shortest UTF-8 payload from the same three encodings, avoiding live tokenization. Measure any token penalty against the exact selector. Reconstruct the complete history on the host, including for this arm. Randomize all four arms together.

## Follow-up protocol

The first timing intervals cross zero for the byte selector. It picked the bitmap in every inventory and review window. Freeze a cheaper rule before testing another repository. For inventory and cumulative review, build the bitmap directly. Leave activity as plain JSON. Compare this rule to plain batching and byte selection on Glyphwire and the last 80 first-parent commits at [Caveman](https://github.com/JuliusBrussee/caveman/tree/84cc3c14fa1e10182adaced856e003406ccd250d). Use only Git path metadata. This measures transfer across histories and does not evaluate the Caveman product. Use six shuffled orders and their reversals per project, with each possible arm order represented equally for each window. Apply the original thresholds for each workload separately. Retain slow observations. Treat Glyphwire as development. A transferable speed result needs to pass on both repositories. Also report tail latency.
