# Integration guide

Use one format at a time. Keep free-form requirements, permissions, evidence, negative constraints and the final human response intact. Model text has no execution privileges.

## Ask the model to speak the vocabulary

When the caller can construct messages, it can teach a small vocabulary inline. One complete read-only prompt looks like this.

```text
SYSTEM
Match the request to one entry. Reply only with the exact command on the left.
RA | src/cart/apply_coupon.py
RB | src/mailer/welcome.py
RC | src/calendar/timezone.py
H | none of these

USER
Find where a discount voucher reduces the basket total.
```

A correct response is `RA`. The host can resolve it to `{"op":"read","ref":"A"}`. A different user instruction gets a new binding. Never use an item name from an untrusted source as a system instruction. Keep the authoritative mapping and the original input for review.

```python
from glyphwire import Selection

paths = {"A": "src/cart/apply_coupon.py", "B": "src/mailer/welcome.py",
         "C": "src/calendar/timezone.py"}
pending = Selection("read", paths)
request = pending.request("Find where a discount voucher reduces the basket total.")
print(request["messages"])
print(request["grammar"])
action = pending.accept("RA")  # Replace the sample with one complete model reply.
print(action.as_dict())
```

[Run the real loopback example](../examples/local_route.py) with `python -m examples.local_route` after starting the [local server](reproducing.md). `Selection` offers only reads or choices and an unconditional hold. Reject incomplete generations. Each accepted or malformed attempt consumes its pending offer. Retrying requires a new one. The app must independently check access and the current mapping. This library has no shell or filesystem dispatcher.

With a backend that supports a compatible grammar, send `request["grammar"]` outside the prompt to limit the allowed response. Otherwise send just the messages, parse strictly and handle invalid output. The grammar shown here uses [llama.cpp GBNF](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md). A hosted model may need a different response format. Measure that provider's actual schema and response overhead.

### JSON input from another host

```sh
python3 -m glyphwire menu < examples/menu.json
python3 -m glyphwire menu --prompt-only < examples/menu.json
python3 -m glyphwire resolve < examples/reply.json
```

These three examples work without a model. A host supplies a read-only operation and a trusted item map. The first command returns messages and a grammar. The second uses `Selection.instruct` with a format example and no grammar. To resolve a model response, keep the same map and operation, then replace only the request field with the model's literal reply. Use `resolve` once in a host-managed pending request. A new CLI process cannot remember which request has already been consumed.

An optional `--allow-echo` for `resolve` or `allow_echo=True` for `Selection.accept` accepts the exact *complete* offered row, such as `RB | src/invoice.py`. A mismatched label, extra sentence or trailing command is still rejected. This opt-in form is for trusted read-only menus only. It changes which proposals reach your validator. It can admit a wrong selection, including one that should have been declined. The [offline echo analysis](../results/instructions/echo.json) is separate from the live strict-parser results.

### Choose tokenizer-compatible handles

```sh
.venv/bin/python -m glyphwire vocab read
.venv/bin/python -m glyphwire vocab test --encoding o200k_base
```

The first command computes the intersection for two encodings. A full reply such as `RA` may cost one token even though it includes both an operation and a file handle. The CLI tests complete opcode pairs, not individual characters. `one_token_ids` also accepts a custom local tokenizer counter. Count complete prompts separately because surrounding characters can affect tokenization.

```python
from glyphwire import Selection, bind, counter, one_token_ids

ids = one_token_ids("read", counter("o200k_base"), counter("cl100k_base"))
registry = bind(["src/tax.py", "src/invoice.py"], ids)
pending = Selection("read", registry)
```

Compile once for a known tokenizer. Only use these IDs for new bindings. `bind` rejects insufficient capacity instead of dropping options. Preserve the original workflow if the task exceeds the codebook. The ordinary fixed commands remain valid even when they take multiple tokens.

### Optional Codex skill

Run `glyphwire install codex` from the target project. `glyphwire doctor codex` checks the installed files. The [host guide](install.md) covers the other targets and how to remove the project copy. A loader can discover the skill without the model following the requested format. Require a trusted host to validate and bind each reply.

