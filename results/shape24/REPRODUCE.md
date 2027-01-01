# Reproduce Study 24

Use Python 3.12 at the root of the research/structured-edits checkout. The first commands require only the standard library after cloning. Static replay checks order, prompts, raw reply parsing, recorded results, matched comparisons and the offline ZIP. This cannot authenticate provider counters or replace guest execution.

~~~sh
git clone --depth 1 --branch research/structured-edits https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m unittest tests.test_shape24 -q
python3 -B -S -m bench.shape24.report --check
python3 -B -S -m bench.shape24.publish --check
~~~

To reproduce the representation counts, use tiktoken 0.14.0 with the cl100k_base and o200k_base encodings. First use can download tokenizer assets.

~~~sh
python3 -B -m bench.shape24.wire --check
~~~

## Execute the historical checks again

Use a disposable environment without credentials. Follow the fixture preparation in results/fallback/REPRODUCE.md to prepare the pinned runtime, dependency and pydash snapshot. The extracted functions use Study 21's checked-in cases and adapters. The two-module test uses Study 23's shared parent snapshot. Neither grader runs the generated functions on the host. The WASI guests have bounded fuel and memory, read-only mounts, a fixed environment and no inherited network sockets. Treat all proposals as untrusted. Keep inference and grading separate.

~~~sh
PY=runs/fallback/env/bin/python
R=runs/recheck24
S=results/shape24
mkdir -p "$R/compact"
for part in . compact
do
  cp "$S/$part/model-0.jsonl" "$S/$part/model-1.jsonl" "$R/$part/"
done
"$PY" -m bench.shape24.grade "$R"
"$PY" -m bench.shape24.grade "$R/compact" --compact
"$PY" -m bench.shape24.report "$R"
cmp "$R/grades.json" "$S/grades.json"
cmp "$R/compact/grades.json" "$S/compact/grades.json"
cmp "$R/summary.json" "$S/summary.json"
~~~

The grader executes each distinct accepted function body once per run on its complete set of expressions. For pydash it checks the two edits in one guest with all three functions. Each repeated result is bound to the original row. A bad address or invalid module rejects the batch. No partial credit.

## Fresh model calls

This uses model quota. We used Codex CLI 0.180.0, its app-server turn/start outputSchema option and two isolated model streams. The local CLI schema can be inspected with codex app-server generate-json-schema --out runs/schema. Both probes are unscored. A fresh run requires access to the exact models and a new directory. The scripts resume an existing prefix.

~~~sh
R=runs/new24
mkdir -p "$R/compact"
python3 -B -S -m bench.shape24.probe
for model in 0 1
do
  python3 -B -S -m bench.shape24.study "$R" "$model" || exit 1
  python3 -B -S -m bench.shape24.study "$R/compact" "$model" --compact || exit 1
done
~~~

This example uses sequential streams. Original streams overlapped under load and grading ran concurrently. Copy the new traces to the separate grading environment and rerun the grade and report commands there. Omit the byte comparisons on fresh inference. The models, timing and recorded results can vary.

## Explorer

The publish module renders the dashboard using the repository's embedded D3 build. With Playwright and Chromium installed, run node bench/shape24/check.cjs and node bench/contracts/export.cjs shape24. Run python3 -B -S -m bench.shape24.publish --pack after generating the HTML, card and PDF. Source notices for adapted functions and pydash are included in the download and in results/edits and results/fallback.

## Selected diagnostic

The cue directory has eight extra sessions. Run python3 -B -S -m bench.shape24.cue report results/shape24/cue for static replay. For an independent guest check, copy only its two JSONL files into a fresh directory and run the cue module with grade and that directory using the WASI environment. Compare grades.json and rerun report. For new authenticated calls, use the cue module with live and a new empty directory before grading separately. The cue derives from the selected failure, so these outcomes stay separate.
