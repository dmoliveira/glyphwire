"""Run a complete CI tool loop with the optional Python SDK and loopback llama.cpp."""

import argparse
import asyncio
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from contextlib import AsyncExitStack
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire._json import dump
from glyphwire.records import counter

from .ci_tool import SUITES
from .codex_client import isolated
from .live import schedule, signature, stamp
from .local import Local
from .workflow import ARMS, SEED, SYSTEM, cases, digest, packet, scored


class Events:
    """Record application data and usage only. Never log URLs, HTTP headers or credentials."""

    def __init__(self, port):
        self.trace = []
        self.url = f"http://127.0.0.1:{port}/v1"

    async def before(self, request):
        if str(request.url) != self.url + "/chat/completions":
            raise ValueError("unexpected destination")
        self.start = time.perf_counter_ns()
        self.request = json.loads(request.content)
        if set(self.request) - {
            "messages",
            "model",
            "tools",
            "temperature",
            "max_tokens",
            "max_completion_tokens",
            "stream",
            "seed",
            "cache_prompt",
            "parallel_tool_calls",
            "tool_choice",
            "store",
            "stream_options",
            "n",
        }:
            raise ValueError("unexpected SDK fields: " + ", ".join(sorted(self.request)))

    async def after(self, response):
        await response.aread()
        elapsed = (time.perf_counter_ns() - self.start) / 1e6
        if response.status_code != 200:
            raise ValueError(f"local inference returned {response.status_code}")
        data = response.json()
        t = data["timings"]
        u = data["usage"]
        choice = data["choices"][0]
        msg = choice["message"]
        calls = msg.get("tool_calls") or []
        text = msg.get("content") or ""
        visible = text if not calls else dump([c["function"] for c in calls])
        self.trace.append(
            dict(
                input=u["prompt_tokens"],
                output=u["completion_tokens"],
                cached=u.get("prompt_tokens_details", {}).get("cached_tokens", 0),
                prefill_ms=t["prompt_ms"],
                decode_ms=t["predicted_ms"],
                wall_ms=round(elapsed, 3),
                response=visible,
                content=text,
                calls=calls,
                stop=choice["finish_reason"],
                constraint_bytes=0,
                prompt_sha256=digest(self.request),
                request=self.request,
            )
        )


