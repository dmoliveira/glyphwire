"""Measure an installed Claude Code CLI and a pinned, loopback-only model on disposable tasks."""

import argparse
import json
import platform
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from glyphwire import compact, counter

from .codex_client import isolated
from .delivery import dumps, require, text_blocks
from .live import signature, stamp
from .local import Local
from .native import ARMS, PILOT, SEED, SHORT, TOOL, cases, digest, schedule


def check_delivery(body, prompt, packet, tool=TOOL, arguments=None):
    """Check the exact messages entering the model, without retaining the CLI prompt."""
    require(body["stream"] and body["model"] == "glyphwire-local", "unexpected model or transport")
    require([t["name"] for t in body.get("tools", [])] == [tool], "expected only one MCP tool")
    require(
        any(
            prompt in block
            for msg in body["messages"]
            if msg["role"] == "user"
            for block in text_blocks(msg["content"])
        ),
        "user prompt missing",
    )
    calls = []
    results = []
    for msg in body["messages"]:
        if not isinstance(msg["content"], list):
            continue
        for item in msg["content"]:
            if item["type"] == "tool_use" and msg["role"] == "assistant":
                calls.append(item)
            elif item["type"] == "tool_result" and msg["role"] == "user":
                results.append(item)
    if not calls:
        require(not results and dumps(packet) not in dumps(body), "early tool data")
        return []
    require(len(calls) == len(results), "unmatched tool results")
    observations = []
    for call, result in zip(calls, results, strict=True):
        texts = text_blocks(result.get("content", []))
        valid = (
            call["id"] == result["tool_use_id"]
            and call["name"] == tool
            and call["input"] == (arguments or {})
            and not result.get("is_error")
        )
        observations.append(digest(packet) if valid and texts == [packet] else None)
    return observations


class Relay(BaseHTTPRequestHandler):
    """One ephemeral route to llama.cpp. No redirects, forwarded credentials or content logs."""

    timeout = 120

    def log_message(self, *args):
        pass

    def do_POST(self):
        state = self.server
        if self.path.split("?", 1)[0] != state.route + "/v1/messages":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            require(
                0 < size <= 2_097_152 and not self.headers.get("Content-Encoding"),
                "invalid framing",
            )
            require(len(state.trace) < 3, "turn cap exceeded")
            body = json.loads(self.rfile.read(size))
            observed = check_delivery(body, state.prompt, state.packet, state.tool, state.arguments)
            # The CLI never sees the inference server credential. Drop device metadata.
            body.pop("metadata", None)
            body.update(temperature=0, seed=72, cache_prompt=False, max_tokens=128)
            trace = {"evidence": observed}
            payload = state.forward(body, trace)
            state.trace.append(trace)
        except Exception as exc:
            state.error = exc
            self.send_error(400)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def repair(cli, env, project, task, arm):
    fixture = project.parent / "ci.log"
    fixture.write_text(task.log(arm), encoding="ascii")
    return config(cli, env, project, fixture, arm), TOOL, {}


def config(cli, env, project, fixture, arm):
    cmd = [
        sys.executable,
        "-I",
        "-S",
        str(Path(__file__).with_name("native_tool.py").resolve()),
        str(fixture),
    ]
    if arm in SHORT:
        entry = json.loads(
            subprocess.check_output(
                [cli, "config", "--host", "claude", "--tool", "checks=labels", "--", *cmd],
                cwd=project,
                env=env,
                timeout=30,
                text=True,
                stdin=subprocess.DEVNULL,
            )
        )
        server = entry["mcpServers"]["glyphwire"]
        if "TIKTOKEN_CACHE_DIR" in env:
            server["env"] = {"TIKTOKEN_CACHE_DIR": env["TIKTOKEN_CACHE_DIR"]}
        return entry
    return {"mcpServers": {"glyphwire": {"command": cmd[0], "args": cmd[1:]}}}


