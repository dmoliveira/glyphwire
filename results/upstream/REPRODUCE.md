# Reproduce Study 19

Work at the root of the [research branch](https://github.com/dmoliveira/glyphwire/tree/research/upstream-repairs). The recorded runs used Python 3.12.16, pytest 8.4.2 and Codex CLI 0.180.0 on macOS. The archive includes only public source excerpts, model replies, usage, elapsed times, test outcomes and study material.

## Offline, with the standard library

```sh
python3 -m bench.upstream
python3 -m bench.upstream --repeat --task integer --model gpt-6-luna --arm body
python3 -m bench.upstream.verify --quick
python3 -m bench.upstream.verify
python3 -m unittest tests.test_upstream -v
```

The first example shows how a proposal can pass the selected upstream tests and still drop a legitimate `None`. The second shows a previously passing test broken by an edit. Both commands display recorded answers and parse the edits without executing them.

The quick verifier binds each prompt, reply, reviewed function digest and test result to the scheduled model, issue and position. It checks the arm totals and reconstructs the audit. The full verifier also recomputes all paired comparisons, 100,000 issue resamples per interval, project exclusions, the decision rules and both HTML files. Neither command can authenticate historical service counters or independently establish the correctness of a saved test result. To check behavior, run the code tests below.

## Rebuild the historical fixtures

Use a clean disposable checkout for this section. Preparation fetches the five public Git histories listed in [the catalog](../../bench/upstream/catalog.py). It extracts the Python package sources and original selected test files by commit, verifies the pins and keeps them under ignored `runs/upstream/`. Every task uses its fix commit's tests on both the parent and fix. Humanize needs a local version stub, set to `0+fixture`. Tests run as `test_public.py` with the selection in [pins.json](pins.json). The extractor skips package test directories and does not install the projects.

```sh
uv venv --python 3.12 runs/upstream/env
uv pip install --python runs/upstream/env/bin/python pytest==8.4.2
python3 -m bench.upstream.prepare
runs/upstream/env/bin/python -m bench.upstream.suite
cmp runs/upstream/preflight.json results/upstream/preflight.json
python3 -m bench.upstream.probes > runs/upstream/probes.json
cmp runs/upstream/probes.json results/upstream/probes.json
```

## Regrade the reviewed responses

**This section executes third-party and model-written Python.** Read the sources and proposed changes before running them in an isolated, disposable environment without credentials or network access. The digest check is an allowlist. A temporary directory, a minimal environment and Python isolated mode do not sandbox hostile code.

```sh
python3 -m bench.upstream.patches results/upstream/trials.jsonl 0
python3 -m bench.upstream.patches results/upstream/repeat.jsonl 0 --repeat
runs/upstream/env/bin/python -m bench.upstream.grade results/upstream/trials.jsonl runs/upstream/new-grades.jsonl 80
runs/upstream/env/bin/python -m bench.upstream.grade results/upstream/repeat.jsonl runs/upstream/new-repeat-grades.jsonl 40 --repeat
python3 -m bench.upstream.visible
cmp runs/upstream/visible.json results/upstream/visible.json
python3 -m bench.upstream.extra results/upstream/trials.jsonl runs/upstream/new-extra.json
python3 -m bench.upstream.extra results/upstream/repeat.jsonl runs/upstream/new-repeat-extra.json --repeat
cmp runs/upstream/new-extra.json results/upstream/extra.json
cmp runs/upstream/new-repeat-extra.json results/upstream/repeat-extra.json
```

Use fresh output paths for a fresh grade. The grader resumes matching prefixes. It checks the original file and test digests, function boundaries and signature, compares the surrounding module tree and starts a new pytest process with plugin autoload disabled for each patch. It rejects changes in collected test IDs. Compare the grades without machine-specific runtimes.

```sh
python3 - <<'PY'
import json
from pathlib import Path
def scores(path):
    for line in Path(path).read_text().splitlines():
        row = json.loads(line)
        del row["seconds"]
        yield row
for name in ("grades.jsonl", "repeat-grades.jsonl"):
    assert list(scores("results/upstream/" + name)) == list(scores("runs/upstream/new-" + name))
    print(name, "matched")
PY
```

## Optional fresh inference

These two commands use model quota and require access to both named models through an authenticated Codex app server. The runner verifies the original source over HTTPS, opens fresh threads and rejects a different model or any tool call. Replacing a model would change the experiment. Run these commands separately from the untrusted code environment.

```sh
python3 -m bench.upstream.study runs/upstream/fresh.jsonl
python3 -m bench.upstream.study runs/upstream/fresh-repeat.jsonl --repeat
```

New answers vary. Inspect them with `bench.upstream.patches`. Unreviewed digests are refused. Keep any fresh review lists and reports in a separate checkout to preserve this archive. All records here are single responses, with no model feedback, retry or tool call during generation. The two retry policies in [audit.json](audit.json) are retrospective combinations of the separately recorded responses.

## Regenerate the report

```sh
python3 -m bench.upstream.report > runs/upstream/summary.json
python3 -m bench.upstream.repeat > runs/upstream/replication.json
python3 -m bench.upstream.audit > runs/upstream/audit.json
python3 -m bench.upstream.publish
```

The first three commands read the archived inputs. Compare their outputs with the files under `results/upstream` or run the full verifier. The publisher builds both HTML files from the checked-in results and bundled D3 subset. For a local re-export, use Node.js with Playwright 1.62.1 and Chromium available.

```sh
node bench/contracts/export.cjs upstream
node bench/upstream/check.cjs
python3 -m bench.upstream.bundle
python3 -m bench.upstream.bundle --check
```

The layout check runs offline at widths 360, 768 and 1220. It changes all chart filters, opens every patch, checks the two initial scores and follows a link from the issue table to the lost repair. Font rendering and PDF metadata depend on the local system.
