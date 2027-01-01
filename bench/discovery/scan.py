"""Discover candidates without giving the resolver the masked label."""

import ast
import inspect
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from ..dispatch.study import PINS, ROOT
from ..routing.source import PINS as PRIMARY

OUT = Path("results/discovery")
EXTRA = json.loads(Path("bench/routing/holdout.json").read_text())
WHEELS = PRIMARY | EXTRA | PINS
P = inspect.Parameter


def signature(fn):
    a = fn.args
    if fn.decorator_list or a.vararg or a.kwarg or getattr(fn, "type_params", ()):
        return None
    pos = a.posonlyargs + a.args
    params = [
        P(
            v.arg,
            P.POSITIONAL_ONLY if i < len(a.posonlyargs) else P.POSITIONAL_OR_KEYWORD,
            default=P.empty if i < len(pos) - len(a.defaults) else None,
        )
        for i, v in enumerate(pos)
    ]
    params.extend(
        P(v.arg, P.KEYWORD_ONLY, default=P.empty if d is None else None)
        for v, d in zip(a.kwonlyargs, a.kw_defaults, strict=True)
    )
    return inspect.Signature(params)


def index(tree):
    names = Counter()
    defs = {}
    imports = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            names[n.id] += 1
        if isinstance(n, ast.arg):
            names[n.arg] += 1
        if isinstance(
            n,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
                ast.ExceptHandler,
                ast.MatchAs,
                ast.MatchStar,
            ),
        ):
            names[n.name] += 1
        if isinstance(n, ast.MatchMapping):
            names[n.rest] += 1
        if isinstance(n, ast.alias):
            names[n.asname or n.name.split(".")[0]] += 1
        if isinstance(n, (ast.ImportFrom, ast.Import)) and any(x.name == "*" for x in n.names):
            return {}, {}
        if getattr(n, "type_params", ()):
            for t in n.type_params:
                names[t.name] += 1
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and names[n.name] == 1:
            if (sig := signature(n)) is not None:
                defs[n.name] = sig
        if isinstance(n, ast.ImportFrom) and n.level == 1 and n.module and "." not in n.module:
            for a in n.names:
                if not a.asname and names[a.name] == 1:
                    imports[a.name] = n.module
    return defs, imports


def candidates(sig, argc, known):
    if len(set(known)) != len(known):
        return []
    result = []
    for k, p in sig.parameters.items():
        if k in known or p.kind == P.POSITIONAL_ONLY:
            continue
        try:
            sig.bind(*([None] * argc), **dict.fromkeys([*known, k]))
        except TypeError:
            continue
        result.append(k)
    return sorted(result)


def wheel(filename):
    path = ROOT / filename
    if sha256(path.read_bytes()).hexdigest() != WHEELS[filename]:
        raise ValueError("archive drift")
    defs = {}
    refs = {}
    sites = []
    counts = Counter()
    with ZipFile(path) as z:
        for file in sorted(z.namelist()):
            if not file.endswith(".py"):
                continue
            tree = ast.parse(z.read(file))
            counts["files"] += 1
            defs[file], refs[file] = index(tree)
            for call in ast.walk(tree):
                if (
                    not isinstance(call, ast.Call)
                    or not call.keywords
                    or not any(k.arg for k in call.keywords)
                ):
                    continue
                counts["calls"] += 1
                if (
                    not isinstance(call.func, ast.Name)
                    or any(isinstance(a, ast.Starred) for a in call.args)
                    or any(k.arg is None for k in call.keywords)
                ):
                    continue
                kw = call.keywords[0]
                sites.append(
                    (file, call.func.id, len(call.args), [k.arg for k in call.keywords[1:]], kw)
                )
    records = []
    for file, name, argc, known, kw in sites:
        counts["direct"] += 1
        target = file
        if name in refs[file]:
            target = str(Path(file).with_name(refs[file][name] + ".py"))
        sig = defs.get(target, {}).get(name)
        if sig is None:
            continue
        options = candidates(sig, argc, known)
        if not options:
            counts["empty"] += 1
            continue
        counts["single" if len(options) == 1 else "multiple"] += 1
        counts["excluded_truth"] += int(kw.arg not in options)
        records.append(
            dict(
                file=file,
                line=kw.lineno,
                col=kw.col_offset,
                fn=name,
                known=known,
                choices=options,
                value=ast.unparse(kw.value),
                truth=kw.arg,
                scope="same" if target == file else "sibling",
            )
        )
    return dict(counts=dict(counts), records=records)


if __name__ == "__main__":
    data = {}
    for filename in WHEELS:
        data[filename] = wheel(filename)
        print(filename, data[filename]["counts"], flush=True)
    Path("runs/discovery/raw.json").write_text(json.dumps(data, indent=2))
