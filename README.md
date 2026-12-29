[![Glyphwire. A smaller vocabulary for AI agents.](docs/assets/banner.png)](https://dmoliveira.github.io/glyphwire/)

[![Release](https://img.shields.io/github/v/release/dmoliveira/glyphwire?color=106954&label=release)](https://github.com/dmoliveira/glyphwire/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-276663)](https://dmoliveira.github.io/glyphwire/install/)
[![MIT license](https://img.shields.io/badge/license-MIT-276663)](LICENSE)
[![Interactive results](https://img.shields.io/badge/benchmarks-interactive-476520)](https://dmoliveira.github.io/glyphwire/)
[![Support via Stripe](https://img.shields.io/badge/Support-Stripe-6157df)](https://buy.stripe.com/8x200i8bSgVe3Vl3g8bfO00)

# Glyphwire

Can a coding agent answer `RB` instead of “Read file B”? Yes, if the host supplies a small menu and checks the answer. The bigger opportunity in these tests was changing **what the model reads**.

In a [local CI investigation](https://dmoliveira.github.io/glyphwire/#workflow), Qwen3 4B chose a tool, called it and read its output. Glyphwire saved **23.9% of total tokens and 8.7% of elapsed time** across 96 paired attempts. Both formats got all 96 right. The Python OpenAI Agents SDK ran the loop against generated test logs.

On 48 separate synthetic log queries, each tested twice through the **Codex MCP client**, a local Qwen3 4B model got **96/96 correct** in both formats. Glyphwire cut total tokens by **67.0%** and elapsed time by **56.0%**, including the extra tool processing. The benchmark initiated each read. Hosted Codex inference and an autonomous development session remain unmeasured.

**Results depend on the model.** With [Qwen2.5 Coder 1.5B on identical inputs](docs/replication.md), the logs scored 58/96 in both formats. Four correct answers were lost and four gained. In the Git test on that model, 31% fewer tokens took almost twice as long.

**[Install for your agent](https://dmoliveira.github.io/glyphwire/install/)** · [Explore the evidence](https://dmoliveira.github.io/glyphwire/#client) · [Two-page brief](output/pdf/glyphwire-brief.pdf) · [LinkedIn slides](https://dmoliveira.github.io/glyphwire/share/) · [Release notes](CHANGELOG.md)

## ⚡ Try it

From your project directory, use [uv](https://docs.astral.sh/uv/getting-started/installation/) to install the skill in one command. Substitute your host from the table below.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.2.1/glyphwire-0.2.1-py3-none-any.whl glyphwire install codex
```

**Want the tool filter too?** Install the CLI with its tokenizer and run a real local stdio test. The test needs no account or model. The first count can download the public tokenizer vocabulary.

```sh
uv tool install "glyphwire[tokens] @ https://github.com/dmoliveira/glyphwire/releases/download/v0.2.1/glyphwire-0.2.1-py3-none-any.whl"
glyphwire selftest
glyphwire config --host codex --demo
```

Expect `"status":"pass"`, 183 → 100 content tokens and failed test ID `7`. The last command **prints** a read-only demo entry. Review and merge it in your host’s MCP settings. It leaves existing connections and permissions untouched.

| Choose the part you want | How to use it |
|---|---|
| Teach a model to answer a menu | `glyphwire install codex`, reload the project, then explicitly invoke the skill. It adds instructions and can cost more than it saves. |
| Shorten named tool results | `glyphwire config --host claude --tool jobs=labels -- /absolute/path/to/server`. Replace the example server and tool with ones you trust. |
| Check your own data without showing its contents | `glyphwire measure --format labels < jobs.log` reports tokens and local conversion time. It never sends the log to a model. |
| Resolve an exact condition | `glyphwire lookup` returns a unique row ID directly. No model call is needed. |
| Find an exact Python name | [`glyphwire symbols --name Cart src/cart.py`](docs/symbol-tool.md) looks only at files you name. Use `config --host codex --symbols src/cart.py` for a read-only server. |

**Other installation options** · [Node.js](docs/install.md#nodejs-skill-only) · [Copy commands by host](https://dmoliveira.github.io/glyphwire/install/) · [Standalone Python file](https://github.com/dmoliveira/glyphwire/releases/download/v0.2.1/glyphwire.pyz) · [Skill ZIP](https://github.com/dmoliveira/glyphwire/releases/download/v0.2.1/glyphwire-skill.zip) · [pip, removal and checksums](docs/install.md)

## 🧩 Host support

| Project skill targets | Tested scope |
|---|---|
| `codex` | On macOS and Debian, Codex CLI discovered the skill, called the demo and delivered the original and compact records. A denied call returned no data. |
| `claude`, `deepseek` | Claude Code in bare mode and DeepSeek Harness in headless mode delivered both sizes. DeepSeek also included the project skill in the first request. |
| `gemini`, `opencode` | Gemini CLI and OpenCode v2 discovered the project skill and connected to the MCP demo. |
| `copilot`, `muse`, `vibe` | GitHub Copilot CLI, Muse Code and Mistral Vibe discovered the skill and registered the demo server. Vibe respected the project trust boundary. |
| `antigravity`, `cline-cli` | Antigravity CLI listed the demo as enabled. Cline CLI registered and removed the exact stdio command. |
| `codex-app`, `cursor`, `cline` | Installer paths verified. Desktop applications remain untested. The available `cursor-agent` identified itself as Grok and enumerated both demo tools. |

[Check your host and version](docs/install.md#host-coverage) · [Compare 12 and 128 records](https://dmoliveira.github.io/glyphwire/install/#delivery) · [Read the setup failures and fixes](docs/delivery.md)

**Did the data reach the next turn?** A local scripted endpoint checked the actual requests from Codex, Claude Code and DeepSeek Harness. The 128-record tool result shrank from 2,179 to 1,168 content tokens. The estimated reduction over both requests in the Codex macOS test was 6.6%. Context, tool lists and client mode matter. These checks made zero inference calls and measure delivery only.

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

**When the model chose the tool**, the [CI workflow](docs/workflow.md) used 23.9% fewer tokens. The 95% interval for time saved was +4.1% to +13.5%. It finished sooner on 57 pairs and later on 39. Individual waits can grow even when the total falls.

**A tie hid eight lost answers.** The mixed agent also gained eight others and made ten extra calls. An early failure can look fast. Every comparison tracks changed answers, additional turns, unsafe proposals, tail latency and paired successes. There is no overall speedup claim.

The table uses a warm Qwen3 4B Instruct 2507 Q4_K_M on a busy Apple Silicon Mac. Each query ran twice with reversed order. Total time is summed within a format. The 95% task-bootstrap interval for time saved on logs was 47.7% to 62.2%. The tool call itself got slower. On the typed lookup test the 99th percentile rose from 2.37 to 2.55 seconds.

[![Interactive Glyphwire research report with measured log savings and links to the individual pairs](docs/report-preview.png)](https://dmoliveira.github.io/glyphwire/)

[Compare CSV, TOON, Caveman and RTK components](https://dmoliveira.github.io/glyphwire/#benchmarks) · [Research and attribution](docs/prior-art.md) · [Results and failures](docs/results.md) · [Offline report ZIP](https://github.com/dmoliveira/glyphwire/releases/download/v0.2.1/glyphwire-report.zip)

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
make demo proof      # Python 3.11+, archived comparisons, no model
make setup           # uv, pinned environment
make check verify    # tests, tokenizer probes and full evidence replay
```

The [reproduction guide](docs/reproducing.md) explains how to run the model, repeat the host checks and verify the public data. The [protocol](docs/protocol.md), [integration examples](docs/integration.md) and [stability criteria](docs/stability.md) explain when to use a format and when to leave data untouched.

## ❤️ Support

[Support Glyphwire via Stripe](https://buy.stripe.com/8x200i8bSgVe3Vl3g8bfO00) · [MIT license](LICENSE) · [Third-party notices](scripts/NOTICE.md)
