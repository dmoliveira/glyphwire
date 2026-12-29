"""A no-network, no-model demonstration for a new installation."""

from ._json import dump
from .records import columns, restore
from .selection import Selection


def demo():
    menu = Selection("read", {"A": "src/cart.py", "B": "src/billing.py"})
    prepared = menu.instruct("Which file handles billing?")
    print(prepared["messages"][0]["content"])
    print(prepared["messages"][1]["content"])
    reply = "RB"
    proposal = menu.accept(reply)
    print(f"Scripted reply  {reply}  →  {dump(proposal.as_dict())}")
    rows = [{"worker_id": i, "run_status": "passed", "suite_name": "checkout"} for i in range(12)]
    packet = columns(rows)
    if dump(restore(packet)) != dump(rows):
        raise ValueError("demonstration round trip failed")
    print(
        f"12 test results  {len(dump(rows).encode())} → {len(packet.encode())} bytes. Every value restored."
    )
    print("Local example only. No model contacted and no file read.")
