# 09 · When the report already has the answer

[Download the offline D3 explorer](https://raw.githubusercontent.com/dmoliveira/glyphwire/research/operation-coverage/results/operation-coverage/index.html) · [Nine studies](glyphwire-studies.pdf) · [Protocol](PROTOCOL.md) · [Observations](trials.jsonl) · [Share text](linkedin.txt)

**A host with a current report and an exact target can answer these eight questions locally.** For example, the type report contains seven `arg-type` errors. A counter can return 7 directly. A model can still help decide which error to fix first.

| Reader | Exact | Model requests | Model tokens | Time across eight answers |
|---|---:|---:|---:|---:|
| GPT-6 Luna | 8/8 | 16 | 6,101 | 29.405 s |
| GPT-6.1 Terra | 8/8 | 16 | 5,989 | 26.898 s |
| Typed local query | 8/8 | 0 | 0 | 39.3 µs warm |

The two model runs together used **12,090 tokens**. Each question took two model requests around one tool call. No trial needed an extra request. The local path bypasses inference entirely. Token totals sum request inputs and generated output. Each agent time sums eight individual session measurements. The local figure is the median of 11 averages over 1,000 batches each, including JSON encoding. [Results](summary.json) · [Warm timings](timing.json)

**Where the tokens went** · 11,554 input tokens (95.6%) and 536 output tokens (4.4%). Even eliminating all generation while holding inputs constant would save only 4.4%. A shorter final answer could save less. This is why we tested skipping the entire read step.

**Building the evidence cost 36.49 seconds** (median of five fresh processes, range 26.97–61.74 s). This includes checking local archives, running mypy and Ruff, producing the manifest and loading the verified rows in a separate process. Each rebuild matched the stored manifest byte for byte. Downloads and environment setup are excluded. Both paths use these reports. Rebuilding all four reports for a single lookup can cost more than the lookup saves. Prefer a current report the harness already produced. [Preparation timings](preparation.json)

## How much evidence was usable?

We inspected 55 files from four [pinned Python wheels](../../bench/dispatch/pins.json). These counts describe different units and should stay separate.

| Operation | Evidence | Boundary |
|---|---|---|
| Format preview | Ruff changed 43 files. Eight passed the preview policy, 35 required review and 12 were unchanged. | Require idempotence, compilation, equal syntax trees with type comments and unchanged comment lines and text. No edits applied to originals. |
| Sibling imports | 155 of 189 imported names had a unique direct definition matching the original module. The tool declined 34. | We indexed direct functions and classes without using the original module for selection. Existing imports are a spelling check. Runtime behavior, re-exports and actual repairs remain untested. |
| Type errors | 38 records in 12 files | Isolated mypy checks skip imported code and ignore missing imports. Partial packages can produce artificial errors. |
| Dependencies | 149 declarations across four wheels | Count every Requires-Dist entry, including extras, conditions and duplicates. Installed environments can differ. |

[Full manifest](corpus.json) · [Counts](overview.json) · [Tool settings](../../bench/operation_coverage/corpus.py)

## What the trial establishes

We chose two supported questions per operation after inspecting the reports, then froze the [questions and schedule](../../bench/operation_coverage/study.py) before the live calls. Each model received each question once in a fresh Codex thread with low reasoning effort, shuffled question order and alternating model order. Both paths saw the same evidence rows. A separate checker verifies the target JSON against file flags, error counts, original module names or raw wheel headers. The formatting and diagnostic checks rely on the source reports being correct.

The local path already knows the operation and arguments. No English routing, code edits, hidden reasoning compression or repository-wide speedup was tested. Eight selected questions give little evidence about rare errors. A useful follow-up would measure how often a real harness has both the right arguments and fresh evidence, including cases that must fall back to a model.

## Reproduce from the repository root

Use Python 3.12 and uv. Download the four archives without installing them. The replay checks archive hashes, packet hashes, schedule and answers without a model account.

```sh
make setup
mkdir -p runs/dispatch runs/operation-coverage
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch pytest==8.3.5 typer==0.16.0 pydantic==2.11.7 huggingface-hub==0.32.4
uv venv runs/operation-coverage/env --python 3.12
uv pip install --python runs/operation-coverage/env/bin/python mypy==1.18.2 mypy-extensions==1.2.0 pathspec==1.1.1 typing-extensions==4.16.0
.venv/bin/python -m bench.operation_coverage.corpus > runs/operation-coverage/replay.json
cmp runs/operation-coverage/replay.json results/operation-coverage/corpus.json
.venv/bin/python -m bench.operation_coverage.report > runs/operation-coverage/verified.json
cmp runs/operation-coverage/verified.json results/operation-coverage/summary.json
.venv/bin/python -m bench.operation_coverage.report --timing
.venv/bin/python -m bench.operation_coverage.prepare
.venv/bin/python -m bench.operation_coverage.publish
```

Optional live rerun with a signed-in Codex CLI and access to both models consumes model quota. The recorded run used CLI 0.180.0.

```sh
.venv/bin/python -m bench.operation_coverage.study runs/operation-coverage/new.jsonl
.venv/bin/python -m bench.operation_coverage.report runs/operation-coverage/new.jsonl
```

![Eight supported questions compared across Luna, Terra and local retrieval](card.png)
