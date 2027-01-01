# Study 20 · Can a live second attempt protect a shorter prompt?

Freeze the cases, policies and decision rules before contacting either model. The [previous study](../upstream/) saw two different failures and combined independently recorded answers in a replay. Here we pay for each additional call at the time of a failed check.

## Design

Twelve historical one-function Python bugs from six projects outside Study 19. The team inspected the fixes when building the cases. The model receives the location, original numbered function, symptom and one failing example. We deliberately include a mix of short and well-documented functions. Neither private inputs nor external services are required by the tasks. Public code could occur in training.

- Each issue runs on GPT-6 Luna and GPT-6.1 Terra under each policy. The second block reverses the entire first schedule, including the order within each pair. These are 96 jobs and 48 matched pairs. The two blocks repeat the same 12 issues.
- Both policies use the same single-response line edit format from Study 19, low effort, isolated fresh Codex threads and zero tools. No automatic provider fallback. No proposed fixes or test files appear in prompts.
- **Full first** shows the complete function, then tries the shorter view on a failed check. **Short first** reverses the order. The shorter view removes only the function docstring, blank lines and standalone comment lines after checking the executable syntax tree. The original file remains intact outside the proposed edits. Keep the two identical-input issues.
- Give the host one reproducer plus prior behavior checks. Retry exactly once on an invalid patch, guest error, unmet reproducer or regression. The second call gets the original issue in the alternate view, without previous answers, feedback or history. It replaces the failed attempt. Stop after a passing host check or two attempts.
- Launch each proposal in a fresh read-only CPython/WASI instance. Score return representations or exception classes. The application compares outcomes outside the guest. Count malformed replies and execution failures as failures. Retain every response, including failed attempts. An infrastructure interruption must be recorded separately and cannot be treated as a success. No replacing a complete response.

## Independent checks

Each task has three disjoint sets of expressions in [cases.py](../../bench/fallback/cases.py). One example is provided to the model. A further 41 controls across the 12 bugs test behavior present on the parent and fixed versions. These include earlier project examples and researcher-written checks. Separately reserve 65 checks adapted from maintainer regression examples. We translate selected cases to Python API calls, including only the simple clipping path and calling the numeric conversion method directly. This is a selected subset using an independent runner. We do not execute entire upstream test files.

Preflight requires the parent to differ from the fix on the public example and at least one held-out case, with no control drift. The [record](preflight.json) shows 12 public and 48 hidden differences. Only check the hidden cases on proposals after inference. Never use them to request a retry or select an answer. A successful job requires all live and hidden checks to pass on the final attempt. Report accepted edits that fail the hidden checks separately.

## Decisions

Count input including cache reads plus output from all attempts. Compare by issue, model and block using the repository efficiency evaluator. Flag extra turns at equal or better accuracy. Report the first attempt separately as a within-run diagnostic. The primary comparison is short-first versus full-first, counting every job. Also price short-first against the first full attempt alone.

For a reliable reduction, require fewer total tokens and less uncached input on each model in both blocks, zero lost passes, no extra turns at equal or better accuracy and no short-first acceptance that fails independent checks. Report departures even if totals tie. No production rollout follows from this small sample.

Time each attempt from prompt construction to the local decision, including fresh thread setup, model, source copy, validation and guest startup. Sum actual attempts, excluding one-time setup, log writes between attempts and hidden grading. Report all pairs and the subset passing both ways. Claim speed only if the reliability rule passes, measured time falls for each model in each block on shared successes and the 95% paired bootstrap lower bound is positive on those successes. Draw 100,000 samples with seed 2020, clustering by bug across models and blocks. Report project exclusions and changes by block to expose sensitivity to system load and task mix.
