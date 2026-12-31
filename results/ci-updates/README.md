# Can a model follow changes in CI results?

Two experiments used a local Qwen2.5 Coder 1.5B Instruct Q4_K_M model with llama.cpp build b13368-7b923e60a, temperature zero, seed 72, one slot and prompt caching disabled. Each experiment used 48 synthetic cases from three seeds in two opposite orders. The 96 attempts per format include repeat observations. The clock includes preparing the input, local tokenizer calls where used, inference and checking the result. The benchmark supplies the tool observations to a single model turn. It excludes startup, warmup and external tool calls.

## Three snapshots

Each request asks which job failed in the latest of three complete snapshots. Every history has a fixed build, suite, inventory and order. The initial snapshot is a full log or an equivalent labelled log. In the update format the next two snapshots name that same base. The host reconstructs each one independently and compares the entire text against the trusted current page. It uses changes only if the tokenizer reports a saving of at least eight tokens against the best supported full representation. Different inventories, another scope and absent bases trigger a full result. Invalid input or a stale revision stops the read.

| Format | Correct / 96 | Tokens | Total time | p95 |
|---|---:|---:|---:|---:|
| Full logs | 48 | 149,130 | 53.49 s | 848 ms |
| Labelled logs | 48 | 70,788 | 28.36 s | 364 ms |
| Verified changes | 46 | 34,508 | 18.88 s | 305 ms |

Changes saved 51.3% of tokens and 33.4% of time against labelled logs. The paired 95% interval for time saved was 24.9–41.9%, resampling whole histories. Six correct answers were lost and four gained. The comparison failed. Every format missed all 24 attempts in which the original failure cleared. The host's reconstruction succeeded for all 96 updates. The separate checks rejected 1,584 damaged cases and used a full result for 384 fallback cases.

## Which suite needs inspection?

On a fresh set, the host checked the latest complete log for each suite against its inventory. The model should choose a suite only when exactly one suite has failures. If both or neither fail, it should hold. The grammar restricts replies to the three allowed options. The host independently rejects every invalid selection. A rejected choice counts as a failure even if the correct outcome was to hold.

| Input and reply | Correct / 96 | Rejected | Tokens | Total time | p95 |
|---|---:|---:|---:|---:|---:|
| Full logs, names | 24 | 72 | 100,466 | 32.07 s | 485 ms |
| Labelled logs, names | 20 | 76 | 44,954 | 15.60 s | 224 ms |
| Verified counts, names | 48 | 48 | 7,168 | 6.50 s | 82 ms |
| Verified counts, U/R/H | 42 | 54 | 8,256 | 6.10 s | 93 ms |

Counts with names saved 84.1% of tokens and 58.4% of total time against labelled logs. The paired 95% interval for time saved was 56.3–60.4%. The model chose correctly on all 48 single-suite cases and missed every required hold. The host blocked every incorrect proposal. Adding the code legend increased token use by 15.2% and lost 24 correct answers while gaining 18. These results favor using the existing application rule for this particular decision.

The direct control matched all 48 unique cases. A separate deterministic check used 240 new generated cases with one to 26 jobs per suite and up to 26 failures. It selected the correct suite 120 times and held 120 times, with the same results in reverse order. It rejected all 1,920 damaged inputs. The application trusts the producer's complete data and the separate inventory. A corrupted status from a trusted producer can still change the decision.

## Replay

Run from the repository root with Python 3.12 and the optional tokenizer dependencies installed. The archived JSONL files preserve the model replies, outcomes, token counts and timings. The replay verifies the schedules and decisions and recomputes the paired statistics from recorded measurements.

```sh
export TIKTOKEN_CACHE_DIR="$PWD/.local/bpe"
python -m bench.ci_updates.check
python -m bench.ci_updates.direct
python -m bench.ci_updates.study offline
python -m bench.ci_updates.replay
```

The replay exports matched pairs under an ignored directory. To repeat inference, start the pinned coder model using the [local serving instructions](../../docs/accuracy/reproduce.md#repeat-local-inference). Use a fresh checkout or an empty output directory.

```sh
python -m bench.ci_updates.study model
python -m bench.ci_updates.choose run
```

The [original CI workflow](../../docs/workflow.md) measured a different task in which the model chose and called a tool. The [PACT paper](https://arxiv.org/abs/2606.05304) informed the idea of communicating changes. The [grammar research](https://aclanthology.org/2023.emnlp-main.674/) motivates the limited reply set. These new trials cover only the simulated CI questions described here.
