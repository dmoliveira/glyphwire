"""Package only reviewed files. No upload or tag mutation."""

import argparse
import hashlib
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

VERSION = tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]
DIST = Path("dist")


def archive(name, contents):
    dest = DIST / name
    with ZipFile(dest, "w") as stream:
        for key, data in sorted(contents.items()):
            info = ZipInfo(key)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            stream.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(dest) as stream:
        if stream.testzip() or not contents or set(stream.namelist()) != set(contents):
            raise ValueError("bad archive")
    return dest


def installers():
    texts = {"SKILL.md", "agents/openai.yaml"}
    skill = {f"glyphwire/{p}": (Path("skills/glyphwire") / p).read_bytes() for p in texts}
    license_bytes = Path("LICENSE").read_bytes()
    skillzip = archive("glyphwire-skill.zip", {**skill, "glyphwire/LICENSE": license_bytes})
    parts = {p.as_posix(): p.read_bytes() for p in Path("glyphwire").glob("*.py")}
    parts.update({f"glyphwire/skill_data/{p}": skill[f"glyphwire/{p}"] for p in texts})
    launcher = archive(
        "glyphwire.pyz",
        {
            **parts,
            "__main__.py": b"from glyphwire.cli import main\nraise SystemExit(main())\n",
            "LICENSE": license_bytes,
        },
    )
    return [launcher, skillzip]


def read_assets():
    """An offline report, downloadable tables and a small source-only example kit."""
    root = Path("docs/reads")
    links = [
        "read-results.csv",
        "read-speed.csv",
        "read-direct.csv",
        "read-git.csv",
        "read-projects.csv",
        "read-integrity.csv",
        "glyphwire-reads.pdf",
        "glyphwire-reads-linkedin.pdf",
    ]
    workbook = {
        name: (root / name).read_bytes()
        for name in ["index.html", "cover.png", "linkedin.txt", *links]
    }
    draft = DIST / "verified-reads-linkedin.txt"
    draft.write_bytes(workbook["linkedin.txt"])
    examples = {
        f"examples/{name}": (Path("examples") / name).read_bytes()
        for name in (
            "read.json",
            "read-contract.json",
            "read-delivery.json",
            "read-menu.json",
            "read-book.json",
            "read-grammar.json",
            "read-binding.json",
            "read-history.json",
            "read-ci-binding.json",
            "read-jobs.json",
            "read-jobs-binding.json",
            "ci_questions.py",
            "actions_read.py",
            "echo_reply.py",
            "reply_profile.py",
            "verified_git.py",
            "verified_reply.py",
        )
    }
    license = {"LICENSE": Path("LICENSE").read_bytes()}
    note = (
        f"Glyphwire {VERSION} | verified read examples\n\n"
        "Use Python 3.11+ with the separately installed Glyphwire wheel.\n"
        "Start with glyphwire read --demo or glyphwire read < examples/read.json.\n"
        "Run glyphwire read --bind examples/read-ci-binding.json < examples/read-history.json.\n"
        "For GitHub Actions run glyphwire read --bind examples/read-jobs-binding.json < examples/read-jobs.json.\n"
        "Keep evidence and the producer reference separate in a real system.\n"
        "Only run verified_git.py inside a trusted local repository with Git installed.\n"
        "Supply full commit IDs from the operator. Treat results as data only.\n"
        "verified_reply.py accepts uppercase single-letter IDs and STOP only.\n\n"
        f"Integration guide https://github.com/dmoliveira/glyphwire/blob/v{VERSION}/docs/reads/README.md\n"
        f"CI guide https://github.com/dmoliveira/glyphwire/blob/v{VERSION}/docs/accuracy/README.md\n"
        "Report https://dmoliveira.github.io/glyphwire/accuracy/\n"
    ).encode()
    return [
        archive("glyphwire-reads.zip", {**workbook, **license}),
        archive("glyphwire-read-examples.zip", {**examples, **license, "README.txt": note}),
        draft,
        *(root / name for name in links),
    ]


