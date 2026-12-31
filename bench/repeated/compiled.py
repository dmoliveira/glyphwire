"""Research only. A trusted host binds a batch of independent job-list questions."""

from dataclasses import dataclass

from glyphwire.job_page import bound_answer, make_binding
from glyphwire.phrases import PhraseBook
from glyphwire.read_grammar import ReadGrammar

from .tasks import QUESTIONS, recognize

# Operator-reviewed additions to the built-in job-ID list mode. Do not interpret
# "hit their time limit" as a confirmed timeout conclusion.
PREFIXES = (
    "which jobs",
    "which job ids",
    "list job ids that",
    "give the ids of jobs that",
    "list jobs that",
)
PREDICATES = {
    "failure": ["failed", "had a failure", "ended in failure", "had a failure conclusion"],
    "success": ["passed", "succeeded", "finished successfully", "had a success conclusion"],
    "skipped": ["were skipped", "got skipped", "had a skipped conclusion"],
    "cancelled": [
        "were canceled",
        "were cancelled",
        "ended in cancellation",
        "had a cancelled conclusion",
    ],
    "timed_out": ["timed out"],
}
EXTENSION = ReadGrammar(
    {
        "terms": {"prefix": list(PREFIXES), **PREDICATES},
        "rules": [{"match": ["prefix", state], "keys": [state]} for state in PREDICATES],
    }
)
# Literal API spelling contains an underscore, outside the normal word grammar.
API = PhraseBook({p + " had a timed_out conclusion?": ["timed_out"] for p in PREFIXES})
SYMBOL = {
    "failure": "F",
    "success": "S",
    "cancelled": "C",
    "skipped": "K",
    "timed_out": "T",
    None: "H",
}


def classify(question):
    if type(question) is not str or len(question) > 1024 or not question.isascii():
        return None
    keys = set(EXTENSION.keys_for(question)) | set(API.keys_for(question.lower()))
    original = recognize(question)
    if original:
        keys.add(original)
    return keys.pop() if len(keys) == 1 else None


@dataclass(frozen=True)
class Batch:
    # Retain on the trusted side. Only the vector may go through a model.
    queries: tuple
    states: tuple
    bindings: tuple

    @property
    def vector(self):
        return "".join(SYMBOL[state] for state in self.states)

    def verify(self, vector, queries, page):
        if type(vector) is not str or vector != self.vector or queries != self.queries:
            raise ValueError("changed batch")
        answers = []
        for state, cfg in zip(self.states, self.bindings, strict=True):
            if cfg is None:
                answers.append(None)
                continue
            checked = bound_answer(page, QUESTIONS[state], cfg)
            if checked["status"] != "answer":
                raise ValueError("changed delivery")
            answers.append(checked["value"])
        return answers


def bind(source, queries):
    if (
        type(queries) is not tuple
        or not 1 <= len(queries) <= 8
        or any(type(q) is not str or len(q) > 1024 for q in queries)
    ):
        raise ValueError("expected a bounded tuple of questions")
    states = []
    bindings = []
    for q in queries:
        state = classify(q)
        config = None
        if state is not None:
            try:
                config = make_binding(
                    source["run"], source["attempt"], source["response"], QUESTIONS[state]
                )["actions"]
            except ValueError:
                state = None
        states.append(state)
        bindings.append(config)
    return Batch(queries, tuple(states), tuple(bindings))
