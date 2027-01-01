"""Post hoc only. Would a strict single-array output boundary have helped?"""

import json
import sys
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from glyphwire._json import dump

from ..fallback.ledger import require
from . import joint


def replay(root, run=False):
    checks = joint.fixtures(root)["checks"]
    path = root / "diagnostic.json"
    stored = [] if run else json.loads(path.read_text())
    engine = joint.Engine() if run else None
    evidence = []
    for name in ("joint", "bundle"):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            copyfile(root / "joint-fixtures.json", folder / "joint-fixtures.json")
            records = joint.logs(root, name)
            (i,) = [i for i, (_, patch) in enumerate(joint.proposals(root, name)) if not patch]
            r = records[i]
            _, end = json.JSONDecoder().raw_decode(r["reply"])
            tail = r["reply"][end:]
            require(tail in ("\\", "]"), "not the observed single trailing character")
            r["reply"] = r["reply"][:end]
            (folder / (name + ".jsonl")).write_text("".join(dump(x) + "\n" for x in records))
            _, edits = list(joint.proposals(folder, name))[i]
            require(len(edits) == 2, "still invalid")
            obs = (
                joint.run(engine, edits, joint.KEYS)
                if engine
                else stored[len(evidence)]["observed"]
            )
            failed = [
                j for j, (x, y) in enumerate(zip(obs, checks[r["task"]], strict=True)) if x != y
            ]
            evidence.append(
                dict(
                    arm=r["arm"],
                    model=r["model"],
                    task=r["task"],
                    suffix=tail,
                    observed=obs,
                    failed=failed,
                )
            )
            print(r["arm"], r["model"], failed, flush=True)
    if run:
        path.write_text(json.dumps(evidence, indent=2) + "\n")
    else:
        require(stored == evidence, "diagnostic drift")


if __name__ == "__main__":
    replay(Path(sys.argv[1]), "--execute" in sys.argv)
