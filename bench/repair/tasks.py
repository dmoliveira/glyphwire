"""Public and held-out inputs for host-authored one-operator regressions."""

from dataclasses import dataclass

from glyphwire import (
    _json,
    fields,
    job_page,
    labels,
    read_grammar,
    reads,
    records,
    rowwise,
)
from glyphwire.compact import _lines
from glyphwire.lookup import lookup as lookup_fn


@dataclass(frozen=True)
class Task:
    target: object
    before: str
    after: str
    visible: list
    hidden: list
    context: str = ""


def unary(values):
    return [[v] for v in values]


def queries(pairs):
    return [
        [[dict(id=str(i), value=v) for i, v in enumerate(values)], {"value": key}]
        for values, key in pairs
    ]


def tasks():
    return [
        Task(
            job_page.valid_id,
            "0 < value",
            "0 <= value",
            unary([-1, 0, 1, True, None, 3.5, "4", 2**53 - 1, 2**53]),
            unary([False, [], {}, 0.0, "0", 2**53 + 1, *range(-11, -1), *range(2, 17)]),
            "MAX_INT=9007199254740991",
        ),
        Task(
            rowwise._number,
            "int(s) <= limit",
            "int(s) < limit",
            [
                ["2", 2],
                ["0", 0],
                ["4", 3],
                ["40", 200],
                ["03", 3],
                ["", 1],
                ["a", 1],
                ["10", 10],
                ["-2", 8],
            ],
            [[str(i), i + d] for i in (1, 3, 5, 8, 9, 11, 9999, 10000) for d in (-1, 0, 1)]
            + [["０", 2], ["00", 1]],
        ),
        Task(
            records._columns,
            "any(",
            "all(",
            unary(
                [
                    [],
                    ["x"],
                    ["z", 2],
                    [None, "x"],
                    [2],
                    ["a", "a"],
                    ["a", "b"],
                    "abc",
                    ["a", True, "z"],
                ]
            ),
            unary(
                [[str(i), None, "item"] for i in range(10)]
                + [["c", "d", "c"], False, [1, 2, 3], [str(i) for i in range(129)]]
            ),
            "MAX_COLUMNS=128",
        ),
        Task(
            fields._parts,
            "len(parts) > DEPTH",
            "len(parts) >= DEPTH",
            unary(
                [
                    "a",
                    "b.c",
                    "one.two.three.four",
                    "u.v.w.x.y",
                    "a..c",
                    "_a.2",
                    "1.z",
                    "q.b.c.z",
                    None,
                ]
            ),
            unary(
                [".".join(["path"] * n) for n in range(1, 12)]
                + ["x.y.z.t0", "a.b.c-d.e", "a.", "x" * 65]
            ),
            "DEPTH=4. NAME matches a valid field segment.",
        ),
        Task(
            labels._fields,
            'if "" in terms',
            'if "" not in terms',
            unary(["x y", "a  b", "foo", " a", "a ", "", "x\ty", "q r s", None]),
            unary(
                ["x" + " " * n + "z" for n in range(1, 10)]
                + ["a b c d", "word", " ", "\n", "a " * 128]
            ),
            "MAX_COLUMNS=128",
        ),
        Task(
            reads._identifier,
            "int or (",
            "int and (",
            unary([0, 4, "a", "bad name", True, None, "", [], {}, "a-b"]),
            unary([*range(-5, 0), False, 0.0, ["x"], "x" * 129, "_", "a:b", "valid/file", "9"]),
            "The regex _ID accepts plain IDs like a-b.",
        ),
        Task(
            read_grammar._words,
            "not all(",
            "not any(",
            unary(["a", "two words", "a ?", "bad! z", "z * q", "good-word 2", "!", "", None]),
            unary(
                ["bad! x " + str(i) for i in range(10)]
                + ["123", "foo.bar z", "good", "café", "? ?", "a " * 65]
            ),
            "Default question=False. _WORD accepts lowercase alphanumeric terms with internal hyphens or apostrophes.",
        ),
        Task(
            _json.check_text,
            'len(text.encode("utf-8")) > limit',
            'len(text.encode("utf-8")) < limit',
            [
                ["a", 1],
                ["", 1],
                ["abc", 4],
                ["abc", 2],
                ["é", 1],
                ["猫", 2],
                ["🔥", 4],
                [None, 2],
                ["é", 3],
            ],
            [[s, n] for s in ("x", "zé", "λa", "🌊", "abβ") for n in (0, 1, 2, 3, 4, 5)],
        ),
        Task(
            _lines,
            "not all(",
            "not any(",
            unary(
                ["{}", "{}\n1", "true\n{}", "[]", "{}\n{}", "null", "1\n[]", "", '{"a":1}\nfalse']
            ),
            unary(
                ["{}\n" + str(i) for i in range(2, 14)]
                + ["{}\n[]\n{}", "false", '{"x":2}\n{}', "{}\n"]
            ),
            "_parse loads one JSON value. MAX_ROWS=4096.",
        ),
        Task(
            lookup_fn,
            "row[key] == wanted",
            "row[key] != wanted",
            queries(
                [
                    ([1, 2], 1),
                    ([1, 1], 1),
                    ([2, 3], 1),
                    ([2], 2),
                    ([], 0),
                    ([4, 3, 2], 2),
                    ([1, 1, 2], 2),
                    ([0], 1),
                ]
            ),
            queries(
                [(list(range(n)), k) for n in (3, 5, 7) for k in (-1, 0, 1, 2, 4, 6, 9)]
                + [([3, 3], 3), (["a", "b"], "a")]
            ),
            "predicate returns the single (field, value) pair. MAX_ROWS=4096, MAX_COLUMNS=128.",
        ),
    ]
