# Study 23 · Who should choose the file?

**When the host guessed wrong, agents recovered the right file 12 times out of 12. Recovery cost 12.9% more tokens than letting them ask from the start.** When the example clearly named the function, sending it up front saved 27.9% across six comparisons. Both workflows solved all six.

[Offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/b9909d5445124b7599e93fdc112dd2fe57717c98/results/routing23/glyphwire-23.zip) · [All 23 studies](glyphwire-studies.pdf) · [Share card](card.pdf) · [LinkedIn draft](linkedin.txt) · [Run locally](REPRODUCE.md)

[![Three file selection policies compared across 24 paired repairs](card.png)](card.pdf)

Extract the ZIP and open index.html. Filter by model and routing outcome, then inspect the prompt, reads, edit, checks and token counts for each job.

## When does a guess pay off?

[Study 22](../workflow22/) found savings when the correct module was known. This time we presented a menu of three files, each with a function name. Only one function needed repair. Both models could request any combination of excerpts. Every call, repeated input and failed answer counts. We reused [12 historical bugs](../fallback/) from six projects, with one pair of fresh sessions per bug on each model. The menu deliberately contains the target and two related alternatives. This is a bounded selection test. Finding files in an entire repository remains open.

| Policy | Passed | Calls | Turns | Input | Output | Total tokens | Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Demand | 21/24 | 25 | 49 | 26,711 | 2,254 | 28,965 | 137.6 s |
| Eager | 22/24 | 14 | 38 | 24,124 | 2,094 | 26,218 | 120.7 s |
| Selective replay | 21/24 | 20 | 44 | 24,880 | 2,073 | 26,953 | 129.3 s |

**Demand** waits for the agent to ask. **Eager** sends the top lexical match immediately, keeping the read tool available. **Selective** chooses Eager only for a unique top score with a literal callable match. It reuses six Eager sessions and 18 Demand sessions. We [specified this rule before inference](https://github.com/dmoliveira/glyphwire/commit/fe6655ddbadf4c2506f3aed96de71352ade31e74). There were 48 live sessions in this comparison. None reported cached input.

| Top guess | Pairs | Demand → Eager passes | Demand → Eager tokens | Token change |
|---|---:|---:|---:|---:|
| Literal match, correct | 6 | 6 → 6 | 7,202 → 5,190 | −27.9% |
| Weaker match, correct | 6 | 6 → 5 | 8,918 → 6,526 | −26.8% |
| Weaker match, wrong | 12 | 9 → 11 | 12,845 → 14,502 | +12.9% |

Only three different bugs supplied the six literal matches. All three were in two projects. Repeated runs across models share the same routing decision. A miss always led to a read of the right file. A correct guess did not guarantee a saved turn. Terra requested the already supplied intersection function twice.

| Model | Demand passed | Eager passed | Selective passed | Eager savings | Selective savings |
|---|---:|---:|---:|---:|---:|
| GPT-6 Luna | 9/12 | 10/12 | 9/12 | 11.3% | 9.0% |
| GPT-6.1 Terra | 12/12 | 12/12 | 12/12 | 7.7% | 4.9% |

Eager gained Luna's slice and stride repairs but lost boundary. The slice and boundary failures addressed hidden lines, so the checker rejected them. Stride failed its example. Both Luna rounding patches failed behavior checks, including one that passed the example but broke controls. These single samples cannot attribute individual changes to the prompt.

**Keep the current defaults.** Eager saved 9.5% and dropped a passing case. Selective preserved every pass but saved 6.9%, below the [10% criterion](PROTOCOL.md). Eager reduced tokens on just 12 of 24 pairs. Selective reduced them on five, increased them on one and reused the baseline on 18. No comparison took extra turns on a pair with equal or better accuracy.

## Two edits in one project

We found three real bugs coexisting in a single pydash revision. We formed all three two-bug combinations and asked each model to fix both together. The other function had to retain its previous behavior. Five control runs matched all 29 expected observations each. These constructed issue pairs share one snapshot and are separate from the primary study.

| Live policy | Passed | Calls | Repeated excerpts | Tokens | Cached input included | Time |
|---|---:|---:|---:|---:|---:|---:|
| Demand | 5/6 | 8 | 1 | 12,036 | 1,028 | 51.8 s |
| Selective | 4/6 | 7 | 5 | 13,454 | 1,028 | 49.1 s |
| Bundle, later follow-up | 4/6 | 0 | 0 | 8,288 | 0 | 36.7 s |

Partial delivery cost 18.4% more across four pairs. Selective cost 11.8% more overall. It gained one Luna repair and lost two. One read asked for nonexistent IDs. The tool returned a format hint and we counted that call. In a [later follow-up](JOINT.md), we sent all three excerpts and removed the tool. Bundle used fewer tokens in all six comparisons, saving **31.1%** overall, but lost Terra's intersection and truncation repair. The interface and amount of context changed together.

### One character changed the verdict

Two failed replies on that same issue pair contained a complete JSON array followed by one extra character. Luna appended a backslash under Selective. Terra appended a closing bracket under Bundle. In a [post hoc diagnostic](diagnostic.json), we isolated the first array and applied the unchanged edits inside a fresh guest. **Both passed 29/29 checks.** This was a selected replay of two failures. We retained the original scores and strict parser. The next test should constrain the response to one array during generation and check it on new tasks, including deliberately invalid outputs.

## How uncertain are the savings?

We enumerated all 46,656 ordered bootstrap samples of six projects with replacement, keeping both models and all tasks together. Positive numbers mean savings. The 95% percentile ranges describe these selected projects.

| Comparison with Demand | Token savings | Time savings |
|---|---:|---:|
| Eager | 9.5% (−4.4 to 18.3%) | 12.3% (−1.5 to 20.2%) |
| Selective replay | 6.9% (0 to 10.1%) | 6.0% (0 to 8.5%) |

Leaving out one project at a time gave 7.2–12.5% token savings for Eager and 5.1–8.2% for Selective. Elapsed time covers the session through the response, excluding startup, source indexing and grading. The host was busy and some runs overlapped. These results cannot establish general speed or reliability, or show how a model represents private reasoning. The 18 two-file sessions have no independent project replication.

[Code](../../bench/routing23/) · [Matched comparisons and flags](summary.json) · [Pinned revisions](../fallback/pins.json) · [Upstream licenses](../fallback/licenses/) · [Verification](REPRODUCE.md)
