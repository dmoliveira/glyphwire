# Verified reads for coding agents

[Explore the results](https://dmoliveira.github.io/glyphwire/reads/) · [CSV](read-results.csv) · [Protocol and references](../read-protocol.md) · [Reproduce](reproduce.md) · [Install](../install.md)

A job called `linux` failed and then passed. “Which job failed?” might mean any attempt, or only the last attempt. If both questions have the same answer, the host can return it immediately. If the answers differ, ask which scope the user means. A smaller language works best when the application can check what the symbols mean.

## Try it without a model

Run this in a terminal with [uv](https://docs.astral.sh/uv/getting-started/installation/). It downloads a small Python package on first use. The five checks run locally.

```sh
uvx --from https://github.com/dmoliveira/glyphwire/releases/download/v0.4.0/glyphwire-0.4.0-py3-none-any.whl glyphwire read --demo
```

For the rest of the examples, install the CLI with `uv tool install https://github.com/dmoliveira/glyphwire/releases/download/v0.4.0/glyphwire-0.4.0-py3-none-any.whl`. If you already have the CLI with the optional tokenizer, keep that installation and upgrade it using the [full command](../install.md). You can also run `python3 glyphwire.pyz` in place of `glyphwire` with the [standalone download](https://github.com/dmoliveira/glyphwire/releases/download/v0.4.0/glyphwire.pyz).

| Reply | What the host can do |
|---|---|
| `{"status":"answer","value":"linux"}` | Render the typed value. Keep it as data. |
| `{"status":"missing"}` | Report that a complete, well-formed snapshot contains no match. |
| `{"status":"defer","reason":"scope"}` | Ask which attempts count. A hold is never an answer. |
| Other `defer` reasons | Check the evidence or ask for a supported question. Do not guess from partial data. |

These are read-only operations. Never pass a returned ID to a shell, treat a match as permission or apply this shortcut to an edit. A malformed input stream, bad configuration or unreadable file can also end the CLI with a nonzero status. Treat that as a failed read.

## Choose how the question gets authorized

| Who knows the question? | Start here |
|---|---|
| The application already knows it | Use `checked_read` or `ReadContract`. The application can render the result without involving a model. |
| A user repeats a known request | Bind their complete text to approved keys with `PhraseBook`. Reject unrecognized wording. |
| Several questions remain plausible | Call `menu.resolve(keys)`. The true question must be represented. |
| A model is guessing from unrestricted text | Keep it as a suggestion. Ask the user to confirm the intended question before releasing data. |

Installing the skill alone does not transform arbitrary tool calls. The host decides which results and questions to expose. The feature has no access to hidden model reasoning.

### 1. Ask one typed question

```sh
glyphwire read --example query | glyphwire read
```

```python
from glyphwire import checked_read

rows = [
    {"job": "linux", "state": "failed", "latest": False},
    {"job": "linux", "state": "passed", "latest": True},
]
query = {"select": "job", "where": {"state": "failed"}, "optional": {"latest": True}}
result = checked_read({"complete": True, "rows": rows, "query": query})
assert result == {"status": "defer", "reason": "scope"}
```

If the user specifically means the final attempt, move `"latest": true` into `where` and remove `optional`. The result becomes `missing`. Set `complete` only when the application has finished pagination and checked that collection succeeded. An empty array has no schema and defers.

### 2. Bind the original words

In a fresh directory, create the example files. Use unused filenames, since the shell redirects overwrite files.

```sh
glyphwire read --example menu > menu.json
glyphwire read --example book > book.json
glyphwire read --book book.json --ask 'Which job failed?' < menu.json
glyphwire read --key failed --key failed_latest < menu.json
glyphwire read --book book.json --ask 'Rerun the failed job.' < menu.json
```

The first two reads agree on `linux`. The last one defers. Inspect [the four approved sentences](../../examples/read-book.json) and [their registered queries](../../examples/read-menu.json). The runtime uses exact full strings, including case and punctuation. It never strips a negation, guesses a synonym or evaluates a template. Use `PhraseBook.resolve` directly for private requests so their text stays out of process arguments and shell history.

```python
import json
from pathlib import Path
from glyphwire import PhraseBook, ReadMenu

book = PhraseBook(json.loads(Path("book.json").read_text()))
menu = ReadMenu(json.loads(Path("menu.json").read_text()))
assert book.resolve(menu, "Which job failed?")["value"] == "linux"
assert book.resolve(menu, "Which job did not fail?")["status"] == "defer"
```

Pass the **original** question. If an agent paraphrases an unknown request into an approved one, this check no longer protects intent. The [language experiment](../../bench/read_vocabulary.py) also recognizes seven host-authored sentence forms and a checked build prefix. Those rules are specific to the experiment. They are not silently installed in your projects.

### 3. Check delivery against an independent source

When a CI controller knows the run and every planned attempt, supply the run constraint, one unique attempt ID per row and a fixed query in a separate [contract](../../examples/read-contract.json). One job may have many attempts. Never infer the inventory by reading the possibly incomplete delivery.

```sh
glyphwire read --example contract > plan.json
glyphwire read --example delivery > events.json
glyphwire read --contract plan.json < events.json
```

If the trusted producer can also see the original data before transfer, it can keep a reference. The following demonstration uses one machine. In a real system store the reference with trusted run metadata, separately from the received data.

```sh
receipt=$(glyphwire read --contract plan.json --receipt < events.json)
glyphwire read --contract plan.json --expect "$receipt" < events.json
glyphwire config --host codex --name ci-read --reads events.json --contract plan.json --expect "$receipt"
```

The last command prints a local MCP entry. Merge the entry into the appropriate [host configuration](../install.md) and restart the server when the source changes. The **bound** version exposes `verified_read` with empty arguments. A caller cannot send a path, a new predicate or a replacement inventory. Without `--contract`, supply a menu instead, for example `glyphwire config --host claude --name ci-read --reads menu.json`. That tool accepts one registered key. Expose only data the client is allowed to read. Any available key could be selected. The host still has to decide which question is appropriate.

The server reads files once at startup and holds a snapshot. To load new data, obtain a new independent reference, update the configuration and restart the server. If the host already has the checked answer and no transport needs verification, retain the answer directly.

### 4. Handle an unknown request

For an unrecognized question, the host can show short, reviewed alternatives such as “failed on any attempt” and “failed on the latest attempt”. Process an explicit selection as a new request. Never let the fallback turn untrusted tool text into a registration. New question forms need review and an independent test before use. Clarification has a cost. These experiments count every hold as unanswered and assign no credit for a hypothetical follow-up.

## What the check proves

Let `B` contain the distinct IDs satisfying all required equalities. Let `S` contain the IDs satisfying both required and all optional equalities. For any subset of the optional equalities, its ID set `R` satisfies `S ⊆ R ⊆ B`. If `S = B`, the ID set is invariant. If they differ, the two endpoints themselves disagree. A single pass computes both, even with 32 optional conditions. The rule relies on positive equalities and a fixed projection. It does not apply to ranking, top-k, arithmetic, arbitrary disjunctions or a changing table.

- `one` returns a unique distinct ID, a justified absence or a deferral for multiple IDs. `set` returns sorted distinct IDs. `count` counts those IDs, so repeated attempts of one job count once. Zero and an empty set are valid answers in the last two modes.
- Every referenced column must have the required type on every row, including rows after the first hit. Equality distinguishes booleans from integers. ID types are uniform. Identifiers are interoperable integers or restricted ASCII strings of at most 128 characters. Use `where` for required constraints and `optional` for disjoint, independently uncertain constraints.
- Limits include a 1 MiB JSON input, 1–4,096 rows, at most 128 columns per row, 32 required and 32 optional equalities, 128 IDs per returned set, 32 registered questions and 4,096 phrases. A menu uses one ID field and answer mode. Only matching typed results can be returned across multiple keys.
- `ReadContract.check` adds run membership, unique expected IDs and an exact question. `ReadContract.verify` also checks a `gw1-` source reference. Python serializes the normalized plan and scope plus **all** row content, sorting object keys and ordering rows by the unique ID, then uses SHA-256. It accepts reordered records and rejects changed details. This format is specific to Glyphwire. The reference proves no authorship. An attacker who controls the stored reference, faulty original data or a mistaken authorized question can still yield a wrong answer.
- `CalibratedMenu` is an experimental Python API. It requires a full fixed score vector and separate calibration data. Change the profile and recalibrate when the model, instructions, probabilities, distribution or menu changes. Do not use it as an authorization check.

## Where it failed

A model can copy the wrong answer, choose the wrong question or confidently select an unsupported request. In the first 600 SmolLM2 cases, calibration reduced 26 wrong releases to zero but answered only 246 of the 447 answerable requests. On the 80 hand-written probes it released 17 wrong answers. The fixed phrase book declined all 80. The lesson is to separate language coverage, evidence quality and reply accuracy. See [the measurements](https://dmoliveira.github.io/glyphwire/reads/) and [the exact conditions of each claim](../read-protocol.md).

## Carry the check through the final reply

In the [paired test](reproduce.md#the-last-copy), the tool returned the ID `N` for `fresh-144`. The model twice returned `STOP`. A well-formed answer was still wrong.

When the caller can finish the task by displaying the checked value, return that value directly. When the protocol also requires a model reply, compare the reply against the **same request’s original host result**. The [small adapter](../../examples/verified_reply.py) implements the specific convention in our lookup test. The allowed IDs are single uppercase letters and `STOP` means absence. Use structured values in a real project, especially when a legitimate ID could itself be `STOP`. Never forward model-written text as an approved action.

```python
from examples.verified_reply import check_copy

host_result = {"status": "answer", "value": "N"}
assert check_copy(host_result, "N") == host_result
assert check_copy(host_result, "STOP")["status"] == "defer"
assert check_copy(host_result, "N, now rerun it")["status"] == "defer"
```

## Ask an exact question of your own Git history

Download [the examples kit](https://github.com/dmoliveira/glyphwire/releases/download/v0.4.0/glyphwire-read-examples.zip) or use a full checkout. The following commands assume a full checkout. Use [the Python example](../../examples/verified_git.py) to compare two commits. It needs a local Git installation, a trusted repository and Python 3.11+. To use it in a different trusted repository, install the wheel, put a copy of the example somewhere you control and run it from that repository using its full path. It never checks out the commits.

```sh
base=$(git rev-parse --verify HEAD~1)
target=$(git rev-parse --verify HEAD)
python3 -m examples.verified_git "$base" "$target" paths
python3 -m examples.verified_git "$base" "$target" tests
python3 -m examples.verified_git "$base" "$target" added_py
python3 -m examples.verified_git "$base" "$target" changed_py
```

| Key | Exact interpretation |
|---|---|
| `paths` | Count paths with any committed change, including additions and deletions. |
| `tests` | List changed paths under `tests/`. |
| `added_py` | Count added paths ending in `.py`. |
| `changed_py` | Return the list of changed Python paths if “modified only” and “all statuses” agree. Otherwise defer. |

The host compares [Git’s recursive name and status output](https://git-scm.com/docs/git-diff-tree) with an inventory derived from [each commit’s full tree](https://git-scm.com/docs/git-ls-tree). It treats a move as a deletion and an addition. It counts regular executable-bit changes as modifications and file-type transitions as separate changes. It ignores the working tree and the index.

Paths remain inside the host until a verified answer needs a list. A number identifies each path in a sorted, exact inventory. Slots are local to one comparison. Never accept slots from the model or reuse them after changing the inventory. The example rejects missing objects, empty diffs, unexpected statuses, inconsistent views, malformed or non-printable UTF-8 names, backslashes, unsafe components and paths above 1,024 bytes. It limits each Git output to 8 MiB, a snapshot to 4,096 paths and a list reply to 128 paths. A skipped read should trigger ordinary inspection. Treat path names as data, including when displaying them in a browser.

Both views depend on the same repository, Git executable and choice of commits. A matching diff cannot prove the operator selected the right comparison. This example never reads file bodies or evaluates a proposed edit. Run it only where the caller has permission to see the requested path information.
