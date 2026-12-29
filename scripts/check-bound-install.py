"""Check the installer’s 60 bound-read commands with local CLI installations.

Run from a trusted Glyphwire checkout. The examples come from the local installer
page via Playwright. Only the independent template below is executed. Use a
trusted Python environment, CLI directory and standalone archive.
"""

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

HOSTS = "codex codex-app claude antigravity cursor copilot deepseek muse opencode gemini cline cline-cli vibe shared all".split()
RUNNERS = {
    "uv": "glyphwire",
    "pip": "python -P -m glyphwire",
    "pyz": "python3 glyphwire.pyz",
    "uvx": "python3 glyphwire.pyz",
}


def template(host, method):
    """Use a fixed vocabulary for the only two variables in the example."""
    if host not in HOSTS:
        raise ValueError("unknown host")
    h = "generic" if host in ("all", "shared") else host
    run = RUNNERS[method]
    return r"""(
  set -eC
  mkdir gw-demo
  {runner} read --example contract > gw-demo/plan.json
  {runner} read --example delivery > gw-demo/events.json
  ref=$({runner} read --contract gw-demo/plan.json --receipt < gw-demo/events.json)
  {runner} config --host {host} --name ci-read \
    --reads gw-demo/events.json --contract gw-demo/plan.json \
    --expect "$ref"
)""".replace("{runner}", run).replace("{host}", h)


def command(host, data):
    """Parse the host entry exactly as a local stdio launcher would."""
    if host in ("codex", "codex-app", "vibe"):
        table = tomllib.loads(data)["mcp_servers"]
        x = table[0] if host == "vibe" else table["ci-read"]
    else:
        config = json.loads(data)
        if host == "deepseek":
            x = config[0]["insert"][0]["config"]
        elif host == "opencode":
            return config["mcp"]["servers"]["ci-read"]["command"]
        else:
            x = config["mcpServers"]["ci-read"]
        if host == "cline-cli":
            x = x["transport"]
        if host == "copilot":
            assert x["tools"] == ["verified_read"]
    return [x["command"], *x["args"]]


def invoke(work, env, cmd, want):
    frames = [
        dict(method="initialize"),
        dict(method="tools/list"),
        dict(method="tools/call", params=dict(name="verified_read", arguments={})),
        dict(
            method="tools/call", params=dict(name="verified_read", arguments={"key": "forbidden"})
        ),
    ]
    text = "".join(json.dumps(dict(f, id=i, jsonrpc="2.0")) + "\n" for i, f in enumerate(frames))
    reply = subprocess.check_output(cmd, cwd=work, env=env, input=text, text=True, timeout=30)
    a, b, c, d = map(json.loads, reply.splitlines())
    assert a["result"]["serverInfo"]["version"] == "0.4.0"
    (tool,) = b["result"]["tools"]
    assert tool["name"] == "verified_read" and tool["inputSchema"]["properties"] == {}
    assert json.loads(c["result"]["content"][0]["text"]) == want
    assert d["error"]["code"] == -32602


def check(pair):
    shell, host, method, settings = pair
    code = template(host, method)
    with tempfile.TemporaryDirectory(prefix="user project ") as tmp:
        work = Path(tmp).resolve()
        home = work / "home"
        home.mkdir()
        env = {
            "HOME": str(home),
            "LC_ALL": "C",
            "PATH": os.pathsep.join(
                map(
                    str,
                    [
                        settings.cli_bin if method == "uv" else settings.python_bin,
                        "/usr/bin",
                        "/bin",
                    ],
                )
            ),
        }
        if method in ("uvx", "pyz"):
            shutil.copyfile(settings.pyz, work / "glyphwire.pyz")
        sh = (
            [shutil.which(shell)]
            + (["-f"] if shell == "zsh" else ["--noprofile", "--norc"])
            + ["-c", code]
        )
        run = subprocess.run(sh, cwd=work, env=env, text=True, capture_output=True, timeout=45)
        assert run.returncode == 0, (host, method, shell, run.stderr, run.stdout)
        cmd = command(host, run.stdout)
        assert str(work / "gw-demo/events.json") in cmd and str(work / "gw-demo/plan.json") in cmd
        invoke(home, env, cmd, {"status": "answer", "value": "linux"})
        data = work / "gw-demo/events.json"
        plan = work / "gw-demo/plan.json"
        saved = plan.read_bytes()
        original = json.loads(data.read_text())
        original["rows"][0]["state"] = "skipped"
        data.write_text(json.dumps(original))
        invoke(home, env, cmd, {"status": "defer", "reason": "receipt"})
        again = subprocess.run(sh, cwd=work, env=env, text=True, capture_output=True, timeout=25)
        assert (
            again.returncode != 0 and not again.stdout and json.loads(data.read_text()) == original
        ), (host, method, shell, again)
        assert len(list((work / "gw-demo").iterdir())) == 2 and plan.read_bytes() == saved
        return shell + " " + host + " " + method


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cli-bin",
        type=Path,
        default=Path(".venv/bin"),
        help="directory containing the installed glyphwire command",
    )
    parser.add_argument(
        "--python-bin",
        type=Path,
        default=Path(".venv/bin"),
        help="directory containing python and python3 with Glyphwire installed",
    )
    parser.add_argument("--pyz", type=Path, default=Path("dist/glyphwire.pyz"))
    parser.add_argument("--shell", choices=("bash", "zsh", "both"), default="both")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run Python with checks enabled")
    shells = ["bash", "zsh"] if args.shell == "both" else [args.shell]
    for shell in shells:
        if not shutil.which(shell):
            parser.error(f"missing {shell}")
    for f in (
        args.cli_bin / "glyphwire",
        args.python_bin / "python",
        args.python_bin / "python3",
        args.pyz,
    ):
        if not f.is_file():
            parser.error(f"missing {f}")
    args.cli_bin = args.cli_bin.resolve()
    args.python_bin = args.python_bin.resolve()
    # No user input, remote page or unreviewed JavaScript enters the shell.
    raw = subprocess.check_output(
        ["node", "scripts/check-install.cjs", "--examples"], text=True, timeout=120
    )
    received = json.loads(raw)
    expected = {(h, m): template(h, m) for h in HOSTS for m in RUNNERS}
    if (
        len(received) != len(expected)
        or any(expected[(r["host"], r["method"])] != r["code"] for r in received)
        or set(expected) != {(r["host"], r["method"]) for r in received}
    ):
        raise ValueError("installer examples differ from the reviewed local commands")
    tasks = [(sh, h, m, args) for h, m in expected for sh in shells]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        done = list(pool.map(check, tasks))
    assert len(set(done)) == len(tasks)
    print(
        len(tasks),
        "passed. Correct answer, changed evidence, unexpected arguments and existing folders checked.",
    )


if __name__ == "__main__":
    main()
