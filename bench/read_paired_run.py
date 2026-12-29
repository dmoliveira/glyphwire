"""Matched Codex MCP calls on Qwen and on two local alternatives. Use a temporary home."""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from glyphwire import ReadContract, lookup
from glyphwire._json import dump, load

from .codex_client import connected, isolated
from .controls import example, original
from .host import arguments
from .live import signature
from .local import Local
from .read_pairs import ARMS, SYSTEM, TASKS, sequence, source, tasks
from .read_run import MODEL_HASHES, ROOT, read_records, sha
from .records import Extractor

OUT = ROOT / "pairs"


def produce(t):
    plan, table = source(t)
    reference = ReadContract(plan).receipt(table)
    return plan, table, reference


def packet(t, arm):
    if arm in ("original", "local_lookup"):
        return original(t)
    plan, table, receipt = produce(t)
    return dump(ReadContract(plan).verify(table, receipt))


def render(text):
    obj = load(text)
    if obj == {"status": "missing"}:
        return "STOP"
    if set(obj) == {"status", "value"} and obj["status"] == "answer" and type(obj["value"]) is str:
        return obj["value"]
    raise ValueError("unrecognized or deferred reply")


class Client(Local):
    def __init__(self, invoke):
        super().__init__()
        self.invoke = invoke
        self.last = None

    def read_fixture(self, t, arm, layout):
        start = time.perf_counter_ns()
        mode = "plain" if arm in ("original", "local_lookup") else "checked"
        text = self.invoke(mode, "entries", **arguments(t, layout))
        self.last = (text, time.perf_counter_ns() - start)
        return text


class Decision(Extractor):
    def prepare(self, t, arm, count):
        if arm not in ARMS[:2]:
            raise ValueError("unexpected model arm")
        text = self.client.read_fixture(t, arm, self.layout)
        self.tool_calls += 1
        return [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": t.request},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {
                            "name": "entries",
                            "arguments": dump(arguments(t, self.layout)),
                        },
                    }
                ],
            },
            {"role": "tool", "tool_call_id": "call_1", "name": "entries", "content": text},
        ], arm


def step(client, t, arm):
    client.last = None
    if arm in ("original", "verified"):
        row = Decision(t, arm, client, None, layout="lookclient").run()
    else:
        start = time.perf_counter_ns()
        text = client.read_fixture(t, arm, "lookclient")
        if arm == "local_lookup":
            value = lookup(load(text), arguments(t, "lookclient")["where"]) or "STOP"
        else:
            value = render(text)
        elapsed = time.perf_counter_ns() - start
        row = dict(
            task_id=t.key,
            arm=arm,
            value=value,
            tool_calls=1,
            turns=0,
            passed=value == (t.expected.ref or "STOP"),
            elapsed_seconds=elapsed / 1e9,
        )
    raw, delta = client.last
    row.update(tool_ns=delta, content_bytes=len(raw.encode()), content_sha256=sha(raw.encode()))
    return row


def run(smoke=False):
    both = {group: tasks(group) for group in TASKS}
    warm = example("delivery", 137, 987121)
    all_tasks = [warm, *[t for cases in both.values() for t in cases]]
    if len({t.key for t in all_tasks}) != len(all_tasks):
        raise ValueError("duplicate task key")
    started = time.perf_counter()
    data = {t.key: produce(t) for t in all_tasks}
    producer = time.perf_counter() - started
    previous = json.loads(Path("results/coder-lookup/config.json").read_text())
    if signature(both["previous"]) != previous["cases_sha256"]:
        raise ValueError("changed lookup cases")
    with TemporaryDirectory(prefix="gw-client-") as tmp:
        root = Path(tmp).resolve()
        home, project = root / "home", root / "project"
        home.mkdir()
        project.mkdir()
        env = isolated(home)
        # A background marketplace refresh can outlive an isolated app-server.
        env.update(GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0")
        Path(env["CODEX_HOME"]).mkdir()
        raw = root / "original.json"
        raw.write_text(dump({t.key: original(t) for t in all_tasks}))
        stored = root / "checked.json"
        stored.write_text(dump(data))
        servers = {
            "plain": (
                [
                    sys.executable,
                    "-I",
                    str(Path(__file__).with_name("host_fixture.py").resolve()),
                    str(raw),
                ],
                "entries",
            ),
            "checked": (
                [
                    sys.executable,
                    "-I",
                    str(Path(__file__).with_name("read_fixture.py").resolve()),
                    str(stored),
                ],
                "entries",
            ),
        }
        client_version = subprocess.check_output(
            ["codex", "--version"], env=env, cwd=project, text=True, timeout=90
        ).strip()
        before = time.perf_counter()
        with connected(project, env, servers) as (_, invoke):
            startup = time.perf_counter() - before
            client = Client(invoke)
            for arm in ARMS:
                if client.read_fixture(warm, arm, "lookclient") != packet(warm, arm):
                    raise ValueError("bad warmup")
            print(
                client_version,
                "startup s",
                round(startup, 2),
                "producer s",
                round(producer, 2),
                flush=True,
            )
            if smoke:
                for t in [group[0] for group in both.values()]:
                    for arm in ARMS[2:]:
                        if not step(client, t, arm)["passed"]:
                            raise ValueError("client smoke failed")
                print("MCP_READ_SMOKE_OK")
                return
            info = client.request("/props")
            client.client.close()
            with Path(info["model_path"]).open("rb") as model:
                checksum = hashlib.file_digest(model, "sha256").hexdigest()
            if info["total_slots"] != 1 or checksum != MODEL_HASHES["coder"]:
                raise ValueError("unexpected model")
            meta = dict(
                client=client_version,
                model_sha256=checksum,
                build=info["build_info"],
                cases={g: signature(batch) for g, batch in both.items()},
                system=SYSTEM,
                model_parameters={"temperature": 0, "seed": 72, "max_tokens": 96, "cache": False},
            )
            OUT.mkdir(parents=True, exist_ok=True)
            config = OUT / "environment.json"
            if config.exists() and json.loads(config.read_text()) != meta:
                raise ValueError("profile changed")
            config.write_text(json.dumps(meta, indent=2) + "\n")
            warm_start = time.perf_counter()
            for arm in ARMS:
                step(client, warm, arm)
            with (OUT / "sessions.jsonl").open("a") as sessions:
                sessions.write(
                    dump(
                        dict(
                            producer_seconds=producer,
                            startup_seconds=startup,
                            warmup_seconds=time.perf_counter() - warm_start,
                        )
                    )
                    + "\n"
                )
            dest = OUT / "observations.jsonl"
            prior = read_records(dest) if dest.exists() else []
            with dest.open("a") as output:
                for index, (group, t, arm, rep, pos) in enumerate(sequence()):
                    if index < len(prior):
                        row = prior[index]
                        if (row["group"], row["task_id"], row["arm"], row["rep"], row["pos"]) != (
                            group,
                            t.key,
                            arm,
                            rep,
                            pos,
                        ):
                            raise ValueError("invalid resume point")
                        continue
                    try:
                        row = step(client, t, arm)
                    except Exception as exc:
                        with (OUT / "stops.jsonl").open("a") as errors:
                            errors.write(dump(dict(index=index, error=type(exc).__name__)) + "\n")
                        raise
                    row.update(group=group, rep=rep, pos=pos)
                    output.write(dump(row) + "\n")
                    output.flush()
                    if (index + 1) % 80 == 0:
                        print(index + 1, flush=True)
            print("PAIRED_READS_COMPLETE")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--smoke", action="store_true")
    run(p.parse_args().smoke)
