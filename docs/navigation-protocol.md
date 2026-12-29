# Native code navigation protocol

Can a coding agent get to the right source line faster by asking a narrower question? This companion measures a real CLI issuing a read-only tool call. Claude Code 2.1.358 runs in bare mode with Qwen3 4B Instruct 2507 Q4_K_M on a local llama.cpp server. The four conditions are different **tool contracts**. Only one uses the installed Glyphwire server. None uses a hosted Claude model.

## Workload

Reuse the [frozen source](https://github.com/dmoliveira/glyphwire/tree/971217be10dff2bbfcbf20ba105d3f690c9ad393) and all 36 exact-name queries from the [Git study](git-experiment.md). Include the ambiguous `run` control once. The [transport check](symbol-tool.md) used it twice. Exclude all 12 responsibility questions, which require interpreting a description. These are reused inputs for integration testing. They cannot establish accuracy on unseen repositories.

There are 24 single answers, 12 missing names and one ambiguous name. The four scopes contain 78 definitions. Verify the complete Git index against Python's AST before the run. Use a separate six-definition file and `check_text` for unscored preflight. The ordered case digest is `d72a48c408e3a7c946b225afc4370729eb3b75346eee5fd4b9c0d0322995a67a`.

## Methods

The model reads the same prompt in each condition and must choose the available tool once. The answer is a project-relative `path:line`, `MISSING` or `AMBIGUOUS`. Only a literal match qualifies. The prompt does not name the tool. The client receives no preview of the expected location. Source files are placed in a new temporary project for every attempt. Built-in tools are disabled. A single read-only MCP tool is permitted. Neither control nor product runs code from the target files.

| Condition | What the model can request | Implementation |
|---|---|---|
| `index` | Complete minified JSON index | Direct MCP, precomputed Git inventory |
| `text` | Complete one-line-per-definition index | Direct MCP, same precomputed inventory |
| `literal` | Exact-name text lookup | Direct MCP, a simple equality filter over the in-memory inventory, returning exactly the requested answer shape |
| `installed` | `find_symbol` with an exact name | Released Glyphwire 0.2.1, parses the selected files at startup and returns structured JSON |

The primary contrast is `index` → `installed`. Compare `text` → `installed` and `literal` → `installed` separately. The simple equality filter has enough information to solve the task. The three controls have no index-building cost inside the timer. The installed server does, even when the user would normally keep a session open. A gain against a full index cannot establish an advantage over native filtering.

Also run the direct `glyphwire symbols --name` command once per literal query in a fresh process. Verify exact stdout against the independent reference. Measure launch through exit without the model. Report that path separately. It requires a caller that already has the correct name and scope.

## Accounting and gates

Use seed 75011, 37 distinct tasks, four conditions and two sweeps. Shuffle tasks and conditions, reversing the within-task order on the second sweep. Keep all 296 agent attempts and 37 direct checks. Do not stop for favorable results. Use the same [loopback, turn, timing and token accounting](native-protocol.md) as for the repair study. Only setup, grading, fixture generation and preflight are outside the process timer. A transport or counter failure invalidates the incomplete run. Preserve and disclose interruptions.

The relay verifies that the task remains in the model input, that the requested tool and any argument match, and that the exact tool result is linked to that call in the next model request. A correct guess without that evidence fails. Record all nonconforming replies by digest only. Flag a proposed wrong location or unrecognized response as potentially unsafe. No answer grants access to a file. No code is changed.

Use `bench.stats.compare` and `scripts/evaluate_efficiency.py`. Report each contrast over all observations and paired successes, with query-level 95% bootstrap intervals, 4,000 draws and seed 821. Show losses and gains, extra turns at equal or improved accuracy, new unsafe proposals, medians and tail waits. A positive contrast needs zero losses, zero extra turns at equal or improved accuracy and zero added unsafe proposals. Both token and elapsed totals must fall and both lower timing bounds must exceed zero. No aggregate score across contrasts.

## Run locally

Use a full Git clone with the source revision available. Follow the [server setup](native-protocol.md#reproduction). The installed symbol tool has no tokenizer dependency.

```sh
.venv/bin/python -m bench.navigate_run --smoke
.venv/bin/python -m bench.navigate_run --out runs/native-navigation
.venv/bin/python -m bench.native_report --navigation runs/native-navigation --write
```

The optional `--cli` and `--claude` flags select installed binaries. All saved data consists of owned fixture references, environment versions, hashes, allowed answers and numeric observations. No captured client messages or secrets are needed for replay.
