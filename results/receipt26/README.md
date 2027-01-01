# Study 26 · Should the agent repeat the patch?

[Download the offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/c9471a44bea1fca1fa6922662c1a429236c3f43f/results/receipt26/glyphwire-26.zip) · [Share card](card.png) · [All 26 studies](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Reproduce](REPRODUCE.md)

**Saying `OK` cut output by 13.2% but increased total tokens by 0.8%.** Moving the test after delivery saved 37.5% of total tokens in a separate live run, with one lost repair. Short was the only workflow to pass all 24 jobs. We kept the defaults unchanged.

![Matched repair costs and outcomes](card.png)

## What changed

Each agent got an issue, one example and the exact stack frame. It had to locate the function and read its full numbered source. Every lookup had one match. We reused 12 historical Python defects from [Study 20](../fallback/) across six projects, with GPT-6 Luna and GPT-6.1 Terra. That makes 24 paired jobs per workflow. This measures bounded repair with a known location. Finding an unknown bug in a repository remains open.

In the [main experiment](PROTOCOL.md), we rotated the order of three workflows. **Standard** tested a patch and returned it again. **Short** shortened the edit instructions and kept the same checks. **Receipt** used Short and let the model say `OK` to select the last locally passing edit in that session. A later [Host follow-up](HOST.md) asked for the edit once. The host tested it and opened a fresh retry only on local failure. All workflows allowed at most two attempts. Reserved cases were never shown to either model.

| Workflow | Passed | Turns | Tool calls | Total tokens | Cache reads | Fresh input + output | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Standard | 23/24 | 97 | 73 | 79,078 | 16,850 | 62,228 | 411.8 |
| Short | 24/24 | 98 | 74 | 76,456 | 17,593 | 58,863 | 422.7 |
| Receipt | 23/24 | 98 | 74 | 77,046 | 19,226 | 57,820 | 402.5 |
| Host follow-up | 23/24 | 83 | 56 | 47,752 | 0 | 47,752 | 186.7 |

Total tokens include cache reads. Fresh input plus output excludes cache reads. Neither is a price. Seconds sum session times including local checks, with parallel work counted separately. They exclude setup and reserved grading. Host ran later under different load and changed instructions, tools and retry context. Its time comparison cannot establish a speedup.

## Why a shorter answer cost more

* Short saved **3.3%** overall against Standard. On the 21 pairs where both used one lookup, read and check, Short saved exactly 38 input tokens on each of the first three turns of every pair. Across all pairs, the middle 95% of 46,656 whole-project bootstrap resamples ranged from 1.7% to 6.1% token savings and from 14.5% slower to 16.2% faster. Six reused projects limit generalization.
* Receipt reduced reported output **13.2%** against Short. The final reply still required another model turn with the preceding conversation. On 21 pairs with the simple tool sequence, Receipt saved 576 total tokens. The other three cost 1,166 extra, leaving **590 more tokens** overall. Grouping by the observed path is descriptive.
* Standard lost Luna’s tab clipping repair because the final echo changed the spelling of a tab. The [diagnostic](diagnostic.json) found the same Python syntax tree and all nine checks passed on retest. The strict text mismatch remains a failure. Receipt lost Luna’s boundary repair on a reserved reverse replacement case after a locally successful retry.
* At equal or better accuracy, Short added turns against Standard on Luna rounding and Terra intersection. Receipt added turns against Standard on Luna rounding and had no extra turns at equal or better accuracy against Short.

## Can the host close the loop?

In a [fixed-history replay](stop.json), dropping only Short’s final input removed 27,158 tokens, including 16,501 cache reads. Keeping all reported output gave **35.5%** estimated savings, or **18.1%** excluding cache reads. This calculation assumes earlier steps remain unchanged. We tested a related workflow live to see how often that assumption fails.

Host used fewer tokens on **22 of 24 jobs**, saving **37.5%** overall and **18.9%** excluding cache reads against Short. Short recorded 17,593 cached tokens and Host recorded zero. Summed local tool time alone dropped from 202.8 to 20.3 seconds. A controlled timing replication is necessary.

| Host vs Short | Host passes | Total saved | Saved excluding cache |
|---|---:|---:|---:|
| GPT-6 Luna | 11/12 | 36.4% | 16.2% |
| GPT-6.1 Terra | 12/12 | 38.7% | 21.6% |

**Three retries mattered.** Luna fixed a name error in intersection and Terra repaired scalar indexing in slice. Both jobs needed extra turns against both baselines at equal or better accuracy. Luna repeated an identical failed edit on rounding even after seeing `ceil(300000, -5)` return nearly 400,000. Against Standard, Host recovered clip and lost rounding. Against Short, it lost rounding with no gains.

**Decision.** Short fell below our 10% savings target. Receipt and Host lost passing cases. The next test should preserve the original tool session on failure, including the source and counterexample, and let the host finish only on a verified pass. Randomize the two workflows together on fresh tasks, count every retry, and keep user approval and required explanations intact.

[Main comparison](summary.json) · [Host comparison](host/summary.json) · [Final reply tokenization](wire.json) · [Run the experiments](../../bench/receipt26/)
