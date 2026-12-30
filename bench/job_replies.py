"""Fixed final-turn policies on recorded job attempts, with a short literal control."""

import hashlib
import json
from dataclasses import dataclass

from examples.actions_read import answer
from glyphwire import ReadReply
from glyphwire._json import dump, load
from glyphwire.reads import defer

from .actions_report import CASES, ROOT, oracle, validate
from .agent import Agent
from .live import schedule, signature
from .read_run import MODEL_HASHES

ARMS = ("literal", "pointer", "direct")
SEED = 412917
SYSTEM = "Return the tool text unchanged. Reply H to hold."
TOOL = "workflow_jobs"
GRAMMARS = {
    "literal": 'root ::= [0-9]{1,16} | "M" | "H"',
    "pointer": 'root ::= "A" | "M" | "H"',
}
SOURCE = ROOT / "attempts.jsonl"


@dataclass(frozen=True)
class Query:
    key: str
    run: int
    attempt: int
    request: str
    kind: str
    result: dict
    rows: tuple = ()

    def scope(self):
        return dict(run=self.run, attempt=self.attempt)

    def tool(self):
        return dict(**self.scope(), question=self.request)


def pages():
    raw = SOURCE.read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != json.loads((ROOT / "actions.json").read_bytes())["source"]
    ):
        raise ValueError("the workflow archive changed")
    jobs = [load(line.decode()) for line in raw.splitlines()]
    validate(jobs)
    return jobs


def cases():
    output = []
    for row in pages():
        run, attempt, response = row["run"], row["attempt"], row["response"]
        for state, questions in CASES.items():
            for mode, text in enumerate(questions):
                expected = oracle(response["jobs"], state, mode)
                result = answer(run, attempt, response, text)
                if expected is None:
                    if result["status"] != "defer":
                        raise ValueError("did not hold an ambiguous ID")
                    kind = "ambiguous"
                else:
                    if result != expected:
                        raise ValueError("adapter differs from the direct loop")
                    if mode:
                        kind = "id" if expected["status"] == "answer" else "missing"
                    else:
                        kind = "positive_count" if expected["value"] else "zero_count"
                key = f"job-{run}-{attempt}-{state}-{mode}"
                output.append(Query(key, run, attempt, text, kind, result))
    if len({x.key for x in output}) != 600:
        raise ValueError("not the approved sample")
    return output


def manifest(tasks, model, version, build):
    return dict(
        tasks=signature(tasks),
        archive=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        arms=list(ARMS),
        seed=SEED,
        system=SYSTEM,
        constraints=GRAMMARS,
        temperature=0,
        inference_seed=72,
        max_tokens=96,
        cache=False,
        model=model,
        model_sha256=MODEL_HASHES[model],
        client=version,
        build=build,
    )


def sequence(tasks):
    for t, arm, rep, pos in schedule(tasks, ARMS, SEED, 1):
        yield t, dict(task_id=t.key, kind=t.kind, arm=arm, rep=rep, pos=pos)


def messages(t, arm, verified):
    if verified["status"] == "missing":
        text = "M"
    else:
        text = "A" if arm == "pointer" else str(verified["value"])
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
                    "function": {"name": TOOL, "arguments": dump(t.tool())},
                }
            ],
        },
        {"role": "tool", "name": TOOL, "tool_call_id": "call_1", "content": text},
    ]


def decide(client, task, arm, text):
    source = load(text)
    if arm == "direct" or source["status"] == "defer":
        return source, []
    ticket = ReadReply(source)
    runner = Agent(task, arm, client, None, layout="lookclient")
    runner.history = messages(task, arm, source)
    shown = runner.history[-1]["content"]
    runner.sessions.append([])
    _, turn = runner.generate(GRAMMARS[arm])
    response = turn["response"].strip(" \t\r\n") if turn["stop"] == "stop" else None
    if arm == "literal":
        if response == shown:
            response = "A" if ticket.status == "answer" else "M"
        else:
            response = "H"
    return ticket.finish(response), [turn]


def unchecked(turn):
    """Descriptive replay only. Hold incomplete, non-canonical and malformed replies."""
    text = turn["response"].strip(" \t\r\n")
    if turn["stop"] == "stop":
        if text == "M":
            return {"status": "missing"}
        if text.isascii() and text.isdecimal() and len(text) <= 16 and str(int(text)) == text:
            return {"status": "answer", "value": int(text)}
    return defer("hold")
