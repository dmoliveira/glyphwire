# Can a compact grammar handle unfamiliar requests?

**Batch independent tool reads when the host already knows the questions.** In 510 paired comparisons through the Codex MCP client, one batch preserved every answer and every hold. The host could safely resolve only 115 of 225 newly worded questions in the language test. We kept the compiler experimental.

![Request coverage and Codex tool latency](summary.svg)

## What the grammar understood

The host examines the complete English question. It checks for a single exact meaning, binds the question to the current workflow attempt and verifies the full job inventory before returning IDs. Each unknown request stays unresolved. Empty lists count as verified answers. The classifier builds 1,932 base phrases at import time, checks a finite set of polite prefixes, then falls back to the previous local grammar on misses.

| Fresh wording | Example | Previous grammar | Compiled grammar | Needs clarification |
|---|---|---:|---:|---:|
| Adjective before noun | Show me all failed jobs. | 0/75 | 65/75 | 10 |
| Relative clause | Please list all the jobs that failed. | 0/75 | 50/75 | 25 |
| Free-form | What are the IDs of all failed jobs? | 0/75 | 0/75 | 75 |
| **Total** | | **0/225** | **115/225** | **110** |

**51.1% coverage missed the 90% target.** A dictionary of exact earlier questions also matched zero. The 225 questions come from 45 authored sentence patterns with five outcomes each. The same researcher authored the grammar and questions in separate steps. These are controlled probes, and their mix says little about real user traffic. The compiler never selected a wrong filter on the recorded cases.

A known labeling conflict in the historical fixtures makes one point especially clear. “Which jobs hit their time limit?” was labeled as an explicit timeout request in the original development set and as ambiguous in the former transfer set. Both grammar versions hold it in both places. We preserved the existing scores and excluded earlier wording from the new challenge.

### Delivery across 210 recorded workflow attempts

| Sample | Answerable | Previous lists | Compiled lists | Of which empty | Wrong lists |
|---|---:|---:|---:|---:|---:|
| Original development | 504 | 487 | 487 | 366 | 0 |
| Former transfer, now development | 405 | 270 | 405 | 264 | 0 |
| New wording, three assignment seeds | 623 | 0 | 317 | 238 | 0 |

On the new challenge, the host returned 79 nonempty lists and 238 verified empty lists. Another 306 answerable requests needed clarification. The 52 positive requests assigned to unavailable pages were held separately. Reordering jobs preserved every result. All 3,090 checks with changed IDs or metadata, altered conclusions, incomplete pages or unfinished jobs were blocked across the three samples. No previous answer was lost.

