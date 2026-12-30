# Replay the accuracy study

[Explore the results](https://dmoliveira.github.io/glyphwire/accuracy/) · [Use the CLI or Python](README.md) · [Protocol, influences and acceptance criteria](protocol.md) · [Archived evidence](../../results/accuracy/)

The smallest check takes no weights or accounts. With Git, Python 3.11+ and Make, run these commands in a new directory.

```sh
git clone --branch v0.5.0 https://github.com/dmoliveira/glyphwire.git
cd glyphwire
make accuracy-quick
```

This prints the CI demo, binds one request and exercises the grammar, workflow records, evidence checks and single-use replies. For the full offline replay, install [uv](https://docs.astral.sh/uv/getting-started/installation/) first. Setup can download Python and dependencies. The replay itself needs neither a network nor a running model.

```sh
make setup
. .venv/bin/activate
make accuracy-verify PYTHON=python
```

The target verifies the synthetic language populations, public job projections, recorded client checks, all paired experiments and the generated HTML and CSV files. Replaying the model paths rebuilds prompts, schedules, output grammars, the tool result and decoded replies, then recomputes the summaries. Timing and model outputs are observations. A replay cannot independently remeasure them. The intent data requires the separate, optional check below.

## Which records answer which question?

| Question | Evidence | Unit |
|---|---|---|
| Is the read vocabulary too narrow? | [Language results](../../results/accuracy/language.json) and [policy counts](language.csv) | Individual synthetic decisions within each population |
| Can the host detect damaged records? | [Public jobs](../../results/accuracy/attempts.jsonl) and [mutations](../../results/accuracy/actions.json) | One run attempt, ten scripted reads, separate changed-input controls |
| Does this work on new projects? | [Frozen plan](protocol.md#new-workflows-after-the-plural-interface) and [results by project](holdout.csv) | One attempt with 15 questions, including explicit lists |
| Can the router suggest the right category? | [Aggregates and source checksum](../../results/accuracy/intents.json) | Each original test utterance |
| Can a client deliver an exact tool result? | [Client checks](../../results/accuracy/clients.jsonl) | One isolated process per configuration and case |
| Can we return the right answer with fewer tokens? | [Arm totals](model-runs.csv) and [matched comparisons](paired-changes.csv) | One lookup in both orders, separately for each model and cohort |

The previous [verified reads study](../reads/reproduce.md) retains its own version, failures and inputs. Some development sets overlap. Never add these populations into one accuracy number.

## Reconstruct the decisions

```sh
python -m bench.language_report
python -m bench.actions_report
python -m bench.actions_report --transfer
python -m bench.binding_actions
python -m bench.binding_delivery
```

The [controlled grammar](../../glyphwire/read_grammar.py) combines finite alternatives, consumes the entire request, collects all possible keys and gives blocks priority. It does not infer intent from a keyword. [CIHistory](../../glyphwire/history.py) adds the independent inventory, build, receipt, attempt and latest-state checks. A missing match is a positive assertion about a complete source. A hold has no answer. An unsupported release counts as an error even when the printed value happens to be correct.

The mixed, familiar and hand-written sets were known during development. We fixed the [additional stress cases](https://github.com/dmoliveira/glyphwire/commit/ebf2890) before scoring. The grammar and generator share a domain. The reviewed vocabulary is deliberately broader than the default. The default was added after inspecting the original evaluation, then checked on the same data. Every previously scored method retained its original counts and decision digest.

For each group of three public projects the [acquisition script](../../bench/actions_sample.py) reads only run and job metadata. We excluded a pilot and froze the [sampling plan](https://github.com/dmoliveira/glyphwire/commit/6ee3a84). We kept only the fields used by the test. Delivery from GitHub is assumed complete and correct at acquisition. No activity logs, source code, private repository data or write operations are needed. A new sample changes over time. To acquire one separately with an authenticated GitHub CLI, choose an unused directory.

```sh
python -m bench.actions_sample runs/new-jobs
python -m bench.actions_sample --transfer runs/next-jobs
```

The official [attempt-specific job list](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt) uses one page of up to 100 jobs. The [second sample](../../results/accuracy/transfer-attempts.jsonl) and [controls](../../results/accuracy/transfer-actions.json) use the same projection and an independent per-state counting loop. The second set of mutation checks is descriptive. We validated the packaged reader after collection with the same data. `bench.binding_actions` checks all 1,200 direct answers or holds, tries issuing each binding, checks valid bindings against reversed rows, and removes a row while adjusting the reported count. To repeat using an installed executable too, run `python -m bench.binding_actions --cli "$PWD/.venv/bin/glyphwire"`. This launches 3,476 short CLI processes. The library-only check is much faster.

### Explicit list requests

The [600 list checks](job-lists.csv) are a follow-up on the same workflows. Run `python -m bench.job_sets` to compare the five plural questions per workflow with a separate sorted list from the source. To check a fresh CLI process for each read and producer request, plus each authorized consumer, add `--cli "$PWD/.venv/bin/glyphwire"`. This launches another 1,780 processes.

Of 580 correct lists, 84 had several IDs, 60 had one and 436 were empty. We held 20 requests with no job records. For each authorized list, reversing the rows preserved the result. A missing row with an adjusted count, a changed conclusion, a different attempt, a count request and a singular request were all blocked with the original binding. That gives 2,900 rejected changes. Keep the original 84 singular holds in the first experiment. These are different requests.

### Three new projects

We [froze the sampler and scoring rules](https://github.com/dmoliveira/glyphwire/commit/2fcd313cd4a5551e1f14c08ba7eb3da92bab732b) before collecting these [60 additional attempts](../../results/accuracy/list-attempts.jsonl). The [reader](https://github.com/dmoliveira/glyphwire/commit/4c07a77) stayed fixed. Each project contributed 12 completed pushes and eight additional failures. We kept every selection. The 515 job records support a separate test of fixed questions and exact answers, with no model calls. Questions on the same workflow are correlated.

**The list target failed.** We required 270 correct lists out of 300 and observed 260 (86.7%). All eight additional failures from `cli/cli` had no job rows. The reader held all 120 questions on those attempts. Zero rows alone cannot establish that a job state is absent. In the remaining attempts another 59 questions asked for one ID when several matched. Those requests also stayed on hold.

| Project | Jobs | Correct counts | Correct single-ID replies | Correct lists | Held | Wrong |
|---|---:|---:|---:|---:|---:|---:|
| rust-lang/cargo | 256 | 100 / 100 | 68 / 100 | 100 / 100 | 32 / 300 | 0 |
| eslint/eslint | 220 | 100 / 100 | 84 / 100 | 100 / 100 | 16 / 300 | 0 |
| cli/cli | 39 | 60 / 100 | 49 / 100 | 60 / 100 | 131 / 300 | 0 |
| **Total** | **515** | **260 / 300** | **201 / 300** | **260 / 300** | **179 / 900** | **0** |

The 721 correct replies include 77 positive counts and 183 zeros, 18 single IDs and 183 confirmed absences, and 59 multi-ID lists, 18 single-ID lists and 183 empty lists. Every expected hold occurred. All 721 replies matched after reversing job order. The original bindings blocked all 3,605 changed deliveries. Both the reader and producer declined all 600 unsupported requests. See the [recorded scores and hashes](../../results/accuracy/list-holdout.json) and [project table](holdout.csv).

```sh
python -m bench.list_holdout --replay
python -m bench.list_holdout --replay --cli "$PWD/.venv/bin/glyphwire"
```

The first command requires an exact match to the archived result, including the failed target. The second also exercises one installed example of each observed outcome per question type and project (27 examples). To enforce the original acceptance criteria, run `python -m bench.list_holdout` without `--replay`. It exits unsuccessfully on this sample. To sample newer runs in an unused directory, use `python -m bench.actions_sample --lists runs/new-workflows` with the GitHub CLI. This command collects a different set and leaves the archive intact.

### Cost of a trusted local read

[Measure the Python reader](source-cost.md) separately from a full agent round trip. Run `python -m bench.source_cost` to replay the recorded checks. The benchmark compares the pre-release build with the version that checks each page once at its trusted source. The producer and consumer still verify any independent delivery.

### Independent request wording

We committed [the inference rules](https://github.com/dmoliveira/glyphwire/commit/9430ae1) before accessing the labeled test split. A [format fix](https://github.com/dmoliveira/glyphwire/commit/2ad5cdc) accepts single quotes in a version header. The archive contains text from the [authors’ replication package](https://zenodo.org/records/11121853). The [analysis source](../../bench/intent_source.py) names the exact file and verifies the archive checksum before processing. This repository includes only counts and code. Run either command to verify them.

```sh
python -m bench.intent_eval --fetch
# Or use the original datasets.zip obtained from the authors
python -m bench.intent_eval --archive /path/to/datasets.zip
```

The checked candidate has to agree with a neighboring example and show explicit evidence for an intent. It missed the minimum 50% coverage criterion. The same held-out test must never be used to tune another candidate and then claim fresh validation.

## Repeat local inference

A real Codex CLI client used a temporary home, a local MCP server and synthetic lookups. We used Codex CLI 0.180.0 and llama.cpp build `b13368-7b923e60a` with one slot, an 8,192-token context, temperature zero, seed 72 and prefix caching disabled. The [weight fetcher](../../scripts/fetch-model.sh) has the model revisions, filenames and digests. Check the model licenses before downloading. Neither the optional weights nor authentication keys are in this repository.

Run the MCP-only smoke test first. It needs the Codex CLI on PATH. No hosted completion is involved.

```sh
python -m bench.finish_run --smoke
python -m bench.finish_run --smoke --echo
```

Run the following command block in a separate terminal, from the repository root. It downloads one pinned Q4 model, creates a local key if needed and starts a loopback-only server.

```sh
. .venv/bin/activate
export MODEL="$(scripts/fetch-model.sh smol)"
PORT=18879 scripts/serve.sh --temp 0 --seed 72 --metrics --jinja --predict 16 --log-disable --threads 2 --threads-batch 3
```

When it is ready, collect both experiments from the first terminal. Use a fresh output directory. Only use `--resume` for an interrupted run with identical settings. Retain session starts and interruption notes. Use `--write` only for your own outputs.

```sh
export PORT=18879
model=smol
python -m bench.finish_run --out "runs/local-$model" --model "$model"
python -m bench.finish_report --model "$model" --input "runs/local-$model" --write --pairs runs/pairs
python -m bench.finish_run --out "runs/local-echo-$model" --model "$model" --echo
python -m bench.echo_report --model "$model" --input "runs/local-echo-$model" --prior "runs/local-$model" --write --pairs runs/pairs
python scripts/evaluate_efficiency.py --input "runs/pairs/$model-echo-copy.json" --strict-tasks --compact --by-order
```

The final command can produce a nonzero exit status when an individual task regressed. Keep the flags. Stop the server and run the same process with `coder` in both terminals. The study scripts verify the selected weight file. Never combine different model families into a single paired comparison. For the downloaded archive, omit `--input`, `--prior` and `--write` from the two report commands.

### Accounting and failures

- The [first study](https://github.com/dmoliveira/glyphwire/commit/3565e89) has 400 older and 600 fresh tasks per model. Each ran twice under three live methods, giving 6,000 records. Only 28 user strings occur across those 1,000 inputs. Content, tool arguments and expected answers vary. The 400 older lookups include the reproducible `N` → `STOP` error.
- The [follow-up](https://github.com/dmoliveira/glyphwire/commit/d3aec5c) was decided after SmolLM2 made false absence proposals. Per model it includes one pass over all 1,000 earlier cases with the exact letter, then 600 new tasks twice under four live methods. That gives 5,800 records. The new 600 text strings are distinct but come from four template families. Compare time only within the same paired trial.
- The copy method gets a verified JSON result. Status receives the word `answer` or `missing`. The follow-up receives `A` or `M` with a shorter system prompt. These comparisons change instructions and representation together. They do not isolate the cost of any single character. A post hoc literal check reuses copy generations and has no independently measured latency. Direct display runs the real tool with zero model turns. The paired agent evaluator requires at least one turn, so direct display has a separate descriptive row. Never invent a model call to score it.
- One row spans the local MCP invocation through the decoded reply. Startup, producer preparation and warm-up are timed separately. Tokens sum actual prompt and generation usage. The reports count lost correct answers, additional turns and slower attempts. Time saved is one minus candidate total divided by baseline total. For the 95% interval we resample complete lookup IDs with replacement 4,000 times with seed 821. We show the subset both methods got right too. Reported timings reflect a busy shared machine. Repeat on your hardware before drawing production conclusions.
- The original Qwen collection stopped after record 5,911 when a disk filled. The SmolLM2 collection paused after 2,550 records. The [Qwen note](../../results/accuracy/coder/stops.jsonl) and [SmolLM2 note](../../results/accuracy/smol/stops.jsonl) identify the row boundaries. We resumed from complete records. Keeping both repetitions on the longer side of the restart leaves 570 of 600 fresh tasks for Qwen and 550 of 600 for SmolLM2. The alternate estimates are in the summaries and interactive report.

## A short literal versus a single letter

The synthetic follow-up changed the prompt and representation together. We [fixed another comparison](https://github.com/dmoliveira/glyphwire/commit/b438a0c) after seeing the first follow-up results. The wording, question, tool arguments and source are the same on the two model paths. The returned tool text and grammar change. Use each model server separately as above.

```sh
python -m bench.job_run --smoke
export PORT=18879
model=smol
python -m bench.job_run --model "$model" --out "runs/local-jobs-$model"
python -m bench.job_report --model "$model" --input "runs/local-jobs-$model" --write --pairs runs/pairs
python scripts/evaluate_efficiency.py --input "runs/pairs/$model-jobs.json" --strict-tasks --compact --by-order
```

Replace `smol` with `coder` for the other server. The [workflow server](../../bench/job_server.py) reevaluates the actual recorded jobs on every invocation, including startup checks in the adapter for one complete page. The model receives only the short reply, the original request and the scoped tool call. It cannot select another workflow or choose which job to show.

Each family runs 60 workflow attempts × 10 questions × two sweeps × three methods. Of 3,600 records, 294 are necessary holds. These come from 49 ambiguous questions asked twice under all three methods. Another 1,102 are direct answers. The remaining 2,204 are model calls. For both model methods, a hold, malformed reply or disagreement ends the attempt. An unchecked literal replay estimates how many wrong answers a caller could release without comparing with the original result.

The [components table](job-components.csv) partitions eligible attempts by result type. For SmolLM2 in the first sample, ID lookups represented 64 of 1,102 eligible attempts and accounted for 1,404 of 1,572 saved tokens. The 89.3% in the [share chart](job-ids.png) is a share of savings. The overall reduction was 3.06%.\n\nThe [method table](job-replies.csv) has an aggregate `available` group plus a breakdown by result type. Do not add them together. The [paired changes](job-changes.csv) show the primary answerable group and the jointly correct subset. Their timing intervals resample all questions in the same workflow together. For the synthetic study the [error table](reply-errors.csv) separates a false absence, an invented match, a different ID and unnecessary holds by task family. Counts of distinct missed lookups deduplicate both orders.

## A choice made before testing

The [committed plans](https://github.com/dmoliveira/glyphwire/commit/fff1c6a) select the status word for Qwen and the exact letter for SmolLM2. The 64 earlier probes per format come from the original 1,000 tasks. The selection rule was developed retrospectively. For each model it uses 128 measured development calls. They are included in [screening costs](screening.csv) and excluded from the 4,800 prospective records. They are not new calls to add to the observation archive. A deployment without prior data would pay for them.

Use the same local server and pinned model as above. These commands validate the saved selection using the original archived evidence. They do not choose a new prompt from the prospective data. `--prepare` is only for a new study with no committed plan. A different client, model file or llama.cpp build cannot claim the same calibration.

```sh
export PORT=18879
model=smol
python -m bench.profile_replies --model "$model" --run "runs/local-profile-$model"
python -m bench.profile_replies --model "$model" --input "runs/local-profile-$model" --write --pairs runs/pairs
python scripts/evaluate_efficiency.py --input "runs/pairs/$model-profile.json" --strict-tasks --compact --by-order
```

There are 600 new lookups per model, evenly split between verified answers and absences. Every lookup runs twice with all four live methods. An offline replay also checks copies. A correct reply gained on one question does not cancel a lost answer on another. We did not switch a hold to a different method. A strict latency or accuracy regression produces a failing exit code in the last command.

## Transfer to other workflows

We fixed [new repositories and rules](https://github.com/dmoliveira/glyphwire/commit/0c9eb27) and [the implementation](https://github.com/dmoliveira/glyphwire/commit/0b5eaed) before collecting the corresponding model replies. We retained the short literal and direct controls and changed the candidate to the preselected method for each model. The second sample changes the data as well as the candidate prompt. Only compare methods within each population.

```sh
python -m bench.job_run --smoke --transfer
python -m bench.job_run --transfer --model "$model" --out "runs/local-transfer-$model"
python -m bench.job_report --transfer --model "$model" --input "runs/local-transfer-$model" --write --pairs runs/pairs
python scripts/evaluate_efficiency.py --input "runs/pairs/$model-transfer.json" --strict-tasks --compact --by-order
```

Each model contributes 3,600 observations in the transfer study. Ambiguous IDs (35) and four attempts with no jobs (40 questions) account for 450 pre-generation holds across the two passes and three paths. The remaining 525 eligible requests provide 1,050 direct answers and 2,100 model turns. We cluster those paired intervals by the 56 workflows with eligible questions. A zero-coverage comparison can pass a narrow no-loss check when the baseline also answered nothing. It cannot support a recommendation. With no jointly correct answers, the corresponding time interval and percentage are left blank.

Across both models the five archives per model contain 47,600 observations in total. This count includes direct displays, previous-case repetitions and required holds. It is neither a count of new questions nor a count of model turns. All comparisons use uncached model tokens. No private agent reasoning is measured.

### Inspect run order

The [order table](timing-order.csv) is a descriptive check added after noticing load variation on the shared machine. For each comparison, the baseline-first and candidate-first groups partition the same observations as the first and second passes. Do not sum the two partitions. Total savings compare elapsed totals. Median savings use the middle paired time difference. A negative value means slower. All slow observations and accuracy failures remain in the table. Each group also reports lost and recovered answers and additional turns. The analysis recomputes the primary totals and verifies the opposite order for every lookup.

## Check the clients and report

See [client installation and test conditions](../delivery.md). Install the matching executables on PATH before a fresh probe. The versions, provider request counts and transport checks are in [client-checks.csv](client-checks.csv). Local scripted provider responses force a read and a fixed final response. The probes check exactly what reached the provider, including extra request blocks. They do not ask hosted models to choose a tool or authorize a change.

```sh
python -m bench.binding_delivery --cli "$PWD/.venv/bin/glyphwire" --out runs/ci-clients.jsonl codex claude dsh gemini opencode copilot copilot-only
python -m bench.binding_delivery --out runs/ci-clients.jsonl
```

A partial selection such as `codex` is useful for a development check. The second command requires the full set. A repeat with the same output skips validated combinations. Use a new filename for a new experiment. Versions can change and a provider may issue extra requests.

### Separate list checks in real clients

The [additional 21 checks](../../results/accuracy/list-clients.jsonl) used the same seven configurations and three new inputs. The first asks for two IDs supplied in reverse order and expects `[501,502]`. The second expects `[]` on a complete page. The third removes one job and adjusts the page count after the producer issues a reference. The client must receive `defer / inventory`. The provider checks that each exact reply appears once and that neither the original request nor a marker in the input appears. These are separate from the 70 original checks and use no model inference.

```sh
python -m bench.binding_delivery --lists
python -m bench.binding_delivery --lists --cli "$PWD/.venv/bin/glyphwire" --out runs/ci-lists.jsonl codex claude dsh gemini opencode copilot copilot-only
python -m bench.binding_delivery --lists --out runs/ci-lists.jsonl
```

All 21 combinations completed on the recorded run. A separate development run encountered an `OSError` on the first Codex multi-ID check. The retry passed. The exception detail was unavailable, so its cause remains unknown. Successful delivery does not establish what a hosted model will do with that result.

### Discovery in additional CLIs

The installed Muse Code 1.5.5 and Antigravity 1.6.4 CLIs listed the pinned workflow server as enabled in disposable homes. The installed `cursor-agent` identified itself as Grok 2.0.21 (unified) and enumerated `verified_read`. These three checks cover registration or tool discovery only. We have no corresponding desktop UI or model result. Run a subset if you have only some of these CLIs installed.

```sh
python scripts/check-clients.py --jobs --cli "$PWD/.venv/bin/glyphwire" muse antigravity cursor
```

### Browser and package checks

For browser tests, use the repository root, Node.js and the activated Python environment. The interactive report embeds the data and [D3 Array](https://github.com/d3/d3-array). Viewing a downloaded copy works offline with JavaScript enabled. The client and browser tools below are development dependencies only.

```sh
npm install --prefix .local/report-tools --no-audit --no-fund @modelcontextprotocol/sdk@1.32.3 playwright@1.66.1
export NODE_PATH="$PWD/.local/report-tools/node_modules"
.local/report-tools/node_modules/.bin/playwright install chromium firefox webkit
node scripts/check-read-sdk.cjs "$PWD/.venv/bin/glyphwire"
python scripts/package-release.py --installers-only
python scripts/check-bound-install.py --shell both
python -m bench.accuracy_page --check
node scripts/check-accuracy.cjs
BROWSER=firefox node scripts/check-accuracy.cjs
BROWSER=webkit node scripts/check-accuracy.cjs
```

The shell checker reads all three binding examples for each of 15 selections and four installation methods from the local install page. It only executes independently specified commands after comparing the two. It needs Bash and zsh for the full matrix. Use `--shell bash` to exercise one shell. To rebuild the share assets in a working copy, run `python -m bench.accuracy_page` followed by `node scripts/render-accuracy.cjs`. The script generates the cover, job ID chart, 12 PDF slides and post draft locally. To regenerate just the text without a browser, use `node scripts/render-accuracy.cjs --post-only`. Neither command posts anything. Charts and CSV files should be byte-reproducible on the tested interpreter. Browser rendering, installed fonts and PDF timestamps can affect the share files.
