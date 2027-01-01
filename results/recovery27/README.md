# Study 27 · Can the host finish a repair after one edit?

[Offline dashboard and evidence](https://github.com/dmoliveira/glyphwire/raw/d36c11cf56045b83bbc64c199ce7a23e306945b3/results/recovery27/glyphwire-27.zip) · [Share card](card.png) · [All 27 studies](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Reproduction](REPRODUCE.md)

**Letting the host test the delivered patch and continuing only on local failure saved 41.3% of total tokens against Short.** Excluding cache reads, the saving was 25.75%. All four policies passed the same 23 of 24 jobs. Keep met the predeclared 30% savings target without a paired loss on this repeat sample. The default stays unchanged pending a test on new tasks.

![Study 27 paired results](card.png)

## Where the savings came from

We repeated [Study 26](../receipt26/) with the same 12 historical Python defects in six projects. Both GPT-6 Luna and GPT-6.1 Terra had a stack frame with one exact match, a lookup tool and the full numbered function. Each repair had to pass both local tests and reserved examples that neither model saw. We alternated workflow order within each model and reversed it across models. This measures bounded repair with a known location.

* **Short** asks the model to call a test tool and then return the same tested patch.
* **Fresh** tests the delivered patch on the host. If a local test fails, a new thread receives the old patch and failure and must locate and read the source again.
* **Keep** starts with the same Host patch. On failure the original thread receives the counterexample and a request for a different edit. It can reuse the source.
* **Rescue** is a [later experiment](RESCUE.md). A local failure triggers a new Short run from scratch, allowing up to three total attempts instead of two.

| Policy | Passed | Steps | Tool calls | Total tokens | Cache reads | Fresh input + output | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Short | 23/24 | 98 | 74 | 77,386 | 17,618 | 59,768 | 226.2 |
| Fresh | 23/24 | 80 | 54 | 47,244 | 0 | 47,244 | 201.2 |
| Keep | 23/24 | 76 | 50 | 45,457 | 1,079 | 44,378 | 191.1 |
| Rescue* | 23/24 | 83 | 57 | 50,966 | 3,451 | 47,515 | 215.9 |

There were **24 paired jobs**. The three Host policies share their first attempt. The rows are alternative workflows, not independent trials. Each pays for its initial attempt and every retry. Token counts are provider input plus output. A model step is one reported inference step, including tool interactions. Summed seconds include local verification and exclude setup and reserved grading.

| Keep compared with Short | Total tokens saved | Saved excluding cache | Steps |
|---|---:|---:|---:|
| Luna | 38.7% | 23.4% | 50 → 40 |
| Terra | 44.0% | 28.2% | 48 → 36 |
| Short ran first | 38.2% | 22.8% | 20.0% fewer |
| Host ran first | 44.5% | 28.9% | 25.0% fewer |

**22 jobs ended after the first Host check.** They accounted for 29,861 of the 31,929 tokens saved against Short. On the other two, Keep saved 24.7% including cache reads but consumed 6.5% more after excluding cache reads. These subsets depend on the observed first result.

## The two retries

Both failures came from Luna. Starting from identical failed edits, continuing cost 2,602 tokens across two model steps. Starting fresh cost 4,389 tokens across six. The retry alone used **40.7% fewer tokens**, but changing the retry policy saved only 3.8% across the whole workload. The prompts also differed. Two retries cannot establish a general advantage.

* **Rounding** — Both retry strategies still returned nearly 400,000 for `ceil(300000, -5)`. The expected result was 300,000. Keep changed the edit and repeated the error.
* **Version ordering** — Both retries corrected a release number that was missing the requested prerelease suffix in the local check.

**The local and reserved results tell different stories.** Short fixed the local rounding example but failed four reserved rounding checks. For example, it returned `99999.99999999999` for `p.round_(100000,-5)`. Keep, Fresh and Rescue failed locally on that same job. Both recovery strategies and Rescue passed the version-ordering job including its reserved checks. Rescue used more tokens than Keep and gained no passes.

Keep used fewer tokens on 23 pairs and finished faster on 16. At equal or better accuracy, Keep took extra steps on Luna intersection, which repeated two lookups. Fresh and Rescue also took extra steps on Luna rounding and version ordering. Keep took no extra steps against Fresh.

## One line off

The most useful clue came from the failed Keep retry. It proposed widening the `item` check to accept integers. Compare the targeted lines in the original function.

~~~python
1468 | and isinstance(item, float)
1469 | and isinstance(precision, int)
~~~

The model placed `and isinstance(item, (int, float))` on **1469**, overwriting the precision guard and leaving the float-only test intact. The failing example used an integer. I moved just that edit to **1468**, keeping the entire replacement text and both other edits unchanged. The resulting patch passed **5 local and 12 reserved checks** in separate guests.

This [manual diagnostic](diagnostic.json) was chosen after seeing the error. It earns no benchmark credit. It suggests a concrete next experiment. For a single-line type check, have the edit include the expected variable name. If the original guard names a different variable, return the nearby numbered guards for clarification. Measure extra tokens, false alarms and recovered repairs on unseen tasks. Never silently move an edit.

## What the timing supports

Summed time fell from 226.2 to 191.1 seconds. Local tools took 32.1 and 32.8 seconds respectively. The observed reduction was 10.3% when Short ran first and 20.9% when Host ran first. Service latency and machine load varied. The middle 95% of 46,656 whole-project bootstrap resamples ranged from **0.3% slower to 30.8% faster**. The corresponding range for total token savings was **38.6% to 47.5%**. With only six reused projects these ranges describe sensitivity to project mix. A speedup remains uncertain.

[Protocol](PROTOCOL.md) · [Matched comparisons](summary.json) · [Source code](../../bench/recovery27/)
