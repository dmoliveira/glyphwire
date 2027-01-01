# What the model has to say

Two jobs often get bundled together in an edit request. A model has to decide what should change, then tell the host where to put the change. The second job is measurable. Can we reduce it without making the first job harder?

## An example from the live run

The original pluralizer used the integer floor of a count. Calling it with 1.5 produced a singular noun. The requested behavior was to preserve the count and select the plural.

The line-based reply replaced an entire source line, including indentation. With a local vocabulary of unique strings, the model could instead send the following.

~~~json
[["math.floor(float(count))","float(count)"]]
~~~

The host checks each old string against the exact original function body. It rejects a missing match, two possible matches, a match across hidden lines, or two edits that touch the same characters. It applies replacements from right to left and checks Python syntax, the signature and docstring. It can still accept the wrong algorithm. Only the behavioral checks exercise the repair.

The literal format is a small edit language. It uses the source itself as a temporary dictionary. The model does not have to learn arbitrary abbreviations or reproduce an address table. Copying a long unique anchor can cost more than sending a line number. A repeated constant can make a tempting one-word patch ambiguous. We count rejected proposals and all retry costs.

## What informed this design

- [Aider's edit formats](https://aider.chat/docs/more/edit-formats.html) describe search and replace blocks. Study 21 restricts exact matches to one supplied function and asks for a JSON list of pairs. Aider did not run in this experiment.
- [Cheng et al., To Diff or Not to Diff?](https://arxiv.org/abs/2604.27296) investigate structural edits and adaptive formats. [SWE-Edit](https://arxiv.org/abs/2604.26102) also questions the reliability of fixed edit interfaces. We compare protocols on the same pretrained models without fine-tuning, additional editing agents or tool discovery.
- [CodePromptZip](https://aclanthology.org/2026.findings-acl.1384/) studies code-aware input compression for retrieval-augmented generation. Our source filter is narrower and deterministic. It checks the remaining syntax tree after removing a function docstring. It cannot prove that removed prose was irrelevant to the repair.
- [Xu and Wu, Validation Evidence in LLM Repair Agents](https://arxiv.org/abs/2607.28871) distinguish checks that exercise a defect from checks of prior behavior. Here the parent must fail the public example, and the maintainer version must pass. Another six inputs agree across both revisions. A held-out set grades the patch after inference. We adapt the principle to individual functions.
- [Li et al., Probe to Generate](https://arxiv.org/abs/2604.01518) use altered programs to probe test quality. The [separate selection experiment](SELECTION.md) studies selection among existing checks under a fixed budget. Synthetic transformations have different error distributions from model proposals.
- [Self-Debugging](https://arxiv.org/abs/2304.05128) motivates testing execution feedback. We show the first failure to a fresh thread, with a separate no-feedback comparison. Both the previous edit and the diagnostic are charged.

These papers motivate the questions. No results from them are included in our counts. The [previous trial](../fallback/) used the same two models on different bugs. It changed views after failure without feedback. This time, all three formats have the same full-source retry with feedback, all line replies accept the same canonical decimal conversion, and the tests use extracted functions. Cross-study differences cannot isolate any single change.

## Limits of the evidence

The model receives a localized symptom, a selected example and source. We do not measure private reasoning or assume that shortening a message shortens inference. The tokenizer is reflected in the actual provider counters. Host startup, model load, output length, retries and time spent checking code can dominate the input savings.

The functions were selected for portability and observed defects. Historical source may have appeared in training. We see one completion per model, format and bug, plus triggered retries. Two models on the same bug are correlated. A zero-loss sample would still leave considerable statistical uncertainty. No policy in this study controls real file writes or changes the stable agent defaults.
