# Can a list of commit numbers beat filtering?

**Yes for tokens on both models. Only Luna showed a clear speed gain.** On ten matched Git history questions the adaptive format used 30.7% fewer total tokens on GPT-6 Luna and 27.5% fewer on GPT-6.1 Terra than sending only the requested paths. Luna finished 21.3% sooner. Terra took 2.7% longer, within the observed timing uncertainty.

[Interactive report](index.html) · [Trial records](trials.jsonl) · [Paired results](summary.json) · [Local control](local.jsonl) · [Code](../../bench/adaptive)

![Side-by-side token counts for Luna and Terra with filtered paths, bits and adaptive steps](preview.png)

Download the HTML file and open it locally. Switch between token counts, time and accuracy, compare the two review bases, and inspect each exact tool reply alongside the model answers.

## Findings

We used 80 commits from a second project and compared against the strongest readable baseline in our [earlier pilot](../evidence/README.md). The savings below are relative to **already filtered paths**. The earlier experiment compared against full histories on different questions. The percentages cannot be combined.

| Model | Format | Input | Output | Total tokens | Exact tasks | Seconds |
|---|---|---:|---:|---:|---:|---:|
| GPT-6 Luna | Filtered paths | 8,889 | 1,238 | 10,127 | 10/10 | 49.98 |
| GPT-6 Luna | Eight-bit strings | 6,810 | 1,153 | 7,963 | 10/10 | 48.70 |
| GPT-6 Luna | Adaptive steps | 6,260 | 761 | **7,021** | 10/10 | **39.33** |
| GPT-6.1 Terra | Filtered paths | 8,889 | 589 | 9,478 | 10/10 | **37.50** |
| GPT-6.1 Terra | Eight-bit strings | 6,810 | 797 | 7,607 | 10/10 | 41.63 |
| GPT-6.1 Terra | Adaptive steps | 6,260 | 607 | **6,867** | 10/10 | 38.52 |

All 60 trials returned correct ordered answers with one tool call, two model requests and no retries. The same 60 distinct path questions were scored six ways. There were no reported cache reads. The tool replies alone used 3,129 tokens for filtered paths, 1,050 for bits and 500 for adaptive steps on o200k_base. The table includes the rest of each model conversation.

Both models saved 2,629 input tokens with adaptive steps compared with filtering. Luna also generated 477 fewer output tokens, while Terra generated 18 more. Output counts help explain the difference between total token savings and input savings. The trial cannot isolate the cause of latency.

| Adaptive compared with | Tokens saved | Time saved | 95% interval on time saved | Faster windows | p95 seconds before → after |
|---|---:|---:|---:|---:|---:|
| Luna filtered | 30.7% | 21.3% | 12.6 to 29.2% | 9/10 | 6.60 → 4.83 |
| Luna bits | 11.8% | 19.2% | 10.7 to 27.4% | 9/10 | 6.20 → 4.83 |
| Terra filtered | 27.5% | −2.7% | −8.2 to 2.5% | 4/10 | 4.60 → 4.39 |
| Terra bits | 9.7% | 7.5% | −3.8 to 17.9% | 6/10 | 5.10 → 4.39 |

Only Luna against filtering passed the prespecified thresholds. There is no cross-model speed result. For this exact operation, the direct reader below matched all 60 reference triples in **814 ms total** without a model. Its separate timer includes Git subprocesses for already resolved commit IDs on a warm checkout. The live model timer starts with preloaded evidence. These are different measurement boundaries.

**Why the conditional check matters.** If the tool had always used the first touch as the first difference, it would have supplied a wrong value for 8 of the 60 paths. This is a deterministic counterfactual, not eight observed model errors. The adaptive rule retained the separate field in all five earlier-base windows and omitted it in the other five. Its size fallback was never needed. The rule was identical on both models.

## When does the shortcut work?

