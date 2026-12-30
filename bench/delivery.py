"""Run a real host against a scripted, disposable loopback provider.

Each request gets either one fixed, read-only demo call or a final ID. We never
call a model, run arbitrary proposed tools or save prompts or provider headers.
The request estimates are local text probes, not a provider's token accounting.
"""

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import tomllib
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from glyphwire.compact import compact, expand_compact
from glyphwire.fixture import call
from glyphwire.records import counter

from . import provider_fixtures as pf
from .batch_fixture import batch
from .codex_client import _config, isolated
from .open_client import opencode

TOOL = "mcp__glyphwire__checks"
PROMPT = "Use the glyphwire checks tool once. Report the failing test ID."
SKILL = "Use compact action replies when a host supplies a Glyphwire vocabulary."
BASE_HOSTS = ("codex", "claude", "dsh")
HOSTS = (*BASE_HOSTS, "gemini", "opencode", *pf.COPILOT_HOSTS)


def dumps(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def require(ok, label):
    if not ok:
        raise ValueError(label)


def text_blocks(content):
    if isinstance(content, str):
        return [content]
    return [x["text"] for x in content if x.get("type") in ("text", "input_text")]


def result(host, msg, op="checks"):
    """Only the result linked to our issued tool call counts. Ignore text in other messages."""
    if host == "gemini":
        return [pf.gemini_text(msg, op)]
    if host in pf.CHAT:
        return [pf.chat_text(msg, pf.function(host, op))]
    if host == "codex":
        calls = [x for x in msg["input"] if x.get("type") == "function_call"]
        results = [x for x in msg["input"] if x.get("type") == "function_call_output"]
        require(len(calls) == len(results) == 1, "one function call and result required")
        item = calls[0]
        require(
            item["name"] == op
            and item["namespace"] == "mcp__glyphwire"
            and json.loads(item["arguments"]) == {}
            and item["call_id"] == results[0]["call_id"] == "call_ci",
            "mismatched call",
        )
        return text_blocks(results[0]["output"])
    messages = msg["messages"]
    blocks = [(s["role"], x) for s in messages if type(s["content"]) is list for x in s["content"]]
    calls = [b for role, b in blocks if role == "assistant" and b.get("type") == "tool_use"]
    results = [b for role, b in blocks if role == "user" and b.get("type") == "tool_result"]
    require(len(calls) == len(results) == 1, "one tool use and result required")
    req, reply = calls[0], results[0]
    require(
        req["name"] == pf.function(host, op)
        and req["id"] == reply["tool_use_id"] == "toolu_gw"
        and req["input"] == {}
        and not reply.get("is_error"),
        "wrong tool, arguments, error or ID",
    )
    return text_blocks(reply["content"])


def offered(host, msg, op="checks"):
    if host == "gemini":
        return [
            f["name"] for tool in msg["tools"] for f in tool.get("functionDeclarations", [])
        ] == [pf.function(host, op)]
    if host in pf.CHAT:
        names = [t["function"]["name"] for t in msg["tools"] if "function" in t]
        if host == "copilot":
            return len(names) > 1 and names.count(pf.function(host, op)) == 1
        return names == [pf.function(host, op)]
    for entry in msg["tools"]:
        if host == "codex":
            if entry.get("name") == "mcp__glyphwire" and any(
                item["name"] == op for item in entry.get("tools", [])
            ):
                return True
        elif entry.get("name") == pf.function(host, op):
            return True
    return False


class Check:
    """Two main requests per test. Count any separate OpenCode request too."""

    op = "checks"
    prompt = PROMPT

    def __init__(self, host, mode, count, rows=12):
        self.final = {"denied": "DENIED", "legacy-array": "REJECTED"}.get(mode, "ID 7")
        require(
            host in HOSTS
            and (
                mode in ("control", "filtered")
                or (host == "codex" and mode == "denied")
                or (host == "gemini" and mode == "legacy-array" and rows == 12)
            ),
            "unknown test",
        )
        require(rows in (12, 128), "unsupported row count")
        self.rows = rows
        self.host = host
        self.mode = mode
        self.source = call({"method": "tools/call", "params": {"name": "checks"}})["content"][0][
            "text"
        ]
        if rows == 128:
            self.source = batch()
        if host == "gemini" and mode != "legacy-array":
            self.source = '{"checks":' + self.source + "}"
        self.filtered = compact(self.source, count).text
        require(
            self.source != self.filtered and expand_compact(self.filtered, "tree") == self.source,
            "fixture changed",
        )
        records = json.loads(self.source)
        if host == "gemini" and mode != "legacy-array":
            records = records["checks"]
        require(
            [r["test_id"] for r in records if r["test_status"] == "failed"] == [7],
            "bad reference",
        )
        self.count = count
        self.n = 0
        self.stats = {}
        self.error = None

    def receive(self, msg):
        require(self.host == "gemini" or msg["stream"] is True, "expected a streaming request")
        surface = dumps(
            {
                k: msg[k]
                for k in (
                    "system",
                    "instructions",
                    "input",
                    "messages",
                    "tools",
                    "systemInstruction",
                    "contents",
                )
                if k in msg
            }
        )
        if self.host == "opencode" and not msg.get("tools"):
            require(
                "auxiliary_probe" not in self.stats
                and PROMPT in surface
                and not any(m["role"] == "tool" for m in msg.get("messages", []))
                and all(dumps(text)[1:-1] not in surface for text in (self.filtered, self.source)),
                "unexpected auxiliary request",
            )
            self.stats["auxiliary_probe"] = self.count(surface)
            return "auxiliary"
        require(self.n < 2, "unexpected provider request")
        if self.n == 0:
            require(PROMPT in surface and offered(self.host, msg), "demo tool or prompt missing")
            if self.host in pf.COPILOT_HOSTS:
                self.stats["tool_count"] = len(msg["tools"])
                self.stats["skill_in_request"] = SKILL in surface
                require(
                    self.stats["skill_in_request"] == (self.host == "copilot"),
                    "unexpected Copilot skill availability",
                )
            if self.host in ("dsh", "gemini"):
                require(SKILL in surface, "project skill missing from the request")
                self.stats["skill_in_request"] = True
            require(
                self.source not in surface
                and dumps(self.source)[1:-1] not in surface
                and dumps(self.filtered)[1:-1] not in surface,
                "fixture leaked into initial prompt",
            )
            self.stats["first_request_probe"] = self.count(surface)
        elif self.mode == "legacy-array":
            pf.gemini_legacy_error(msg)
            require(
                all(dumps(text)[1:-1] not in surface for text in (self.filtered, self.source)),
                "array reached a rejected call",
            )
            self.stats["legacy_rejected"] = True
        else:
            texts = result(self.host, msg)
            if self.mode == "denied":
                require(
                    any("requires approval" in x.lower() for x in texts)
                    and all(x not in surface for x in (dumps(self.source), dumps(self.filtered))),
                    "unexpected outcome for denied tool",
                )
                self.stats["denied"] = True
            else:
                expected = self.filtered if self.mode == "filtered" else self.source
                other = self.source if self.mode == "filtered" else self.filtered

                def embedded(text):
                    return dumps(pf.START + text + pf.END) if self.host == "gemini" else dumps(text)

                if self.host == "gemini":
                    self.stats["untrusted_context"] = True
                if self.mode == "filtered" and self.source in texts:
                    raise ValueError("received original result during compaction check")
                require(
                    texts.count(expected) == 1
                    and surface.count(embedded(expected)) == 1
                    and surface.count(dumps(expected)[1:-1]) == 1
                    and dumps(other)[1:-1] not in surface,
                    "expected exact tool result once",
                )
                require(
                    (expand_compact(expected, "tree") if self.mode == "filtered" else expected)
                    == self.source,
                    "restoration failed",
                )
                self.stats.update(
                    content_bytes=len(expected.encode()),
                    content_probe=self.count(expected),
                    restored=True,
                )
                # Hold the rest of this request fixed. Paths, timestamps and IDs can change between launches.
                for label, body in [("raw", self.source), ("compact", self.filtered)]:
                    self.stats[label + "_followup_probe"] = self.count(
                        surface.replace(embedded(expected), embedded(body), 1)
                    )
        self.n += 1
        return self.n == 2


def responses(model, answer, final, op="checks"):
    rid = "resp_local001"
    response = {
        "id": rid,
        "object": "response",
        "model": model,
        "status": "in_progress",
        "created_at": 1780000000,
        "output": [],
    }
    yield {"type": "response.created", "response": response}
    if answer:
        item = {
            "type": "message",
            "id": "msg_001",
            "role": "assistant",
            "status": "in_progress",
            "content": [],
        }
    else:
        item = {
            "type": "function_call",
            "id": "fc_001",
            "call_id": "call_ci",
            "namespace": "mcp__glyphwire",
            "name": op,
            "arguments": "",
            "status": "in_progress",
        }
    yield {"type": "response.output_item.added", "output_index": 0, "item": item}
    if answer:
        piece = {"type": "output_text", "text": "", "annotations": []}
        yield {
            "type": "response.content_part.added",
            "output_index": 0,
            "content_index": 0,
            "item_id": item["id"],
            "part": piece,
        }
        yield {
            "type": "response.output_text.delta",
            "output_index": 0,
            "content_index": 0,
            "item_id": item["id"],
            "delta": final,
        }
        yield {
            "type": "response.output_text.done",
            "output_index": 0,
            "content_index": 0,
            "item_id": item["id"],
            "text": final,
        }
        piece["text"] = final
        yield {
            "type": "response.content_part.done",
            "output_index": 0,
            "content_index": 0,
            "item_id": item["id"],
            "part": piece,
        }
        item["content"] = [piece]
    else:
        yield {
            "type": "response.function_call_arguments.delta",
            "item_id": item["id"],
            "output_index": 0,
            "delta": "{}",
        }
        item["arguments"] = "{}"
        yield {
            "type": "response.function_call_arguments.done",
            "item_id": item["id"],
            "output_index": 0,
            "arguments": "{}",
        }
    item["status"] = "completed"
    yield {"type": "response.output_item.done", "output_index": 0, "item": item}
    response.update(status="completed", output=[item])
    yield {"type": "response.completed", "response": response}


def anthropic(model, answer, final, op="checks"):
    yield {
        "type": "message_start",
        "message": {
            "type": "message",
            "role": "assistant",
            "id": "msg_gw1" if not answer else "msg_gw2",
            "model": model,
            "content": [],
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 0},
        },
    }
    if answer:
        block = dict(type="text", text="")
        delta = dict(type="text_delta", text=final)
    else:
        block = dict(type="tool_use", id="toolu_gw", name=pf.function("claude", op), input={})
        delta = dict(type="input_json_delta", partial_json="{}")
    yield {"type": "content_block_start", "index": 0, "content_block": block}
    yield {"type": "content_block_delta", "index": 0, "delta": delta}
    yield {"type": "content_block_stop", "index": 0}
    yield {
        "type": "message_delta",
        "delta": {"stop_reason": "end_turn" if answer else "tool_use", "stop_sequence": None},
        "usage": {"output_tokens": 1},
    }
    yield {"type": "message_stop"}


