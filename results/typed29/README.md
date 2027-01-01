# Study 29 · Which check did the agent mean?

[Download the offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/a8f2cb3df9a75100ec45112117a027985bbaf7e3/results/typed29/glyphwire-29.zip) · [Share card](card.png) · [All 29 studies](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Reproduce](REPRODUCE.md)

**Giving each eligible call a local ID saved 15.7% of total tokens against numbering every line.** Numbering just the candidate lines saved 15.6%. Both cost fewer tokens on every matched job and selected all 36 targets without a follow-up.

The primary hypothesis missed its target. Sending the variable and original type saved 15.3% on the initial requests. Six clarifications put the final total **7.5% above** the numbered baseline.

![Study 29 comparison of total tokens and clarification turns](card.png)

## How the study worked

[Study 28](../guard28/) found that a variable could identify a unique check in synthetic functions. This time we selected 18 functions from [six pinned Python projects](SOURCES.md) with multiple type checks. Each task asked GPT-6 Luna and GPT-6.1 Terra to locate one call for instrumentation using a short description. The host wrapped the selected expression in memory and compared the complete resulting source against the intended transformation. The code was never executed. The score measures localization on real code with constructed requests. It does not measure bug repair.

The [primary study](PROTOCOL.md) rotated three formats. **Line** numbered the full source and asked for the line. **Name** requested the tested variable. **Typed** requested both the variable and original type expression. Ambiguous answers triggered one clarification in the original thread, limited to the matching lines. No correct answer was provided.

The [follow-up](LABELS.md) tested two one-step formats. **Sparse** numbered only candidate lines. **ID** labeled individual calls on the displayed copy, such as `isinstance_2(x, int)`, then asked for the integer. The host resolved it against the original syntax tree. Both retained the full function.

| Format | First correct | Clarifications | Final correct | Initial tokens | Retry tokens | Total tokens | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Line | 36/36 | 0 | 36/36 | 17,420 | 0 | 17,420 | 162.7 |
| Name | 12/36 | 24 | 36/36 | 14,467 | 10,836 | 25,303 | 166.8 |
| Typed | 30/36 | 6 | 36/36 | 14,763 | 3,963 | 18,726 | 135.9 |
| Sparse | 36/36 | 0 | 36/36 | 14,711 | 0 | 14,711 | 163.2 |
| ID | 36/36 | 0 | 36/36 | 14,678 | 0 | 14,678 | 169.0 |

Each row represents the same 36 function-model pairs. No cache reads were reported. Seconds sum provider request times, including service and transport. The label runs began during primary collection under varying machine load. Neither label format demonstrated a speedup. [Matched results and extra-step flags](summary.json)

## Why the first answer can be misleading

The six requests that needed Typed clarification came from three functions where both the subject and type repeated. They consumed **3,963 extra tokens**, more than the initial saving of 2,657. Name needed 24 extra steps at equal final accuracy. Typed cut the number of clarifications by 75% and total tokens by 26.0% against Name. All 30 clarifications succeeded.

| How the intended site could be distinguished | Jobs | Line | Name | Typed | Sparse | ID |
|---|---:|---:|---:|---:|---:|---:|
| Variable alone | 12 | 6,088 | 5,190 | 5,276 | 5,281 | 5,289 |
| Original type needed | 18 | 6,913 | 12,577 | 5,878 | 5,821 | 5,801 |
| Both repeat | 6 | 4,419 | 7,536 | 7,572 | 3,609 | 3,588 |

All cost columns are measured total tokens. Group membership uses the intended answer after scoring. A deployed system would need to choose a format before knowing that answer.

## What happens on a shared line?

The original 18 targets each had their own line. We counted every eligible call in those excerpts to check how much that choice mattered. With a perfect first answer, the variable alone uniquely identified 16 of 57 calls, variable plus type identified 51, and either line format identified 52. Local IDs distinguished all 57 by construction. [Address ambiguity counts](controls.json)

In a [separate live comparison](shared/summary.json) we targeted the remaining five calls on two shared lines, including the three RGB channel checks on one line. Typed and ID both selected 10/10 across the two models. Typed used 4,210 tokens and ID used 4,238. These are only two functions.

## Decision

Treat Sparse and ID as close alternatives. ID saved just 33 tokens overall against Sparse and was cheaper on 15 of 36 jobs. Its practical advantage is addressing multiple calls on one line. The host must already be able to enumerate the eligible calls. A wrong but valid ID can still select the wrong expression. Bind each ID map to its exact source revision and task, reject stale maps and verify the resulting change independently.

This remains a research branch. Before changing defaults, test ID selection on unfamiliar repositories with competing edit operations, then measure complete repairs with independent behavioral checks.

[Source and tests](../../bench/typed29/) · [Reproduction instructions](REPRODUCE.md)
