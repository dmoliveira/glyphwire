# Reproduce Study 26

Use Python 3.12 at the root of a research/checked-receipts checkout. Offline verification requires only the standard library after cloning. It does not call a model or execute proposals. A replay checks internal consistency, including exact request and source bindings, the order and arguments of tool calls, tool response hashes, patch digests, local and reserved grades and matched metrics. It cannot authenticate a provider's reported usage or times.

~~~sh
git clone --depth 1 --branch research/checked-receipts https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m unittest tests.test_receipt26 -q
python3 -B -S -m bench.receipt26.progress results/receipt26
python3 -B -S -m bench.receipt26.report --check
python3 -B -S -m bench.receipt26.publish --check
~~~

The progress command checks a completed prefix only. Accepted means the proposal passed local checks and finalization. Reserved failures and call budgets are accounted for in the report. The optional final-message token check uses tiktoken 0.14.0 and both cl100k_base and o200k_base. First use may download encoding assets.

~~~sh
python3 -B -m bench.receipt26.wire --check
~~~

## Recheck actual behavior in a guest

Use a disposable environment without credentials. Follow the fixture preparation section in results/fallback/REPRODUCE.md. This prepares pinned public packages, a CPython WASI build and Wasmtime 51.0.0. No upstream package needs installation on the host. Treat all model-generated code as untrusted. The runner checks the allowed function and module scope before staging a patched package in a temporary tree. The guest has bounded fuel and memory, read-only imports, fixed environment, bounded output and no inherited sockets. No recorded patch is applied to the working tree.

~~~sh
PY=runs/fallback/env/bin/python
S=results/receipt26
R=runs/recheck26
mkdir -p "$R"
"$PY" -m bench.receipt26.index --check
cp "$S/model-0.jsonl" "$S/model-1.jsonl" "$R/"
"$PY" -m bench.receipt26.grade "$R"
"$PY" -m bench.receipt26.report "$R"
cmp "$R/reserved.json" "$S/reserved.json"
cmp "$R/summary.json" "$S/summary.json"
~~~

Regrading executes all logged local attempts again. It then executes each distinct locally passing body per task against its reserved probes in a separate guest. The same task and body share reserved results. No reserved outcomes are sent to the models.

## New live sessions

This consumes model quota and runs generated edits inside the local sandbox during inference. Use an isolated workspace with the same prepared fixtures. Only the host CLI needs access to the account. We used Codex CLI 0.180.0 with the app-server interface, isolated dynamic tools, low reasoning effort, ephemeral threads, two model streams and no provider fallback. The guest receives no host credentials. Use a fresh results directory. Repeating the command on a valid completed prefix resumes unfinished work. Avoid mixing streams from different protocols.

~~~sh
R=runs/new26
mkdir -p "$R"
"$PY" -m bench.receipt26.index --check
"$PY" -m bench.receipt26.study "$R"
"$PY" -m bench.receipt26.report "$R"
~~~

A second terminal can inspect the current prefix with python3 -B -S -m bench.receipt26.progress runs/new26. Fresh inference can vary in calls, edits, latency and cache usage. There is no artificial cache warmup. Time spent in tools is measured around the host callbacks. The residual includes model service, transport and scheduling. These measurements cannot separate model computation from network or queue delays.

## Explorer and graphics

The HTML explorer embeds D3 and the evidence required for offline comparison. Run python3 -B -S -m bench.receipt26.publish to regenerate HTML from the checked-in records. Run node bench/receipt26/check.cjs and node bench/contracts/export.cjs receipt26 with Playwright and Chromium installed. Regenerate the evidence archive with python3 -B -S -m bench.receipt26.publish --pack after rendering the cards. The ZIP includes licenses, source excerpts, pins, test records, response traces and the dashboard. The repository contains the runners.

## Post hoc final-text check

The original protocol accepts an echoed edit only if applying it gives the exact function text last tested. During collection we saw an echo with different text and the same parsed Python tree. The diagnostic reruns every parseable mismatch on the local and reserved checks and never replaces the primary scores. Run python3 -B -S -m bench.receipt26.diagnostic results/receipt26 for static replay. In the separate guest grading environment, use the diagnostic module with the recheck directory and --execute to generate diagnostic.json. Compare that file with the archived diagnostic. Matching ASTs and selected test outputs cannot guarantee equivalence in every environment.

## Last-turn replay and Host follow-up

The replay removes only the final input, retaining all output. The Host run changes the tool list and tests the returned edit outside the model session. See [the follow-up design](HOST.md). The offline unit tests verify both summaries. To also repeat the guest checks, reuse the variables and prepared fixtures above.

~~~sh
python3 -B -S -m bench.receipt26.stop --check
mkdir -p "$R/host"
cp "$S/host/model-0.jsonl" "$S/host/model-1.jsonl" "$R/host/"
"$PY" -m bench.receipt26.host_grade grade "$R/host"
"$PY" -m bench.receipt26.host_grade report "$R/host"
cmp "$R/host/reserved.json" "$S/host/reserved.json"
cmp "$R/host/summary.json" "$S/host/summary.json"
~~~

For a fresh paid run, use a new host subdirectory under the directory containing the matching main run. The second command reads both sets of traces.

~~~sh
mkdir -p runs/new26/host
"$PY" -m bench.receipt26.host runs/new26/host
"$PY" -m bench.receipt26.host_grade report runs/new26/host
~~~
