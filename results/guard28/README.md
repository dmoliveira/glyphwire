# Study 28 · Can a variable replace a line number?

[Download the offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/a37f23c4c6c07d92e36601552aa189a5f55cb184/results/guard28/glyphwire-28.zip) · [Share card](card.png) · [All 28 studies](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Reproduce](REPRODUCE.md)

**Using a variable to identify a unique Python type check reduced total tokens by 15.2% across 24 matched jobs.** Every job used fewer tokens. All 24 edits were correct on both the original source and a deliberately shifted copy. Summed time increased 1.8%.

![Token costs and correct edits after a deliberate source shift](card.png)

## What changed

[Study 27](../recovery27/#one-line-off) found a repair that modified the check for `precision` instead of `item`. A manual one-line relocation passed all 17 checks. Here we asked whether an edit could identify the variable directly.

We ran GPT-6 Luna and GPT-6.1 Terra on 12 synthetic Python functions with 6, 12 or 24 integer checks. Each task named one or three variables whose checks should also accept floats. All variable names were unique within the group. The host compared the entire edited function against an independently specified target list. The resolver never saw that list. There were 72 counterbalanced live jobs and 24 additional jobs with a more restricted interface. [Main protocol](PROTOCOL.md) · [Follow-up](OPERATION.md)

| Format | Input | Output | Total | Original correct | Seconds |
|---|---:|---:|---:|---:|---:|
| Line | 7,208 | 892 | 8,100 | 24/24 | 73.5 |
| Pair | 7,280 | 1,047 | 8,327 | 24/24 | 81.9 |
| Name | 5,928 | 938 | 6,866 | 24/24 | 74.8 |
| Operation | 6,120 | 372 | 6,492 | 24/24 | 91.1 |

Each job used one model step, no tool calls and no cache reads. No extra turns occurred. The follow-up began near the end of the main collection. Machine load varied. These times provide no evidence of a speedup.

### The grammar

For a check on `item`, each format sends the following JSON. These are illustrative examples.

~~~text
Line       [[1468,"        and isinstance(item, (int, float))"]]
Pair       [[1468,"item","        and isinstance(item, (int, float))"]]
Name       [["item","        and isinstance(item, (int, float))"]]
Operation  ["item"]
~~~

Line relies on the numeric address. Pair verifies the original variable as well. Name requires one matching integer guard inside the function. Both Pair and Name require the replacement to preserve the addressed variable. Operation lets a trusted caller preselect the widening operation and the host generates the replacement. The last two formats omit line numbers from the input.

**The input explains the savings.** Name saved 1,280 input tokens while using 46 more output tokens than Line. The comparison includes both the formatting instruction and source numbering. Pair added 2.8% overall. Operation saved 19.9% against Line and 5.4% against Name. The operation and targets are explicit in these templates, so a deterministic parser could handle them. This experiment does not establish that a model can infer a repair from a bug description.

| Checks per function | Line | Name | Saved |
|---|---:|---:|---:|
| 6 | 1,772 | 1,587 | 10.4% |
| 12 | 2,492 | 2,108 | 15.4% |
| 24 | 3,836 | 3,171 | 17.3% |

Each size group has eight jobs. Across sizes, Luna saved 15.0% and Terra saved 15.5%. These related templates are a limited test of format costs.

## Deliberately stale line numbers

We inserted an unrelated parameter and a new guard before the existing checks. We then replayed the recorded replies without another model call. This deliberately invalidates every numeric address. It measures behavior under a specific fault, not its real-world frequency.

| Resolver | Correct | Blocked | Wrong edit accepted |
|---|---:|---:|---:|
| Line | 0 | 0 | 24 |
| Line with automatic subject check | 0 | 24 | 0 |
| Pair | 0 | 24 | 0 |
| Name | 24 | 0 | 0 |
| Operation | 24 | 0 | 0 |

The automatic subject check is a post hoc replay of Line. It compares the old variable with the one in the replacement. It blocked all 24 mismatches and rejected none of the 24 valid originals at zero additional model tokens. It cannot recover the target. Real integrations should verify the source revision and revalidate changed code before applying edits.

### What a name cannot prove

Our [negative controls](controls.json) duplicated, removed or already widened one target. Name refused all 72 altered inputs. When we deliberately substituted another valid variable in both the address and replacement, **24 of 24 wrong requests passed the resolver**. Only the independent task check caught the error. A valid address does not guarantee the right intent.

In the [historical audit](audit.json) a simple single-line subject comparison applied to only **3 of 57** Study 27 attempts, all on rounding. It flagged the known misplaced edit, missed a reserved-test failure and left one passing edit alone. This is too little coverage to estimate reliability on general repairs.

### How often is a name unique in package code?

A separate [static census](coverage.json) covered 142 Python file versions from six pinned projects. Among 659 direct two-argument `isinstance` calls inside functions, 651 used a simple variable. We counted how many sites a hypothetical syntax-aware resolver could identify unambiguously within the function.

| Address | Unique sites | Share of all 659 |
|---|---:|---:|
| Variable alone | 314 | 47.6% |
| Variable and original type expression | 591 | 89.7% |

Including the original type expression distinguished **277 more sites**. For the narrower case of a simple variable checked against `int`, 54 of 72 sites were unique by variable and type. **Zero** matched the synthetic resolver’s exact standalone line pattern and indentation. A real adapter would need to parse the code and preserve its original layout.

These are counts of source locations, not successful repairs. Changed file versions can repeat unchanged functions, and one project contributed 542 of the 659 calls. No model saw these files in Study 28. [Counting rules](REPRODUCE.md#optional-package-census)

**Decision.** Name cleared the predeclared 10% token target without losing a passing job. Keep it experimental. Next, test repeated variables across nested scopes and caller-controlled target lists on unfamiliar source, with independent behavior tests and an explicit fallback for ambiguity.

[Main data](summary.json) · [Restricted follow-up](operation/summary.json) · [Implementation](../../bench/guard28/)
