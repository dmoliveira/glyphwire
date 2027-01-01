"""Execute selected expressions in a new CPython/WASI instance with read-only imports."""

import json
from time import perf_counter

from ..upstream.prepare import sha
from .cases import IMPORTS, TASKS, WORK

RUN = """import sys,json
sys.path[:0]=['/src','/deps']
{imports}
def observe(expr):
    try:
        result=eval(expr,globals())
        return ['return',repr(result)]
    except Exception as err:
        return ['raise',type(err).__name__]
print(json.dumps([observe(q) for q in {cases}]))
"""


def validate(root, expected):
    found = {}
    for f in root.rglob("*"):
        if f.is_symlink():
            raise ValueError("symlink")
        if f.is_file():
            found[f.relative_to(root).as_posix()] = sha(f.read_bytes())
    if found != expected:
        raise ValueError("wrong source tree")


class Engine:
    def __init__(self):
        import wasmtime as w

        dependency = WORK / "deps" / "typing_extensions.py"
        if (
            sha(dependency.read_bytes())
            != "433d11d170d3a24d2eb065ebc1bfe848cea7e3d7ce68567ab52bea2d4c2f7ed8"
        ):
            raise ValueError("typing extensions pin")
        self.w = w
        cfg = w.Config()
        cfg.consume_fuel = True
        cfg.cranelift_opt_level = "none"
        cfg.parallel_compilation = False
        self.engine = w.Engine(cfg)
        self.module = w.Module.from_file(self.engine, str(WORK / "wasm/python.wasm"))

    def run(self, root, key, expressions):
        w = self.w
        output = bytearray()
        errors = bytearray()

        def capture(target):
            def write(data):
                target.extend(data[: max(0, 65536 - len(target))])
                return len(data)

            return write

        code = RUN.format(imports=IMPORTS[TASKS[key]["repo"]], cases=repr(expressions))
        with w.Store(self.engine) as store, w.Linker(self.engine) as linker:
            store.set_fuel(40_000_000_000)
            store.set_limits(memory_size=192 << 20)
            cfg = w.WasiConfig()
            cfg.preopen_dir(str(WORK / "wasm/lib"), "/lib", fs_mutable=False)
            cfg.preopen_dir(str(WORK / "deps"), "/deps", fs_mutable=False)
            cfg.preopen_dir(str(root), "/src", fs_mutable=False)
            cfg.argv = ["python", "-B", "-S", "-P", "-c", code]
            cfg.env = [("PYTHONHOME", "/"), ("PYTHONHASHSEED", "0")]
            cfg.stdout_custom = capture(output)
            cfg.stderr_custom = capture(errors)
            store.set_wasi(cfg)
            linker.define_wasi()
            instance = linker.instantiate(store, self.module)
            try:
                instance.exports(store)["_start"](store)
            except (w.ExitTrap, w.Trap) as exc:
                raise ValueError("guest execution", bytes(errors[-600:])) from exc
        try:
            rows = json.loads(output)
            if (
                type(rows) is not list
                or len(rows) != len(expressions)
                or any(
                    type(r) is not list
                    or len(r) != 2
                    or r[0] not in ("return", "raise")
                    or type(r[1]) is not str
                    for r in rows
                )
            ):
                raise ValueError("bad rows")
        except (ValueError, UnicodeError):
            raise ValueError("invalid guest output") from None
        return rows


def cases(key):
    t = TASKS[key]
    return [t["example"], *t["controls"], *t["hidden"]]


def preflight():
    from .cases import OUT, read

    start = perf_counter()
    engine = Engine()
    results = {}
    pins = read("pins")
    for k, t in TASKS.items():
        try:
            exprs = cases(k)
            if len(set(exprs)) != len(exprs):
                raise ValueError("duplicate cases")
            stop = 1 + len(t["controls"])
            values = []
            for label in ("base", "fixed"):
                root = WORK / label / k
                validate(root, pins[k][label])
                values.append(engine.run(root, k, exprs))
            base, ref = values
            failed = [i for i, (b, f) in enumerate(zip(base, ref, strict=True)) if b != f]
            print(k, round(perf_counter() - start, 2), failed, base[0], ref[0], flush=True)
            if 0 not in failed or any(i < stop for i in failed[1:]) or len(failed) < 2:
                print(k, exprs, base, ref, flush=True)
                raise ValueError("insufficient evidence")
            results[k] = dict(base=base, fixed=ref, failed=failed)
        except ValueError as e:
            print("ERROR", k, str(e)[:700], flush=True)
    if len(results) != len(TASKS):
        raise ValueError("invalid fixtures")
    path = OUT / "preflight.json"
    if path.exists() and read("preflight") != results:
        raise ValueError("reference drift")
    path.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    preflight()
