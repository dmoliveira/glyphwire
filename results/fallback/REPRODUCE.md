# Reproduce the live retry study

Use the root of [the research branch](https://github.com/dmoliveira/glyphwire/tree/research/live-fallback). The recorded host ran Python 3.12.16, Wasmtime 51.0.0, CPython 3.13.15 for WASI and Codex CLI 0.180.0. The primary experiment and the subsequent message test use separate files.

## Inspect without an account or installs

```sh
python3 -m bench.fallback --job 18
python3 -m bench.fallback --job 9 --prompt
python3 -m bench.fallback.verify --quick
python3 -m bench.fallback.verify
python3 -m unittest tests.test_live_fallback -v
```

The first two commands display the recorded replies, host decisions and hidden outcomes. The short check validates every scheduled job and its attempts, the original source views, the rule for retrying, usage and measured durations, the final verdicts and the exploratory results. The full check also reconstructs the intervals and HTML and compares the download to the included files. Both use standard-library Python. Neither runs generated code, contacts a service or measures a new model response. Log replay cannot authenticate provider counters or substitute for rerunning the actual cases.

## Fixture preparation

Use a disposable checkout with Git and uv. The setup downloads six public Git repositories and the [WASI build of CPython](https://github.com/brettcannon/cpython-wasi-build/releases/tag/v3.13.15). We pin the archive by SHA-256 and the original package files by Git revision and byte digest. `typing_extensions` is a separate guest dependency in a dedicated directory. No upstream project is installed on the host. Run the following in the same POSIX shell.

```sh
mkdir -p runs/fallback
uv venv --python 3.12 runs/fallback/env
PY=runs/fallback/env/bin/python
uv pip install --python "$PY" wasmtime==51.0.0
uv pip install --target runs/fallback/deps typing_extensions==4.15.0
"$PY" -m bench.fallback.prepare
"$PY" -m bench.fallback.guest
```

The preflight imports the public source trees inside the guest. It compares the parent to the maintainer version for all 118 expressions. Every example must distinguish the bug and every existing-behavior check must agree. At least one hidden case must fail on every parent. Source tables, selectors, licenses and expected results are recorded in [the fixture definitions](../../bench/fallback/cases.py), [pins](pins.json), [notices](licenses/) and [preflight](preflight.json).

## Recheck actual code behavior

**These commands run third-party and model-written code.** Use a disposable local environment with no secrets, separate from the authenticated inference environment. The [guest runner](../../bench/fallback/guest.py) uses one new Wasmtime store per check. It gives the guest read-only imports of the interpreter library, a dedicated dependency directory and the relevant package tree. The Python guest gets a fixed environment, bounded output, a 192 MiB memory limit and a fuel budget of 40 billion Wasm units. It receives no inherited network sockets or host environment. These controls limit exposure. Use independent isolation when handling untrusted code.

The checker parses JSON, verifies the signature and edit range, compares the enclosing module syntax outside the function and stages the new source in a temporary directory. A malformed edit receives no successful tests. A guest reports Python representations of return values or exception class names. The host compares these against the reference. This checks selected behavior. It cannot establish complete semantic equivalence.

```sh
S=results/fallback
R=runs/fallback
"$PY" -m bench.fallback.grade "$S/live.jsonl" "$R/rechecked.jsonl" --recheck
cmp "$S/grades.jsonl" "$R/rechecked.jsonl"
"$PY" -m bench.fallback.feedback "$S/live.jsonl" "$S/feedback.jsonl" "$R/messages-rechecked.jsonl"
cmp "$S/feedback-grades.jsonl" "$R/messages-rechecked.jsonl"
"$PY" -m bench.fallback.normalize "$S/live.jsonl" > "$R/normalized-rechecked.json"
cmp "$S/normalized.json" "$R/normalized-rechecked.json"
```

The measured jobs are serial. The later grader runs up to three isolated guests concurrently and writes results in schedule order. Use `--workers 1` for a sequential replay. The first grader validates every live decision again with `--recheck` before checking the withheld inputs. It can resume an existing matching prefix. Choose a new output file for a fresh run. The second command pair regrades only the exploratory message experiment on held-out cases. Normalization is a post-hoc replay of two narrow syntax corrections.

## Optional new inference

The steps below use **real model quota**. They require an authenticated Codex app server with both named models. They are unnecessary for reproducing the archived analysis. Keep generated files outside the published results. Do not pass unreviewed inputs or untrusted paths to the live driver.

```sh
"$PY" -m bench.fallback.live "$R/new.jsonl"
"$PY" -m bench.fallback.grade "$R/new.jsonl" "$R/new-grades.jsonl"
"$PY" -m bench.fallback.feedback "$R/new.jsonl" "$R/new-feedback.jsonl"
"$PY" -m bench.fallback.feedback "$R/new.jsonl" "$R/new-feedback.jsonl" "$R/new-feedback-grades.jsonl"
"$PY" -m bench.fallback.normalize "$R/new.jsonl" > "$R/new-normalized.json"
```

The live driver first verifies every prompt excerpt over HTTPS. The model sees the original symptom and a numbered view. It has no tools. Both policies stop after the first accepted edit or the second attempt. Each new call has a fresh thread, with provider fallback disabled. Ten views change and two controls are byte-identical. The two blocks use the same 12 bugs, in reverse order.

Primary inference takes 96–192 calls. The separate error-message comparison takes up to 16 calls. A new sample may produce a different number of retries and different exposure to failed tests. Use new filenames unless deliberately resuming matching logs. Treat any service interruptions separately.

To analyze new observations, pass the text of the first two files to `bench.fallback.report.analysis`. Pass all five file contents in the order live, grades, feedback, feedback grades and normalization to `bench.fallback.audit.audit`. The compact matched-run evaluator is [scripts/evaluate_efficiency.py](../../scripts/evaluate_efficiency.py).

## Printable and interactive materials

```sh
python3 -m bench.fallback.report > runs/fallback/summary.json
python3 -m bench.fallback.audit > runs/fallback/audit.json
python3 -m bench.fallback.publish
node bench/contracts/export.cjs fallback
node bench/fallback/check.cjs
python3 -m bench.fallback.bundle
python3 -m bench.fallback.bundle --check
```

The publisher reads the archived results. Node.js with Playwright 1.62.1 and Chromium is needed for PDF/PNG export and layout checks. The HTML dashboard uses a bundled D3 subset, requires no network access and renders recorded source text as text. The ZIP includes both share formats, the LinkedIn draft and license notices. Browser fonts and PDF metadata depend on the machine.
