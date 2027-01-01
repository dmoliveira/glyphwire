"""Choose two checks on the parent only. Test them on other changes and live outputs."""

import ast
import copy
import sys
import tempfile
from collections import defaultdict
from contextlib import chdir
from itertools import combinations
from pathlib import Path
from shutil import copyfile

from glyphwire._json import dump, load

from ..upstream.patches import function, identity
from .cases import CASES, PRE, adapter, calls
from .guest import PREFIX, RUNTIME, Engine
from .sources import read
from .trial import require

PAIRS = tuple(combinations(range(1, 7), 2))
OPPOSITE = {
    ast.Eq: ast.NotEq,
    ast.Lt: ast.GtE,
    ast.Gt: ast.LtE,
    ast.Is: ast.IsNot,
    ast.In: ast.NotIn,
}
BOUNDARY = {ast.Lt: ast.LtE, ast.Gt: ast.GtE}


def both(d):
    return d | {b: a for a, b in d.items()}


def nodes(fn):
    def visit(node):
        if isinstance(
            node,
            (
                ast.While,
                ast.For,
                ast.AsyncFor,
                ast.ListComp,
                ast.SetComp,
                ast.DictComp,
                ast.GeneratorExp,
            ),
        ):
            return
        yield node
        for sub in ast.iter_child_nodes(node):
            yield from visit(sub)

    for child in fn.body:
        yield from visit(child)


def changes(node, old):
    if isinstance(node, (ast.If, ast.IfExp)):
        if old:
            yield "invert", "test", ast.UnaryOp(op=ast.Not(), operand=node.test)
        else:
            for bit in (True, False):
                yield "force-" + str(bit), "test", ast.Constant(value=bit)
    if isinstance(node, ast.BoolOp) and old:
        yield "connective", "op", ast.Or() if isinstance(node.op, ast.And) else ast.And()
    if isinstance(node, ast.Compare):
        mapping = both(OPPOSITE if old else BOUNDARY)
        for i, op in enumerate(node.ops):
            if type(op) in mapping:
                yield (
                    "operator-" + str(i),
                    "ops",
                    node.ops[:i] + [mapping[type(op)]()] + node.ops[i + 1 :],
                )
    if (
        not old
        and isinstance(node, ast.Constant)
        and type(node.value) is int
        and 0 <= node.value <= 10
    ):
        yield "increment", "value", node.value + 1
        yield "decrement", "value", node.value - 1


def variants(body, old):
    fn = function(body)
    if ast.get_docstring(fn) is not None:
        del fn.body[0]
    source = ast.unparse(fn)
    seen = {source}
    yield "base", source
    for index, node in enumerate(nodes(fn)):
        for label, field, value in changes(node, old):
            clone = copy.deepcopy(fn)
            target = list(nodes(clone))[index]
            setattr(target, field, value)
            variant = ast.unparse(ast.fix_missing_locations(clone))
            if variant not in seen:
                seen.add(variant)
                yield f"L{node.lineno}.{index}/{label}", variant


def blocks():
    pins = read("pins")
    for key, p in pins.items():
        for old in (True, False):
            side = "before" if old else "after"
            group = list(variants(p[side]["body"], old))
            for i in range(0, len(group), 10):
                yield key, side, group[i : i + 10]


def measure(engine, key, side, block):
    queries = calls(key)
    if side == "before":
        queries = queries[1:7]
    programs = [src for label, src in block]
    prefix = PREFIX + "\n" + PRE.get(key, "") + "\n"
    suffix = "\n" + adapter(key)
    # Only the predefined transformations enter this guest. Model patches run separately.
    body = (
        programs[0]
        + f"""
trial_envs=[]
for index,program in enumerate({programs!r}):
    env={{'__name__':'__main__'}}
    exec({prefix!r}+program+{suffix!r},env)
    trial_envs.append(env)
def invoke(index,expr):return eval(expr,trial_envs[index])
"""
    )
    requests = [f"invoke({i},{q!r})" for i in range(len(programs)) for q in queries]
    result = engine.run(key, body, requests)
    n = len(queries)
    return [
        dict(
            task=key,
            side=side,
            name=label,
            source=identity(src),
            observed=result[i * n : (i + 1) * n],
        )
        for i, (label, src) in enumerate(block)
    ]


