"""Finite, operator-reviewed phrases for read-only request routing."""

import re

from ._json import check_json, check_text, dump
from .reads import MAX_KEYS, _field, defer

_WORD = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*")
_MAX_TERMS = 128
_MAX_OPTIONS = 128
_MAX_PHRASES = 4096
_MAX_RULES = 128
_MAX_PARTS = 12
_MAX_WORDS = 64


def _words(text, *, question=False):
    if (
        type(text) is not str
        or not 0 < len(text) <= 1024
        or not text.isascii()
        or not text.isprintable()
    ):
        return ()
    s = text.strip(" ").lower()
    if question and s.endswith(("?", ".")):
        s = s[:-1]
        if s.endswith(" "):
            return ()
    words = tuple(s.split())
    if len(words) > _MAX_WORDS or not all(_WORD.fullmatch(w) for w in words):
        return ()
    return words


class ReadGrammar:
    """Combine finite alternatives, considering every complete interpretation.

    The operator must approve every combination in a rule. A rule with no
    keys explicitly blocks that wording. No default, stemming or partial match.
    """

    def __init__(self, spec):
        check_json(spec)
        check_text(dump(spec))
        if type(spec) is not dict or set(spec) != {"terms", "rules"}:
            raise ValueError("expected grammar terms and rules")
        terms, rules = spec["terms"], spec["rules"]
        if type(terms) is not dict or not 1 <= len(terms) <= _MAX_TERMS:
            raise ValueError("expected named terms")
        if type(rules) is not list or not 1 <= len(rules) <= _MAX_RULES:
            raise ValueError("expected rules")
        self._terms = {}
        self._rules = []
        n = 0
        for key, values in terms.items():
            if not _field(key) or type(values) is not list or not 1 <= len(values) <= _MAX_OPTIONS:
                raise ValueError("invalid term")
            n += len(values)
            options = {_words(v) for v in values}
            if n > _MAX_PHRASES or () in options or len(options) != len(values):
                raise ValueError("invalid or duplicate phrase")
            self._terms[key] = (options, tuple(sorted({len(v) for v in options})))
        names = set()
        for rule in rules:
            if type(rule) is not dict or set(rule) != {"match", "keys"}:
                raise ValueError("expected match and keys")
            match, keys = rule["match"], rule["keys"]
            if (
                type(match) is not list
                or not 1 <= len(match) <= _MAX_PARTS
                or not all(_field(v) and v in terms for v in match)
            ):
                raise ValueError("invalid term sequence")
            if (
                type(keys) is not list
                or len(keys) > MAX_KEYS
                or not all(_field(v) for v in keys)
                or len(keys) != len(set(keys))
            ):
                raise ValueError("invalid read names")
            names.update(keys)
            if len(names) > MAX_KEYS:
                raise ValueError("too many read names")
            self._rules.append((tuple(match), tuple(keys)))

    def _match(self, question):
        words = _words(question, question=True)
        if not words:
            return ()
        # Keep every reachable offset, including shorter matches that a
        # greedy parser would miss. Share work across rules and repeated terms.
        n = len(words)
        hits = {}
        keys = set()
        for pattern, names in self._rules:
            offsets = {0}
            for term in pattern:
                options, lengths = self._terms[term]
                later = set()
                for start in offsets:
                    at = (term, start)
                    if at not in hits:
                        hits[at] = tuple(
                            start + size
                            for size in lengths
                            if start + size <= n and words[start : start + size] in options
                        )
                    later.update(hits[at])
                offsets = later
                if not offsets:
                    break
            if n in offsets:
                if not names:
                    return None
                keys.update(names)
        return tuple(sorted(keys))

    def keys_for(self, question):
        """Return all matching names, or an empty tuple on a block or unknown request."""
        return self._match(question) or ()

    def resolve(self, menu, question):
        """Pass all interpretations together to the caller's trusted ReadMenu."""
        keys = self._match(question)
        if keys is None:
            return defer("blocked")
        if not keys:
            return defer("unrecognized")
        return menu.resolve(keys)
