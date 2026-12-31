# Does a shorter test report help autonomous SQL repair?

We will run one paired comparison per issue per model. Eight seeded defects in the same synthetic SQLite project, two formats and two models give 32 ephemeral Codex sessions at low effort. Every pair gets the same instructions, files and tools. Models must reproduce the bug, read the report, write their own SQL and verify it. No proposed fixes or answer choices. Each model gets four pairs in each order, reversed across models. The schedule and all databases are deterministic.

The full arm lists one JSON object per check. The compact arm sends the same complete grid as two axes and a list of exceptions with every failure unchanged. All other combinations passed. Only the test tool varies. Both arms see four fixtures. Twelve disjoint fixtures stay outside the agent workspace and are used only for grading.

Count success only with reproduction before writing, target inspection, edits confined to the target, a green public run after the last write, no hidden failures, and at most 12 tool calls. Keep failures in the primary analysis. Report matched successes separately. Compare total input including cached tokens plus output, tool calls, usage steps, wall time from turn submission through completion, p95 and a paired task bootstrap interval for aggregate time savings. Flag extra model steps at equal or better accuracy. Record transport interruptions separately. Never retry a scored response.

For both models require no lost successes or flagged extra steps, at least 20% token savings on all pairs and shared successes, lower 95% time savings bounds above 10% on both sets, and at most 5% p95 regression. This is an exploratory screen. Eight tasks cannot establish general reliability or a production speed guarantee.
