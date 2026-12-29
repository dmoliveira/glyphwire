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
