"""Run the shortlist protocol. The only possible result is a proposal or a hold."""

import argparse

from bench.local import Local
from glyphwire import Selection

FILES = {"A": "src/coupons.py", "B": "src/invoice.py", "C": "src/users.py", "D": "src/stock.py"}


def run(client, instruction):
    menu = Selection("read", FILES)
    result = client.chat(**menu.request(instruction))
    choice = result["choices"][0]
    if choice["finish_reason"] != "stop":
        raise ValueError("incomplete reply")
    reply = choice["message"]["content"].strip(" \r\t\n")
    action = menu.accept(reply)
    return reply, action.as_dict(), FILES.get(action.ref), result["usage"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "instruction", nargs="?", default="Where do we check whether a discount voucher is valid?"
    )
    raw, a, path, usage = run(Local(), p.parse_args().instruction)
    print("Model", raw)
    print("Proposal", a)
    print("Suggested path", path or "held")
    print("Tokens", usage)
