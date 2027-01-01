# Reproduce Study 23

Use Python 3.12 at the root of a checkout of the research/module-routing branch. The first block needs only the standard library after cloning. It verifies schedules, menu and prompt bindings, visible line restrictions, recorded outcomes, policy selection, matched comparisons, bootstrap intervals, the dashboard and ZIP. It cannot authenticate provider counters or establish what an unexecuted edit would do.

~~~sh
git clone --depth 1 --branch research/module-routing https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m unittest tests.test_routing23 -q
python3 -B -S -m bench.routing23.study verify results/routing23
python3 -B -S -m bench.routing23.joint verify results/routing23
python3 -B -S -m bench.routing23.report --check
python3 -B -S -m bench.routing23.diagnostic results/routing23
python3 -B -S -m bench.routing23.publish --check
~~~

## Re-execute the submitted code

Use a disposable environment. From the repository root follow the fixture preparation in results/fallback/REPRODUCE.md. This downloads the pinned public projects, CPython WASI build and dependencies. Use the same Python version and Wasmtime 51.0.0. The guest receives a read-only project tree and interpreter files with a memory limit and fuel budget. It has no inherited host environment or network sockets. Treat all generated code as untrusted. Only run the grading steps inside an isolated environment without credentials.

~~~sh
PY=runs/fallback/env/bin/python
R=runs/recheck23
S=results/routing23
mkdir -p "$R"
"$PY" -m bench.routing23.index --check
"$PY" -m bench.routing23.joint preflight "$R"
cmp "$S/joint-fixtures.json" "$R/joint-fixtures.json"
cp "$S/live.jsonl" "$S/joint.jsonl" "$S/bundle.jsonl" "$R/"
"$PY" -m bench.routing23.study grade "$R"
"$PY" -m bench.routing23.joint grade "$R"
"$PY" -m bench.routing23.joint bundle_grade "$R"
"$PY" -m bench.routing23.diagnostic "$R" --execute
"$PY" -m bench.routing23.report "$R"
for name in grades joint-grades bundle-grades diagnostic summary
do
  cmp "$S/$name.json" "$R/$name.json" || exit 1
done
~~~

The main grader groups identical task and edit lists. It checks visible and reserved cases separately. Joint grading applies both edits at once and checks all three functions. The diagnostic is specific to the two archived suffix failures. Never run that diagnostic as a general repair rule.

## Fresh model calls

This consumes model quota. Use a separately authenticated Codex CLI with app-server support and access to gpt-6-luna and gpt-6.1-terra. The client requests low reasoning effort, ephemeral read-only threads, isolated dynamic tools and no model fallback. The file reader returns only pinned excerpts by ID. Run the following from the checkout with a new directory. Existing logs resume from the scheduled prefix.

~~~sh
R=runs/new23
mkdir -p "$R"
cp results/routing23/joint-fixtures.json "$R/"
python3 -B -S -m bench.routing23.study live "$R"
python3 -B -S -m bench.routing23.joint live "$R"
python3 -B -S -m bench.routing23.joint bundle "$R"
~~~

Move the three resulting JSONL files into the separate grading environment. Use the same preflight, grading and report commands above with the new directory. Skip the historical diagnostic and byte comparisons on fresh inference. Model responses and times will vary.

The dashboard is generated with python3 -B -S -m bench.routing23.publish and embeds the repository's licensed D3 build. Use node bench/contracts/export.cjs routing23 with Playwright and Chromium for the card and collected PDF. Run the publish module with --pack after exporting. The ZIP contains the dashboard, study notes, traces, fixtures, grades, pin and license files, and share materials. The repository contains the runners.
