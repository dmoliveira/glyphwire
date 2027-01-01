# Reproduce Study 29

Use Python 3.12 in the repository root. The offline checks require only the standard library. They validate each bound prompt, clarification, reply, and selected span as well as the derived totals. The records cannot independently authenticate provider usage or latency.

~~~sh
git clone --depth 1 --branch research/typed-guards https://github.com/dmoliveira/glyphwire.git
cd glyphwire
python3 -B -S -m unittest tests.test_typed29 -q
python3 -B -S -m bench.typed29.controls --check
python3 -B -S -m bench.typed29.publish --check
~~~

To independently validate the excerpts, prepare the pinned package directories following [Study 20](../fallback/REPRODUCE.md), then run the following command.

~~~sh
python3 -B -S -m bench.typed29.fixtures --check
~~~

The host finds direct, two-argument isinstance calls testing a simple variable, excluding nested functions, lambdas and classes. It compares the result of wrapping the selected call with trace(...) to the same transformation on the intended call. It parses the result without importing the package or running instrumented code. The intended call is uniquely identified by its original line in each selected example. The separate control counts first-answer uniqueness over every eligible site, including sites outside the selected targets. It uses perfect addresses, with no model calls.

## Live replication

These commands consume model quota. We used Codex CLI 0.180.0, isolated ephemeral read-only threads, no tools, low effort and model fallback disabled. Both scripts run one stream per model. The follow-up began during primary collection. Reusing a directory resumes its completed prefix. Fresh results may vary.

~~~sh
mkdir -p runs/new29/labels
python3 -B -S -m bench.typed29.study runs/new29
python3 -B -S -m bench.typed29.labels runs/new29/labels
python3 -B -S -c 'from pathlib import Path; from bench.typed29.report import analyze; print(analyze(Path("runs/new29")))'
~~~

Line, Name and Typed use the same instructions for clarification. The client subtracts the prior cumulative usage for the second request, then the report sums both requests. Each step includes input and output. The report uses scripts/evaluate_efficiency.py for matched accounting.

## Offline explorer and card

With Playwright and Chromium installed, rebuild the dashboard and PDF from the archived evidence and authored card. The ZIP contains the dashboard, traces, summaries, excerpts and upstream license notices. The checkout contains the code.

~~~sh
python3 -B -S -m bench.typed29.publish
node bench/typed29/check.cjs
node bench/contracts/export.cjs typed29
python3 -B -S -m bench.typed29.publish --pack
~~~

## Shared-line comparison

The last 20 live requests targeted all five sites sharing a physical line with another eligible call. These are additional paid calls and are reported separately. The offline archive check above verifies those records as well.

~~~sh
mkdir -p runs/new29/shared
python3 -B -S -m bench.typed29.shared runs/new29/shared
python3 -B -S -c 'from pathlib import Path; from bench.typed29.shared import analyze; print(analyze(Path("runs/new29/shared")))'
~~~
