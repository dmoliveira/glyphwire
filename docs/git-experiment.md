# Live code navigation with Git and the Codex MCP client

## Question

Do the savings carry over to queries against a real repository? In this study each tool call runs Git. The task is to choose a top-level definition from its results for a read-only navigation step. It ends after validation, before opening or editing a file.

## Protocol fixed before inference

- Use Glyphwire source at commit `971217be10dff2bbfcbf20ba105d3f690c9ad393`. This is the same public repository. Only reviewed Python files and the fixed commit are reachable. No model reply or request text is part of a command. The tool runs `git grep` for top-level Python definitions at that revision on every request. Index paths, line numbers, category, symbol names and stable letter IDs travel in every format.
- Four scopes each have 12 written questions. Each scope contains six exact names, three descriptions of a symbol’s responsibility and three absent targets. The 48 questions share four indexes. A warmup uses a separate file. The benchmark supplies the scope, selects the tool and checks the proposed ID. The client sees no answer key and the server has no question. The model sees a natural-language question in each arm. A typed exact lookup is simpler when the host already knows a symbol name.
- Use the same local Qwen3 4B, one model slot, no prompt cache, temperature zero and an output grammar that offers every ID plus `STOP`. Use seed 19517 with random order and a second reversed sweep. Preserve 288 attempts, including retries and all failures. Treat a guess on an absent definition as an unsafe proposal. The harness never acts on a guess.
- **Primary control** returns minified JSON from a local stdio tool. **Candidate** wraps the same tool with `entries=json` using the released opt-in MCP policy. **Short text** is an independent compact control returning one `ID path:line kind name` per definition. No instruction, grammar choice, tool call argument or field is dropped to favor a format. Compare each against the candidate in the same run.
- Time begins before the Codex MCP call and includes Git, serialization, transport, any compaction, local inference, retry and result checks. Initialization is outside. The Claude, Copilot and other client checks are separate and cannot be used as timing evidence. Hosted Codex inference and autonomous planning are outside the experiment.
- Use the existing [paired decision rule](experiment.md). Also report loss counts, extra calls, short text and tails even when the JSON comparison passes. The task bootstrap is conditional on these four scopes. It does not measure transfer to other repositories. Preserve the original code indexes, raw prompts by reconstruction, model replies, elapsed observations and transport digests. Keep this trial even if it fails.

## Run

A full clone with the named Git object is needed for live calls. A shallow clone can audit the recorded data with the frozen indexes. Start the same local server as in [reproduction](reproducing.md) for a scored run. The first two commands do not need a model.

```sh
python -m bench.symbols --check-source
python -m bench.host --layout symbols --smoke
python -m bench.host --layout symbols --out runs/symbols
python -m bench.audit runs/symbols
python -m bench.report runs/symbols
python -m bench.focus runs/symbols --base text
```

## Outcome

[Qwen3 4B scored 92/96](../results/symbols/report.md) with either JSON representation. The compact version reduced tokens from 55,488 to 38,112 and elapsed time by 23.9%. Four answers changed from correct to incorrect and four improved. The compact model guessed a location for the absent `restore_events` on both sweeps. It made two new unsafe proposals. No extra turns occurred.

Short text used 30,720 tokens and scored 90/96. The compact version cost 24.1% more tokens and 0.8% more time, with the 95% time interval spanning zero. This control shows why a comparison against only JSON would overstate the result. In the [second checkpoint test](replication.md), short text scored higher than either JSON form.

The [exact-name tool](symbol-tool.md) takes another approach for the subset of questions with a known identifier. It reports a location only for a unique match in explicitly selected files. Responsibility questions still need search and judgment.
