# 12 · Which repairs should reach the model?

[Interactive report · download and open locally](https://raw.githubusercontent.com/dmoliveira/glyphwire/research/repair-routing/results/routing/index.html) · [Twelve studies](glyphwire-studies.pdf) · [Protocol](PROTOCOL.md) · [Raw trials](trials.jsonl) · [Scored results](summary.json) · [LinkedIn draft](linkedin.txt)

**The combined approach used 31.2% fewer tokens and restored all 12 package runs exactly. Most of the savings came from answering single-choice questions locally.** The speed requirement failed on Terra. This study stays on the research branch.

| Path | First try | Final | Calls restored | Model requests | Total tokens | Elapsed |
|---|---:|---:|---:|---:|---:|---:|
| Full report | 11/12 | 11/12 | 94/96 | 12 | 4,061 | 78.03 s |
| Local only | 11/12 | 12/12 | 96/96 | 13 | 2,945 | 73.83 s |
| Local + routing | 12/12 | 12/12 | 96/96 | 12 | 2,793 | 67.79 s |

The two models saw the same 48 calls. Each path had 12 trials and 96 call restorations to score. The full report went into the first prompt on every baseline trial. There was no separate inspection request to eliminate.

## What the model needed to decide

We sampled eight calls per package from pinned source archives. The harness masked the first one or two keyword labels and supplied their unordered set. Values stayed in their original order. Of 48 distinct calls, **26 had only one allowed label**. Those calls needed no model judgment. The remaining 22 had two labels to assign. Each path compiled the edited source and compared every affected file byte for byte with the original.

The model could only return a permutation of the allowed labels. The harness kept edits in memory. Upstream code and upstream test suites never ran. Knowing the exact set of missing labels is a strong assumption that may hold for a constrained migration or a trusted diagnostic. This experiment cannot estimate how often that condition occurs in ordinary development.

| Model | Full → combined tokens | Full → combined time | Result |
|---|---:|---:|---|
| GPT-6 Luna | 2,093 → 1,427 | 45.17 → 30.39 s | 31.8% fewer tokens, 32.7% faster |
| GPT-6.1 Terra | 1,968 → 1,366 | 32.86 → 37.40 s | 30.6% fewer tokens, 13.8% slower |

Combined elapsed time fell 13.1% in aggregate, with only six of 12 matched runs faster. An exploratory 95% package bootstrap interval for elapsed savings spans −21.1% to +37.7%. We observed one run per cell in a shared environment. These numbers do not establish a reliable speedup.

## Did the vocabulary help?

The router priced complete prompts under o200k_base and cl100k_base, including any file legend. It maximized the smaller of the two savings. Plain rows won ties against both alternatives. The grouped and alias formats can preserve every field, including the original ID used to order the answers.

| Package | Local calls out of 8 | Remaining layout | Estimated prompt tokens, plain → chosen (o200k) |
|---|---:|---|---:|
| AnyIO | 7 | Plain | 83 → 83 |
| attrs | 5 | Plain | 120 → 120 |
| Click | 3 | Grouped by file | 167 → 166 |
| FastAPI | 1 | File aliases | 249 → 248 |
| Flask | 5 | Plain | 133 → 133 |
| HTTPcore | 5 | Plain | 141 → 141 |

**Four input tokens** separated the two local paths on first attempts. On the four trials whose prompts actually changed, routing saved four input tokens and used 21 additional output tokens. First attempts across all packages used 2,732 tokens with local resolution alone and 2,793 with routing. The apparent 152-token advantage for routing after retries depended on a 213-token retry on the local-only path. That retry occurred on Flask, where the two prompts were identical. [First attempts and round trips](first.json)

## Two errors with different remedies

1. **Wrong meaning.** Terra's full report on attrs returned an allowed permutation in the wrong order on calls 1 and 8. The code compiled. Only the hidden source check caught the problem. Ground truth was never sent back to the model.
2. **Wrong formatting.** Luna's local-only Flask response added a leading space to `_async_wrapper`. The harness rejected it, made one extra request at equal final accuracy and recovered. The [offline replay](recovery.json) trimmed ASCII spaces and tabs at label boundaries, then enforced the original allowlist and cardinality checks. This single example recovered exactly. The official results retain the retry.

## Can spelling help catch swaps?

In a separate post-hoc check we compared the first two keyword values with the allowed names. A bare variable or final attribute had to support one order with no evidence for the reverse. This heuristic never influenced the live prompts.

| Source | Candidate pairs | Suggestions | Disagreements with source |
|---|---:|---:|---:|
| Live sites with two labels | 22 | 16 | 0 |
| Other sites in the six packages | 494 | 305 | 0 |
| Five separately pinned packages | 303 | 184 | 0 |

[Original scan](alignment.json) · [Additional packages](holdout.json) · [Negative control](../../tests/test_repair_routing.py)

The five extra packages were HTTPX, Jinja2, packaging, Starlette and Werkzeug. Calls may share coding conventions and repeated expressions. Zero observed disagreements do not prove safety. In the deliberate counterexample `flip(left=right, right=left)`, matching spellings reverses the intended behavior. Use spelling as a review signal only.

## Reproduce

Use Python 3.12 and uv from the branch root. Replay verifies source archive hashes, regenerated prompts, replies, edit results and the matched comparison. All observations include masking, compilation, encoding, thread setup, retries and final scoring. They exclude shared archive selection, tokenizer loading and server startup.

```sh
make setup
mkdir -p runs/dispatch runs/routing
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch anyio==4.9.0 attrs==25.3.0 click==8.2.1 fastapi==0.115.12 flask==3.1.1 httpcore==1.0.9 httpx==0.28.1 jinja2==3.1.6 packaging==25.0 starlette==0.46.2 werkzeug==3.1.3
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
.venv/bin/python -m unittest discover -s tests -p test_repair_routing.py
for module in report recovery alignment check; do
  .venv/bin/python -m bench.routing.$module > runs/routing/$module.json
done
cmp runs/routing/report.json results/routing/summary.json
cmp runs/routing/check.json results/routing/first.json
cmp runs/routing/recovery.json results/routing/recovery.json
cmp runs/routing/alignment.json results/routing/alignment.json
.venv/bin/python -m bench.routing.alignment --holdout > runs/routing/holdout.json
cmp runs/routing/holdout.json results/routing/holdout.json
.venv/bin/python -m bench.routing.publish
```

A fresh live run consumes quota and requires a signed-in Codex CLI with both models. The recorded run used CLI 0.180.0 with isolated threads and low reasoning effort. The [protocol](PROTOCOL.md) records a scheduling correction after ten completed observations. All ten matched the corrected schedule and were retained. Completed trials cover each of the six orders once per model.

```sh
.venv/bin/python -m bench.routing.study runs/routing/new.jsonl
.venv/bin/python -m bench.routing.report runs/routing/new.jsonl
```

![Keyword restoration results for Luna and Terra](card.png)
