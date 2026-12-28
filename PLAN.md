# Glyphwire experiment plan

1. Freeze a small vocabulary for model-written actions and verifiable handoffs. Restrict effects to a host-provided capability set. Keep arbitrary user instructions verbatim.
2. Encode repetitive tool records losslessly with a deterministic codec. Charge every schema, legend, and fallback. Verify exact semantic round-trips and malformed input rejection.
3. Run a deterministic local suite with two BPE tokenizers. Compare plain language, minified JSON, concise verbs and symbols. Check short inputs as well as repeated inputs.
4. Run a real local model, with warm weights and counterbalanced order. Compare task success, first attempt validity, tokens, latency, turns, tool calls, and regressions. Separate vocabulary changes from record compression. Preserve failures. Do not execute generated code.
5. Provide a usable adapter and skill, an executable demo, a specification, matched run exports, and a reproducible report in the private repo. Verify the remote and a fresh checkout.

A smaller packet alone is insufficient evidence of faster or equally accurate work. Register the live protocol and pass criteria before collecting scored runs.
