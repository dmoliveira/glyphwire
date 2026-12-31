# Do shorter Git tool replies help Luna and Terra?

**Both models answered all six tasks correctly when the tool returned only the requested file paths.** Filtering reduced total model tokens by 76% for both. A second step encoded each file history as a pair of eight-character strings. That saved another 13–14% relative to filtering, with all six answers still correct on both models. Neither method established a reliable speedup.

[Interactive comparison](index.html) · [All 36 trials](trials.jsonl) · [Paired analysis](summary.json) · [Implementation](../../bench/evidence)

Download the self-contained HTML file and open it locally. Select a window and a tool format to see both model answers, the exact tool response and the Git reference side by side.

![Luna and Terra token comparison on the same six historical questions](preview.png)

## What changed in a real Codex turn?

Each run used a fresh Codex app-server thread. The model requested the tool once and answered after seeing the result. The program allowed only the registered Git read. It did not allow provider fallback or enable other tools. All 36 trials completed with two model requests each, no retries and zero reported cache reads. Every token total includes both requests. Times below are sums across the same six windows.

| Model | Evidence | Exact tasks | Correct path triples | Input | Output | Total | Savings vs full | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| GPT-6 Luna | Full | 4/6 | 34/36 | 21,996 | 961 | 22,957 | — | 45.59 |
| GPT-6 Luna | Filtered | 6/6 | 36/36 | 4,780 | 641 | 5,421 | 76.4% | 38.37 |
| GPT-6 Luna | Bits | 6/6 | 36/36 | 3,942 | 772 | 4,714 | 79.5% | 38.41 |
| GPT-6.1 Terra | Full | 6/6 | 36/36 | 21,996 | 324 | 22,320 | — | 28.86 |
| GPT-6.1 Terra | Filtered | 6/6 | 36/36 | 4,780 | 476 | 5,256 | 76.5% | 29.19 |
| GPT-6.1 Terra | Bits | 6/6 | 36/36 | 3,942 | 598 | 4,540 | 79.7% | 32.65 |

Both models received the same evidence. The measured tool text alone took 18,684, 1,468 and 630 tokens respectively on o200k_base. Tool text excludes instructions outside the tool and model output. The smaller percentages in the table are the observed savings across complete model requests.

## Where the models differed

In window 7 Luna placed the only change to `glyphwire/__init__.py` at step 7 instead of 8. In window 6 it counted one touch of `glyphwire/config.py` instead of two. Each error occurred with full lists. Luna answered both correctly with each smaller format. The verifier read the Git tree entry for each requested path at all nine revisions, checking both the common base and consecutive revisions independently of the original diffs.

For example, `glyphwire/config.py` differs from the base throughout window 6 and changes at steps 1 and 7. The compact tool returns `["11111111","10000010"]` in its requested position. The correct triple is `[1,2,7]`. Path order is essential. The format supports only these scoped membership questions and provides no file contents or explanation of the changes.

## Did it run faster?

Positive values mean less wall time. The intervals resample six paired windows. The maximum time is also the nearest-rank p95 for six observations.

| Model | Comparison | Time saved | 95% interval | p95 seconds before → after |
|---|---|---:|---:|---:|
| Luna | Full to filtered | +15.8% | −17.5 to +39.5% | 10.54 → 9.55 |
| Luna | Full to bits | +15.7% | −5.8 to +30.9% | 10.54 → 6.83 |
| Luna | Filtered to bits | −0.1% | −19.0 to +18.0% | 9.55 → 6.83 |
| Terra | Full to filtered | −1.2% | −23.3 to +18.7% | 5.88 → 6.65 |
| Terra | Full to bits | −13.1% | −28.6 to −0.9% | 5.88 → 6.49 |
| Terra | Filtered to bits | −11.8% | −33.2 to +6.1% | 6.65 → 6.49 |

Terra produced 274 more output tokens with bits than with full lists. This is consistent with a decoding cost, although the pilot cannot isolate its cause. The intervals are descriptive and unadjusted for multiple comparisons. The paired evaluator uses one observation per model, task and format. Order is balanced across tasks. There are no within-task reversed repeats.

**Practical choice.** Filter to trusted exact paths first. For this fixed query, host code can compute the triple directly from the same records with zero model calls. That control requires the application to already know the requested operation and scope. If a model needs the underlying evidence, the filtered lists are easier to inspect. The bit strings merit a larger test when context size is binding.

**Limits.** This pilot covers 36 path and window combinations from one repository. Repeating them across conditions gives 216 graded triples. These observations share six underlying tasks. The model received an explicit path list. It did not have to discover relevant paths, edit a repository or decide which tool to use. Longer real sessions can dilute these percentages. No cost, billing or general coding speed claim follows.

## Protocol before model scoring

Codex CLI 0.180.0, GPT-6 Luna and GPT-6.1 Terra, low effort, ephemeral isolated threads, one read-only dynamic tool. Use six disjoint Glyphwire windows from the [prior Git experiment](../windows/README.md), numbered 0, 4, 6, 7, 11 and 13 from zero. These cover the largest and smallest cumulative review payloads and four intermediate sizes. This is development data, selected after inspecting path counts and before any scored answers.

Each task has six exact paths in shuffled order. Five represent different histories, preferring repeated changes, and one is an absent near match. For each path ask for the first step where it differs from the common base, the number of individual commits that touched it and the last such commit. Steps are one-based. Zero means no match. Use Git with rename detection off. Require the whole six-row JSON answer in order and one successful tool request. Report per-row accuracy separately. Never repair a reply or give extra credit for correct syntax.

Compare full lists, the same lists restricted to the six requested paths, and pairs of eight-character membership strings in request order. Include all decoding instructions in the tool result. The question is identical across conditions. Run each of the six format permutations once per model and alternate which model runs first. No answer retries. Record infrastructure failures separately. Count every reported input and output token including cached input, plus cache reads as a separate column. Time from turn submission through completion including tool preparation, excluding thread setup and initial Git collection. Record extra requests and compare all pairs and joint successes by window. Use the matched evaluator, and 4,000 paired bootstrap draws clustered by window. No inference about edited code or autonomous performance.

A candidate needs no lost tasks or correct rows, no extra model requests, at least 20% total token savings, a lower 95% time saving bound above 10% on all and jointly successful pairs and no more than 5% p95 regression on either model to support a speed claim here. With six windows this is a pilot. Keep stable releases unchanged.

## How to reproduce

The [raw records](trials.jsonl) include final answers, wall time, request-level input and cache counts, and total output tokens. The [paired report](summary.json) contains the expected triples, path lists, losses, time intervals, and matched evaluator output. Use a full checkout of this branch. The replay checks the pinned Git data, every evidence representation and the observation digest. It makes no model calls.

```sh
make setup
mkdir -p runs
export PATH="$PWD/.venv/bin:$PATH"
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m unittest discover -s tests -p test_evidence.py
python -m bench.evidence.report --html runs/evidence.html > runs/evidence.json
cmp results/evidence/summary.json runs/evidence.json
cmp results/evidence/index.html runs/evidence.html
```

The optional live command consumes account usage and requires a signed-in Codex CLI that exposes both model IDs and supports isolated dynamic tools. It refuses an existing output file or a different startup model. The two synthetic client checks are optional and excluded from the score.

```sh
python -m bench.evidence.client
python -m bench.evidence.study runs/new-trials.jsonl
python -m bench.evidence.report runs/new-trials.jsonl --html runs/new.html > runs/new.json
```
