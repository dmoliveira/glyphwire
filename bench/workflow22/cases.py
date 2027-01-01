"""Study 22 fixtures. Only the isolated guest runs the supplied modules."""

import ast
import json
import subprocess
from pathlib import Path

from ..checked_edits.guest import Engine
from ..upstream.patches import identity

OUT = Path("results/workflow22")
LOCAL = Path("runs/gw22")
PROJECTS = {
    "time": ("wroberts/pytimeparse", "pytimeparse/timeparse.py", "LICENSE.rst"),
    "header": ("python-hyper/h11", "h11/_util.py", "LICENSE.txt"),
    "image": ("python-pillow/Pillow", "src/PIL/_binary.py", "LICENSE"),
    "text": ("pallets/itsdangerous", "src/itsdangerous/encoding.py", "LICENSE.txt"),
}


def calls(name, *args):
    return [name + repr(x if type(x) is tuple else (x,)) for x in args]


CASES = {
    "sign": (
        "time",
        "timeparse",
        '== "-"',
        '== "+"',
        "Preserve the sign of durations.",
        calls(
            "timeparse", "-2h", "+30s", "2m", "0s", "-0.5s", "-4.1m", "-1:02", "+3d", "bad", "1h 2m"
        ),
    ),
    "bytes": (
        "header",
        "bytesify",
        's.encode("ascii")',
        's.encode("utf8")',
        "Text conversion accepts ASCII only.",
        calls("bytesify", "é", "Ω", "abc", b"ok", "汉", "a🙂", "", True, 0, None),
    ),
    "offset": (
        "image",
        "i16le",
        'unpack_from("<H", c, o)',
        'unpack_from("<H", c, 0)',
        "Unsigned 16-bit little endian reads must respect the offset.",
        calls(
            "i16le",
            (b"abc", 1),
            (b"abcd", 2),
            b"xy",
            b"a",
            (b"abcd", -2),
            (b"abcd", 4),
            (b"\0\xff\xff", 1),
            b"aa",
            (b"ab", 1),
            (b"ab", 0),
        ),
    ),
    "padding": (
        "text",
        "base64_encode",
        '.rstrip(b"=")',
        "",
        "URL-safe base64 output should omit padding.",
        calls(
            "base64_encode",
            "a",
            "xy",
            "xyz",
            b"",
            b"\xfb\xff",
            "å",
            b"a\0b\0",
            "hello",
            b"\0",
            b"abcdef",
        ),
    ),
    "minutes": (
        "time",
        "_interpret_as_minutes",
        'sval.count(":") == 1',
        'sval.count(":") == 2',
        "With minute granularity interpret two clock fields as hours and minutes.",
        calls(
            "timeparse",
            ("1:30", "minutes"),
            ("0:45", "minutes"),
            "1:23",
            ("2h", "minutes"),
            ("3:04", "minutes"),
            ("2:00", "minutes"),
            ("12:13:14", "minutes"),
            ("1:02.5", "minutes"),
            ("-1:12", "minutes"),
            "1m",
        ),
    ),
    "groups": (
        "header",
        "validate",
        "return match.groupdict()",
        "return {}",
        "Successful matches should return all named captures.",
        [
            f"validate(re.compile({p!r}),{x!r})"
            for p, x in [
                (b"(?P<a>.)", b"x"),
                (b"(?P<b>.+)", b"xy"),
                (b".", b"a"),
                (b".", b""),
                (b"(?P<x>.)?(?P<y>.)", b"1"),
                (b"(?P<x>.)(?P<y>.)", b"12"),
                (b"(?P<w>.*)", b""),
                (b"(?P<h>.)", b"zz"),
                (b"(.)", b"z"),
                (b"(?P<z>x)", b"x"),
            ]
        ],
    ),
    "endian": (
        "image",
        "o32be",
        'i.to_bytes(4, "big")',
        'i.to_bytes(4, "little")',
        "Encode four-byte unsigned output in big endian order.",
        calls("o32be", 1, 256, 0, -1, 65535, 65536, 2**32 - 1, 2**32, 0x01020304, 128),
    ),
    "encoding": (
        "text",
        "want_bytes",
        "s.encode(encoding, errors)",
        's.encode("utf-8", errors)',
        "Honor the caller's text encoding and error policy.",
        calls(
            "want_bytes",
            ("é", "latin1"),
            ("é", "ascii", "ignore"),
            "abc",
            b"ok",
            ("é", "ascii"),
            ("é", "ascii", "replace"),
            ("a", "utf-16-le"),
            ("ß", "latin1"),
            ("文", "utf8"),
            ("😀", "ascii", "ignore"),
        ),
    ),
}


def read(name):
    return json.loads((OUT / (name + ".json")).read_text())


def fetch():
    pins = {}
    for k, (repo, path, lic) in PROJECTS.items():
        d = Path("runs/workflow") / repo.split("/")[-1]

        def git(*args, d=d):
            return subprocess.check_output(["git", "-C", str(d), *args]).decode()

        revision = git("rev-parse", "HEAD").strip()
        paths = [path, lic] + (["src/itsdangerous/exc.py"] if k == "text" else [])
        files = {p: git("show", revision + ":" + p) for p in paths}
        pins[k] = dict(repo=repo, rev=revision, path=path, files=files)
        (OUT / (k + "-LICENSE.txt")).write_text(files[lic].rstrip() + "\n")
    (OUT / "pins.json").write_text(json.dumps(pins, indent=2) + "\n")


def fixture(k):
    project, fn, old, bad, _, _ = CASES[k]
    pin = read("pins")[project]
    source = pin["files"][pin["path"]]
    node = next(n for n in ast.parse(source).body if getattr(n, "name", "") == fn)
    lines = source.splitlines(keepends=True)
    segment = "".join(lines[node.lineno - 1 : node.end_lineno])
    if segment.count(old) != 1:
        raise ValueError(k)
    lines[node.lineno - 1 : node.end_lineno] = [segment.replace(old, bad)]
    return source, "".join(lines), node


def run(engine, k, source, q):
    # Use the existing guest's standard observer, with a harmless unused adapter binding.
    setup = "import re,types,sys\n"
    if CASES[k][0] == "text":
        exc = read("pins")["text"]["files"]["src/itsdangerous/exc.py"]
        setup += (
            "__package__='sample'\nsys.modules['sample']=types.ModuleType('sample')\nm=sys.modules['sample.exc']=types.ModuleType('sample.exc')\nexec("
            + repr(exc)
            + ",m.__dict__)\n"
        )
    code = (
        setup
        + "exec(compile("
        + repr(source)
        + ",'module.py','exec',dont_inherit=True))\nis_timestamp=None"
    )
    return engine.run("timestamp", code, q)


def main():
    fetch()
    engine = Engine()
    refs = {}
    for k, case in CASES.items():
        a, b, _ = fixture(k)
        q = case[-1]
        good, broken = [run(engine, k, s, q) for s in (a, b)]
        changed = [i for i, (x, y) in enumerate(zip(good, broken, strict=True)) if x != y]
        print(k, changed, flush=True)
        if changed[:2] != [0, 1] or not any(i >= 4 for i in changed) or len(set(q)) != 10:
            raise ValueError(k)
        refs[k] = dict(source=identity(b), q=q, good=good, broken=broken)
    (OUT / "reference.json").write_text(json.dumps(refs, indent=2) + "\n")


if __name__ == "__main__":
    main()