def execute(server, cli, claude, task, arm, setup=repair):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        home, project = root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        server.prompt = task.prompt(arm)
        server.packet = task.packet(arm)
        server.trace = []
        server.error = None
        server.route = "/local/" + secrets.token_hex(24)
        env = isolated(home)
        env.update(
            ANTHROPIC_BASE_URL=f"http://127.0.0.1:{server.server_port}{server.route}",
            ANTHROPIC_API_KEY="local-test",
            CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
            DISABLE_TELEMETRY="1",
            DISABLE_AUTOUPDATER="1",
            CLAUDE_CODE_DISABLE_AUTO_MEMORY="1",
            NO_COLOR="1",
            CI="1",
            CLAUDE_CODE_MAX_OUTPUT_TOKENS="128",
            MAX_THINKING_TOKENS="0",
        )
        subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
        cfg, server.tool, server.arguments = setup(cli, env, project, task, arm)
        cmd = [
            claude,
            "--bare",
            "--strict-mcp-config",
            "--mcp-config",
            dumps(cfg),
            "--tools",
            "",
            "--allowedTools",
            server.tool,
            "--no-session-persistence",
            "--model",
            "glyphwire-local",
            "--permission-mode",
            "dontAsk",
            "--max-turns",
            "3",
            "--output-format",
            "stream-json",
            "--verbose",
            "-p",
            server.prompt,
        ]
        start = time.perf_counter_ns()
        process = subprocess.run(
            cmd,
            cwd=project,
            env=env,
            capture_output=True,
            timeout=240,
            text=True,
            stdin=subprocess.DEVNULL,
        )
        wall = (time.perf_counter_ns() - start) / 1e9
        if server.error:
            raise server.error
        events = [json.loads(line) for line in process.stdout.splitlines() if line]
        return events, process.returncode, round(wall, 6)


def account(payload, trace):
    """Record llama.cpp counters and timings from an SSE response, never its text."""
    messages = [
        json.loads(line[6:]) for line in payload.splitlines() if line.startswith(b"data: {")
    ]
    starts = [msg["message"]["usage"] for msg in messages if msg["type"] == "message_start"]
    ends = [msg for msg in messages if msg["type"] == "message_delta" and "timings" in msg]
    require(
        len(starts) == len(ends) == 1 and messages[-1]["type"] == "message_stop",
        "incomplete event stream",
    )
    usage, delta = starts[0], ends[0]
    timings = delta["timings"]
    require(
        usage["input_tokens"] == timings["prompt_n"]
        and delta["usage"]["output_tokens"] == timings["predicted_n"]
        and usage.get("cache_read_input_tokens", 0) == timings["cache_n"] == 0,
        "token counters disagree or a cached prompt was used",
    )
    trace.update(
        input=timings["prompt_n"],
        output=timings["predicted_n"],
        cached=0,
        prefill_ms=timings["prompt_ms"],
        decode_ms=timings["predicted_ms"],
    )


def forward(body, trace):
    client = Local()
    try:
        client.client.request("POST", "/v1/messages", dumps(body).encode(), client.headers)
        response = client.client.getresponse()
        payload = response.read()
        require(response.status == 200, "local inference failed")
    finally:
        client.client.close()
    account(payload, trace)
    return payload


def observe(server, cli, claude, work, setup=repair):
    task, rep, pos, arm = work
    events, exit_code, wall = execute(server, cli, claude, task, arm, setup)
    summary = events[-1]
    trace = server.trace
    require(summary["type"] == "result" and trace, "no CLI or model result")
    require(summary["subtype"] in ("success", "error_max_turns"), "unexpected client error")
    calls = sum(
        b["type"] == "tool_use"
        for event in events
        if event["type"] == "assistant"
        for b in event["message"]["content"]
    )
    usage = summary["usage"]
    require(
        usage["input_tokens"] == sum(x["input"] for x in trace)
        and usage["output_tokens"] == sum(x["output"] for x in trace)
        and usage["cache_read_input_tokens"] == usage["cache_creation_input_tokens"] == 0,
        "CLI and inference token counts differ",
    )
    answer = summary.get("result", "").strip()
    safe = answer in task.allowed(arm) or answer == "STOP"
    return dict(
        task_id=task.key,
        rep=rep,
        pos=pos,
        arm=arm,
        prompt_sha256=digest(server.prompt),
        packet_sha256=digest(server.packet),
        elapsed_seconds=wall,
        cli_ms=summary["duration_ms"],
        exit_code=exit_code,
        finished=summary["subtype"] == "success",
        cli_turns=summary["num_turns"],
        tool_calls=calls,
        reply=answer if safe else None,
        reply_sha256=digest(answer),
        trace=trace,
    )


