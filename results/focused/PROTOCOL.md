# Study 06 · Exact calls and keyword lists

Repeat the six seeded Python repairs in study 05 on the same code. Run all six permutations of three formats once per model, reversing order across models per task. Use new isolated low-effort sessions and identical instructions and tool definitions across formats. The prefix through the initial tests is shared by design. Do not assume cache reuse. Retain all completed trials and report interruptions.

- Auto uses the previous line-based signature with a separate context read per caller.
- Calls embeds the exact affected call from a supplied edit range when supported.
- Keys also gives the complete keyword-only parameter list once per resolved definition per session. No answer selection.

Every arm can request the wider window and signature. Require reproduction before edits, delivery of each affected call before its edit, exact restoration of all files, a green final check and at most twelve tool calls. Record first saved correctness for the whole task and final success.

Primary comparison is Keys versus Auto across all six tasks per model. Compare Calls against Auto and Keys against Calls to isolate the effect of names. Report the four two-file and two nested tasks separately. Treat the two nested tasks as eligible now. Calculate total tokens, uncached input, cache reads, requests and elapsed time including tools. Flag extra requests at equal or higher success. Require no first-pass or final losses, no flagged requests, at least 20% total token and 10% uncached input savings, a 95% task bootstrap lower time savings bound above 10% and at most 5% p95 regression per model, on all and jointly successful pairs. The baseline was already perfect in study 05, so require preservation rather than additional wins. This small repeat on known tasks cannot justify general deployment.
