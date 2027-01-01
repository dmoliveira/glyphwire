# Study 22 · A tool-assisted module repair

We test eight deliberately introduced single-line regressions in four public Python projects outside the last three repair samples. These are new to this comparison. We cannot establish what the models saw during training. The host knows the module. This is a bounded Codex tool workflow with whole-module execution, no repository search and no inference about private reasoning. The maintainer version supplies the reference outputs. The author knows the edits.

Both GPT-6 Luna and GPT-6.1 Terra run each bug once per arm in fresh Codex CLI threads at low effort. Rotate all six orders, then repeat the first two with the other model offset by three. Alternate the starting model. Each request must call read_source once, then return a numbered line edit. Run one retry in a fresh thread on structural or live failure. Always use the original module for the retry. Include the previous proposal and first error. The host checks scope and syntax and tests the result in WASI. There are four live checks per job and six more in a separate grading pass. Each seeded version must fail both example inputs and at least one reserved check. Retain every attempt. Never retry based on reserved evidence.

| Arm | Module | Examples | Allowed repair scope on retry |
|---|---|---:|---|
| Full | Complete | 1 | Body only |
| Trim | Hide docstrings, standalone comments and blanks | 1 | Body only |
| Combined | Same trimmed view | 2 | Body only with explicit permitted line range and protected regions |

Keep original line numbers. All arms may change visible executable lines of the target function only. Require the same function signature and unchanged surrounding syntax. Proposals cannot modify other files. A passing job must agree with the reference on every tested return representation or exception class on the last attempt. Report false acceptances separately. The example inputs, error messages and tests are predefined. No additional feedback from the independent grader.

Charge all reported input and output tokens, cache reads and tool turns. Measure elapsed time from request construction through live host decision, excluding one-time setup and reserved grading. Compare matched jobs using the repository evaluator. Flag extra turns at equal or better accuracy. Resample four whole projects with replacement, keeping both defects and both models together. Enumerate all 256 ordered bootstrap samples. Show 95% percentile intervals and leave-one-project-out savings. These are descriptive with only four projects. Require fewer total and uncached input tokens on both models, zero lost repairs, zero extra turns at equal or better accuracy and no false acceptances before recommending expansion. Also require positive elapsed savings on both models and a positive lower interval endpoint before suggesting speed gains. No production change.
