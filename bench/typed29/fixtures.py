import ast
import textwrap
import tokenize
from pathlib import Path

from ..fallback.cases import TASKS, WORK
from ..fallback.guest import validate
from ..fallback.protocol import PINS
from ..guard28.coverage import body

OUT = Path("results/typed29")


def sites(f):
    return sorted(
        (
            n
            for stmt in f.body
            for n in body(stmt)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id == "isinstance"
            and len(n.args) == 2
            and isinstance(n.args[0], ast.Name)
            and not n.keywords
        ),
        key=lambda n: (n.lineno, n.col_offset),
    )


def candidates():
    seen = set()
    for k, pin in PINS.items():
        repo = TASKS[k]["repo"]
        if repo in seen:
            continue
        seen.add(repo)
        root = WORK / "base" / k
        validate(root, pin["base"])
        for rel in sorted(pin["base"]):
            if not rel.endswith(".py"):
                continue
            with tokenize.open(root / rel) as file:
                text = file.read()
            for f in ast.walk(ast.parse(text)):
                if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) or not sites(f):
                    continue
                src = textwrap.dedent("\n".join(text.splitlines()[f.lineno - 1 : f.end_lineno]))
                try:
                    node = ast.parse(src).body[0]
                except SyntaxError:
                    continue
                yield (
                    dict(repo=repo, pin=k, file=rel, function=f.name, start=f.lineno, source=src),
                    sites(node),
                )


CASES = {
    "nth": (1259, "the integer position test paired with a nonnegative comparison"),
    "iterator": (170, "the iterable fallback after the mapping branch"),
    "last_index_of": (1153, "the range check paired with a restriction on the value type"),
    "compare": (563, "the check accepting a tuple or list"),
    "unwrap": (146, "the wrapper test used to assign nested"),
    "_factory": (39, "the iterator branch, excluding the bytes and text branch"),
    "_equals": (2798, "the negated mapping type check"),
    "iteratee": (498, "the list branch for more than one element"),
    "_code_to_spec": (148, "the tuple test used in calculating the number of defaults"),
    "is_nan": (1413, "the check gating the decimal object's own NaN method"),
    "visit_flatten": (193, "the inner list check for each element"),
    "base_set": (273, "the list branch following mutable mapping handling"),
    "__init__": (220, "the bytes check for the prerelease component"),
    "make_func": (18, "the branch that accepts either an integer or a slice"),
    "random": (1005, "the missing stop check whose branch reassigns both endpoints"),
    "_func_type": (303, "the number branch accepting either float or integer"),
    "_parse_extended_color": (
        214,
        "the tuple test on the indexed color number, outside the RGB triple",
    ),
    "to_integer": (2125, "the string test guarded by absence of a float conversion method"),
}


def build():
    result = {}
    for t, ss in candidates():
        k = t["function"]
        if k not in CASES:
            continue
        n, hint = CASES[k]
        if len([s for s in ss if s.lineno + t["start"] - 1 == n]) == 1:
            assert k not in result
            result[k] = t | dict(target=n, hint=hint)
    return {k: result[k] for k in CASES}


if __name__ == "__main__":
    import json
    import sys

    path = OUT / "fixtures.json"
    data = build()
    if "--check" in sys.argv:
        if json.loads(path.read_text()) != data:
            raise ValueError("source drift")
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
    print([(k, t["repo"]) for k, t in data.items()])
