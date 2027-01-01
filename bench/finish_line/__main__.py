"""Show the terminal patch contract on one synthetic copy of a public function."""

import argparse

from glyphwire._json import dump

from .audit import PROBES, witnesses
from .cases import BUGS, source
from .study import Workspace


def demonstrate(name, proposal):
    ws = Workspace(dict(arm="both"), (name,))
    code = ws.call("read", dict(names=name))
    s = source(name)
    if proposal is None:
        proposal = dump([[name, *s.fix]])
    grade = ws.grade(proposal)
    probes = None
    if name in PROBES and ws.changes:
        probes = witnesses(name, s.choices[ws.changes[name]][0])
    # The example requires the known exact reference. No actual files are written.
    return dict(
        issue=ws.issue,
        source=code,
        reply=proposal,
        grade=grade,
        probes=probes,
        result="verified"
        if grade["passed"] and grade["exact"] and not (probes and probes["failed"])
        else "defer",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", choices=BUGS, default="_valid_value")
    parser.add_argument("--patch", help="JSON patch, defaults to a known restoration")
    opts = parser.parse_args()
    row = demonstrate(opts.name, opts.patch)
    print(
        row["issue"],
        row["source"],
        row["reply"],
        dump(row["grade"]),
        dump(row["probes"]),
        row["result"],
        sep="\n\n",
    )


if __name__ == "__main__":
    main()
