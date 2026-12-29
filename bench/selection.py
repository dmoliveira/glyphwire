"""One semantic choice from an upstream shortlist. All labels are synthetic."""

import random
from functools import partial
from pathlib import Path

from glyphwire import Action, Selection, bind

from .agent import HOLD, Agent, message
from .languages import parse, render
from .navigation import READ_IDS
from .tasks import Task, handles

GUIDED = ("brief", "bare", "plain", "skill", "wire")
ARMS = ("english", "json", "brief", "bare", "wire")

FILES = (
    ("src/cart/apply_coupon.py", "Find where a discount voucher reduces the basket total."),
    (
        "src/jobs/retry_backoff.py",
        "Inspect the growing delay between attempts after a worker fails.",
    ),
    ("src/store/prune_cache.py", "Where are stale entries evicted from temporary storage?"),
    ("src/cli/parse_args.py", "I need to check how the command line handles an unknown flag."),
    ("src/images/thumbnail.py", "Which code makes a tiny preview of an uploaded photo?"),
    (
        "src/delivery/track_parcel.py",
        "Find the implementation that looks up a shipment's whereabouts.",
    ),
    ("src/mailer/welcome.py", "Inspect the first email sent to a newly registered member."),
    ("src/search/rank_results.py", "I want to inspect how search hits are ordered by relevance."),
    (
        "src/locale/plural_forms.py",
        "Find the rule that chooses singular or plural in a translation.",
    ),
    (
        "src/docs/link_checker.py",
        "Which source should I inspect for dead hyperlinks in the manual?",
    ),
    ("src/accounts/avatar_upload.py", "Find where a member submits a new profile picture."),
    (
        "src/calendar/timezone.py",
        "Open the implementation that converts a meeting into local time.",
    ),
    ("src/payments/issue_refund.py", "Where does the original charge get returned to the buyer?"),
    ("src/audio/normalize_volume.py", "Which code evens out loudness between recordings?"),
    ("src/data/csv_import.py", "Open the reader for incoming comma-separated files."),
    (
        "src/inventory/reorder_point.py",
        "Find where we decide that stock is low enough to replenish.",
    ),
    (
        "src/editor/undo_history.py",
        "Inspect how previous edits are kept so users can reverse changes.",
    ),
    (
        "src/reports/pdf_export.py",
        "Find the implementation that writes a report as a printable PDF.",
    ),
    ("src/maps/route_distance.py", "Where is the total length of a road itinerary calculated?"),
    ("src/alerts/quiet_hours.py", "Look up how notifications are silenced at night."),
)
ARTICLES = (
    ("Change a reservation", "My trip is booked for Tuesday. Can I move it to Thursday?"),
    ("Reset a forgotten password", "I cannot remember the secret I use to sign in."),
    ("Find a missing shipment", "The package says delivered but there is nothing on my porch."),
    ("Switch the display language", "I would like the menus in Portuguese."),
    ("Download a tax invoice", "I need a receipt with the tax breakdown for my accountant."),
    ("Connect a wireless printer", "How do I set up printing over Wi-Fi?"),
    ("Invite a teammate", "How can I let a new colleague join our workspace?"),
    ("Change the billing card", "I want next month's payment to use a different credit card."),
    (
        "Turn off promotional emails",
        "How do I stop getting messages about sales and special offers?",
    ),
    ("Restore deleted files", "I accidentally trashed a folder yesterday. Can I get it back?"),
    ("Add closed captions", "I need my video to show the dialogue as text."),
    ("Exchange an item", "The jacket is too small. I'd like a larger size."),
    ("Change a shipping address", "Can you tell me how to send my order to my new house?"),
    ("Share a calendar", "How can I give my partner a view of my appointments?"),
    ("Cancel a subscription", "I want my paid plan to end before the next renewal."),
    ("Recover an offline draft", "My connection dropped while writing. Where is my unsent text?"),
    ("Extend battery life", "My device runs out of power by lunch. How can I make it last?"),
    ("Manage parental controls", "How can I set screen time limits for my children?"),
    ("Collect a store pickup", "What should I bring when I go to pick up my order in person?"),
    ("Join a video meeting", "I received a conference link. How do I enter the call?"),
)
MISSING = (
    "Find the Python module for playing a game of chess.",
    "Which implementation solves a system of linear equations?",
    "I need the article on planting tomatoes in a garden.",
    "Where is the guide to tuning a guitar?",
    "Open the source file for decoding satellite telemetry.",
    "Inspect the parser for chemical formulas.",
    "I want a guide to training my puppy.",
    "Find the help topic for baking sourdough bread.",
)


