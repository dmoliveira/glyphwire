"""Bind a read to independent information from the calling application."""

import hashlib
import json
import re
from operator import itemgetter

from ._json import MAX_BYTES, check_json, check_text, dump, load
from .reads import _evaluate, _field, _identifier, _plan, _predicate, _validate, defer
from .records import MAX_ROWS


def _canonical(plan):
    # Python equality collapses true and 1. Normalized JSON retains the type.
    return json.dumps(plan, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


class ReadContract:
    """One typed question and an inventory, supplied separately from data delivery.

    This checks membership, selection and scope. It cannot authenticate a row's
    values or the caller. Build the contract from an independent trusted source.
    """

    def __init__(self, spec):
        if type(spec) is not dict or set(spec) != {"index", "expected", "scope", "query"}:
            raise ValueError("expected index, expected, scope and query")
        check_json(spec)
        check_text(dump(spec), MAX_BYTES)
        field, ids, scope = spec["index"], spec["expected"], spec["scope"]
        _predicate(scope)
        if not _field(field) or not scope or field in scope:
            raise ValueError("expected an ID field and distinct scope fields")
        if type(ids) is not list or not 1 <= len(ids) <= MAX_ROWS:
            raise ValueError("expected a nonempty bounded inventory")
        if any(type(x) is not type(ids[0]) or not _identifier(x) for x in ids):
            raise ValueError("expected uniform identifiers")
        if len(set(ids)) != len(ids):
            raise ValueError("expected unique event IDs")
        self._expected = frozenset(ids)
        self._kind = type(ids[0])
        self._index = field
        self._scope = tuple(scope.items())
        self._query = dump(spec["query"])
        self._question = _canonical(_plan(spec["query"]))

    def _receipt(self, delivery):
        ordered = sorted(delivery["rows"], key=itemgetter(self._index))
        text = _canonical(
            ["glyphwire/read/v1", self._index, dict(self._scope), self._question, ordered]
        )
        return "gw1-" + hashlib.sha256(text.encode("utf-8")).hexdigest()

    def receipt(self, delivery):
        """At the trusted producer only. Retain this string separately from the data."""
        if self.check(delivery)["status"] == "defer":
            raise ValueError("cannot issue a receipt for a deferred read")
        return self._receipt(delivery)

    def verify(self, delivery, receipt):
        """Require an independent producer receipt. Never silently disable this check."""
        if type(receipt) is not str or not re.fullmatch(r"gw1-[0-9a-f]{64}", receipt):
            return defer("receipt")
        result = self.check(delivery)
        if result["status"] == "defer":
            return result
        if self._receipt(delivery) != receipt:
            return defer("receipt")
        return result

    def check(self, delivery):
        """Accept an exact permutation of the expected events for the bound question."""
        if type(delivery) is not dict:
            return defer("invalid")
        try:
            if "query" not in delivery:
                delivery = delivery | {"query": load(self._query)}
            _validate(delivery, "query")
            plan = _plan(delivery["query"])
            if _canonical(plan) != self._question:
                return defer("question")
            if not delivery["complete"]:
                return defer("incomplete")
            records = delivery["rows"]
            if len(records) != len(self._expected):
                return defer("inventory")
            seen = set()
            for row in records:
                value = row.get(self._index)
                if type(value) is not self._kind or value not in self._expected or value in seen:
                    return defer("inventory")
                seen.add(value)
                if any(type(row.get(k)) is not type(v) or row[k] != v for k, v in self._scope):
                    return defer("snapshot")
            return _evaluate(records, plan)
        except (ValueError, RecursionError):
            return defer("invalid")
