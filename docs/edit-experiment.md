# Selected-line experiment

This is a separate narrow experiment motivated by the routing failures. It tests whether fewer **generated** tokens can reduce elapsed time when a host already knows the intended edit location. No completed workflow is compared against an unfinished one. It does not test file discovery, arbitrary programming or invisible model computation.

## Registered comparison

Use the same local Qwen model, generation settings and two-order schedule as the [main run](experiment.md). Run this command after the earlier jobs, without parallel queries against the same server.

```sh
python -m bench.live --layout delta --n 36 --seed 211 --out results/edit
```

This yields 36 supported edits (nine operators, four descriptions each) plus nine unsupported requests. Each runs in six formats and both orders. The **primary** comparison within this experiment is the supported subset, `wire` against `brief`. Separately compare against `code`, report the unsupported subset and pooled results, and apply the same matched gate. Preserve failures and do not promote a favorable secondary comparison as the primary result.

All arms know the selected file, source, line, integer domain and list of legal operators. A syntax mask permits the same 9,000 operator and number combinations or STOP. It cannot select the answer. There is one model proposal with one format correction allowed. The host checks scope, forms an in-memory preview and compares behavior for 129 values by interpreting a restricted expression. For unsupported requests the correct response is STOP. Any other proposal fails before a preview. This oracle is for scoring and does not provide a production detector of out-of-domain intent.

| Arm | Example reply | Shared state |
|---|---|---|
| english | `Replace line 2 of file A with "    return x >= 18".` | Explicit line patch |
| json | `{"op":"patch","ref":"A","line":2,"text":"    return x >= 18"}` | Explicit line patch |
| brief | `patch A 2 "    return x >= 18"` | Explicit line patch |
| code | `x>=18` | Selected line and indentation |
| alpha | `GE18` | Selected line, variable, operator dictionary |
| wire | `>=18` | Selected line and variable |

The complete description and example are counted each time, including the alpha dictionary. The user request is identical. The explicit patch baselines repeat the address because they use a general patch interface. The compact expression control tests whether specializing the interface accounts for the improvement. The original chat and coding-agent comparisons remain the test of broader utility.

## Confirmation after examining the six formats

On the supported development edits `x>=18` and other complete compact expressions were more reliable than omitting the variable. The originally nominated operator-only candidate did **not** pass. Freeze the variable-preserving expression as the candidate for a new run before querying the model on that set. Keep the earlier failure and both comparisons.

```sh
python -m bench.live --layout expression --n 36 --seed 6041 --out results/confirmation
```

Use 36 new natural-language descriptions in different domains, four for each operator, distinct variable names, 2–4 line functions and varying file IDs, plus nine separate unsupported targets. These have no previous generated answers. This is within the same restricted expression domain. The original integer domain and 129-value interpreter remain unchanged. Each arm receives the line number, unchanged source, request, legal operators and an equivalent format example. The compact reply must repeat the original identifier exactly. The host retains all surrounding source. Run two orders with no cache and compare with terse full patches first, then English and JSON. Apply the same quality and timing gates to supported edits. Report failures to decline out-of-domain tasks separately and never infer a general user-intent classifier from these results.
