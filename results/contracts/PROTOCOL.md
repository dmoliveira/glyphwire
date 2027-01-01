# Does a verified declaration help beyond SQL?

Run 48 fresh Codex sessions. Each of two models solves six Python and six TypeScript tasks twice. Eight tasks reference an imported helper or interface. Four controls declare it locally. Seed 651 balances format order within each language and dependency group for each model, with opposite orders across models. Run sequentially. Preserve failures and report interruptions.

Both conditions receive the same issue, instructions, tools, public failures and path. The automatic condition appends a declaration only when a direct supported import resolves in the fixture. Use the entire signature or interface without selection by expected answer. Local controls must receive identical tool text for identical actions. Do not attach anything on passing tests.

Models may replace only the return expression. Python accepts one call to the existing helper using parameter names. TypeScript accepts a field or two fields added or subtracted. Check Python by parsing and binding the arguments and invoking the trusted helper only. Interpret the constrained TypeScript projections. Verify accepted TypeScript edits with a separate compiler pass. No arbitrary generated code runs.

Primary measure is correctness of the first saved edit across six public and twenty withheld cases. Missing edits count as failures. Final success also requires reproduction, reading the target, editing it, a green public check after the last edit and at most twelve calls. Count first-edit wins, losses, validation errors, dependency reads, retries, provider requests, total and uncached tokens, and turn wall time including tools. Compare external tasks as the primary population, local controls as a check for variability and all tasks as a deployment mix. Report language-specific outcomes.

For each model apply the prior rollout criteria on external tasks. Require more first-edit wins than losses, no lost final successes, no extra requests at equal or higher accuracy, at least 20% token savings, no uncached input increase, lower 95% time savings bound above 10% and p95 regression at most 5%. Apply quantitative checks to all and jointly successful external pairs. Use 4,000 task bootstrap samples per model. Report additional requests even on controls. No production changes based on this small synthetic sample alone.

## Additional validation, recorded after launch

The pseudorandom fixtures for Delivery and Inventory each repeat the public pair (15, 23) once in their 20 withheld rows. Retain all scheduled sessions, original checks and scores. Separately test every saved first and final edit on the Cartesian product of 0, 1, 2, 31 and 97 for its arguments. Those values do not occur in the original 3–29 input range. Report any disagreement without silently changing the primary score.
