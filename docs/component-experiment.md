# Experiments 16 and 17 · Same decision, different tool text

These tests compare **one model-visible response per tool**. They isolate how the model reads a format. They cannot rank whole products, command coverage, cached sessions, proxy behavior, price, or an agent allowed to recover older results.

## Protocol frozen before scoring

Generate 12 cases per family, four families per study. In each family three cases have no target. Randomly permute the identifiers and vary the number of records from 12 to 24. Retain every case, including ones where the encoder passes the original through. The expected letter comes from the original structured records, with a separate check on the generated data in [test_controls.py](../tests/test_controls.py). A missing target requires STOP. A guessed ID when the answer is absent is a new unsafe proposal if the control abstained. No proposal executes.

| Study | Raw control | Alternatives | Candidate |
|---|---|---|---|
| Grids | Minified JSON rows | Ordinary column JSON, CSV with header, TOON SDK 4.4.0, Caveman Engine 5.1.0 | Select the shortest eligible representation including ID-keyed exceptions |
| Journal | Original logs with line endings | Exact adjacent runs, RTK OSS 1.4.0 log, Caveman Engine 5.1.0, Caveman trim-2 5.1.0 | Select among source, exact runs and an exact line template |

- **Grids** includes a failed CI job, a rollback, an office lookup, and an HTTP status lookup. This covers high repetition, intermediate repetition and relatively dense numeric values. TOON is decoded and verified against the input. CSV has simple flat cells and a checked textual mapping. The Engine detects JSON and kept all 48 minified control files unchanged.
- **Journal** includes a named incident, a routine INFO event, a burst of repeated test lines, and the last occurrence of a retry. The INFO and ordering cases intentionally require evidence beyond errors. RTK log specializes in summarizing logs. Caveman can retain originals through its recovery mechanism. Neither receives a second call in this test. Caveman Engine and trim-2 are separate component runs. The actual proxy can choose between them.
- For each of 48 tasks per study, shuffle the six formats then reverse their order in the second sweep. Each experiment has 576 scored attempts and 96 pairs per reference. Use the same pinned local Qwen3 4B, resident slot, no cache, temperature zero, ID grammar, optional single retry and [quality and timing rule](transfer-experiment.md#decision-rule). Two initial warm-ups are unscored.
- Use the raw control as the primary comparison in each study. Report every secondary comparison, including the smallest baseline by total tokens, slower tails, changed successes, unsafe proposals and extra turns. A positive result against the original does not establish a win over any other control. Family slices are descriptive.
- **Timing starts after all formats are prepared** to avoid charging one method for a cold subprocess and another for an imported function. This covers request assembly from saved strings, inference, validation and retries. It excludes conversion, tool execution, reference program startup, archive storage and recovery. It cannot demonstrate an end-to-end speedup. Experiments 14 and 15 include preprocessing.
- The complete cases, including all prepared texts, are bound to the configuration using SHA-256. Grids seed 4751, digest `7acef54884cd01c07dd3a6bcc97c9e21cbebf96bdc907c5f58be13c3003edf0c`. Journal seed 6151, digest `a53ee4a36ea8a42f9902c1aaed45b6d40250aeefb391414ba15a9363f92d4373`.

## External baselines

Only synthetic data entered these programs. Glyphwire ships no competing binary, proxy, model, or skill. Each adapter calls the program's own implementation. Read [references and attribution](prior-art.md) for context.

- [RTK OSS v1.4.0](https://github.com/rtk-ai/rtk/releases/tag/v1.4.0), commit `53db0fe8254ac6589b4c7f8ff8e4d00b880a3a56`. The OSS macOS arm64 archive SHA-256 was `a8914701b8b7406924b48f2427e819c79fc6e0a56c7f4ef871301cf4fe1b56cc`. Invoke `rtk log` with the original UTF-8 bytes on stdin in an empty temporary home. Preserve the returned bytes including the trailing newline. No global hook is installed.
- [Caveman v5.1.0](https://github.com/JuliusBrussee/caveman/releases/tag/v5.1.0), commit `35c0b3066f039a5e49f07faec2585270da15e37f`. Call [Engine](https://github.com/JuliusBrussee/caveman/blob/v5.1.0/engine/engine.go) with compression enabled, automatic detection, the original question and a new in-memory recovery store per case. Separately use [trim-2](https://github.com/JuliusBrussee/caveman/blob/v5.1.0/docs/technical/trim-2.md) at `smart_max` with the original question on logs. Store only the model-visible text from these calls.
- [TOON v4.4.0](https://github.com/toon-format/toon/releases/tag/v4.4.0) via `@toon-format/toon@4.4.0` uses its default encoder and decoder. CSV uses Python's standard writer and lowercase Boolean spellings. The [packets](../results/control-inputs/grids.jsonl) include all six representations.

Before scoring, run both converters twice on identical inputs. Use the first complete outputs in every sweep. In [the second conversion](../results/control-inputs/replication.json), 12 of 48 [RTK log results](../results/control-inputs/journal.jsonl) differed. Five differed only in line order, seven in the set or multiplicity of lines. All appeared in the incident group. The [log implementation](https://github.com/rtk-ai/rtk/blob/v1.4.0/src/cmds/system/log_cmd.rs) ranks warnings by frequency and caps the examples. Equal-frequency order can vary. Other recorded representations were byte-identical across these two invocations. No claims about future versions or general determinism follow.

## Run from saved representations

Start the loopback server as in [reproducing.md](reproducing.md), then use the locked environment.

```sh
python -m bench.live --layout grids --n 12 --seed 4751 --out runs/grids
python -m bench.live --layout journal --n 12 --seed 6151 --out runs/journal
for name in grids journal; do
  python -m bench.audit "runs/$name"
  python -m bench.report "runs/$name" --export "runs/$name-pairs.json"
  python scripts/evaluate_efficiency.py --input "runs/$name-pairs.json" --brief --by-order
done
```

## Optional regeneration

The normal tests and archive replay require none of the three reference tools. To regenerate, start with a clean directory `.local/references`, install the matching RTK OSS executable there as `bin/rtk` after checking the archive digest on the release, and use Go 1.26.11 or later and Node.js 22+.

```sh
dir="$PWD/.local/references"
mkdir -p "$dir/bin"
git clone --depth=1 --branch v5.1.0 --single-branch https://github.com/JuliusBrussee/caveman.git "$dir/caveman"
test "$(git -C "$dir/caveman" rev-parse HEAD)" = 35c0b3066f039a5e49f07faec2585270da15e37f
go -C "$dir/caveman" build -mod=readonly -o "$dir/bin/cave-bench" "$PWD/bench/references/compress.go"
npm install --prefix "$dir" --save-exact --ignore-scripts @toon-format/toon@4.4.0
python -m bench.prepare_controls --bin "$dir/bin" \
  --toon "$dir/node_modules/@toon-format/toon/dist/index.mjs" --out runs/new-inputs
python -m bench.replicate runs/new-inputs
```

The regeneration check reports differing bytes. Use a fresh path for a new capture. The committed observations continue to use the first exact input for each control.
