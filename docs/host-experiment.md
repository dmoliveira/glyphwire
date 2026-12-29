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
python -m bench.host --out runs/host
python -m bench.audit runs/host
python -m bench.report runs/host
python -m bench.focus runs/host
```

The smoke command needs the installed CLI with the tokens extra and Codex CLI on PATH. In a checkout, activate the environment from `make setup` first. Only the full live run also needs [the local model server](reproducing.md).
