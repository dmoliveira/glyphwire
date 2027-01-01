# 11 · When is a shorter name worth it?

[Offline D3 explorer](https://raw.githubusercontent.com/dmoliveira/glyphwire/research/adaptive-vocabulary/results/vocabulary/index.html) · [Eleven studies](glyphwire-studies.pdf) · [Protocol](PROTOCOL.md) · [Live observations](trials.jsonl) · [Replay and source locations](summary.json) · [Offline batches](sweep.json)

**Grouping repeated names saved 25.9% of total model tokens across the live sample.** Adaptive letter aliases saved 17.0%. Each format produced the correct three row IDs in all 16 trials with one request per trial. We found no reliable speedup.

| Format | Exact | Input | Output | Total | Wall time |
|---|---:|---:|---:|---:|---:|
| Full names | 16/16 | 4,596 | 200 | 4,796 | 72.44 s |
| Adaptive aliases | 16/16 | 3,744 | 235 | 3,979 | 81.68 s |
| Grouped rows | 16/16 | 3,348 | 204 | **3,552** | 71.54 s |

## When it pays

| Subset | Full names | Adaptive aliases | Grouped rows |
|---|---:|---:|---:|
| One use per name | **1,306** | **1,306** | 1,388 |
| Repeated names | 3,490 | 2,673 | **2,164** |
| GPT-6 Luna, both subsets | 2,410 | 2,019 | **1,786** |
| GPT-6.1 Terra, both subsets | 2,386 | 1,960 | **1,766** |

Grouping saved 38.0% when names repeated and cost 6.3% more when each appeared once. The alias selector correctly declined every single-use report. Both tokenizers agreed that those legends cost too much. On repeated reports, an alias still appears in every row. Grouping removes that field entirely while retaining the original spelling and stable row IDs.

Grouped rows were faster in 10 of 16 pairs and saved 1.2% elapsed overall. Adaptive aliases were slower by 12.8% overall. Prompt encoding alone took 300 ms across 16 adaptive trials vs 7 ms for grouping. Most of the time difference remains unexplained. Exploratory 95% task bootstrap intervals for elapsed savings span zero for both formats (grouped −20.6% to +21.5%, adaptive −32.9% to +5.5%). Only eight distinct audit questions were tested. No path needed an extra request.

The next candidate is a host that compares plain and grouped reports before sending either, with a round-trip check on the selected representation. It still needs a live trial on unselected workloads.

## A broader test of repetition

The live audits deliberately selected frequent names. How much survives when we stop selecting for repetition? We took **3,977 eligible call sites** in file order from 47 of the 55 modules, split at file boundaries and every 32 calls. Each of 151 questions used up to three distinct targets. This separate offline experiment measures prompt size only.

| Complete prompt tokens | Full names | Always group | Choose per batch | Reduction vs full |
|---|---:|---:|---:|---:|
| o200k_base | 41,242 | 41,924 | 40,033 | 2.93% |
| cl100k_base | 40,954 | 41,547 | 39,722 | 3.01% |

The selector kept 105 batches unchanged, grouped 46 and used no aliases. Grouping every batch increased token use. The selector requires a reduction under both encodings and reconstructs every row in original ID order before accepting the result. This verifies lossless transport. Whether a model uses each representation equally well requires its own test.

## What was measured

- We parsed the [pinned Python archives](../../bench/dispatch/pins.json) without importing their code. The [source slices](../../bench/dispatch/study.py) cover Typer, Pydantic internals, pytest configuration and Hugging Face Hub serialization. Only calls with simple or dotted identifiers and no starred positional arguments qualify. Identical spellings can refer to different runtime functions.
- For each package we picked four high-repetition names, then took one occurrence or up to 12 per name. A seeded shuffle assigns row IDs and three targets. The model returns the ID of the call with most positional arguments for each target, breaking ties by smallest ID. The replay checks every path, line, column, spelling and count against the AST.
- **Full names** repeat each name on every row. **Adaptive aliases** price all subsets of the four names with deterministic letter assignment, including instructions and the reverse dictionary. **Grouped rows** keep each spelling as a key over ID/count pairs. Each layout retains the same explicit target list.
- The [selector](../../bench/vocabulary/codec.py) maximizes the smaller saving across two tokenizers. It keeps full names on ties and skips alias search over six distinct names. The [wider scan](../../bench/vocabulary/sweep.py) also considers grouping regardless of vocabulary size. The explorer prices an unconditional alias dictionary as an offline control.
- Each model ran each task once per layout in a fresh isolated Codex CLI 0.180.0 thread with low reasoning effort. Layout order rotates within task and model. Time starts before prompt encoding and includes thread creation and response, excluding shared extraction, tokenizer loading and server startup. The arms have identical prompts on single-use cases when aliases are declined. Those independent repeats show run-to-run variation.
- This is a read-only task with mechanically checkable answers. A host with this exact typed question could compute the answer directly. These measurements concern representation inside a model request. They cannot establish general coding speed, error rates on new tasks or changes to private model reasoning.

## Reproduce

Run from the research checkout with Python 3.12 and uv. The first run may download the two tokenizer tables. Replay needs the pinned wheels and no model account.

```sh
make setup
mkdir -p runs/dispatch runs/vocabulary
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch pytest==8.3.5 typer==0.16.0 pydantic==2.11.7 huggingface-hub==0.32.4
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
.venv/bin/python -m bench.vocabulary.report > runs/vocabulary/verified.json
cmp runs/vocabulary/verified.json results/vocabulary/summary.json
.venv/bin/python -m bench.vocabulary.sweep > runs/vocabulary/wide.json
cmp runs/vocabulary/wide.json results/vocabulary/sweep.json
.venv/bin/python -m unittest discover -s tests -p test_adaptive_identifiers.py
.venv/bin/python -m bench.vocabulary.publish
```

For a new live run, use a signed-in Codex CLI with both models available. This consumes model quota. An existing file resumes its schedule.

```sh
.venv/bin/python -m bench.vocabulary.study runs/vocabulary/new.jsonl
.venv/bin/python -m bench.vocabulary.report runs/vocabulary/new.jsonl
```

![Study 11 live audit and wider scan](card.png)
