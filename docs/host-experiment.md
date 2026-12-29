# Experiment 21 · A live Codex MCP client and local model

Does the improvement on regular tables survive a real tool call, including the extra process and tokenizer? Fix the protocol before querying the model. Reuse the four table schemas and change the generated instances. This experiment measures a component that coding agents call. The benchmark requests the tool deterministically. Qwen makes the final selection. There is no hosted Codex model, planning, repository mutation or billing.

## Two paths

- **Direct** sends a real `mcpServer/tool/call` request to a [Codex app server](https://developers.openai.com/codex/app-server/) over stdio. Its MCP client calls a local read-only fixture and returns a minified JSON table.
- **Wrapped** uses the same client, tool name, arguments and [fixture implementation](../bench/host_fixture.py), in a separate stdio server process launched under `glyphwire mcp --tool entries=rows`. The wrapper sees only the upstream protocol frames. The model request has the same question, tool name, argument and reply grammar in both arms.

[Client implementation](../bench/codex_client.py) · [Measurement and integrity checks](../bench/host.py) · [Row design](row-experiment.md)

Use an empty temporary home and project. Start an ephemeral read-only thread. Never submit a Codex turn. The provider points to a closed loopback port. Warm the MCP transports on a separate sample and warm the local server. Fix Qwen3 4B Instruct 2507, one llama.cpp slot, temperature zero, no prefix cache, and the same grammar as the table trials. The task timer starts before the MCP call and ends after response validation. Record the inner wall duration for the MCP exchange, byte count and digest independently. Exclude one-time setup and model startup. Use first and last sweep order balancing. No retries outside the common parser policy.

## Acceptance

Use seed 11471, four families (builds, delivery, staff, metrics), 12 tasks per family, 12 missing targets overall, and two reversed sweeps. Score **all 96 pairs**. Report lost and gained successes and extra turns even on a tie. Use the [existing decision rule](transfer-experiment.md#decision-rule), including both pooled and jointly correct attempts. Record tail latency separately. All decisions and input counts are from the local model. Do not extrapolate to a complete coding session. Replay verifies MCP data and prompts without contacting the app or loading the model.

```sh
python -m bench.host --smoke --out runs/host-smoke
python -m bench.host --layout host --baseline-cli .local/ref-21/bin/glyphwire --out runs/host
python -m bench.audit runs/host
python -m bench.report runs/host
python -m bench.focus runs/host
```

The smoke command needs the installed CLI with the tokens extra and Codex CLI on PATH. In a checkout, activate the environment from `make setup` first. Only the full live run also needs [the local model server](reproducing.md).

## Experiment 22 · Limit the schema, then test fresh requests

Experiment 21 lost both sweeps on `metrics-03`. A selection of a row containing 409 for a query seeking 429 counted as an unsafe proposal. A warm transport did save time, but that trade fails the original rule.

Freeze a new `guarded` mode. Require at least one constant field and at most one numeric field outside the ID. Integer and float fields and simple decimal strings count. Booleans are separate. Rejecting the candidate keeps the original tool text byte-for-byte. The rule sees no query, expected answer or family. This is a heuristic. It does not certify accuracy.

Repeat the same two-sweep protocol on new data with seed 12829. Include the direct and previous unrestricted results as simultaneous controls. All three arms make 96 calls. The direct control is primary. The second comparison measures the cost of keeping more context. Use the original decision rule on both. Retain every failure and all four families. We expect exactly 72 eligible pairs, with the 24 numeric metrics pairs passed through unchanged. The unrestricted policy is outside the public tool adapter.

For both live host trials the old CLI comes from the original snapshot, installed in a second environment. Do this in a full clone with Git history, with the main environment activated. To reproduce experiment 21, run its commands above after creating the reference environment.

```sh
mkdir -p .local/baseline-21
git archive e5990a51bd23fa81547cbd5764b53cd71dfd6145 glyphwire skills pyproject.toml LICENSE README.md | tar -x -C .local/baseline-21
uv venv --python 3.12 .local/ref-21
uv pip install --python .local/ref-21/bin/python ".local/baseline-21[tokens]"
mkdir -p .local/baseline-22
git archive 59d716bef82a83e313a831fa355c1f47cbafc10a glyphwire skills pyproject.toml LICENSE README.md | tar -x -C .local/baseline-22
uv venv --python 3.12 .local/ref-22
uv pip install --python .local/ref-22/bin/python ".local/baseline-22[tokens]"
python -m bench.host --layout guarded --cli .local/ref-22/bin/glyphwire --baseline-cli .local/ref-21/bin/glyphwire --out runs/guarded
python -m bench.audit runs/guarded
python -m bench.report runs/guarded
python -m bench.focus runs/guarded --base wide
```

Windows virtual environments use `Scripts` instead of `bin`. No reference environment is needed to replay the archived results.

## Experiments 23 and 24 · Test two separate, opt-in contracts

Experiment 22 passed the 24 number-heavy inputs through as planned but lost both orders of a missing rollback lookup. That shape heuristic also stays out of the live CLI. Keep the measured failures and the frozen clients above. The following final pair of studies use the same original decision rule and **new cases**. As in 21 and 22, 48 distinct cases include 12 with no match, each appears in two reversed sweeps, and all observations count.

1. **Logs, seed 13907.** Compare the original text with the [label-preserving format](label-experiment.md), including the actual cost of transporting and encoding it. Use all four log families. The bridge sees no target or expected ID. No extra recovery call.
2. **Typed lookups, seed 15053.** Compare direct JSON, the unrestricted reference, and an adapter that checks for a unique exact match. Use the four table families. Every tool request includes the same explicit `where` predicate from the question, for example `{"status_code":429}`. The target is the requested literal, never the correct answer. The predicate is also in the history sent to the model, in all three arms. The adapter keeps every row. It changes only the representation of unambiguous hits. It leaves missing, ambiguous and unsupported results untouched. Expect 72 changed and 24 unchanged results. The tool server returns a full list regardless of target, so no arm receives a preselected ID. The extra predicate means this is a different task contract from 21 and 22. Compare arms within each trial.

This lookup is possible only when the host already has a structured condition. If it just needs an ID, the simplest control is `glyphwire lookup` with **zero model calls**. Test that directly against all 48 generated answers as part of the suite. There is no reason to pay a model to implement equality. The model comparison is for workflows that must show the full table to an agent. Do not rewrite general questions into predicates automatically.

```sh
python -m bench.host --layout logclient --out runs/logclient
python -m bench.host --layout lookclient --baseline-cli .local/ref-21/bin/glyphwire --out runs/lookclient
python -m bench.audit runs/logclient runs/lookclient
python -m bench.report runs/logclient
python -m bench.report runs/lookclient
python -m bench.focus runs/lookclient --base wide
```

The dashboards pair each decision with the actual returned text. `transport.jsonl` includes one measurement and SHA-256 digest per tool call. `packets.json` stores one copy per distinct task and arm. The offline audit regenerates the representation, compares its bytes against the recorded digest and checks the model prompt. Times measure observed execution and will fluctuate.
