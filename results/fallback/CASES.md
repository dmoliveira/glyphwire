# What we tested

We pinned six projects and twelve changes by commit. None of the projects was used in Study 19. The selection deliberately includes problems that can be stated locally and reproduced in a Python function without services, large data or native dependencies. We inspected the maintainer changes while preparing the tasks. These are public examples and may have appeared in model training.

Each link opens the actual maintainer change or the test source at the corresponding revision. Numbers count distinct input expressions. Both models and blocks reuse those inputs. Each issue also has one reproducer that the model sees.

| Project and change | Affected function | Live controls | Hidden cases | Parent failures among hidden cases |
|---|---|---:|---:|---:|
| [dgilland/pydash · 6ec5b83](https://github.com/dgilland/pydash/commit/6ec5b83e04b2a3e927d2d94ba4660070fb860abb) | [`intersection`](https://github.com/dgilland/pydash/blob/6ec5b83e04b2a3e927d2d94ba4660070fb860abb/tests/test_arrays.py) | 3 | 2 | 2 |
| [python-semver/python-semver · 011d37a](https://github.com/python-semver/python-semver/commit/011d37aced80bd24b6744717132b0126aa537967) | [`Version.__getitem__`](https://github.com/python-semver/python-semver/blob/011d37aced80bd24b6744717132b0126aa537967/tests/test_index.py) | 4 | 7 | 5 |
| [Suor/funcy · 848dd6d](https://github.com/Suor/funcy/commit/848dd6dd2b13f86a6c414d8834c781185f398450) | [`_cut_iter`](https://github.com/Suor/funcy/blob/848dd6dd2b13f86a6c414d8834c781185f398450/tests/test_seqs.py) | 3 | 2 | 2 |
| [dgilland/pydash · 4fb9058](https://github.com/dgilland/pydash/commit/4fb905879ad6ffbeeb244368ab26cc42c5504c35) | [`replace`](https://github.com/dgilland/pydash/blob/4fb905879ad6ffbeeb244368ab26cc42c5504c35/tests/test_strings.py) | 3 | 6 | 3 |
| [WoLpH/python-utils · 05b9442](https://github.com/WoLpH/python-utils/commit/05b94428ce64f25fb08b11a146f461f38426f8a1) | [`camel_to_underscore`](https://github.com/WoLpH/python-utils/blob/05b94428ce64f25fb08b11a146f461f38426f8a1/_python_utils_tests/test_formatters.py) | 4 | 8 | 5 |
| [python-semver/python-semver · ea2524a](https://github.com/python-semver/python-semver/commit/ea2524a51767cefab58a9b3bb6bcf38e5cdc7d54) | [`Version.bump_build`](https://github.com/python-semver/python-semver/blob/ea2524a51767cefab58a9b3bb6bcf38e5cdc7d54/tests/test_bump_build_digitless.py) | 3 | 6 | 3 |
| [dgilland/pydash · dd0a72a](https://github.com/dgilland/pydash/commit/dd0a72acd7364ae77cd397d2b7beb89450539f4d) | [`rounder`](https://github.com/dgilland/pydash/blob/dd0a72acd7364ae77cd397d2b7beb89450539f4d/tests/test_numerical.py) | 4 | 12 | 8 |
| [jmespath/jmespath.py · a89505b](https://github.com/jmespath/jmespath.py/commit/a89505ba7e9aa275e281ac3909d88a4b5c584d5c) | [`Functions._func_to_number`](https://github.com/jmespath/jmespath.py/blob/a89505ba7e9aa275e281ac3909d88a4b5c584d5c/tests/compliance/functions.json) | 5 | 1 | 1 |
| [jquast/wcwidth · 36d0c36](https://github.com/jquast/wcwidth/commit/36d0c36a575ab20f2f69893ee0963abad70c99f1) | [`_clip_simple`](https://github.com/jquast/wcwidth/blob/36d0c36a575ab20f2f69893ee0963abad70c99f1/tests/test_clip.py) | 3 | 5 | 4 |
| [dgilland/pydash · 071add9](https://github.com/dgilland/pydash/commit/071add9567c73db6bd23c076a2af386a2ed64e23) | [`truncate`](https://github.com/dgilland/pydash/blob/071add9567c73db6bd23c076a2af386a2ed64e23/tests/test_strings.py) | 3 | 2 | 2 |
| [python-semver/python-semver · bcd151f](https://github.com/python-semver/python-semver/commit/bcd151fa63df3053b9f30e698e9ae1020187be1a) | [`Version.next_version`](https://github.com/python-semver/python-semver/blob/bcd151fa63df3053b9f30e698e9ae1020187be1a/tests/test_issue484.py) | 3 | 6 | 5 |
| [dgilland/pydash · 719f709](https://github.com/dgilland/pydash/commit/719f709ddaf65a3ad0cb7b3268c1c6cd335902b7) | [`delimitedpathjoin`](https://github.com/dgilland/pydash/blob/719f709ddaf65a3ad0cb7b3268c1c6cd335902b7/tests/test_strings.py) | 3 | 8 | 8 |

The parent differed from the maintainer fix on all twelve visible examples and 48 of 65 held-out inputs. All 41 controls produced matching outcomes before and after the fix. A hidden case can test preservation of working behavior as well as the original defect.

## How to read the cases

- **Intersection.** The trailing iterable can be a string or a mapping. The prompt shows a string. The hidden set also checks dictionary keys.
- **Slices.** A version slice can mix defined and missing parts. Tests cover stepped selection and clamping the upper limit. Exceptions are compared by type.
- **Iterator stride.** Windows must skip the gap when the step exceeds their size. The iterator form of both the complete and partial-window APIs is checked.
- **Boundary replacements.** Optional patterns can match twice at the same boundary. The held-out examples also exercise a negative replacement count and the unrestricted case.
- **Unicode case.** Greek sigma changes form at word boundaries. The controls preserve earlier acronym behavior. The extra examples include several Greek contexts and dotted I.
- **Build labels.** Incrementing a digitless version label should change it. We compare the resulting version string because build metadata can be ignored by version equality.
- **Rounding.** Decimal-place scaling can move an exact multiple across an integer boundary. The held-out set mixes floor, ceiling, nearest, negative values and a list. Comparing representations distinguishes integers and floats.
- **Scientific notation.** We call the conversion method directly, without the query parser. The single held-out input gives this case particularly limited coverage.
- **Clipping.** We use only the simple path with overtyping disabled. The full upstream change also touches another implementation outside this scope.
- **Truncation.** We check a lookahead and an end anchor against the original string. Using only the visible prefix can change their meaning.
- **Prerelease order.** A new prerelease label might sort before the original. The held-out set exercises switches in both directions.
- **Root joining.** We exercise the delimiter helper through the public URL API with repeated roots, a nested list and optional query parameters.

The [case definitions](../../bench/fallback/cases.py) show each expression, the symptom and which set it belongs to. The [pins](pins.json) include the exact numbered function excerpt and hashes of package files and selected test sources. [Preflight](preflight.json) records the parent and maintainer outcomes in the same order. Inputs are separate across sets, but some exercise closely related behavior. An isolated return value or exception class cannot prove full equivalence.

## Research context

[Studies of overfitting in program repair](https://people.cs.umass.edu/~brun/pubs/pubs/Smith15fse.pdf) and [EvalPlus](https://arxiv.org/abs/2305.01210) motivate separating tests used to generate or accept code from those used to evaluate it. We adapted selected maintainer cases for the independent check. All scripts and observations here come from our own runs.

[Teaching Large Language Models to Self-Debug](https://arxiv.org/abs/2304.05128) studies feedback and iterative correction. We tested a narrower question. Can a fresh thread with a different source view rescue a failed patch? The [separate follow-up](FOLLOWUP.md) checks the representation of the diagnostic. [Agentless](https://arxiv.org/abs/2407.01489) studies localization, repair and validation as distinct stages. We supply the location, so our costs cover the repair and its checks only.

The [previous study](../upstream/) explains the relation to code-context compression research. This study shares the line replacement language and the fixed source filter. It neither instructs a model to change its private reasoning nor measures how it reasons internally.
