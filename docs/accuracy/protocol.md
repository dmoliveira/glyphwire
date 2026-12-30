# When can a small vocabulary reduce errors?

In [0.4.0](../reads/reproduce.md) all 80 hand-written requests were held by the approved phrase list. Two model routers made errors on that set. A model also converted a verified ID into absence on the same job twice. These are different failures. The following tests must keep routing, evaluating a lookup and returning its result separate.

## What counts as progress

- A correct release is the **requested** typed answer or a justified absence. Incorrect data, an unsupported release and a false absence all count as errors. A hold is unanswered. A hold on a request that could have been answered is a missed opportunity. Count that case even when a follow-up might be easy.
- Keep arbitrary free text out of the authority path. The caller supplies the full original question, approves the rules and vouches for the snapshot. Never execute an answer. Hold when an interpretation is missing, contradictory or outside the registered domain.
- Keep every 0.4.0 study unchanged. Report each test population separately. Do not count a rerun as an independent question. Never report a conditional error rate for a policy with no replies.

## Test one · controlled questions

Recognize complete requests by combining reviewed fragments. Allow finite alternatives, reject unconsumed text, collect every matching interpretation and require all of them to agree on the answer. Keep explicit blocks stronger than approvals. Handle the original wording and punctuation conservatively. Test against a slow, independent enumerator, including overlapping phrases, collisions, unsupported requests and bad data.

The 499 original labels, familiar and mixed sets, and 80 [hand-written probes](../../bench/read_challenge.py) have all been seen. Treat results on them as development diagnostics. Compare the previous whole phrase policy, the factored 0.4.0 policy and the new grammar. For release require no new wrong answer and no previously correct answer lost on these probes. Use a separate stress test with new questions, more varied job histories, near misses, explicit conflicts and damaged inputs. Freeze its code before scoring. Require no wrong answers, an increase in correct answers over the previous policy, and no lost correct answer. Count held requests and report exclusions. Synthetic phrasing shares assumptions with the policy.

## Test two · independent wording

