# Reproduce Study 21

Use a checkout of the research branch. The no-model path below needs only the Python standard library. The measurements used Python 3.12.16 on the host and the pinned CPython 3.13.15 WASI guest.

~~~sh
git clone --depth 1 --branch research/checked-edits https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m bench.edits --job 3 --matched
python3 -B -S -m bench.edits --job 87 --prompt
python3 -B -S -m bench.edits.verify --quick
python3 -B -S -m unittest tests.test_checked_edits -q
python3 -B -S -m bench.edits.verify
~~~

The quick path verifies identities, case splits, prompt hashes, schedule, retry triggers, recorded outcomes, costs, preview timings and comparisons. Full verification reruns the paired bootstrap, checks the synthetic variant definitions, recomputes selection and compares the rendered files and ZIP. Use Python 3.12 for AST regeneration. Static replay cannot independently authenticate the original provider counters or replace an actual rerun of a model or guest.

To use the interactive report offline, extract the public ZIP and open `index.html`. All chart dependencies are embedded. Source links require internet access.

## Try a local edit preview

Use a scratch file with a simple function. These commands do not launch an agent, contact a provider, execute the supplied module or change it. The first call returns the visible source and protocol, plus a binding the host must retain. The second reads an exact-text response on standard input and emits a proposed diff.

~~~sh
mkdir -p runs/edits
printf '%s\n' 'def label(n):' '    "Pick a label."' '    return "hour" if int(n) == 1 else "hours"' > runs/edits/demo.py
python3 -B -S -m bench.edits.preview runs/edits/demo.py label > runs/edits/request.json
key=$(python3 -S -c 'import json; print(json.load(open("runs/edits/request.json"))["binding"])')
printf '%s\n' '[["int(n)", "n"]]' | python3 -B -S -m bench.edits.preview runs/edits/demo.py label --expect "$key"
~~~

This research command takes a UTF-8 file with LF endings and spaces, plus the name of one multiline function or a dotted method. It rejects ambiguous names, changes to the source since the first call, overlapping edits, syntax errors and edits that escape the function. A successful preview makes no behavioral guarantee. Review the diff and run trusted checks before applying any proposal. The stable Glyphwire package has no dependency on this command.

## Inspect the raw evidence

The main [live ledger](live.jsonl) has one row per attempt. Each row gives the requested model, arm, ordering, full reply, prompt digest, [input, cached input] counts in `steps`, output tokens, generation and check times, and observations. Some patches recur on several jobs. Each fresh request still incurs its own cost. [Control calls](controls.jsonl) run separately and are excluded from main totals. [Held-out grades](grades.jsonl) follow the same order as the live ledger followed by the control ledger. Each grade binds to the corresponding record. [Summary](summary.json) includes per-job and paired results, timing percentiles and comparisons through [the efficiency evaluator](../../scripts/evaluate_efficiency.py).

The [sample](../../bench/edits/cases.py) defines arguments, small adapters and import context. Each reference has one visible example, two ordinary controls, four boundaries and the remaining held-out tests. Live failure indices are zero-based from the first example. Held-out indices are zero-based from the eighth input. A rejected or unexecutable patch has no observed outcomes and receives no passing checks.

## Recheck the source and rerun the guest

These commands use the network and run third-party or proposed code in a bounded WASI guest. Use a disposable checkout. Never run generated patches directly on your machine. The [pins](pins.json) include the extracted function before and after the maintainer change, file digests, exact revisions and source notices. The first step fetches the fixed revision and its parent for each defect. It is optional for execution from the pinned excerpts.

~~~sh
mkdir -p runs/edits/replay
uv venv --python 3.12 runs/edits/env
PY=runs/edits/env/bin/python
uv pip install --python "$PY" wasmtime==51.0.0
"$PY" -B -m bench.edits.sources
"$PY" -B -m bench.edits.guest
cp results/edits/live.jsonl results/edits/controls.jsonl runs/edits/replay/
"$PY" -B -m bench.edits.trial recheck runs/edits/replay
cmp results/edits/grades.jsonl runs/edits/replay/rechecked.jsonl
"$PY" -B -m bench.edits.selection runs/edits/replay/variants.jsonl
cmp results/edits/variants.jsonl runs/edits/replay/variants.jsonl
~~~

The timed live jobs are serial. After the schedule and its controls, the independent grader can run three separate guests concurrently and writes their observations in schedule order. Use `GLYPHWIRE_GRADE_WORKERS=1` for sequential grading. This scheduling improvement was made after the protocol freeze, before held-out evaluation. The cases and scoring rules are unchanged.

Wasmtime compiles the [pinned interpreter](https://github.com/brettcannon/cpython-wasi-build/releases/tag/v3.13.15) once per process. A new guest receives a read-only standard library, no project directory and no network handles. It has a 160 MiB memory bound and an instruction fuel budget. The checker compares repr strings or exception class names. It does not establish universal equivalence. The independent [selection study](SELECTION.md) groups only its predetermined synthetic variants inside a guest to reduce setup cost. Actual model proposals are isolated individually.

## New inference, optional

These commands spend real model quota. They require a configured Codex app-server with GPT-6 Luna and GPT-6.1 Terra. The study used Codex CLI 0.180.0. Use the same environment as above. Keep new measurements separate.

~~~sh
"$PY" -B -m bench.edits.trial live runs/edits/fresh
"$PY" -B -m bench.edits.trial grade runs/edits/fresh
"$PY" -B -m bench.edits.latency runs/edits/fresh/live.jsonl > runs/edits/fresh/latency.json
"$PY" -B -c 'from pathlib import Path; import json; from bench.edits.report import raw_files, analysis; print(json.dumps(analysis(raw_files(Path("runs/edits/fresh"))),indent=2))' > runs/edits/fresh/summary.json
~~~

The 144 main jobs can make up to 288 calls. At most twelve extra controls follow. New completions can vary. If a service interruption terminates the run, preserve the log and any partial record. Restarting with the same directory verifies the completed prefix and continues with the next unrecorded request. Do not repeat or replace completed responses.

## Rebuild the share materials

Use the published ledgers for this path. Node.js, Playwright 1.62.1 and Chromium are needed for layout checks and PDF or PNG export.

~~~sh
python3 -B -S -m bench.edits.report > runs/edits/summary-replay.json
cmp results/edits/summary.json runs/edits/summary-replay.json
python3 -B -S -m bench.edits.publish
node bench/contracts/export.cjs edits
node bench/edits/check.cjs
python3 -B -S -m bench.edits.bundle
python3 -B -S -m bench.edits.bundle --check
~~~

PDF metadata and browser fonts can vary between machines. The ZIP verifier compares the local dashboard, card, caption and notices with the archive contents. Neither Kaggle nor Hugging Face is needed for any replay.

## Optional visible-message counts and preview timing

The attribution uses tiktoken 0.14.0. It needs the two encodings on first use. The preview replay itself needs no dependencies. Its elapsed time will vary.

~~~sh
uv pip install --python "$PY" tiktoken==0.14.0
"$PY" -B -m bench.edits.tokenizers > runs/edits/tokenizers.json
cmp results/edits/tokenizers.json runs/edits/tokenizers.json
python3 -B -S -m bench.edits.latency results/edits/live.jsonl > runs/edits/local-timing.json
~~~

The two tokenizer totals count visible text once per issue. They omit model output and any provider framing. The preview benchmark alternates forward, reverse and forward order on the recorded exact-text responses. Each observation measures preparing an initial message and checking a reply against the same source binding. The test reconstructs diffs without calling any generated function.