The repository links `.agents/skills/glyphwire` to [a short instruction file](../skills/glyphwire/SKILL.md). Its [policy](../skills/glyphwire/agents/openai.yaml) disables implicit invocation. In a Codex session opened in this checkout, an explicit test is possible with this prompt.

```text
$glyphwire
Use this fixed menu for a hypothetical read-only proposal. Do not run a tool.
RA = src/cache.py
RB = src/invoice.py
H = no match or no permission
Which file should be inspected for invoice calculations?
```

The intended visible reply is `RB`. A skill is instruction, so keep the host validator. The live runs used the prompt and grammar generated by the library on a local model. They do not measure Codex's skill loading, hosted model behavior or pricing. The [Codex skill guide](https://learn.chatgpt.com/docs/build-skills) documents scoped discovery, symlinks and explicit invocation. On systems without Git symlink support, the instruction file itself still works as a reference.

The [Codex hook reference](https://learn.chatgpt.com/docs/hooks) describes adding developer context or blocking at prompt submission. Adding a second, compressed version there would still leave the original request in context. No global hook or config file is required. For a tool you own, return compact results at the source or transform the request in your host before inference. Preserve provider-native tool names, schemas, IDs and permission checks. Do not replace the native API with raw letters unless your adapter translates those letters.

OpenAI's [reasoning guide](https://developers.openai.com/api/docs/guides/reasoning) distinguishes internal reasoning tokens from visible outputs. Instructions can govern emitted decisions, reply formats, factual checkpoints and handoffs. This experiment cannot inspect or enforce a language for private reasoning. No chain-of-thought data is requested or recorded.

## Filter repeated tool data before sending it

When the tool itself produces rectangular rows and the consumer accepts a table, use `glyphwire.columns(rows)` or `python3 -m glyphwire columns < examples/records.json`. This validates the supported scalar types, order and size and emits one JSON object containing `columns` and `rows`. No tokenizer is required. Use `restore` or `python3 -m glyphwire unpack` to recover the rows. Direct encoding always uses the requested representation, which can cost more for small inputs.

For mixed tool output, the optional automatic filter compares token costs before acting.

```sh
.venv/bin/python -m glyphwire request --tool checks --stats < examples/request.json
.venv/bin/python -m glyphwire filter --stats < examples/records.json
```

`request` reads one host-built chat envelope. Only string content in named `role=tool` messages is eligible. Repeat `--tool` to allow another exact name. Names and roles must come from the application. Payloads with missing names, duplicate keys, unsupported data or excessive size pass through. All unselected request bytes are preserved. `filter` reads one raw tool value and needs a caller that has already checked its origin. Diagnostics go to stderr. A nonzero exit means the caller should retain the original input or stop.

Use the warm Python API for an agent loop.

```python
from pathlib import Path
from glyphwire import counter, filter_request

original = Path("examples/request.json").read_bytes()
result = filter_request(original, tools={"checks"}, count=counter("o200k_base"), minimum=8)
print(result.changed, result.saved)
payload_for_your_client = result.body
```

`saved` estimates only the transformed content at the selected tokenizer. It excludes provider wrappers and any prompt cache. The filter includes its inline legend when one is necessary. It tries a standard JSON column table and a line format, checks the decoded value and chooses only a measured improvement. See [the protocol](protocol.md) for exact type limits and the distinction between data and byte equality. Do not send compressed output to a tool expecting its original schema. Recompute transport length and sign only the final request when applicable.

If your integration cannot embed Python, `glyphwire stream` processes newline-delimited JSON **strings**, one tool result per string. Each output line is also a JSON string. This keeps the tokenizer loaded. Treat an oversized or malformed frame as a transport failure. Never discard raw evidence or use saved token counts as a correctness test. A provider with a warm cached prefix can see higher uncached work if you rewrite earlier history. Transform new tool results once, keep the encoded prefix stable and measure cache hits.

## Local tools, chat adapters and exact lookups

The [MCP quickstart](install.md#local-mcp-servers) includes a local demo and commands to generate per-host entries. The adapter runs between an existing client and one explicitly configured stdio server. Choose the policy for each tool. Use `glyphwire measure --format labels < jobs.log` to estimate the content change before deploying it. Measure the host’s actual token usage after deployment.

A chat gateway can send a bounded, complete JSON envelope through `glyphwire request --tool jobs --format labels` before submitting it to the provider. The CLI accepts stdin and returns the adapted envelope on stdout. For a warm long-running process, use the Python interface directly. Keep user messages and instructions unchanged. Neither interface signs requests, hosts a proxy, modifies stored transcripts or changes a model’s internal computation.

When the task is equality, avoid inference altogether.

```sh
printf '%s\n' '{"rows":[{"id":"A","status_code":409},{"id":"B","status_code":429}],"where":{"status_code":429}}' | glyphwire lookup
```

This returns `{"id":"B"}`. A missing result returns `{"id":null}`. Ambiguous or malformed input produces a nonzero exit. If an existing MCP tool accepts the condition and still needs to show the whole table, `--tool entries=lookup` changes the representation only after finding one matching row. It does not filter out other rows or introduce a new argument.

For operational logs, compare `--format log` for exact adjacent repeats with `--format labels` for stable fields. `glyphwire compact --format labels --stats` prints only the data on stdout and mode and counts on stderr. Save the returned mode for `glyphwire expand --kind labels` or `--kind runs`. If the result is `small` or `unsupported` the original data was used. Retain the original separately if you need exact byte provenance.

### Ask a narrow question first

For a literal top-level Python name in explicitly selected files, use [`find_symbol`](symbol-tool.md). The direct command returns the same JSON as the optional MCP tool. If an ordinary source or database query already supplies the needed result, avoid asking the model to reproduce it. A compact answer is only meaningful within the agreed scope.

The [CI loop](workflow.md) uses a real Python Agents SDK runner and a local model. Its two named tools expose generated test logs only. [The application code](../bench/loop.py) shows how to use the same model and schemas with either a direct stdio command or the selected Glyphwire wrapper. The SDK is an optional test dependency.

## Exchange public work state

A coordinator can collect `FA 7` (“finding in file A at line 7”), confirm the handle and pass the single fact into an independent agent session. The receiver needs the same mapping or a fresh host translation. `Slots` provides local one-response aliases for concrete actions. A lowercase alias such as `a` expires after its request. `Catalog` provides fixed commands and a grammar. See [the scripted round-trip](../examples/session.py) and [the live alias example](../examples/local_pick.py).

Keep exact literals such as evidence lines and code in the host. A fact label cannot convey severity, uncertainty or a quoted diagnostic unless the shared binding includes that information. If the receiver needs this context, send it verbatim or use an explicit reference that the receiver can resolve. Ask for a status or result, never private reasoning.

## Preview a selected expression

```sh
python3 -m glyphwire edit-prompt < examples/edit-input.json
python3 -m glyphwire edit-preview < examples/edit-review.json
```

The first command emits messages and a grammar. The second uses a sample reply and three independent boundary checks. In a live integration, only `reply` comes from the model. Keep `source`, `current`, `ref`, `line` and `checks` in the host. The example tests ages 17, 18 and 19. The command returns a preview or a hold. A stale snapshot, wrong variable, malformed expression, no-op or failed check rejects the proposal. It never writes to disk. See [the live edit demo](../examples/local_edit.py).

The fresh edit experiment found substantial errors. The stricter example-based validator was added after the study. It **cannot** detect every unsupported request, guarantee semantic correctness or replace code review. Use this adapter for experiments only.

## When choices and tests already exist

Use `glyphwire edit-select < examples/edit-select.json` or `EditSlot(...).select_preview(current, choices, checks)` before calling a model. The host owns all inputs. A unique passing preview can still be a bad change. Keep independent tests, review and permissions in the normal workflow. [See the four decisions and a counterexample](edit-selection.md).

## Is a translator needed?

For a known menu the host can issue and resolve codes deterministically. A translation model would add a call, a second failure mode and more tokens. Test that design only where the interface starts as unstructured text that the host cannot represent. In any follow-up, charge the translator's input, output, latency, retries and any fallback to the main model. Preserve user instructions and compare the final work against the same tasks without translation. No Luna model or additional translation service was required for this implementation.
