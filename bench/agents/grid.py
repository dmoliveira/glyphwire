"""Experimental adapter for complete test matrices. Both axes come from the runner."""

from glyphwire._json import check_json, dump, load


def coordinates(fixtures, reports):
    if not fixtures or not reports or len(fixtures) * len(reports) > 4096:
        raise ValueError("invalid suite size")
    if (
        any(type(i) is not int for i in fixtures)
        or any(type(s) is not str or not s for s in reports)
        or len(set(fixtures)) != len(fixtures)
        or len(set(reports)) != len(reports)
    ):
        raise ValueError("invalid suite axes")
    return [(i, s) for i in fixtures for s in reports]


def unpack(text, fixtures, reports):
    """Expand only against the externally expected suite, never infer it from failures."""
    keys = coordinates(fixtures, reports)
    payload = load(text)
    if type(payload) is not dict or set(payload) != {
        "fixtures",
        "reports",
        "failures",
        "all_other_pairs",
    }:
        raise ValueError("unexpected envelope")
    if (
        dump(payload["fixtures"]) != dump(fixtures)
        or payload["reports"] != list(reports)
        or payload["all_other_pairs"] != "passed"
        or type(payload["failures"]) is not list
    ):
        raise ValueError("unexpected suite")
    failures = {}
    for r in payload["failures"]:
        if (
            type(r) is not dict
            or set(r) != {"fixture", "report", "passed", "expected", "actual"}
            or r["passed"] is not False
            or type(r["fixture"]) is not int
            or type(r["report"]) is not str
        ):
            raise ValueError("unexpected failure")
        key = r["fixture"], r["report"]
        if key in failures:
            raise ValueError("duplicate failure")
        failures[key] = r
    if failures.keys() - set(keys):
        raise ValueError("unrecognized failure")
    return [failures.get((i, n), dict(fixture=i, report=n, passed=True)) for i, n in keys]


def pack(rows, fixtures, reports):
    """Require an exact JSON round trip including key order and numeric types."""
    check_json(rows)
    if len(rows) != len(coordinates(fixtures, reports)) or any(type(r) is not dict for r in rows):
        raise ValueError("expected complete check rows")
    text = dump(
        dict(
            fixtures=list(fixtures),
            reports=list(reports),
            failures=[r for r in rows if r.get("passed") is False],
            all_other_pairs="passed",
        )
    )
    if dump(unpack(text, fixtures, reports)) != dump(rows):
        raise ValueError("would lose information")
    return text


def choose(text, fixtures, reports, count):
    """Keep original JSON if irregular, partial, noncanonical or cheaper."""
    try:
        rows = load(text)
        candidate = pack(rows, fixtures, reports)
        if dump(rows) == text and count(candidate) < count(text):
            return candidate
    except (ValueError, TypeError):
        pass
    return text
