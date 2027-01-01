# Study 21 · Which parts of a patch should an agent write?

We fix this protocol before making any scored calls. [Study 20](../fallback/) suggested that hiding prose reduces input tokens, that one silent retry often fails and that a checked correction of quoted line numbers can prevent a retry. This experiment changes the format of the edit, the validation and the retry. Comparisons between studies are descriptive only.

## Sample and task

We selected 24 historical Python fixes from 14 projects outside Studies 19 and 20. We saw the maintainer changes while selecting cases. Code is public and may be in training. We supply the affected function, one symptom and one example through a test adapter. Scoring uses the extracted function with small standard-library fixtures. The full package, localization, tool discovery and file search are outside the trial. Some issue descriptions suggest a specific edit.

An isolated WASI guest runs the original and maintainer version on 480 inputs. Each original fails its public example, agrees with the fix on six preservation checks, and differs on at least one additional held-out input. The reference file is fixed before inference. We compare return representations and exception classes. We run seven checks live and reserve 312 cases for a separate grading process after all calls. The two ordinary and four boundary checks per task test prior behavior. Some held-out inputs are close variants of the examples.

## Matched runs

Each bug runs once per format per model in a fresh, tool-free Codex CLI thread on GPT-6 Luna and GPT-6.1 Terra at low effort. We balance all six format orders within each model and alternate the leading model. This gives 144 jobs in 48 matched triples. The two models share the same bugs.

- **Full** uses every numbered line and a JSON list of line number and replacement pairs.
- **Trim** uses the same instruction and line numbers but omits the function docstring, standalone comments and blank lines. We verify the syntax tree of the executable portion. Four source views remain byte-identical.
- **Literal** uses the trimmed source without line numbers and requests JSON pairs of exact old and new strings. Each old string must occur exactly once in the original executable body, on visible lines. The host rejects overlaps and applies changes together, preserving the rest of the source. This comparison includes both removal of numbering and change of edit language.

Both numbered modes allow exactly one limited address conversion from a quoted positive ASCII decimal with no leading zero, at most seven digits, to the same integer. Validate scope, syntax, permitted addresses and duplicates after conversion. Charge all model output, including invalid edits. All three modes must preserve the original signature and docstring.

On any format failure or failed live check, ask once more in a fresh thread using the full numbered source, the previous answer as data (first 2,048 characters) and a plain-English diagnostic for the first failed check. This second response replaces the failed edit. Stop after at most two requests. A job passes only if its last attempt passes both live and held-out checks. A patch accepted live that fails held-out checks is a false acceptance. Record service interruptions separately and resume only a matching prefix. No resampling completed replies.

## Separate diagnostics

After the main schedule, select the first initial failure per issue and model in schedule order, up to twelve. Ask the same model in a new thread for a full numbered patch with no previous answer or feedback. Compare the new control to the recorded diagnostic retry for the same failed job. This small follow-up has a time-order confound. Exclude these calls from primary totals. Grade all attempts and controls independently after these calls. Report any edits that pass the first three checks but fail a boundary check. This examines detection only, since an alternative retry would require new inference.

## Analysis rules

Pair by issue and model. Compare trim and literal against full and literal against trim. Include each actual retry, cache reads, input, output, check and generation times. Time prompt construction through host decision, excluding initial guest compilation, log writes between calls, setup and independent grading. Show initial requests separately. Use the repository efficiency evaluator. Flag extra calls for equal or better accuracy. Preserve both losses and gains even if totals tie.

Use 100,000 paired bootstrap draws over 24 whole issues (seed 2100), retaining both models. Report 95% percentile intervals for total token and measured time savings, with timing also on shared successes. Check project sensitivity and raw model totals. These intervals describe this selected sample and the comparisons are exploratory.

A candidate clears the reliability screen only with fewer tokens and uncached inputs on both models, zero lost passes, no extra turns at equal or better accuracy and zero false acceptances. Claim speed only if this also holds, both models finish faster on common successes, and time savings have a positive lower bound on all pairs and on common successes. A small positive trial cannot establish universal reliability. No change to production settings.
