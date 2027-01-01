"""Run pre-existing, in-process unit tests against each public-passing variant.

Run as a separate single-threaded offline process, never inside an agent.
Use the real function identity, including any references imported by value.
Only finite, precompiled, host-generated variants enter this check.
"""

import json
import unittest

from .audit import inspect
from .cases import source

SUITES = {
    "_columns": "codec.Records",
    "_parts": "fields.FieldTable",
    "_number": "rowwise.Rowwise",
    "margins": "reads.CalibrationTests",
    "_factor": "factor.FactorTests",
    "lookup": "lookup.TypedLookup",
    "one_token_ids": "vocabulary.Vocabulary",
    "_valid_value": "finish.Finish",
    "fields": "fields.FieldTable",
    "bind": "vocabulary.Vocabulary",
    "pattern": "factor.FactorTests",
    "labelled": "labels.LabelTests",
}


def run_case(name, fn):
    original = source(name).fn
    tests = unittest.defaultTestLoader.loadTestsFromName("tests.test_" + SUITES[name])
    if not tests.countTestCases() or unittest.defaultTestLoader.errors:
        raise ValueError("suite unavailable")
    suite = unittest.TestSuite(
        t for t in tests if t._testMethodName not in ("test_cli", "test_commands")
    )
    result = unittest.TestResult()
    saved = original.__code__
    try:
        original.__code__ = fn.__code__
        suite.run(result)
    finally:
        original.__code__ = saved
    if result.skipped or not result.testsRun:
        raise ValueError("missing test")
    return dict(
        tests=result.testsRun,
        failures=sorted({t.id().split(" (")[0] for t, _ in result.failures + result.errors}),
    )


def replay():
    results = {}
    for name, rows in inspect()["edits"].items():
        s = source(name)
        result = []
        for row in rows:
            if row["public_errors"]:
                continue
            run = run_case(name, s.choices[row["edit"]][0])
            if row["exact"] and run["failures"]:
                raise ValueError((name, run))
            result.append(dict(edit=row["edit"], exact=row["exact"], **run))
        results[name] = dict(suite=SUITES[name], broken=run_case(name, s.broken), variants=result)
    return results


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
