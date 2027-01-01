"""Pin historical bugs, the reference repair, supporting tests and upstream notices."""

import ast
import json
import subprocess
from pathlib import Path

from ..upstream.prepare import sha, snippet

OUT = Path("results/edits")
WORK = Path("runs/edits")
CASES = {
    "plural": (
        "xolox/python-humanfriendly",
        "82d2e55",
        "humanfriendly/text.py",
        "pluralize",
        ["humanfriendly/tests.py"],
        ["LICENSE.txt"],
    ),
    "tag": (
        "pypa/packaging",
        "45d1530",
        "src/packaging/tags.py",
        "_mac_binary_formats",
        ["tests/test_tags.py"],
        ["LICENSE", "LICENSE.APACHE", "LICENSE.BSD"],
    ),
    "hour": (
        "dateutil/dateutil",
        "34906dc",
        "dateutil/parser/isoparser.py",
        "isoparser._parse_isotime",
        ["dateutil/test/test_isoparser.py"],
        ["LICENSE"],
    ),
    "integer": (
        "pallets/jinja",
        "2eb4542",
        "src/jinja2/filters.py",
        "do_int",
        ["tests/test_filters.py"],
        ["LICENSE.txt"],
    ),
    "argument": (
        "pallets/click",
        "762c97ee",
        "src/click/core.py",
        "Argument.make_metavar",
        ["tests/test_basic.py"],
        ["LICENSE.txt"],
    ),
    "digits": (
        "tqdm/tqdm",
        "b38a922",
        "tqdm/std.py",
        "tqdm.format_num",
        ["tests/tests_tqdm.py"],
        ["LICENCE"],
    ),
    "stamp": (
        "hynek/structlog",
        "c44431c",
        "src/structlog/processors.py",
        "MaybeTimeStamper.__call__",
        ["tests/processors/test_renderers.py"],
        ["COPYRIGHT", "LICENSE-APACHE", "LICENSE-MIT", "NOTICE"],
    ),
    "variant": (
        "python-babel/babel",
        "8bbaa65",
        "babel/core.py",
        "parse_locale",
        ["tests/test_core.py"],
        ["LICENSE"],
    ),
    "boolean": (
        "python-markdown/markdown",
        "ed661f7",
        "markdown/util.py",
        "parseBoolValue",
        ["tests/test_apis.py"],
        ["LICENSE.md"],
    ),
    "url": (
        "pallets/werkzeug",
        "594452f6",
        "src/werkzeug/routing/converters.py",
        "FloatConverter.to_url",
        ["tests/test_routing.py"],
        ["LICENSE.txt"],
    ),
    "year": (
        "arrow-py/arrow",
        "1babb37",
        "arrow/util.py",
        "iso_to_gregorian",
        ["tests/factory_tests.py"],
        ["LICENSE"],
    ),
    "length": (
        "life4/textdistance",
        "2e2d074",
        "textdistance/algorithms/base.py",
        "Base.normalized_distance",
        ["tests/test_common.py"],
        ["LICENSE"],
    ),
    "summary": (
        "pallets/click",
        "17a82fc9",
        "src/click/utils.py",
        "make_default_short_help",
        ["tests/test_basic.py"],
        ["LICENSE.rst"],
    ),
    "duration": (
        "dateutil/dateutil",
        "7cab191",
        "dateutil/relativedelta.py",
        "relativedelta.__eq__",
        ["dateutil/test/test.py"],
        ["LICENSE"],
    ),
    "column": (
        "python-excel/xlrd",
        "af1ef24",
        "xlrd/xlsx.py",
        "cell_name_to_rowx_colx",
        ["tests/test_lower_case_cellnames.xlsx", "tests/test_open_workbook.py"],
        ["LICENSE"],
    ),
    "level": (
        "hynek/structlog",
        "0b7da28",
        "src/structlog/_log_levels.py",
        "add_log_level",
        ["tests/test_stdlib.py"],
        ["COPYRIGHT", "LICENSE-APACHE", "LICENSE-MIT", "NOTICE"],
    ),
    "entity": (
        "python-markdown/markdown",
        "071c4f1",
        "markdown/extensions/codehilite.py",
        "HiliteTreeprocessor.code_unescape",
        ["tests/test_syntax/extensions/test_code_hilite.py"],
        ["LICENSE.md"],
    ),
    "grouping": (
        "xolox/python-humanfriendly",
        "6f3d980",
        "humanfriendly/__init__.py",
        "format_number",
        ["humanfriendly/tests.py"],
        ["LICENSE.txt"],
    ),
    "timestamp": (
        "arrow-py/arrow",
        "130ff68",
        "arrow/util.py",
        "is_timestamp",
        ["tests/factory_tests.py"],
        ["LICENSE"],
    ),
    "config": (
        "pytest-dev/iniconfig",
        "625bed8",
        "iniconfig.py",
        "IniConfig._parseline",
        ["test_iniconfig.py"],
        ["LICENSE"],
    ),
    "fraction": (
        "python-babel/babel",
        "d02d6a8",
        "babel/dates.py",
        "DateTimeFormat.format_frac_seconds",
        ["tests/test_date_time_format.py"],
        ["LICENSE"],
    ),
    "name": (
        "pallets/jinja",
        "f15452f",
        "src/jinja2/utils.py",
        "object_type_repr",
        ["tests/test_api.py"],
        ["LICENSE.rst"],
    ),
    "option": (
        "pallets/click",
        "0c1f7f09",
        "src/click/types.py",
        "BoolParamType.convert",
        ["tests/test_options.py"],
        ["LICENSE.rst"],
    ),
    "logging": (
        "hynek/structlog",
        "b16e08f",
        "src/structlog/stdlib.py",
        "render_to_log_kwargs",
        ["tests/test_stdlib.py"],
        ["COPYRIGHT", "LICENSE-APACHE", "LICENSE-MIT", "NOTICE"],
    ),
}


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def save(name, obj):
    path = OUT / (name + ".json")
    if path.exists() and read(name) != obj:
        raise ValueError("changed " + name)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def pin(key, known):
    slug, short, f, sy, tests, licenses = CASES[key]
    folder = WORK / "repos" / slug.split("/")[-1]

    def git(*args):
        return subprocess.check_output(["git", "-C", folder, *args])

    if not folder.exists():
        folder.mkdir(parents=True)
        git("init", "--bare", "--quiet")
        git("remote", "add", "origin", f"https://github.com/{slug}.git")
    if known and subprocess.call(
        ["git", "-C", folder, "cat-file", "-e", known["parent"]], stderr=subprocess.DEVNULL
    ):
        git("fetch", "--quiet", "--depth=2", "origin", known["fix"])
    fix = git("rev-parse", known["fix"] if known else short).decode().strip()
    if not fix.startswith(short):
        raise ValueError(short)
    parent = git("rev-parse", fix + "^").decode().strip()
    texts = [git("show", rev + ":" + f) for rev in (parent, fix)]
    before, after = [snippet(t.decode(), sy) for t in texts]
    if ast.dump(ast.parse(before["body"].lstrip())) == ast.dump(ast.parse(after["body"].lstrip())):
        raise ValueError("unchanged")
    notices = {}
    for rev in (parent, fix):
        for name in licenses:
            raw = git("show", rev + ":" + name)
            data = raw.decode().replace("\r", "").strip()
            text = "\n".join(line.rstrip() for line in data.splitlines()) + "\n"
            target = "licenses/" + folder.name + "-" + sha(raw)[:12] + ".txt"
            notices[rev + "/" + name] = {
                "path": target,
                "sha256": sha(raw),
                "published": sha(text.encode()),
            }
            (OUT / target).write_text(text)
    return dict(
        slug=slug,
        source=f,
        symbol=sy,
        parent=parent,
        fix=fix,
        tests={n: sha(git("show", fix + ":" + n)) for n in tests},
        original=sha(texts[0]),
        corrected=sha(texts[1]),
        before=before,
        after=after,
        notices=notices,
    )


def main():
    (OUT / "licenses").mkdir(parents=True, exist_ok=True)
    old = read("pins") if (OUT / "pins.json").is_file() else {}
    table = {}
    for k in CASES:
        try:
            table[k] = pin(k, old.get(k))
            print(k, len(table[k]["before"]["body"]), flush=True)
        except (ValueError, SyntaxError, subprocess.SubprocessError) as e:
            print(k, str(e)[:220], flush=True)
    if len(table) != len(CASES):
        raise ValueError("missing cases")
    save("pins", table)


if __name__ == "__main__":
    main()
