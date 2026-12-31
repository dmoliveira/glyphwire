# How much test output does a one-token repair need?

## Protocol before model runs

Seed one operator regression in each of ten repository functions. Number all editable operators in source order. Give each model the same marked source and allowed operator families. Ask for one JSON edit consisting of slot number and replacement. Compile only host-authored substitutions in the fixed source before scoring. Model output is a lookup key and is never run as code. Keep the working files untouched.

Each task has public and withheld test inputs. The unmodified function supplies expected return values or exception classes. Compare the following tool replies on the same public cases.

* **Log** contains a normalized verbose Python unittest transcript with the arguments and expected and observed values in each test description.
* **Rows** contains just those triples in source order.
* **Witnesses** retains a subset of triples that rules out every allowed edit the public suite rules out, plus at least one failing example. Check identical surviving edit sets before delivery. Fall back to rows if the shorter form offers no size benefit. Never use withheld inputs for selection.

Run GPT-6 Luna and GPT-6.1 Terra at low effort in separate ephemeral Codex threads, one tool request and one final answer per task, no retries. Randomize task order and balance relative format order for each model across tasks. Use all 60 trials. Require an authorized edit, one tool call and all visible and withheld tests passing. Report exact recovery separately from behavioral success. Score a deterministic host control that selects a patch only for a unique public fit, holding otherwise. Never select a patch using hidden results.

Count total model input including cache reads plus output. Time model turns with the tool's evidence processing, excluding thread setup, original test collection and grading. Compare paired total time and tokens on all tasks and joint successes, pairing by function. Report lost successes, extra requests, p95 and 4,000 paired bootstrap resamples. For a speed claim require no lost repairs or extra requests, at least 20% total token savings, lower 95% bound above 10% time savings and p95 regression at most 5% on both populations for each model. Treat the row comparison as primary. These are bounded mutations on one project.
