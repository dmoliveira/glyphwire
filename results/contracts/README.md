# What if the test log showed the API?

[Share card](card.png) · [Four-study PDF](glyphwire-studies.pdf) · [Interactive D3 report](index.html) · [LinkedIn draft](linkedin.txt) · [Protocol](PROTOCOL.md) · [48 observations](trials.jsonl) · [Paired results](summary.json) · [Source](../../bench/contracts)

**Correct first edits rose from 6/16 to 16/16 on tasks with an imported declaration.** Including the signature or interface reduced total model tokens by 41.1% and elapsed time by 28.0% across those tasks. Across all 48 sessions, including the local controls, total token savings were 32.4% and elapsed time savings were 20.0%.

![Python and TypeScript expression repair results](card.png)

## The change

The [previous experiment](../columns/) showed that six database column names could prevent incorrect guesses. We tested that idea on a different kind of missing information. When a failing file begins with a supported direct import, the test tool looks up the imported Python function or TypeScript interface in the project and adds one line to the failure. It preserves the original path and test evidence. If the declaration is local, neither format adds anything.

For example, in Rewards both models initially tried `credit(spend, factor, bonus)` with the path alone. The helper accepts only one positional argument. The automatic format included this declaration.

```python
def credit(amount: int, *, multiplier: int=1, extra_points: int=0) -> int:
```

Both then wrote `credit(spend, multiplier=factor, extra_points=bonus)` on their first attempt. In the TypeScript Runtime task, the interface exposed the actual property `completedAtMs`. With the path alone both models initially guessed `finishMs`.

## Results

The primary comparison covers the eight imported tasks for each model. Four additional tasks per model contain the definition in the edited file. The automatic rule abstained on all local controls.

| Tasks | Format | First edits correct | Final repairs | Dependency reads | Extra edits | Requests | Total tokens | Time |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Imported | Path | 6/16 | 16/16 | 16 | 10 | 127 | 67,404 | 180.11s |
| Imported | Auto | 16/16 | 16/16 | 1 | 0 | 82 | 39,698 | 129.72s |
| Local | Path | 8/8 | 8/8 | 0 | 0 | 40 | 18,338 | 59.99s |
| Local | Auto | 8/8 | 8/8 | 0 | 0 | 40 | 18,294 | 62.27s |
| All | Path | 14/24 | 24/24 | 16 | 10 | 167 | 85,742 | 240.09s |
| All | Auto | 24/24 | 24/24 | 1 | 0 | 122 | 57,992 | 191.99s |

### Imported declarations by model

Percentages show savings relative to the same task with path-only feedback. The request check flags extra steps at equal or higher final accuracy.

| Model | First edits correct, path → auto | Total tokens saved | Uncached input saved | Time saved | 95% time savings interval | Faster | Extra-request pairs | All criteria met |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| GPT-6 Luna | 3/8 → 8/8 | 35.7% | 36.1% | 22.2% | 10.5% to 33.0% | 7/8 | 0 | Yes |
| GPT-6.1 Terra | 3/8 → 8/8 | 46.1% | 46.4% | 34.0% | 25.2% to 40.9% | 8/8 | 0 | Yes |

### Imported declarations by language

| Language | First edits correct, path → auto | Total tokens, path → auto | Token savings | Time saved |
|---|---:|---:|---:|---:|
| Python | 1/8 → 8/8 | 36,539 → 19,208 | 47.4% | 32.3% |
| TypeScript | 5/8 → 8/8 | 30,865 → 20,490 | 33.6% | 23.4% |

### Why a longer failure message helped

Seven Python first attempts passed keyword-only arguments positionally. Three TypeScript attempts used a property that did not exist. Adding the declaration cost 23–29 tokens on the first failure (o200k_base). Both models avoided all ten mistakes with the declaration in view. The standalone filter reproduced the experimental tool's output on [all 106 recorded test responses](audit.json).

On imported tasks, the automatic format used fewer tokens in 15 of 16 pairs and finished sooner in 15 of 16. Omitting one task at a time left aggregate time savings between 25.9% and 31.7%. Neither format reported cache reads. The automatic format never required extra model requests on a matched task. On local controls, both formats used 40 requests and got every first edit right, yet automatic sessions took 3.8% longer. Even identical feedback leaves some timing variability.

Both models met the [predefined criteria](PROTOCOL.md) on imported tasks. Luna's lower time savings bound of 10.5% barely cleared the 10% threshold. Each model had only eight imported tasks, with one run per format. The next test should use real repositories where several imports could explain the same failure. The released package and agent configurations remain unchanged.

The [compiler check](verification.json) agreed with the evaluator on all 27 TypeScript edits. All 24 accepted Python edits compiled. Fresh inputs confirmed the original behavioral classification of all 58 saved edits, including the two controls with overlapping test inputs described below.

## Try the filter locally

