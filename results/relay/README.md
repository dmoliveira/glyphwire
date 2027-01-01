# 17 · What should a coding agent read and write?

[Interactive dashboard](index.html) · [All 17 study cards](glyphwire-studies.pdf) · [Share graphic](card.png) · [LinkedIn draft](linkedin.txt) · [Protocol specification](SPEC.md)

**Giving the model a smaller job saved more than abbreviating its answer.** On 12 CI selection tasks per model, keeping the members of each group in the host and returning group names saved 13.7% of model tokens. One-letter keys saved 12.7%. Every letter reply fit into a single visible token, yet the complete exchanges with letters cost 124 tokens more than the ones with words.

[Try the demo](#try-it-locally) · [What went into each turn](#1-what-the-model-reads) · [Short replies](#2-what-the-model-writes) · [New projects](#3-new-projects) · [Two agents](#4-two-agents) · [Transport](#5-what-the-tools-exchange) · [Reproduce](REPRODUCE.md)

## Try it locally

From the research checkout, use Python 3.12. These commands require no account or model downloads.

```sh
python3 -m bench.relay
python3 -m bench.relay --format letters --reply B
python3 -m bench.relay.verify
```

The default example uses a [public ESLint run](https://github.com/eslint/eslint/actions/runs/52592260982). The question asks for jobs in the least frequent conclusion, including ties. The host keeps the original IDs.

| Tool gives the model | Recorded Luna reply | Host resolves |
|---|---|---|
| Nine row positions grouped by state | `[1,9]` | Two job IDs |
| `[["failure",1],["success",7],["skipped",1]]` | `["failure","skipped"]` | The same two IDs |
| The same groups labelled A, B and C | `AC` | The same two IDs |

B is legal syntax but refers to the seven successes. The second command demonstrates how the optional guard withholds that answer. The live trials score the original model replies without correcting them. The guard works only when an independently trusted typed rule and a complete snapshot are available. Under those conditions, the host can answer directly with zero model tokens.

## 1. What the model reads

The [primary protocol](PROTOCOL.md) varied the tool result. Each model had to return a sorted list of positions for a requested status. All three formats kept all rows. The default format stored the most frequent state once and listed exceptions with their positions. Each path required one tool call and two model requests per task.

| Tool output | Exact | Input | Output | Total tokens | Total seconds | p50 / p95 seconds |
|---|---:|---:|---:|---:|---:|---:|
| Explicit row and conclusion | 24/24 | 12,600 | 712 | 13,312 | 112.07 | 4.24 / 6.76 |
| Groups by state | 24/24 | 10,990 | 712 | 11,702 | 120.96 | 4.86 / 6.71 |
| Default with exceptions | 24/24 | 10,534 | 748 | **11,282** | 112.83 | 4.49 / 7.22 |

Defaults saved **15.2%** against explicit rows and **3.6%** against groups. The text of the tool results alone fell 70.6% on o200k_base, from 1,464 to 431 tokens across 12 inputs. Repeated instructions, tool definitions and generated output stayed in the model budget. Time savings against explicit rows had a 95% paired bootstrap interval of −12.9% to +10.4%. Both compressed paths used an extra pair of host messages for a cold dictionary lookup on every tool call. Neither added model turns.

[Live observations](trials.jsonl) · [Per-model and per-task totals](summary.json)

## 2. What the model writes

We used [12 other snapshots](REFERENCES.md). Questions included ties, thresholds, complements and empty selections. A request for the least frequent state depends on group counts. It does not need individual row numbers until the result is expanded. The row path included member positions alongside the counts. The other paths left member positions in the host. This changes both the model input and the requested reply.

| Reply | Exact | Input | Output | Total tokens | Total seconds | p50 / p95 seconds |
|---|---:|---:|---:|---:|---:|---:|
| Sorted row positions | 24/24 | 11,264 | 1,089 | 12,353 | 108.56 | 4.28 / 6.05 |
| Group names | 24/24 | 10,028 | 629 | **10,657** | 101.37 | 4.11 / 5.76 |
| Letter keys | 24/24 | 10,132 | 649 | 10,781 | 98.74 | 3.79 / 5.41 |

Letter keys reduced visible replies from 100 to 24 tokens under o200k_base. They also added 152 tokens to the tool results. The shorter question removed 24 tokens per set of 24 sessions, and question text appeared in both model requests. Measured input rose by 104 tokens and reported output by 20. Visible text counts and provider usage overlap and must be kept separate. Individual trial timing also varied. The 95% time savings interval was −2.5% to +15.3% for names versus row lists and −6.2% to +20.5% for letters versus row lists.

| Model | Row positions | Group names | Letter keys |
|---|---:|---:|---:|
| GPT-6 Luna | 6,215 | **5,361** | 5,470 |
| GPT-6.1 Terra | 6,138 | **5,296** | 5,311 |

Both short forms were exact on all 290 requested positions across the two models. This does not imply that names beat letters on every workload. The name advantage over letters was small, especially on Terra. Use a full row representation for questions about individual jobs, positions, ordering or exceptions inside a group.

[Original replies](references.jsonl) · [Results](output.json) · [Visible string counts and measured usage](breakdown.json)

## 3. New projects

After the historical comparison we [froze a rule](TRANSFER.md) before collecting 60 more public attempts across [Ruff](https://github.com/astral-sh/ruff/actions), [Django](https://github.com/django/django/actions) and [NumPy](https://github.com/numpy/numpy/actions). If at least nine jobs share one conclusion, use the default and exceptions. Otherwise group by state. This rule counts occurrences once and needs no tokenizer.

| Tool text only, o200k_base | Jobs | Explicit | Groups | Defaults | Rule |
|---|---:|---:|---:|---:|---:|
| Ruff | 248 | 1,457 | 663 | 639 | 415 |
| Django | 56 | 421 | 279 | 503 | 275 |
| NumPy | 42 | 372 | 236 | 504 | 236 |
| Total | 346 | 2,250 | 1,178 | 1,646 | **926** |

Defaults were selected six times. The rule saved 58.8% against row pairs and 21.4% against groups. On cl100k_base the corresponding counts were 2,250, 1,178 and 920. Fourteen empty attempts stayed in the offline totals. No page was held for malformed data.

The [live replication](replication.jsonl) took the first supported nonempty example in each repository and stratum. NumPy had no nonempty failure attempt in the sample. Five snapshots qualified. Three questions expected empty lists. The other two expected 22 and ten positions. Each model handled every task in both formats.

| Live view | Exact | Input | Output | Total | Total seconds |
|---|---:|---:|---:|---:|---:|
| Explicit | 10/10 | 4,788 | 323 | 5,111 | 33.58 |
| Rule | 10/10 | 4,320 | 342 | **4,662** | 32.60 |

**8.8% fewer total model tokens** with zero extra model requests. The 95% time interval spanned −15.8% to +15.2%. Most savings came from the two larger snapshots. The 60-page offline and five-page live percentages use different samples and cost boundaries. Avoid extrapolating either to a whole coding session.

[Public numeric records](fresh.jsonl) · [Transfer sweep](transfer.json) · [Live results](validation.json)

## 4. Two agents

**When the receiver needed counts, sending counts saved 14.0% across both stages.** We [froze the receiver task](HANDOFF.md) after the sender trial. The host checked each recorded selection against the source and sent either one status per selected job or a histogram of the chosen groups. Terra consumed Luna's selections and Luna consumed Terra's. The receiver had to return the number selected, the count without success and the highest-priority non-success status.

| Both stages | Correct | Sender tokens | Receiver tokens | Total | Model requests | Sequential seconds |
|---|---:|---:|---:|---:|---:|---:|
| Row selection → per-job list | 23/24 | 12,353 | 3,660 | 16,013 | 72 | 204.53 |
| Named groups → counts by status | **24/24** | 10,657 | 3,121 | **13,778** | 72 | 189.99 |

The compact path preserved all 23 correct outcomes and recovered one count. On a pytest snapshot, Luna received 31 success entries from Terra's validated selection and returned `[30,0,"none"]`. Given the count instead, it returned `[31,0,"none"]`. A single correction cannot establish a lower population error rate.

| Sender → receiver | Full tokens | Compact tokens | Exact before → after |
|---|---:|---:|---:|
| Luna → Terra | 7,996 | 6,899 | 12 → 12 |
| Terra → Luna | 8,017 | 6,879 | 11 → 12 |

**Timing remains inconclusive.** The combined time fell 7.1%. The original 4,000-draw paired bootstrap narrowly cleared zero, with a lower bound of 0.106%. A second seed with 100,000 draws yielded −0.13% to +14.59%. Eight of 12 leave-one-question-out intervals included zero. A two-sided question-level sign-flip check gave p = 0.112. These are [sensitivity checks](sensitivity.json). They explain why the frozen timing flag in the data can be true while we decline to claim a reliable speedup.

The costs above charge each sender and receiver once. These are reconstructed sequential workflows using 48 previously scored producers and 48 fresh recipient calls, with host validation and formatting included. Both sides shared one authorized host. We did not run a distributed network service or send model-generated commands. The aggregation intentionally removes job order and identity after checking membership. That is valid only for this receiver question. If both rules are already typed, a host can compute both stages directly.

[Receiver observations](consumers.jsonl) · [Combined results](chain.json) · [Two-agent share card](handoff.png)

## 5. What the tools exchange

The [protocol](SPEC.md) transfers a vector of **known** labels between trusted hosts with the same ordered inventory. The agent sees a normal task-specific rendering after decoding. Transport and model counts belong to separate channels. Never add tokenized transport frames to provider usage as though both were model calls.

| Application frames across 180 CI snapshots | o200k_base | cl100k_base | UTF-8 bytes | Messages |
|---|---:|---:|---:|---:|
| Self-contained label array | 8,081 | 7,984 | 27,004 | 180 |
| Groups by label | 8,431 | 8,257 | 13,714 | 180 |
| Default with exceptions | 5,105 | 5,099 | 9,386 | 180 |
| Fixed digits, dictionary reset every 60 | 5,215 | 5,212 | 9,874 | 186 |
| Mixed radix, reset every page | 14,921 | 14,741 | 30,803 | 540 |
| Mixed radix, reset every 4 | 7,160 | 7,115 | 13,649 | 270 |
| Mixed radix, reset every 16 | 5,262 | 5,250 | 9,462 | 204 |
| Mixed radix, reset every 60 | 4,743 | 4,740 | **8,314** | 186 |
| Embedded local palette | 4,800 | 4,626 | 9,114 | 180 |
| One-message selector | **4,580** | **4,514** | 8,824 | 180 |

A cold dictionary increased o200k tokens by **84.6%**. Reusing it for 60 pages saved **41.3%** across the three archives combined. A missing dictionary needs a request and response. The exploratory one-message selector priced complete label, group, default and local-palette frames under both tokenizers. It chose the highest minimum saving and kept labels on a tie with labels. It used labels 86 times, defaults 46 times and palettes 48 times. Its 43.3% reduction compares with **equally framed** labels. Bare labels without the checks would take only 4,523 o200k tokens, 57 fewer than the selector. A reliable envelope has a real cost.

The [Study 16](../name-transfer/) keyword payload went from 128 to 10 o200k tokens **without** framing or dictionary delivery. With those costs included, the first use took 790 tokens for mixed radix against 227 for framed labels. Reusing each of five dictionaries crossed over at seven uses on both tokenizers. This is a simulation using the same known labels, not seven fresh model runs.

### Can we avoid runtime tokenization?

On the fresh archive we sent labels for at most two jobs and otherwise used an embedded palette. This is a separate transport rule from the nine-job presentation rule.

| Fresh transport | o200k_base | cl100k_base | Bytes | Median CPU per snapshot |
|---|---:|---:|---:|---:|
| Labels | 2,025 | 2,011 | 5,318 | 39 μs |
| Local palette | 1,567 | 1,521 | 2,847 | 50 μs |
| Tokenizer selector | 1,440 | 1,415 | 2,616 | 233 μs |
| Two-job threshold | 1,441 | 1,412 | 2,621 | 42 μs |

The simple threshold used just one more o200k token across 60 pages than the tokenizer selector. The threshold saved three cl100k tokens against the tokenizer selector because the latter optimizes the smaller gain across both encodings. The [local microbenchmark](timing.json) rotated four paths through 12 rounds, 720 observations each, warming tokenizer tables and clearing price caches between blocks. It excludes network and model inference. Scheduling varied substantially, so these are descriptive CPU costs on this host.

[Complete frame and text measurements](transport.json) · [Local timing code](../../bench/relay/timing.py)

## 6. What passed, and what can still fail

- **Transport.** [22 fault categories × 180 snapshots](checks.json) produced 3,960 rejections without advancing state. Cold lookup, reuse, eviction and a revision change recovered all 720 valid transfers. Across six encodings, 428 exhaustively enumerated vectors and 512 seeded cases produced 5,640 exact round trips.
- **Wrong source.** The sender supplied a different valid label on each of the 168 nonempty historical pages. All 168 wrong inputs survived intact. A checksum cannot certify meaning.
- **Typed guard.** On 1,620 questions across 180 pages, [enumerating all subsets of complete groups](guard.json) accepted 4,860 correct proposals and blocked 7,830 wrong ones. All 12,690 attempted reuses were blocked. This guard requires an independent typed predicate. Do not apply it to arbitrary language.
- **Scope.** The results cover read-only CI snapshots. A histogram cannot recover individual identity, evidence order or job-level exceptions. Results do not establish a universal agent grammar, lower hidden reasoning cost, safe autonomous edits or faster end-to-end software development.

## Method and related work

We ran **212 physical Codex sessions**. The first three experiments used 164 isolated read-only sessions with one tool invocation and two model requests each. The extension added 48 tool-free recipient sessions. Counting those senders just once, the 376 model requests consumed 86,641 tokens. Input and output totals use CLI counters including the tool interaction. Time includes thread creation and model service latency. It excludes common archive loading and server startup. The original session controller used low reasoning effort, no model fallback and no retries based on answer quality. The [matched evaluator](../../scripts/evaluate_efficiency.py) checks extra turns at equal or higher accuracy. Time intervals resample questions, keeping both model directions together.

Historical and fresh archives contain 240 snapshots with 2,470 jobs. Live tasks use 29 distinct snapshots. Several paths, directions and questions share data. These are paired observations, not 212 independent draws from all possible coding tasks. The follow-ups are exploratory and do not establish superiority over other agent products.

Kutschka and Geiger's [Notation Matters](https://arxiv.org/abs/2605.29676) separates the cost of understanding compressed inputs from the risk of generating compressed outputs. We followed that evaluation distinction and retained ordinary function calls. The integer transfer builds on [mixed-radix positional representation](https://web.ece.ucsb.edu/~parhami/pubs_folder/parh00-text-arith-im-v2-w02.pdf#page=52) and our preceding [name-transfer experiment](../name-transfer/). We did not benchmark TOON, TRON, RTK or Caveman in this study.

![Comparison of agent reply formats](card.png)
