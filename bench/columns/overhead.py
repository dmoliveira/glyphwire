"""Measure only the initial failing tool text, without any model calls."""

import json

from glyphwire._json import dump, load

from .projects import SCHEMA, TASKS
from .study import Project


def measure(count):
    result = {}
    for task, table in TASKS.items():
        baseline = Project(task, "paths").call("run_tests", {})
        names = Project(task, "columns").call("run_tests", {})
        schema = dump(load(baseline) | {"schema": SCHEMA[table]})
        result[task] = dict(
            paths=count(baseline),
            columns=count(names),
            schema=count(schema),
            extra_names=count(names) - count(baseline),
            extra_schema=count(schema) - count(baseline),
        )
    return result


if __name__ == "__main__":
    import tiktoken

    tokenizer = tiktoken.get_encoding("o200k_base")
    print(json.dumps(measure(lambda s: len(tokenizer.encode_ordinary(s))), indent=2))
