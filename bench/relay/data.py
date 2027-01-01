"""Fixed inventory and twelve diagnostic tasks from the public CI archive."""

from dataclasses import dataclass
from functools import cache
from hashlib import sha256
from pathlib import Path

from glyphwire._json import load

OUT = Path("results/relay")
MENU = ("success", "failure", "cancelled", "skipped")
FILES = {
    "attempts": "479349a2ba1356b0681e045185ffb74820768afd7e099ff371d8f31ac0f332ef",
    "transfer-attempts": "3d02a40ed70743d92f9a8da32c90e7f3ef8f34e94fc6c76c594a3a811b8c1e07",
    "list-attempts": "a1441a424ec0d3135d318a3a40e66f0a0379fa794f0ad179ac7eb2b3c9ab5ca1",
}
TARGETS = (
    (1, 15, "failure"),
    (2, 0, "failure"),
    (3, 12, "cancelled"),
    (1, 52, "failure"),
    (3, 32, "skipped"),
    (2, 52, "success"),
    (1, 43, "failure"),
    (1, 30, "success"),
    (3, 15, "failure"),
    (2, 26, "skipped"),
    (3, 41, "cancelled"),
    (1, 53, "failure"),
)


@dataclass(frozen=True)
class Page:
    stream: int
    index: int
    repo: str
    run: int
    ids: tuple[int, ...]
    labels: tuple[str, ...]

    @property
    def key(self):
        return f"{self.stream}-{self.index}"

    def answer(self, label):
        return [i for i, s in enumerate(self.labels, 1) if s == label]


@cache
def archives():
    groups = {}
    ids = set()
    for stream, (filename, digest) in enumerate(FILES.items(), 1):
        raw = Path("results/accuracy", filename + ".jsonl").read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("archive drift")
        pages = []
        for i, line in enumerate(raw.decode().splitlines()):
            row = load(line)
            response = row["response"]
            jobs = response["jobs"]
            if len(jobs) != response["total_count"]:
                raise ValueError("incomplete")
            for job in jobs:
                if (
                    job["id"] in ids
                    or job["status"] != "completed"
                    or job["conclusion"] not in MENU
                    or (job["run_id"], job["run_attempt"]) != (row["run"], row["attempt"])
                ):
                    raise ValueError("job drift")
                ids.add(job["id"])
            pages.append(
                Page(
                    stream,
                    i,
                    row["repo"],
                    row["run"],
                    tuple(j["id"] for j in jobs),
                    tuple(j["conclusion"] for j in jobs),
                )
            )
        groups[stream] = tuple(pages)
    return groups


def tasks():
    return [(archives()[s][i], target) for s, i, target in TARGETS]
