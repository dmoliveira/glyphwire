"""One-use, host-owned reply for a client that requires one last model turn."""

from threading import Lock

from ._json import check_json, dump, load
from .reads import MAX_IDS, _identifier, defer


def _valid_value(value):
    if _identifier(value):
        return True
    return (
        type(value) is list
        and len(value) <= MAX_IDS
        and all(_identifier(v) and type(v) is type(value[0]) for v in value)
        and value == sorted(set(value))
    )


class ReadReply:
    """Hold a trusted, authorized result locally and offer only a status to a model.

    Construct one instance per request. Route the corresponding response only to
    that instance. This is a data-retention aid, not a source or permission check.
    Prefer direct rendering when a model response is unnecessary.
    """

    def __init__(self, trusted):
        if type(trusted) is not dict:
            raise ValueError("expected a verified result")
        check_json(trusted)
        status = trusted.get("status")
        if (
            status == "answer"
            and set(trusted) == {"status", "value"}
            and _valid_value(trusted["value"])
        ):
            self._code = "A"
        elif status == "missing" and set(trusted) == {"status"}:
            self._code = "M"
        elif (
            status == "defer"
            and set(trusted) == {"status", "reason"}
            and type(trusted["reason"]) is str
        ):
            self._code = "H"
            trusted = defer("source")
        else:
            raise ValueError("expected a typed read result")
        self._status = status
        self._lock = Lock()
        self._data = dump(trusted)

    @property
    def status(self):
        return self._status

    def finish(self, code):
        """Consume even invalid replies. Never return any text supplied by the model."""
        with self._lock:
            data, self._data = self._data, None
        if data is None:
            return defer("used")
        if self._code == "H":
            return defer("source")
        if type(code) is not str or code != self._code:
            return defer("hold" if type(code) is str and code == "H" else "reply")
        return load(data)
