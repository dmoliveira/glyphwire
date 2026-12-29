# Repository navigation experiment

A clean score on the first synthetic shortlist did not transfer to a coupon question with shorter file names in [a separate demo](../results/examples.jsonl). Test the same technique against a different domain. Freeze the source manifest, questions, handle list, code and comparison before querying on these cases.

```sh
python -m bench.live --layout repository --n 24 --seed 3267 --out results/repository
```

The manifest contains 24 actual files in this project, each with one or more symbols verified by a test against Python's parsed syntax tree. No answer text or extra metadata appears in the menu. Each of 24 distinct questions has one designated file. Four more request absent functionality. Present 12, 18 or 23 entries including distractors in a reproducible order. All arms see the same files and symbols in the same order, and may hold.

The primary comparison is **wire against brief**, over all 28 questions and both orders. The [usual gate](experiment.md) also applies to the **fixed** and **bare** controls. Use constrained generation. Each format resolves to a concrete object before grading. The harness performs in-memory lookups only. It measures the navigation decision given an index. It excludes building the index, opening the file and any later work.

| Arm | Example | Assignment |
|---|---|---|
| brief | `read J` | Ordinary alphabet |
| bare | `J` | Ordinary alphabet |
| fixed | `RJ` | Ordinary alphabet |
| wire | `RK` | First 23 compatible IDs from `glyphwire vocab read` |

The vocabulary is computed once at design time from the intersection of the `o200k_base` and `cl100k_base` single-token read commands. The recorded Qwen probe agrees for these 23 IDs. Assignment skips J, Q and Z. The host binds the ID sequence before showing the menu. The object that would have occupied J is assigned K in the new registry. It is never remapped once offered. Host assignment and model token accounting occur inside each timed task. The offline discovery of the set is a one-time cost outside inference, like the fixed dictionary itself.

The fixed comparison isolates the value of tokenizer-aware ID allocation. Even if a substitution reduces tokens, it can change which choice a model makes. A new menu or other tokenizer can change the result. Assess this comparison separately from changes versus natural-language commands.
