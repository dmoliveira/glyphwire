"""Read only the labeled text files in the pinned MSRBot study archive."""

import hashlib
import re
import urllib.request
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

URL = "https://zenodo.org/records/11121853/files/datasets.zip"
SHA256 = "b5f046450c31021ab9c1bacde6152338b03f3c4e0d7dc886e6ae9fc40c0ddb34"
PARTS = {
    "train": "repository/oracle/train.yml",
    "test": "repository/oracle/test.yml",
    "ubuntu": "ubuntu/oracle/test_data.yml",
    "stackoverflow": "sof/oracle/oracle.yml",
}
ANNOTATION = re.compile(r"\[([^\[\]]+)\]+(?:\([^()]*\)|\{[^{}]*\})")


def read_archive(path):
    if path is not None:
        data = Path(path).read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=60) as stream:
            data = stream.read(500_001)
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("expected the pinned datasets.zip file from Zenodo")
    return data


def labels(data, part):
    # This is the fixed line layout used by the data authors. Never load arbitrary YAML.
    filename = "datasets/" + PARTS[part]
    with ZipFile(BytesIO(data)) as z:
        lines = z.read(filename).decode("utf-8-sig").splitlines()
    current = None
    examples = []
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.strip() in (
            'version: "2.0"',
            "version: '2.0'",
            "nlu:",
            "examples: |",
        ):
            continue
        if line.startswith("- "):
            if line.startswith("- intent: "):
                current = line.split(": ", 1)[1].strip()
            elif line.startswith(("- regex: ", "- synonym: ", "- lookup: ")):
                current = None
            else:
                raise ValueError(f"unknown {part} heading on line {n}")
        elif line.startswith("    - "):
            if current:
                raw = line[6:].strip()
                plain = ANNOTATION.sub(r"\1", raw)
                if not plain:
                    raise ValueError(f"empty {part} example on line {n}")
                examples.append((plain, current))
        else:
            raise ValueError(f"unknown {part} line format at {n}")
    if not examples:
        raise ValueError("no examples")
    return examples
