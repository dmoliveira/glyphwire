"""A frozen manifest of real project files and symbols for read-only routing."""

import random

from glyphwire import Action, bind

from .tasks import Task, handles

# Intersection of the two saved tiktoken probes. Rechecked by bench.verify.
READ_IDS = "ABCDEFGHIKLMNOPRSTUVWXY"
ARMS = ("brief", "bare", "fixed", "wire")
MANIFEST = (
    (
        "glyphwire/actions.py",
        "Action Offers encode decode",
        "Where are fields of a fixed command validated when decoding?",
    ),
    (
        "glyphwire/catalog.py",
        "Catalog menu",
        "Find the fixed command menu builder for a catalog of proposals.",
    ),
    (
        "glyphwire/delta.py",
        "EditSlot checked_preview",
        "Locate the behavior check on a proposed single-line edit.",
    ),
    (
        "glyphwire/records.py",
        "pack unpack optimize",
        "Where is the reversible tool record packing implemented?",
    ),
    (
        "glyphwire/request.py",
        "filter_request FilteredRequest",
        "Which file preserves untouched bytes when filtering a chat request?",
    ),
    (
        "glyphwire/slots.py",
        "Slots code accept",
        "Which component allocates lowercase aliases to a set of offered actions?",
    ),
    (
        "glyphwire/selection.py",
        "Selection request accept",
        "Find the class responsible for a read-only selection menu.",
    ),
    (
        "glyphwire/vocabulary.py",
        "one_token_ids bind",
        "Locate the intersection of single-token handle sets.",
    ),
    (
        "glyphwire/guide.py",
        "EXAMPLES guide",
        "Find the examples used for the short action instruction guide.",
    ),
    (
        "glyphwire/grammar.py",
        "grammar",
        "Which file turns allowed fixed messages into a generation grammar?",
    ),
    ("glyphwire/cli.py", "main", "Find the command-line argument parser for glyphwire."),
    (
        "glyphwire/_json.py",
        "check_text check_json load dump",
        "Where is duplicate-key validation during JSON parsing implemented?",
    ),
    (
        "bench/edits.py",
        "interpret check_line",
        "Find the benchmark's tiny integer expression interpreter.",
    ),
    (
        "bench/inspect_run.py",
        "Recorder reconstruct",
        "Which file reconstructs a single recorded conversation for inspection?",
    ),
    (
        "bench/live.py",
        "schedule generate_cases run",
        "Where is the reverse-order schedule made for live trials?",
    ),
    (
        "bench/audit.py",
        "Replay audit read_run",
        "Find the replay validator that checks saved observations.",
    ),
    (
        "bench/stats.py",
        "interval compare pairs",
        "Which module computes the bootstrap timing interval?",
    ),
    (
        "bench/report.py",
        "analyze render write",
        "Locate the Markdown report writer for a complete experiment.",
    ),
    (
        "bench/agent.py",
        "Agent generate act solve",
        "Where is the main multi-step benchmark agent loop defined?",
    ),
    ("bench/local.py", "Local chat tokens", "Find the loopback HTTP model client."),
    (
        "bench/languages.py",
        "render instructions parse",
        "Which module parses the controlled English and terse command baselines?",
    ),
    (
        "bench/tasks.py",
        "Task route lookup handoff repair",
        "Find the generator for the original synthetic repair cases.",
    ),
    (
        "bench/confirmation.py",
        "REQUIREMENTS cases",
        "Which module defines the fresh edit confirmation requirements?",
    ),
    (
        "bench/selection.py",
        "Router FILES ARTICLES",
        "Find the benchmark fixture with file and help article routing questions.",
    ),
)
MISSING = (
    "Find the WebSocket client that streams live multiplayer game moves.",
    "Which file converts model weights to a new quantization?",
    "Locate the implementation of the SQL database migration runner.",
    "Find the source for rendering an interactive game map with WebGL.",
)


def cases(n, seed, families, start):
    if not 0 <= start < start + n <= len(MANIFEST) or not set(families) <= {"navigate", "unlisted"}:
        raise ValueError("invalid navigation selection")
    result = []
    for i in range(start, start + n):
        for family in families:
            if family == "unlisted" and i >= len(MISSING):
                continue
            rng = random.Random(f"navigation:{seed}:{i}:{family}")
            ids = handles((12, 18, 23)[i % 3])
            if family == "navigate":
                target = MANIFEST[i]
                choices = rng.sample([x for x in MANIFEST if x != target], len(ids) - 1) + [target]
                rng.shuffle(choices)
                expected = Action("read", ids[choices.index(target)])
                query = target[-1]
            else:
                choices = rng.sample(MANIFEST, len(ids))
                query, expected = MISSING[i], Action("hold")
            mapping = bind([path + " · " + symbols for path, symbols, _ in choices], ids)
            result.append(
                Task(
                    f"{family}-{i:02}",
                    family,
                    query,
                    expected,
                    ids,
                    context="read",
                    mapping=mapping,
                )
            )
    if not result:
        raise ValueError("empty navigation set")
    return result