From this branch with Python 3.12, run either command. The left side creates an example packet. The right side consumes it and prints the augmented tool result. This requires no model, account, Node installation or network access.

```sh
python3 -m bench.contracts.hint --example rewards | python3 -m bench.contracts.hint
python3 -m bench.contracts.hint --example payout | python3 -m bench.contracts.hint
```

Change the example to `distance` to see the local control. The filtered output contains no declaration in that case.

The [experimental filter](../../bench/contracts/hint.py) accepts a single JSON object containing `result` and `files`. The host must supply a trusted, current snapshot that the recipient is already permitted to see. The filter reads only that map. It does not open paths or run source files. The input limit is 64 KiB. The adapter expects a failed result with a path and either failures or an error, plus two approved source files of up to 8 KiB each. It limits the inline declaration to 200 ASCII characters. Unsupported layouts, unrecognized imports, other defaults and passing checks keep the original result.

This prototype supports the fixture conventions, including a direct import on the first line, a simple Python helper with integer arguments or a TypeScript interface containing numeric fields. It does not resolve packages, aliases, re-exports, generated types, overloads or dynamic binding. The benchmark used its own small fixture resolver. We checked the more restrictive filter against the recorded calls separately in [the audit](audit.json). No global hook was installed.

## What was measured

- GPT-6 Luna and GPT-6.1 Terra each tackled all 12 tasks twice using isolated Codex CLI 0.180.0 sessions with low effort. One condition returned path and failures only. The other used the automatic rule. Format order was balanced within each model, language and group, and reversed across models on each issue.
- Agents could list files, read them, replace the return expression in the target and run tests. They received no menu of answers. Python allowed one direct call with existing parameters. TypeScript allowed one numeric property or a sum or difference of two properties. The helpers and interface names were synthetic. These constraints limit transfer to unrestricted repository work.
- We checked Python by parsing the expression, binding arguments and calling a trusted fixture helper. For TypeScript we interpreted the permitted field projections and arithmetic. Each first saved edit had to satisfy the public and withheld oracles. Final success also required reproduction, target inspection, saving a fix, verifying the last edit publicly and using at most 12 calls. The tool could write only the target.
- Each task used six public and twenty withheld inputs. After launch we found one pair, `(15, 23)`, in both sets for Delivery and Inventory, two local controls. We retained the original scores and added an independent replay of every saved edit over the full product of five fresh values, giving 25 or 125 new inputs per edit. None overlap the original range. The agents never received these checks.
- The [compiler audit](verification.json) compiled accepted Python expressions in context without executing the generated files and checked TypeScript edits with TypeScript 5.9.3 in strict no-emit mode. The [extra replay](summary.json) records disagreements with the behavioral checks.
- Times cover turn submission through completion including tool work. Model requests are provider usage steps. Total tokens include output and cached input. Uncached input excludes reported cache reads. Neither is a bill. Observed tool reply sizes in the offline audit use o200k_base.
- The [matched evaluator](../../scripts/evaluate_efficiency.py) flags extra requests at equal or better final accuracy. Per-model 95% time intervals resample eight imported tasks 4,000 times. The nearest-rank p95 is the maximum. Control tasks received identical feedback for identical actions, so variation there estimates run noise. Each task had only one observation per model and condition.

## Reproduce

The archive replay verifies the schedule, archive hash and every tool-result digest, reconstructs the edits, and recomputes both primary and supplemental scores. Provider usage counters and timings remain observations.

```sh
mkdir -p runs/contracts
python3 -m unittest discover -s tests -p test_contract_study.py
python3 -m bench.contracts.report --html runs/contracts/replay.html > runs/contracts/replay.json
cmp runs/contracts/replay.json results/contracts/summary.json
cmp runs/contracts/replay.html results/contracts/index.html
```

Optional offline checks require the pinned TypeScript compiler and the project tokenizer. Dependency setup may require network access.

```sh
npm ci --prefix bench/contracts --ignore-scripts
python3 -m bench.contracts.verify > runs/contracts/compiler.json
cmp runs/contracts/compiler.json results/contracts/verification.json
make setup
.venv/bin/python -m bench.contracts.audit > runs/contracts/audit.json
cmp runs/contracts/audit.json results/contracts/audit.json
```

To rebuild the card from the summary, run `python3 -m bench.contracts.card`. The optional `node bench/contracts/export.cjs` uses Playwright with Chromium available to Node to render the PNG, PDF and four-card collection. The checked-in HTML report includes its chart library and opens offline.

New live runs use Codex account quota and require both model IDs. Use a fresh path or resume a matching prefix.

```sh
python3 -m bench.contracts.study runs/contracts/new.jsonl
python3 -m bench.contracts.report runs/contracts/new.jsonl --html runs/contracts/new.html > runs/contracts/new.json
python3 -m bench.contracts.verify runs/contracts/new.jsonl
```
