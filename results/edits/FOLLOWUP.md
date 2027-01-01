# Exploratory follow-up · Can an actionable diagnostic prevent another bad edit?

We designed these checks after observing jobs 87 and 122, before seeing held-out grades for the main run. The [main protocol](PROTOCOL.md) and all its scores remain unchanged.

## What was missing?

Job 87 returned an invalid row number. The next attempt raised an exception but failed the host's exact exception-class check. Job 122 attempted to edit a docstring alongside two executable lines. The host merely called this an address error. The second answer repeated all three edits.

We will run two additional fresh calls on each failed start in the predeclared no-feedback control set. That set takes the first live failure per issue and model, up to twelve, independently of any hidden outcomes. Keep the original model, numbered function, previous reply, symptom, and basic line-edit instruction. Add the allowed body interval, the fact that the signature and docstring are read-only, and the first failure. For behavioral failures, identify the expected and observed outcomes and require the exact exception class. For invalid addresses, identify any edits outside the allowed interval. Give the same information in either plain English or a short record with named fields. Alternate their order. Use only the original live evidence to construct the messages.

Compare actual input, output and passes on the same checks. Report the already recorded diagnostic and no-feedback controls for context. No time comparison. We chose these new treatments from observed failures. Any result is exploratory even if both variants improve.

## Separate local replay

For each rejected numbered reply in the primary study, separate the docstring edits only if all addresses are unique integers, every out-of-scope edit is wholly on an original docstring line, and a body edit remains. Never accept a proposed signature change or an edit outside the function. Run the body portion through the same structural parser, live checks and held-out checks. Preserve the original reply and the set-aside lines for review. Report any actual follow-up call that could have been avoided separately. This is a preview. A stale docstring may contradict the patched function and requires human review. Do not change the production parser or count counterfactual savings as measured.
