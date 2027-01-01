"""Run each extracted function in a fresh CPython WASI instance with no project mount."""

import json
from time import perf_counter

from ..fallback.cases import WORK as RUNTIME
from ..fallback.prepare import install
from ..upstream.patches import dedent
from .cases import CASES, PRE, adapter, calls
from .sources import read, save

PREFIX = """from __future__ import annotations
import json, re, datetime, math
from types import SimpleNamespace as NS
"""
RUN = """
def observe(expr):
    try:
        return ["return",repr(eval(expr,globals()))]
    except Exception as exc:
        return ["raise",type(exc).__name__]
print(json.dumps([observe(expr) for expr in queries]))
"""


class Engine:
    def __init__(self, *, prepared=False):
        import wasmtime as w

        RUNTIME.mkdir(parents=True, exist_ok=True)
        if prepared:
            # Parallel grading jobs must not overwrite each other's mounted runtime.
            from zipfile import ZipFile

            from ..fallback.prepare import CHECKSUM, sha

            archive = RUNTIME / "wasi.zip"
            if sha(archive.read_bytes()) != CHECKSUM:
                raise ValueError("unexpected interpreter archive")
            with ZipFile(archive) as z:
                for item in z.infolist():
                    if not item.is_dir() and (
                        RUNTIME / "wasm" / item.filename
                    ).read_bytes() != z.read(item):
                        raise ValueError("runtime drift")
        else:
            install()
        self.w = w
        config = w.Config()
        config.consume_fuel = True
        config.parallel_compilation = False
        config.cranelift_opt_level = "none"
        self.engine = w.Engine(config)
        self.module = w.Module.from_file(self.engine, str(RUNTIME / "wasm/python.wasm"))

    def run(self, key, body, queries):
        code = "\n".join(
            (PREFIX, PRE.get(key, ""), dedent(body), adapter(key), "queries=" + repr(queries), RUN)
        )
        return self.run_code(code, queries)

    def run_code(self, code, queries):
        w = self.w
        output = bytearray()
        err = bytearray()

        def capture(buf):
            def write(b):
                buf.extend(b[: max(0, 65536 - len(buf))])
                return len(b)

            return write

        with w.Store(self.engine) as store, w.Linker(self.engine) as linker:
            store.set_fuel(6_000_000_000)
            store.set_limits(memory_size=160 << 20)
            cfg = w.WasiConfig()
            cfg.preopen_dir(str(RUNTIME / "wasm/lib"), "/lib", fs_mutable=False)
            cfg.argv = ["python", "-B", "-S", "-P", "-c", code]
            cfg.env = [("PYTHONHOME", "/"), ("PYTHONHASHSEED", "0")]
            cfg.stdout_custom = capture(output)
            cfg.stderr_custom = capture(err)
            store.set_wasi(cfg)
            linker.define_wasi()
            instance = linker.instantiate(store, self.module)
            try:
                instance.exports(store)["_start"](store)
            except (w.ExitTrap, w.Trap) as e:
                raise ValueError("guest exit", bytes(err[-420:])) from e
        try:
            rows = json.loads(output)
            if (
                type(rows) is not list
                or len(rows) != len(queries)
                or any(
                    type(x) is not list
                    or len(x) != 2
                    or x[0] not in ("return", "raise")
                    or type(x[1]) is not str
                    for x in rows
                )
            ):
                raise ValueError("shape")
        except (ValueError, UnicodeError, RecursionError) as exc:
            raise ValueError("guest result") from exc
        return rows


def main():
    engine = Engine()
    start = perf_counter()
    refs = {}
    for key, pin in read("pins").items():
        q = calls(key)
        try:
            a, b = [engine.run(key, pin[v]["body"], q) for v in ("before", "after")]
            failed = [i for i, (line, r) in enumerate(zip(a, b, strict=True)) if line != r]
            unexpected = [
                (i, r)
                for i, r in enumerate(b)
                if r[0] == "raise"
                and r[1] not in ("ValueError", "ValidationError", "Exception", "AssertionError")
            ]
            print(
                key,
                len(q),
                failed,
                a[0],
                b[0],
                unexpected,
                round(perf_counter() - start, 2),
                flush=True,
            )
            if (
                len(set(q)) != len(q)
                or failed[:1] != [0]
                or len(failed) < 2
                or failed[1] < 7
                or unexpected
            ):
                print("REVIEW", key, [(q[i], a[i], b[i]) for i in failed if i < 7], flush=True)
                continue
            refs[key] = dict(cases=q, base=a, fixed=b, changes=failed)
        except ValueError as e:
            print(key, str(e)[:500], flush=True)
    if len(refs) != len(CASES):
        raise ValueError("inadequate references")
    save("reference", refs)


if __name__ == "__main__":
    main()
