"""A closed baseline learned only from labeled calibration requests."""

import re
from collections import defaultdict

from .read_tasks import EXCLUDED, STATES

PREFIX = re.compile(r"(?:Build |Run |CI #)([1-9][0-9]{0,8})\. (.+)", re.ASCII)


def signature(task):
    """Bind one build to the whole snapshot. Ignore only fixed exclusion sentences."""
    match = PREFIX.fullmatch(task.question)
    if not match or not task.rows or any(row["build"] != int(match[1]) for row in task.rows):
        return None
    core = match[2]
    for part in EXCLUDED.finditer(core):
        if part.start() == 0 and core[part.end() :].startswith(" "):
            return core[part.end() + 1 :]
        if part.end() == len(core) and core[: part.start()].endswith(" "):
            return core[: part.start() - 1]
    return core


def aliases(labeled):
    options = defaultdict(set)
    for task in labeled:
        if sig := signature(task):
            options[sig].add(task.key)
    return {sig: tuple(sorted(options[sig])) for sig in sorted(options)}


def registered(book, task):
    keys = book.get(signature(task), ())
    for part in EXCLUDED.finditer(task.question):
        if any(STATES.get(k) in part[0].split() for k in keys):
            return ()
    return keys
