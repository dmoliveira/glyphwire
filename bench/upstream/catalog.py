"""Historical one-function repairs. Full revisions and input hashes live in pins.json."""

import json
from pathlib import Path

OUT = Path("results/upstream")
WORK = Path("runs/upstream")
SITES = {
    "toolz": ("pytoolz/toolz", "toolz", "LICENSE.txt"),
    "boltons": ("mahmoud/boltons", "boltons", "LICENSE"),
    "inflection": ("jpvanhal/inflection", "inflection", "LICENSE"),
    "humanize": ("python-humanize/humanize", "src/humanize", "LICENCE"),
    "more-itertools": ("more-itertools/more-itertools", "more_itertools", "LICENSE"),
}
# Project, fix, source, function, test path and pytest -k selection.
TASKS = {
    "empty": (
        "toolz",
        "d2eba03",
        "itertoolz.py",
        "interpose",
        "toolz/tests/test_itertoolz.py",
        "interpose",
    ),
    "width": (
        "boltons",
        "c1c25da",
        "mathutils.py",
        "Bits.__init__",
        "tests/test_mathutils.py",
        "bits",
    ),
    "camel": ("inflection", "f065930", "__init__.py", "camelize", "test_inflection.py", "camelize"),
    "unique": (
        "more-itertools",
        "71e070b",
        "more.py",
        "all_unique",
        "tests/test_more.py",
        "AllUniqueTests",
    ),
    "integer": ("humanize", "984526c", "number.py", "intcomma", "tests/test_number.py", "intcomma"),
    "iterator": (
        "boltons",
        "a1ea103",
        "dictutils.py",
        "OrderedMultiDict.addlist",
        "tests/test_dictutils.py",
        "addlist",
    ),
    "bucket": (
        "more-itertools",
        "67fcf64",
        "more.py",
        "bucket.__init__",
        "tests/test_more.py",
        "BucketTests",
    ),
    "separator": (
        "inflection",
        "9326e91",
        "__init__.py",
        "parameterize",
        "test_inflection.py",
        "parameterize",
    ),
    "fraction": (
        "humanize",
        "08cf2c3",
        "number.py",
        "fractional",
        "tests/test_number.py",
        "fractional",
    ),
    "padding": (
        "more-itertools",
        "af341af",
        "more.py",
        "replace",
        "tests/test_more.py",
        "ReplaceTests",
    ),
}


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())
