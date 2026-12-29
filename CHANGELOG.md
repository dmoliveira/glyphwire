# Glyphwire 0.3.0 · 29 December 2026

[Read the tables](https://dmoliveira.github.io/glyphwire/summary/) · [All 32 primary comparisons](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/summary/README.md) · [Explore the CLI trials](https://dmoliveira.github.io/glyphwire/native/) · [Choose your client](https://dmoliveira.github.io/glyphwire/install/)

## What the new measurements show

Three additional trials bring the archive to **10,876 scored attempts**. The new trials use a real Claude Code CLI with a local Qwen3 4B model. Every attempt includes startup, tool execution, inference and exit. The machine was shared and busy. These measurements do not predict hosted pricing or speed.

| Task | Correct before → after | Total tokens | Elapsed time | What changed |
|---|---:|---:|---:|---|
| [Python repair](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/native-results.md) | 22 → 16 of 64 | −32.4% | −9.4% | Six losses and three extra-turn flags. Timing was inconclusive. |
| [Python definition search](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/navigation.md) | 72 → 74 of 74 | −33.9% | −6.7% | The full JSON index missed the ambiguous name. An exact-text tool also scored 74/74. Timing was inconclusive. |
| [Ruff diagnostics](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/diagnostics.md) | 42 → 46 of 48 | −68.1% | −3.7% | The field table caught two more duplicate names in both sweeps. Timing was inconclusive. Ruff concise was fastest at 42/48. |

The original 29 studies remain intact. In one [model-selected CI workflow](https://dmoliveira.github.io/glyphwire/#workflow), Glyphwire used 23.9% fewer tokens and 8.7% less elapsed time, with 96/96 correct in both formats. The paired 95% interval for time saved was 4.1% to 13.5%. Compare only within each task.

## What you can try

- `glyphwire selftest --host codex` runs the generated demo command and checks restoration without opening a client or using a model. Substitute another [supported configuration](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/install.md#local-mcp-servers). The Gemini demo now wraps the data in an object after a legacy array failed.
- `glyphwire measure --format fields < diagnostics.json` measures an optional nested table that stores constants once. For a known tool, use `--tool lint=fields`. Set `--startup-wait` on the generated entry to change the initial tokenizer wait. The default is five seconds. No global setting, model permission or prompt is changed.
- [`glyphwire edit-select`](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/edit-selection.md) checks a trusted menu without executing or writing Python. It withholds a preview and asks for a distinguishing input if rules in its bounded grammar disagree. A case outside that grammar still defeated the check.
- [Six actual CLIs](https://dmoliveira.github.io/glyphwire/install/#delivery) delivered original and compact responses to a scripted provider. Across three versions 76 checks restored every record and 14 approval denials returned no records. No model ran in these delivery checks. Desktop editors and Windows remain unverified.
- The new three-page PDF, [Excel workbook](https://dmoliveira.github.io/glyphwire/summary/glyphwire-results.xlsx), single-file CLI explorer and CSV complement the original report and eleven-page [LinkedIn carousel](https://dmoliveira.github.io/glyphwire/share/). The CSV covers 380 comparisons in both scoring scopes. [Column definitions](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/reproducing.md#using-the-combined-csv) explain overlapping rows.

## Quick start

Install the CLI and optional tokenizer using [uv](https://docs.astral.sh/uv/getting-started/installation/). The first token count may fetch public vocabularies. For an existing installation, pass `--upgrade` to `uv tool install`.

```sh
uv tool install "glyphwire[tokens] @ https://github.com/dmoliveira/glyphwire/releases/download/v0.3.0/glyphwire-0.3.0-py3-none-any.whl"
glyphwire selftest --host codex
glyphwire config --host codex --demo
```

The last command prints a proposed entry. Review it before merging it into your client's settings. To install only the optional reply skill in the current project, use the following.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.3.0/glyphwire-0.3.0-py3-none-any.whl glyphwire install codex
```

[Reproduce](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/reproducing.md) · [Research and attribution](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/docs/prior-art.md) · [MIT](https://github.com/dmoliveira/glyphwire/blob/v0.3.0/LICENSE) · [Support via Stripe](https://buy.stripe.com/8x200i8bSgVe3Vl3g8bfO00)

# Glyphwire 0.2.1 · 29 December 2026

[Install by host](https://dmoliveira.github.io/glyphwire/install/) · [Interactive client check](https://dmoliveira.github.io/glyphwire/install/#delivery) · [29 live experiments](https://dmoliveira.github.io/glyphwire/) · [LinkedIn slides](https://dmoliveira.github.io/glyphwire/share/)

## Native configurations and live client checks

- Print a DeepSeek Harness patch, a Mistral Vibe TOML entry or a Cline CLI transport with `glyphwire config --host deepseek --demo`, substituting `vibe` or `cline-cli` as needed. Configuration is printed for review. Your existing servers and tool permissions stay in place.
- Add `--required` for a Codex server that must be ready on the first turn. An optional server missed the initial request on a fresh Debian VM. A required server can stop startup when unavailable. The permission check remains separate.
- Test real deliveries with Codex CLI, Claude Code in bare mode and DeepSeek Harness in headless mode. A scripted endpoint requested the read-only demo, validated tool IDs, inspected the next request and verified every recovered row. A separate Codex denial case returned no data. The [client report](https://github.com/dmoliveira/glyphwire/blob/v0.2.1/docs/delivery.md) includes the setup failures and checks for both result sizes.
- Across 128 synthetic records the tool text fell from 2,179 to 1,168 tokens. In the macOS Codex case, the same change reduced the estimate for both requests together by 6.6%. The comparison uses a common tokenizer on visible JSON. No model ran in these delivery tests. They say nothing about hosted charges or latency.
- The [original model comparisons](https://github.com/dmoliveira/glyphwire/blob/v0.2.1/docs/results.md) are unchanged, including the smaller model’s regressions. The release includes the MIT-licensed wheel and standalone CLI, skill ZIP, offline report, two-page brief, eleven slides in PDF and PNG formats, preview image, draft post and checksums.

## Quick start

Use [uv](https://docs.astral.sh/uv/getting-started/installation/) in your project. The full tool includes the optional tokenizer. A first count may fetch public vocabularies.

```sh
uv tool install "glyphwire[tokens] @ https://github.com/dmoliveira/glyphwire/releases/download/v0.2.1/glyphwire-0.2.1-py3-none-any.whl"
glyphwire selftest
glyphwire install codex
```

Only want the skill? Use the following command in a fresh project.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.2.1/glyphwire-0.2.1-py3-none-any.whl glyphwire install codex
```

The skill teaches compact proposals. To reduce selected tool results, use the optional MCP integration. Check the [host matrix](https://github.com/dmoliveira/glyphwire/blob/v0.2.1/docs/install.md#host-coverage) for the scope of each test. Windows and desktop editors remain unverified.

[Reproduce](https://github.com/dmoliveira/glyphwire/blob/v0.2.1/docs/reproducing.md) · [License](https://github.com/dmoliveira/glyphwire/blob/v0.2.1/LICENSE) · [Support via Stripe](https://buy.stripe.com/8x200i8bSgVe3Vl3g8bfO00)

---

# Glyphwire 0.2.0 · 29 December 2026

[Install by host](https://dmoliveira.github.io/glyphwire/install/) · [Interactive report](https://dmoliveira.github.io/glyphwire/) · [Shareable slides](https://dmoliveira.github.io/glyphwire/share/) · [MIT license](https://github.com/dmoliveira/glyphwire/blob/v0.2.0/LICENSE)

## What's in this release

- **Agent skill and CLI.** Install an explicit choice vocabulary, preview the paths, check the installation and remove managed copies. A host can offer a menu, validate a reply like `RB`, and keep permissions and execution outside the model.
- **Tool results.** Wrap selected local MCP tools, measure the token cost before and after, and keep unsupported responses unchanged. Try the included read-only stdio demo with `glyphwire selftest`.
- **Direct lookups.** Resolve unique typed conditions and exact Python definitions without generation. The optional `find_symbol` server indexes a bounded list of explicit files at startup. Restart it after edits.
- **Evidence.** Explore 29 studies with 10,020 scored attempts and 11,566 model turns. Compare 350 paired results in two scopes, including lost successes, new unsafe proposals, extra turns, tail latency and timing intervals. The archive preserves failures and simple controls.

## Two different measurements

| Local Qwen3 4B workload | Correct in each format | Fewer total tokens | Less total time | 95% interval for time saved |
|---|---:|---:|---:|---:|
| [Model selected the CI tool](https://dmoliveira.github.io/glyphwire/#workflow) | 96/96 | 23.9% | 8.7% | 4.1–13.5% |
| [Driver called the log tool through Codex MCP](https://dmoliveira.github.io/glyphwire/#client) | 96/96 | 67.0% | 56.0% | 47.7–62.2% |

Each study used 48 generated questions in two orders. The first used the Python OpenAI Agents SDK and counted planning, tool use and the answer. It finished sooner in 57 of 96 pairs. Both used a warm local model on a shared Mac. Neither measures a hosted Codex model or a complete developer session.

Only seven primary comparisons passed every check. [Qwen2.5 Coder 1.5B](https://github.com/dmoliveira/glyphwire/blob/v0.2.0/docs/replication.md) lost prior successes in all three repeats. The mixed coding comparison lost eight correct answers, gained eight others and needed ten extra turns. Start with a read-only task and check the answer independently. A skill on its own can cost more than it saves.

## Try it

With [uv](https://docs.astral.sh/uv/getting-started/installation/) in a project, install the skill for Codex or substitute a different target from the guide.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.2.0/glyphwire-0.2.0-py3-none-any.whl glyphwire install codex
```

For the CLI with token counting and the MCP adapter, use this instead.

```sh
uv tool install "glyphwire[tokens] @ https://github.com/dmoliveira/glyphwire/releases/download/v0.2.0/glyphwire-0.2.0-py3-none-any.whl"
glyphwire selftest
glyphwire config --host codex --demo
```

The demo may fetch public tokenizer tables on first use. It requires no model account. Configuration is printed for review. No global settings or tool permissions change.

## Downloads and checks

- The wheel requires Python 3.11+. The optional `tokens` extra supplies token counting. The standalone `glyphwire.pyz` supports the core CLI and skill installation with Python alone. The skill ZIP needs no Python.
- The report ZIP opens offline. The two-page brief, eleven-page LinkedIn PDF, PNG slide ZIP, preview graphic and draft text are separate downloads. Compare files with `SHA256SUMS`.
- The [host matrix](https://github.com/dmoliveira/glyphwire/blob/v0.2.0/docs/install.md#host-coverage) distinguishes placement, discovery, registration and real calls. The package suite exercised the wheel and zipapp on macOS with Python 3.11 through 3.15. Desktop applications and other operating systems need separate verification.
- [Reproduce the tests](https://github.com/dmoliveira/glyphwire/blob/v0.2.0/docs/reproducing.md) · [Research and third-party controls](https://github.com/dmoliveira/glyphwire/blob/v0.2.0/docs/prior-art.md) · [Support via Stripe](https://buy.stripe.com/8x200i8bSgVe3Vl3g8bfO00)
