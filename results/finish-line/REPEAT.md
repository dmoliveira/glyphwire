# Reversed-order replication

Plan added after 47 of 64 primary runs had finished. We had seen 32 exact single-function runs and one two-function retry caused by single-quoted text. The combined condition was faster so far. Repeat the primary comparison on the **same eight issues**, keeping all four original conditions untouched. This tests repeatability, not task generalization.

Both models run both primary conditions again, each in a new thread. Reverse which condition comes first for every task and model relative to the first block. Reverse task order too. Use the identical code, operators, reads, diagnostic formatting, strict JSON parser, one-retry limit and measured boundary. Do not relax the parser after observing a failure. Report both blocks separately, including extra requests, cache reads, exact repairs and all failures. Aggregate over both blocks only after pairing on model, issue and block. Keep eight clusters when computing combined intervals.

Consider the combined method repeatable here only if the token and timing criteria from the initial protocol pass separately in both blocks. No tuning or selection of observations. This is exploratory. The report must distinguish a repeat run from an independent project.
