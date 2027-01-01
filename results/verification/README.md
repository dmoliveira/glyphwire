# 15 · Which answers need a second opinion?

[Offline dashboard](index.html) · [Share card](card.png) · [15-study PDF](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Protocol](PROTOCOL.md)

**Selective verification caught all four observed errors while keeping four more correct answers than full verification.** It saved 18.6% of tokens against full verification, below our 20% target. It cost 62.9% more than one pass. The rule stays experimental.

## The task

Hide the first keyword in a Python call that has multiple legal choices. Show a model the call site, expression, remaining keywords, options and any local hint from [Study 14](../shared-evidence/). Grade against the original source. Both GPT-6 Luna and GPT-6.1 Terra saw the same 97 sites across eight batches. We counted 194 decisions, with 16 distinct sites new to live evaluation. This measures exact label recovery. It does not establish whether a code edit works.

We froze the [policy](../../bench/verification/study.py) before inference. If a prediction equals a bare name or final attribute, as in `color=ctx.color`, selective verification accepts it. Other predictions go to the opposite model in one blind request per batch. Only agreements survive. No policy fills a model abstention. Defer stops after the name check. Full asks both models about every site.

## Main comparison

| Policy | Correct | Wrong | Review | Precision among answers | Requests | Tokens | Sequential seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single | 178 | 4 | 12 | 97.8% | 16 | 12,455 | 105.5 |
| Defer | 87 | 0 | 107 | 100% | 16 | 12,455 | 105.6 |
| Selective | 174 | 0 | 20 | 100% | 32 | 20,283 | 208.3 |
| Full | 170 | 0 | 24 | 100% | 32 | 24,910 | 211.0 |

The [32 measured requests](trials.jsonl) used 20,283 tokens. We reused the same first responses in all four workflows, charging every request each workflow would need. Full reuses the two full responses in both primary directions. The rows overlap and should never be summed as a bill. Token counts include input and output. Time adds measured request durations, including rendering, fresh threads and validation, plus routing when applicable. Shared discovery, server startup and manual review are excluded.

Selective checked 95 of 182 predictions. Every batch still needed a second request. Compared with single, 14 of 16 model–batch pairs used an extra turn at equal or better whole-batch accuracy. Two previously perfect batches lost that status. Compared with full, selective was faster in 10 of 16 pairs, but the 95% bootstrap interval for time saved spanned −9.35% to +9.71% across eight batch clusters. Luna as primary got slower. **No reliable speedup.**

| Subset | Single correct / wrong | Selective correct / wrong | Full correct / wrong |
|---|---:|---:|---:|
| Luna primary | 88 / 4 | 85 / 0 | 85 / 0 |
| Terra primary | 90 / 0 | 89 / 0 | 85 / 0 |
| Earlier sites, both models | 152 / 4 | 149 / 0 | 146 / 0 |
| Sphinx and Textual, both models | 26 / 0 | 25 / 0 | 24 / 0 |

All four mistakes came from Luna on earlier sites. Twice it selected `ns` for `_f` where the source used `attrs`. It also chose `validator` instead of `converter` and `color` instead of `err`. On new sites selective lost one correct answer without preventing an error. Terra alone made zero observed mistakes and kept more correct answers than either verification policy with Terra as primary. Picking the winner after seeing the results risks overstating its reliability.

## Can syntax do the work?

The [offline rule](control.json) picked the matching legal keyword directly on 44 of 97 sites, all correct. It deferred 53. In a separate [Python 3.12.16 standard library scan](stdlib.json) it recovered 18 of 118 ambiguous calls, all correct, and deferred 100. Coverage fell from 45.4% to 15.3%. Matching syntax cannot prove intent. For example, `copy(destination=source)` can use a variable whose name is also another legal keyword.

### Matching names before inference

We froze an [exploratory follow-up](../../bench/verification/residual.py) after examining the name control. We filled 44 legal matches locally and sent only the other 53 sites to each model, retaining IDs and original hints. This used [16 fresh requests](residual.jsonl). Across the main study and follow-up we made 48 requests consuming 28,570 tokens.

| Primary | Tokens before → after | Correct | Wrong | Review |
|---|---:|---:|---:|---:|
| Luna | 6,595 → 4,434 | 88 → 89 | 4 → 2 | 5 → 6 |
| Terra | 5,860 → 3,853 | 90 → 92 | 0 → 0 | 7 → 5 |
| Both | 12,455 → 8,287 | 178 → 181 | 4 → 2 | 12 → 11 |