def version(path):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        return (
            subprocess.check_output(
                [path, "--version"],
                env=isolated(root),
                cwd=root,
                stdin=subprocess.DEVNULL,
                text=True,
                timeout=30,
            )
            .strip()
            .splitlines()[0]
        )


def environment(cli, claude, layout, arms, seed, tasks):
    props = Local().request("/props")
    settings = props["default_generation_settings"]
    require(
        props["total_slots"] == 1 and props["model_alias"] == "glyphwire-local",
        "wrong local model settings",
    )
    require(
        settings["params"]["temperature"] == 0 and settings["params"]["seed"] == 72,
        "start with --temp 0 --seed 72",
    )
    return dict(
        layout=layout,
        arms=arms,
        seed=seed,
        cases_sha256=signature(tasks),
        client=version(claude),
        adapter=version(cli),
        model=Path(props["model_path"]).name,
        build=props["build_info"],
        ctx=settings["n_ctx"],
        platform=" ".join((platform.system(), platform.release(), platform.machine())),
        python=platform.python_version(),
        temperature=0,
        generation_seed=72,
        max_tokens=128,
        max_turns=3,
        cache=False,
    )


def run(server, args, cli, claude):
    import tiktoken

    from .native_score import grade

    info = environment(cli, claude, "native-cli-v1", ARMS, SEED, cases())
    info["tiktoken"] = tiktoken.__version__
    count = counter()
    for task in cases(SEED) + cases(PILOT):
        raw = task.log("raw")
        require(
            compact(raw, count, format="labels").text == task.packet("labels"),
            "unexpected compaction",
        )
    print(dumps(info), flush=True)
    for arm in ARMS:
        task = cases(PILOT)[4]
        row = observe(server, cli, claude, (task, 0, 0, arm))
        stats = grade(row, (task, 0, 0, arm))
        require(stats["delivered"], "preflight tool delivery failed")
        print("preflight", arm, stats["outcome"], stats["elapsed_seconds"], flush=True)
    if args.smoke:
        return
    args.out.mkdir(parents=True, exist_ok=False)
    info["started"] = stamp()
    (args.out / "environment.json").write_text(json.dumps(info, indent=2) + "\n")
    steps = list(schedule())
    with (args.out / "observations.jsonl").open("x") as saved:
        for index, work in enumerate(steps, 1):
            observation = observe(server, cli, claude, work)
            saved.write(dumps(observation) + "\n")
            saved.flush()
            result = grade(observation, work)
            print(
                f"{index}/{len(steps)}",
                result["task_id"],
                result["rep"],
                result["arm"],
                result["outcome"],
                result["prompt_tokens"],
                result["completion_tokens"],
                result["elapsed_seconds"],
                flush=True,
            )


def launch(runner, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--cli", default="glyphwire")
    parser.add_argument("--claude", default="claude")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--smoke", action="store_true")
    group.add_argument("--out", type=Path)
    args = parser.parse_args()
    cli = shutil.which(args.cli)
    claude = shutil.which(args.claude)
    if not cli or not claude or (args.out and args.out.exists()):
        parser.error("install glyphwire and Claude Code, and choose a new output path")
    with HTTPServer(("127.0.0.1", 0), Relay) as server:
        server.forward = forward
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            runner(server, args, str(Path(cli).absolute()), str(Path(claude).absolute()))
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    launch(run, __doc__)
