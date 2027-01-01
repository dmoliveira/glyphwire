# Exploratory follow-up · What should the host say after a failed patch?

We designed this after observing early live outcomes through job 28, before opening any candidate’s hidden grades. It cannot alter the primary trial.

## A small format test

The main trial switches source views on failure without showing the previous answer. That can recreate the same mistake. After both blocks finish, take the first failed initial call per issue and model, in recorded order, capped at eight. Do not choose based on the success of the second call. On each selected failure, issue two additional fresh calls on the same model, using the same alternate view as the original retry. Alternate which message goes first.

Both variants include the same verbatim previous answer encoded as data, the failed public example or broken prior-behavior cases with expected and observed values, or the same invalid-edit diagnostic. One uses direct English. The other uses a short row format with its field names supplied in the prompt. Charge every input and output token, including those field names. Score both with the identical host and hidden checks. Compare the two formats on the matched calls. The original live retries on the same subset provide context. These extra calls run later and the subset is deliberately small. Make no speed or generalization claim.

## Two local checks, after measurement

Two format errors occurred early. Try converting quoted line numbers only if they are canonical positive ASCII decimal strings and the resulting edit passes all existing structural checks. Separately try removing exactly one surplus closing bracket after an otherwise complete JSON array, with no other trailing content. Do not combine transformations or alter replacement text. Re-run the live and hidden test sets for every eligible edit. Report whether either correction actually repairs the bug, and which subsequent calls could have been skipped. This is a replay of a proposed parser change. Keep the original failures and costs. Do not relax the production parser.
