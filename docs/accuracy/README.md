# Make a coding agent safer on short reads

[Interactive results](https://dmoliveira.github.io/glyphwire/accuracy/) · [Installation](https://dmoliveira.github.io/glyphwire/install/) · [Study design and research](protocol.md) · [Reproduce](reproduce.md)

A model saw a verified job ID of `N` and returned `STOP`, which the caller treated as “no match”. We reproduced that mistake in both orders. There are three separate decisions here. What did the user ask? Is this the complete, current data? Who gets to write the answer?

**Default for an authorized read** — keep the question, the evidence and the final value in the application. A read can return `answer`, `missing` or `defer`. Show a value on `answer`. Report absence only on `missing`. A deferral calls for clarification or better data. It must never be treated as an empty result.

## Try the CI example

Python 3.11+ and [uv](https://docs.astral.sh/uv/getting-started/installation/) are enough. This path has no tokenizer, model or runtime dependencies. Choose a new directory because shell redirection overwrites files. Each example below assumes you authorize the read and trust the source.

```sh
uv tool install https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-0.5.0-py3-none-any.whl
mkdir glyphwire-trial && cd glyphwire-trial
glyphwire read --example history > history.json
glyphwire read --example ci-binding > request.json
glyphwire read --bind request.json < history.json
```

Expect `{"status":"answer","value":"linux"}`. The fixture has five events. The Linux job failed twice. The Mac job timed out, retried and passed. The Windows job passed.

Change only `question` in `request.json` and repeat the last command.

| Original question | Expected outcome | Why |
|---|---|---|
| What task failed on build 72? | `linux` | The final attempt and the full history agree. |
| Which job was skipped? | `missing` | The complete history contains no skipped attempt. |
| Which job timed out? | `defer / scope` | The answer changes if only final attempts count. |
| What job failed in build 73? | `defer / unrecognized` | The producer authorized build 72. |
| Which job failed? Rerun it. | `defer / unrecognized` | A read cannot satisfy the added action. |

Change a state, remove a row or flip a latest flag in `history.json`. An approved question now returns `defer / history`. Restore the example with `glyphwire read --example history > history.json`. Real applications should retrieve fresh data from the trusted source.

## Connect one question to a client

```sh
glyphwire config --host codex --name ci-read --reads history.json --bind request.json
```

This prints one MCP entry. Review the generated command and merge it into your host's configuration. Use [the installer](https://dmoliveira.github.io/glyphwire/install/) for host names and paths. It leaves existing settings alone. Use a persistent installation when the client will relaunch the command later.

At startup the server reads the two files once. The generated pin covers their parsed JSON and the result, preserving key order. Whitespace outside JSON strings does not matter. The pin detects a changed question, changed rule or changed row between setup and startup. A valid replacement with a different pin returns `defer / snapshot`. Missing or malformed files can prevent startup. The configured tool accepts only `{}`. The caller cannot supply another key, path or query as tool arguments.

**One binding is one question on one snapshot.** Regenerate the entry and restart the server for any change. Do not leave an old binding available in an unrelated session. A client can call a startup binding multiple times. For a dynamic integration, hold a separate `CIHistory` or `ReadMenu` per request inside the application. A server pin cannot authenticate files, enforce permissions, prevent a host from using other tools or ensure the model's final prose matches the data.

## Supply the producer's evidence

`CIHistory` is for a restricted CI vocabulary. Use it only if the domain definitions match your service. Supply a positive build number up to nine digits, independent event IDs, one complete delivery and the producer's separate reference. The example IDs are strings. Rows contain exactly `id`, `job`, `suite`, `build`, `attempt`, `latest` and `state`. For each job, attempts start at one, have no gaps or repetitions, stay in one suite and mark only the final attempt as latest. Job names must be short identifiers. A run contains at most 4,096 events and must fit the 1 MiB JSON limit including the read definitions.

```python
from copy import deepcopy
from glyphwire import CIHistory
from glyphwire.read_examples import examples

# In this runnable fixture the producer and receiver share a process.
original = examples()["history"]
plan = CIHistory(72, ["win-1", "linux-1", "linux-2", "mac-1", "mac-2"])
reference = plan.receipt(original)

# On receipt the host already knows the question, inventory and reference.
received = deepcopy(original)
question = "What task failed on build 72?"
assert plan.ask(question, received, reference) == {"status": "answer", "value": "linux"}
received["rows"].pop()
assert plan.ask(question, received, reference) == {"status": "defer", "reason": "history"}
```

See the [runnable example](../../examples/ci_questions.py). A reference made from the same unchecked input on receipt tells you nothing about transit damage. Keep the trusted reference and the intended question separate from any data or proposal that could be changed along the way. A faulty or compromised producer, a false completeness claim or stale evidence present at both ends can still produce a wrong answer. Keep inputs stable throughout each call.

**The default accepts states only.** A failed job cannot establish a particular exit code. A cancellation cannot establish who stopped it. Those questions hold. A custom vocabulary must supply its own safeguards.

The four target states are `failed`, `timeout`, `cancelled` and `skipped`. The fifth, `passed`, is allowed in records. The broader vocabulary tested in the original experiment requires an explicit choice. Set `vocabulary="reviewed"` in the Python constructor or add `"vocabulary":"reviewed"` inside the `ci` object. Only use this after reviewing the meanings with the people who will ask the questions. In this opt-in dialect an error means failed, cancellation means manual interruption, and a skip means the job never started. Every phrase denotes a **state**, even when the words mention an example cause. For instance, this dialect treats “returned exit code 1” as an alias for failed. It does **not** inspect actual exit codes. Use a different menu if you must distinguish exit codes, human and automatic cancellations, or the cause of a failure. A category exclusion in this vocabulary excludes an interpretation. It does not remove attempts from a job history. [Read all approved phrases](../../glyphwire/history.py) before adoption.

For [real GitHub Actions jobs](../../examples/actions_read.py) use the separate attempt-specific example. It reads exact conclusions, distinguishes count zero from absence, and makes no inference about what caused a cancellation. It uses neither the five-state CI example nor its assumptions about retries.

## Review your own language

Generate a custom example with `glyphwire read --example grammar`. A grammar is a list of named terms and complete patterns.

```json
{
  "terms": {
    "lead": ["which", "what", "please tell me which"],
    "unit": ["job", "task"],
    "failed": ["failed", "failed its tests"],
    "narrow": ["which task failed its tests"]
  },
  "rules": [
    {"match": ["lead", "unit", "failed"], "keys": ["failed", "failed_latest"]},
    {"match": ["narrow"], "keys": []}
  ]
}
```

Here the last rule blocks a phrase explicitly. The host must approve **all combinations** allowed by each positive rule. If `task` and `job` mean different things, split the rules. Reserve `PhraseBook` for exact spelling or case-sensitive requests.

```sh
glyphwire read --example menu > menu.json
glyphwire read --example grammar > grammar.json
glyphwire read --grammar grammar.json --ask 'What task failed?' < menu.json
glyphwire read --example binding > original.json
glyphwire config --host claude --name ci-read --reads menu.json --bind original.json
```

A custom binding file contains `question` and `grammar`. Here the operator supplies an already verified menu. This custom path cannot infer whether the history is complete. Use the CI binding format above when its checks and vocabulary fit.

- Text must be printable ASCII, at most 1,024 characters and 64 words. Matching folds ASCII case, collapses spaces, and permits a single attached final period or question mark. Words can contain letters, digits, internal hyphens and apostrophes. Grammar terms omit terminal punctuation. Tabs, line breaks, quotes around the input, invisible characters, extra punctuation and unmatched words stop the match.
- At most 128 terms, 128 variants per term, 4,096 variants total, 128 rules, 12 term positions per rule and 32 distinct menu keys. No regular expressions, optional wildcards, stemming or filler deletion. List each approved form explicitly.
- Every whole-input match contributes all its keys, even when one phrase is a prefix of another. An empty key list blocks the entire request. The menu defers on unknown keys, competing typed results, ambiguous IDs, partial data and scope conflicts. Agreement on a value alone does not prove a correct intent. Register only interpretations the user is allowed to receive.
- Supply the original words. A model paraphrase, a translation, a successful guess about the user's intent or a pasted command is not the original request. Unsupported questions should return to the user for clarification.

## When the final turn is mandatory

```python
from glyphwire import ReadReply

ticket = ReadReply({"status": "answer", "value": "N"})  # a verified, authorized result
letter = {"answer": "A", "missing": "M"}[ticket.status]  # skip deferred results
assert letter == "A"
assert ticket.finish("A") == {"status": "answer", "value": "N"}
assert ticket.finish("A") == {"status": "defer", "reason": "used"}
```

The [short adapter](../../examples/echo_reply.py) shows the exact-letter path, including the check for a completed response. It accepts a callback from the application. In the paired tests the host supplies the original user request and tool call, replacing just the tool response with a single status code. The system instruction for that turn is

> Return the tool letter unchanged. Reply H to hold.

Restrict output to `A` for a confirmed answer, `M` for confirmed absence and `H` to hold. Call `finish` once on the matching request. Even a refusal, malformed reply or mismatch spends the ticket. Never replace a refusal with a stored answer. Skip inference on a deferred source. Use the [tested messages and output constraints](../../bench/finish_cases.py) in a host that supports them. A generic agent skill alone cannot enforce this behavior.

The CLI configuration above supplies the verified read result to the client. It cannot override what a general-purpose agent says next. Use the callback in your own host when you control that final step.

A ticket protects the value at this boundary. It does not authenticate the sender, bind a free-floating reply to the right user, check the user's intent, verify a source or authorize an action. Keep tickets request-local. Display the returned typed value directly. Passing it back through another model can reintroduce the copy error.

## Where the savings apply

The final-turn experiment fixes the lookup, tool and data. It measures one real local Codex MCP round trip with either zero or one local model turns. For direct display the broker, actual data and permission checks still exist. Every token and time figure in this report is scoped to that experiment. The study does not measure private model reasoning, a full coding session, hosted API prices or general chat quality.
