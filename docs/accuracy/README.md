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

## Read a GitHub Actions attempt

The [installed reader](../../glyphwire/job_page.py) answers requests for a count, a single ID or a sorted list of IDs on one **trusted** GitHub Actions jobs page. This path uses the actual conclusion on each job. It makes no inference about causes, and treats each attempt independently. It reads stdin and makes no network requests.

Try the packaged fixture in a new directory. The two completed jobs have IDs 501 and 502.

```sh
glyphwire read --example jobs > jobs.json
glyphwire read --actions 63 2 --ask 'Which job failed?' < jobs.json
glyphwire read --actions 63 2 --ask 'Which job timed out?' < jobs.json
glyphwire read --actions 63 2 --ask 'How many jobs timed out?' < jobs.json
```

The outputs are `{"status":"answer","value":502}`, `{"status":"missing"}` and `{"status":"answer","value":0}`. An ID can be missing while the count is a real zero.

| Outcome | Count | Single ID | All matching IDs |
|---|---|---|---|
| Failure | How many jobs failed? | Which job failed? | Which jobs failed? |
| Success | How many jobs succeeded? | Which job passed? | Which jobs passed? |
| Cancellation | How many jobs were cancelled? | Which job was canceled? | Which jobs were canceled? |
| Skip | How many jobs were skipped? | Which job was skipped? | Which jobs were skipped? |
| Timeout | How many jobs timed out? | Which job timed out? | Which jobs timed out? |

For an explicit list, use the plural question. `Which jobs failed?` returns `{"status":"answer","value":[502]}` here. `Which jobs timed out?` returns `{"status":"answer","value":[]}`. A complete page with zero matches supports an empty list. A page with no records still gives `defer`.

A request for one ID stays on hold if two jobs match. In the [separate three-project check](reproduce.md#three-new-projects), 59 singular requests had this ambiguity and eight attempts had no job records. Never substitute a plural request automatically. Obtain a new binding for a different question. The [list checks](job-lists.csv) use the same 120 workflow attempts and keep the singular checks separate.

Give the tool the operator’s intended run and attempt. It accepts 1–100 completed jobs on one page with a matching `total_count`, unique positive job IDs, the same run and attempt on every job, and known conclusions. It holds when the list is empty, incomplete or out of scope. A request for a single ID also holds when several jobs match. Extra instructions, unsupported wording and ambiguous choices do not authorize any action. Invalid command combinations and malformed JSON exit with code 2.

To try a real public example, the [GitHub CLI](https://cli.github.com/manual/gh_api) can fetch the [attempt-specific page](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt). This network step keeps only the fields the reader needs. The example uses a public Requests run. GitHub can expire or remove a run. Substitute an authorized repository, run and attempt together when necessary.

```sh
gh api --method GET 'repos/psf/requests/actions/runs/52341538408/attempts/1/jobs?per_page=100' \
  --jq '{total_count,jobs:[.jobs[]|{id,run_id,run_attempt,status,conclusion}]}' > requests-jobs.json &&
glyphwire read --actions 52341538408 1 --ask 'Which job failed?' < requests-jobs.json
```

The recorded example returned `161885867991`. Exclude logs, runner names and step contents from the input. The CLI imposes a 1 MiB limit even on a complete page. Use an independently verified source for sensitive workflows. The direct command trusts the input at collection, including its count. A false count delivered together with an incomplete list can conceal missing rows.

### Give a client only the answer

Direct display checks a trusted page in memory. It needs no independent transfer. If data crosses a boundary, use a separate producer reference so that a change to the rows or question can be detected.

Use the **original** two-job fixture from above. On the trusted producer create a reference before handing the page to another process. A deferred read cannot issue a binding. Only use the output file if that command succeeds.

```sh
glyphwire read --actions 63 2 --ask 'Which job failed?' --make-binding < jobs.json > jobs-request.json &&
glyphwire read --bind jobs-request.json < jobs.json &&
glyphwire config --host codex --name workflow-read --reads jobs.json --bind jobs-request.json
```

Keep `jobs-request.json` under separate operator control. It contains the original question, run and attempt, job inventory and a receipt covering the typed query and relevant fields. The consumer rechecks those fields. It accepts reordering before configuration but detects even a removed row with an adjusted count. At server startup the configuration pin additionally checks the entire parsed page and wording, including their order. The exposed tool is `verified_read({})`. The caller cannot change the filter, run or path. A fresh attempt requires a new approved binding, configuration and server. The producer must authenticate the source and authorize the request. Keep private metadata out of public examples.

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

**Test the exact prompt first.** With the same letter instruction, SmolLM2 answered 1,200 of 1,200 synthetic attempts. Qwen2.5 Coder returned a hold on 1,072. Forcing it to emit only A or M would remove the option to decline. Do not silently retry a hold.

The [screening example](../../examples/reply_profile.py) compares two formats using independently labeled development cases. `Trial` records take a unique key, the expected status (`answer` or `missing`), the actual completion code and measured tokens. Here is the interface with two illustrative records per method. Use a representative development set in an actual evaluation.

```python
from examples.reply_profile import Trial, choose, finish

method = choose({
    "reference": [Trial("p", "answer", "A", 110), Trial("n", "missing", "M", 110)],
    "echo": [Trial("p", "answer", "A", 95), Trial("n", "missing", "H", 95)],
})
assert method == "reference"
verified = {"status": "answer", "value": "N"}
def test_callback(instruction, tool_text, allowed):
    assert tool_text == "answer" and "H" in allowed
    return "A", "stop"

assert finish(verified, method, test_callback) == verified
```

Both methods need the same keys and labels, with both outcomes represented. Inconsistent sets raise `ValueError`. A method must pass every probe. Ties favor fewer tokens. With no qualifying method, `choose` returns `None` and `finish` holds without calling the model. A selected method has one attempt. The callback must construct the tested conversation, constrain the completion and return a pair of completion text and finish reason. The test callback above only illustrates the interface. Use the example files from the [example kit](https://github.com/dmoliveira/glyphwire/releases/download/v0.5.0/glyphwire-read-examples.zip) or a checkout.

The measured screen used 64 questions in both formats. Passing still cost Qwen 46 correct answers on fresh lookups. Treat the screen as an experiment. Validate the chosen policy separately on new questions for the specific model, tool and serving setup.

The CLI configuration above supplies the verified read result to the client. It cannot override what a general-purpose agent says next. Use the callback in your own host when you control that final step.

A ticket protects the value at this boundary. It does not authenticate the sender, bind a free-floating reply to the right user, check the user's intent, verify a source or authorize an action. Keep tickets request-local. Display the returned typed value directly. Passing it back through another model can reintroduce the copy error.

## Where the savings apply

The final-turn experiment fixes the lookup, tool and data. It measures one real local Codex MCP round trip with either zero or one local model turns. For direct display the broker, actual data and permission checks still exist. Every token and time figure in this report is scoped to that experiment. The study does not measure private model reasoning, a full coding session, hosted API prices or general chat quality.
