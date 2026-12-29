"""Bind whole, operator-approved request strings to registered read keys."""

from ._json import MAX_BYTES, check_json, check_text, dump
from .reads import MAX_KEYS, _field, defer


class PhraseBook:
    """Exact matches only. Leave unknown questions to the application."""

    def __init__(self, phrases):
        if type(phrases) is not dict or not 1 <= len(phrases) <= 4096:
            raise ValueError("expected a nonempty phrase book")
        check_json(phrases)
        check_text(dump(phrases), MAX_BYTES)
        self._entries = {}
        for question, keys in phrases.items():
            check_text(question, 1024)
            if not question.strip() or not question.isprintable():
                raise ValueError("invalid question")
            if (
                type(keys) is not list
                or not 1 <= len(keys) <= MAX_KEYS
                or not all(_field(k) for k in keys)
                or len(keys) != len(set(keys))
            ):
                raise ValueError("expected registered read names")
            self._entries[question] = tuple(keys)

    def keys_for(self, question):
        if type(question) is not str or len(question) > 1024:
            return ()
        return self._entries.get(question, ())

    def resolve(self, menu, question):
        keys = self.keys_for(question)
        if not keys:
            return defer("unrecognized")
        return menu.resolve(keys)
