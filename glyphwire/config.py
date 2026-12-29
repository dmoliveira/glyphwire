"""Render a single local MCP entry. Never edit settings or evaluate a shell command."""

import json
import re
import sys
from pathlib import Path

from .mcp import policies

JSON_HOSTS = ("claude", "gemini", "muse", "antigravity", "cursor", "cline", "copilot", "generic")
HOSTS = ("codex", "codex-app", "opencode", "vscode", *JSON_HOSTS)


def render(host, name, tools, server, *, demo=False, use_path=False, symbols=None):
    if host not in HOSTS or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        raise ValueError("expected a supported host and a simple server name")
    # A venv interpreter also works in GUI clients without the user's shell PATH.
    archive = getattr(__loader__, "archive", None)
    if use_path:
        entry = ["glyphwire"]
    elif archive:
        entry = [sys.executable, str(Path(archive).resolve())]
    else:
        # Never give a project-local glyphwire.py precedence over the installed CLI.
        entry = [sys.executable, "-P", "-m", "glyphwire"]
    if symbols is not None:
        from .symbols import NAME, selected_files

        if demo or tools or server:
            raise ValueError("use --symbols separately from demo or an existing server")
        root = Path.cwd().resolve()
        paths = selected_files(root, symbols)
        cmd = [*entry, "symbols", "--root", str(root), "--", *paths]
        permitted = [NAME]
    else:
        if demo:
            if tools or server:
                raise ValueError("use --demo alone or specify both --tool and a server")
            tools = ["checks=json"]
            server = ["--", *entry, "fixture"]
        if not tools or len(server) < 2 or server[0] != "--" or not server[1]:
            raise ValueError("supply --tool and the server after --, or choose --demo")
        modes = policies(tools)
        flags = [arg for key, value in modes.items() for arg in ("--tool", f"{key}={value}")]
        cmd = [*entry, "mcp", *flags, *server]
        permitted = ["checks", "original"] if demo else list(modes)
    if any(any(ord(c) < 32 or ord(c) == 127 for c in arg) for arg in cmd):
        raise ValueError("control characters are not valid arguments")
    if host in ("codex", "codex-app"):
        # A JSON basic string without control characters is a TOML basic string too.
        command = json.dumps(cmd[0], ensure_ascii=False)
        args = json.dumps(cmd[1:], ensure_ascii=False)
        return f"[mcp_servers.{name}]\ncommand = {command}\nargs = {args}"
    if host == "opencode":
        data = {"mcp": {"servers": {name: {"type": "local", "command": cmd}}}}
    else:
        spec = {"command": cmd[0], "args": cmd[1:]}
        if host == "vscode":
            spec["type"] = "stdio"
        elif host == "copilot":
            spec["type"] = "local"
            spec["tools"] = permitted
        data = {"servers" if host == "vscode" else "mcpServers": {name: spec}}
    return json.dumps(data, indent=2, ensure_ascii=False)
