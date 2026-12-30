"""Read-only local MCP menu. Clients choose a registered key, never a file or query."""

import hashlib
import os
import stat
import sys
from pathlib import Path

from ._json import MAX_BYTES, dump, load
from ._stdio import serve_tool
from ._version import VERSION
from .contracts import ReadContract
from .history import CIHistory
from .phrases import PhraseBook
from .read_grammar import ReadGrammar
from .reads import ReadMenu, checked_read, defer

NAME = "verified_read"


def json_file(source):
    """Open one operator-selected regular JSON file once at startup."""
    path = Path(source)
    if path.suffix != ".json" or path.is_symlink() or not path.is_file():
        raise ValueError("expected regular snapshot")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ValueError("expected bounded file")
        data = load(stream.read(MAX_BYTES + 1).decode())
    return path.resolve(strict=True), data


def snapshot_file(source, contract=None, expect=None):
    path, data = json_file(source)
    if contract is None:
        if expect is not None:
            raise ValueError("a receipt requires a contract")
        return path, None, ReadMenu(data)
    policy, spec = json_file(contract)
    bound = ReadContract(spec)
    result = bound.verify(data, expect) if expect is not None else bound.check(data)
    return path, policy, result


def bound_read(data, spec):
    """The operator selects a reviewed grammar or explicitly opts into the CI dialect."""
    if type(spec) is not dict or type(spec.get("question")) is not str:
        raise ValueError("expected original question")
    if set(spec) == {"question", "grammar"}:
        return ReadGrammar(spec["grammar"]).resolve(ReadMenu(data), spec["question"])
    if set(spec) == {"question", "actions"}:
        from .job_page import bound_answer

        return bound_answer(data, spec["question"], spec["actions"])
    if set(spec) == {"question", "ci"}:
        config = spec["ci"]
        if type(config) is not dict or set(config) not in (
            {"build", "expected", "receipt"},
            {"build", "expected", "receipt", "vocabulary"},
        ):
            raise ValueError("expected CI build, inventory and receipt")
        history = CIHistory(
            config["build"], config["expected"], vocabulary=config.get("vocabulary", "states")
        )
        return history.ask(spec["question"], data, config["receipt"])
    raise ValueError("expected grammar, actions or CI binding")


def bind_files(source, binding):
    """Pin the two JSON inputs and result, preserving types, order and the original wording."""
    path, data = json_file(source)
    policy, spec = json_file(binding)
    result = bound_read(data, spec)
    reference = hashlib.sha256(dump(["glyphwire/bind/v1", data, spec, result]).encode()).hexdigest()
    return path, policy, "gwb1-" + reference, result


def call(menu, method, params):
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "glyphwire-reads", "version": VERSION},
        }
    if method == "ping":
        return {}
    bound = type(menu) is dict
    if method == "tools/list":
        desc = "Read a registered question on the startup snapshot."
        schema = {"type": "object", "additionalProperties": False, "properties": {}}
        if bound:
            desc = "Read only the single question the host bound at startup. Supply no arguments."
        else:
            schema.update(
                properties={"key": {"type": "string", "enum": list(menu.keys)}}, required=["key"]
            )
        return {
            "tools": [
                {
                    "name": NAME,
                    "description": desc
                    + " Use only the value for answer, no match for missing, or ask for clarification on defer. Reload when data changes.",
                    "inputSchema": schema,
                    "annotations": {
                        "readOnlyHint": True,
                        "destructiveHint": False,
                        "openWorldHint": False,
                    },
                }
            ]
        }
    if method != "tools/call" or params.get("name") != NAME:
        raise KeyError("unsupported method or tool")
    args = params.get("arguments", {})
    if bound:
        if type(args) is not dict or args:
            raise ValueError("expected an empty object")
        return {"content": [{"type": "text", "text": dump(menu)}]}
    if type(args) is not dict or set(args) != {"key"} or args["key"] not in menu.keys:
        raise ValueError("expected a registered name")
    return {"content": [{"type": "text", "text": dump(menu.resolve([args["key"]]))}]}


def run(args):
    if args.actions is not None or args.make_binding:
        if (
            args.actions is None
            or args.ask is None
            or any(x is not None for x in (args.bind, args.pin, args.contract, args.expect))
        ):
            raise ValueError("use --actions with --ask on a trusted page")
        from .job_page import answer, make_binding

        page = load(sys.stdin.buffer.read(MAX_BYTES + 1).decode())
        operation = make_binding if args.make_binding else answer
        print(dump(operation(*args.actions, page, args.ask)))
        return
    if args.bind is not None or args.pin is not None:
        if (
            args.bind is None
            or (args.serve is None) != (args.pin is None)
            or args.receipt
            or args.demo
            or any(
                x is not None
                for x in (
                    args.contract,
                    args.expect,
                    args.example,
                    args.ask,
                    args.key,
                    args.book,
                    args.grammar,
                )
            )
        ):
            raise ValueError("use --bind alone or with --serve and --pin")
    wording = args.book if args.book is not None else args.grammar
    if args.demo or args.example is not None:
        if any(x is not None for x in (wording, args.expect, args.contract)):
            raise ValueError("run examples separately")
        import json

        from .read_examples import demo, examples

        print(
            json.dumps(
                demo() if args.demo else examples()[args.example], indent=2, ensure_ascii=False
            )
        )
        return
    if (wording is None) != (args.ask is None) or (
        wording is not None and args.contract is not None
    ):
        raise ValueError("use --book or --grammar with --ask and a menu")
    if (args.receipt or args.expect is not None) and args.contract is None:
        raise ValueError("expected a contract")
    if args.receipt and args.expect is not None:
        raise ValueError("issue and verify the receipt separately")
    if args.serve is not None:
        if args.bind is not None:
            _, _, reference, result = bind_files(args.serve, args.bind)
            menu = result if args.pin == reference else defer("snapshot")
        else:
            _, _, menu = snapshot_file(args.serve, args.contract, args.expect)
        serve_tool(
            menu,
            call,
            "Expected no arguments" if type(menu) is dict else "Expected a registered key only",
        )
        return
    if args.contract is not None and args.key:
        raise ValueError("a contract already binds one question")
    contract = ReadContract(json_file(args.contract)[1]) if args.contract is not None else None
    data = load(sys.stdin.buffer.read(MAX_BYTES + 1).decode())
    if args.bind is not None:
        result = bound_read(data, json_file(args.bind)[1])
    elif wording is not None:
        matcher = PhraseBook if args.book is not None else ReadGrammar
        result = matcher(json_file(wording)[1]).resolve(ReadMenu(data), args.ask)
    elif contract is not None:
        if args.receipt:
            print(contract.receipt(data))
            return
        result = (
            contract.verify(data, args.expect) if args.expect is not None else contract.check(data)
        )
    else:
        result = ReadMenu(data).resolve(args.key) if args.key else checked_read(data)
    print(dump(result))
