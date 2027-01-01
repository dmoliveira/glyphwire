# Study 25 · What must a short prompt keep?

**Shortening the patch instructions saved 15.5% of all model tokens and retained all 24 passes** on a controlled option benchmark. Condensing only the option rule saved 2.6%. Omitting the rule left the model guessing in 16 jobs. The [historical transfer check](#historical-transfer) tests the shorter instructions on previously studied bugs.

[Offline explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/973a69b0c9e60243d0b1690c7e6d7488281a3516/results/options25/glyphwire-25.zip) · [Graphic](card.pdf) · [All 25 studies](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Reproduce](REPRODUCE.md)

[![Option study on 12 synthetic functions with GPT-6 Luna and GPT-6.1 Terra](card.png)](card.pdf)

Extract the ZIP and open index.html. Choose a model, task family and metric. Each dot shows a single test result. Inspect the submitted edits, failed inputs and alternative rules consistent with the observations.

## One flag, three possible meanings

In [Study 24](../shape24/), a patch fixed the example while breaking another option combination. For this study we wrote 12 new functions with three flags. Each function already handled two. We asked GPT-6 Luna and GPT-6.1 Terra to add the third. Six functions select one label and six transform text in order. Each model saw every prompt in a fresh tool-free session.

For example, the review function already preferred approved over pending. The request added draft, with one example showing draft alone. With several flags on, should draft override both, only pending, or neither? The example cannot tell us. We tested three levels of detail.

| Request | Additional rule |
|---|---|
| Brief | None |
| Prose | If several flags are true, approved overrides both pending and draft, and pending overrides draft. |
| Compact | First true wins: approved>pending>draft |

The last two encode the same policy. We generated both from a trusted order. In the transformation tasks, the compact legend instead says “Apply enabled left to right”. Neither model had to learn a symbol dictionary.

## Results on the synthetic tasks

The [primary protocol](https://github.com/dmoliveira/glyphwire/commit/cc1e01e09e4a07254517f3bbe5cdac450f7ceeaf) rotated the three requests in every possible order within each family for each model. A [separate follow-up](SHORT.md) held the user prompt fixed and shortened only the developer instruction. The short version asked for the same JSON array of numbered replacement lines.

| Prompt | Luna | Terra | Input | Output | Total tokens | Time |
|---|---:|---:|---:|---:|---:|---:|
| Brief | 4/12 | 4/12 | 4,796 | 614 | 5,410 | 137.8 s |
| Prose | 12/12 | 12/12 | 5,228 | 689 | 5,917 | 152.4 s |
| Compact | 12/12 | 12/12 | 5,064 | 700 | 5,764 | 132.3 s |
| Short instructions + Prose | 12/12 | 12/12 | 4,316 | 681 | 4,997 | 167.8 s |
| Short instructions + Compact | 11/12 | 12/12 | 4,152 | 724 | 4,876 | 153.9 s |

Each job had to pass all 32 checks in a CPython WASI guest. We exercised all eight flag combinations on four strings. The 16 probes where the new flag was off tested existing behavior. Four tested the new flag alone and 12 tested interactions. The 32 observations share the same patch and count as one verdict.

- **Brief** passed every control and every single-flag case. All 16 failed jobs matched a different ordering on all 32 inputs. The [permutation check](ambiguity.json) found two to four distinct behaviors per task compatible with every control and single-flag example. The intended rule was genuinely underspecified.
- **Compact vs Prose** saved 153 tokens across 24 jobs. Both passed all cases. Including the compact rule cost 354 tokens more than Brief and recovered 16 passes.
- **Short instructions + Prose** saved 38 input tokens per request and reduced total tokens on every pair. It used 413 fewer tokens overall than Brief while keeping the complete policy. It took longer in this run.
- **Short instructions + Compact** saved 17.6% against Prose but lost Luna's review repair. The edit let draft override pending when approved was off. All four strings exposed the error. One observation cannot establish why the model changed its choice.

The short instruction was

~~~text
Only JSON [[original line number,"exact replacement"],...]. Keep indentation. \n adds lines, "" deletes. Body only.
~~~

This comparison includes the full reported prompt and completion, including failed replies. The detailed [matched analysis](summary.json) reports gains, losses, extra turns and per-family outcomes.

## Historical transfer

After the option trial, we [specified a separate test](https://github.com/dmoliveira/glyphwire/commit/bdf245c539f9b99bb30d52d0e1c426ffd214c07f) using the first historical defect per repository in Study 21. We ran 56 fresh sessions on 14 Python bugs with identical trimmed source and issue descriptions. Only the edit instruction changed. We reversed order between models and alternated it across tasks. These are extracted functions with adapters and targeted checks, not full repository test suites.

| Edit instructions | Luna | Terra | Input | Output | Total tokens | Session time |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 11/14 | 13/14 | 9,946 | 1,609 | 11,555 | 171.4 s |
| Short | 12/14 | 13/14 | 8,882 | 1,570 | 10,452 | 172.2 s |

**The shorter instruction saved 9.5% overall and used fewer tokens in 27 of 28 pairs.** It preserved all 24 passes and gained Luna's packaging tag repair. Both models still missed the Click option interaction from Study 24 and Luna missed a date parsing case. All seven unsuccessful replies across the two arms passed the seven local checks and failed only on reserved inputs. [Inspect matched outcomes](transfer/summary.json).

The 38-token input reduction was constant across all 28 pairs. That accounts for 1,064 of 1,103 saved tokens. Larger prompts dilute this fixed benefit. Each job took one turn, with no tool calls, extra turns or reported cache reads. The aggregate time rose by 0.4%. We cannot attribute the single gained pass to a general improvement in accuracy.

**Decision.** Keep this as a research option. The historical savings fell just below our 10% replication criterion. Preserve all requirements and test option interactions independently. The next useful trial would measure how often the host actually resends the edit instruction in long, cached agent sessions.

## Try the policy renderer

The [read-only research helper](../../bench/options25/__main__.py) takes an explicit order of three distinct Boolean flag names. It rejects duplicate or malformed names. It does not infer business rules from code.

~~~sh
python3 -B -S -m bench.options25 pick approved pending draft
python3 -B -S -m bench.options25 chain reverse brackets tag
python3 -B -S -m bench.options25 pick approved pending draft --prose
~~~

## Limits

The option study deliberately used small synthetic functions, known policy metadata and regular tasks. There were just 12 unique functions shared across models. Historical repairs were selected separately. The two sets should not be pooled. Elapsed time runs through the model reply, excluding setup and grading. The host was heavily loaded and sessions overlapped. We make no general speed claim. These results describe observable messages and outcomes. They do not identify how a model represents its internal work.

[Study design](PROTOCOL.md) · [Follow-up design](SHORT.md) · [Historical selection](TRANSFER.md) · [Implementation](../../bench/options25/) · [Source notices](../edits/NOTICES.md)
