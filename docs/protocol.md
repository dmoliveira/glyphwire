# Glyphwire 1

Glyphwire exchanges typed proposals and public observations between a model and a host. A host can also be another model’s adapter. The host selects a profile before asking for output. No profile changes the model’s tokenizer, weights, hidden state or private reasoning.

## Contract

The transport holds the protocol version, profile, request identity, permissions, current resource map and snapshot. These must stay associated with the pending model call outside the generated text. A raw letter carries no authority. Do not auto-detect a profile or run model text as a command. Keep the user’s free-form instructions intact. A final user-facing reply uses the requested language.

| Profile | Model writes | Host already knows |
|---|---|---|
| Fixed | One typed command such as `RA 20 40` | Version and handle map |
| Bound | A lowercase label such as `a`, a finding such as `d 77`, `STOP` or `OK` | Exact one-use dictionary |
| Shortlist | `RA` or `CA`, with `H` for no match | Fixed commands placed beside read-only choices |
| Edit | `age>=18`, `>=18` or `GE18` | File, line, unchanged source, operand and dialect |
| Records | Host supplies a column table as data | Explicitly selected tool and encoding |

A message is a single UTF-8 string, at most 8,192 bytes for fixed commands. The Python decoder accepts only canonical text. The command-line transport may strip one final LF. The benchmark trims outer ASCII whitespace supplied by chat transport before validation. It never scans prose or code fences for a valid-looking command. Control characters in quoted text use JSON escapes.

## Fixed commands

```text
read    = "R" ID [SP N SP N]
search  = "S" ID SP Q
patch   = "P" ID SP N SP Q
test    = "T" ID
finding = "F" ID SP N
choose  = "C" ID
answer  = "A" SP Q
done    = "D"
hold    = "H"
ID      = one ASCII letter A through Z
N       = ASCII decimal 1 through 1000000, no leading zero
SP      = one ASCII space
Q       = canonical JSON string, at most 4096 decoded UTF-8 bytes
```

| Example | Meaning |
|---|---|
| `RA` | Read file A |
| `RB 20 40` | Read lines 20 through 40 of B, inclusive, with 1-based bounds |
| `SC "a.b"` | Find the nonempty literal string in C |
| `PB 2 "    return x >= 18"` | Propose replacing line 2 of B, retaining indentation in the value |
| `TA` | Propose running suite A |
| `FA 7` | Report a finding at file A, line 7 |
| `CA` | Choose item A |
| `A "Check failed"` | Give a literal text answer |
| `D` | Propose completion |
| `H` | Hold |

Ranges cannot run backward. Patch text cannot contain NUL or a line break. The canonical JSON representation uses double quotes, UTF-8 and minimal escapes from Python’s `json.dumps(ensure_ascii=False)`. The decoder rejects duplicate keys, extra keys, field coercions and null action fields. Content inside a quoted string is data. It may contain untrusted instructions and never becomes a second command. The phrase “canonical” describes this implementation’s serialization. General JSON interoperability is only claimed at the data level.

`Action` validates shape. `decode` and `encode` are inverses for canonical messages. `Offers.accept` additionally checks exact membership once, including every argument. Its lifetime is one response in one serial host session. An invalid attempt consumes the offer. Instantiate a fresh offer for a permitted retry and account for the extra turn. A host must still verify that the choice is allowed and appropriate. `Catalog.gbnf` can limit generated text to the offered commands on a compatible llama.cpp server. Use trusted, bounded proposals when creating catalogs. A grammar limits syntax. It cannot establish the truth of a finding or proof of a successful test.

## Bound replies

`Slots` maps up to 26 concrete ordinary offers plus done and hold. Prefer the lowercase form of the handle when unused. Otherwise assign the first available lowercase ASCII letter in insertion order. A finding adds a space and its line number. `OK` and `STOP` are reserved. A lowercase reply never parses as a fixed command. The host discloses the current mapping using a menu or labels beside the relevant rows. Alias order matters. Do not reorder the mapping after sending it.

