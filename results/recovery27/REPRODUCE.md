# Reproduce Study 27

Use Python 3.12 from the repository root. The offline checks need only the standard library. They validate the trace, recompute totals and check the portable archive. They cannot independently authenticate provider usage or timing.

~~~sh
git clone --depth 1 --branch research/session-recovery https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m unittest tests.test_recovery27 -q
python3 -B -S -m bench.recovery27.publish --check
~~~

## Repeat the sandbox checks

Follow the [fixture preparation steps](../fallback/REPRODUCE.md) in a disposable workspace. Use the same pinned packages, Wasmtime 51 and CPython WASI guest as Study 26. Model edits are untrusted. Only evaluate them inside the bounded guest. The grading step replays tool responses, independently executes local proposals and tests each distinct locally passing function against reserved examples in a fresh guest. The grader never applies a proposal to the working tree.

~~~sh
PY=runs/fallback/env/bin/python
R=runs/recheck27
S=results/recovery27
mkdir -p "$R"
"$PY" -B -m bench.receipt26.index --check
cp "$S"/*.jsonl "$R/"
"$PY" -B -m bench.recovery27.report grade "$R"
"$PY" -B -m bench.recovery27.report report "$R"
cmp "$R/reserved.json" "$S/reserved.json"
cmp "$R/summary.json" "$S/summary.json"
~~~

## Repeat live collection

This uses model quota. We used Codex CLI 0.180.0 with isolated read-only ephemeral threads, dynamic tools, low effort, two model streams and model fallback disabled. Use the same prepared guest and a new directory. A valid completed prefix can be resumed. The two collection commands run before reserved grading. New runs can differ.

~~~sh
R=runs/new27
mkdir -p "$R"
"$PY" -B -m bench.recovery27.study "$R"
"$PY" -B -m bench.recovery27.rescue "$R"
"$PY" -B -m bench.recovery27.report grade "$R"
"$PY" -B -m bench.recovery27.report report "$R"
~~~

Each model file stores a pair per line. A Host failure adds two retry traces to that pair. The separate rescue file contains only the escalation sessions. Provider input and cache reads are recorded by model step. Output is aggregated per turn request. Keep subtracts previously counted usage from cumulative thread counters. Fresh and Rescue record separate session boundaries. The paired comparisons use scripts/evaluate_efficiency.py.

## Visual checks

The offline dashboard embeds D3. With Playwright and Chromium installed, run the following against the archived results.

~~~sh
python3 -B -S -m bench.recovery27.publish
node bench/recovery27/check.cjs
node bench/contracts/export.cjs recovery27
python3 -B -S -m bench.recovery27.publish --pack
~~~

## Separate line-number diagnostic

The diagnostic is specific to the archived Luna rounding retry. It changes exactly one line number after seeing a failure. This hand-selected example is excluded from policy scoring. To reproduce it after preparing the guest, run the following on a copy of the original trace.

~~~sh
mkdir -p runs/probe27
cp results/recovery27/model-0.jsonl runs/probe27/
"$PY" -B -m bench.recovery27.diagnostic runs/probe27 --execute
cmp results/recovery27/diagnostic.json runs/probe27/diagnostic.json
python3 -B -S -m bench.recovery27.diagnostic results/recovery27
~~~
