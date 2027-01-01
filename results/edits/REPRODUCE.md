# Reproduce Study 21

Use a checkout of the research branch. The no-model path below needs only the Python standard library. The measurements used Python 3.12.16 on the host and the pinned CPython 3.13.15 WASI guest.

~~~sh
git clone --depth 1 --branch research/checked-edits https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m bench.checked_edits --job 3 --matched
python3 -B -S -m bench.checked_edits --job 87 --prompt
python3 -B -S -m bench.checked_edits.verify --quick
python3 -B -S -m unittest tests.test_checked_edits -q
python3 -B -S -m bench.checked_edits.verify
~~~

The quick path verifies identities, case splits, prompt hashes, schedule, retry triggers, recorded outcomes, costs, preview timings and comparisons. Full verification reruns the paired bootstrap, checks the synthetic variant definitions, recomputes selection, verifies the three follow-up experiments and compares the rendered files and ZIP. Use Python 3.12 for AST regeneration. Static replay cannot independently authenticate the original provider counters or replace an actual rerun of a model or guest.

To use the interactive report offline, extract the public ZIP and open `index.html`. All chart dependencies are embedded. Source links require internet access.

## Try a local edit preview

Use a scratch file with a simple function. These commands do not launch an agent, contact a provider, execute the supplied module or change it. The first call returns the visible source and protocol, plus a binding the host must retain. The second reads an exact-text response on standard input and emits a proposed diff.

~~~sh
mkdir -p runs/edits
printf '%s\n' 'def label(n):' '    "Pick a label."' '    return "hour" if int(n) == 1 else "hours"' > runs/edits/demo.py
python3 -B -S -m bench.checked_edits.preview runs/edits/demo.py label > runs/edits/request.json
key=$(python3 -S -c 'import json; print(json.load(open("runs/edits/request.json"))["binding"])')
printf '%s\n' '[["int(n)", "n"]]' | python3 -B -S -m bench.checked_edits.preview runs/edits/demo.py label --expect "$key"
~~~

Use the same file to try the best-performing format in this experiment. Supply `--mode trim` on both calls. The response must refer to visible executable lines using their original file numbers. This local preview is stricter than the study's numbered parser because it also rejects hidden comment and blank lines. The included tests replay every trimmed response against the expected diff.

~~~sh
python3 -B -S -m bench.checked_edits.preview runs/edits/demo.py label --mode trim > runs/edits/numbered.json
key=$(python3 -S -c 'import json; print(json.load(open("runs/edits/numbered.json"))["binding"])')
printf '%s\n' '[[3,"    return \"hour\" if n == 1 else \"hours\""]]' | python3 -B -S -m bench.checked_edits.preview runs/edits/demo.py label --mode trim --expect "$key"
~~~

When connecting another agent, retain the binding in the host. Send the agent the instruction, edit format, source, a symptom and trusted examples. Keep the same local source and format when validating its reply. Both previews show a diff and stop. The caller remains responsible for deciding whether the change is appropriate.

This research command takes a UTF-8 file with LF endings and spaces, plus the name of one multiline function or a dotted method. It rejects ambiguous names, changes to the source since the first call, overlapping edits, syntax errors and edits that escape the function. A successful preview makes no behavioral guarantee. Review the diff and run trusted checks before applying any proposal. The stable Glyphwire package has no dependency on this command.

## Inspect the raw evidence

The main [live ledger](live.jsonl) has one row per attempt. Each row gives the requested model, arm, ordering, full reply, prompt digest, [input, cached input] counts in `steps`, output tokens, generation and check times, and observations. Some patches recur on several jobs. Each fresh request still incurs its own cost. [Control calls](controls.jsonl) run separately and are excluded from main totals. [Held-out grades](grades.jsonl) follow the same order as the live ledger followed by the control ledger. Each grade binds to the corresponding record. [Summary](summary.json) includes per-job and paired results, timing percentiles and comparisons through [the efficiency evaluator](../../scripts/evaluate_efficiency.py).

The [sample](../../bench/checked_edits/cases.py) defines arguments, small adapters and import context. Each reference has one visible example, two ordinary controls, four boundaries and the remaining held-out tests. Live failure indices are zero-based from the first example. Held-out indices are zero-based from the eighth input. A rejected or unexecutable patch has no observed outcomes and receives no passing checks.

## Recheck the source and rerun the guest

These commands use the network and run third-party or proposed code in a bounded WASI guest. Use a disposable checkout. Never run generated patches directly on your machine. The [pins](pins.json) include the extracted function before and after the maintainer change, file digests, exact revisions and source notices. The first step fetches the fixed revision and its parent for each defect. It is optional for execution from the pinned excerpts.

~~~sh
mkdir -p runs/edits/replay
uv venv --python 3.12 runs/edits/env
PY=runs/edits/env/bin/python
uv pip install --python "$PY" wasmtime==51.0.0
"$PY" -B -m bench.checked_edits.sources
"$PY" -B -m bench.checked_edits.guest
cp results/edits/live.jsonl results/edits/controls.jsonl runs/edits/replay/
"$PY" -B -m bench.checked_edits.trial recheck runs/edits/replay
cmp results/edits/grades.jsonl runs/edits/replay/rechecked.jsonl
"$PY" -B -m bench.checked_edits.selection runs/edits/replay/variants.jsonl
cmp results/edits/variants.jsonl runs/edits/replay/variants.jsonl
~~~

