# Can six column names prevent a wrong edit?

[New card](card.png) · [Three-study PDF](glyphwire-studies.pdf) · [Interactive D3 report](index.html) · [Protocol](PROTOCOL.md) · [32 tool traces](trials.jsonl) · [Paired metrics](summary.json) · [Source](../../bench/columns)

**Six verified names raised correct first edits from 11/16 to 16/16.** Against the same compact logs with file paths alone, total model tokens fell 41.0%, uncached input fell 22.1% and elapsed time fell 23.7%. All 32 final repairs passed. This comparison measures the extra names on top of compact logs. It is separate from earlier comparisons against verbose logs.

Both models finished faster on six of eight issues. The lower end of each model’s paired 95% interval was about 7.5%, below our predefined requirement of more than 10%. Neither model cleared every rollout criterion. [Download the card](card.pdf) or [read the LinkedIn draft](linkedin.txt).

![Verified column names compared with paths alone](card.png)

## Why this test?

In the [previous experiment](../paths/), all four incorrect first attempts guessed column names. Agents who read the schema first did better on those issues, but they chose whether to open it. This time we varied the information that the test tool returned.

In both conditions the tool grouped passing checks, returned every failure in full and identified the exact path. The candidate added the six names from the project's single table in SQLite declaration order. The runner read them from the public databases before executing the proposed query. It supplied no types, data samples, query source or indication of which name to use. The agents in both conditions could still read the schema file. A passing run returned identical output.

For example, the Express task required identifying parcels that arrived on their shipping day. The broken report mentioned only `id` and `arrived_day`. The candidate added this field to the test response.

```json
{"columns":{"parcels":["id","hub_code","shipped_day","arrived_day","weight_g","voided"]}}
```

Both models tried `shipping_day` with only the path, then read the schema and corrected the name. With the list they used `shipped_day` on the first attempt. Each took five model requests with the list and nine without. Open the interactive report to inspect both attempts.

## All sessions

| Format | Correct first edits | Final successes | Extra edits | Schema reads before editing | Requests | Total tokens | Uncached input | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Path | 11/16 | 16/16 | 5 | 7 | 114 | 101,008 | 71,180 | 155.25 |
| Path + names | 16/16 | 16/16 | 0 | 0 | 80 | 59,613 | 55,420 | 118.43 |

### Paired results by model

Changes compare path plus names with path alone. Positive percentages are savings. An extra request counts at equal or better final accuracy.

| Model | First edits improved / lost | Token savings | Uncached input savings | Time savings | 95% interval for time saved | Faster | Extra requests | All criteria met |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| GPT-6 Luna | 2 / 0 | 38.8% | 22.3% | 23.9% | 7.5% to 35.3% | 6/8 | 0 | No |
| GPT-6.1 Terra | 3 / 0 | 43.0% | 21.9% | 23.5% | 7.5% to 35.8% | 6/8 | 0 | No |

### When did the names help?

| Original query | First edits correct, path → names | Total tokens, path → names | Requests, path → names | Seconds, path → names |
|---|---:|---:|---:|---:|
| Missing a needed column | 7/12 → 12/12 | 85,460 → 43,630 | 94 → 60 | 129.03 → 89.17 |
| All needed names visible | 4/4 → 4/4 | 15,548 → 15,983 | 20 → 20 | 26.23 → 29.26 |

## What did the extra context cost?

On the initial failure responses, the names added 25 tokens on Tickets and 26 on Parcels using o200k_base. An [offline count](overhead.json) of the same responses with a full schema attachment added 62 and 59 tokens respectively. We did not test live model behavior with that alternative. These counts measure the tool text alone. The session totals above come from the provider and include repeated input, cache reads, retries and output. Uncached input subtracts reported cache reads. Neither measure is a price.

All five failed first attempts used nonexistent columns. Both models tried `shipping_day` instead of `shipped_day` and `screening_id` instead of `screening_ref`. Terra also tried `hub_id` instead of `hub_code`. With names, the models avoided these errors and made no additional requests on any matched issue. Total requests fell 29.8%, from 114 to 80.

**The benefit depended on what the file already said.** On the six tasks with a missing name, the list saved 48.9% of total tokens and 30.9% of elapsed time. On the two controls the same list increased total tokens by 2.8% and elapsed time by 11.6%, with no first-edit improvement. This split was specified before the runs. A production tool would have to identify those cases without the answer key.

As an additional sensitivity check, removing one entire issue at a time across both models left aggregate time savings between 20.0% and 27.2%. The [summary](summary.json) includes every omission. This check does not replace the per-model intervals.

## How the tool builds the hint

The [runner](../../bench/columns/study.py) asks SQLite for the names of columns in the table declared by the fixture. It checks that all eight public databases agree. Only a failing run gets a hint. The table name comes from the project definition, and the agent can already read the same schema file. The runner never chooses a column using the answer key.

For an integration, limit this behavior to schema information the caller may already read. Keep paths and failures intact. If the relevant table is uncertain, the schema has changed or the names cost more than the likely lookup, keep the original response. This experiment did not test those routing decisions.

## Design and limits

- GPT-6 Luna and GPT-6.1 Terra each ran eight pairs, using Codex CLI 0.180.0 at low effort. Format order was balanced within each model, project and task type. Each model got the opposite order on the same issue. Both conditions used the same four tools, instructions, issue, source and checks.
- The parcel tasks covered cancellation, hubs, delivery dates and weight. The cinema tasks covered refunds, seat conflicts, attendance and the lowest price. Each synthetic SQLite project had four reports. Exactly one report was broken per session. All reference queries passed, and every defect failed both public and withheld checks before repair.
- Each turn used an isolated file map and restricted in-memory databases. Agents could inspect files, write replacement SQL and run 32 public checks. Separate Python functions calculated expected columns and ordered rows for eight public databases and twelve withheld ones. The runner sent no withheld outcomes to the models.
- We graded the first saved edit against both suites in replay. Final success additionally required reproduction, inspection, editing only the target, a green public run after the last change and at most 12 calls. A schema read counts when the agent opened the file before its first edit. The inline attachment is excluded from that count.
- Time runs from turn submission through completion, including tool calls. The [matched evaluator](../../scripts/evaluate_efficiency.py) flags extra model requests at equal or higher final accuracy. Time intervals resample eight paired issues per model 4,000 times. With eight observations the nearest-rank p95 equals the maximum. Session times also depend on provider load.
- There are only eight distinct issues and two single-table schemas, with one run per condition. The same issues recur across models. Paired results cannot establish general reliability across larger codebases, other tools or multiple-table queries. The released package is unchanged.

## Reproduce without a model

Use Python 3.12 from this branch. The replay checks the archive hash, schedule, tool digests and complete public grids. It regrades the first and final queries. It cannot independently recreate service timings or measured token counts.

```sh
mkdir -p runs/columns
python3 -m unittest discover -s tests -p test_columns.py
python3 -m bench.columns.report --html runs/columns/replay.html > runs/columns/replay.json
cmp runs/columns/replay.json results/columns/summary.json
cmp runs/columns/replay.html results/columns/index.html
```

To repeat the optional tokenizer count use `make setup` followed by `.venv/bin/python -m bench.columns.overhead`. The first tokenizer load may require network access.

For a new experiment, use an authenticated Codex CLI with access to both models and a fresh file path. This uses account quota. The collector resumes a matching schedule prefix.

```sh
python3 -m bench.columns.study runs/columns/new.jsonl
python3 -m bench.columns.report runs/columns/new.jsonl --html runs/columns/new.html > runs/columns/new.json
```
