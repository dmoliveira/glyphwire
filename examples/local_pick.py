"""A live, read-only demo with a fixed toy workspace. No tools execute outside memory."""

import argparse

from bench.local import Local
from glyphwire import Action, Slots, encode

FILES = {
    "A": ("cache.py", "def expired(age):\n    return age > 60"),
    "B": ("invoice.py", "def tax(price):\n    return price // 10"),
    "C": ("users.py", "def visible(user):\n    return user.active"),
}


def run(client, request):
    offered = tuple(Action("read", ref) for ref in FILES) + (Action("hold"),)
    labels = Slots(offered)
    choices = "\n".join(f"{labels.code(a)} = read {FILES[a.ref][0]}" for a in offered[:-1])
    system = (
        "You route read-only requests. Choose one label. Output that label alone.\n"
        + choices
        + "\nSTOP = unavailable or not a read request."
    )
    response = client.chat(
        [{"role": "system", "content": system}, {"role": "user", "content": request}],
        grammar=labels.gbnf,
    )
    choice = response["choices"][0]
    if choice["finish_reason"] != "stop":
        raise ValueError("incomplete reply")
    reply = choice["message"]["content"]
    a = labels.accept(reply.strip(" \r\t\n"))
    if a.op == "hold":
        return reply, encode(a), "Held without opening a file.", response["usage"]
    # The only allowed effect is a lookup in a literal dictionary.
    path, contents = FILES[a.ref]
    return reply, encode(a), path + "\n" + contents, response["usage"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("request", nargs="?", default="Read invoice.py.")
    request = p.parse_args().request
    reply, fixed, data, usage = run(Local(), request)
    print("User", request)
    print("Local reply", reply)
    print("Fixed handoff", fixed)
    print("Host result", data, sep="\n")
    print("Tokens", usage)
