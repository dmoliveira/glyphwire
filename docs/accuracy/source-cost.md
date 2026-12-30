# How much work should the source do?

[Interactive study](https://dmoliveira.github.io/glyphwire/accuracy/#jobs) · [Workflow guide](README.md#read-a-github-actions-attempt) · [Reproduction guide](reproduce.md) · [Timing code](../../bench/source_cost.py)

For a reply at the trusted source, Glyphwire can check one complete page once and display the result. In [the preview](https://github.com/dmoliveira/glyphwire/blob/76109ee7091acbe12c1b7f3ed1667db5384ee534/glyphwire/job_page.py), the same process issued its own receipt and immediately verified it against the same data. This repeated work provided no independent evidence. The [current reader](../../glyphwire/job_page.py) still checks the approved question, attempt, fields, job inventory and answer. Keep the producer reference and its checks whenever the data crosses a boundary.

## Three runs on a shared Mac

Each row covers **2,400 pairs** on the same 1,200 workflow questions in both orders. The clock covers one in-memory Python call. Both methods use zero model calls. The earlier model measurements keep their original times. This comparison does not measure a CLI launch, network request, user-facing agent turn or model speed.

| Run | Total time, preview → current | Median | p95 | p99 | Slower pairs |
|---|---:|---:|---:|---:|---:|
| [First](../../results/accuracy/source-cost.jsonl) | 19.488 → 8.848 s | 1.054 → 0.376 ms | 48.05 → 17.83 ms | 97.94 → 68.30 ms | 455 |
| [Repeat](../../results/accuracy/source-repeat.jsonl) | 16.883 → 7.686 s | 0.599 → 0.253 ms | 38.85 → 20.42 ms | 103.94 → 53.90 ms | 450 |
| [Debian 13 VM](../../results/accuracy/source-debian.jsonl) | 5.003 → 2.562 s | 0.334 → 0.163 ms | 6.86 → 2.77 ms | 48.74 → 21.95 ms | 380 |

On macOS the elapsed totals fell by 54.6% and 54.5%. Process CPU time fell by 54.4% and 53.1%. The Debian 13 virtual machine ran on the same hardware. Its elapsed total fell by 48.8% and process CPU time fell by 49.7%. The host was busy and the runs took place at different times. Compare the two readers **within** each run. These results cannot rank operating systems. All three comparisons include individual regressions.

The first trial imported the preview’s job reader with the current support modules. For the repeat and the Debian run we extracted the whole preview package. Only `job_page.py` differed between those library trees. The [timing table](source-times.csv) also splits each trial by which method ran first.

The check compared exact results for 640 answers, 436 confirmed absences and 124 holds. Both implementations also held 720 unsupported requests. All 1,076 transferable bindings agreed. The 600 plural questions are separate because only the current reader supports them.

## Reproduce

Run from the repository root with Python 3.12.16, the version used for the timing runs. A replay uses only the checked-in evidence. It verifies the task order, expected statuses, sweep coverage and clock fields before recomputing the summary. Raw rows store the task, outcome, sweep, first method and both time measurements in nanoseconds. The recorded times cannot be inferred from the source.

```sh
python -m bench.source_cost
python -m bench.source_cost --read results/accuracy/source-repeat.jsonl
python -m bench.source_cost --read results/accuracy/source-debian.jsonl
```

For a fresh measurement, use a full clone with the trusted preview commit available. The following commands extract its Python package into a new temporary directory and write a separate JSONL file there. They leave the installed CLI and original measurements alone.

```sh
set -eu
work=$(mktemp -d)
git archive 76109ee7091acbe12c1b7f3ed1667db5384ee534 glyphwire > "$work/preview.tar"
tar -xf "$work/preview.tar" -C "$work"
mv "$work/glyphwire" "$work/preview_glyphwire"
PYTHONPATH="$work" python -m bench.source_cost --measure "$work/measurements.jsonl"
```

The benchmark checks results against a separate loop before timing and compares each timed decision again. It shuffles questions with seed 420734. The second sweep reverses the questions and each pair’s method order. It keeps all holds and outliers. CPU measurements use `process_time_ns` and elapsed measurements use `perf_counter_ns`. All samples come from the [same workflow archive](protocol.md). Treat them as paired engineering checks on known records.