def accuracy_assets():
    """Keep the current study readable offline and give every attachment a distinct name."""
    root = Path("docs/accuracy")
    names = [
        "index.html",
        "third-party.txt",
        "cover.png",
        "job-ids.png",
        "linkedin.txt",
        "model-runs.csv",
        "timing-order.csv",
        "job-components.csv",
        "paired-changes.csv",
        "reply-errors.csv",
        "screening.csv",
        "job-replies.csv",
        "job-changes.csv",
        "language.csv",
        "intents.csv",
        "client-checks.csv",
        "jobs.csv",
        "job-lists.csv",
        "holdout.csv",
        "source-times.csv",
        "glyphwire-accuracy.pdf",
    ]
    files = {name: (root / name).read_bytes() for name in names}
    files["LICENSE"] = Path("LICENSE").read_bytes()
    draft = DIST / "glyphwire-accuracy-linkedin.txt"
    draft.write_bytes(files["linkedin.txt"])
    cover = DIST / "glyphwire-accuracy.png"
    cover.write_bytes(files["cover.png"])
    return [
        archive("glyphwire-accuracy.zip", files),
        root / "glyphwire-accuracy.pdf",
        root / "job-ids.png",
        root / "model-runs.csv",
        root / "paired-changes.csv",
        draft,
        cover,
    ]


def release(assets):
    wheel = DIST / f"glyphwire-{VERSION}-py3-none-any.whl"
    with ZipFile(wheel) as z:
        files = set(z.namelist())
        expected = {p.as_posix() for p in Path("glyphwire").glob("*.py")}
        expected.update(
            ["glyphwire/skill_data/SKILL.md", "glyphwire/skill_data/agents/openai.yaml"]
        )
        meta = f"glyphwire-{VERSION}.dist-info/"
        if {f for f in files if not f.startswith(meta)} != expected:
            raise ValueError("unexpected distribution contents")
        if z.read(meta + "licenses/LICENSE") != Path("LICENSE").read_bytes():
            raise ValueError("license mismatch")
        for name in expected:
            source = Path(name.replace("glyphwire/skill_data/", "skills/glyphwire/"))
            if z.read(name) != source.read_bytes():
                raise ValueError(f"wheel {name} out of date")
        if not z.read(meta + "METADATA").rstrip().endswith(Path("README.md").read_bytes().rstrip()):
            raise ValueError("stale package description")
    companion = DIST / "glyphwire-native.html"
    companion.write_bytes(Path("docs/native/index.html").read_bytes())
    images = {
        f"glyphwire-{i:02}.png": (DIST / f"slides/glyphwire-{i:02}.png").read_bytes()
        for i in range(1, 12)
    }
    assets.extend(
        [
            wheel,
            *read_assets(),
            *accuracy_assets(),
            companion,
            Path("docs/summary/glyphwire-summary.pdf"),
            Path("docs/summary/benchmarks.csv"),
            Path("docs/summary/glyphwire-results.xlsx"),
            archive("glyphwire-linkedin-images.zip", images),
            DIST / "glyphwire-report.zip",
            Path("docs/share/glyphwire-linkedin.pdf"),
            Path("docs/share/linkedin.txt"),
            Path("docs/assets/social.png"),
            Path("output/pdf/glyphwire-brief.pdf"),
        ]
    )
    if len({f.name for f in assets}) != len(assets):
        raise ValueError("duplicate asset name")
    entries = []
    for f in sorted(assets, key=lambda p: p.name):
        entries.append(hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n")
        print(f, f.stat().st_size)
    (DIST / "SHA256SUMS").write_text("".join(entries))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--installers-only", action="store_true")
    args = p.parse_args()
    DIST.mkdir(exist_ok=True)
    assets = installers()
    if not args.installers_only:
        release(assets)
