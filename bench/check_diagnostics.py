"""Check live Ruff, both reversible tables and the separate direct lookup without inference."""

from examples.ruff_lookup import locate
from glyphwire import counter

from .delivery import require
from .diagnostics import cases
from .diagnostics_run import executable, verify
from .diagnostics_tool import lint


def main():
    ruff = executable()
    verify(ruff, counter())
    tasks = cases()
    for task in tasks:
        report = lint(ruff, task.source, "raw")
        require(locate(report, task.name) == task.target, "unexpected result for " + task.key)
    print(f"All {len(tasks)} source files and one preflight matched Ruff and both table formats.")
    print(f"Direct lookup verified {len(tasks)} exact-name questions, zero model calls.")


if __name__ == "__main__":
    main()
