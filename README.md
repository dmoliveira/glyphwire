[![Glyphwire. A smaller vocabulary for AI agents.](docs/assets/banner.png)](https://dmoliveira.github.io/glyphwire/)

[![Release](https://img.shields.io/github/v/release/dmoliveira/glyphwire?color=106954&label=release)](https://github.com/dmoliveira/glyphwire/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-276663)](https://dmoliveira.github.io/glyphwire/install/)
[![MIT license](https://img.shields.io/badge/license-MIT-276663)](LICENSE)
[![Interactive results](https://img.shields.io/badge/benchmarks-interactive-476520)](https://dmoliveira.github.io/glyphwire/)
[![Accuracy study](https://img.shields.io/badge/CI_jobs-1%2C609-145148)](https://dmoliveira.github.io/glyphwire/accuracy/#jobs)
[![Support via Stripe](https://img.shields.io/badge/Support-Stripe-6157df)](https://buy.stripe.com/8x200i8bSgVe3Vl3g8bfO00)

# Glyphwire

Glyphwire helps coding agents use fewer tokens on **checked, read-only tasks**. Give the model a small menu, for example `RB` for “Read file B”. When a trusted tool has already answered a specific question, the application can display the result directly.

**[Explore the new study](https://dmoliveira.github.io/glyphwire/accuracy/)** · [Install for your agent](https://dmoliveira.github.io/glyphwire/install/) · [12 slides](docs/accuracy/glyphwire-accuracy.pdf) · [Share chart](docs/accuracy/job-ids.png) · [LinkedIn draft](docs/accuracy/linkedin.txt) · [Reproduce](docs/accuracy/reproduce.md) · [Release notes](CHANGELOG.md)

## 🧪 Research branch · Which check did the agent mean?

[**Study 29**](results/typed29/) · [Offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/a8f2cb3df9a75100ec45112117a027985bbaf7e3/results/typed29/glyphwire-29.zip) · [Share card](results/typed29/card.png) · [All 29 studies](results/typed29/glyphwire-studies.pdf)

**Local IDs saved 15.7% of total tokens and selected all 36 intended calls in one step.** Numbering only the candidate lines saved 15.6%. The models located type checks in 18 Python functions from six projects.

Sending a variable and type looked cheaper at first. Six clarifications brought the cost 7.5% above the baseline. [See the cost of each retry](results/typed29/#why-the-first-answer-can-be-misleading).

### Earlier study · Can a variable replace a line number?

[**Study 28**](results/guard28/) · [Offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/a37f23c4c6c07d92e36601552aa189a5f55cb184/results/guard28/glyphwire-28.zip) · [Share card](results/guard28/card.png) · [All 28 studies](results/guard28/glyphwire-studies.pdf)

**15.2% fewer total tokens across 24 matched jobs.** On 12 synthetic Python functions with unique type checks, Luna and Terra produced all 24 requested edits with either format. Naming the variable let us omit line numbers from the source. We saw no speedup.

After a deliberate line shift, variable addresses still selected every target. A different valid name could still change the wrong check. [Explore the limits](results/guard28/#what-a-name-cannot-prove).

### Earlier study · Can we skip a turn and still fix the bug?

[**Study 27**](results/recovery27/) · [Offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/d36c11cf56045b83bbc64c199ce7a23e306945b3/results/recovery27/glyphwire-27.zip) · [Share card](results/recovery27/card.png) · [All 27 studies](results/recovery27/glyphwire-studies.pdf)

**41.3% fewer total tokens, with the same 23 of 24 jobs passing.** In a repeat on 12 historical Python bugs with Luna and Terra, the host tested the delivered edit and asked the same model thread for a correction only on local failure. Excluding cache reads, savings were 25.75%. Speed remains uncertain.

Only two jobs needed recovery. On the remaining failure, a manual one-line relocation passed all 17 checks. [See why the original edit missed](results/recovery27/#one-line-off).

### Earlier study · Should the agent repeat the patch?

[**Study 26**](results/receipt26/) · [Offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/c9471a44bea1fca1fa6922662c1a429236c3f43f/results/receipt26/glyphwire-26.zip) · [Share card](results/receipt26/card.png) · [All 26 studies](results/receipt26/glyphwire-studies.pdf)

**Replying `OK` cut output by 13.2% but increased total tokens by 0.8%.** Across 12 historical Python bugs and two models, the short prompt that repeated the tested patch passed all 24 jobs.

In a later run, testing after delivery saved 37.5% of total tokens against that short prompt, or 18.9% excluding cache reads. It lost one repair. Timing conditions differed, and the workflow remains experimental.

### Earlier study · What must a short prompt keep?

[**Study 25**](results/options25/) · [Interactive explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/973a69b0c9e60243d0b1690c7e6d7488281a3516/results/options25/glyphwire-25.zip) · [Share card](results/options25/card.png) · [All 25 studies](results/options25/glyphwire-studies.pdf)

**Shorter patch instructions saved 9.5% of tokens on 14 historical Python defects.** Across 28 matched jobs on GPT-6 Luna and GPT-6.1 Terra, the short version kept all 24 baseline passes and gained one. Elapsed time rose 0.4%.

On a separate synthetic option benchmark, keeping the full rule and shortening the instructions saved 15.5% with 24/24 passes. Omitting the rule left only 8/24. [Try the read-only policy renderer](results/options25/#try-the-policy-renderer).

### Earlier study · Four formats, same score, different bugs

[**Study 24**](results/shape24/) · [Interactive explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/8f15437f94a04185ff23062e24db00f5a2948120/results/shape24/glyphwire-24.zip) · [Share card](results/shape24/card.png) · [All 24 studies](results/shape24/glyphwire-studies.pdf)

**All four edit formats passed 20 of 24 paired jobs.** Adding a JSON response schema to identical instructions increased total tokens by 9.6%. A compact string list saved 12.1% against that schema and 1.4% against a nested array, with one array pass gained and one lost.

Across 128 scored sessions with GPT-6 Luna and GPT-6.1 Terra, the [most persistent failure](results/shape24/#one-missing-rule--8-additional-sessions) involved an option interaction. A short clarification helped on that selected case while another check caught a regression.

### Earlier study · Who should choose the file?

[**Study 23**](results/routing23/) · [Interactive explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/b9909d5445124b7599e93fdc112dd2fe57717c98/results/routing23/glyphwire-23.zip) · [Share card](results/routing23/card.png) · [All 23 studies](results/routing23/glyphwire-studies.pdf)

**Clear matches saved 27.9% of tokens. Wrong guesses cost 12.9% more.** On 12 historical bugs with GPT-6 Luna and GPT-6.1 Terra, a selective replay saved 6.9% overall and kept all 21 baseline passes. The host supplied source in six of the 24 comparisons.

In a separate two-file experiment, sending all three candidate excerpts with no tool saved 31.1% but lost a passing repair. [See how one extra character affected the result](results/routing23/#one-character-changed-the-verdict).

### Earlier study · What should a source tool send back?

[**Study 22**](results/workflow22/) · [Interactive dashboard and evidence](https://github.com/dmoliveira/glyphwire/raw/e8c0347c71c6db3eb16648e42478e172309a39d4/results/workflow22/glyphwire-22.zip) · [All 22 studies](results/workflow22/glyphwire-studies.pdf) · [Results by job](results/workflow22/TABLES.md) · [Share graphic](results/workflow22/card.png) · [LinkedIn draft](results/workflow22/linkedin.txt)

**34.0% fewer tokens across 16 matched repairs.** GPT-6 Luna and GPT-6.1 Terra requested a Python module through a tool and returned a patch. All 48 primary jobs restored the original source on eight seeded regressions. Removing prose saved tokens on every pair. Timing remained inconclusive.

In a separate follow-up, sending a known module directly saved another 31.9% against the matching two-example tool workflow. [Inspect a local file](results/workflow22/REPRODUCE.md#try-the-view-on-your-code) or run `python3 -m bench.workflow22 --job 1 --source` to replay an example. Production defaults are unchanged.

### Earlier study · How much of a patch should an agent write?

[**Study 21**](results/edits/) · [Interactive dashboard and share kit](https://github.com/dmoliveira/glyphwire/raw/c54e9fcabc2e2d73ad6359737dd322740313e3d3/results/edits/glyphwire-21.zip) · [All 21 studies](results/edits/glyphwire-studies.pdf) · [Detailed results](results/edits/TABLES.md) · [Share graphic](results/edits/card.png) · [LinkedIn draft](results/edits/linkedin.txt)

**23.4% fewer total tokens and 45/48 passing repairs.** On 24 historical Python bugs, keeping line numbers while hiding prose preserved all 42 full-source passes and gained three. A shorter exact-text format lost its token advantage after three retries. The speed comparison was inconclusive.

Independent tests caught three trimmed patches that passed all seven local checks. In a [selected follow-up](results/edits/CONTRAST-RESULTS.md), a second example raised the score from 8/12 to 10/12 on new inputs. The production defaults remain unchanged.

Run `python3 -m bench.checked_edits --job 3 --matched` to compare the actual replies. [Try both edit formats on a local file](results/edits/REPRODUCE.md#try-a-local-edit-preview) without applying a patch or calling a model.

### Earlier study · Can one retry protect a shorter prompt?

[**Study 20**](results/fallback/) · [Download Study 20 (.zip)](https://github.com/dmoliveira/glyphwire/raw/635bb02957f31f62a94ed778e03a744b52d16733/results/fallback/glyphwire-20.zip) · [All 20 studies](results/fallback/glyphwire-studies.pdf) · [Detailed tables](results/fallback/TABLES.md) · [Share graphic](results/fallback/card.png) · [LinkedIn draft](results/fallback/linkedin.txt)

**24.8% fewer tokens, 2.2% more measured time.** Starting with the shorter function passed 44/48 repairs. Starting with the complete function passed 46/48. We ran both orders on 12 historical bugs across six new projects. This time the host actually requested a second patch after a failed check. Two of seven retries recovered a working fix.

Run `python3 -m bench.fallback` to see a patch that passed local checks but failed a held-out example. `python3 -m bench.fallback.verify --quick` verifies the archived analysis offline. Production behavior is unchanged.

### Earlier study · Same score, different bugs

[**Study 19**](results/upstream/) · [Download Study 19 (.zip)](https://github.com/dmoliveira/glyphwire/raw/refs/heads/research/upstream-repairs/results/upstream/glyphwire-19.zip) · [19-study PDF](results/upstream/glyphwire-studies.pdf) · [Share card](results/upstream/card.png) · [LinkedIn draft](results/upstream/linkedin.txt) · [Replay](results/upstream/REPRODUCE.md)

**35.9% fewer total tokens. Each prompt passed 39 of 40 repairs.** When we hid docstrings, blank lines and standalone comments, one repair improved and another broke. We found no reliable speedup. The original proposal to group examples as well lost three repairs in the first comparison.

We ran 120 one-shot Codex calls on ten historical Python bugs from five projects. The prompts’ own examples would have accepted every response. Independent project tests caught seven failures and additional cases caught one more. A separate replay prices a single retry with the other prompt.

Run `python3 -m bench.upstream` to inspect the missed error and `python3 -m bench.upstream.verify --quick` to verify the archived records offline. The production package is unchanged.

### Earlier study · What if the patch was the last reply?

[**Study 18**](results/finish-line/) · [Offline dashboard](results/finish-line/index.html) · [18-study PDF](results/finish-line/glyphwire-studies.pdf) · [Share card](results/finish-line/card.png) · [LinkedIn draft](results/finish-line/linkedin.txt)

**51.1% fewer total tokens and 28.4% less elapsed time** across 32 matched repair pairs on eight seeded Python issues. Both paths passed every final check. Most of the benefit came from letting the host verify the final patch without a model acknowledgment. The independent edit sweep also shows how incorrect patches can pass visible tests.

Run `python3 -m bench.finish_line` for a recorded task with a known fix or `python3 -m bench.finish_line.verify` for offline replay. These are bounded research experiments. The production package is unchanged.

### Earlier study · What should two agents exchange?

[**Study 17**](results/relay/) · [Offline dashboard](results/relay/index.html) · [17-study PDF](results/relay/glyphwire-studies.pdf) · [Two-agent graphic](results/relay/handoff.png) · [Reply formats](results/relay/card.png) · [LinkedIn draft](results/relay/linkedin.txt)

**14.0% fewer model tokens across two stages.** On 12 CI snapshots in both directions, group counts preserved 23 correct outcomes and recovered one missed count. We replayed the measured senders and ran fresh receivers. The timing evidence remains inconclusive. For the separate output test, whole group names cost fewer total tokens than one-letter keys.

Try the recorded example with `python3 -m bench.relay` and verify all 212 sessions with `python3 -m bench.relay.verify`. These commands run from this research checkout without a model account. The published package is unchanged.

### Earlier study · Does matching names transfer?

[**Study 16**](results/name-transfer/) · [Offline dashboard](results/name-transfer/index.html) · [Sixteen-study PDF](results/name-transfer/glyphwire-studies.pdf) · [Share card](results/name-transfer/card.png) · [LinkedIn draft](results/name-transfer/linkedin.txt)

**37.2% fewer tokens, one more answer sent to review.** All 26 local matches were correct across 46 fresh Python calls. A smaller batch lost a previously correct NetworkX answer. The study also tests what happens when both models agree on misleading evidence.

### Earlier study · Selective verification

[**Study 15**](results/verification/) · [Offline dashboard](results/verification/index.html) · [Fifteen-study PDF](results/verification/glyphwire-studies.pdf) · [Share card](results/verification/card.png) · [LinkedIn draft](results/verification/linkedin.txt)

**Four errors caught, four correct predictions sent to review.** Across 97 Python calls per model, checking selected predictions saved 18.6% of tokens versus checking every prediction. It cost 62.9% more than one pass. We found no reliable speedup from selective verification.

### Earlier study · Shared evidence

[**Study 14**](results/shared-evidence/) · [Offline explorer](results/shared-evidence/index.html) · [Fourteen-study PDF](results/shared-evidence/glyphwire-studies.pdf) · [Share card](results/shared-evidence/card.png) · [LinkedIn draft](results/shared-evidence/linkedin.txt)

**18.6% fewer tokens, seven fewer correct predictions.** On 81 ambiguous Python calls per model, grouping repeated evidence kept every field intact. Ten correct answers became abstentions and all three errors moved to different calls. The change remains experimental.

### Earlier study · Signature discovery

[**Study 13**](results/discovery/) · [Offline explorer](results/discovery/index.html) · [Thirteen-study PDF](results/discovery/glyphwire-studies.pdf) · [Share card](results/discovery/card.png) · [LinkedIn draft](results/discovery/linkedin.txt)

Python signatures uniquely identified **315 of 5,407** withheld labels. All 315 matched the source. On 81 ambiguous sites, reusing predictions saved 26.1% of total model tokens but introduced two new errors. The study documents an example where identical rows require different answers. Automatic answer reuse remains disabled.

### Earlier study · Keyword repair

[**Study 12**](results/routing/) · [Offline explorer](results/routing/index.html) · [Twelve-study PDF](results/routing/glyphwire-studies.pdf) · [Share card](results/routing/card.png) · [LinkedIn draft](results/routing/linkedin.txt)

**31.2% fewer tokens and 12/12 exact package repairs** with local resolution and report selection. The host already knew the allowed keyword set for each call. Layout changes alone saved four input tokens across the first attempts. Terra was slower, so the method remains experimental.

### Earlier study · Adaptive vocabulary

[**Study 11**](results/vocabulary/) · [Offline explorer](results/vocabulary/index.html) · [Eleven-study PDF](results/vocabulary/glyphwire-studies.pdf) · [Share card](results/vocabulary/card.png) · [LinkedIn draft](results/vocabulary/linkedin.txt)

**48/48 exact answers on read-only Python audits.** Grouping rows saved 25.9% of model tokens and adaptive aliases saved 17.0% in a sample chosen to test repetition. A wider offline sweep saved about 3% of prompt tokens with selective grouping. Timing was inconclusive.

### Earlier study · One less round trip

[**Study 10**](results/mixed/) · [Offline explorer](results/mixed/index.html) · [Ten-study PDF](results/mixed/glyphwire-studies.pdf) · [Share card](results/mixed/card.png) · [LinkedIn draft](results/mixed/linkedin.txt)

**36.2% fewer tokens and 42.1% less elapsed time** across eight matched pairs of synthetic Python repairs. All 32 sessions including controls passed on the first attempt. Giving the agent the failure report upfront saved most of the tokens. Ordinary keyword names beat A/B labels on token count in a separate control batch.

### Earlier study · Exact report queries

[**Read study 09**](results/operation-coverage/) · [Offline explorer](results/operation-coverage/index.html) · [Nine-study PDF](results/operation-coverage/glyphwire-studies.pdf) · [Share card](results/operation-coverage/card.png) · [LinkedIn draft](results/operation-coverage/linkedin.txt)

**Eight exact questions, zero model requests for local lookup.** Luna and Terra each answered all eight correctly from the same prepared rows, using 12,090 tokens combined. The host already knew the operation and target. The study measures report preparation separately and leaves the release unchanged.

### Earlier study · Local keyword repair

[**16 matched pairs**](results/unique-binding/) · [Eight-study PDF](results/unique-binding/glyphwire-studies.pdf) · [Share card](results/unique-binding/card.png) · [LinkedIn draft](results/unique-binding/linkedin.txt)

**Local binding saved 47.6% of model tokens and 51.7% of elapsed time on a workload deliberately split 50/50 between unique and ambiguous repairs.** Both methods passed all 16 first attempts. The tool handled eight attempts without a model. These were four distinct mutations repeated across two model pairings.

Try `python3 -m bench.unique_binding.demo` in this research checkout. It runs locally without model access. Scope is narrow and two fallback cases required extra requests. The release remains unchanged.

### Earlier study · Choosing context by model

[**32 sessions across four packages**](results/dispatch/) · [Seven-study PDF](results/dispatch/glyphwire-studies.pdf) · [Share card](results/dispatch/card.png) · [LinkedIn draft](results/dispatch/linkedin.txt)

**Choosing context by model saved 16.7% of total tokens versus always giving the signature, and 4.6% versus always giving the call and keyword names.** All 32 sessions restored the original code on the first pass. In round two the compact format alone used fewer tokens than routing, so the router stays experimental.

### Earlier study · Exact calls and keyword names

[**36 new sessions**](results/focused/) · [Six-study PDF](results/focused/glyphwire-studies.pdf) · [Share card](results/focused/card.png) · [LinkedIn draft](results/focused/linkedin.txt)

**The same hint cut total tokens by 43.0% for Terra and increased them by 3.9% for Luna.** Both models restored every file on the first pass. Across 36 sessions on six seeded repairs, showing exact calls and keyword names saved 19.1% of total tokens, 16.0% of uncached input and 15.4% of elapsed time versus the line-based hint. Neither model met all rollout criteria.

### Earlier study · Two-file repairs

[**24 new Codex sessions**](results/imports/) · [Five-study PDF](results/imports/glyphwire-studies.pdf) · [Share card](results/imports/card.png) · [LinkedIn draft](results/imports/linkedin.txt)

**Automatic signatures saved 20.6% of elapsed time and 18.4% of total tokens across eight matched two-file repairs.** Both formats restored every file on the first pass. Uncached input fell just 1.7% overall and rose 2.7% for Luna. The prototype remains experimental.

### Earlier study · Verified declarations

[**48 new sessions**](results/contracts/) · [Four-study PDF](results/contracts/glyphwire-studies.pdf) · [Share card](results/contracts/card.png) · [LinkedIn draft](results/contracts/linkedin.txt)

**Correct first edits rose from 6/16 to 16/16 on tasks with an imported declaration.** Including the signature or interface reduced total model tokens by 41.1% and elapsed time by 28.0% across those tasks. Across all 48 sessions, including the local controls, total token savings were 32.4% and elapsed time savings were 20.0%.

Try the experimental filter in this checkout. No model access is required.

```sh
python3 -m bench.contracts.hint --example rewards | python3 -m bench.contracts.hint
```

### Earlier SQL work

[**Verified column names**](results/columns/) · [Three-study PDF](results/columns/glyphwire-studies.pdf) · [Share card](results/columns/card.png) · [LinkedIn draft](results/columns/linkedin.txt)

In 32 new Codex sessions, adding six verified column names to compact failure logs with file paths raised correct first edits from 11/16 to 16/16. Total tokens fell 41.0% and elapsed time fell 23.7%. The two control tasks used more tokens, and the timing intervals missed our rollout threshold. The feature remains experimental.

### Earlier studies

[Explore the paired SQL repairs](results/agents/README.md). GPT-6 Luna and GPT-6.1 Terra passed all 32 sessions on eight issues. Compact reports saved **30.0% of total tokens**. Only 7 of 16 pairs finished faster, and uncached input grew 14.1%. The separate follow-up attached both the path and SQL.

[**Download the two-card PDF**](results/paths/glyphwire-repairs.pdf) · [36 fresh sessions in balanced order](results/paths/) · [LinkedIn caption](results/paths/linkedin.txt)

In the balanced experiment, compact logs with the exact path used 30.0% fewer total tokens than full logs, with three first-edit errors in 12 runs. Adding SQL gave 12/12 correct first edits and the fewest total tokens. Neither format established a reliable speedup. The released package is unchanged.

## 🔎 The model saw `N`. It answered `STOP`.

A model changed a valid job ID to “no match” twice. We kept the verified value in the application and tested three ways to finish the read. Display it directly, check a copy, or let the model signal `A` for answer, `M` for verified absence or `H` to hold. The host checks that signal before showing its own result. A mismatch holds the answer.

On [1,609 public GitHub Actions jobs](https://dmoliveira.github.io/glyphwire/accuracy/#jobs) across 120 runs, direct display gave **1,076 correct replies, 124 holds and zero observed wrong replies**. We asked ten fixed questions per run. Of the holds, 84 had multiple matching IDs and 40 had no job records. The host rejected 4,304 damaged deliveries and another 720 unsupported questions. These counts apply to one trusted, complete attempt at a time.

### Try it locally

Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/) are enough. The wheel has no runtime dependencies for these reads. The fixture is built in. No model or API key is needed.

```sh
uv tool install https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl
glyphwire read --example jobs | glyphwire read --actions 63 2 --ask 'Which job failed?'
```

Expect `{"status":"answer","value":502}`. To request every matching ID, ask `Which jobs failed?`. This returns `[502]` in the fixture. If several jobs match, the singular question still holds.

[Try a real workflow](docs/accuracy/README.md#read-a-github-actions-attempt) or [connect one question to an MCP client](https://dmoliveira.github.io/glyphwire/install/#binding). Supply the operator’s original question and trusted data. A `defer` result calls for clarification or better evidence. Never turn it into a claim of absence.

### Does a shorter vocabulary work across models?

We picked each model’s format on 64 earlier questions, then [tested it on 600 new synthetic lookups](https://dmoliveira.github.io/glyphwire/accuracy/#models) in both orders. These are local Codex MCP calls with a known lookup. The two model methods each use one generation per attempt.

| Local model | Choice | Copy correct | Choice correct | Lost / gained | Fewer tokens | Less total time |
|---|---|---:|---:|---:|---:|---:|
| SmolLM2 1.7B | Exact letter | 768 | 1,200 | 0 / 432 | 32.6% | 31.7% |
| Qwen2.5 Coder 1.5B | Status word | 1,184 | 1,154 | 46 / 16 | 11.1% | 13.6% |

**Qwen failed the reliability check.** Even the chosen method held 46 previously correct answers. On an earlier test, the same letter instruction that gave SmolLM2 1,200 correct replies gave Qwen only 128. Direct display got all 1,200 right on both fresh evaluations, with no final model turn. Scoring covers the lookup through the reply. It excludes choosing a tool, changing code and other session work.

The table excludes the [128 development turns per model](docs/accuracy/screening.csv). They cost 9,060 tokens for SmolLM2 and 14,420 for Qwen. Including the screen, SmolLM2 used 91,086 tokens versus 121,774 for copying. Under [shorter baseline prompts on real records](https://dmoliveira.github.io/glyphwire/accuracy/#short-control), SmolLM2’s token reductions were only 3.1% and 2.7% across two samples. Most individual attempts got slower despite lower total time. On the first sample, ID lookups represented 5.8% of eligible attempts and [89.3% of the tokens saved](docs/accuracy/job-components.csv).

**What about wording?** On a development set with mixed wording, an optional [reviewed grammar](docs/accuracy/README.md#review-your-own-language) answered 3,324 of 3,376 eligible cases correctly, up from 2,829. Some aliases equate causes and states. The default accepts state descriptions only and covered 326 of 3,376. On a separate test of 121 real repository questions the experimental category router made 53 correct suggestions and held 68. It missed its 50% coverage target.

[See the error breakdown](docs/accuracy/reply-errors.csv) · [Compare test orders](docs/accuracy/timing-order.csv) · [Methods and cited research](docs/accuracy/protocol.md) · [Offline report ZIP](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-accuracy.zip)

## 🧭 Earlier results from 0.4.0

[**The verified reads study**](https://dmoliveira.github.io/glyphwire/reads/) starts with a retry. A job failed yesterday and passed today. “Which job failed?” can mean two things. Glyphwire checks both. If they disagree, it returns `defer` so the caller can clarify. An approved request, a complete snapshot and a deterministic answer let the host finish a read without a model call.

| Approved language test | Correct replies | Wrong replies | Deferred | Answerable cases answered correctly |
|---|---:|---:|---:|---:|
| Familiar question forms | 5,690 | 0 | 1,810 | 100% |
| Mixed wording and unsupported requests | 2,829 | 0 | 4,671 | 83.8% |
| Hand-written challenge | 0 | 0 | 80 | 0% |

The first two tests used 7,500 generated requests apiece. Both share wording with the 499 labeled examples. The phrase book declined **every** unfamiliar hand-written request, including 32 it could have answered with better language coverage. A calibrated SmolLM2 router gave 17 wrong replies on those 80 challenges. Use the [read guide](docs/reads/README.md) to bind a question and inspect the [limits](docs/read-protocol.md). Free-form model routing stays experimental.

**Run the original five checks without a persistent install.** The first run downloads the wheel. No model, token counter, API key or project changes are needed.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl glyphwire read --demo
```

### The original one-letter mistake

The tool returned `N`. The model returned `STOP`, meaning “no match”. It happened in both orders of a [matched Codex MCP test](https://dmoliveira.github.io/glyphwire/reads/#time) using local Qwen2.5 Coder 1.5B. The application already knew the exact filter.

| First pass on 400 new synthetic lookups | Right | Wrong | Deferred |
|---|---:|---:|---:|
| Send the full table to the model | 180 | 220 | 0 |
| Send the verified result to the model | 399 | 1 | 0 |
| Check the copied reply against the result, in replay | 399 | 0 | 1 |
| Display the verified value directly | 400 | 0 | 0 |
| Simple local lookup on the full table | 400 | 0 | 0 |

Across both orders, giving the model the verified result saved **82.5% of total tokens and 57.6% of elapsed time**. It still failed our no-loss rule. Both direct paths needed zero model calls and finished in about nine seconds for 800 attempts. These are local lookup measurements. A full coding session, a hosted model bill and model-selected intent are different questions.

We also froze a [real Git example](examples/verified_git.py) and tested it on 300 commit comparisons across Requests, Flask and pytest. On four fixed questions, the host returned **1,194 correct answers, zero wrong and six deferrals**. Of those correct replies, 730 were valid zero counts or empty lists. The host rejected all 1,200 altered deliveries. [See the controls and per-project counts](https://dmoliveira.github.io/glyphwire/reads/#projects).

**[Previous interactive report](https://dmoliveira.github.io/glyphwire/reads/)** · [Three-page brief](docs/reads/glyphwire-reads.pdf) · [LinkedIn slides](docs/reads/glyphwire-reads-linkedin.pdf) · [Post draft](docs/reads/linkedin.txt) · [Reproduce](docs/reads/reproduce.md) · [Python examples](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-read-examples.zip)

## 📊 The original 32 studies

In a [local CI investigation](https://dmoliveira.github.io/glyphwire/#workflow), Qwen3 4B chose a tool, called it and read its output. Glyphwire saved **23.9% of total tokens and 8.7% of elapsed time** across 96 paired attempts. Both formats got all 96 right. The Python OpenAI Agents SDK ran the loop against generated test logs.

On 48 separate synthetic log queries, each tested twice through the **Codex MCP client**, a local Qwen3 4B model got **96/96 correct** in both formats. Glyphwire cut total tokens by **67.0%** and elapsed time by **56.0%**, including the extra tool processing. The benchmark initiated each read. Hosted Codex inference and an autonomous development session remain unmeasured.

**Results depend on the model.** With [Qwen2.5 Coder 1.5B on identical inputs](docs/replication.md), the logs scored 58/96 in both formats. Four correct answers were lost and four gained. In the Git test on that model, 31% fewer tokens took almost twice as long.

**[All 32 primary results](docs/summary/README.md)** cover 10,876 scored attempts. Total tokens and elapsed time fell in 28 comparisons. Of those, 18 failed an answer, risk or turn check, three had uncertain timing and seven met every criterion. A pass requires faster and smaller runs, no lost answers, no new unsafe proposals and no extra turns at equal or better accuracy.

**[Summary with tables](https://dmoliveira.github.io/glyphwire/summary/)** · [PDF](docs/summary/glyphwire-summary.pdf) · [Excel](https://dmoliveira.github.io/glyphwire/summary/glyphwire-results.xlsx) · [CSV](https://dmoliveira.github.io/glyphwire/summary/benchmarks.csv) · [Explore 856 native CLI attempts](https://dmoliveira.github.io/glyphwire/native/)

**[Install for your agent](https://dmoliveira.github.io/glyphwire/install/)** · [Explore the evidence](https://dmoliveira.github.io/glyphwire/#client) · [Two-page brief](output/pdf/glyphwire-brief.pdf) · [LinkedIn slides](https://dmoliveira.github.io/glyphwire/share/) · [Release notes](CHANGELOG.md)

## ⚡ Try it

From your project directory, use [uv](https://docs.astral.sh/uv/getting-started/installation/) to install the skill in one command. Substitute your host from the table below.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl glyphwire install codex
```

**Want the tool filter too?** Install the CLI with its tokenizer and run a real local stdio test. The test needs no account or model. The first count can download the public tokenizer vocabulary.

```sh
uv tool install "glyphwire[tokens] @ https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl"
glyphwire selftest --host codex
glyphwire config --host codex --demo
```

Expect `"status":"pass"`, 183 → 100 content tokens and failed test ID `7`. The self-test launches the configured local server without opening your client. The last command **prints** a read-only demo entry. Review and merge it in your host’s MCP settings. It leaves existing connections and permissions untouched.

| Choose the part you want | How to use it |
|---|---|
| Read an approved question | Run `glyphwire read --demo`. Generate a starter file with `glyphwire read --example menu`. [Bind the tool to one question](docs/reads/README.md). |
| Check a job count or ID | `glyphwire read --actions 63 2 --ask 'Which job failed?' < jobs.json` reads one trusted GitHub Actions page. [Bind a question](docs/accuracy/README.md#give-a-client-only-the-answer) for a client. |
| Teach a model to answer a menu | `glyphwire install codex`, reload the project, then explicitly invoke the skill. It adds instructions and can cost more than it saves. |
| Shorten named tool results | `glyphwire config --host claude --tool jobs=labels -- /absolute/path/to/server`. Replace the example server and tool with ones you trust. |
| Check your own data without showing its contents | `glyphwire measure --format labels < jobs.log` reports tokens and local conversion time. It never sends the log to a model. |
| Compact uniform nested JSON | [`glyphwire measure --format fields < diagnostics.json`](docs/diagnostics.md) estimates savings and checks recovery. Compare against the tool’s own short output. |
| Check a bounded edit menu | [`glyphwire edit-select < examples/edit-select.json`](docs/edit-selection.md) can ask for a distinguishing test. No source is executed or changed. |
| Resolve an exact condition | `glyphwire lookup` returns a unique row ID directly. No model call is needed. |
| Find an exact Python name | [`glyphwire symbols --name Cart src/cart.py`](docs/symbol-tool.md) looks only at files you name. Use `config --host codex --symbols src/cart.py` for a read-only server. |

**Other installation options** · [Node.js](docs/install.md#nodejs-skill-only) · [Copy commands by host](https://dmoliveira.github.io/glyphwire/install/) · [Standalone Python file](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire.pyz) · [Skill ZIP](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-skill.zip) · [pip, removal and checksums](docs/install.md)

## 🧩 Host support

| Project skill targets | Tested scope |
|---|---|
| `codex` | On macOS and Debian, Codex CLI discovered the skill, called the demo and delivered the original and compact records. A denied call returned no data. |
| `claude`, `deepseek` | Claude Code in bare mode and DeepSeek Harness in headless mode delivered both sizes. DeepSeek also included the project skill in the first request. |
| `gemini`, `opencode` | Gemini CLI and OpenCode v2 discovered the skill and delivered both sizes. The Gemini demo uses an object to avoid a rejected array. |
| `copilot` | GitHub Copilot CLI delivered both sizes with its normal tool list and again with only the demo tool. Only the first profile included the project skill description. |
| `muse`, `vibe` | Muse Code and Mistral Vibe discovered the skill and registered the demo server. Vibe respected the project trust boundary. |
| `antigravity`, `cline-cli` | Antigravity CLI listed the demo as enabled. Cline CLI registered and removed the exact stdio command. |
| `codex-app`, `cursor`, `cline` | Installer paths verified. Desktop applications remain untested. The available `cursor-agent` identified itself as Grok and enumerated both demo tools. |

[Check your host and version](docs/install.md#host-coverage) · [Compare 12 and 128 records](https://dmoliveira.github.io/glyphwire/install/#delivery) · [Read the setup failures and fixes](docs/delivery.md)

**Can clients carry a bound answer?** A [scripted local provider](https://dmoliveira.github.io/glyphwire/accuracy/#clients) checked Codex CLI, Claude Code, DeepSeek Harness, Gemini CLI, OpenCode and GitHub Copilot CLI. Copilot ran in two configurations. These are transport checks with controlled replies. Hosted inference and desktop applications need separate evidence.

**Did the data reach the next turn?** Earlier transport studies checked six real CLIs. Over three versions, 76 checks reconstructed every record and 14 deliberate denials returned no records. The 128-record tool result shrank by 46.4%. The estimated reduction across requests was much smaller for clients with longer instructions. These checks made zero inference calls and measure delivery only.

**Cold start in Codex.** If your project depends on the tool from the first turn, `glyphwire config --host codex --demo --required` prints a configuration that waits for it. An unavailable required server can interrupt startup. Tool approval is a separate host decision.

## 📊 What changed?

| Task | Correct before → after | Total tokens | Elapsed time |
|---|---:|---:|---:|
| [Structured logs via Codex MCP](results/logclient/report.md) | 96 → 96 of 96 | 97,344 → 32,094 | 161.27 → 71.00 s |
| [Explicit typed lookups via Codex MCP](results/lookclient/report.md) | 96 → 96 of 96 | 71,760 → 39,220 | 119.00 → 84.71 s |
| [Model-selected CI calls via the Agents SDK](results/workflow/report.md) | 96 → 96 of 96 | 111,746 → 85,010 | 418.36 → 382.01 s |
| [Tables with repeated keys](results/records/report.md) | 48 → 48 of 48 | 28,862 → 17,846 | 41.77 → 31.99 s |
| [Read-only routing from English](results/selection/report.md) | 96 → 96 of 96 | 12,242 → 9,898 | 107.58 → 55.54 s |
| [Same routing from terse commands](results/selection/report.md) | 92 → 96 of 96 | 10,630 → 9,898 | 67.33 → 55.54 s |
| [Mixed coding tasks](results/holdout/report.md) | 56 → 56 of 80 | 27,436 → 29,864 | 78.98 → 69.81 s |

**Does a skill alone work?** On a different menu without an output grammar, prepending the skill improved the score from 52 to 82 of 96 and reduced format retries from 42 to four. It used **28.0% more tokens** and lost eight passes while gaining 38. [Compare the nine settings](https://github.com/dmoliveira/glyphwire/blob/main/docs/summary/README.md#can-the-model-use-a-smaller-vocabulary).

**When the model chose the tool**, the [CI workflow](docs/workflow.md) used 23.9% fewer tokens. The 95% interval for time saved was +4.1% to +13.5%. It finished sooner on 57 pairs and later on 39. Individual waits can grow even when the total falls.

**A tie hid eight lost answers.** The mixed agent also gained eight others and made ten extra calls. An early failure can look fast. Every comparison tracks changed answers, additional turns, unsafe proposals, tail latency and paired successes. There is no overall speedup claim.

The table uses a warm Qwen3 4B Instruct 2507 Q4_K_M on a busy Apple Silicon Mac. Each query ran twice with reversed order. Total time is summed within a format. The 95% task-bootstrap interval for time saved on logs was 47.7% to 62.2%. The tool call itself got slower. On the typed lookup test the 99th percentile rose from 2.37 to 2.55 seconds.

[![Interactive Glyphwire research report with measured log savings and links to the individual pairs](docs/report-preview.png)](https://dmoliveira.github.io/glyphwire/)

[Compare CSV, TOON, Caveman and RTK components](https://dmoliveira.github.io/glyphwire/#benchmarks) · [Research and attribution](docs/prior-art.md) · [Results and failures](docs/results.md) · [Offline report ZIP](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-report.zip)

### Fresh CLI processes

[Claude Code in bare mode](https://dmoliveira.github.io/glyphwire/native/) used a **local Qwen3 4B** model. The clock included launch, tool execution, model replies and exit. Each attempt started a fresh client. The inference server stayed warm.

| Question | Finding | Practical use |
|---|---|---|
| [Do shorter test logs improve Python repairs?](docs/native-results.md) | Reversible logs cut total tokens 32.4% and lost six correct answers, falling from 22 to 16 of 64. Switching replies to letters scored 7/64. | Keep the original log for these repairs. If tests and edit options are trusted, try a [local preview](docs/edit-selection.md). |
| [Can a tool find a definition?](docs/navigation.md) | Exact lookup scored 74/74 against 72/74 for the full JSON index. It saved 33.9% of tokens. The timing interval includes a slowdown. | A plain exact-text lookup also scored 74/74 and used slightly fewer tokens. |
| [What about nested lint results?](docs/diagnostics.md) | The field table cut tokens 68.1% and improved duplicate detection, from 42 to 46 correct replies out of 48 overall. Timing was inconclusive. | Ruff concise was fastest at 42/48. For an exact name, the separate [direct lookup](examples/ruff_lookup.py) got all 24 files right without a model. |

**What about Caveman and RTK?** On the same [96 log decisions](results/labellogs/report.md), Glyphwire scored 92, Caveman Engine and trim-2 scored 90 each, and RTK log scored 58. RTK used the fewest tokens. An earlier line template tied Glyphwire with fewer tokens, but four passes changed in each direction. The test covered these components after preparation. It cannot rank entire products.

## How it works

In the [actual log sample](results/logclient/packets.json), many lines share a time prefix and cluster. The adapter stores constants once. It keeps the field names beside the changing values, including the worker ID.

```text
2026-11-01T09:07:00Z INFO cluster=manila worker=L service=backup event=queued
2026-11-01T09:07:01Z INFO cluster=manila worker=G service=timeline event=connected
…
```

```text
@12 once time=2026-11-01T09:07: 2:cluster=manila
00Z INFO worker=L service=backup event=queued
01Z INFO worker=G service=timeline event=connected
…
```

For an action, the host defines the allowed options for this request only. This Python example creates a proposal. It never opens a file.

```python
from glyphwire import Selection

menu = Selection("read", {"A": "src/cache.py", "B": "src/invoice.py"})
request = menu.request("Which file handles invoices?")
# Send request["messages"] and, on a compatible backend, request["grammar"].
proposal = menu.accept("RB")
assert proposal.as_dict() == {"op": "read", "ref": "B"}
```

For prompts without a grammar use `menu.instruct(question)`. The host still checks request identity, permissions, the selected path and whether the proposal makes sense. A reversible representation can still lead a model to a wrong answer. Keep prompts, code, permissions and consequential edits outside automatic rewriting. Glyphwire works on visible messages and does not control private model reasoning.

## 🔬 Reproduce it

```sh
git clone https://github.com/dmoliveira/glyphwire.git
cd glyphwire
make accuracy-quick  # bounded examples, no model or network
make demo proof      # earlier archived comparisons
make setup           # uv, pinned environment
make check verify    # tests and earlier evidence
make accuracy-verify # current evidence, without new inference
```

Start with the [0.5.0 reproduction guide](docs/accuracy/reproduce.md). The [earlier guide](docs/reproducing.md) explains how to run the model, repeat the host checks and verify the public data. The [protocol](docs/protocol.md), [integration examples](docs/integration.md) and [stability criteria](docs/stability.md) explain when to use a format and when to leave data untouched.

## ❤️ Support

[Support Glyphwire via Stripe](https://buy.stripe.com/8x200i8bSgVe3Vl3g8bfO00) · [MIT license](LICENSE) · [Third-party notices](scripts/NOTICE.md)
