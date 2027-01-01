"""Exploratory checks of behavior beyond the selected maintainer tests."""

import itertools
import json
import sys


def examples(key):
    if key == "empty":
        from toolz.itertoolz import interpose

        def events(seq):
            count = []

            def items():
                for item in seq:
                    count.append(item)
                    yield item

            result = interpose(None, items())
            return [iter(result) is result, list(result), count]

        for seq in ([], [1], [None, False, 0], ["x", "x", "y"], list(range(5))):
            yield seq, lambda seq=seq: events(seq)
    if key == "width":
        from boltons.mathutils import Bits

        for width in range(7):
            for delta in (-1, 0, 1):
                value = 2**width + delta
                yield [width, value], lambda n=width, x=value: Bits(x, n).as_bin()
    if key == "camel":
        from inflection import camelize

        for s, flag in itertools.product(
            ("", "Δelta", "_green", "__", "x_y", "word", "a_B2"), (True, False)
        ):
            yield [s, flag], lambda s=s, f=flag: camelize(s, f)
    if key == "unique":
        from more_itertools import all_unique

        class Falsy:
            def __bool__(self):
                return False

            def __call__(self, x):
                return [x.casefold()]

        for s in ("", "a", "aab", "xX", "abCdE", "Ωω"):
            for code, fn in (("identity", None), ("false-list", Falsy()), ("lower", str.lower)):
                yield [s, code], lambda s=s, fn=fn: all_unique(iter(s), fn)
    if key == "integer":
        from humanize import intcomma

        for power in (0, 5, 18, 30, 308, 311, 450):
            for sign in (-1, 1):
                v = sign * (10**power + 57)
                yield [power, sign], lambda v=v: intcomma(v)
        for v in (True, False, "2048", "-99.5", 2.25):
            yield [v, 2], lambda v=v: intcomma(v, 2)
    if key == "iterator":
        from boltons.dictutils import OMD

        def attach(data, pre):
            d = OMD([("k", 99)]) if pre else OMD()
            d.addlist("k", iter(data))
            return [d.getlist("k"), list(d.iteritems(multi=True)), list(d.keys())]

        for values, existing in itertools.product(
            ([], [9], [0, 0], [1, None, 1], [False, ""]), (False, True)
        ):
            yield [values, existing], lambda x=values, b=existing: attach(x, b)
    if key == "bucket":
        from more_itertools import bucket

        class Allowed(set):
            def __call__(self, k):
                return k in self

        for allowed in (None, Allowed(), Allowed([3])):
            for k in (1, 3, 7):
                yield (
                    [None if allowed is None else sorted(allowed), k],
                    lambda a=allowed, k=k: list(bucket([3, 3, 1], key=int, validator=a)[k]),
                )
    if key == "separator":
        from inflection import parameterize

        for s, sep in itertools.product(
            ("abc  xyz", "%Green Blue!", "X+Y"), ("", "-", r"\b", r"\3", "\\", "::", "_")
        ):
            yield [s, sep], lambda s=s, sep=sep: parameterize(s, sep)
    if key == "fraction":
        from humanize import fractional

        for v in (
            1.0000001,
            0.0000001,
            -0.0000001,
            8.99999,
            -8.99999,
            -0.99999,
            0.5,
            -3.5,
            3 / 7,
            "bad",
            "4.0",
            0,
        ):
            yield v, lambda v=v: fractional(v)
    if key == "padding":
        from more_itertools import replace

        def process(data, w):
            log = []

            def pred(*a):
                log.append(a)
                return False

            return [list(replace(iter(data), pred, [99], window_size=w)), log]

        for seq, n in itertools.product(([], [None], [1, 2], [1, None, 3]), (1, 2, 3, 6)):
            yield [seq, n], lambda v=seq, n=n: process(v, n)


def check(key):
    results = []
    for sample, fn in examples(key):
        try:
            value = ["return", fn()]
        except Exception as exc:
            value = ["exception", type(exc).__name__]
        results.append([sample, value])
    if not results:
        raise ValueError("empty checks")
    return results


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    print(json.dumps(check(sys.argv[2])))