Consider one path in [window 9](https://github.com/JuliusBrussee/caveman/tree/84cc3c14fa1e10182adaced856e003406ccd250d). `skills/compress/scripts` was already different from the earlier comparison base when the eight commits began. None of those commits touched it. Its correct answer is `[1,0,0]`. A tool that sent only touch steps would make it look identical to a path that was absent throughout.

For a window starting at the comparison base, the first touch and the first difference necessarily coincide. Up to that step the file entry is identical to the base. The first transition changes that entry, even if a later commit restores it. For earlier bases, the tool checks the actual first difference against the first touch for each requested path. One mismatch is enough to retain a separate column for the entire batch. It sends the **step numbers** for all touches, so the reader can count them and find the last one without counting bits.

The adaptive packet preserves the information needed for this particular question. It discards other facts, such as which later steps still differ from the base. Use the complete history for those questions. Never treat an arbitrary user request as permission to discard evidence. The benchmark supplies both the operation and the six paths.

## Try the local reader

For exactly this operation the host can compute all six triples directly. The experimental reader accepts six distinct, literal, repository-relative file paths. It reads only committed tree metadata. It ignores working-tree changes, follows first parents, treats renames as deletion and addition, and compares exact file entries including mode changes. A directory is not a file. Git needs the requested commits and trees locally.

From the Glyphwire checkout on this branch, run the following to query the last eight commits on your current branch. The result includes commit IDs, the requested paths and a triple per path in request order. Each triple gives the first step differing from the base, number of touches, and last touch. Steps start at 1 and zero indicates no match.

```sh
python3 -m bench.adaptive.read -- README.md CHANGELOG.md Makefile \
  pyproject.toml bench/stats.py tests/test_adaptive.py
```

Set `--repo` for another checkout. Specify `--tip` and `--base` with full commit IDs before `--` to pin the window end and comparison base. The base defaults to the parent of the first step. Use `--format adaptive` to see what the model receives. That reply is positional and must stay bound to the original ordered request. There is no global hook or change to your agent configuration.

## Protocol frozen before inference

Test the same [historical question](../evidence/README.md) on all ten disjoint eight-commit windows from the [pinned Caveman history](https://github.com/JuliusBrussee/caveman/tree/84cc3c14fa1e10182adaced856e003406ccd250d). Its path metadata was used for an earlier transport experiment. These are new model questions. This exercise does not run Caveman or compare products.

For each window select five real paths, favoring repeated touches, plus one absent near match. Shuffle them. Alternate two base conditions. Even windows start immediately after the shared base. Odd windows use a base four commits further back, favoring a path already different when the window starts. Count touches only within the selected eight commits. Keep the same question and JSON answer schema for every format and both models.

* **Filtered** sends the requested paths in two lists per step.
* **Bits** sends two eight-character membership strings per path.
* **Adaptive** sends ordered step numbers for each path's individual touches. Use the first touch as the first difference only after checking equality for all six paths against the common-base comparisons. Otherwise include the separate first-difference column. Use filtered lists if the proposed packet is no smaller in UTF-8. Hold if the evidence is incomplete. Do not infer relevance from arbitrary prompts.

Run GPT-6 Luna and GPT-6.1 Terra through isolated low-effort Codex threads. Each model sees each format once per window. Alternate the leading model and reverse format order across models. Balance relative order across ten windows. No answer retries. Time model turns including the tool's format selection and serialization, excluding Git loading, integrity audit and thread creation. Preserve token usage including cache reads. A reference host can answer the fixed query directly, with zero model calls. Evaluate that control separately.

Compare adaptive with filtered and with bits on matched tasks and on joint successes. Report per-path accuracy, lost answers, request counts and 95% paired bootstrap intervals over windows. Apply the earlier speed criteria to each model. Require no lost tasks or path answers and no extra requests, at least 20% lower total tokens, lower time saving bound above 10% and no more than 5% p95 regression on both populations. No speed or reliability claim beyond this pilot.

## Audit and replay

The live study uses the [same harness and grading](../evidence/README.md) as the first Luna and Terra experiment. It includes a tool request and final answer in each isolated thread. The model receives the operation and paths explicitly. All three tool representations include their own reading instructions. A whole task is correct only if every number is right, the final JSON has the right shape and order, and there was one tool call. A separate reader loads exact Git entries by literal path and compares its answers and tool responses with those generated from full Git diffs. The offline tests also check all 256 touch masks against nine possible first-difference values, including synthetic combinations that need not occur in Git.

The paired evaluator compares the same ten windows, with each format first relative to each alternative five times per model. The intervals use 4,000 bootstrap samples over windows. Overlapping comparison bases and shared project history limit generalization. The time estimates include model service latency. A 95th percentile here is the maximum of ten observations. There is no correction for multiple comparisons. This experiment tests a query-specific rule on both models. It does not train a router or measure autonomous edits, billing or the effect of a long conversation.

Use Python 3.11 or newer and a Git version supporting `--no-lazy-fetch`. The archived replay uses no model calls. After setup, it needs the pinned Git objects and cached o200k_base tokenizer data.

```sh
make setup
mkdir -p runs
export PATH="$PWD/.venv/bin:$PATH"
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
git clone --no-checkout https://github.com/JuliusBrussee/caveman.git runs/caveman
python -m unittest discover -s tests -p test_adaptive.py
python -m bench.adaptive.report runs/caveman --html runs/replay.html > runs/replay.json
cmp results/adaptive/summary.json runs/replay.json
cmp results/adaptive/index.html runs/replay.html
```

A fresh trial uses the signed-in Codex account and consumes model usage. It requires both model IDs and the isolated dynamic tools interface used by Codex CLI 0.180.0. Use a new output directory to preserve existing observations.

```sh
mkdir runs/new-adaptive
python -m bench.adaptive.report runs/caveman --directory runs/new-adaptive --measure-local
python -m bench.adaptive.study runs/caveman --live runs/new-adaptive/trials.jsonl
python -m bench.adaptive.report runs/caveman --directory runs/new-adaptive \
  --html runs/new-adaptive/index.html > runs/new-adaptive/summary.json
```
