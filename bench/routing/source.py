"""Build a pinned restoration challenge without executing package code."""

import ast
import json
from functools import cache
from hashlib import sha256
from pathlib import Path
from random import Random
from zipfile import ZipFile

from ..dispatch.study import ROOT

PINS = json.loads(Path(__file__).with_name("pins.json").read_text())
TASKS = {n.split("-")[0]: n for n in PINS}


@cache
def sample(task):
    archive = ROOT / TASKS[task]
    if sha256(archive.read_bytes()).hexdigest() != PINS[archive.name]:
        raise ValueError("wheel drift")
    candidates = []
    with ZipFile(archive) as z:
        for path in sorted(z.namelist()):
            if not path.endswith(".py"):
                continue
            for c in ast.walk(ast.parse(z.read(path))):
                if (
                    not isinstance(c, ast.Call)
                    or not c.keywords
                    or any(not k.arg for k in c.keywords)
                ):
                    continue
                name = ast.unparse(c.func)
                if not all(x.isidentifier() for x in name.split(".")):
                    continue
                if not all(
                    isinstance(k.value, (ast.Name, ast.Attribute, ast.Constant))
                    and len(ast.unparse(k.value)) <= 40
                    for k in c.keywords[:2]
                ):
                    continue
                if len(c.keywords) > 1 and ast.unparse(c.keywords[0].value) == ast.unparse(
                    c.keywords[1].value
                ):
                    continue
                candidates.append((path, c.lineno, c.col_offset, name))
        Random("gw12/" + task).shuffle(candidates)
        sites = candidates[:8]
        files = {p: z.read(p).decode() for p, _, _, _ in sites}
    return sites, files


def prepare(task):
    sites, files = sample(task)
    index = {
        (p, c.lineno, c.col_offset, ast.unparse(c.func)): c
        for p, text in files.items()
        for c in ast.walk(ast.parse(text))
        if isinstance(c, ast.Call)
    }
    rows = []
    edits = []
    for i, site in enumerate(sites, 1):
        path, _, _, name = site
        keywords = index[site].keywords[:2]
        labels = [kw.arg for kw in keywords]
        rows.append([i, path, name, [ast.unparse(kw.value) for kw in keywords], sorted(labels)])
        for j, kw in enumerate(keywords):
            edits.append((path, kw.lineno, kw.col_offset, kw.arg, i, j))
    broken = replace(files, edits, None)
    for p, s in broken.items():
        compile(s, p, "exec")
    return rows, edits, broken


def replace(files, edits, answers):
    buffers = {p: s.encode().splitlines(keepends=True) for p, s in files.items()}
    offsets = {}
    shifts = {}
    for p, lno, _col, name, i, j in sorted(edits):
        key = (p, lno)
        shifts[i, j] = offsets.get(key, 0)
        offsets[key] = shifts[i, j] + len(f"gw_missing_{i}_{j}".encode()) - len(name.encode())
    for p, lno, col, name, i, j in sorted(edits, reverse=True):
        slot = f"gw_missing_{i}_{j}"
        before, after = (name, slot) if answers is None else (slot, answers[i][j])
        if answers is None:
            at = col
        else:
            at = col + shifts[i, j]
        line = buffers[p][lno - 1]
        if not line[at:].startswith(before.encode()):
            raise ValueError("source drift")
        buffers[p][lno - 1] = line[:at] + after.encode() + line[at + len(before.encode()) :]

    return {p: b"".join(lines).decode() for p, lines in buffers.items()}
