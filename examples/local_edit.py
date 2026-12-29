"""Ask a local model for a selected edit, hold unless independent checks pass."""

from bench.local import Local
from glyphwire import EditSlot

SOURCE = "def eligible(age):\n    return age > 18\n"
REQUEST = "Allow anyone aged 18 or older, including 18."
CHECKS = [(17, False), (18, True), (19, True)]


def run(client):
    slot = EditSlot(SOURCE, "B", 2)
    response = client.chat(**slot.request(REQUEST))
    choice = response["choices"][0]
    if choice["finish_reason"] != "stop":
        raise ValueError("incomplete reply")
    reply = choice["message"]["content"].strip(" \t\n\r")
    return reply, slot.checked_preview(SOURCE, reply, CHECKS), response["usage"]


if __name__ == "__main__":
    try:
        reply, preview, usage = run(Local())
    except ValueError as err:
        raise SystemExit(f"Declined without applying changes. {err}") from err
    print("Request", REQUEST)
    print("Reply", reply)
    print("Preview", preview or "Held without applying changes.", sep="\n")
    print("Tokens", usage)