**33.5% fewer tokens at the same request count.** Across 16 pairs, 10 ran faster. Summed time fell from 105.5 to 92.8 seconds. The 95% batch bootstrap interval for savings spans −5.27% to +26.57%. The follow-up ran later, so service conditions and sampling may also explain differences. No speed claim.

The [ten changed predictions](followup.json) explain why the result fails the reliability test. Luna changed a correct Pydantic answer to a wrong one and dropped a correct Sphinx answer. Another error in attrs changed from one wrong keyword to another. The report counts both changed wrong labels as introduced, with one newly incorrect site. On the new subset 26 correct answers stayed 26 in aggregate, with a Textual gain masking the Sphinx loss. The model received a smaller batch even at sites where the evidence itself was unchanged.

### Combining both ideas

The most promising result came from a [post hoc replay](agreement.json). We counted each source site once. Both models handled every site under full agreement. In the alternative, the host filled 44 name matches once, then requested both models only for the 53 remaining sites. Missing or conflicting predictions went to review.

| Workflow, 97 sites | Correct | Wrong | Review | Requests | Tokens |
|---|---:|---:|---:|---:|---:|
| Full agreement | 85 | 0 | 12 | 16 | 12,455 |
| Names first, then agreement | 88 | 0 | 9 | 16 | 8,287 |

All 85 correct answers survived. The three additional keywords were `err` in Click, `shell` in Typer and `hover` in Textual. On the 16 newer sites, correct answers rose from 12 to 13. No extra calls were necessary to compute this comparison. Earlier totals counted both primary directions, so the full agreement row here has half the cost and half the decisions.

**Keep this experimental.** The host and both models could agree on a wrong label. We selected this combination after seeing results. Terra alone on the smaller batches kept 92 correct answers with zero observed errors for 3,853 tokens. An independent comparison should pin both policies, include calls whose values misleadingly match another legal keyword, alternate order and count regressions per site before making a deployment decision.

## Reproduce

Follow the [Study 13 setup](../discovery/#reproduce) through the archive scan to rebuild `runs/discovery/raw.json`. Use Python 3.12 and run these commands from the repository root. The scanner verifies the [additional wheel hashes](../../bench/shared_evidence/pins.json). Replay reads the checked-in model replies and needs no account.

```sh
python3 -m pip download --only-binary=:all: --no-deps -d runs/dispatch sphinx==8.2.3 textual==3.3.0
mkdir -p runs/verification
.venv/bin/python -m unittest discover -s tests -p test_selective_verification.py
.venv/bin/python -m bench.verification.report > runs/verification/replay.json
cmp runs/verification/replay.json results/verification/summary.json
.venv/bin/python -m bench.verification.followup > runs/verification/followup.json
cmp runs/verification/followup.json results/verification/followup.json
.venv/bin/python -m bench.verification.agreement > runs/verification/agreement.json
cmp runs/verification/agreement.json results/verification/agreement.json
.venv/bin/python -m bench.verification.control > runs/verification/control.json
cmp runs/verification/control.json results/verification/control.json
.venv/bin/python -m bench.verification.stdlib > runs/verification/stdlib.json
.venv/bin/python -m bench.verification.publish
```

The [standard library scan](stdlib.json) varies with the interpreter installation. Compare archive hashes before comparing counts. The scanner uses top-level Python source modules named in `sys.stdlib_module_names` and excludes subpackages. To export the card and PDF with Playwright and Chromium available, run `node bench/contracts/export.cjs verification`.

Optional live runs consume quota. They require a signed-in Codex CLI with access to both models. The original run used version 0.180.0. A new filename starts a fresh schedule. Existing files resume after complete primary and verifier pairs.

```sh
.venv/bin/python -m bench.verification.study runs/verification/new.jsonl
.venv/bin/python -m bench.verification.report runs/verification/new.jsonl
.venv/bin/python -m bench.verification.residual runs/verification/new-residual.jsonl
.venv/bin/python -m bench.verification.followup --baseline runs/verification/new.jsonl --residual runs/verification/new-residual.jsonl
```

![Selective checks compared with a single pass and full verification](card.png)
