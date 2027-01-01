# 14 · Share the evidence, keep each decision

[Offline D3 explorer](https://raw.githubusercontent.com/dmoliveira/glyphwire/research/shared-evidence/results/shared-evidence/index.html) · [Fourteen studies](glyphwire-studies.pdf) · [Protocol](PROTOCOL.md) · [Primary trials](trials.jsonl) · [Scored results](summary.json) · [Share text](linkedin.txt)

**Grouping repeated evidence saved 18.6% of model tokens and produced seven fewer correct answers.** Both JSON layouts had three errors, but the errors moved to different calls. We rejected automatic adoption.

## The paired experiment

[Study 13](../discovery/) found two source calls with identical compressed descriptions and different answers. Here we keep an independent answer ID, file, line and column for every call. Both layouts include identical hints for repeated descriptions that lack an exact bare-name match. Both allow an explicit null. We reused the 81 ambiguous sites to test a known failure. This is a targeted retest.

| Outcome | Flat JSON | Shared evidence |
|---|---:|---:|
| Correct labels | 151/162 | 144/162 |
| Wrong labels | 3 | 3 |
| Abstentions | 8 | 15 |
| Invalid sites | 0 | 0 |
| Correct among answered | 98.05% | 97.96% |
| Perfect batches | 5/12 | 5/12 |
| Model requests | 12 | 12 |
| Input tokens | 8,846 | 6,974 |
| Output tokens | 1,404 | 1,365 |
| Total tokens | 10,250 | 8,339 |
| Elapsed seconds | 64.01 | 65.31 |

Each site was tested once per model per layout. Of the 151 correct baseline predictions, 141 stayed correct and ten became abstentions. Of the eight baseline abstentions, three became errors, one became correct and four stayed unresolved. Two previous errors became correct and one became an abstention. All JSON replies passed schema validation.

| Model | Flat → shared tokens | Correct | Wrong | Abstained | Elapsed seconds |
|---|---:|---:|---:|---:|---:|
| GPT-6 Luna | 5,413 → 4,438 | 73 → 70 | 3 → 3 | 5 → 8 | 38.64 → 35.53 |
| GPT-6.1 Terra | 4,837 → 3,901 | 78 → 74 | 0 → 0 | 3 → 7 | 25.37 → 29.78 |

The shared layout finished faster on 7/12 pairs. Total time rose 2.0%. The exploratory 95% batch bootstrap interval for time saved was −14.3% to +7.6%. No extra requests occurred. Both models lost correct answers. Individual trials may vary, and we cannot attribute any specific change to layout alone.

## Did the Pydantic example improve?

| Source line in _decorators.py | Expected | Flat JSON | Shared evidence |
|---|---|---|---|
| 259 | `unwrap_partial` | Both abstained | Terra abstained, Luna chose the wrong label |
| 704 | `unwrap_class_static_method` | Both correct | Both correct |

Separate IDs remove the mathematical requirement to give both calls the same answer. They do not guarantee that the model can infer the intended keyword. The dashboard exposes every missed or deferred call.

## Response-only vocabulary

A later [12-trial control](letters.jsonl) kept flat input rows and requested one character per site. A meant the first legal choice, B the second and so on. A question mark meant abstain. Some sites had up to 15 choices. Every answer had to satisfy its site's alphabet and the batch length. A malformed string invalidated the entire batch because one missing character could shift the remaining choices.

| Decoder | Valid batches | Correct | Wrong | Abstained | Invalid sites |
|---|---:|---:|---:|---:|---:|
| Strict letters | 2/12 | 23 | 3 | 2 | 134 |
| Remove internal ASCII spaces, offline | 7/12 | 88 | 5 | 2 | 67 |

The letter run saved 211 output tokens but added 228 input tokens. It used **10,267 total tokens**, 17 more than flat JSON. Four strings still had the wrong length after removing spaces and one contained an illegal choice. The [spacing replay](spacing.json) is exploratory. It does not replace the recorded score.

### What if we require agreement?

A [retrospective comparison](control.json) kept a prediction only when the same model gave the same non-null answer to both JSON layouts. It yielded 141 correct, zero observed wrong and 21 deferred. That cost **18,589 tokens and 24 requests**, 81.4% more tokens than flat JSON. The calls share inputs, so their errors are correlated. This sample cannot establish that agreement is safe. The comparable flat-plus-letters check accepted only 23 predictions and deferred 139.

## Independent source check

We ran the same signature scanner on [pinned Sphinx and Textual wheels](../../bench/shared_evidence/pins.json). Across 446 files, 3,526 calls had explicit keywords. The scanner found 104 unique replacements and 16 ambiguous cases. Every candidate set included the original label. The selector reduced estimated prompt cost on the 16 ambiguous cases from 756 to 708 tokens under o200k_base and 755 to 705 under cl100k_base. These two [offline batches](holdout.json) measure representation cost only. There were no live model trials on these packages.

## Method and reproduction

The [encoder](../../bench/shared_evidence/study.py) prices complete prompts under two tokenizers. It compares flat rows, groups by file and function with identical choices and other keyword names, and groups that also share a value. It picks the greatest minimum saving and keeps flat on a tie with flat. Every candidate must restore exactly to its original ordered rows. Three batches used shared metadata and three shared values. The host keeps IDs local to each request and rejects duplicate, extra, missing or off-menu answers.

The primary trial alternated layout order within model and model order across six batches. Time includes encoding, validation and fresh thread setup, excluding shared archive extraction, hint generation, tokenizer loading and server startup. Recorded usage includes all model input and output. A later letter experiment ran separately. There were no retries, edits or upstream test executions.

Follow the [Study 13 setup](../discovery/#reproduce) through the archive scan to recreate the local evidence. Use Python 3.12, then run these commands from the repository root.

```sh
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch sphinx==8.2.3 textual==3.3.0
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
mkdir -p runs/shared-evidence
.venv/bin/python -m unittest discover -s tests -p test_shared_evidence.py
for name in report control spacing holdout; do
  .venv/bin/python -m bench.shared_evidence.$name > runs/shared-evidence/$name.json
done
cmp runs/shared-evidence/report.json results/shared-evidence/summary.json
for name in control spacing holdout; do
  cmp runs/shared-evidence/$name.json results/shared-evidence/$name.json
done
.venv/bin/python -m bench.shared_evidence.publish
```

Optional live reruns consume quota and require access to both models through a signed-in Codex CLI. The recorded CLI was 0.180.0 with isolated threads and low reasoning effort. Existing files resume the schedule.

```sh
.venv/bin/python -m bench.shared_evidence.study runs/shared-evidence/new.jsonl
.venv/bin/python -m bench.shared_evidence.report runs/shared-evidence/new.jsonl
.venv/bin/python -m bench.shared_evidence.letters runs/shared-evidence/new-letters.jsonl
```

![Study 14 comparison of token cost, answers and abstentions](card.png)
