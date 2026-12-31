# Is the file path enough?

[Two-page PDF](glyphwire-repairs.pdf) · [Download card](card.png) · [Interactive D3 report](index.html) · [Study plan](PROTOCOL.md) · [36 observations](trials.jsonl) · [Paired results](summary.json) · [Implementation](../../bench/paths)

**The path alone was enough for all 12 final repairs, but three required a second edit.** Compared with full logs, compact logs with paths used 30.0% fewer total tokens and 7.7% less uncached input. They finished 7.1% sooner in aggregate. Both models’ timing intervals include zero.

Compact logs with SQL gave the best first edits (12/12) and used the fewest total tokens. They also used 6.3% more uncached input and took 7.6% longer than full logs. The earlier 17.3% improvement in elapsed time did not repeat. Neither approach met all the adoption criteria.

![Six new issues across two projects](card.png)

## Why test this?

In the [first experiment](../agents/), grouping successful checks cut total tokens by 30.0% across both models. Total elapsed time increased by 2.4%. Adding the exact file path and current SQL looked promising, but that variant always ran last. Every agent also opened the file again. Could we drop the attachment and keep the benefit?

We created two new SQL projects and rotated through all six possible format orders once per model. GPT-6 Luna and GPT-6.1 Terra each solved the same six issues in three fresh sessions per issue. Each model received the same prompt, tools, files and public checks within an issue. Only the test result format changed.

| Format | Passing checks | Failures | File context |
|---|---|---|---|
| Full | One JSON record each | Complete | Report name |
| Path | All other pairs in the grid passed | Complete | Exact failing path |
| Path + SQL | Same compact grid | Complete | Same path and current query |

The path and source variants differ in the attachment. Their comparison best addresses the value of including SQL. Against full logs both variants also change how passing checks are represented. This study does not isolate the effect of adding a path to compact logs with no attachment.

## Results

Each format was used in 12 sessions across the two models. Time is the sum of session wall times. A first edit can fail even when the final repair succeeds.

| Format | First edits correct | Final repairs | Total tokens | Uncached input | Requests | Tool calls | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full | 11/12 | 12/12 | 87,428 | 46,727 | 81 | 69 | 128.39 |
| Path | 9/12 | 12/12 | 61,239 | 43,109 | 74 | 62 | 119.24 |
| Path + SQL | 12/12 | 12/12 | 55,878 | 49,655 | 72 | 60 | 138.11 |

### Matched comparisons

Positive percentages mean savings relative to full logs. An extra request counts here when the final outcome was equally good or better.

| Model | Format | Total tokens saved | Uncached input saved | Time saved | 95% interval for time saved | Faster | Pairs with extra requests |
|---|---|---:|---:|---:|---:|---:|---:|
| GPT-6 Luna | Path | 30.6% | 12.1% | 11.2% | -3.6% to 25.2% | 5/6 | 1 |
| GPT-6 Luna | Path + SQL | 40.2% | -2.6% | -11.9% | -92.9% to 30.6% | 5/6 | 0 |
| GPT-6.1 Terra | Path | 29.3% | 3.0% | 2.3% | -8.8% to 14.8% | 3/6 | 1 |
| GPT-6.1 Terra | Path + SQL | 31.3% | -10.3% | -2.5% | -8.5% to 4.2% | 3/6 | 0 |

Compared directly with path plus SQL, paths alone used 9.6% more total tokens, 13.2% less uncached input and 13.7% less elapsed time. Both models still explicitly read the target file in every session, even when it was attached. There were no invalid file reads in any format. Paths alone required extra requests on Luna’s Peaks and Terra’s Renewals at the same final accuracy as full logs.

### How much did a single issue matter?

Luna spent 33.29 seconds on Peaks with source and 10.90 seconds with full logs. Both used seven requests. The trace cannot explain the delay. We kept every observation and added a [sensitivity check](sensitivity.json) after seeing it. Each calculation leaves one whole issue out across both models.

* **Path** time savings against full logs ranged from 5.2% to 9.7% across the six omissions.
* **Path + SQL** time savings against full logs ranged from -13.7% to 12.5% across the six omissions.

## What happened on the first edit?

All four incorrect first edits guessed a column name. Three used `book_id` where the loans table had `book`. The fourth used `station_id` where readings had `station`. Each agent then read the schema and repaired the query. In the interactive report, open **library / renewals** and **GPT-6.1 Terra** to see the failed query and its correction.

Across Renewals and Peaks, seven sessions read the schema before editing and all seven got the first edit right. Of the other five, only one did. This is an observational pattern across two issues. Reading the schema was the agent’s choice. A useful next test would randomly provide verified column names with the file path when an edit requires a field missing from the current query.

The first-edit analysis was added during the run after we noticed retries. It grades the first saved replacement against both suites, before any correction. Agents could see only public results. No new tool prompts were added during the study.

## Checks and limitations

- Library tasks tested outstanding fines, checkout boundaries and same-day reissues. Weather tasks tested the freezing threshold, missing readings and tied temperature peaks. Every task began with one failing report. Each project contained four reports, including an unchanged control. All reference queries passed, and every seeded defect failed both suites.
- Agents could reproduce the failure, list files, read SQL, write a replacement query and rerun public tests. Each public run checked four reports on eight databases. Grading used twelve more databases per project. Independent Python functions computed ordered rows and column names. The runner compared their JSON representations exactly.
- Final success required reproduction, delivery of the target contents, writes confined to that report, a green public run after editing, all 48 withheld checks passing and at most 12 tool calls. Receipt of file contents cannot prove comprehension.
- Codex CLI 0.180.0 used ephemeral sessions, low effort, isolated dynamic tools and no model fallback. The agents could access only synthetic file maps and constrained, in-memory SQLite queries. The harness is designed for this controlled benchmark.
- Time runs from turn submission to completion, including tool execution and excluding withheld grading. Requests count provider usage steps. Total tokens include cached input and model output. Uncached input subtracts reported cache reads. Neither token count represents a dollar cost.
- The [matched evaluator](../../scripts/evaluate_efficiency.py) flags extra requests at equal or higher accuracy. Intervals resample six issues per model 4,000 times. Each format ran once per model and issue. The issues share two projects, so the intervals describe this small sample. The p95 is the maximum. Treat both formats as experimental.

## Reproduce

From the research branch with Python 3.12, the replay uses the standard library and requires no model access.

```sh
mkdir -p runs/paths
python3 -m unittest discover -s tests -p test_paths.py
python3 -m bench.paths.report --html runs/paths/replay.html > runs/paths/replay.json
cmp runs/paths/replay.json results/paths/summary.json
cmp runs/paths/replay.html results/paths/index.html
python3 -m bench.paths.sensitivity > runs/paths/sensitivity.json
cmp runs/paths/sensitivity.json results/paths/sensitivity.json
```

Replay checks the archive hash, schedule and every tool response digest. It reconstructs the compact matrices and checks them against the full public results. It also grades the saved queries again. Timings and usage remain provider observations. The archive includes generated SQL and tool arguments, omitting private account details and model reasoning.

To collect new sessions use a fresh archive path and an authenticated Codex CLI with access to both models. This consumes account quota. The runner resumes a matching schedule prefix.

```sh
python3 -m bench.paths.study runs/paths/new.jsonl
python3 -m bench.paths.report runs/paths/new.jsonl --html runs/paths/new.html > runs/paths/new.json
```