The grammar also held 1,400 generated negative probes and all 777 unrelated examples from the [pinned MSRBot study archive](https://zenodo.org/records/11121853). The unrelated examples are a rejection check only. We publish aggregate counts for that archive.

### Parsing speed

Each observation averages 100 classifications of one string. We ran each method twice per question in reversed order. Figures are microseconds per classification. They exclude interpreter startup, table creation and workflow verification.

| Wording | Median, prior → compiled | p95, prior → compiled | p99, prior → compiled |
|---|---:|---:|---:|
| Adjective | 23.94 → 1.48 | 85.46 → 25.95 | 154.20 → 71.90 |
| Relative | 25.13 → 2.32 | 85.13 → 77.90 | 215.44 → 330.08 |
| Free-form | 20.61 → 22.86 | 81.69 → 162.10 | 279.88 → 1,447.11 |

The additional lookup costs time when both grammars miss. Tail latency varied on this busy Mac. We cannot recommend a universal preprocessing hook from these timings.

## Four reads through the Codex MCP client

Codex CLI 0.180.0 discovered a temporary read-only MCP fixture. The host registered the four independent questions in advance in both conditions. A driver sent either four sequential slot requests or one batch. Both used the same compiled grammar. The test made 2,550 scored local tool calls and zero model calls. It excluded 653 ms of shared startup, registry preparation and five warm-up calls. It included tool execution, transport and client result parsing.

| Sample | Pairs | Median ms, four → one | p95 ms | p99 ms | Total time saved | 95% interval | Faster pairs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development | 360 | 5.77 → 1.48 | 42.78 → 12.22 | 96.63 → 31.85 | 70.9% | 66.3–75.4% | 348 |
| Fresh wording | 150 | 5.10 → 1.38 | 44.01 → 22.70 | 94.94 → 76.73 | 60.6% | 40.6–74.7% | 143 |

All 2,040 paired result positions agreed, including 1,186 lists and 854 holds. The 95% intervals resample batches with both orders together. Several batches reuse the same workflow. The client timing does not measure concurrent calls, autonomous model decisions, pricing or complete coding sessions.

| Estimated request and response tokens | Four calls | Batch, cl100k_base | Batch, o200k_base |
|---|---:|---:|---:|
| Development | 36,140 | 18,054 (−50.0%) | 18,182 (−49.7%) |
| Fresh wording | 12,220 | 4,714 (−61.4%) | 4,762 (−61.0%) |

These counts cover compact JSON tool names and arguments plus the actual returned text. The one-call version avoids repeating tool names, batch numbers and positions. The host still holds the original requests. The two methods have the same text results after unwrapping. No model billing was measured.

## What could be removed from the earlier model runs?

A separate counterfactual uses each archived independent call with its original wording. We removed only the 974 calls per model for which the host could deliver an exact answer. We retained the other 466 observations unchanged, including errors. Both local grammars selected the same calls on that archive. **The new compiler contributed zero additional savings on those old inputs.**

| Model | Original tokens | Retained | Avoidable input | Avoidable output | Estimated reduction |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 Coder 1.5B | 106,436 | 34,360 | 69,560 | 2,516 | 67.7% |
| SmolLM2 1.7B | 110,698 | 35,654 | 72,514 | 2,530 | 67.8% |

The matched evaluator found no extra turns. Every batch still had a misclassified unsupported question. Zero of 360 batches per model were fully correct before or after this simulated substitution. The savings apply to routing calls alone. They exclude the cost of any subsequent clarification. Do not add these percentages to the separate transport estimates.

## Reproduce

The [compiler](https://github.com/dmoliveira/glyphwire/commit/897b8cd), [challenge](https://github.com/dmoliveira/glyphwire/commit/b301ef8) and [transport design](https://github.com/dmoliveira/glyphwire/commit/eec7cfc) were committed in sequence. Use Python 3.12 with the repository tokens extra. The main replay uses the archived workflow and model records. The optional public archive check needs a network connection or a local copy via `--archive PATH`.

```sh
python -m unittest tests.test_phrase_coverage
python -m bench.coverage.study
python -m bench.coverage.study --fetch
python -m bench.coverage.transport
python -m bench.coverage.residual
python scripts/evaluate_efficiency.py --strict-tasks --compact --input runs/coverage/coder-pairs.json
python scripts/evaluate_efficiency.py --strict-tasks --compact --input runs/coverage/smol-pairs.json
```

For a fresh local client run, use `python -m bench.coverage.transport --run` with Codex CLI installed and a fresh output path under `runs/coverage`. This fixture exposes only recorded public data to an isolated client. The numeric batch index is unsuitable as an authorization mechanism. The [question results](questions.jsonl), [summary](results.json), [parser timing](timing.jsonl) and [client observations](transport.jsonl) are available here.

## Frozen question and design

The [previous study](../repeated/README.md) resolved 10 of 15 new positive phrasings. Five had an adjective before the noun. Those 15 questions are now development data. Compare the previous local grammar with a compiler for complete phrases, including adjective forms and a finite set of polite requests. Use the identical trusted job inventory and batch verification in both methods. Never split free text into actions, drop modifiers or route on a keyword alone. An unknown expression must stay unresolved. This is a research branch.

Freeze the grammar before writing or running a new challenge. Require zero wrong filters even on empty results, zero previous correct decisions lost and no release on malformed or unsupported input. Aim for at least 90% coverage of answerable new phrasings. Report distinct questions and repeated deliveries separately. No retuning after seeing scores. A missing answer that needs clarification is a cost. Never credit it as success. No model may decide the authoritative filter.

- Retest the development examples and the prior transfer questions separately. Use deliberately unfamiliar word orders, indirect requests and known constructions in the new evaluation. Deduplicate against both former sets. Use at least 200 positive questions, with near misses for extra requirements, scope, negation, singulars, counts and actions. Include unrelated inputs from the existing pinned public question archive as a separate negative control.
- Run on the archived public GitHub Actions workflow attempts, including unavailable pages. Validate ordered IDs, empty lists and holds independently. Test damaged records and reordered deliveries. Use three deterministic seeds for assigning queries to records. Check both a literal shortcut that memorizes old questions and the previous compositional grammar. No evidence from the literal shortcut on unseen queries is expected.
- Reuse the two local models' recorded standalone calls only for their exact original questions. Count model input and output tokens that could be avoided by local answers, retaining all residual calls. Do not infer a latency change, new model accuracy or a whole-session saving from these counterfactuals. Measure local processing time separately. This is a finite language with authored probes. New user wording and independent human review remain outstanding.

## Follow-up transport experiment

After scoring the language test, freeze a separate comparison using the local Codex app-server as an MCP client with a temporary home, a public fixture and no model turn. Run the same list tool with four individual slots or one call for the four results. The host registers identical original requests out of band before either method. This fixture is only for these public records. Registering the requests this way cannot provide authorization in production.

Run 180 development batches and 75 additional batches of three fresh positives plus one negative. Include all holds. Randomize order and reverse both the task and method order. Demand byte-identical individual answers after unwrapping the batch and independent checks of the selected filter and sorted job IDs. Time local RPCs through result parsing, excluding temporary setup, discovery, warm-up and scoring. Report p50, p95, p99, and a paired bootstrap by batch. Estimate tokens in compact tool name and arguments JSON plus result strings with two tokenizers. Exclude protocol framing and the identical external registry. This estimates payload size only.
