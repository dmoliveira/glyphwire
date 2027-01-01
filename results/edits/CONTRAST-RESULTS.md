# Does a second example help?

Of 10 main-study patches that passed local checks but failed reserved tests, 10 disagreed only where behavior had changed between revisions. We chose all three affected bugs and three controls, wrote new requirements after seeing the misses, then [froze the follow-up](CONTRAST.md).

Both models saw three treatments in fresh threads. All 36 calls used the same trimmed numbered format with no retries. The baseline was rerun. The main comparison uses 96 additional cases withheld from the prompts, 16 per function. A single wrong outcome fails that function. The last two columns include tests that informed the treatment.

| Prompt | Input | Output | Total | New cases | Affected | Controls | Old cases | Both sets |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 4,438 | 877 | 5,315 | 8/12 | 2/6 | 6/6 | 9/12 | 8/12 |
| Example | 4,654 | 963 | 5,617 | 10/12 | 4/6 | 6/6 | 11/12 | 10/12 |
| Rule | 4,580 | 706 | 5,286 | 9/12 | 3/6 | 6/6 | 10/12 | 9/12 |

## Paired outcomes on new cases

The entries show passes and total tokens. Each cell covers one fresh call to Luna and one to Terra. Each treatment shares the same source. The example adds one formerly reserved input and its expected output. The rule adds a short requirement instead.

| Function | Original | Example | Rule | Extra requirement in the rule arm |
|---|---:|---:|---:|---|
| tag | 2/2 · 1,111 | 2/2 · 1,169 | 2/2 · 1,137 | Use fat3 in every architecture that previously emitted fat32. |
| plural | 2/2 · 510 | 2/2 · 551 | 2/2 · 533 | Apply the same rule to numeric strings with an explicit plural. |
| hour | 0/2 · 1,670 | 1/2 · 1,568 | 0/2 · 1,455 | Reject a trailing colon with no seconds, too. |
| boolean | 2/2 · 755 | 2/2 · 740 | 2/2 · 727 | Disabling errors must still map NONE to False by default. |
| argument | 0/2 · 691 | 1/2 · 985 | 1/2 · 816 | The deprecation suffix ! belongs outside any existing brackets. |
| integer | 2/2 · 578 | 2/2 · 604 | 2/2 · 618 | Negative infinity strings also return the caller's default. |

| Comparison | Passes gained | Passes lost |
|---|---|---|
| original → example | hour/gpt-6-luna, argument/gpt-6-luna | — |
| original → rule | argument/gpt-6.1-terra | — |
| example → rule | argument/gpt-6.1-terra | hour/gpt-6-luna, argument/gpt-6-luna |

Every job took one turn. We exclude the effort to write the rule or find the second example. These six functions were selected with knowledge of earlier outcomes. Nearby cases share failure modes, so 96 inputs are not 96 independent repairs. Additional requirements need a trusted source. The author already knew the reference change here.

[Design](CONTRAST.md) · [Generation and checks](../../bench/checked_edits/contrast.py) · [Calls](contrast.jsonl) · [New references](contrast-reference.jsonl) · [Grades](contrast-grades.jsonl) · [Full comparison](contrast-summary.json)
