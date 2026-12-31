# Can the failing path replace a source attachment?

We will compare three test outputs in 36 fresh Codex CLI sessions. Two models each solve six new issues once per format. Each project has three seeded bugs and an unchanged control report. Each workspace starts with only one defect. We preserve the previous tool definitions, instructions, scoring, sandbox and low reasoning effort. Each tool run checks four reports across eight databases, keeping the previous total of 32 checks. The grader checks twelve more databases per project.

1. **Full** lists every check as a JSON record.
2. **Paths** preserves the full matrix using named axes plus all failures verbatim. It appends each failing file path once.
3. **Source** uses the same matrix and includes the current SQL keyed by the same paths.

The runner shuffles tasks and the six permutations with seed 8173. Each model sees each permutation once. The other model receives the reverse order for the same issue. Alternate which model goes first. Run sequentially. Retain scored failures and report any interruptions.

## Decision rules

Primary comparison is paths against full. Also compare source against full and paths against source. Require reproduction before editing, target contents delivered, only the intended file written, passing public verification after the last edit, zero withheld failures and at most 12 calls. Record individual requests, tool calls, invalid paths, repeated reads, input with and without cache reads, output and elapsed time from submitting the turn to completion. Compare paired outcomes using the repository evaluator. Flag additional provider requests at equal or better accuracy.

For each model require no lost successes or extra requests, at least 20% total token savings, no increase in uncached input, a lower 95% bound above 10% time saved and at most 5% p95 regression. Apply the quantitative criteria to all pairs and to joint successes. Use 4,000 paired bootstrap resamples by task. At six issues p95 is the maximum. For paths versus source, inspect differences directly, with no claim of equivalence. These tasks share two synthetic projects. Treat results as descriptive and keep both methods experimental.
