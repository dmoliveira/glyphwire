from dataclasses import replace

from glyphwire.records import counter

from .snapshots import encode, read
from .study import cases


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return 1
    raise AssertionError("unexpected success")


def check():
    count = counter()
    checked = rejected = fallback = 0
    for _, _, pages, _ in cases():
        base = pages[0]
        for current in pages[1:]:
            packet = encode(current, base, count)
            assert packet.kind == "changes"
            assert read(packet, current, base) == current.raw
            checked += 1
            for wrong in (
                None,
                replace(base, scope="different"),
                replace(base, revision=2),
                replace(base, raw=base.raw.replace("build=", "build=1")),
            ):
                rejected += rejects(read, packet, current, wrong)
            for wrong in (
                replace(packet, revision=1),
                replace(packet, text=packet.text + "\nid=Z result=failed"),
                replace(packet, text=packet.text.replace("base=1", "base=2")),
                replace(packet, text=packet.text.replace("rows=", "rows=9")),
                replace(packet, text=packet.text.replace("changed=", "changed=9")),
                replace(packet, text=packet.text + "\n"),
            ):
                rejected += rejects(read, wrong, current, base)
            for wrong in (
                replace(current, count=current.count + 1),
                replace(current, raw=current.raw[:-1]),
                replace(
                    current,
                    raw=current.raw + current.raw.splitlines(keepends=True)[0],
                    count=current.count + 1,
                ),
                replace(current, raw=current.raw.replace("result=", "bad=", 1)),
                replace(current, raw=current.raw.replace("shard=1 ", "shard=2 ", 1)),
            ):
                rejected += rejects(encode, wrong, base, count)
            rejected += rejects(encode, current, current, count)
            if "result=" in packet.text:
                cut = packet.text.rsplit("\n", 1)[0]
                cut = cut.replace(
                    f"changed={packet.text.count(chr(10))}", f"changed={cut.count(chr(10))}"
                )
                rejected += rejects(read, replace(packet, text=cut), current, base)
            shorter = replace(
                current, raw=current.raw.rsplit("\n", 2)[0] + "\n", count=current.count - 1
            )
            for new, visible in (
                (current, None),
                (current, replace(base, scope="other")),
                (shorter, base),
                (current, replace(base, raw=base.raw.replace("build=", "build=1"))),
            ):
                result = encode(new, visible, count)
                assert result.kind != "changes"
                assert read(result, new, visible) == new.raw
                fallback += 1
    print("reconstructed", checked, "rejected", rejected, "full fallback", fallback)


if __name__ == "__main__":
    check()
