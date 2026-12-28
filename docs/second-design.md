# Second design and held-out check

After seeing initial menu failures we changed how the model learns a vocabulary. A grammatical command can still name the wrong item. In the bound profile each visible object has its reply next to it. A single lowercase letter selects an action within one pending request. It is never reinterpreted as a fixed uppercase instruction. STOP and OK represent hold and done. An evidence handoff includes the file handle and the line number. Text edits still use a fully typed patch. The host owns the dictionary, checks membership, and must bind the response to the right live request.

In the second comparison, every arm sees the same command placement and record optimizer. Even the terse-verb and JSON controls get these improvements. Differences can still include tokenizer-dependent changes in the chosen layout. The control for the language itself is **brief**. The fixed codes from the first study are retained separately. No quality or latency claim can be made by comparing the two profiles on different cases or at different times.

## Protocol

1. Check that the pipeline runs on four development cases per family (indices 0–3, seed 811) with wire and brief. Keep this separate from held-out results.
2. Lock the profile before running indices 12–21, ten held-out instances per family, task seed 811. Use all four arms, the two matched orders, the same local model and no prompt reuse. These are new instances of the same synthetic templates. They are not an independent benchmark of other task distributions.
3. Check free generation on five cases per family and prefix reuse on eight repair tasks. Record attempts, format retries and successful coverage with no pooled headline. Use the same gates and measurement boundaries as the [first protocol](experiment.md). Conditioning or constrained decoding only changes visible messages.
4. Keep any further tuning out of this comparison. Record failures even when the formal gate fails on a single repeated instance. Do not silently switch a failed proposal to the expected answer.

## Profile lock before the holdout

The first pilot (`bound-dev`) used compact command columns and a direct file-to-suite map. Most repair failures came from accepting a premature finish or hold instead of a test. The second pilot (`linked-dev`) retained full row IDs, put text labels beside paths and removed the premature finish command from both arms. It grouped files by suite for the receiving agent, which harmed handoffs.

Use `combined` on the held-out instances. It selects the direct-map `bound` design for the entire handoff task and `linked` for the other three families, for every arm, with no per-instance switching. On the first pilot sweep the compact candidate scored 2, 2, 3, 0 out of 4 on routing, lookup, handoff, repair. The revised scores were 3, 3, 0, 3. These tiny pilot results selected the design and cannot establish its quality. Both pilots remain replayable. The profile lock includes these exact commands.

```sh
python -m bench.live --layout combined --start 12 --n 10 --arms english json brief wire --out results/holdout
python -m bench.live --layout combined --start 12 --n 5 --arms brief wire --free --out results/free
python -m bench.live --layout combined --start 12 --n 8 --families repair --arms english json brief wire --cache --out results/cached
```

The selected profile uses the same layout choices for all baselines. Each trial has independent chat sessions. The cached test asks for prefix reuse after the first call of each repair only. Measured cache counters determine how much was reused.