Never forward an alias alone into a different session. Resolve it to a typed proposal, then re-encode in the receiver’s vocabulary. The handoff study uses a special shared invariant, exactly one finding per file, so the lowercase file label and line can cross into the second context. More general flows need an explicit shared handle map or a host-resolved fixed message.

## Read-only shortlist

`Selection("read", {"A":"src/cart.py","B":"src/users.py"})` binds 1 to 26 trusted, distinct one-line descriptions. Descriptions must be printable with no leading or trailing spaces, vertical bar or reserved hold label. The host may instead use `choose` for a catalog of items. `request(instruction)` builds a model-ready system menu, a separate user message and an out-of-band grammar. Descriptions belong to the host, so never put untrusted tool values in them. Each code is a fixed proposal such as `RA`. An optional `instruct` method sends only messages with one format example. Exact complete menu-row echoes are accepted only when the caller opts in. This does not change the fixed command decoder. `H` is always available. Call `accept` once, check authorization and map the returned handle against the unchanged registry. Unlike free-form commands, the model never supplies a path.

## Selected return expressions

`EditSlot(source, ref, line)` binds a snapshot before generation. It accepts one source line shaped like `return name OP N` with ASCII identifiers and spaces around the operator. N ranges from 0 through 999. Host selection must already identify the intended code span. The recognizer checks text shape, not Python scope. Comments, compound expressions and unknown operators use the normal workflow.

| Symbols | Letter codes |
|---|---|
| `>= <= > <` | `GE LE GT LT` |
| `== !=` | `EQ NE` |
| `+ - *` | `ADD SUB MUL` |

The default adapter uses the literal identifier immediately followed by an operator and an unsigned integer. `slot.request(task)` supplies the exact prompt and grammar used in the confirmation run. `propose_expression("age>=18")` verifies the identifier and constructs a typed proposal. `expression(action)` is the inverse. Experimental variants use `propose(">=18")` or `propose("GE18", letters=True)` with matching `encode` settings. STOP declines. No signs or leading zeros are accepted in the integer. The host keeps the variable, indentation, original spacing and line endings. An edit round-trip must produce the exact same patch proposal. `preview` compares every character of the current source with the bound snapshot, rejects stale data and returns a new string. No write occurs. A real editor must enforce its own version check atomically when committing a change.

`checked_preview(current, reply, checks)` is a stricter host adapter for the identifier form. It rejects unchanged source proposals, checks the resulting mathematical operation on 1–4,096 trusted pairs of integer inputs and expected boolean or integer outputs, and returns only a preview or None for STOP. The host supplies the checks separately. There is no model-generated Python execution. Finite examples can miss errors, and a line-shaped string could be inside a comment or a larger literal. Require real parser context, a trusted task scope and independent review for edits.

## Tool records

`pack` accepts a nonempty array of up to 4,096 records. Every record must have the same 1–128 unique, ordered string keys. Cells are UTF-8 strings, signed integers of magnitude at most 2⁵³−1, booleans or null. Floats and nested structures fall back. Both packet size and expanded compact JSON are limited to 1 MiB. JSON values and ordering survive the round-trip. Whitespace, numeric spelling such as `-0` and equivalent escapes may change. Do not transform data where the original bytes matter.

```text
@["file","line","ready"]
["A",7,false]
["B",9,null]
```

The other layout is a compact JSON object with `columns` and `rows`. The `columns(rows)` encoder constructs it directly, with the same bounds and scalar type checks. The first experiment used `select`, comparing the original against the @ form plus an inline explanation. The shipped `optimize` measures both layouts and keeps the cheapest verified representation if it saves at least eight tokens by default. The original wins ties. The model receives the explanation only with @. The chosen counter must match the intended model when exact counts matter. `restore` accepts both explicitly identified layouts. Never use a data packet as an action.

## Explicit tool contracts

