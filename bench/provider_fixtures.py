"""Narrow scripted endpoints for Gemini, OpenCode and Copilot CLI. Only request the read-only demo."""

import json

GEMINI = "mcp_glyphwire_checks"
OPEN = "glyphwire_checks"
COPILOT = "glyphwire-checks"
COPILOT_HOSTS = ("copilot", "copilot-only")
CHAT = {"opencode": OPEN, "copilot": COPILOT, "copilot-only": COPILOT}
START = "<untrusted_context>\n"
END = "\n</untrusted_context>"


def dump(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def function(host, op="checks"):
    if op not in ("checks", "verified_read"):
        raise ValueError("unexpected tool")
    base = {"gemini": GEMINI, **CHAT}.get(host, "mcp__glyphwire__checks")
    return base.removesuffix("checks") + op


def gemini_reply(msg, op="checks"):
    target = function("gemini", op)
    parts = [p for m in msg["contents"] for p in m["parts"]]
    calls = [p["functionCall"] for p in parts if "functionCall" in p]
    results = [p["functionResponse"] for p in parts if "functionResponse" in p]
    if len(calls) != 1 or len(results) != 1:
        raise ValueError("expected one Gemini function call and response")
    call, reply = calls[0], results[0]
    if (
        call["name"] != target
        or call.get("args", {}) != {}
        or reply["name"] != target
        or call["id"] != reply["id"]
        or reply["id"] != "gwtest"
    ):
        raise ValueError("unexpected Gemini call or result")
    return reply["response"]


def gemini_legacy_error(msg):
    reply = gemini_reply(msg)
    detail = dump(reply.get("error", ""))
    if set(reply) != {"error"} or not all(
        key in detail for key in ("structuredContent", "record", "invalid_type")
    ):
        raise ValueError("expected the array validation error")


def gemini_text(msg, op="checks"):
    reply = gemini_reply(msg, op)
    if set(reply) != {"output"}:
        raise ValueError("unexpected Gemini result")
    value = reply["output"]
    if not (type(value) is str and value.startswith(START) and value.endswith(END)):
        raise ValueError("Gemini untrusted context boundary changed")
    return value[len(START) : -len(END)]


def chat_text(msg, tool):
    calls = [
        t for m in msg["messages"] if m["role"] == "assistant" for t in m.get("tool_calls", [])
    ]
    replies = [m for m in msg["messages"] if m["role"] == "tool"]
    if len(calls) != 1 or len(replies) != 1:
        raise ValueError("expected one chat tool call and response")
    call, reply = calls[0], replies[0]
    if (
        call.get("type") != "function"
        or call["id"] != reply["tool_call_id"]
        or call["id"] != "call_ci"
        or call["function"]["name"] != tool
        or json.loads(call["function"]["arguments"]) != {}
        or type(reply["content"]) is not str
    ):
        raise ValueError("unexpected chat call or result")
    return reply["content"]


def gemini_events(last, *, rejected=False, op="checks", final="ID 7"):
    part = (
        {"text": "REJECTED" if rejected else final}
        if last
        else {"functionCall": {"name": function("gemini", op), "args": {}, "id": "gwtest"}}
    )
    data = {
        "candidates": [
            {"content": {"role": "model", "parts": [part]}, "finishReason": "STOP", "index": 0}
        ],
        "usageMetadata": {"promptTokenCount": 2, "candidatesTokenCount": 1, "totalTokenCount": 3},
    }
    return ("data: " + dump(data) + "\n\n").encode()


def chat_events(tool, last, extra=False, final="ID 7"):
    main = dict(
        id="chatcmpl-ci", object="chat.completion.chunk", model="tester", created=1780000000
    )
    if extra or last:
        answer = {"role": "assistant", "content": "Review checks" if extra else final}
        finish = "stop"
    else:
        answer = {
            "role": "assistant",
            "tool_calls": [
                {
                    "index": 0,
                    "id": "call_ci",
                    "type": "function",
                    "function": {"name": tool, "arguments": "{}"},
                }
            ],
        }
        finish = "tool_calls"
    usage = {"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3}
    frames = [
        dict(**main, choices=[dict(index=0, delta=answer, finish_reason=None)]),
        dict(**main, choices=[dict(index=0, delta={}, finish_reason=finish)], usage=usage),
    ]
    return ("".join("data: " + dump(f) + "\n\n" for f in frames) + "data: [DONE]\n\n").encode()


def configure(host, spec, url, home, project, env, op="checks"):
    target = function(host, op)
    if host in COPILOT_HOSTS:
        cfg = home / ".copilot"
        cfg.mkdir(exist_ok=True)
        env.update(
            COPILOT_HOME=str(cfg),
            COPILOT_MODEL="gw-local",
            COPILOT_PROVIDER_BASE_URL=url + "/v1",
            COPILOT_PROVIDER_TYPE="openai",
            COPILOT_PROVIDER_API_KEY="loopback-fixture",
            COPILOT_PROVIDER_WIRE_API="completions",
            COPILOT_TELEMETRY_DISABLED="true",
        )
        if op not in spec["tools"]:
            raise ValueError("missing Copilot demo tool")
        spec.update(tools=[op], env={"TIKTOKEN_CACHE_DIR": env["TIKTOKEN_CACHE_DIR"]})
        (cfg / "mcp-config.json").write_text(dump({"mcpServers": {"glyphwire": spec}}))
        return [
            "copilot",
            "--disable-builtin-mcps",
            "--disable-client-telemetry",
            "--no-auto-update",
            "--no-ask-user",
            "--no-bash-env",
            "--sync-session=off",
            "--trust-folder",
            "--name",
            "Local demo",
            f"--allow-tool=glyphwire({op})",
            *(["--available-tools=" + target] if host == "copilot-only" else []),
            "-p",
        ]
    if host == "gemini":
        cfg = home / ".gemini"
        cfg.mkdir(exist_ok=True)
        env.update(
            GEMINI_CLI_NO_UPDATE="1", GEMINI_API_KEY="loopback-fixture", GOOGLE_GEMINI_BASE_URL=url
        )
        spec.update(
            includeTools=[op],
            trust=True,
            env={"TIKTOKEN_CACHE_DIR": env["TIKTOKEN_CACHE_DIR"]},
        )
        settings = dict(
            mcpServers={"glyphwire": spec},
            security={"auth": {"selectedType": "gemini-api-key"}},
            tools={"core": [target]},
            telemetry={"enabled": False},
            model={"maxSessionTurns": 3},
        )
        (cfg / "settings.json").write_text(dump(settings))
        (cfg / "trustedFolders.json").write_text(dump({str(project): "TRUST_FOLDER"}))
        return ["gemini", "--model", "gemini-2.5-flash", "--output-format", "json", "--prompt"]
    if host != "opencode":
        raise ValueError("unexpected client")
    env.update(
        OPENCODE_DISABLE_AUTOUPDATE="1",
        OPENCODE_DISABLE_MODELS_FETCH="true",
        GW_FIXTURE_LOCAL="loopback-fixture",
    )
    spec["environment"] = {"TIKTOKEN_CACHE_DIR": env["TIKTOKEN_CACHE_DIR"]}
    provider = {
        "name": "Local fixture",
        "env": ["GW_FIXTURE_LOCAL"],
        "package": "@opencode/ai/providers/openai-compatible",
        "settings": {"baseURL": url + "/v1"},
        "models": {"tester": {"name": "Tester"}},
    }
    settings = dict(
        mcp={"servers": {"glyphwire": spec}},
        providers={"gwfixture": provider},
        permissions=[
            {"action": "*", "resource": "*", "effect": "deny"},
            {"action": target, "resource": "*", "effect": "allow"},
        ],
    )
    (project / "opencode.json").write_text(dump(settings))
    return ["opencode", "run", "--model", "gwfixture/tester", "--format", "json"]