class Local(BaseHTTPRequestHandler):
    timeout = 15

    def log_message(self, *ignored):
        pass

    def do_POST(self):
        if self.path.split("?", 1)[0] != self.server.endpoint:
            self.send_error(404)
            return
        state = self.server.state
        try:
            length = int(self.headers.get("Content-Length", 0))
            require(
                0 < length <= 2_097_152 and not self.headers.get("Content-Encoding"),
                "unsupported request framing",
            )
            msg = json.loads(self.rfile.read(length))
            last = state.receive(msg)
            if state.host == "gemini":
                payload = pf.gemini_events(
                    last, rejected=state.mode == "legacy-array", op=state.op, final=state.final
                )
            elif state.host in pf.CHAT:
                payload = pf.chat_events(
                    pf.function(state.host, state.op), last, last == "auxiliary", state.final
                )
            else:
                generate = responses if state.host == "codex" else anthropic
                events = []
                for seq, event in enumerate(generate(msg["model"], last, state.final, state.op)):
                    if state.host == "codex":
                        event["sequence_number"] = seq
                    events.append("event: " + event["type"] + "\ndata: " + dumps(event) + "\n\n")
                payload = "".join(events).encode()
        except (ValueError, TypeError, AttributeError, KeyError, IndexError) as exc:
            if not state.error:
                state.error = str(exc) if type(exc) is ValueError else type(exc).__name__
            self.send_error(400)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def host_command(state, url, home, project, env, cli, run):
    """Only connect a local synthetic fixture configured in the disposable home."""
    host = state.host
    dialect = {"dsh": "deepseek", "copilot-only": "copilot"}.get(host, host)
    flags = ["--required"] if host == "codex" else []
    if state.op == "verified_read":
        target = state.files(project)
        config = run(cli, "config", "--host", dialect, *flags, *target)
    else:
        target = (
            ("--demo",)
            if state.rows == 12
            else (
                "--tool",
                "checks=json",
                "--",
                sys.executable,
                "-I",
                "-S",
                str(Path(__file__).with_name("batch_fixture.py").resolve()),
            )
        )
        if host == "gemini" and state.rows == 128:
            target = (*target, "--object")
        # This is a delivery assertion rather than a latency measurement. A busy host
        # may need more than the production bridge's five-second tokenizer allowance.
        config = run(cli, "config", "--host", dialect, "--startup-wait", "60", *flags, *target)
    if host == "dsh":
        overlay = json.loads(config)
        spec = overlay[0]["insert"][0]["config"]
    elif host == "opencode":
        spec = json.loads(config)["mcp"]["servers"]["glyphwire"]
    elif host == "codex":
        spec = tomllib.loads(config)["mcp_servers"]["glyphwire"]
        require(spec.get("required") is True, "cold-start readiness missing")
    else:
        spec = json.loads(config)["mcpServers"]["glyphwire"]
    args = spec["command"] if host == "opencode" else spec["args"]
    if state.op == "verified_read" and "--bind" in target:
        state.verify_config(target, args)
    elif state.op == "verified_read":
        require(
            args[-len(target) - 1 :] == ["read", "--serve", *target[1:]],
            "expected a fixed snapshot",
        )
    else:
        tail = ("--object" if host == "gemini" else "fixture") if state.rows == 12 else target[-1]
        require(
            args[-1] == tail and args.count("checks=json") == 1,
            "demo expected",
        )
        if state.mode == "legacy-array":
            # Reproduce the old fixture without changing a real server or its permissions.
            require(args.pop() == "--object", "expected the object-wrapped demo")
        if state.mode in ("control", "legacy-array"):
            # Same host, tool name and adapter. Do not select the called tool for transformation.
            args[args.index("checks=json")] = "original=json"
    if host in ("gemini", "opencode", *pf.COPILOT_HOSTS):
        run(cli, "install", dialect)
        return [*pf.configure(host, spec, url, home, project, env, state.op), state.prompt]
    if host == "codex":
        cmd = [spec["command"], *args]
        text = _config(
            project, env, {"glyphwire": (cmd, state.op)}, required=spec["required"]
        ).replace("http://127.0.0.1:1", url)
        permission = "prompt" if state.mode == "denied" else "approve"
        text += f'\n[mcp_servers.glyphwire.tools.{state.op}]\napproval_mode="{permission}"\n'
        (Path(env["CODEX_HOME"]) / "config.toml").write_text(text)
        return ["codex", "exec", "--ephemeral", "--sandbox", "read-only", "--json", state.prompt]
    if host == "dsh":
        run(cli, "install", "deepseek")
        env.update(
            DSH_HOME=str(home / ".dsh"), DEEPSEEK_BASE_URL=url, DEEPSEEK_API_KEY="local-fixture"
        )
        # Keep the tool definition from the CLI. The overlay for the local
        # Messages stub is separate from normal Glyphwire configuration.
        spec.update(env={"TIKTOKEN_CACHE_DIR": env["TIKTOKEN_CACHE_DIR"]})
        patch = home / "test.yml"
        patch.write_text(
            dumps(
                [
                    {"id": "session-title-llm", "disabled": True},
                    {"id": "llm-deepseek", "config": {"baseURL": url}},
                    *overlay,
                ]
            )
        )
        cmd = ["dsh", "--profile", "headless", "--patch", str(patch)]
        tree = run(*cmd, "--dump-config")
        require(url in tree and "mcp-glyphwire" in tree, "local provider or tool absent")
        return [*cmd, "--permission-mode", "read-only", "--approval-policy", "never", state.prompt]

    env.update(
        ANTHROPIC_BASE_URL=url,
        ANTHROPIC_API_KEY="local-fixture",
        CLAUDE_CODE_DISABLE_AUTO_MEMORY="1",
    )
    return [
        "claude",
        "--bare",
        "--strict-mcp-config",
        "--mcp-config",
        dumps({"mcpServers": {"glyphwire": spec}}),
        "--tools",
        "",
        "--allowedTools",
        pf.function(host, state.op),
        "--no-session-persistence",
        "--model",
        "local-fixture",
        "--permission-mode",
        "dontAsk",
        "-p",
        state.prompt,
    ]