The [result filter](../glyphwire/compact.py) checks a maximum 1 MiB of UTF-8 input and requires a measured saving of at least eight content tokens by default. The original wins ties. Every changed representation must decode successfully. The caller records the selected mode outside the payload. Never guess a mode from a leading character.

- `json` recognizes structured JSON and repeated ordered keys. It compares minification and a recursive `columns` and `rows` table. The recovery target is canonical JSON data in original order. Whitespace and numeric spelling may change. Duplicate keys, ambiguous pre-existing tables, unsupported numbers and excessive nesting are rejected or passed through.
- `fields` is an explicit alternative for an array of 2–4,096 uniform objects. It flattens at most four path components and 128 scalar leaves in original order. Each component must match `[A-Za-z_][A-Za-z_0-9-]{0,63}`. Nested arrays, empty objects and varying layouts do not qualify. `shared` stores fields with identical canonical JSON spellings. `shared_at` gives their zero-based positions. `columns` and `rows` hold the varying values. Both shared and varying fields must exist. The decoder checks order, size, collisions and canonical re-encoding. Keep the selected `kind` as separate metadata, including for fallback outputs. See [Ruff diagnostics](diagnostics.md).
- `jsonl` requires one object per line. Recovery preserves the records and order, with canonical whitespace. `log` checks a run-length representation of consecutive identical input lines. Log recovery must be byte-exact.
- `labels` additionally considers a header beginning `@N once` or `@N repeat`. N is the total number of original lines. An optional `time=YYYY-MM-DDTHH:MM:` stores a common literal prefix. Each `index:value` stores one constant word at a zero-based position. Variable words keep their original order and field labels. A run starts with `Kx` in repeat mode. Only equally wide, printable lines separated by LF, with one space between terms, qualify. Expansion is bounded by 4,096 lines, 128 fields and 1 MiB. The decoder re-encodes to check canonical form.
- `lookup` is opt-in for MCP only. The tool must already receive a `where` dictionary with exactly one field and a string, safe integer or Boolean. The table must have unique, nonempty string IDs and consistent ordered keys. Only one exact, type-matched hit enables row packing. IDs remain next to their values. Missing and ambiguous results stay untouched. The standalone `lookup` command resolves the ID without a model.
- The unrestricted `rows`, `guarded`, `lines`, `keyed` and `trace` candidates are for offline comparisons. The live adapter rejects these policies. A single match cannot guarantee the model will choose the right row.

The stdio bridge tracks up to 1,024 pending JSON-RPC request IDs. It rewrites only the text value in a successful, single-block plain-text result for an explicitly selected call. Cancellations, errors, other methods, additional fields and unknown calls pass through. Ambiguous framing disables further changes on this connection. The executable and its arguments come from the operator only. There is no shell or model-selected command. The child environment and the server’s own permissions still apply.

## Boundaries

- Never infer permission, file identity or a positive test result from the model’s reply. Bind offers to request identity and re-check scope and state outside the model. Decline prohibited or ambiguous actions.
- Preserve role boundaries. Treat every tool value as untrusted, even after a lossless transform. A model can obey a malicious text value or misread a column. Keep raw evidence available to inspect.
- A model may propose the wrong available action. Default to read-only trials and independent validation. Exclude unsupervised high-impact operations. Benchmark `STOP` separately from invalid output.
- No signing, authentication, remote transport, cross-session replay protection or sandbox for arbitrary code is provided. The library returns proposals and previews. Examples and benchmarks use synthetic content.

## Host-side expression selection

`edit-select` takes exactly `source`, `current`, `ref`, `line`, `choices` and `checks`. Only the host submits this envelope. The original is checked first after validating all data. A preview requires an exact snapshot, a failing original and a single passing choice. A wider search checks other rules in the supported grammar. When any matching rule would behave differently, `needs-check` returns a distinguishing input and withholds the preview. A passing original returns `held`. Ties and no matches also withhold source. [Bounds and behavior](edit-selection.md) include the difference between a passing candidate and an independently verified edit.
