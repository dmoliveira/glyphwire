# Study 18 · Who should finish the repair?

Frozen before live inference. The parent revision is 163dee9. Run from this branch using Python 3.12. The scope is a research harness only.

## Question

When a coding task has deterministic acceptance checks, can the host verify a model's last response and finish the task without sending the result back for an acknowledgment? Does grouping repeated diagnostics help independently? Earlier [SQL repairs](../agents/) lost cache reuse and [CI handoffs](../relay/) preserved meaning only for specific questions. Compare complete measured costs with those limitations in view.

## Design

Inject one operator change into each of twelve real functions in this repository, in memory. Four issues touch one file each, four require coordinated edits to two files. No function recurs across issues. These are seeded bugs, with function-level localization supplied by the test harness. The agent reads the current numbered source, identifies the faulty line and token, and proposes one atomic patch. No hidden menu of suggested answers appears in the prompt. A finite set of host-generated operator replacements controls what can run. Public and withheld checks compare the patched code against unmodified functions, including exception types. Exact byte restoration is an additional outcome.

Each issue runs in four fresh conditions on GPT-6 Luna and GPT-6.1 Terra, low effort. Cycle balanced four-order blocks within model. Two complete blocks per model give 64 scheduled runs. The parent harness warms all trusted variants before timing. Count preparation of the public failure report, thread creation, source reads, patch processing, testing, grading, model completion and any retries. Exclude one shared CLI server startup and one-time fixture compilation. No model fallback.

| Condition | Public diagnostics | End of session |
|---|---|---|
| rows | Short tuples | Model calls submit, host tests, model acknowledges |
| groups | One copy of each common failure, all cases in order | Same submit and acknowledgment |
| final | Short tuples | Model returns the patch, host tests and finishes |
| both | Grouped diagnostics | Model returns the patch, host tests and finishes |

Both paths get the same test reproduction upfront. Both allow one replacement per function from the same operators. Neither requires a separate model call to start tests. Both discard a missing, invalid or publicly failing patch and permit exactly one fresh session with feedback from public checks. Count both sessions. No retry after public success even if the hidden tests fail. No model can access the original source, hidden tests or an external shell through these tools.

## Decision rule

The primary comparison is rows to both, paired by task and model. Require lower total tokens and lower uncached input for both models, no lost first or final verified repairs, no loss of exact restorations and no extra requests at equal or better final accuracy. Flag all such extra requests with the matched evaluator. Require lower time on each model and a positive lower bound in a 95% paired bootstrap across eight issues, keeping the two model results together, to claim a timing signal on this sample. Report a second 100,000-draw interval and a two-sided issue-level sign-flip check for sensitivity. Other contrasts are diagnostic. Include the effect of terminal submission relative to grouped diagnostics alone. Check explicit receipt correctness separately.

Run every permitted single-function variant through both test suites offline and report behaviorally equivalent or undetected changes. Treat any inexact public success as a reason to withhold general rollout. Even zero observed losses cannot establish safety or a general speedup. No production changes, arbitrary Python execution, hidden reasoning measurement or claims about unconstrained repository navigation.

## Input provenance, added before the first inference

All nine production files are byte-identical to MIT-licensed [public main](https://github.com/dmoliveira/glyphwire/tree/768c799f7df544ce12cf97eec37ca883cfc58de2). The read tool now serves only a fixed [public fixture](public.json), made by introducing the twelve listed synthetic substitutions into anonymous downloads. Check the published bytes again before each live process. Test cases and failure tuples are synthetic. No working tree file reader, project test log, private issue description, path arguments, additional tool or general-purpose execution environment is exposed to the models. Verification and offline replay need no network.
