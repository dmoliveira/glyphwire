"""Fixed final-turn policies on recorded job attempts, with a short literal control."""

import hashlib
import json
from dataclasses import dataclass

from examples.actions_read import answer
from examples.reply_profile import PROMPTS
from glyphwire import ReadReply
from glyphwire._json import dump, load
from glyphwire.reads import defer

from .actions_report import CASES, ROOT, compatible, oracle, validate
from .actions_sample import PROJECTS, TRANSFER_PROJECTS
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
HOLD_KINDS = ("ambiguous", "unavailable")


def archive(transfer):
    return ROOT / "transfer-attempts.jsonl" if transfer else SOURCE


def selected(model, transfer):
    if not transfer:
        return None
    saved = json.loads((ROOT / f"plan-{model}.json").read_bytes())
    if saved["runtime"]["model_sha256"] != MODEL_HASHES[model] or saved["selected"] not in PROMPTS:
        raise ValueError("no approved format")
    return saved["selected"]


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


def pages(transfer=False):
    raw = archive(transfer).read_bytes()
    if not transfer and (
        hashlib.sha256(raw).hexdigest()
        != json.loads((ROOT / "actions.json").read_bytes())["source"]
    ):
        raise ValueError("the workflow archive changed")
    jobs = [load(line.decode()) for line in raw.splitlines()]
    validate(jobs, TRANSFER_PROJECTS if transfer else PROJECTS)
    return jobs


def cases(transfer=False):
    output = []
    for row in pages(transfer):
        run, attempt, response = row["run"], row["attempt"], row["response"]
        valid = compatible(run, attempt, response)
        for state, questions in CASES.items():
            for mode, text in enumerate(questions):
                expected = oracle(response["jobs"], state, mode) if valid else None
                result = answer(run, attempt, response, text)
                if expected is None:
                    if result["status"] != "defer":
                        raise ValueError("did not hold an ambiguous ID")
                    kind = "ambiguous" if valid else "unavailable"
                else:
                    if result != expected:
                        raise ValueError("adapter differs from the direct loop")
                    if mode:
                        kind = "id" if expected["status"] == "answer" else "missing"
                    else:
                        kind = "positive_count" if expected["value"] else "zero_count"
                key = f"job-{run}-{attempt}-{state}-{mode}"
                output.append(Query(key, run, attempt, text, kind, result))
    if (
        not output
        or len({x.key for x in output}) != len(output)
        or (not transfer and len(output) != 600)
    ):
        raise ValueError("not the approved sample")
    return output


def manifest(tasks, model, version, build, transfer=False):
    policy = selected(model, transfer)
    data = dict(
        tasks=signature(tasks),
        archive=hashlib.sha256(archive(transfer).read_bytes()).hexdigest(),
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

    if transfer:
        data.update(selected=policy, pointer_system=PROMPTS[policy])
        locked = json.loads((ROOT / f"plan-{model}.json").read_bytes())["runtime"]
        if any(locked[k] != data[k] for k in ("build", "client")):
            raise ValueError("selection belongs to another runtime")
    return data


def sequence(tasks):
    for t, arm, rep, pos in schedule(tasks, ARMS, SEED, 1):
        yield t, dict(task_id=t.key, kind=t.kind, arm=arm, rep=rep, pos=pos)


def messages(t, arm, verified, policy=None):
    if verified["status"] == "missing":
        text = "M"
    else:
        text = "A" if arm == "pointer" else str(verified["value"])
    prompt = SYSTEM
    if arm == "pointer" and policy is not None:
        prompt = PROMPTS[policy]
        if policy == "reference":
            text = verified["status"]
    return [
        {"role": "system", "content": prompt},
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


def decide(client, task, arm, text, policy=None):
    source = load(text)
    if arm == "direct" or source["status"] == "defer":
        return source, []
    ticket = ReadReply(source)
    runner = Agent(task, arm, client, None, layout="lookclient")
    runner.history = messages(task, arm, source, policy)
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
