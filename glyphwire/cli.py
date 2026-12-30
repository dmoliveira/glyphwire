import argparse
import sys

from ._json import MAX_BYTES, dump, load
from ._version import VERSION
from .actions import Action, decode, encode
from .compact import FORMATS, KINDS, compact, expand_compact
from .config import HOSTS, dialect, render
from .delta import edit_frame, select_frame
from .demo import demo
from .install import CHOICES, run
from .lookup import lookup
from .mcp import MCP_FORMATS
from .records import columns, counter, optimize, pack, restore
from .request import filter_request
from .selection import Selection
from .vocabulary import one_token_ids


def menu_frame(payload, *, resolve=False, prompt_only=False, allow_echo=False):
    expected = {"op", "items", "reply" if resolve else "request"}
    if type(payload) is not dict or set(payload) != expected:
        raise ValueError("invalid menu envelope")
    selection = Selection(payload["op"], payload["items"])
    if resolve:
        return selection.accept(payload["reply"], allow_echo=allow_echo).as_dict()
    prepare = selection.instruct if prompt_only else selection.request
    return prepare(payload["request"])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="glyphwire")
    commands = parser.add_subparsers(dest="command", required=True)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    commands.add_parser(
        "lookup", help="return a unique ID for an exact typed predicate, without a model"
    )
    read = commands.add_parser(
        "read", help="check the answer under every optional filter on a complete snapshot"
    )
    read.add_argument(
        "--contract",
        metavar="FILE.json",
        help="verify independent run, event inventory and authorized query",
    )
    read.add_argument(
        "--expect",
        metavar="RECEIPT",
        help="require an independently stored producer receipt for --contract",
    )
    read.add_argument(
        "--bind",
        metavar="REQUEST.json",
        help="use one trusted question file with stdin or pinned --serve",
    )
    read.add_argument(
        "--pin", metavar="REFERENCE", help="require the exact menu and binding selected by config"
    )
    wording = read.add_mutually_exclusive_group()
    wording.add_argument(
        "--grammar", metavar="FILE.json", help="reviewed term combinations for --ask"
    )
    wording.add_argument(
        "--book", metavar="FILE.json", help="approved whole questions and registered keys for --ask"
    )
    wording.add_argument(
        "--actions",
        nargs=2,
        type=int,
        metavar=("RUN", "ATTEMPT"),
        help="read one trusted GitHub Actions jobs page from stdin with --ask",
    )
    read.add_argument(
        "--make-binding",
        action="store_true",
        help="with --actions and --ask, issue a question file at the trusted source",
    )
    read_mode = read.add_mutually_exclusive_group()
    read_mode.add_argument(
        "--serve",
        metavar="MENU.json",
        help="serve only the registered reads in this startup snapshot",
    )
    read_mode.add_argument(
        "--key",
        action="append",
        metavar="NAME",
        help="read a registered question from stdin, repeat to require agreement",
    )
    read_mode.add_argument(
        "--receipt",
        action="store_true",
        help="issue a reference at the trusted source for one complete --contract snapshot",
    )
    read_mode.add_argument(
        "--ask",
        metavar="QUESTION",
        help="match a whole request with --book, --grammar or --actions",
    )
    read_mode.add_argument(
        "--demo", action="store_true", help="run five local read checks without a model or files"
    )
    read_mode.add_argument(
        "--example",
        choices=(
            "query",
            "menu",
            "book",
            "grammar",
            "binding",
            "history",
            "ci-binding",
            "jobs",
            "jobs-binding",
            "contract",
            "delivery",
        ),
        help="print one editable JSON example",
    )
    diagnostic = commands.add_parser(
        "selftest", help="verify an installed MCP bridge and restore sample data with no model"
    )
    diagnostic.add_argument(
        "--host",
        choices=HOSTS,
        type=dialect,
        help="test the demo command from a generated configuration without launching the host",
    )
    meter = commands.add_parser(
        "measure",
        help="measure token counts and local conversion time on stdin without printing the payload",
    )
    meter.add_argument("--encoding", default="o200k_base", choices=["o200k_base", "cl100k_base"])
    meter.add_argument("--format", choices=FORMATS, default="json")
    meter.add_argument("--minimum", type=int, default=8)
    meter.add_argument("--repeat", type=int, default=5, help="warm runs, 1..100")
    commands.add_parser("demo", help="try a local example without an account or model")
    for verb, help_text in [
        ("install", "add a project skill to one or more hosts"),
        ("doctor", "inspect a project skill without starting a host"),
        ("uninstall", "remove only unmodified, managed skill files"),
    ]:
        cmd = commands.add_parser(verb, help=help_text)
        cmd.add_argument("targets", nargs="*", metavar="HOST", help=", ".join(CHOICES))
        scope = cmd.add_mutually_exclusive_group()
        scope.add_argument(
            "--project", metavar="DIR", help="existing project root (default: current directory)"
        )
        scope.add_argument(
            "--user", action="store_true", help="apply to the user home instead of one project"
        )
        cmd.add_argument("--dry-run", action="store_true", help="show paths and make no changes")
    fixture_cmd = commands.add_parser(
        "fixture", help="run the read-only demonstration MCP server over stdio"
    )
    fixture_cmd.add_argument(
        "--object", action="store_true", help="wrap the synthetic array in a checks object"
    )
    symbols = commands.add_parser(
        "symbols",
        help="find an exact name in explicit Python files or serve find_symbol over stdio",
    )
    symbols.add_argument("--root", default=".", help="source directory (default: current project)")
    symbols.add_argument("--name", help="look up one identifier and exit")
    symbols.add_argument("files", nargs="+", metavar="FILE.py")
    config = commands.add_parser("config", help="print one MCP server entry without editing files")
    config.add_argument(
        "--symbols",
        nargs="+",
        metavar="FILE.py",
        help="serve exact names in these relative Python files",
    )
    config.add_argument(
        "--reads",
        metavar="MENU.json",
        help="serve approved questions from an explicit local snapshot",
    )
    config.add_argument(
        "--bind",
        metavar="REQUEST.json",
        help="pin the original question, grammar and --reads menu at configuration time",
    )
    config.add_argument(
        "--contract",
        metavar="FILE.json",
        help="bind --reads to one query and an independent expected event inventory",
    )
    config.add_argument(
        "--expect",
        metavar="RECEIPT",
        help="require a trusted producer receipt, for --reads with --contract",
    )
    config.add_argument("--host", required=True, choices=HOSTS, type=dialect)
    config.add_argument(
        "--required",
        action="store_true",
        help="Codex only: wait for this server at startup and fail if unavailable",
    )
    config.add_argument(
        "--startup-wait",
        type=float,
        metavar="SECONDS",
        help="configure the bridge's first-result tokenizer wait (0..60 seconds, default 5)",
    )
    config.add_argument("--name", default="glyphwire", help="server name in the host config")
    config.add_argument("--tool", action="append", help="eligible NAME=FORMAT, repeatable")
    config.add_argument(
        "--demo", action="store_true", help="connect to the included read-only fixture"
    )
    config.add_argument(
        "--use-path", action="store_true", help="use glyphwire on PATH instead of this interpreter"
    )
    config.add_argument("server", nargs=argparse.REMAINDER, metavar="-- EXECUTABLE [ARG ...]")
    bridge = commands.add_parser(
        "mcp", help="wrap a trusted local stdio server, filtering only named tools"
    )
    bridge.add_argument(
        "--tool",
        action="append",
        required=True,
        metavar="NAME[=FORMAT]",
        help="allow one tool and format (" + ", ".join(MCP_FORMATS) + ")",
    )
    bridge.add_argument("--encoding", default="o200k_base", choices=["o200k_base", "cl100k_base"])
    bridge.add_argument("--minimum", default=8, type=int)
    bridge.add_argument(
        "--startup-wait",
        type=float,
        default=5,
        metavar="SECONDS",
        help="wait at most 0..60 seconds for the tokenizer on the first eligible result (default 5)",
    )
    bridge.add_argument("--stats", action="store_true", help="log token counts to stderr only")
    bridge.add_argument("server", nargs=argparse.REMAINDER, metavar="-- EXECUTABLE [ARG ...]")
    expand = commands.add_parser("expand", help="restore a compact result using its recorded kind")
    expand.add_argument("--kind", choices=(*KINDS, "small", "unsupported"), required=True)
    menu = commands.add_parser("menu", help="prepare a trusted read-only choice menu")
    menu.add_argument(
        "--prompt-only",
        action="store_true",
        help="give a format example instead of an output grammar",
    )
    resolve = commands.add_parser("resolve", help="validate one reply against the host-owned menu")
    resolve.add_argument("--allow-echo", action="store_true", help="also accept an exact full row")
    vocab = commands.add_parser("vocab", help="show single-token ID choices across encodings")
    vocab.add_argument(
        "operation", choices=["read", "search", "patch", "test", "finding", "choose"]
    )
    vocab.add_argument("--encoding", action="append", choices=["o200k_base", "cl100k_base"])
    commands.add_parser(
        "edit-select", help="check a trusted expression menu and preview a unique passing edit"
    )
    for name in ("encode", "decode", "pack", "columns", "unpack", "edit-prompt", "edit-preview"):
        commands.add_parser(name)
    for name in ("filter", "stream", "request", "compact"):
        cmd = commands.add_parser(name, help="compress explicitly selected tool data")
        if name in ("request", "compact", "stream"):
            cmd.add_argument(
                "--format",
                choices=FORMATS,
                default="json" if name == "compact" else None,
                help="enable typed compaction on known tool data",
            )
        if name == "request":
            cmd.add_argument(
                "--tool", action="append", required=True, help="eligible tool name (repeatable)"
            )
        cmd.add_argument("--encoding", default="o200k_base", choices=["o200k_base", "cl100k_base"])
        cmd.add_argument("--minimum", type=int, default=8)
        cmd.add_argument("--stats", action="store_true")
    args = parser.parse_args(argv)

    if args.command in ("install", "doctor", "uninstall"):
        return run(args)
    if args.command == "read":
        from .read_server import run as run_read

        try:
            run_read(args)
        except (ValueError, OSError):
            parser.exit(2, "glyphwire read: invalid input or unreadable snapshot\n")
        return 0
    if args.command == "lookup":
        try:
            frame = load(sys.stdin.buffer.read(MAX_BYTES + 1).decode())
            if type(frame) is not dict or set(frame) != {"rows", "where"}:
                raise ValueError("expected only rows and where")
            print(dump({"id": lookup(frame["rows"], frame["where"])}))
            return 0
        except ValueError:
            parser.exit(2, "glyphwire lookup: invalid or ambiguous records or condition\n")
    if args.command == "fixture":
        from .fixture import main as fixture

        fixture(envelope=args.object)
        return 0
    if args.command == "symbols":
        from .symbols import run as serve_symbols

        try:
            serve_symbols(args)
        except (ValueError, OSError) as exc:
            parser.exit(2, f"glyphwire symbols: {exc}\n")
        return 0
    if args.command == "config":
        try:
            print(
                render(
                    args.host,
                    args.name,
                    args.tool,
                    args.server,
                    demo=args.demo,
                    required=args.required,
                    startup_wait=args.startup_wait,
                    symbols=args.symbols,
                    reads=args.reads,
                    binding=args.bind,
                    contract=args.contract,
                    expect=args.expect,
                    use_path=args.use_path,
                )
            )
        except (ValueError, OSError) as exc:
            parser.exit(2, f"glyphwire config: {exc}\n")
        return 0
    if args.command == "demo":
        demo()
        return 0

    def transform(raw, count):
        if len(raw) > MAX_BYTES:
            return raw
        if getattr(args, "format", None):
            result = compact(raw.decode(), count, args.minimum, format=args.format)
        else:
            result = optimize(raw.decode("utf-8"), count, args.minimum)
        if args.stats:
            print(
                dump({"mode": result.kind, "before": result.before, "after": result.after}),
                file=sys.stderr,
            )
        return result.text.encode()

    try:
        if args.command == "selftest":
            import subprocess

            from .diagnostics import selftest

            try:
                print(dump(selftest(counter(), host=args.host)))
            except subprocess.TimeoutExpired:
                parser.exit(
                    2,
                    "glyphwire selftest: the local demo timed out waiting for replies or shutdown\n",
                )
            except (subprocess.CalledProcessError, BrokenPipeError):
                parser.exit(
                    2, "glyphwire selftest: the local demo exited before a clean exchange\n"
                )
            except (
                subprocess.SubprocessError,
                ValueError,
                OSError,
                KeyError,
                IndexError,
                TypeError,
            ):
                parser.exit(
                    2,
                    "glyphwire selftest: check the installed CLI, tokens extra and tokenizer cache\n",
                )
            return 0
        if args.command == "measure":
            from .diagnostics import measure

            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES or not 1 <= args.repeat <= 100 or args.minimum < 0:
                parser.exit(
                    2,
                    "glyphwire measure: use at most 1 MiB, 1..100 runs and a nonnegative minimum\n",
                )
            print(
                dump(
                    measure(
                        raw,
                        counter(args.encoding),
                        encoding=args.encoding,
                        format=args.format,
                        minimum=args.minimum,
                        repeat=args.repeat,
                    )
                )
            )
            return 0
        if args.command == "mcp":
            from .mcp import run as run_server

            try:
                return run_server(args)
            except (ValueError, OSError) as err:
                parser.exit(2, f"glyphwire mcp: {err}\n")
        if args.command == "vocab":
            encodings = args.encoding or ["o200k_base", "cl100k_base"]
            ids = one_token_ids(args.operation, *(counter(name) for name in encodings))
            print(
                dump(
                    {
                        "operation": args.operation,
                        "encodings": encodings,
                        "ids": ids,
                        "capacity": len(ids),
                    }
                )
            )
            return 0
        stream = sys.stdin.buffer
        if args.command == "expand":
            text = stream.read(MAX_BYTES + 1).decode()
            sys.stdout.buffer.write(expand_compact(text, args.kind).encode())
            return 0
        if args.command in {"filter", "stream", "request", "compact"}:
            if args.minimum < 0:
                parser.error("--minimum must be nonnegative")
            count = counter(args.encoding)
            if args.command == "stream":
                # Each record is a JSON string, so line breaks in payloads are unambiguous.
                while line := stream.readline(MAX_BYTES + 2):
                    if len(line) > MAX_BYTES + 1:
                        raise ValueError("oversize frame")
                    value = load(line.decode().removesuffix("\n"))
                    if type(value) is not str:
                        raise ValueError("expected a JSON string")
                    print(dump(transform(value.encode(), count).decode()), flush=True)
            else:
                raw = stream.read(MAX_BYTES + 1)
                if args.command == "request":
                    req = filter_request(
                        raw,
                        tools=set(args.tool),
                        count=count,
                        minimum=args.minimum,
                        format=args.format,
                    )
                    data = req.body
                    if args.stats:
                        print(dump({"changed": req.changed, "saved": req.saved}), file=sys.stderr)
                else:
                    try:
                        data = transform(raw, count)
                    except UnicodeDecodeError:
                        data = raw
                sys.stdout.buffer.write(data)
                if len(raw) > MAX_BYTES:
                    import shutil

                    shutil.copyfileobj(stream, sys.stdout.buffer)
            return 0

        raw = stream.read(MAX_BYTES + 2)
        if len(raw) > MAX_BYTES + 1:
            raise ValueError("oversize input")
        data = raw.decode("utf-8").removesuffix("\n")
        if args.command == "menu":
            output = dump(menu_frame(load(data), prompt_only=args.prompt_only))
        elif args.command == "resolve":
            output = dump(menu_frame(load(data), resolve=True, allow_echo=args.allow_echo))
        elif args.command == "edit-select":
            output = dump(select_frame(load(data)))
        elif args.command in ("edit-prompt", "edit-preview"):
            output = dump(edit_frame(load(data), review=args.command == "edit-preview"))
        elif args.command == "encode":
            output = encode(Action.from_dict(load(data)))
        elif args.command == "decode":
            output = dump(decode(data).as_dict())
        elif args.command == "columns":
            output = columns(load(data))
        elif args.command == "pack":
            output = pack(load(data))
        else:
            output = dump(restore(data))
        print(output)
        return 0
    except ImportError:
        parser.exit(
            2, "install the tokens extra from https://dmoliveira.github.io/glyphwire/install/\n"
        )
    except (ValueError, OSError):
        parser.exit(2, "invalid or unsupported input, or tokenizer unavailable\n")