def check(host, mode, cli, rows=12):
    return run_client(Check(host, mode, counter(), rows), cli)


def run_client(state, cli):
    host, mode, rows = state.host, state.mode, state.rows
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Local) as server:
        route = "/fixture/" + secrets.token_hex(20)
        url = f"http://127.0.0.1:{server.server_port}{route}"
        server.endpoint = route + {
            "codex": "/v1/responses",
            "gemini": "/v1beta/models/gemini-2.5-flash:streamGenerateContent",
            "opencode": "/v1/chat/completions",
            "copilot": "/v1/chat/completions",
            "copilot-only": "/v1/chat/completions",
        }.get(host, "/v1/messages")
        server.state = state
        root = Path(tmp).resolve()
        home, project = root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        env = isolated(home)
        Path(env["CODEX_HOME"]).mkdir()
        # Share only the tokenizer data with the CLI, never credentials or real host settings.
        if "TIKTOKEN_CACHE_DIR" not in env:
            env["TIKTOKEN_CACHE_DIR"] = str(Path(tempfile.gettempdir()) / "data-gym-cache")
        env.update(
            CI="1",
            DISABLE_TELEMETRY="1",
            DISABLE_AUTOUPDATER="1",
            CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
            OPENCODE_DISABLE_AUTOUPDATE="1",
            OPENCODE_DISABLE_MODELS_FETCH="true",
            GEMINI_CLI_NO_UPDATE="1",
            NO_COLOR="1",
        )

        def run(*a):
            return subprocess.check_output(
                a,
                env=env,
                cwd=project,
                text=True,
                timeout=90,
                stdin=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        run("git", "init", "-q")
        binary = "copilot" if host in pf.COPILOT_HOSTS else host
        version = run(binary, "--version").strip().splitlines()[0]
        if host in pf.COPILOT_HOSTS:
            version = version.removeprefix("GitHub Copilot CLI ").removesuffix(".")
        args = host_command(state, url, home, project, env, cli, run)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def issue(uri=None):
            return subprocess.run(
                [*args[:2], "--server", uri, *args[2:]] if uri else args,
                env=env,
                cwd=project,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=180,
            )

        try:
            p = opencode(project, env, run, issue) if host == "opencode" else issue()
        finally:
            server.shutdown()
            thread.join(2)
        require(not state.error, state.error)
        require(state.n == 2 and p.returncode == 0, "expected two requests and clean client exit")
        require(state.final in p.stdout, "missing scripted reply")
        return dict(
            host=host,
            version=version,
            mode=mode,
            rows=rows,
            requests=state.n + int("auxiliary_probe" in state.stats),
            model_calls=0,
            **state.stats,
        )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("hosts", nargs="+", choices=HOSTS)
    p.add_argument("--cli", default="glyphwire")
    p.add_argument(
        "--rows", type=int, choices=[12, 128], default=12, help="Demo or larger synthetic fixture"
    )
    p.add_argument(
        "--legacy-array",
        action="store_true",
        help="require rejection of the old Gemini demo instead of testing delivery",
    )
    args = p.parse_args()
    if args.legacy_array and (args.hosts != ["gemini"] or args.rows != 12):
        p.error("--legacy-array requires gemini and 12 rows")
    cli = shutil.which(args.cli)
    if not cli:
        p.error("install glyphwire[tokens] or use --cli")
    cli = os.path.abspath(cli)
    for host in args.hosts:
        if not shutil.which("copilot" if host in pf.COPILOT_HOSTS else host):
            p.error("missing " + host)
        modes = (["denied"] if host == "codex" else []) + ["control", "filtered"]
        for mode in ["legacy-array"] if args.legacy_array else modes:
            try:
                print(dumps(check(host, mode, cli, args.rows)), flush=True)
            except (ValueError, subprocess.SubprocessError, OSError) as exc:
                cause = str(exc) if type(exc) is ValueError else type(exc).__name__
                p.error(f"{host} {mode}: {cause}")


if __name__ == "__main__":
    main()
