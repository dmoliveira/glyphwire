"""Resolve one unknown label only under an explicit keyword-restoration contract."""

import ast
import inspect

from ..focused.adapter import attach
from ..focused.preview import change
from ..focused.study import span


def signature(fn):
    # The caller has filled every positional slot. Avoid evaluating defaults or annotations.
    return inspect.Signature(
        [
            inspect.Parameter(
                a.arg,
                inspect.Parameter.KEYWORD_ONLY,
                default=inspect.Parameter.empty if d is None else None,
            )
            for a, d in zip(fn.args.kwonlyargs, fn.args.kw_defaults, strict=True)
        ]
    )


def resolve(*, result, files, version, location):
    if result.get("operation") != "restore_labels":
        return None
    packet = attach(result, files, version, location)
    if packet is result:
        return None
    path = result["path"]
    text = files[path]
    tree = ast.parse(text)
    call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and span(n) == tuple(location))
    target = next(p for p in files if p != path)
    fn = next(
        (
            n
            for n in ast.parse(files[target]).body
            if isinstance(n, ast.FunctionDef) and n.name == call.func.id
        ),
        None,
    )
    if fn is None:
        return None
    sig = signature(fn)
    labels = [k.arg for k in call.keywords]
    if len(set(labels)) != len(labels):
        return None
    unknown = [k for k in call.keywords if k.arg not in sig.parameters]
    if len(unknown) != 1:
        return None
    kw = unknown[0]
    known = dict.fromkeys(k for k in labels if k != kw.arg)
    matches = []
    for name in sig.parameters.keys() - known.keys():
        try:
            sig.bind(**known, **{name: None})
        except TypeError:
            continue
        matches.append(name)
    if len(matches) != 1:
        return None
    new = matches[0]
    try:
        fixed = change(text, kw, new)
        compile(fixed, path, "exec")
        kw.arg = new
        if ast.dump(tree) != ast.dump(ast.parse(fixed)):
            return None
    except (ValueError, SyntaxError, RecursionError):
        return None
    return dict(old=labels[call.keywords.index(kw)], new=new, restored=fixed)
