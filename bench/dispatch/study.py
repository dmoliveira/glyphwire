"""Hold out four upstream callers. Cross both context policies in each repeat."""

import json
import sys
from functools import cache
from hashlib import sha256
from pathlib import Path
from random import Random
from zipfile import ZipFile

from ..focused.study import MODELS, Project, main

ROOT = Path("runs/dispatch")
PINS = json.loads(Path(__file__).with_name("pins.json").read_text())
PACKAGES = {
    "typer": "typer",
    "pydantic": "pydantic/_internal",
    "pytest": "_pytest/config",
    "huggingface_hub": "huggingface_hub/serialization",
}
TASKS = {
    "setup": [("pytest/__init__.py", 1239)],
    "completion": [("typer/completion.py", 59)],
    "hints": [("pydantic/_decorators.py", 795)],
    "shards": [("huggingface_hub/_tensorflow.py", 62)],
}
ARMS = ("auto", "keys")
POLICY = dict(zip(MODELS, ARMS, strict=True))


@cache
def snapshot():
    files = {}
    for filename, checksum in PINS.items():
        wheel = ROOT / filename
        if sha256(wheel.read_bytes()).hexdigest() != checksum:
            raise ValueError("wheel digest")
        package = filename.split("-")[0]
        with ZipFile(wheel) as z:
            for path in z.namelist():
                directory, _, base = path.rpartition("/")
                if directory == PACKAGES[package] and base.endswith(".py"):
                    files[f"{package}/{base}"] = z.read(path).decode()
    return files


def project(task, arm):
    return Project(task, arm, tasks=TASKS, files=snapshot())


def schedule():
    tasks = list(TASKS)
    Random(731).shuffle(tasks)
    for rep in range(2):
        for i, task in enumerate(tasks):
            for model in MODELS[:: 1 if (i + rep) % 2 else -1]:
                order = ARMS if (i + rep + MODELS.index(model)) % 2 else ARMS[::-1]
                for pos, arm in enumerate(order):
                    yield dict(task=task, model=model, arm=arm, pos=pos, rep=rep)


if __name__ == "__main__":
    main(Path(sys.argv[1]), schedule, project)