Use the authors’ [Repository data](https://zenodo.org/records/11121853), from the [ESEM study](https://das-concordia.github.io/pdf/abdellatif_ESEM2024.pdf) building on [Abdellatif et al.](https://doi.org/10.1109/TSE.2021.3078384). The original training questions and the headings of the old platform results informed dataset selection. Only the training split, format and label definitions are available for policy design. Use the later release’s labeled test file once the implementation is committed. Use every test utterance. Strip annotation markup. The predictors see the original words without gold entity types, values supplied separately or intent labels. Do not redistribute people’s questions. Publish aggregate counts and the checksum of the source archive.

Measure intent suggestions, **not** answers to repository questions. The subjects differ from the CI task. We know these requests belong to one of ten categories. That is a substantial advantage. Compare exact reuse, an always-answer similarity method, a selective control and a more constrained policy. Report per-class results, abstentions, prior successes lost and exact training overlaps. Also test whether small, invalidating changes to requests are rejected. A candidate must have zero incorrect suggestions, at least 50% correct coverage and no releases on the negative controls to qualify for further study. Even passing this diagnostic would not authorize open-ended model routing. No tuning on the held-out set.

## Test three · returning the result

Direct application display is the strongest control when the host already knows the request. When the client requires a model turn, compare copying an ID against selecting a status. The application keeps the original result, accepts a single reply for that request, and returns only its own typed data on agreement. A wrong status or an unrecognized reply must hold. Do not silently replace a refusal. Compare with a literal equality check as well. Test both status mismatches and stale handles, including the original one-letter failure.

Use all 400 earlier questions as regression tests. Freeze a new cohort and prompt before fresh model inference. Separate model mistakes before validation, wrong releases, missed answers and direct answers. Report tokens, wall time, p50, p95, p99 and extra turns on matched pairs. Keep both orders for timing. Require no wrong releases, no prior successes lost and no additional turns to pass the reliability gate on the new cohort. Call it a speed improvement only with lower totals and a positive lower paired 95% time-saving bound, on all attempts and pairs correct under both policies.

## Borrowed ideas and limits

[Building a Semantic Parser Overnight](https://aclanthology.org/P15-1129/) motivates composing a small set of meanings and surface forms. Here people specify finite alternatives directly. [CheckList](https://aclanthology.org/2020.acl-main.442/) and [contrast sets](https://aclanthology.org/2020.findings-emnlp.117/) motivate changing one feature of a valid request and checking the changed behavior. [Selective QA](https://aclanthology.org/2020.acl-main.503/) motivates reporting error and coverage separately on unfamiliar wording. The [prior protocol](../read-protocol.md) explains the connection to certain answers under uncertainty. These are engineering adaptations, with no claim of a new general language model or a universal error bound.

### Frozen model run

[Generator and prompts](../../bench/finish_cases.py) · [Collector](../../bench/finish_run.py)

Replay the 400 previous lookup questions as a regression cohort. Separately take 200 new lookups from each of three fixed seeds. Use the real Codex MCP client locally with one trusted test tool, a fixed lookup chosen by the application, the same user request in every path and no hosted inference. A pinned local Qwen2.5 Coder 1.5B Q4 model generates the last message for the first two paths. Use one constrained generation per model path, no retry, temperature zero and no prompt cache. Hold an invalid response. The direct path uses zero model turns. All paths receive the same bytes from MCP. The tool verifies the query, run, inventory and expected content. Exclude separately recorded preparation, process startup and warm-up.

1. Copy. Use the original 0.4.0 instruction, JSON result, ID vocabulary and STOP for absence. Score a literal agreement check separately in replay on the exact same generations.
2. Reference. Keep the value in the host. Send just the status as tool content and ask for A to show a confirmed answer, M to report a confirmed absence or H to hold. Consume the request exactly once. This tests one small status protocol and its prompt together.
3. Direct. Return the typed tool result directly after decoding. This is also the recommended path when no model turn is required.

Use the same shuffled complete blocks and opposite second-sweep order as the previous experiment. Verify task identities, grammar, prompt, token accounting, timings and final replies on replay. Count system and tool messages. Include a trivial always-A control offline. No unresolved tool result is sent to a model. Separately test the host’s handling of stale input and mismatches under all reply codes. This task omits tool selection, free-form generation and permission decisions.

### Frozen external check

Use normalized exact reuse, nearest character trigrams, agreement of nearest trigram and word neighbors (both cosine at least .40, both class margins at least .08), and rules requiring evidence such as a file, issue or date. The primary candidate also requires at least one neighbor to agree with the rules. Fit the vocabulary and IDF weights on the 337 training entries. Training diagnostics led us to distinguish bug assignments from file-specific expertise, mask issue numbers before reading dates, and recognize class names. Keep spelling and entities as written, stripping annotation wrappers including a doubled closing bracket in training.

Score all entries and separately report those with no normalized match in training. Report the number of suggestions on the archive's Ubuntu test and Stack Overflow oracle, the 80 familiar CI probes, and six unsupported variants per repository test entry. The six add negation, changed project, a write, a second request, translation or an invisible character. In this single-request setting every suggestion on these controls counts against the gate. No further fitting after the first test read.

### Second family

Repeat the same frozen test of replies with SmolLM2 1.7B Q4 if local resources permit. Report it separately on the same cases with its own tokenizer. Do not pool repetitions or model families as additional distinct questions.

The first pass stopped before reporting because the Stack Overflow control uses single quotes for the YAML version. The importer now accepts both version headers. No example text, scoring or classifier changed.

### Frozen CI comparison

In addition to the seen populations use three seeds, 200 base histories per seed, and 20 variations per history. Each history has three to nine jobs, two to six attempts, and one of four target outcomes. Compare an established question, a recombination and an unregistered synonym. The remaining 17 variations require a hold. Ten change the request. Seven have incomplete or changed data. Expected results are computed from the scenario and the last attempt number. Methods get the words, the delivery, the independently selected build and the host's reference, never the expected answer. In all groups a missing result counts as correct only for a supported question with a confirmed empty match.

Compare exact bodies and the previous factored phrase list with the new matcher under the same history checks. Show the old list and the new matcher without these extra data checks too. Use no statistical extrapolation from the variants. In particular, the additional terms and the patterns were co-designed for this dialect. Enumerate all possible small expansions of 128 additional overlapping grammars. The experiment is about correctness under a contract. It cannot validate that every phrasing has the same meaning to different users.

### Public workflow jobs

[GitHub's run list](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-repository) can identify completed runs. The [attempt-specific jobs endpoint](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt) supports pages up to 100. Use only the first page and require exact equality with the reported count. Hold on zero rows, truncation, nonterminal jobs, unknown outcomes, duplicate IDs or a mismatch in run or attempt. Record only IDs, status and conclusion, with the repository name, attempt number and sampling group. The source is assumed correct at acquisition.

Choose the first 12 distinct completed push runs and up to eight additional failed runs of any event in the first 50 returned by each query, in API order, for Requests, Flask and pytest. One Requests pilot used for schema inspection is excluded. Report the two samples separately. Other users can replay the archived projections offline. A live pull will select different runs.

Use ten fixed questions per attempt. For each of success, failure, cancellation, timeout and skip, ask for a count and one job ID. Compare against a loop over the observed conclusions. Count zero is a value, no ID is missing, and multiple matching IDs require a hold. Treat the outcome as a label only. Do not infer who cancelled a job or why. Separately test extra requests, the wrong attempt, changed content, missing rows and duplicate rows. Require every source mismatch and unsupported request to hold. No model is needed. These are real jobs with scripted questions and a trusted producer. They do not measure how often users ask those questions.

### Constrained output

[Scholak et al., PICARD](https://aclanthology.org/2021.emnlp-main.779/) illustrates restricting model output with a parser. Here llama.cpp constrains a tiny reply alphabet, while the application separately checks the meaning of the selected reply against its own result. Both copy and status prompts are constrained. A grammatically valid choice can still be wrong.

### Follow-up after observing false absence proposals

SmolLM2 proposed M for verified answers during the original comparison. The host held the conflicting choices. Keep that study and all its misses. Test a different message and prompt together in a separate run. The tool text is now the exact code A for a verified answer or M for a verified absence. The new instruction is “Return the tool letter unchanged. Reply H to hold.” Keep A, M and H as the allowed completions. Use the same one-use check and model settings. A defer from the source bypasses the model. This experiment cannot test arbitrary refusals or the interpretation of user intent.

1. Run the new method once on **all 1,000 previous questions** per family. Compare accuracy with the first sweep of each earlier method. Do not compare time across experiments.
2. Independently generate 200 new cases per seed for three new seeds. Use two complete sweeps in opposite order with four paths. Include the two original model prompts, the new prompt and direct rendering. The extra offline literal check reuses copy generations. Count one tool call each and zero or one model turns. Retain the full recorded data.
3. Require zero incorrect releases, no lost successes relative to either model baseline or the literal replay, and no extra turns on the new questions. Compare speed against each model baseline separately. Use the same paired time and token criteria as the first study. Disclose slower individual attempts. The direct host path is still the control when an application can dispense with the model.
4. Report disagreement counts, all holds and distinct task losses. Do not combine the old and new sets into a larger independent accuracy claim. Tests are synthetic, local and conditional on a correct read.

### Product default

After reviewing the initial CI results, we separated the broad registered dialect from what a raw CI state establishes. The default accepts only state wording. The reviewed dialect needs an explicit choice. Report default coverage on the same diagnostics in a separate column. Verify that every prior control, answer and decision digest remains identical. This comparison is a product check after seeing the development data.

The preflight check found 28 distinct user strings among the 1,000 earlier cases. The sample argument, predicates and answers also affect the complete model prompt. The 600 follow-up cases have 150 records per family, with new wording per record. They combine a fixed lookup, a request for one letter and a no-match instruction in two orders. Each customer-facing string must be distinct, outside the previous 28, and consistent with the independently computed predicate. These are template variations within four families. They are not 600 different real-world intents.

### Short literal control on real values

The synthetic follow-up compares different prompts. After seeing the first SmolLM2 follow-up results we chose a stronger control. A short instruction can be used even when the model copies the value. Use the 60 recorded public Actions attempts again, with the same ten questions per attempt. These are familiar records and scripted questions. We have not measured this final-turn comparison on them. The MCP server must evaluate the full question using the real adapter on each call. Include the tool time. Exclude process setup and model warm-up. Never log actual credentials or contact a model provider.

1. Use **exactly the same** instruction for both model methods. “Return the tool text unchanged. Reply H to hold.” Keep the original question and the same run and attempt arguments. Use the same server, model and parameters as the letter follow-up. The tool message and allowed reply alphabet may differ. The verified decimal number or M for absence is a short literal. Only exact matches return a value. The pointer sends A for a number and M for absence. Require the usual single-use check. Keep the zero-turn direct control. No other changes between methods. A source hold skips the generation in all methods.
2. Run each path twice in shuffled complete blocks with reversed positions. Keep all 600 requests per sweep. Report 49 necessary holds separately from model failures. For the 551 answerable lookups compare all pairs and pairs both got right. Report success, wrong releases, holds, gains, losses, extra turns, total tokens, total time, percentiles and slower individual pairs. Use the same correctness and speed requirements. The primary time interval resamples the **60 workflow runs** 4,000 times, preserving all questions and both orders per run. Report diagnostics for zero counts, positive counts, absent IDs and the 32 unique-ID requests. These are dependent subsets. Avoid claims about general workload frequencies.
3. Show how many completions would release a wrong value if ordinary decimal copies were trusted without checking. Keep mismatches as holds in the shipped example. A count of zero is an answer. Never silently replace absence with zero. No retry or post-selection. Do not pool model families. Since this comparison uses an already compact baseline, a time or token regression is possible even if the letter method is accurate.

### Choose a format before the next set

The two local models favored different formats on the synthetic studies. Qwen explicitly returned H on 1,072 of 1,200 attempts with the exact letter. We honor all holds. [Sclar and colleagues](https://proceedings.iclr.cc/paper_files/paper/2024/hash/6c0e99d736da621403018ca7b32b1a4d-Abstract-Conference.html) studied sensitivity to formatting in few-shot prompts. [Perez, Kiela and Cho](https://proceedings.neurips.cc/paper_files/paper/2021/file/5c04925674920eb58467fb52ce4ef728-Paper.pdf) discuss how access to labeled validation examples changes the interpretation of few-shot results. We use a supervised development screen with a cost, without implementing either paper’s selection algorithm. Our two prompts differ in their actual instructions too.

Take the first sweep from the original 1,000 cases for each format. Select eight confirmed answers and eight confirmed absences per family by stable hash of the task key. This is a retrospective selection rule developed after inspecting previous studies, including the 600 exact-letter test cases. No earlier case counts as independent evidence. Use a format only if it got all 64 probes right, with no hold. If both qualify, use fewer measured total tokens. If neither qualifies, recommend neither. Freeze the chosen methods and development records before gathering any new completions. Reuse the same model files, serving parameters and client versions.

Evaluate the chosen methods on 600 previously unmeasured lookups, equally split between answers and confirmed absences, 150 per family. New record seeds and new user strings are required. These are recombinations in a familiar synthetic domain. Keep copy, both checked formats and direct display on every lookup in two opposite orders. The primary comparison is the preselected method against copy. Publish results of the other format even if it wins. Keep every hold, all lost answers and all extra turns. No per-case oracle choice, forced answer or fallback after generation. Require no wrong replies, no correct replies lost and no extra turns on the new requests. Use the original paired speed criteria. Show separately the one-time cost of 128 development turns, including the point where total token savings would recover that cost if the task mix and rates held. Timing estimates spanning different runs are descriptive only.

### Transfer to other public workflows

Both same-instruction Qwen methods held every eligible request. This gives no evidence for a useful answer path. Keep that result. Apply the choices committed in [the profile plan](https://github.com/dmoliveira/glyphwire/commit/fff1c6a) to the same scripted questions on new repositories. Select public push and failed workflows for pypa/pip, psf/black and pallets/werkzeug with the original sampling rules. Record up to 12 completed push runs and up to eight more failed runs per project. Use what the two lists yield without replacing incomplete runs. Hold on the same data defects. Report unavailable workflows separately if any.

Use both sweeps and the same literal control, direct path and runtime settings as the previous job comparison. Change the pointer method to the selected format, including its original instruction. This tests whether a configuration picked on synthetic lookups transfers to different real values. The words of the user questions are still scripted, and the selected prompts now differ from the literal control. Require zero wrong answers, no lost correct pairs and no extra turns. Also require the selected format to answer every eligible question to recommend it as a replacement for direct display. If a method answers nothing, report no coverage. Timing remains descriptive when the accuracy requirements fail. Keep paired intervals clustered by workflow and show positive counts, zero counts, missing IDs, unique IDs and ambiguous jobs separately. No new prompt tuning on these records.

### Descriptive checks added after collection

The published [comparison archive](https://github.com/dmoliveira/glyphwire/commit/b38e782) precedes the packaging of the GitHub Actions reader. We applied the same independent loop to both public samples, copied the adapter into the installed library and reran the decision and delivery checks on the recorded data. The late checks include a removed row accompanied by a reduced count. These are regression checks on known records.

The timing split and token contribution tables are exploratory. The first examines results by run order and by pass because load varied during the runs. The second asks which result types accounted for the token change. We kept the original primary comparisons, thresholds, confidence intervals and negative results. We do not select a different policy for individual requests from these tables. A model replying H to every question cannot pass a useful-coverage requirement, even when a relative no-loss rule is vacuously true.

### Explicit lists as a separate request

The 84 holds on singular questions with multiple matches motivated an explicit plural request. This follow-up uses the existing records after seeing them. Keep every original outcome. On each of the same 120 attempts, ask separately for all job IDs in each of the five states. Check against a sorted list computed directly from the source. Require every valid set, including empty sets, to match exactly. Keep missing or incomplete pages held. Require a fresh producer binding for the changed question. Check reordered rows, deleted rows with a corrected count, a different attempt, changed conclusions and substitution of a count or a singular request. These checks measure a new interface on known data. They do not count as recovery of a singular request, evidence of natural language understanding or more independent workflows.
