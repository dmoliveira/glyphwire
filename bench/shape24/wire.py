"""Re-encode identical decoded edits in all three representations."""

import json
import sys
from pathlib import Path

from glyphwire._json import dump

from .report import records
from .study import CONTROLS, OUT, compact_jobs, edits, jobs, require


def encode(grouped):
    items = [(f, n, s) for f, lines in grouped.items() for n, s in lines]
    return dict(
        array=dump([[f, lines] for f, lines in grouped.items()]),
        object=dump(dict(edits=[dict(f=f, n=n, s=s) for f, n, s in items])),
        compact=dump(dict(e=[f"{f}{n}|{s}" for f, n, s in items])),
    )


def measure(root):
    import tiktoken

    replies = records(root)
    summary = {"version": tiktoken.__version__}
    for name in ("cl100k_base", "o200k_base"):
        codec = tiktoken.get_encoding(name)

        def size(text, codec=codec):
            return len(codec.encode_ordinary(text))

        info = {}
        for key, shared in [("batch", False), ("joint", True)]:
            ids = "ABC" if shared else "AB"
            totals = dict(array=0, object=0, compact=0)
            included = 0
            for r in replies:
                if (r["task"] in CONTROLS) != shared or r["status"] in ("json", "shape"):
                    continue
                grouped = edits(r["reply"], r["arm"], ids)
                forms = encode(grouped)
                for fmt, text in forms.items():
                    require(edits(text, fmt, ids) == grouped, "round trip")
                    totals[fmt] += size(text)
                included += 1
            specs = {
                m["arm"]: spec
                for m, _, _, _, spec in [*jobs(0), *compact_jobs(0)]
                if (m["task"] in CONTROLS) == shared and spec
            }
            info[key] = dict(
                n=included,
                tokens=totals,
                schema_tokens={k: size(dump(v)) for k, v in specs.items()},
                schema_bytes={k: len(dump(v).encode()) for k, v in specs.items()},
            )
        summary[name] = info
    return summary


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "--check" else OUT
    result = measure(root)
    path = root / "wire.json"
    if "--check" in sys.argv:
        require(json.loads(path.read_text()) == result, "wire drift")
    else:
        path.write_text(json.dumps(result, indent=2) + "\n")