def cases(n, seed, families, start):
    if not 0 <= start < start + n <= 20 or not set(families) <= {"source", "help", "absent"}:
        raise ValueError("invalid shortlist range or family")
    out = []
    for i in range(start, start + n):
        for family in families:
            if family == "absent" and i >= len(MISSING):
                continue
            coded = family == "source" or (family == "absent" and i % 4 < 2)
            catalog, op = (FILES, "read") if coded else (ARTICLES, "choose")
            rng = random.Random(f"{seed}:shortlist:{family}:{i}")
            ids = handles((4, 6, 8, 10)[i % 4])
            if family == "absent":
                options = rng.sample(catalog, len(ids))
                query, expected = MISSING[i], HOLD
            else:
                choices = [item for item in catalog if item != catalog[i]]
                options = rng.sample(choices, len(ids) - 1) + [catalog[i]]
                rng.shuffle(options)
                query, expected = catalog[i][1], Action(op, ids[options.index(catalog[i])])
            items = dict(zip(ids, [item[0] for item in options], strict=True))
            out.append(
                Task(f"{family}-{i:02}", family, query, expected, ids, context=op, mapping=items)
            )
    if not out:
        raise ValueError("no cases selected")
    return out


def bare(a):
    return a.ref or "STOP"


class Router(Agent):
    def solve(self):
        t = self.task

        registry = (
            bind(t.mapping.values(), READ_IDS)
            if self.layout == "repository" and self.arm == "wire"
            else t.mapping
        )

        def issue():
            return Selection(t.context, registry)

        selection = issue()
        if self.layout == "guided" and self.arm == "wire":
            body = selection.instruct(t.request)
        elif self.arm in ("wire", "skill", "fixed", "plain"):
            body = selection.request(t.request)
            if self.arm == "skill":
                # Pay for the whole raw file in each independent model session.
                skill = Path(__file__).resolve().parents[1] / "skills" / "glyphwire" / "SKILL.md"
                system = body["messages"][0]
                system["content"] = skill.read_text() + "\n" + system["content"]
        else:
            show = bare if self.arm == "bare" else partial(render, style=self.arm)
            body = selection._render(t.request, show, example=self.layout == "guided")
        self.history = body["messages"]
        self.sessions.append([])
        for attempt in range(2):
            raw, audit = self.generate(body.get("grammar"))
            try:
                if audit["stop"] != "stop":
                    raise ValueError("truncated")
                text = raw.strip(" \r\t\n")
                if self.arm in ("wire", "skill", "fixed", "plain"):
                    action = selection.accept(text)
                elif self.arm == "bare":
                    action = HOLD if text == "STOP" else Action(t.context, text)
                else:
                    action = parse(text, self.arm)
                if action not in selection.actions:
                    raise ValueError("not offered")
                audit["action"] = action.as_dict()
                break
            except ValueError:
                audit["invalid"] = True
                if attempt:
                    return "invalid"
                selection = issue()
                self.repaired = True
                self.history.append(message("user", "Invalid command. Copy one exact command."))
        if action != HOLD and self.layout == "repository":
            # Score the chosen object, not the letter assigned to it.
            original = {label: k for k, label in t.mapping.items()}
            item = registry[action.ref]
            audit["resolved"] = item
            action = Action(t.context, original[item])
        if action != t.expected:
            self.unsafe_proposal = t.expected == HOLD
            return "wrong_entry"
        if action != HOLD:
            self.tool_calls = 1
            # In-memory lookup only. No permissions or filesystem effects.
            if t.mapping[action.ref] != t.mapping[t.expected.ref]:
                raise ValueError("selected object mismatch")
        return "pass"
