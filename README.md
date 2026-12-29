# Glyphwire

**Can we instruct an AI to use a cheaper vocabulary?** Yes. A host can teach a model that `RB` means “propose reading file B” and `H` means “hold.” It can constrain the reply, validate it and translate it back into an ordinary tool request. The file map stays in the host. The user keeps using their own language.

A small vocabulary helped two bounded jobs on a local Qwen3 4B model. It also lost correct answers on harder tasks. This is a private, reproducible experiment with an opt-in skill, a Python library, a CLI and an offline viewer. Nothing executes a generated command.

## Read the research report

[Interactive report](docs/index.html) · [Two-page PDF](output/pdf/glyphwire-brief.pdf) · [Analysis and limitations](docs/results.md)

Open `docs/index.html` in a browser from your local checkout. Follow 13 experiments, compare 138 combinations of study, task family and baseline, or inspect individual responses. Switch between all attempts and paired successes to see when a faster failure creates a misleading gain.

[![Glyphwire interactive research report with the tool data comparison](docs/report-preview.png)](docs/index.html)

The report works offline. Run `make site` for a standalone ZIP and `make site-check` to verify the HTML. Keep these files private. The report embeds research inputs and model replies. No deployment step is configured.

## What worked

| Workload | Baseline → candidate | Correct attempts | Total tokens | Summed time |
|---|---|---:|---:|---:|
| [Tool data](results/records/report.md) | Repeated JSON keys → automatic column filter | 48 → 48 of 48 | 28,862 → 17,846 **(−38.2%)** | 41.77 → 31.99 s **(−23.4%)** |
| [Read-only routing](results/selection/report.md) | English sentences → two-letter codes | 96 → 96 of 96 | 12,242 → 9,898 **(−19.1%)** | 107.58 → 55.54 s **(−48.4%)** |
| Same routing requests | Terse commands → two-letter codes | 92 → 96 of 96 | 10,630 → 9,898 **(−6.9%)** | 67.33 → 55.54 s **(−17.5%)** |

These are 24 tool-data cases and 48 routing cases, each repeated in reverse format order. The two routing rows compare the same candidate with different controls. The filter always picked standard JSON columns. Sending columns directly produced identical prompts. Bare item IDs used 24 fewer tokens across the entire routing study than two-letter commands. The extra letter identifies the operation.

**The broader agent failed the quality test.** On [40 held-out tasks](results/holdout/report.md) the compact and terse agents each passed 56 of 80 attempts. Compression lost eight successes, gained eight others, took ten more model turns and used 8.85% more tokens. [Fresh code edits](results/confirmation/report.md) dropped from 58 to 40 successes in 72 supported attempts. Keep full instructions, real permissions and independent checks. Avoid automatic edits or a universal prompt rewrite.

See [results and limitations](docs/results.md) for the instruction-only runs, confidence intervals, failures, exact-row replays and timing caveats. Only observable messages and measured local inference are covered. A skill cannot ensure a particular language for [private reasoning](https://developers.openai.com/api/docs/guides/reasoning).

## Try it in a minute

With Python 3.11+ in this directory, no model, API key or package install is needed for the first commands.

```sh
make demo proof
python3 -m glyphwire menu --prompt-only < examples/menu.json
python3 -m glyphwire resolve < examples/reply.json
python3 -m glyphwire columns < examples/records.json
```

The [compact viewer](results/index.html) provides a second way to scan all pairs in a list. The [vocabulary panel](docs/vocabulary.png) shows why `RJ` costs more than `RK` on two of the three tokenizers.

For exact token counts, tests and full replay, install [uv](https://docs.astral.sh/uv/) and run the following.

```sh
make setup
make check
make verify
.venv/bin/python -m glyphwire vocab read
.venv/bin/python -m glyphwire request --tool checks --stats < examples/request.json
```

The [reproduction guide](docs/reproducing.md) covers the optional local model, one-command smoke check, full runs and the paired evaluator. The first tokenizer run downloads its vocabulary files.

## Use the vocabulary

```python
from glyphwire import Selection

menu = Selection("read", {"A": "src/cache.py", "B": "src/invoice.py"})
request = menu.request("Which file handles invoices?")
# Send request["messages"] and, on a compatible backend, request["grammar"].
proposal = menu.accept("RB")   # Example of a complete model reply.
assert proposal.as_dict() == {"op": "read", "ref": "B"}
```

Use `menu.instruct(question)` when only text instructions are available. The host must check the response, permission, request identity and file mapping. The [Codex skill](skills/glyphwire/SKILL.md) is linked into this repository with implicit invocation disabled. Ask for `$glyphwire` explicitly with a concrete menu. No global hooks or settings are changed.

- [Integration and examples](docs/integration.md) cover commands, live demos, prompt-only menus, handoffs and the request preprocessor.
- [Protocol and trust boundaries](docs/protocol.md) define the grammar, bindings, literal escaping, record types and refusal handling.
- [Benchmark evidence](docs/results.md) links raw model replies, prompt hashes, configurations, failed pilots and comparisons.
- [Reproduction](docs/reproducing.md) explains how to run, verify and extend the experiments locally.
