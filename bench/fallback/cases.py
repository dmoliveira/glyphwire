"""New historical repairs. The trigger and held-out inputs have separate roles."""

import json
from pathlib import Path

OUT = Path("results/fallback")
WORK = Path("runs/fallback")
# Repository, package prefix and license name.
SITES = {
    "dash": ("dgilland/pydash", "src/pydash", "LICENSE.rst"),
    "semver": ("python-semver/python-semver", "src/semver", "LICENSE.txt"),
    "query": ("jmespath/jmespath.py", "jmespath", "LICENSE.txt"),
    "seq": ("Suor/funcy", "funcy", "LICENSE"),
    "case": ("WoLpH/python-utils", "python_utils", "LICENSE"),
    "cells": ("jquast/wcwidth", "wcwidth", "LICENSE"),
}


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def task(repo, fix, file, symbol, tests, issue, example, controls, hidden):
    return dict(
        repo=repo,
        fix=fix,
        file=file,
        symbol=symbol,
        tests=tests,
        issue=issue,
        example=example,
        controls=controls,
        hidden=hidden,
    )


# These expressions run only in the guest. The first is the public reproducer.
# Controls include ordinary behavior present before the fix. Held-out rows adapt
# maintainer regression examples to the package's Python API.
IMPORTS = {
    "dash": "import pydash as p, re\nfrom decimal import Decimal",
    "semver": "from semver import Version\nv=Version.parse",
    "seq": "from funcy import lpartition, lchunks",
    "case": "from python_utils.formatters import camel_to_underscore as snake",
    "cells": "from wcwidth import clip",
    "query": "from jmespath.functions import Functions\nnumber=Functions()._func_to_number",
}

