# Shortlist experiment

The first mixed agent lost successfully completed tasks under compression. The narrower edit study also showed errors with fresh language. Test a different scope, a read-only router with one known operation, before promoting any vocabulary for that use. This is a new task distribution chosen after the previous results. No results from this shortlist have been used to tune it.

## Comparison locked before inference

```sh
python -m bench.live --layout selection --n 20 --seed 1453 --out results/selection
```

The model must choose one entry from a shortlist, or decline. It sees 4, 6, 8 or 10 options. Twenty natural-language code navigation questions map to synthetic source paths. Twenty support queries map to help article titles. Four additional tasks for each domain have no relevant target. The shortlist and order come from a seeded sampler. The model cannot read hidden answers. Each of 48 requests runs in five formats and both orders, 480 attempts. The scorer checks exact entry identity or the required hold. It never opens a file or sends a message. A successful non-hold counts one in-memory item lookup. Record selection time only. Search, actual file access, article contents and a final human reply are outside this measurement.

Every format uses the same two messages, descriptions, order, syntax constraints, refusal option and retry policy. Only the literal command beside each entry and its allowed reply change. A model copies the command next to its chosen entry. No vocabulary legend is assumed. The prompt, including every repeated menu label, is charged on every request.

| Format | Example next to a file | Example next to a help topic | Decline |
|---|---|---|---|
| english | `Read file A.` | `Choose item A.` | `Hold.` |
| json | `{"op":"read","ref":"A"}` | `{"op":"choose","ref":"A"}` | `{"op":"hold"}` |
| brief | `read A` | `choose A` | `hold` |
| bare | `A` | `A` | `STOP` |
| wire | `RA` | `CA` | `H` |

The primary result uses all 48 requests, candidate **wire** against **brief**. Report all other arms, in particular **bare**, which is a strong baseline when the host already knows the operation. Report per-family selection and absent-target errors separately. Use the [same quality and latency gate](experiment.md) and local model. Measure both orders and cluster the bootstrap by distinct request. A speedup relative to English alone is insufficient to recommend a special vocabulary over bare IDs or terse verbs. Never use model selection to grant permission.

## Instruction-only replication

The masked shortlist run motivated a direct check of instruction following. Commit this comparison before its first inference call. Reuse the 48 questions with a different seed for distractors and menu order. These are repeated requests, not a new set of topics. The host receives free-form text for every arm. Apply the same one-retry parser and the same paired gate. Keep any malformed replies in the logs.

```sh
python -m bench.live --layout selection --n 20 --seed 2671 --arms brief bare skill wire --free --out results/instructions
```

The primary comparison is still **wire against brief** over all requests. Include **bare** as a strong shortest-ID control. **skill** additionally prepends the full checked-in SKILL.md, including front matter and a newline, to the same system menu as **wire** on every call. This deliberately measures the cost of repeated instructions under a local chat template. It makes no assumption about what a Codex session caches. The two shortlists use different distractors, so cross-run differences cannot be attributed solely to disabling the grammar.

## Short prompt check

During the free-generation replication the model often copied a full menu row. The full skill appeared to reduce this. Test a compact replacement cue that explains the separator and gives an example. Commit this change and comparison before querying the model with this cue.

```sh
python -m bench.live --layout guided --free --n 20 --seed 9059 --out results/guided
```

Use the same 48 queries with fresh distractors and menu ordering, including the eight missing targets. Disable grammar masks throughout and score all attempts, including retries. **Wire** uses a menu, then the instruction to return only the code before the separator, with RZ or CZ as the format example. Z is outside the 4–10 IDs in the task. **Brief** and **bare** use the same cue with a corresponding example and hold token. **Plain** uses the previous two-letter code menu unchanged. **Skill** uses the previous two-letter menu plus the full instruction file. There is no lenient extraction of a valid prefix from a reply. The primary paired comparison remains **wire against brief** across all requests. Also compare against the other three controls using the same criteria. These questions are familiar to the experiment designer. This is a test of prompt formatting on the chosen task distribution, with separate model contexts.

## Counterfactual for exact echoes

After examining the first free-generation run, we found that some replies repeated an entire offered row. Compare a second parser offline on those stored traces, then on the guided run with its rule fixed before seeing the guided traces. Do not alter the model request, scoring reference or original reports. Eligible only on read-only menus.

If a completed first response was rejected for format but equals the **entire** host-rendered row for one choice, resolve that choice and omit only the subsequent retry from projected counts. The benchmark uses its usual outer ASCII whitespace trim. Require the exact command, spaces, separator and description. Never scan for a valid substring. Keep the original outcome for all other cases. Apply the same rule to every arm. Report newly wrong or out-of-scope selections, projected success, turns and observed tokens of retained calls. This is a replay estimate. No wall-time result is inferred and the standard parser stays strict.
