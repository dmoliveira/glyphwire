# Study 24 · Four formats, same score, different bugs

**Each format passed 20 of 24 paired tasks.** With identical instructions, enabling a JSON response schema added exactly 60 reported input tokens per primary job. It increased total usage by 9.6%, gained one passing case and lost another.

[Interactive explorer and evidence](https://github.com/dmoliveira/glyphwire/raw/8f15437f94a04185ff23062e24db00f5a2948120/results/shape24/glyphwire-24.zip) · [Share graphic](card.pdf) · [All 24 studies](glyphwire-studies.pdf) · [LinkedIn draft](linkedin.txt) · [Reproduction guide](REPRODUCE.md)

[![All four formats passed 20 of 24 tasks. Compact saved 12.1% against Schema and 1.4% against Array.](card.png)](card.pdf)

Extract the ZIP and open index.html. Select a batch and model to compare all four answers, source excerpts, response schemas and failed checks.

## What changed?

[Study 23](../routing23/) found two otherwise successful repairs with one stray character after the JSON array. Could a schema prevent that failure cheaply? We ran **128 scored sessions** on GPT-6 Luna and GPT-6.1 Terra, plus two unscored capability probes. In the probes, both models used an ID supplied only in the schema. The CLI exposes a response constraint. This test cannot identify the provider's decoding implementation.

We [fixed the first three formats before inference](https://github.com/dmoliveira/glyphwire/commit/242becce0ce4085693f99c46dbfa5c2e17c4ca5e). Each primary job combined two independent functions from different projects, using [Study 21's 24 historical defects](../edits/NOTICES.md). Both had to pass. This tests new combinations of familiar fixtures. We rotated the six possible orders twice per model. The [Compact extension](COMPACT.md) ran separately in reverse task order after we saw early schema costs. No retries or output cleanup.

| Example for one line | What the model receives |
|---|---|
| Array · <code>[["A",[[12,"    return x"]]]]</code> | Nested edit instructions |
| Object · <code>{"edits":[{"f":"A","n":12,"s":"    return x"}]}</code> | Short named fields |
| Schema · same object | Identical Object instructions plus the native response schema |
| Compact · <code>{"e":["A12&#124;    return x"]}</code> | Shorter instructions and a schema for an array of strings |

## Primary results · 96 sessions

| Format | Luna | Terra | Input | Output | Total | Session time |
|---|---:|---:|---:|---:|---:|---:|
| Array | 9/12 | 11/12 | 13,686 | 2,267 | 15,953 | 102.1 s |
| Object | 9/12 | 11/12 | 13,590 | 2,736 | 16,326 | 115.4 s |
| Schema | 9/12 | 11/12 | 15,030 | 2,859 | 17,889 | 109.8 s |
| Compact | 9/12 | 11/12 | 13,182 | 2,549 | 15,731 | 97.3 s |

The 1,563-token difference between Schema and Object includes 1,440 extra input tokens and 123 extra output tokens. Schema improved Luna's summary and duration batch but lost column and level by referencing a hidden line. Compact used fewer tokens than Array on 21 of 24 jobs. Its input fell by 504 tokens, but its output grew by 282, leaving a net saving of 222. It gained hour and integer and lost entity and grouping. No format met the [promotion criteria](PROTOCOL.md).

### Failure analysis

All 96 primary replies parsed as JSON. The trailing-character failure from Study 23 did not recur, including in unconstrained replies. We therefore cannot measure a preventive effect for that failure.

| Format | Record shape | Edit rejected | Failed behavior | Of those, failed only reserved checks |
|---|---:|---:|---:|---:|
| Array | 0 | 0 | 4 | 4 |
| Object | 0 | 1 | 3 | 2 |
| Schema | 0 | 1 | 3 | 2 |
| Compact | 1 | 1 | 2 | 1 |

One Compact response had line numbers without file IDs. Object and Compact each produced one syntactically invalid Python patch. Schema addressed a hidden line. The host rejected all four. Across the remaining replies, nine batches passed the first seven checks per function but failed reserved cases. That is why the [grader](../../bench/shape24/grade.py) checks both functions against the full reference.

## How much does the vocabulary itself save?

We [re-encoded](wire.json) the same 95 structurally decodable primary replies, including wrong repairs, as minified JSON. Every representation decoded to the same per-file edits with identical strings and line numbers. One malformed Compact response was excluded from this analysis only.

| Tokenizer | Array | Object | Compact | Compact vs Array |
|---|---:|---:|---:|---:|
| o200k_base | 7,100 | 8,798 | 6,634 | −6.6% |
| cl100k_base | 7,161 | 8,656 | 6,494 | −9.3% |

Compact cut the serialized schema from 286 to 125 bytes, or 75 to 30 o200k tokens. These are local tokenizer counts. Provider totals already include reported overhead. The reduction in the text of a fixed edit was larger than the 1.4% improvement on complete live jobs.

## Two files in the same project · 24 sessions

Each job received three excerpts from the same pydash revision and had to fix two together. We required all 29 checks to match, including the unchanged third function. These selected task pairs overlap and provide no independent project replication.

| Format | Passed | Tokens | Session time |
|---|---:|---:|---:|
| Array | 5/6 | 7,969 | 46.6 s |
| Object | 4/6 | 8,267 | 37.2 s |
| Schema | 3/6 | 8,377 | 46.8 s |
| Compact | 3/6 | 8,225 | 38.0 s |

Every response was structurally valid. All ten failures were behavioral. On this sample the nested array led on both tokens and passes.

## One missing rule · 8 additional sessions

Seven of the eight main replies to the Click and tqdm batch missed the same Click case. The eighth omitted file IDs. For an optional, deprecated argument, an already bracketed label should produce `[a]!` while an ordinary label should produce `[x!]`.

We ran [four fresh matched pairs](CUE.md) with the Array format. One 21-token sentence described the already bracketed case. All four controls missed that case. Three of four treatments fixed it, but one moved the marker outside ordinary labels too, producing `[x]!`. Only **two of four** passed the entire batch, up from **zero of four**. Total tokens rose from 2,257 to 2,652 (+17.5%). Each model gained one pass.

This selected diagnostic disclosed a rule learned from a prior failure. It suggests testing both sides of an interaction before accepting a fix. It cannot establish an improvement on unseen tasks. [Diagnostic results](cue/summary.json)

## Decision

Keep the current defaults. Preserve the strict edit validator and independent behavior checks. A useful next experiment is to test short, explicit rules for interacting options on fresh defects, chosen from the specification before seeing model failures. Compare against the same prompt without that rule and charge its tokens.

Every scored session used one turn and no tools. There were no extra turns at equal or better accuracy. Time runs through the reply and excludes startup and grading. Concurrent streams and a busy host make speed comparisons descriptive. No session in the 120 format trials reported cached input. These measurements cover observable messages and usage.

[Matched comparisons](summary.json) · [Study code](../../bench/shape24/) · [Protocol](PROTOCOL.md) · [Source notices](../edits/NOTICES.md) · [pydash license](../fallback/licenses/pydash.txt)
