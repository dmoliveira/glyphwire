"""Exploratory name-match transfer on top-level Python standard library modules."""

import json
import platform
import sys
import sysconfig
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from ..discovery import scan
from .control import predict


def audit():
    root = Path(sysconfig.get_path("stdlib"))
    with TemporaryDirectory() as folder:
        archive = Path(folder) / "stdlib.zip"
        with ZipFile(archive, "w") as z:
            for name in sorted(sys.stdlib_module_names):
                file = root / (name + ".py")
                if file.is_file():
                    z.writestr(ZipInfo(file.name), file.read_bytes())
        digest = sha256(archive.read_bytes()).hexdigest()
        with (
            patch.object(scan, "ROOT", Path(folder)),
            patch.object(scan, "WHEELS", {archive.name: digest}),
        ):
            data = scan.wheel(archive.name)
    labels = []
    errors = []
    for r in data["records"]:
        if len(r["choices"]) < 2:
            continue
        answer = predict(r)
        if answer is not None and answer != r["truth"]:
            errors.append(dict(file=r["file"], line=r["line"], answer=answer, expected=r["truth"]))
        labels.append(answer)
    return dict(
        python=platform.python_version(),
        sha256=digest,
        counts=data["counts"],
        correct=len(labels) - labels.count(None) - len(errors),
        wrong=len(errors),
        review=labels.count(None),
        errors=errors,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
