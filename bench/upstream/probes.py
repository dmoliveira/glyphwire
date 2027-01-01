"""Small public reproductions, separate from authors' regression tests."""

import json
import subprocess
import sys
from pathlib import Path


def examples(task):
    if task == "empty":
        from toolz.itertoolz import interpose

        for name, seq in (("()", ()), ("iter([])", iter([]))):
            yield name, lambda seq=seq: list(interpose(0, seq))
    if task == "width":
        from boltons.mathutils import Bits

        for length in (3, 6, 9):
            value = 2**length
            yield [value, length], lambda v=value, n=length: bool(Bits(v, n))
    if task == "camel":
        from inflection import camelize

        yield ["", False], lambda: camelize("", False)
    if task == "unique":
        from more_itertools import all_unique

        class Lower:
            def __bool__(self):
                return False

            def __call__(self, x):
                return x.lower()

        for text in ("zZ", "Axa", "eEf"):
            yield text, lambda s=text: all_unique(s, Lower())
    if task == "integer":
        from humanize import intcomma

        for exp in (312, 355, 512):
            yield f"10**{exp}", lambda e=exp: intcomma(10**e) == f"{10**e:,}"
    if task == "iterator":
        from boltons.dictutils import OMD

        def actual(values):
            d = OMD()
            d.addlist("k", iter(values))
            return d.getlist("k") == values

        for values in ([8], [6, 7], [7, 0, 6]):
            yield values, lambda a=values: actual(a)
    if task == "bucket":
        from more_itertools import bucket

        class Reject:
            def __bool__(self):
                return False

            def __call__(self, k):
                return False

        for key in (1, 3, 5):
            yield key, lambda k=key: list(bucket([k, k], lambda item: item, validator=Reject())[k])
    if task == "separator":
        from inflection import parameterize

        for sep in (r"\t", r"\2", r"\a"):
            yield sep, lambda s=sep: parameterize("Red Blue", s) == "red" + s + "blue"
    if task == "fraction":
        from humanize import fractional

        for value in (0.00001, 4.999999, -7.999999):
            yield value, lambda v=value: fractional(v)
    if task == "padding":
        from more_itertools import replace

        for width in (4, 5, 7):
            yield width, lambda w=width: list(replace((), lambda *a: False, [], window_size=w))


def evaluate(task):
    for sample, fn in examples(task):
        try:
            value = fn()
        except Exception as exc:
            value = type(exc).__name__
        yield sample, value


def compare(task):
    rows = []
    for kind in ("base", "fixed"):
        p = Path("runs/upstream", kind, task)
        raw = subprocess.check_output(
            [sys.executable, "-I", "-B", __file__, str(p.resolve()), task], timeout=15
        )
        rows.append(json.loads(raw))
    result = []
    for (case, actual), (sample, expected) in zip(*rows, strict=True):
        if sample != case or json.dumps(actual) == json.dumps(expected):
            raise ValueError("not a reproducer")
        result.append([case, expected, actual])
    if not result:
        raise ValueError("missing examples")
    return result


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.path.insert(0, sys.argv[1])
        print(json.dumps(list(evaluate(sys.argv[2]))))
    else:
        from .catalog import TASKS

        print(json.dumps({key: compare(key) for key in TASKS}, indent=2))