The timed live jobs are serial. After the schedule and its controls, the independent grader can run three separate guests concurrently and writes their observations in schedule order. Use `GLYPHWIRE_GRADE_WORKERS=1` for sequential grading. This scheduling improvement was made after the protocol freeze, before held-out evaluation. The cases and scoring rules are unchanged.

Wasmtime compiles the [pinned interpreter](https://github.com/brettcannon/cpython-wasi-build/releases/tag/v3.13.15) once per process. A new guest receives a read-only standard library, no project directory and no network handles. It has a 160 MiB memory bound and an instruction fuel budget. The checker compares repr strings or exception class names. It does not establish universal equivalence. The independent [selection study](SELECTION.md) groups only its predetermined synthetic variants inside a guest to reduce setup cost. Actual model proposals are isolated individually.

## New inference, optional

These commands spend real model quota. They require a configured Codex app-server with GPT-6 Luna and GPT-6.1 Terra. The study used Codex CLI 0.180.0. Use the same environment as above. Keep new measurements separate.

~~~sh
"$PY" -B -m bench.checked_edits.trial live runs/edits/fresh
"$PY" -B -m bench.checked_edits.trial grade runs/edits/fresh
"$PY" -B -m bench.checked_edits.latency runs/edits/fresh/live.jsonl > runs/edits/fresh/latency.json
"$PY" -B -c 'from pathlib import Path; import json; from bench.checked_edits.report import raw_files, analysis; print(json.dumps(analysis(raw_files(Path("runs/edits/fresh"))),indent=2))' > runs/edits/fresh/summary.json
~~~

The 144 main jobs can make up to 288 calls. At most twelve extra controls follow. New completions can vary. If a service interruption terminates the run, preserve the log and any partial record. Restarting with the same directory verifies the completed prefix and continues with the next unrecorded request. Do not repeat or replace completed responses.

## Optional follow-up experiments

Replay all follow-up grades from the recorded requests without calling a model. Use the replay folder and virtual environment created above. The first two commands after the copy rerun the diagnosis and repetition checks in the guest. The third reruns the contrast against the new probes. The comparisons check the recorded grades byte for byte. Static verification alone needs no guest.

~~~sh
cp results/edits/diagnostics.jsonl results/edits/counted.jsonl results/edits/contrast.jsonl runs/edits/replay/
"$PY" -B -m bench.checked_edits.followup grade runs/edits/replay
"$PY" -B -m bench.checked_edits.counted grade runs/edits/replay
"$PY" -B -m bench.checked_edits.contrast grade runs/edits/replay
for name in diagnostic-grades counted-grades contrast-reference contrast-grades
do
  cmp "results/edits/$name.jsonl" "runs/edits/replay/$name.jsonl" || exit 1
done
~~~

To generate new completions instead, use a separate directory after the fresh run above. The first step uses the failures from that new run. This path consumes additional model quota. We recorded 12 diagnostic calls, 16 repetition calls and 36 prompt comparisons. The split review reuses existing replies and costs no further calls.

~~~sh
for study in followup counted contrast
do
  "$PY" -B -m "bench.checked_edits.$study" live runs/edits/fresh || exit 1
  "$PY" -B -m "bench.checked_edits.$study" grade runs/edits/fresh || exit 1
done
~~~

The comparison uses six frozen functions selected from the published study. Fresh generations may have different errors. The analysis below rebuilds only the published summaries.

## Rebuild the share materials

Use the published ledgers for this path. Node.js, Playwright 1.62.1 and Chromium are needed for layout checks and PDF or PNG export.

~~~sh
python3 -B -S -m bench.checked_edits.report > runs/edits/summary-replay.json
cmp results/edits/summary.json runs/edits/summary-replay.json
python3 -B -S -m bench.checked_edits.secondary
python3 -B -S -m bench.checked_edits.contrast_report
python3 -B -S -m bench.checked_edits.publish
node bench/contracts/export.cjs edits
node bench/checked_edits/check.cjs
python3 -B -S -m bench.checked_edits.bundle
python3 -B -S -m bench.checked_edits.bundle --check
~~~

PDF metadata and browser fonts can vary between machines. The ZIP verifier compares the local dashboard, card, caption and notices with the archive contents. Neither Kaggle nor Hugging Face is needed for any replay.

## Optional visible-message counts and preview timing

The attribution uses tiktoken 0.14.0. It needs the two encodings on first use. The preview replay itself needs no dependencies. Its elapsed time will vary.

~~~sh
uv pip install --python "$PY" tiktoken==0.14.0
"$PY" -B -m bench.checked_edits.tokenizers > runs/edits/tokenizers.json
cmp results/edits/tokenizers.json runs/edits/tokenizers.json
python3 -B -S -m bench.checked_edits.latency results/edits/live.jsonl > runs/edits/local-timing.json
~~~

The two tokenizer totals count visible text once per issue. They omit model output and any provider framing. The preview benchmark alternates forward, reverse and forward order on the recorded exact-text responses. Each observation measures preparing an initial message and checking a reply against the same source binding. The test reconstructs diffs without calling any generated function.
