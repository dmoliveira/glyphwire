# A second question · Which two checks should run?

This is a separate, exploratory analysis specified while early live jobs were running, before grading model replies or running the perturbations. Its output cannot change the model calls or grades. The [main experiment](PROTOCOL.md) always runs every local check.

Suppose a host can afford the reproducer and two other checks. Can the old code help it choose? We use the fact that all six prior-behavior inputs give the same observed result before and after the maintainer repair. That fact is verified retrospectively here. In deployment the six would have to be trusted, existing regression checks.

1. Perturb each conditional in the original function. Invert an if or conditional expression, swap and/or, or invert a comparison. Skip code inside loops to avoid changing termination. Use the six preservation inputs and compare outputs to the original. Each variant yields a set of checks that detect it.
2. Discard empty sets and collapse duplicate detection sets. Try all 15 pairs of checks. Select the pair that detects the most distinct sets, breaking ties by the earliest pair in the original order. If there is no signal, this returns the two ordinary checks. The selection sees no model replies, held-out outputs or fixed-source variants.
3. Separately, perturb the maintainer-fixed version by forcing conditions true or false, shifting small integer literals by one, or substituting one comparison boundary for another. Apply one change at a time to executable statements. Exclude loop contents, signatures and docstrings. Check unmodified variants after source reformatting against the fixture references. Run each synthetic group in WASI. Score only variants that pass the supplied example and fail a held-out case. Collapse variants with identical observed outcomes per issue. Keep the raw measurements.
4. Compare detection using the two ordinary checks, the selected pair, the exact mean across all 15 pairs, and all six checks. Repeat the comparison on recorded first model proposals that passed the example but failed held-out cases, including any rejected by later live checks. These are diagnostics of the same proposals, with no hypothetical retries or cost savings counted.

Reported detection applies to the chosen transformations. Synthetic variants are correlated and some are unrealistic. Test selection incurs extra work. The result is exploratory even if it agrees with model-generated repairs. The comparison with the full six checks is an upper bound for this pool, not a correctness guarantee.

Program variants as a test of benchmark adequacy are motivated by [Li and colleagues](https://arxiv.org/abs/2604.01518). We use two disjoint transformation recipes, one for selecting among existing checks and one for evaluating detection. We independently implement both here.

## Observed synthetic distribution

The 157 original-function variants produce a different selection on eight of 24 issues. Of 316 maintainer-version variants, 139 passed the example but failed an independent test. Collapsing equivalent outcomes on these inputs left 104 distinct failures. All 48 unchanged controls matched after reformatting.

| Choice of checks | Faults detected | Share |
|---|---:|---:|
| Ordinary two | 39/104 | 37.5% |
| Selected two | 47/104 | 45.2% |
| Random two, exact mean | 44.6/104 | 42.9% |
| All six | 73/104 | 70.2% |

After seeing the synthetic result we added a sensitivity check. For each issue we counted how many failures each of its 15 pairs detected and combined those distributions across issues. Independent uniformly random pairs reach at least 47 detections in **33.4%** of all combinations. This is a comparison of possible test choices on this particular set of variants.

The improvement over ordinary checks was concentrated in two issues. The configuration parser added four detections, and the Boolean parser added three. Time parsing and float formatting added one each. macOS tag handling lost one. No other issue changed the count. With cheap checks the full six remain a better choice. Even all six missed 31 of these distinct outcomes.