async def run(args, cli, root):
    import httpx2
    from agents import (
        Agent,
        AsyncOpenAI,
        MaxTurnsExceeded,
        ModelBehaviorError,
        ModelSettings,
        OpenAIChatCompletionsModel,
        RunConfig,
        Runner,
        set_tracing_disabled,
    )
    from agents.mcp import MCPServerStdio

    set_tracing_disabled(True)

    class Client(MCPServerStdio):
        async def call_tool(self, tool_name, arguments, meta=None):
            start = time.perf_counter_ns()
            event = dict(tool=tool_name, arguments=arguments, success=False)
            self.reads.append(event)
            try:
                result = await super().call_tool(tool_name, arguments, meta)
                text = result.content[0].text
                event.update(
                    success=not result.is_error and text != "Unknown suite or build",
                    sha256=digest(text),
                    length=len(text.encode()),
                )
                return result
            finally:
                event["us"] = (time.perf_counter_ns() - start) // 1000

    props = Local().request("/props")
    if props["total_slots"] != 1:
        raise ValueError("run with a single slot")
    tasks = cases(24, SEED, SUITES, 0)
    warm = cases(1, 31277, SUITES, 0)[0]
    steps = list(schedule(tasks, ARMS, SEED, 1))
    data = root / "builds.json"
    samples = {str(t.build): t.rows for t in [*tasks, warm]}
    if len(samples) != len(tasks) + 1:
        raise ValueError("duplicate build numbers")
    data.write_text(dump(samples))
    home = root / "home"
    home.mkdir()
    env = isolated(home)
    config = dict(
        layout="workflow",
        seed=SEED,
        n=24,
        start=0,
        families=list(SUITES),
        arms=ARMS,
        cycles=1,
        constrained=False,
        cache=False,
        expected=len(steps),
        cases_sha256=signature(tasks),
        model=Path(props["model_path"]).name,
        build=props["build_info"],
        ctx=props["default_generation_settings"]["n_ctx"],
        platform=f"{platform.system()} {platform.release()} {platform.machine()}",
        python=platform.python_version(),
        tiktoken=version("tiktoken"),
        temperature=0,
        generation_seed=72,
        max_tokens=96,
        max_turns=3,
        transport=dict(
            client="openai-agents " + version("openai-agents"),
            mcp=version("mcp"),
            openai=version("openai"),
            adapter=subprocess.check_output(
                [cli, "--version"], text=True, cwd=root, env=env
            ).strip(),
        ),
    )
    key = Path(os.getenv("GLYPHWIRE_KEY_FILE", ".local/bench.key")).read_text().strip()
    events = Events(int(os.getenv("PORT", "18736")))
    count = counter()
    async with AsyncExitStack() as stack:
        http = httpx2.AsyncClient(
            follow_redirects=False,
            trust_env=False,
            timeout=120,
            event_hooks={"request": [events.before], "response": [events.after]},
        )
        api = AsyncOpenAI(
            api_key=key, base_url=events.url, timeout=120, max_retries=0, http_client=http
        )
        stack.push_async_callback(api.close)
        model = OpenAIChatCompletionsModel(model="glyphwire-local", openai_client=api)
        clients, agents = {}, {}
        for arm in ARMS:
            cmd = [
                sys.executable,
                "-I",
                "-S",
                str(Path(__file__).with_name("ci_tool.py").resolve()),
                str(data),
                arm,
            ]
            if arm == "wire":
                cmd = [
                    cli,
                    "mcp",
                    "--tool",
                    "unit_log=labels",
                    "--tool",
                    "roundtrip_log=labels",
                    "--",
                    *cmd,
                ]
            client = Client(
                params=dict(command=cmd[0], args=cmd[1:], env=env, cwd=root),
                name="ci",
                cache_tools_list=True,
                client_session_timeout_seconds=90,
            )
            clients[arm] = await stack.enter_async_context(client)
            client.reads = []
            tools = await client.list_tools()
            if [tool.name for tool in tools] != [s + "_log" for s in SUITES]:
                raise ValueError("tool discovery failed")
            agents[arm] = Agent(
                name="CI",
                instructions=SYSTEM,
                model=model,
                mcp_servers=[client],
                model_settings=ModelSettings(
                    temperature=0, max_tokens=96, extra_body={"cache_prompt": False, "seed": 72}
                ),
            )
            expected = packet(warm, arm, count)
            for _ in range(8):
                actual = await client.call_tool("unit_log", {"build": warm.build})
                if actual.content[0].text == expected:
                    break
            else:
                raise ValueError("warm-up packet mismatch")

        async def attempt(t, arm):
            events.trace = []
            client = clients[arm]
            client.reads = []
            response = error = ""
            start = time.perf_counter_ns()
            try:
                result = await Runner.run(
                    agents[arm], t.request, max_turns=3, run_config=RunConfig(tracing_disabled=True)
                )
                response = result.final_output or ""
            except MaxTurnsExceeded:
                error = "turn_limit"
            except ModelBehaviorError:
                error = "model_error"
            row = scored(t, arm, events.trace, client.reads, response, error)
            row["trace"][-1]["invalid"] = row["invalid"]
            row["elapsed_seconds"] = round((time.perf_counter_ns() - start) / 1e9, 6)
            return row

        for arm in ARMS:
            obs = await attempt(warm, arm)
            print(
                "Warm-up",
                arm,
                obs["outcome"],
                obs["turns"],
                obs["tool_calls"],
                obs["prompt_tokens"],
                flush=True,
            )
            if args.smoke:
                print("Synthetic trace", dump(obs), flush=True)
        if args.smoke:
            return
        args.out.mkdir(exist_ok=False, parents=True)
        config["started"] = stamp()
        (args.out / "config.json").write_text(json.dumps(config, indent=2) + "\n")
        with (args.out / "observations.jsonl").open("x") as stream:
            for i, (t, arm, rep, pos) in enumerate(steps):
                row = await attempt(t, arm)
                row.update(rep=rep, pos=pos, index=i, utc=stamp())
                print(dump(row), file=stream, flush=True)
                print(
                    i + 1,
                    "/",
                    len(steps),
                    t.key,
                    arm,
                    row["outcome"],
                    row["turns"],
                    row["elapsed_seconds"],
                    flush=True,
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="glyphwire")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--smoke", action="store_true")
    group.add_argument("--out", type=Path)
    args = parser.parse_args()
    cli = shutil.which(args.cli)
    if not cli or (args.out and args.out.exists()):
        parser.error("install glyphwire with tokens and use a new output directory")
    os.environ["OPENAI_AGENTS_DISABLE_TRACING"] = "1"
    with TemporaryDirectory(prefix="gw-ci-") as tmp:
        asyncio.run(run(args, str(Path(cli).resolve()), Path(tmp).resolve()))


if __name__ == "__main__":
    main()
