# Can an input-dependent grammar prevent invalid choices?

We ask a model to choose which failed CI suite to inspect. The host has complete logs and an independent inventory. It verifies each suite using the existing read contract. The model receives only the descriptions of failed suites and a hold option. The caller's original request stays intact. The host accepts a proposal only when it is an exact, complete reply and selects an eligible suite or holds.

## Frozen comparison

Use 96 synthetic requests from three seeds. Each runs twice with reversed order. There are 24 cases with no eligible suite, 48 with one, and 24 with two. The requested suite is unavailable or outside the menu in 60 cases. The remaining 36 require a selection. The host derives eligibility from the records. It has no access to the intended target. The grader uses the fixture's request category. A separate diagnostic measures the host's decision when that category is supplied explicitly.

- **Fixed grammar** allows both suite names and hold even when the menu lists fewer options.
- **Names** keeps the same prompt and restricts generation to the names present in the menu and hold.
- **Initials** uses the same menu with a short instruction to return the first capital letter. It allows only currently offered initials, including H for hold. It adds no separate vocabulary legend.

Compare names with fixed to isolate grammar restriction. Compare initials with names to measure the change in reply format and instruction. Keep the fixed comparison for initials as a secondary result. Count blocked proposals, missed selections, incorrect choices among eligible suites and holds separately. An incorrect choice remains an error even when blocked. Report all and joint-success comparisons with both orders clustered by request. Use the original paired checks and require all decisions correct for a recommendation. The original publication thresholds also require at least 20% fewer total tokens and a lower 95% bound above 10% time saved. Record p95 and extra turns.

Run local Qwen2.5 Coder 1.5B and SmolLM2 1.7B using pinned Q4_K_M weights, temperature zero, seed 72 and cache disabled. The timer includes full page validation, prompt construction, model execution and proposal checking. The model receives one request per attempt and no external tools. Exclude startup and warmup. Report the actual tokens returned by the model server. Use all observations, including errors. No retries.
