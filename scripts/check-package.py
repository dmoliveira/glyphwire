"""Exercise a local release wheel and zipapp in disposable homes with installed Python versions."""

import argparse
import json
import os
import subprocess
import tempfile
import tomllib
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
DIST = ROOT / "dist"


def check(value, label):
    if not value:
        raise ValueError(f"failed release check: {label}")


def exercise(py, tmp, full):
    project = tmp / "project with spaces"
    project.mkdir()
    home = tmp / "home"
    home.mkdir()
    env = {
        k: os.environ[k]
        for k in ("TIKTOKEN_CACHE_DIR", "PATH", "TMPDIR", "SystemRoot", "LANG")
        if k in os.environ
    }
    env.update(HOME=str(home), USERPROFILE=str(home), PYTHONDONTWRITEBYTECODE="1")

    def run(*cmd):
        return subprocess.check_output(cmd, text=True, cwd=project, env=env, timeout=180)

    # Neither the wrapper nor its sample server should import a project file in
    # place of the installed package.
    shadow = project / "glyphwire.py"
    shadow.write_text('raise SystemExit("loaded an unexpected module from the project")')
    example = project / "sample file.py"
    example.write_text('raise SystemExit("should never run")\nclass Foo: pass\n')
    wheel = DIST / f"glyphwire-{VERSION}-py3-none-any.whl"
    archive = DIST / "glyphwire.pyz"
    with ZipFile(DIST / "glyphwire-skill.zip") as z:
        for name in ("SKILL.md", "agents/openai.yaml"):
            check(
                z.read("glyphwire/" + name) == (ROOT / "skills/glyphwire" / name).read_bytes(),
                "skill zip",
            )
    venv = tmp / "environment with spaces"
    subprocess.run(["uv", "venv", "--python", py, str(venv)], check=True, timeout=180)
    binfolder = venv / ("Scripts" if os.name == "nt" else "bin")
    python = binfolder / ("python.exe" if os.name == "nt" else "python")
    subprocess.run(
        ["uv", "pip", "install", "--no-index", "--python", str(python), str(wheel)],
        check=True,
        timeout=180,
    )
    cli = binfolder / ("glyphwire.exe" if os.name == "nt" else "glyphwire")
    launchers = ([str(cli)], [str(python), "-I", "-S", str(archive)])
    for cmd in launchers:
        check(run(*cmd, "--version").strip() == f"glyphwire {VERSION}", "version")
        check("RB" in run(*cmd, "demo"), "scripted demo")
        offline = json.loads(run(*cmd, "read", "--demo"))
        check(
            len(offline) == 5
            and offline["Which job failed?"] == {"status": "answer", "value": "linux"}
            and offline["Changed after collection"] == {"status": "defer", "reason": "receipt"},
            "offline reads",
        )
        menu = run(*cmd, "read", "--example", "menu")
        book = project / "phrases file.json"
        book.write_text(run(*cmd, "read", "--example", "book"))
        result = subprocess.check_output(
            [*cmd, "read", "--ask", "Which job failed?", "--book", str(book)],
            text=True,
            input=menu,
            env=env,
            cwd=project,
            timeout=90,
        )
        check(json.loads(result) == offline["Which job failed?"], "exact phrase match")
        for kind, example_name in (
            ("binding", "menu"),
            ("ci-binding", "history"),
            ("jobs-binding", "jobs"),
        ):
            spec = project / (kind + " request.json")
            spec.write_text(run(*cmd, "read", "--example", kind))
            data = run(*cmd, "read", "--example", example_name)

            def ask(text, cmd=cmd, spec=spec):
                return json.loads(
                    subprocess.check_output(
                        [*cmd, "read", "--bind", str(spec)],
                        text=True,
                        input=text,
                        env=env,
                        cwd=project,
                        timeout=90,
                    )
                )

            if kind == "jobs-binding":
                check(ask(data) == dict(status="answer", value=502), "workflow job binding")
                plural = subprocess.check_output(
                    [*cmd, "read", "--actions", "63", "2", "--ask", "Which jobs failed?"],
                    input=data,
                    text=True,
                    cwd=project,
                    env=env,
                    timeout=90,
                )
                check(json.loads(plural) == dict(status="answer", value=[502]), "job ID list")
                issued = subprocess.check_output(
                    [
                        *cmd,
                        "read",
                        "--actions",
                        "63",
                        "2",
                        "--ask",
                        "Which job failed?",
                        "--make-binding",
                    ],
                    input=data,
                    text=True,
                    cwd=project,
                    env=env,
                    timeout=90,
                )
                check(json.loads(issued) == json.loads(spec.read_text()), "produce jobs reference")
                changed = json.loads(data)
                changed["jobs"].pop(0)
                changed["total_count"] -= 1
                check(
                    ask(json.dumps(changed)) == dict(status="defer", reason="inventory"),
                    "incomplete page",
                )
                continue
            check(ask(data) == offline["Which job failed?"], "bound question")
            if kind == "ci-binding":
                changed = json.loads(data)
                changed["rows"][0]["state"] = "skipped"
                check(
                    ask(json.dumps(changed)) == {"status": "defer", "reason": "history"},
                    "CI receipt",
                )
        sample = (ROOT / "examples/edit-select.json").read_bytes()
        reply = subprocess.check_output(
            [*cmd, "edit-select"], cwd=project, env=env, input=sample, timeout=30
        )
        proposal = json.loads(reply)
        check(
            proposal
            == {
                "status": "preview",
                "reply": "age>=18",
                "source": "def eligible(age):\n    return age >= 18\n",
            },
            "local selection",
        )
        demo = json.loads(run(*cmd, "config", "--host", "gemini", "--demo", "--startup-wait", "15"))
        args = demo["mcpServers"]["glyphwire"]["args"]
        check(
            args[-2:] == ["fixture", "--object"]
            and args[args.index("--startup-wait") + 1] == "15.0",
            "Gemini demo",
        )
        before = set(project.rglob("*")) | set(home.rglob("*"))
        check(run(*cmd, "install", "all", "--dry-run").count("would install") == 3, "dry run")
        check(
            (set(project.rglob("*")) | set(home.rglob("*"))) == before,
            "dry run isolation",
        )
        check(run(*cmd, "install", "all").count("installed") == 3, "install")
        check(run(*cmd, "doctor", "all").count("installed") == 3, "doctor")
        spec = json.loads(run(*cmd, "config", "--host", "generic", "--demo"))["mcpServers"][
            "glyphwire"
        ]
        args = [spec["command"], *spec["args"]]
        check(
            run(*args[: args.index("mcp")], "--version").strip() == f"glyphwire {VERSION}",
            "relocatable config",
        )
        answer = dict(status="found", path=example.name, line=2, kind="class")
        check(json.loads(run(*cmd, "symbols", "--name", "Foo", example.name)) == answer, "lookup")
        symbol = json.loads(run(*cmd, "config", "--host", "generic", "--symbols", example.name))[
            "mcpServers"
        ]["glyphwire"]
        request = dict(
            jsonrpc="2.0",
            id=1,
            method="tools/call",
            params=dict(name="find_symbol", arguments=dict(name="Foo")),
        )
        response = subprocess.check_output(
            [symbol["command"], *symbol["args"]],
            input=json.dumps(request) + "\n",
            text=True,
            cwd=home,
            env=env,
            timeout=90,
        )
        check(
            json.loads(json.loads(response)["result"]["content"][0]["text"]) == answer,
            "configured symbol lookup from an unrelated directory",
        )
        check(run(*cmd, "uninstall", "all").count("removed") == 3, "uninstall")
        check(not list(project.rglob("SKILL.md")) and shadow.exists(), "user files")
    print(
        "PASS",
        py,
        "wheel + zipapp, three skill roots, spaces, shadow module and cleanup",
        flush=True,
    )
    if full:
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--only-binary",
                ":all:",
                "--python",
                str(python),
                f"glyphwire[tokens] @ {wheel.as_uri()}",
            ],
            check=True,
            timeout=300,
        )
        wrapped = json.loads(run(str(cli), "selftest", "--host", "gemini"))
        check(
            wrapped["before"] == 185
            and wrapped["after"] == 102
            and wrapped["restored"]
            and wrapped["config_host"] == "gemini"
            and wrapped["client_launched"] is False,
            "object selftest",
        )
        result = json.loads(run(str(cli), "selftest"))
        check(
            result
            == dict(
                status="pass",
                transport="stdio",
                encoding="o200k_base",
                before=183,
                after=100,
                failed_test_id=7,
                restored=True,
                model_calls=0,
            ),
            "selftest",
        )
        print("PASS", py, "installed tokenizer and real MCP sample", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full", action="store_true", help="install optional wheels and run the MCP self-test"
    )
    parser.add_argument("versions", nargs="+", help="Python requests understood by uv")
    args = parser.parse_args()
    for py in args.versions:
        with tempfile.TemporaryDirectory(prefix="gw-package-") as tmp:
            exercise(py, Path(tmp).resolve(), args.full)
