# Reproduce Study 22

## Offline verification

Use Python 3.12 and Git. Run these commands at the root of the research checkout. No access to a model is needed. Static verification checks internal consistency. It cannot authenticate a provider's original counts.

~~~sh
git clone --depth 1 --branch research/checked-workflow https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m unittest tests.test_workflow22 -q
python3 -B -S -m bench.workflow22.report --check
python3 -B -S -m bench.workflow22.prefetch --check
python3 -B -S -m bench.workflow22.upstream --check
python3 -B -S -m bench.workflow22.publish --check
~~~

The report replays the order, tool requirement, initial prompts, retries, parsing, scope checks and grades. Each observation links to the full request through a digest. Summary files also contain the repository efficiency evaluator's matched outputs. The prefetch check compares the first tool attempt with a fresh inline call on each pair. The upstream check binds every valid proposal to the tested source bytes. The final step compares the dashboard, share materials and offline archive with their inputs.

For a separate network check, `python3 -B -S -m bench.workflow22.sources` downloads only the pinned public source, dependency, licenses and test files from GitHub using curl and checks byte equality. No third-party Python code runs on the host.

## Inspect one job

~~~sh
python3 -B -S -m bench.workflow22 --job 1
python3 -B -S -m bench.workflow22 --job 1 --source
~~~

The [live records](live.jsonl) contain the requested model, token counters for each model turn, source tool call count, final reply, parser result, four observations and times. Each turn lists input and cached input. Output is the session total. [Reserved grades](grades.jsonl) bind to the same records in order. An invalid patch has no test observations. The only available tool takes no arguments and responds with a deterministic numbered text view. A missing tool call fails the primary attempt.

The host limits edits to one existing function body. The submitted list contains at most 64 unique absolute line addresses and 8,192 replacement characters. An unambiguous quoted positive ASCII decimal address up to seven digits is accepted. The host retains original file numbers and rejects edits to omitted or protected lines. The display filter checks syntax after dropping docstrings. A docstring or comment can still contain important requirements. Use the original code for validation.

## Rerun the guests

The host used Python 3.12 and Wasmtime 51.0.0. Use a disposable checkout. The guest uses the repository's pinned CPython WASI interpreter. It is downloaded on first use. Each store has a read-only standard library, a 160 MiB limit and an instruction budget. The host never imports a proposal. Avoid executing any model reply directly.

~~~sh
mkdir -p runs/gw22/replay
uv venv --python 3.12 runs/gw22/env
PY=runs/gw22/env/bin/python
uv pip install --python "$PY" wasmtime==51.0.0
"$PY" -B -m bench.workflow22.replay runs/gw22/replay
~~~

This path recomputes both reference revisions, the primary live checks, all independent outcomes, the inline checks and the selected upstream tests from the archived public material. It takes longer than static verification. No Git checkout of a dependency is needed.

## Collect a separate live trial

This path spends real model quota. The measurements used Codex CLI 0.180.0 with access to GPT-6 Luna and GPT-6.1 Terra. Use the environment above with a configured Codex CLI. New calls are stochastic. No study changes the installed agent configuration.

~~~sh
mkdir -p runs/gw22/new
"$PY" -B -m bench.workflow22.study live runs/gw22/new
"$PY" -B -m bench.workflow22.study grade runs/gw22/new
"$PY" -B -m bench.workflow22.prefetch run runs/gw22/new
"$PY" -B -c 'from pathlib import Path; import json; from bench.workflow22.report import analyze; print(json.dumps(analyze(Path("runs/gw22/new")),indent=2))' > runs/gw22/new/summary.json
"$PY" -B -c 'from pathlib import Path; import json; from bench.workflow22.prefetch import analyze; print(json.dumps(analyze(Path("runs/gw22/new")),indent=2))' > runs/gw22/new/inline.json
~~~

The main schedule has 48 jobs, up to two sessions per job and one tool call per session. The inline follow-up has 16 more sessions. The live schedule is serial. Independent grading can use three guest stores in parallel, writing results in order. That scheduling change was made before independent grading. The inline comparison runs after the primary model calls. The measured clocks exclude initial guest compilation. Some independent validation overlapped other work on this machine. Preserve any partial ledger after a service interruption and resume only a matching prefix.

## Render the archived result

Use Node.js with Playwright and Chromium available. The D3 chart dependency is vendored. The PDF export includes the previous research cards.

~~~sh
mkdir -p runs/gw22
python3 -B -S -m bench.workflow22.publish
node bench/contracts/export.cjs workflow22
node bench/workflow22/check.cjs
python3 -B -S -m bench.workflow22.publish --zip
python3 -B -S -m bench.workflow22.publish --check
~~~

Browser fonts and PDF metadata may differ between machines. The ZIP compares against local outputs. Open the extracted `index.html` in a browser to inspect any job without network access.

## Try the view on your code

From the checkout, substitute a UTF-8 Python file of your choice. These commands print source to your terminal. They do not execute the module or submit it to a model. Inspect the output before sharing it. The filter is not a redaction tool.

~~~sh
python3 -B -S -m bench.workflow22.view bench/workflow22/view.py --full
python3 -B -S -m bench.workflow22.view bench/workflow22/view.py
~~~

Use LF endings and a regular file up to 1 MiB. The command refuses a change to the parsed executable structure, including cases where a multiline string looks like comments. A passing check says nothing about the meaning of omitted documentation. The optional count command uses tiktoken. Its first run may download tokenizer data. These counts exclude model instructions, tool framing, repeated context and output.

~~~sh
uv pip install --python "$PY" tiktoken==0.14.0
"$PY" -B -m bench.workflow22.view bench/workflow22/view.py --counts
~~~

## Scope of the additional upstream checks

We added this analysis after the main trial started. The pinned test files ran as supplied in a guest with modules loaded from memory. Python's unittest machinery runs individual time parser methods, including the doctest method. A small adapter provides the two pytest features used by the other test files, parameter expansion and expected exceptions. The adapter does not provide pytest discovery, plugins or conftest behavior. Each version of a module with different bytes was checked separately. Identical versions share the recorded result. The checks apply to the four selected files only. Their results never trigger a retry.
