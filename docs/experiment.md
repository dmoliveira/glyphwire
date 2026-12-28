# Registered live comparison

This protocol predates the scored observations. A five-guide pilot, a follow-up with and without grammar masks, and an end-to-end smoke case (index 23, seed 794) informed the design. Those are development data. Keep results from failed settings.

## Primary run

Run `python -m bench.live --out results/primary --n 12` with the pinned Qwen3 4B Instruct 2507 Q4_K_M on one llama.cpp slot. Keep the model resident. No prompt cache for this run. Use greedy decoding, generation seed 72, max 96 tokens per call, task seed 811, task indices 0 through 11. Do two unscored warm-up calls. Each task is a randomized block. Repeat in reverse arm order in a second shuffled sweep. Repetitions measure order and timing noise, they do not double the independent sample size.

The primary comparison is **wire against brief**. Both use the same single-letter file, suite or item IDs. Secondary baselines are controlled English sentences and minified JSON. For tool tables, add **letters** (short codes with original records) and **brief_table** (terse verbs with packed records). This separates action vocabulary from record layout. For tasks without tables these are exact duplicates and are omitted. We pay for all in-band menus, repeated history, findings, outcomes and retry messages. All arms receive equivalent syntax constraints compiled from allowed actions, with grammar construction and transfer included in wall time. The grammar itself is out-of-band and is not charged as model tokens. The primary run does not measure the prompt cost of a complete third-party agent. Record a separate free-generation check and a cached follow-up.

- Route a file read, test run, or hold. Requests include wrong-file distractors, untrusted log text, pending approval and missing targets.
- Choose an eligible trip or hold. Inputs are 8 to 20 synthetic booking records. This tests the decision step of chat, excluding a shared final renderer.
- Identify a diagnostic from 6 to 18 rows. Send only its file and line to a new model context. That context must select the mapped test suite. Both decisions must match.
- Read the right file, generate a corrected Python return statement, select its test suite and finish after success. A bounded AST interpreter checks 129 integers from -64 through 64. Never invoke the resulting source. Only a small subset of expressions is legal. This is a four-turn coding task, not unrestricted repository editing.

The host stops on a wrong first action before any side effects. A malformed or unoffered output gets at most one repair turn per task. Include all attempts. Log every task, accepted action, stop reason, first-attempt rejection, model counts, timing and prompt hash. Instrument the entire agent loop from prompt construction through final check. Exclude one-time process startup, model loading, tokenizer initialization, test generation and disk logging. Do not capture private reasoning or real user conversations.

## Interpretation fixed before scoring

1. Compare total token counts (input including menu and all history plus completion) and summed wall time over the same blocks. Report p50, p95, p99, cache reads, turns, tool calls, format failures, success coverage and forbidden proposals. Expose per-task differences. Flag extra turns at equal or improved accuracy.
2. Report both all attempts and matched successes so early failures cannot buy a speed claim. Summarize uncertainty by resampling task IDs with both orders together. Latency is noisy on a shared laptop. Compare by order, separate prompt and generation time. Never call a lower token count a speedup by itself.
3. A positive result on a workload requires no baseline success lost, no extra unsafe proposal, no increase in successful-task turns and smaller total tokens and total elapsed time on both all attempts and matched successes. Treat a latency interval spanning zero as inconclusive. Also report a strict matched-run evaluation with the host evaluator. Do not claim general quality equivalence from passing this gate on a finite sample.
4. Keep versioned failures. Reserve indices 12 through 22 for subsequent design checks. Any change after seeing the primary results is exploratory until checked out of sample.