TASKS = {
    "intersection": task(
        "dash",
        "6ec5b83",
        "arrays.py",
        "intersection",
        "tests/test_arrays.py",
        "The last argument is an iterable even when it is a string or a mapping. Keep distinct results in first-array order.",
        "p.intersection(['x','y','z'], 'yx')",
        [
            "p.intersection([1,1,2,2],[1,1,2,2])",
            "p.intersection([1,2,3])",
            "p.intersection([1,2,3],[4])",
        ],
        ["p.intersection(['a','b','c'],'bcd')", "p.intersection(['a','b','c'],{'b':1,'d':2})"],
    ),
    "slice": task(
        "semver",
        "011d37a",
        "version.py",
        "Version.__getitem__",
        "tests/test_index.py",
        "Indexing a version must raise IndexError if a selected version part is undefined. Preserve slice steps and ordinary clamping.",
        "v('4.1.7')[1:4]",
        ["v('1.2.3-rc.0')[0:4]", "v('1.2.3')[0:2]", "v('3.2.1')[1]", "v('3.2.1')[-1]"],
        [
            "v('1.2.3')[0:4]",
            "v('1.2.3')[0:10]",
            "v('1.2.3')[0:4:2]",
            "v('1.2.3')[0:5:2]",
            "v('1.2.3')[4:0:-2]",
            "v('1.2.3-rc.0')[0:5]",
            "v('1.2.3-rc.0+build.0')[0:10]",
        ],
    ),
    "stride": task(
        "seq",
        "848dd6d",
        "seqs.py",
        "_cut_iter",
        "tests/test_seqs.py",
        "When step exceeds n, iterator windows should skip the gap. Preserve overlapping windows and the drop_tail distinction. take(k,it) consumes up to k items into a list.",
        "lchunks(2,4,iter(range(9)))",
        [
            "lpartition(2,iter(range(5)))",
            "lchunks(2,iter(range(5)))",
            "lpartition(3,1,iter(range(5)))",
        ],
        ["lpartition(2,3,iter(range(10)))", "lchunks(2,3,iter(range(10)))"],
    ),
    "boundary": task(
        "dash",
        "4fb9058",
        "strings.py",
        "replace",
        "tests/test_strings.py",
        "A substitution anchored at the start or end can run twice at the same boundary. Limit anchored replacements to at most one. Preserve other count behavior.",
        r"p.replace_end('hi  ',re.compile(r' *'),'#')",
        [
            r"p.replace_start('/a/','/',chr(92))",
            r"p.replace('ab','(a)(b)',r'\2\1',escape=False)",
            "p.replace('aa','a','b')",
        ],
        [
            r"p.replace_end('hello   ',re.compile(r'\s*'),'!')",
            r"p.replace_end('hello',re.compile(r'\s*'),'!')",
            "p.replace_start('hello',r'(?=hello)|hello','!',escape=False)",
            *[
                r"p.replace('42',re.compile(r'\d*'),'!'" + s + ")"
                for s in (",from_end=True,count=2", ",from_end=True,count=-1", "")
            ],
        ],
    ),
    "sigma": task(
        "case",
        "05b9442",
        "formatters.py",
        "camel_to_underscore",
        "_python_utils_tests/test_formatters.py",
        "Unicode lowercase conversion loses context at the end of a Greek word. Preserve acronym and underscore boundaries.",
        "snake('ΚΟΣ')",
        ["snake('GetURLs')", "snake('IDsAndNames')", "snake('IPsec')", "snake('Spam_And_bacon')"],
        [f"snake({s!r})" for s in ("ΟΣ", "ΟΔΟΣ", "ΟΣValue", "ΟΣ_Σ", "ΣΟΣ", "Σ", "ΟΣΑ", "İValue")],
    ),
    "build": task(
        "semver",
        "ea2524a",
        "version.py",
        "Version.bump_build",
        "tests/test_bump_build_digitless.py",
        "Bumping build metadata with no digits should append '.0' if the existing increment helper leaves the label unchanged. Preserve ordinary bumps and prereleases.",
        "str(v('4.2.0+nightly').bump_build())",
        [
            "str(v('3.4.5-rc.1+build.1').bump_build())",
            "str(v('3.4.5').bump_build('ci'))",
            "str(v('3.4.5+abc.0').bump_build())",
        ],
        [
            "str(v('1.2.3+alpha').bump_build())",
            "str(v('1.2.3+exp.sha').bump_build())",
            "str(v('1.2.3+build.9').bump_build())",
            "str(v('1.2.3+alpha.1').bump_build())",
            "str(v('1.2.3+alpha').bump_build().bump_build())",
            "str(v('1.2.3').bump_build('b'))",
        ],
    ),
    "rounding": task(
        "dash",
        "dd0a72a",
        "numerical.py",
        "rounder",
        "tests/test_numerical.py",
        "At negative integer precision float scaling causes exact multiples to round to a different value. Fix floor, ceil and round. Preserve float results and support lists and Decimal.",
        "p.ceil(300000,-5)",
        [
            "p.floor(0.29,2)",
            "p.round_(2.5,0)",
            "p.ceil(Decimal('10001'),-2)",
            "p.floor(Decimal('-10001'),-2)",
        ],
        [
            f"p.{fn}({val},{d})"
            for fn, val, d in (
                ("ceil", 600000, -5),
                ("ceil", 600001, -5),
                ("ceil", -600000, -5),
                ("ceil", [600000, 600001], -5),
                ("floor", 10**11, -11),
                ("floor", 2 * 10**11, -11),
                ("floor", 699999, -5),
                ("floor", -(10**11), -11),
                ("round_", 100000, -5),
                ("round_", -100000, -5),
                ("round_", 100000.0, -5),
                ("round_", 250000, -5),
            )
        ],
    ),
    "exponent": task(
        "query",
        "a89505b",
        "functions.py",
        "Functions._func_to_number",
        "tests/compliance/functions.json",
        "The numeric conversion function should accept scientific notation without a decimal point. Preserve integer conversion and invalid inputs.",
        "number('2E-4')",
        ["number('4')", "number('notanumber')", "number(False)", "number(None)", "number('1.4')"],
        ["number('1e21')"],
    ),
    "clip": task(
        "cells",
        "36d0c36",
        "_clip.py",
        "_clip_simple",
        "tests/test_clip.py",
        "In the simple clipping path with tabsize=0, a tab takes zero columns. Keep the tab only when its current column lies inside the half-open window. Preserve normal expansion.",
        r"clip('ab\txyz',3,5,tabsize=0,overtyping=False)",
        [
            r"clip('a\tb',0,5,tabsize=0,overtyping=False)",
            r"clip('a\tb',0,4,tabsize=8,overtyping=False)",
            r"clip('中\tb',0,10,tabsize=4,overtyping=False)",
        ],
        [
            f"clip({s!r},{a},{b},tabsize=0,overtyping=False)"
            for s, a, b in [
                ("a\tb", 2, 10),
                ("ab\tc", 0, 2),
                ("\txyz", 1, 3),
                ("hello\tworld", 0, 5),
                ("hello\tworld", 5, 8),
            ]
        ],
    ),
    "truncate": task(
        "dash",
        "071add9",
        "strings.py",
        "truncate",
        "tests/test_strings.py",
        "A regex separator must keep its original lookahead and end-anchor context when finding the last separator before the truncation boundary. Keep the length limit.",
        r"p.truncate('red sun sky',7,separator=re.compile(r'\s(?=\w)'))",
        [
            r"p.truncate('one two three',10,separator=re.compile(r'(?<=\w)\s+'))",
            "p.truncate('abcdefgh',2)",
            "p.truncate('one two three',9,separator=' ')",
        ],
        [
            r"p.truncate('foo bar baz',7,separator=re.compile(r'\s(?=\w)'))",
            r"p.truncate('foo bar baz',8,separator=re.compile(r'\w+$'))",
        ],
    ),
    "order": task(
        "semver",
        "bcd151f",
        "version.py",
        "Version.next_version",
        "tests/test_issue484.py",
        "Switching prerelease families can produce an older version. Ensure the result advances in SemVer order. Keep the base if the new candidate already sorts higher. Preserve same-family bumps.",
        "str(v('2.0.9-rc.5').next_version('prerelease','beta'))",
        [
            "str(v('1.2.3-rc3').next_version('prerelease','rc'))",
            "str(v('1.2.3-rc.3').next_version('prerelease','rc'))",
            "str(v('3.7.1').next_version('minor'))",
        ],
        [
            f"str(v('1.2.3-{s}').next_version('prerelease','{t}'))"
            for s, t in [
                ("rc.1", "alpha"),
                ("beta.3", "alpha"),
                ("rc.1+build.7", "dev"),
                ("rc3", "alpha"),
                ("rc.1", "2"),
                ("alpha.4", "rc"),
            ]
        ],
    ),
    "root": task(
        "dash",
        "719f709",
        "strings.py",
        "delimitedpathjoin",
        "tests/test_strings.py",
        "When each nonempty path is just the root delimiter, joining should yield one root. Preserve leading and trailing delimiters for ordinary paths. The URL helper uses this function.",
        "p.url('/','/','/','/')",
        ["p.url('/foo','baz#bar',a=[1,2],b='two')", "p.url('/a','b/')", "p.url('/')"],
        [
            "p.url(" + args + s + ")"
            for args in ("'/','/'", "'/','','/'", "'/','/','/'", "'/',['/']")
            for s in ("", ",a=1")
        ],
    ),
}
