# Reproduce Study 25

Use Python 3.12 and a checkout of the research/option-contracts branch. These checks use the standard library. They do not run proposed code, call a model or authenticate provider counts. They verify prompt bindings, the option oracle, every scheduled result, the paired analysis, the dashboard and the download.

~~~sh
git clone --depth 1 --branch research/option-contracts https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m unittest tests.test_options25 -q
python3 -B -S -m bench.options25.ambiguity --check
python3 -B -S -m bench.options25.report --check
python3 -B -S -m bench.options25.publish --check
~~~

## Try the rule renderer

Use this only for three Boolean options with **known** order. The helper prints one sentence. It does not inspect source, infer policy, change your agent settings or execute commands.

~~~sh
python3 -B -S -m bench.options25 pick returned delivered shipped
python3 -B -S -m bench.options25 pick returned delivered shipped --prose
python3 -B -S -m bench.options25 chain reverse brackets tag
~~~

Pick stops at the first enabled flag. Chain runs every enabled operation from left to right. Supply stable ASCII Python identifiers and include their meanings in the task or code. If you do not know the intended order, preserve the original requirements and resolve the ambiguity first.

## Re-execute recorded proposals

Use a separate disposable environment without secrets. The grade command runs untrusted model-written Python in fresh CPython WASI stores. The guest has a read-only standard library, fixed environment, bounded memory and fuel, and no inherited network sockets. Identical candidate bodies share results within each stream group. The initial runtime preparation downloads the pinned interpreter archive. Use Git and uv from the root of the checkout.

~~~sh
uv venv --python 3.12 runs/gw25-env
PY=runs/gw25-env/bin/python
uv pip install --python "$PY" wasmtime==51.0.0
mkdir -p runs/fallback
"$PY" -c 'from bench.fallback.prepare import install; install()'
R=runs/recheck25
S=results/options25
mkdir -p "$R/short"
for part in . short
do
  cp "$S/$part/model-0.jsonl" "$S/$part/model-1.jsonl" "$R/$part/"
done
"$PY" -m bench.options25.grade "$R"
"$PY" -m bench.options25.grade "$R/short" --short
"$PY" -m bench.options25.report "$R"
cmp "$S/grades.json" "$R/grades.json"
cmp "$S/short/grades.json" "$R/short/grades.json"
cmp "$S/summary.json" "$R/summary.json"
~~~

## Fresh model calls

This consumes quota. Use a separate authenticated Codex CLI with app-server support and access to gpt-6-luna and gpt-6.1-terra. The client uses low reasoning effort, isolated ephemeral read-only threads, no tools and no model fallback. The example below runs sequentially. The original model streams and grading overlapped under load. An existing log resumes from its prefix, so use a fresh directory for a new trial.

~~~sh
R=runs/new25
mkdir -p "$R/short"
for model in 0 1
do
  python3 -B -S -m bench.options25.study "$R" "$model" || exit 1
  python3 -B -S -m bench.options25.study "$R/short" "$model" --short || exit 1
done
~~~

Move the JSONL files into the isolated grading environment and repeat the grading and report commands on that directory. Omit byte comparisons for fresh inference.

## Share materials

Run python3 -B -S -m bench.options25.publish to generate the explorer from the checked-in evidence and embedded D3 build. With Playwright and Chromium installed, run node bench/options25/check.cjs and node bench/contracts/export.cjs options25. Use the publish module with --pack after exporting. The ZIP contains the explorer, traces, grades, protocols, analysis and share files. The source code is in the repository.

## Historical transfer check

The selected follow-up keeps its own files in transfer/. Study 21 supplies the original prompts, cases and adapters. Source attribution, pins and notices are in results/edits and included with the download. Use the same isolated grading environment. The report uses the same provider usage accounting as the option study.

~~~sh
mkdir -p "$R/transfer"
cp "$S/transfer/model-0.jsonl" "$S/transfer/model-1.jsonl" "$R/transfer/"
"$PY" -m bench.options25.transfer grade "$R/transfer"
"$PY" -m bench.options25.transfer report "$R/transfer" > "$R/transfer/summary.json"
cmp "$S/transfer/grades.json" "$R/transfer/grades.json"
cmp "$S/transfer/summary.json" "$R/transfer/summary.json"
~~~

To collect fresh model observations in a separate authenticated environment, create a new directory and run python3 -B -S -m bench.options25.transfer live DIRECTORY 0 followed by the same command with 1. This consumes quota. Move the two logs to the isolated grader. Use grade and report as above, skipping comparisons to historical observations.
