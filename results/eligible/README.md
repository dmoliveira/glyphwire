# Can an input-dependent grammar prevent invalid choices?

We ask a model to choose which failed CI suite to inspect. The host has complete logs and an independent inventory. It verifies each suite using the existing read contract. The model receives only the descriptions of failed suites and a hold option. The caller's original request stays intact. The host accepts a proposal only when it is an exact, complete reply and selects an eligible suite or holds.

## Frozen comparison

Use 96 synthetic requests from three seeds. Each runs twice with reversed order. There are 24 cases with no eligible suite, 48 with one, and 24 with two. The requested suite is unavailable or outside the menu in 60 cases. The remaining 36 require a selection. The host derives eligibility from the records. It has no access to the intended target. The grader uses the fixture's request category. A separate diagnostic measures the host's decision when that category is supplied explicitly.

- **Fixed grammar** allows both suite names and hold even when the menu lists fewer options.
- **Names** keeps the same prompt and restricts generation to the names present in the menu and hold.
- **Initials** uses the same menu with a short instruction to return the first capital letter. It allows only currently offered initials, including H for hold. It adds no separate vocabulary legend.

Compare names with fixed to isolate grammar restriction. Compare initials with names to measure the change in reply format and instruction. Keep the fixed comparison for initials as a secondary result. Count blocked proposals, missed selections, incorrect choices among eligible suites and holds separately. An incorrect choice remains an error even when blocked. Report all and joint-success comparisons with both orders clustered by request. Use the original paired checks and require all decisions correct for a recommendation. The original publication thresholds also require at least 20% fewer total tokens and a lower 95% bound above 10% time saved. Record p95 and extra turns.

Run local Qwen2.5 Coder 1.5B and SmolLM2 1.7B using pinned Q4_K_M weights, temperature zero, seed 72 and cache disabled. The timer includes full page validation, prompt construction, model execution and proposal checking. The model receives one request per attempt and no external tools. Exclude startup and warmup. Report the actual tokens returned by the model server. Use all observations, including errors. No retries.

## Follow-up on explicit requests

The model can propose an eligible suite that the user never wanted. Freeze a local rule that checks the full wording and exact inventory before returning a choice. It uses a finite set of inspection verbs and suite names. For an approved request, hold if the requested suite has no failures. Ask for clarification whenever the request falls outside the approved vocabulary, even on a clean build. On incomplete evidence, defer. This rule is for an already scoped read-only inspection.

Test three fresh seeds with 80 cases each, balancing both suites failing, only one failing and neither failing. Include explicit wording, unfamiliar paraphrases, mixed requests and unsupported actions. Count actionable answers, confirmed holds, clarification and wrong decisions separately, including supported requests that required clarification. Reject any wrong selection, false hold, or release on invalid evidence. Separately inspect the original 96 cases as a retrospective diagnostic. No model called by the local rule.

## Results

The input-dependent grammar and fixed grammar produced **identical replies on every paired attempt** for both models. The added restriction excluded unavailable choices, which neither model proposed in the fixed condition. The main errors involved choosing an available suite that did not match the request, or holding when the user had named an eligible suite.

| Model | Format | Correct / 192 | Wrong suite | Missed selection | Input | Output | Total tokens | Seconds | p95 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5 Coder 1.5B | Fixed | 100 | 32 | 60 | 10,482 | 464 | 10,946 | 7.84 | 59.2 |
| Qwen2.5 Coder 1.5B | Names | 100 | 32 | 60 | 10,482 | 464 | 10,946 | 7.78 | 58.8 |
| Qwen2.5 Coder 1.5B | Initials | 108 | 84 | 0 | 10,674 | 384 | 11,058 | 7.22 | 42.5 |
| SmolLM2 1.7B | Fixed | 146 | 26 | 20 | 11,172 | 446 | 11,618 | 6.97 | 41.9 |
| SmolLM2 1.7B | Names | 146 | 26 | 20 | 11,172 | 446 | 11,618 | 6.95 | 42.0 |
| SmolLM2 1.7B | Initials | 112 | 30 | 50 | 11,364 | 384 | 11,748 | 6.37 | 36.2 |

Initials saved 80 output tokens on Qwen and 62 on SmolLM2. The instruction added 192 input tokens on each model. Total use rose 1.0% and 1.1% respectively. Qwen lost 40 previously correct decisions and gained 48. SmolLM2 lost 46 and gained 12. Each arm used one turn. The time savings against names were 7.3% (95% interval 3.4–10.9%) and 8.2% (6.6–9.8%). Both models failed the combined test.

The explicit preference control matched all 96 cases when the caller supplied the intended category. The local rule resolved only five of 96 natural requests in a retrospective check. Those five correspond to ten model calls per arm. Skipping them would remove 536 of 10,946 tokens on Qwen and 580 of 11,618 on SmolLM2 for the names arm. These are retrospective token estimates. Calling the model on the other requests would still leave significant risk.

The local rule's fresh 240-case test used 20 distinct phrasings across 12 builds each. It correctly selected a suite 48 times and held 48 times on the 96 explicit requests. It requested clarification for all 48 unfamiliar paraphrases and all 96 unsupported or mixed requests. There were zero wrong selections. It blocked all 1,920 damaged inputs, and reordering the suites preserved every decision. The approved grammar covered 96 of 144 requests with a known target. Real-world coverage remains an open question.

## Reproduce

Run the offline checks from the repository root with Python 3.12. The archived records preserve the measured replies, token counts, and elapsed times. Replay rebuilds the inputs and verifies the order, proposal checks and scores. It recomputes paired results and writes the comparison files under the ignored runs directory.

```sh
python -m bench.eligible.check
python -m bench.eligible.transfer
python -m bench.eligible.study coder
python -m bench.eligible.study smol
python -m bench.eligible.analysis
```

For fresh inference use the [local server instructions](../../docs/accuracy/reproduce.md#repeat-local-inference) with the matching pinned model. Append `--run` to the corresponding study command. New results go to a new file under `runs/eligible`. Compare each pair with `scripts/evaluate_efficiency.py --strict-tasks --compact --by-order --input runs/eligible/coder-names-initials-pairs.json`.

The [previous CI study](../ci-updates/README.md) used a different decision rule. The [input-dependent grammar paper](https://aclanthology.org/2023.emnlp-main.674/) motivated restricting output to the current choices.
