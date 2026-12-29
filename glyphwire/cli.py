import argparse
import sys

from ._json import MAX_BYTES, dump, load
from .actions import Action, decode, encode
from .delta import edit_frame
from .records import counter, optimize, pack, restore
from .request import filter_request
from .vocabulary import one_token_ids


def main(argv=None):
    parser = argparse.ArgumentParser(prog="glyphwire")
    commands = parser.add_subparsers(dest="command", required=True)
    vocab = commands.add_parser("vocab", help="show single-token ID choices across encodings")
    vocab.add_argument(
        "operation", choices=["read", "search", "patch", "test", "finding", "choose"]
    )
    vocab.add_argument("--encoding", action="append", choices=["o200k_base", "cl100k_base"])
    for name in ("encode", "decode", "pack", "unpack", "edit-prompt", "edit-preview"):
        commands.add_parser(name)
    for name in ("filter", "stream", "request"):
        cmd = commands.add_parser(name, help="compress explicitly selected JSON tool data")
        if name == "request":
            cmd.add_argument(
                "--tool", action="append", required=True, help="eligible tool name (repeatable)"
            )
        cmd.add_argument("--encoding", default="o200k_base", choices=["o200k_base", "cl100k_base"])
        cmd.add_argument("--minimum", type=int, default=8)
        cmd.add_argument("--stats", action="store_true")
    args = parser.parse_args(argv)

    def transform(raw, count):
        if len(raw) > MAX_BYTES:
            return raw
        result = optimize(raw.decode("utf-8"), count, args.minimum)
        if args.stats:
            print(
                dump({"mode": result.kind, "before": result.before, "after": result.after}),
                file=sys.stderr,
            )
        return result.text.encode()

    try:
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
        if args.command in {"filter", "stream", "request"}:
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
                        raw, tools=set(args.tool), count=count, minimum=args.minimum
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
        if args.command in ("edit-prompt", "edit-preview"):
            output = dump(edit_frame(load(data), review=args.command == "edit-preview"))
        elif args.command == "encode":
            output = encode(Action.from_dict(load(data)))
        elif args.command == "decode":
            output = dump(decode(data).as_dict())
        elif args.command == "pack":
            output = pack(load(data))
        else:
            output = dump(restore(data))
        print(output)
        return 0
    except ImportError:
        parser.exit(2, "install glyphwire[tokens] for token counting\n")
    except (ValueError, OSError):
        parser.exit(2, "invalid or unsupported input, or tokenizer unavailable\n")
