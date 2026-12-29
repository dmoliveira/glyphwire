"""Optional. Rebuild reference packets with pinned, external tools on synthetic inputs."""

import argparse
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire import counter
from glyphwire._json import dump

from .controls import FAMILIES, SEEDS, SIZE, example, identity, original, variants

HERE = Path(__file__).resolve().with_name("references")


def pipe(args, inputs, env=None, cwd=None):
    result = subprocess.run(
        args,
        input="".join(dump(x) + "\n" for x in inputs),
        text=True,
        check=True,
        stdout=subprocess.PIPE,
        timeout=180,
        env=env,
        cwd=cwd,
    )
    lines = result.stdout.split("\n")
    if lines.pop() or len(lines) != len(inputs):
        raise ValueError("reference output was not one result per input")
    return [json.loads(line) for line in lines]


def rtk(binary, text):
    with TemporaryDirectory() as tmp:
        env = {
            "HOME": tmp,
            "XDG_DATA_HOME": tmp,
            "XDG_CONFIG_HOME": tmp,
            "TMPDIR": tmp,
            "RTK_TELEMETRY_DISABLED": "1",
            "NO_COLOR": "1",
            "PATH": os.defpath,
        }
        result = subprocess.run(
            [binary, "log"],
            cwd=tmp,
            env=env,
            timeout=20,
            input=text.encode(),
            stdout=subprocess.PIPE,
            check=True,
        )
        return result.stdout.decode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bin", type=Path, required=True, help="folder with rtk and cave-bench")
    p.add_argument("--toon", type=Path, required=True, help="official SDK dist/index.mjs")
    p.add_argument("--out", type=Path, required=True, help="new fixture directory")
    p.add_argument("--layouts", nargs="+", choices=list(FAMILIES), default=list(FAMILIES))
    args = p.parse_args()
    folder = args.bin.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    count = counter()
    for layout in args.layouts:
        families = FAMILIES[layout]
        tasks = [example(f, i, SEEDS[layout]) for i in range(SIZE) for f in families]
        cave = pipe(
            [folder / "cave-bench"], [{"text": original(t), "query": t.request} for t in tasks]
        )
        if layout in ("grids", "rowgrids"):
            toon = pipe(["node", HERE / "toon.mjs", args.toon.resolve()], [t.rows for t in tasks])
        with (args.out / f"{layout}.jsonl").open("x") as stream:
            for i, (task, external) in enumerate(zip(tasks, cave, strict=True)):
                if layout in ("grids", "rowgrids"):
                    external["toon"] = toon[i]
                else:
                    external["rtk"] = rtk(folder / "rtk", original(task))
                texts = variants(task, external, count, layout)
                print(
                    dump(
                        dict(
                            task=task.key,
                            input_sha256=identity(task),
                            detected=external["type"],
                            texts=texts,
                        )
                    ),
                    file=stream,
                )
        print(layout, len(tasks), "source packets converted")


if __name__ == "__main__":
    main()
