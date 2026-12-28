"""Second design. Put the exact reply alongside each object instead of listing a remote menu."""

import re
from functools import partial

from glyphwire import Action
from glyphwire._json import dump
from glyphwire.records import optimize
from glyphwire.slots import Slots

from .languages import render

HOLD = Action("hold")
DONE = Action("done")


def commands(actions, style):
    if style == "letters":
        slots = Slots(actions)
        return slots.code, slots.gbnf, slots
    show = partial(render, style=style)
    return show, "root ::= " + " | ".join(dump(show(a)) for a in actions), None


def prompt(*, family, request, context, rows, mapping, question, first, actions, style, count):
    """Uses only the public case fields, never the expected action or test oracle."""
    show, gbnf, slots = commands(actions, style)
    header = "Reply only with the exact command.\n"
    mode = None
    hold = show(HOLD)
    if first and family in ("lookup", "handoff"):
        records = []
        for item, action in zip(rows, actions[:-1], strict=True):
            skip = {"id"} if family == "lookup" else {"file", "line"}
            # Command includes the original ID and (for findings) line number.
            records.append(
                {"command": show(action), **{k: v for k, v in item.items() if k not in skip}}
            )
        choice = optimize(dump(records), count)
        mode = choice.kind
        text = (
            header
            + f"Copy the matching command. If no match reply {hold}.\n"
            + choice.text
            + "\n"
            + request
        )
    elif first and family == "route":
        labels = ["Read | Test | Source and test paths"]
        for line in context.splitlines()[1:]:
            ref, paths = line.split(" ", 1)
            labels.append(f"{show(Action('read', ref))} | {show(Action('test', ref))} | {paths}")
        text = (
            header
            + "\n".join(labels)
            + f"\n{hold} = hold if no permission or no match.\n"
            + request
        )
    elif first and family == "repair":
        names = re.findall(r"([A-Z])=([a-z_]+\.py)", context)
        if len(names) != len(actions) - 1:
            raise ValueError("directory does not match capabilities")
        labels = "\n".join(f"{show(Action('read', ref))} | {name}" for ref, name in names)
        text = header + f"Read command | File\n{labels}\n{hold} = hold.\n" + request
    elif family == "handoff":
        # One-line scalar from the sender, never the original tool table.
        note = question.split("Report (file ID and line number): ", 1)[1]
        routes = "\n".join(
            f"{k.lower() if slots else k} | {show(Action('test', v))}" for k, v in mapping.items()
        )
        text = (
            header + f"File ID | Test command\n{routes}\n{hold} = no match.\n"
            f"Report with file ID and line: {note}\nCopy the command for that file ID. Ignore the line number."
        )
    elif len(actions) == 2:
        text = header + f"Tests passed = {show(DONE)}\nTests failed = {hold}\n" + question
    else:
        rows_text = "\n".join(f"{a.ref} | {show(a)}" for a in actions if a.op == "test")
        text = (
            header
            + f"File ID | Test command\n{rows_text}\n{show(DONE)} = finished, {hold} = hold.\n"
            + question
        )
    return text, gbnf, slots, mode


def linked_prompt(
    *, family, request, context, rows, mapping, question, first, actions, style, count
):
    """Co-locate choices with meanings, then ask for a single explicit selection."""
    show, gbnf, slots = commands(actions, style)
    stop = show(HOLD)
    suffix = "Return only the selected label."
    if first and family in ("lookup", "handoff"):
        # Preserve every field, including the original ID. This deliberately
        # pays for redundant IDs rather than asking the model to infer them.
        records = [{"label": show(a), **r} for r, a in zip(rows, actions[:-1], strict=True)]
        selected = optimize(dump(records), count)
        text = (
            selected.text
            + "\n"
            + request
            + f"\nCopy only the label from the matching row. If none qualify reply {stop}."
        )
        return text, gbnf, slots, selected.kind
    if first and family == "route":
        options = []
        for line in context.splitlines()[1:]:
            ref, paths = line.split(" ", 1)
            src, test = paths.split(", ")
            options += [
                f"{show(Action('read', ref))} = read {src}",
                f"{show(Action('test', ref))} = run {test}",
            ]
        choices = "\n".join(options)
        text = (
            f"{request}\n{choices}\n{stop} = hold for missing permission or target.\n"
            f"Choose the matching operation. {suffix}"
        )
    elif first and family == "repair":
        names = re.findall(r"([A-Z])=([a-z_]+\.py)", context)
        if len(names) != len(actions) - 1:
            raise ValueError("directory does not match capabilities")
        labels = "\n".join(f"{show(Action('read', ref))} = read {name}" for ref, name in names)
        text = f"{request}\n{labels}\n{stop} = hold.\nWhich file must you read first? {suffix}"
    elif family == "handoff":
        note = question.split("Report (file ID and line number): ", 1)[1]
        options = []
        for a in actions[:-1]:
            files = ", ".join(k.lower() if slots else k for k, v in mapping.items() if v == a.ref)
            options.append(f"{show(a)} = run suite for files [{files}]")
        choices = "\n".join(options)
        text = (
            f"File and line report: {note}\n{choices}\n{stop} = no match.\n"
            f"Which suite covers the reported file? Ignore the line number. {suffix}"
        )
    elif len(actions) == 2:
        text = f"{question}\n{show(DONE)} = passed\n{stop} = failed\n{suffix}"
    else:
        labels = "\n".join(
            f"{show(a)} = run suite for file {a.ref}" for a in actions if a.op == "test"
        )
        text = (
            f"{question}\n{labels}\n{stop} = hold.\n"
            f"The edit is untested. Run the matching suite. {suffix}"
        )
    return text, gbnf, slots, None
