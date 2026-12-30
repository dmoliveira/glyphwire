"""Render a single local MCP entry. Never edit settings or evaluate a shell command."""

import json
import re
import sys
from pathlib import Path

from .install import ALIASES
from .mcp import policies

JSON_HOSTS = ("claude", "gemini", "muse", "antigravity", "cursor", "cline", "copilot", "generic")
HOSTS = ("codex", "codex-app", "opencode", "vscode", "deepseek", "vibe", "cline-cli", *JSON_HOSTS)


def dialect(host):
    return host if host in HOSTS else ALIASES.get(host, host)


def render(
    host,
    name,
    tools,
    server,
    *,
    demo=False,
    use_path=False,
    symbols=None,
    reads=None,
    binding=None,
    contract=None,
    expect=None,
    required=False,
    startup_wait=None,
):
    host = dialect(host)
    if startup_wait is not None:
        if type(startup_wait) not in (int, float) or not 0 <= startup_wait <= 60:
            raise ValueError("--startup-wait must be in 0..60 seconds")
        if symbols is not None:
            raise ValueError("--symbols does not use a tokenizer")
    if required and host not in ("codex", "codex-app"):
        raise ValueError("--required is specific to Codex")
    if host == "gemini" and "_" in name:
        # Gemini prefixes names as mcp_SERVER_TOOL and splits on the next underscore.
        raise ValueError(
            "Gemini server names must avoid underscores for tool permissions. Use a hyphen."
        )
    if host == "deepseek" and len(name) > 32:
        raise ValueError("DeepSeek Harness names are limited to 32 characters")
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
    if expect is not None and (contract is None or not re.fullmatch(r"gw1-[0-9a-f]{64}", expect)):
        raise ValueError("--expect requires a producer receipt and --contract")
    if contract is not None and reads is None:
        raise ValueError("--contract requires --reads")
    if binding is not None and (reads is None or contract is not None):
        raise ValueError("--bind requires --reads without --contract")
    if reads is not None:
        from .read_server import NAME, bind_files, snapshot_file

        if demo or symbols is not None or tools or server or startup_wait is not None:
            raise ValueError("use --reads separately from other input modes")
        try:
            if binding is not None:
                source, policy, pin, _ = bind_files(reads, binding)
            else:
                source, policy, _ = snapshot_file(reads, contract, expect)
        except (ValueError, OSError) as exc:
            raise ValueError("expected a local JSON read menu") from exc
        cmd = [*entry, "read", "--serve", str(source)]
        if binding is not None:
            cmd += ["--bind", str(policy), "--pin", pin]
        elif policy is not None:
            cmd += ["--contract", str(policy)]
            if expect is not None:
                cmd += ["--expect", expect]
        permitted = [NAME]
    elif symbols is not None:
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
            if host == "gemini":
                server.append("--object")
        if not tools or len(server) < 2 or server[0] != "--" or not server[1]:
            raise ValueError("supply --tool and the server after --, or choose --demo")
        modes = policies(tools)
        flags = [arg for key, value in modes.items() for arg in ("--tool", f"{key}={value}")]
        if startup_wait is not None:
            flags += ["--startup-wait", str(startup_wait)]
        cmd = [*entry, "mcp", *flags, *server]
        permitted = ["checks", "original"] if demo else list(modes)
    if any(any(ord(c) < 32 or ord(c) == 127 for c in arg) for arg in cmd):
        raise ValueError("control characters are not valid arguments")
    if host in ("codex", "codex-app", "vibe"):
        # A JSON basic string without control characters is a TOML basic string too.
        command = json.dumps(cmd[0], ensure_ascii=False)
        args = json.dumps(cmd[1:], ensure_ascii=False)
        if host == "vibe":
            return f'[[mcp_servers]]\nname = "{name}"\ntransport = "stdio"\ncommand = {command}\nargs = {args}'
        suffix = "\nrequired = true" if required else ""
        return f"[mcp_servers.{name}]\ncommand = {command}\nargs = {args}{suffix}"
    if host == "deepseek":
        # JSON is a YAML subset accepted by the headless CLI's --patch option.
        transport = {"serverName": name, "transport": "stdio", "command": cmd[0], "args": cmd[1:]}
        data = [
            {
                "insert": [
                    {
                        "id": "mcp-" + name,
                        "name": "@deepseek-ai/dsh-mcp-client",
                        "config": transport,
                    }
                ]
            }
        ]
    elif host == "cline-cli":
        data = {
            "mcpServers": {
                name: {"transport": {"type": "stdio", "command": cmd[0], "args": cmd[1:]}}
            }
        }
    elif host == "opencode":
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
