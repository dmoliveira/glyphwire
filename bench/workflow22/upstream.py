"""Optional second opinion. Execute the four pinned upstream test files in WASI."""

import json
import subprocess
import sys
from pathlib import Path

from ..checked_edits.guest import Engine
from ..checked_edits.trial import records, require
from ..upstream.patches import identity
from .cases import CASES, OUT, fixture, read
from .prefetch import parse
from .study import patch

FILES = {
    "time": ("pytimeparse/tests/testtimeparse.py", "pytimeparse.timeparse"),
    "header": ("h11/tests/test_util.py", "h11._util"),
    "image": ("Tests/test_binary.py", "PIL._binary"),
    "text": ("tests/test_itsdangerous/test_encoding.py", "itsdangerous.encoding"),
}

# Only the two pytest features used in these files. The test source is unchanged.
SETUP = """import sys, types, contextlib
def module(name, code=''):
    package, _, attr = name.rpartition('.')
    if package and package not in sys.modules: module(package)
    m=sys.modules[name]=types.ModuleType(name)
    m.__package__=package
    if package: setattr(sys.modules[package],attr,m)
    exec(compile(code,name+'.py','exec',dont_inherit=True),m.__dict__)
    return m
pytest=module('pytest')
@contextlib.contextmanager
def raises(exc):
    box=types.SimpleNamespace()
    try: yield box
    except exc as e: box.value=e
    else: raise AssertionError('expected exception')
def params(names,values):
    def wrap(fn):
        fn.rows=[(v,) if isinstance(names,str) else v for v in values]
        return fn
    return wrap
pytest.raises=raises
pytest.mark=types.SimpleNamespace(parametrize=params)
"""
EXECUTE = """
def suite():
    results={}
    def observe_test(name,fn,*args):
        try: fn(*args)
        except Exception as e: results[name]=type(e).__name__
        else: results[name]='pass'
    if hasattr(t,'TestTimeparse'):
        for key in sorted(dir(t.TestTimeparse)):
            if key.startswith('test_'):
                case=t.TestTimeparse(key)
                observe_test(key,case.debug)
    else:
        for key,fn in sorted(vars(t).items()):
            if key.startswith('test_'):
                for i,args in enumerate(getattr(fn,'rows',[()])):
                    observe_test(key+'#'+str(i),fn,*args)
    return json.dumps(results,sort_keys=True)
is_timestamp=None
"""


def fetch():
    pins = read("pins")
    files = {}
    for name, (file, _) in FILES.items():
        p = pins[name]
        root = Path("runs/workflow") / p["repo"].split("/")[-1]
        files[name] = subprocess.check_output(
            ["git", "-C", str(root), "show", p["rev"] + ":" + file]
        ).decode()
    (OUT / "upstream-tests.json").write_text(json.dumps(files, indent=2) + "\n")


def execute(engine, project, source):
    import ast

    code = SETUP
    if project == "text":
        dep = read("pins")["text"]["files"]["src/itsdangerous/exc.py"]
        code += "module('itsdangerous.exc'," + repr(dep) + ")\n"
    code += "module(" + repr(FILES[project][1]) + "," + repr(source) + ")\n"
    code += (
        "t=module("
        + repr(FILES[project][1].split(".")[0] + ".tests.test_module")
        + ","
        + repr(read("upstream-tests")[project])
        + ")\n"
    )
    result = engine.run("timestamp", code + EXECUTE, ["suite()"])[0]
    require(result[0] == "return", str(result))
    data = json.loads(ast.literal_eval(result[1]))
    require(data and all(k.startswith("test_") for k in data), "no tests")
    return data


def versions(root):
    for k, (project, *_) in CASES.items():
        a, b, _ = fixture(k)
        yield "ref/" + project, project, a
        yield "seed/" + k, project, b
    if root is not None:
        for name in ("live", "inline"):
            for row in records(root / (name + ".jsonl")):
                src = (
                    (patch(row, row["reply"]) if row["patch"] else None)
                    if name == "live"
                    else parse(row)
                )
                if src:
                    yield (
                        name + "/" + str(row["job"]) + "/" + str(row.get("attempt", 1)),
                        CASES[row["key"]][0],
                        src,
                    )


def build(root=None):
    cache = OUT / "upstream.json"
    info = read("upstream") if cache.exists() else {}
    engine = None
    for k, p, text in versions(root):
        code = p + "/" + identity(text)
        if code in info:
            continue
        if engine is None:
            engine = Engine()
        result = execute(engine, p, text)
        info[code] = result
        print(k, len(result), sum(v != "pass" for v in result.values()), flush=True)
        cache.write_text(json.dumps(info, indent=2) + "\n")


def analyze(root=OUT):
    info = read("upstream")
    used = set()
    results = {}
    for k, p, text in versions(root):
        code = p + "/" + identity(text)
        data = info[code]
        used.add(code)
        results[k] = dict(
            code=code, n=len(data), failed=[name for name, out in data.items() if out != "pass"]
        )
        require(data.keys() == info[results["ref/" + p]["code"]].keys(), "different tests")
    require(used == set(info), "unused grades")
    return results


if __name__ == "__main__":
    if sys.argv[1] == "start":
        fetch()
        build()
    elif sys.argv[1] == "finish":
        build(Path(sys.argv[2]))
    else:
        text = json.dumps(analyze(), indent=2) + "\n"
        p = OUT / "upstream-summary.json"
        if sys.argv[1] == "--check":
            require(p.read_text() == text, "upstream mismatch")
        else:
            p.write_text(text)