def run(path):
    plan = list(blocks())
    archive = (RUNTIME / "wasi.zip").resolve()
    path = path.resolve()
    prior = [load(s) for s in path.read_text().splitlines()] if path.exists() else []
    cursor = 0
    # Use a private copy of the verified runner when another study is already running.
    with tempfile.TemporaryDirectory() as temp, chdir(temp), path.open("a") as f:
        RUNTIME.mkdir(parents=True, exist_ok=True)
        if archive.exists():
            copyfile(archive, RUNTIME / "wasi.zip")
        engine = Engine()
        for j, (key, side, block) in enumerate(plan):
            if cursor < len(prior):
                for label, src in block:
                    r = prior[cursor]
                    require(
                        (r["task"], r["side"], r["name"], r["source"])
                        == (key, side, label, identity(src)),
                        "resume",
                    )
                    cursor += 1
                continue
            for r in measure(engine, key, side, block):
                print(dump(r), file=f, flush=True)
            print(j + 1, len(plan), key, side, len(block), flush=True)
        require(cursor == len(prior), "trailing rows")


def choose(masks):
    distinct = {tuple(sorted(m)) for m in masks if m}
    return max(PAIRS, key=lambda pair: sum(bool(set(m).intersection(pair)) for m in distinct))


def counts(masks, selected):
    def hits(pair):
        return sum(bool(set(pair).intersection(m)) for m in masks)

    return dict(
        eligible=len(masks),
        ordinary=hits((1, 2)),
        chosen=hits(selected),
        random=sum(map(hits, PAIRS)) / len(PAIRS),
        six=hits(range(1, 7)),
    )


def random_tail(pool, target):
    """Exact fraction of independent, uniform pair choices reaching a given total."""
    distribution = {0: 1}
    for masks in pool:
        outcomes = [sum(bool(set(pair).intersection(m)) for m in masks) for pair in PAIRS]
        updated = defaultdict(int)
        for subtotal, ways in distribution.items():
            for hits in outcomes:
                updated[subtotal + hits] += ways
        distribution = updated
    n = sum(distribution.values())
    return dict(
        mean=sum(k * v for k, v in distribution.items()) / n,
        at_least=sum(v for k, v in distribution.items() if k >= target) / n,
    )


def summarize(raw, trace):
    refs = read("reference")
    old = defaultdict(list)
    new = defaultdict(dict)
    rows = iter(raw.splitlines())
    n = 0
    eligible = 0
    for k, side, block in blocks():
        ref = refs[k]["base"][1:7] if side == "before" else refs[k]["fixed"]
        for label, src in block:
            line = next(rows, None)
            require(line is not None, "missing variant")
            row = load(line)
            require(
                (row["task"], row["side"], row["name"], row["source"])
                == (k, side, label, identity(src)),
                "variant order",
            )
            out = row["observed"]
            require(
                len(out) == len(ref)
                and all(
                    isinstance(v, list)
                    and len(v) == 2
                    and v[0] in ("return", "raise")
                    and type(v[1]) is str
                    for v in out
                ),
                "probe count",
            )
            failed = [i for i, (a, b) in enumerate(zip(ref, out, strict=True)) if a != b]
            if label == "base":
                require(not failed, "reformatted control failed " + k)
            elif side == "before":
                old[k].append([i + 1 for i in failed])
            else:
                n += 1
                if 0 not in failed and any(i >= 7 for i in failed):
                    eligible += 1
                    new[k][dump(out)] = [i for i in failed if 1 <= i <= 6]
    require(next(rows, None) is None, "extra variants")
    live = defaultdict(list)
    for group in trace.values():
        first, grade = group[0]
        if 0 not in first["failed"] and grade["observed"] is not None and grade["failed"]:
            live[first["task"]].append(first["failed"])
    by = {}
    for k in CASES:
        selected = choose(old[k])
        by[k] = dict(
            pair=list(selected),
            patterns=len({tuple(x) for x in old[k] if x}),
            synthetic=counts(list(new[k].values()), selected),
            model=counts(live[k], selected),
        )

    def pooled(source):
        return {field: sum(v[source][field] for v in by.values()) for field in counts([], PAIRS[0])}

    return dict(
        hash=identity(raw),
        training=sum(map(len, old.values())),
        evaluation=n,
        eligible_before_dedup=eligible,
        changed=sum(v["pair"] != [1, 2] for v in by.values()),
        random_synthetic=random_tail(
            [list(new[k].values()) for k in CASES], pooled("synthetic")["chosen"]
        ),
        random_model=random_tail([live[k] for k in CASES], pooled("model")["chosen"]),
        synthetic=pooled("synthetic"),
        model=pooled("model"),
        issues=by,
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
