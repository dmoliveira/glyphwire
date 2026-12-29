# When the host can check every option

[Change the available tests](https://dmoliveira.github.io/glyphwire/native/#local) · [Example input](../examples/edit-select.json) · [Recorded checks](../results/verified-edits.json) · [Implementation](../glyphwire/delta.py)

A human or an existing test harness sometimes knows the exact line, a small list of possible corrections and trustworthy examples. For that case, Glyphwire can check each alternative locally. It returns a proposed preview only if the original fails, exactly one listed candidate passes and every fitting rule in its small grammar agrees on every integer input. The command runs no model, evaluates no Python source and writes no file.

## Try it

With an installed CLI, put this input on stdin. The command works without the optional tokenizer.

```sh
glyphwire edit-select <<'JSON'
{
  "ref":"B",
  "line":2,
  "source":"def eligible(age):\n    return age > 18\n",
  "current":"def eligible(age):\n    return age > 18\n",
  "choices":["age>18","age>=18","age<18","age<=18"],
  "checks":[[16,false],[17,false],[18,true],[19,true]]
}
JSON
```

The reply is `{"status":"preview","reply":"age>=18","source":"def eligible(age):\n    return age >= 18\n"}`. Use `EditSlot(source, ref, line).select_preview(current, choices, checks)` inside a Python process to avoid starting one process per edit.

| Status | Meaning | What the host should do |
|---|---|---|
| `held` | All supplied examples already pass. | Preserve the original. If there is a known problem, add a failing test. |
| `ambiguous` | More than one candidate passes. | Add a test that distinguishes the alternatives. |
| `no-match` | No candidate passes. | Check for a missing candidate, inconsistent examples or an unsupported task. |
| `needs-check` | Another rule in the larger grammar also fits and gives a different result at the returned `input`. | Get the expected result for that input from a trusted source, add it to `checks` and try again. |
| `preview` | One listed candidate passes, the original fails and all fitting rules agree. | Review the diff. Check new inputs, permissions and the source again before considering any change. |

All five decisions return exit status 0. Malformed input, an unavailable line or a stale source snapshot returns a nonzero exit status. The original and current text must match exactly, including line endings. Source, examples, bounds, menu and permissions belong to the host. Never let an agent define its own acceptance test or use unchecked tool text as an oracle.

The [edit slot](protocol.md) recognizes a textual `return variable OP N` on an explicitly selected line. The host must know that it is live code with ordinary integer semantics. It cannot infer scope, detect a string containing that line or model an overloaded operator. Valid operands use a nonnegative decimal literal from 0 to 999 with no extra zeros. The nine operators are `> >= < <= == != + - *`. The menu takes 1–26 distinct expressions with the same variable and no whitespace. Supply 1–4,096 pairs of integer inputs and boolean or integer expectations. Integers must be within ±(2⁵³−1). A true result and the integer one are different expectations.

## What happened in the checks?

**The 32 functions from the [CLI repair study](native-results.md).** We parsed each visible test's input and expected result from both the original and the restored log. We supplied the same four comparison choices and the original literal in every case. The selector produced 24 previews and held eight originals. A separate syntax tree interpreter checked the chosen source against the reference rule on every unused integer from −128 to 1,024. All 35,744 withheld checks agreed. These functions share one template. The task definition deliberately includes examples at the boundary.

**A second grid.** For nine operators and ten literals, each menu included all nine choices in a seeded order. With three examples, 52 cases immediately yielded a verified preview. In another 36 cases a rule outside the menu fit those same three examples. A single additional check requested by the selector resolved each of the 36. At zero, `x+0` and `x-0` behave alike. Both cases correctly stayed ambiguous. The 88 previews passed 101,164 unused inputs in total. This checks one grammar. General coding ability remains unmeasured.

**Local cost.** On a busy Apple Silicon Mac with Python 3.12.16 and a 0.3.0 wheel, we timed one new process for each original task. We also measured a batch of 100 in-process calls per task. The batch includes checking the menu and generating previews. It excludes starting Python, reading a log and parsing input JSON.

| Time per measurement | p50 | p95 | p99 |
|---|---:|---:|---:|
| One fresh CLI | 1,024 ms | 2,705 ms | 2,770 ms |
| 100 calls in an existing Python process | 14.11 ms | 368.04 ms | 848.80 ms |

Contention made the timings variable. For 32 measurements p99 is the maximum. The two paths use different inputs and timing boundaries. No speedup over the model workflow can be inferred from this table. Preparing the menu and obtaining tests can cost more than selection.

## One passing candidate can still be wrong

Suppose the intended rule is `age >= 18`. Give the host only the example `18 → true` and the choices `age>18` and `age<=18`. Our [first menu-only prototype](../results/menu-only-edits.json) previewed `age<=18`. That answer passes the only example and fails all 1,152 remaining integers in the evaluation range. The released check instead returns `{"status":"needs-check","input":19}`. Adding `19 → true` exposes a missing solution and the host returns `no-match`. Restoring the full menu with only the original example returns `ambiguous`. Weak tests can also cause a mistaken hold.

**Why check outside the menu?** Even `17 → false`, `18 → true` and `19 → true` leave `age != 17` as a possible rule. Adding `16 → false` rules it out. A matching expression outside the menu can block a preview but can never be proposed.

The check considers all 9 operators and 1,000 literals. For comparisons, bounds follow from the smallest and largest inputs with each label. Equality and inequality use the sets of matching values. Arithmetic candidates follow from any nonzero input, with a separate all-zero case. Two comparison rules are constant between their cut points. Checking each literal, the integers just below and above it and the end intervals distinguishes any disagreement. Two distinct inputs determine an affine function. Equivalent expressions such as `x>=18` and `x>17` agree for every integer. If both are listed, the menu still has two choices and the selector abstains. [Differential tests](../tests/test_distinguish.py) compare the candidate sets against exhaustive enumeration on 225 evidence sets.

**An exception outside the grammar still defeats the check.** Assume the true rule is `age >= 18 and age != 65`. With examples for 16–19 the preview is `age>=18`. It gets 65 wrong. Host review and independent tests remain necessary, and the selector cannot know user intent.

These are deliberately simple examples of [syntax-guided synthesis](https://www.cis.upenn.edu/~alur/SyGuS13.pdf) and the [overfitting problem in program repair](https://www.cs.cmu.edu/~clegoues/docs/smith15fse.pdf). The [distinguishing input](https://people.eecs.berkeley.edu/~sseshia/pubs/b2hd-jha-icse10.html) follows the oracle-guided synthesis idea. We enumerate the host menu and use integer bounds for the larger grammar. See [prior work](prior-art.md).

## Verify or measure again

```sh
make setup
.venv/bin/python -m bench.verified_edits --check
mkdir -p runs
.venv/bin/python -m bench.verified_edits --cli "$PWD/.venv/bin/glyphwire" --out runs/my-edit-selection.json
```

Verification recomputes decisions, preview digests, withheld tests and the summary of the recorded times. Local measurements require a new output path. The executable version is checked before it is timed.
