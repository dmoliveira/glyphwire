"""Rebuild the function index after physically masking selected labels in memory."""

import ast
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from .scan import ROOT, WHEELS, candidates, index
from .study import RAW


def check(archive, data):
    path = ROOT / archive
    if sha256(path.read_bytes()).hexdigest() != WHEELS[archive]:
        raise ValueError("wheel")
    sites = defaultdict(dict)
    for r in data["records"]:
        sites[r["file"]][r["line"], r["col"]] = r
    defs = {}
    refs = {}
    work = {}
    counts = Counter()
    with ZipFile(path) as z:
        for file in sorted(z.namelist()):
            if not file.endswith(".py"):
                continue
            source = z.read(file)
            lines = source.splitlines(keepends=True)
            for (line, col), r in sites.get(file, {}).items():
                orig = r["truth"].encode()
                if not lines[line - 1][col:].startswith(orig):
                    raise ValueError("offset")
                lines[line - 1] = (
                    lines[line - 1][:col] + b"_" * len(orig) + lines[line - 1][col + len(orig) :]
                )
            masked = b"".join(lines)
            tree = ast.parse(masked)
            defs[file], refs[file] = index(tree)
            if file in sites:
                work[file] = (source, lines, tree)
    for file, (source, lines, tree) in work.items():
        for c in ast.walk(tree):
            if not isinstance(c, ast.Call) or not c.keywords:
                continue
            kw = c.keywords[0]
            loc = (kw.lineno, kw.col_offset)
            if loc not in sites[file]:
                continue
            ref = sites[file].pop(loc)
            name = c.func.id
            target = (
                file
                if name not in refs[file]
                else str(Path(file).with_name(refs[file][name] + ".py"))
            )
            choices = candidates(defs[target][name], len(c.args), [x.arg for x in c.keywords[1:]])
            if choices != ref["choices"]:
                raise ValueError("candidate drift")
            counts["masked"] += 1
            if len(choices) == 1:
                value = choices[0]
                counts["restored"] += 1
            else:
                # Unmask deferred labels only for the final file identity check.
                value = ref["truth"]
            line, col = loc
            lines[line - 1] = (
                lines[line - 1][:col] + value.encode() + lines[line - 1][col + len(kw.arg) :]
            )
        restored = b"".join(lines)
        if sites[file] or restored != source:
            raise ValueError("unmatched site or incorrect edit")
        compile(restored, file, "exec")
        counts["files"] += 1
    if counts["masked"] != len(data["records"]):
        raise ValueError("site count")
    return counts


if __name__ == "__main__":
    result = {k: check(k, v) for k, v in json.loads(RAW.read_text()).items()}
    print(json.dumps(dict(packages=result, totals=sum(result.values(), Counter())), indent=2))
