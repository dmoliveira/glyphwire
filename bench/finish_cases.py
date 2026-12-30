"""Frozen inputs and output policies for the last-reply study."""

import random
from dataclasses import replace

from glyphwire import ReadReply
from glyphwire._json import dump, load
from glyphwire.reads import defer

from .agent import Agent
from .controls import FAMILIES, example
from .host import arguments
from .live import schedule, signature
from .read_pairs import SYSTEM, tasks
from .read_run import sha

SEEDS = (250301, 250303, 250307)
ORDER = 250309
ARMS = ("copy", "reference", "direct")
SYSTEM_ECHO = "Return the tool letter unchanged. Reply H to hold."
SYSTEM_REFERENCE = (
    "Select how the host displays its verified result. "
    "Reply A for answer, M for missing, H to hold. One letter only."
)


def cohorts():
    fresh = []
    for seed in SEEDS:
        for i in range(200):
            rng = random.Random(f"finish-1/{seed}/{i}")
            t = example(
                rng.choice(FAMILIES["grids"]), rng.randrange(12), rng.randrange(10**8, 10**9)
            )
            fresh.append(replace(t, key=f"next-{seed}-{i:03}"))
    return {"regression": tasks("fresh"), "new": fresh}


def manifest(groups):
    return {
        "cases": {k: signature(batch) for k, batch in groups.items()},
        "arms": list(ARMS),
        "seed": ORDER,
        "copy": SYSTEM,
        "reference": SYSTEM_REFERENCE,
        "parameters": {"temperature": 0, "seed": 72, "max_tokens": 96, "cache": False},
    }


def sequence(groups):
    for group, batch in groups.items():
        for t, arm, rep, pos in schedule(batch, ARMS, ORDER, 1):
            yield t, {"group": group, "task_id": t.key, "arm": arm, "rep": rep, "pos": pos}


def messages(t, arm, text, ticket):
    copy = arm == "copy"
    if copy:
        instruction = SYSTEM
        options = [*t.ids, "STOP"]
    else:
        instruction = SYSTEM_REFERENCE
        text = ticket.status
        options = ["A", "M", "H"]
        if arm == "echo":
            instruction = SYSTEM_ECHO
            text = {"answer": "A", "missing": "M"}[ticket.status]
    chat = [
        {"role": "system", "content": instruction},
        {"role": "user", "content": t.request},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "entries", "arguments": dump(arguments(t, "lookclient"))},
                }
            ],
        },
        {"role": "tool", "tool_call_id": "call_1", "name": "entries", "content": text},
    ]
    return chat, "root ::= " + " | ".join(dump(s) for s in options)


def decode(t, arm, ticket, turn):
    word = turn["response"].strip(" \t\n\r") if turn["stop"] == "stop" else None
    if arm in ("reference", "echo"):
        return ticket.finish(word)
    if word == "STOP":
        return {"status": "missing"}
    if word in t.ids:
        return {"status": "answer", "value": word}
    return defer("invalid")


def decide(client, t, arm, text):
    verified = load(text)
    if arm == "direct" or verified["status"] == "defer":
        return verified, []
    ticket = ReadReply(verified) if arm in ("reference", "echo") else None
    prompt, grammar = messages(t, arm, text, ticket)
    runner = Agent(t, arm, client, None, layout="lookclient")
    runner.history = prompt
    runner.sessions.append([])
    _, trace = runner.generate(grammar)
    return decode(t, arm, ticket, trace), [trace]


def truth(t):
    return (
        {"status": "answer", "value": t.expected.ref} if t.expected.ref else {"status": "missing"}
    )


def fingerprint(text):
    return {"bytes": len(text.encode()), "sha256": sha(text.encode())}
