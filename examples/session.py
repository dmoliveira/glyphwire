"""A model-ready handoff with no model or network required for the demo."""

from glyphwire import Action, Slots, decode, encode

files = {"A": "src/cache.py", "B": "src/export.py"}
offered = [Action("read", ref) for ref in files] + [Action("hold")]
session = Slots(offered)
print("Which module caches responses? Reply with its code.")
for row in session.rows():
    print(row["reply"], files.get(row.get("ref"), "hold"))
# In a real host the assistant produces this exact message in this request.
reply = "a"
proposal = session.accept(reply)
print("Assistant", reply)
print("Host proposal", proposal.as_dict())
print("Fixed message for another agent", encode(proposal))
assert decode(encode(proposal)) == proposal
