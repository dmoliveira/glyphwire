"""A restricted vocabulary for one CI run with four *exclusive* job outcomes.

The caller selects the build, verifies the source and authorizes the read.
A task means a job in this dialect. The producer supplies an independent
inventory and a receipt covering the events. The user supplies only wording.
"""

import re

from .contracts import ReadContract
from .read_grammar import ReadGrammar
from .reads import ReadMenu, _identifier

STATES = {"F": "failed", "T": "timeout", "C": "cancelled", "S": "skipped"}
DESCRIPTIONS = {
    "F": [
        "failed",
        "had a failing assertion",
        "exited with a nonzero status",
        "ended in a test failure",
        "returned exit code 1",
        "did not pass its tests",
        "hit an assertion failure",
        "ended with a failed test",
        "turned red on a broken test",
        "reported an assertion failure",
        "errored out",
        "errored out with a test exception",
        "broke a unit test",
        "reported an unsuccessful test",
        "returned a nonzero exit code",
        "failed its tests",
        "failed a test",
        "exited with a nonzero code",
    ],
    "T": [
        "had a timeout",
        "timed out",
        "ran past its time limit",
        "exceeded the time budget",
        "was stopped by the timer",
        "ran too long",
        "hit the deadline",
        "took too long to finish",
        "was killed when the clock ran out",
        "ran over its time budget",
        "ran out of time",
        "hit its deadline",
        "exceeded its allotted minutes",
        "overran the allotted window",
        "was terminated after exceeding the runtime cap",
        "exceeded its time limit",
        "exceeded the time limit",
        "exceeded the allowed runtime",
    ],
    "C": [
        "was cancelled",
        "was canceled by a user",
        "was aborted by its owner",
        "was stopped manually",
        "someone cancelled",
        "an operator aborted",
        "was interrupted by the operator",
        "a user stopped",
        "was withdrawn by the owner",
        "was cancelled by hand",
        "was canceled by hand",
        "the maintainer aborted",
        "a human interrupted",
        "was halted by its maintainer",
        "was called off by the release team",
        "a human stopped early",
        "was canceled",
        "was manually cancelled",
        "was manually canceled",
        "was cancelled by a user",
        "was canceled manually",
        "was cancelled manually",
    ],
    "S": [
        "was skipped",
        "did not run",
        "was excluded by the condition",
        "was skipped by the workflow",
        "never started because its condition was false",
        "the pipeline skipped",
        "was intentionally left out",
        "was omitted by the workflow",
        "was bypassed by a branch rule",
        "was bypassed by a conditional",
        "never launched due to a guard",
        "was left off the schedule",
        "did not run because its condition was false",
        "was omitted during scheduling",
        "the branch filter excluded",
        "didn't run because of an if guard",
        "was intentionally never launched",
        "ci chose to bypass",
        "was skipped by a condition",
    ],
}


def specification():
    terms = {
        "ask": ["which", "what", "please tell me which", "can you tell me which", "tell me which"],
        "report": [
            "find",
            "name",
            "identify",
            "show",
            "show me",
            "give me",
            "please report",
            "report",
            "i need",
            "i want",
            "give the id of",
            "give the name of",
            "please identify",
            "please find",
            "just identify",
            "i'm looking for",
        ],
        "unit": ["job", "task"],
        "relative": [
            "the job that",
            "the task that",
            "the job id for the task that",
            "the job id for the task",
        ],
        "suffix": ["from the build", "for this build", "in this build"],
        "noun": ["job", "job id", "task", "task id"],
        "the": ["the"],
        "exit": [
            "with the nonzero return code",
            "with a nonzero exit code",
            "with the failed test",
        ],
        "timer": ["did the watchdog kill for running too long"],
        "manual": [
            "did the operator halt by hand",
            "did the release manager stop via the ui",
            "did a maintainer kill on purpose",
            "did we manually terminate",
        ],
        "running": ["running job", "running task", "execution"],
        "verb": ["the branch filter excluded", "ci chose to bypass"],
        "timeout_question": ["is there a job id for the timeout", "what is the timed out job id"],
        "failed": ["failed", "failing"],
        "timeout": ["timed out", "timeout"],
        "cancelled": ["cancelled", "canceled", "manually cancelled", "manually canceled"],
        "skipped": ["skipped"],
    }
    rules = []

    def add(key, *patterns):
        for pattern in patterns:
            rules.append(dict(match=pattern.split(), keys=[key]))

    for key, state in STATES.items():
        terms[key] = DESCRIPTIONS[key]
        add(
            key,
            f"ask unit {key}",
            f"report relative {key}",
            f"report the {state} noun",
            f"report the {state} noun suffix",
        )
    add("F", "report the unit exit")
    add("T", "ask unit timer", "timeout_question")
    add("C", "ask unit manual", "ask running manual")
    add("S", "report the unit verb")
    return dict(terms=terms, rules=rules)


def status_terms():
    """Use only status descriptions. The more specific study dialect needs opt-in."""
    source = specification()
    phrases = {
        "F": ["failed", "had a failure", "ended in failure", "was marked failed"],
        "T": ["timed out", "had a timeout", "was marked timed out"],
        "C": ["was cancelled", "was canceled", "was marked cancelled", "was marked canceled"],
        "S": ["was skipped", "was marked skipped"],
    }
    terms = {
        name: source["terms"][name]
        for name in ("ask", "report", "unit", "relative", "noun", "the", "suffix")
    }
    terms.update(phrases)
    terms.update(
        {
            "failed": ["failed"],
            "cancelled": ["cancelled", "canceled"],
            "timeout": ["timed out", "timeout"],
            "skipped": ["skipped"],
        }
    )
    rules = [rule for rule in source["rules"] if set(rule["match"]) <= terms.keys()]
    return {"terms": terms, "rules": rules}


GRAMMARS = {"states": ReadGrammar(status_terms()), "reviewed": ReadGrammar(specification())}

_NUMBER = r"([1-9][0-9]{0,8})"
_PREFIX = re.compile(
    r"(?:(?:build |run |ci #)" + _NUMBER + r"\. |for pipeline run " + _NUMBER + r", )(.+)"
)
_SUFFIX = re.compile(r"(.+) (?:in|on|for) build " + _NUMBER + r"([?.]?)")
_EXCLUSION = re.compile(
    r"(?:ignore the (failed|timeout|cancelled|skipped) category|"
    r"the (failed|timeout|cancelled|skipped) result is unrelated|"
    r"exclude (failed|timeout|cancelled|skipped) jobs)\."
)


def interpretations(question, build, *, vocabulary="states"):
    """Read one build qualifier and at most one explicit category exclusion."""
    if (
        type(vocabulary) is not str
        or vocabulary not in GRAMMARS
        or type(build) is not int
        or not 1 <= build <= 999_999_999
        or type(question) is not str
        or not 0 < len(question) <= 1024
        or not question.isascii()
        or not question.isprintable()
    ):
        return ()
    core = " ".join(question.lower().split())
    if prefix := _PREFIX.fullmatch(core):
        if int(prefix[1] or prefix[2]) != build:
            return ()
        core = prefix[3]
    elif suffix := _SUFFIX.fullmatch(core):
        if int(suffix[2]) != build:
            return ()
        core = suffix[1] + suffix[3]
    # In this dialect an exclusion rules out a category as an interpretation.
    # It never filters a job's history or removes particular attempts.
    excluded = None
    if side := _EXCLUSION.search(core):
        if vocabulary != "reviewed":
            return ()
        excluded = next(x for x in side.groups() if x)
        if side.start() == 0 and core[side.end() :].startswith(" "):
            core = core[side.end() + 1 :]
        elif side.end() == len(core) and core[: side.start()].endswith(" "):
            core = core[: side.start() - 1]
        else:
            return ()
    names = GRAMMARS[vocabulary].keys_for(core)
    return () if any(STATES[k] == excluded for k in names) else names


def coherent(rows):
    """Every attempt is unique and consecutive. Derive latest independently."""
    histories = {}
    for row in rows:
        if set(row) != {"id", "job", "suite", "attempt", "build", "latest", "state"}:
            return False
        job, n = row["job"], row["attempt"]
        if (
            type(n) is not int
            or n < 1
            or type(job) is not str
            or not _identifier(job)
            or type(row["suite"]) is not str
            or not row["suite"]
            or type(row["latest"]) is not bool
            or row["state"] not in (*STATES.values(), "passed")
        ):
            return False
        history = histories.setdefault(job, {})
        if n in history:
            return False
        history[n] = row
    for history in histories.values():
        last = len(history)
        if max(history) != last or len({row["suite"] for row in history.values()}) != 1:
            return False
        if any(row["latest"] != (i == last) for i, row in history.items()):
            return False
    return True


class CIHistory:
    """Construct from independent host facts. Refresh on every change."""

    def __init__(self, build, expected, *, vocabulary="states"):
        if type(vocabulary) is not str or vocabulary not in GRAMMARS:
            raise ValueError("unknown CI vocabulary")
        self._vocabulary = vocabulary
        if type(build) is not int or not 1 <= build <= 999_999_999:
            raise ValueError("invalid build")
        self._build = build
        self._inventory = ReadContract(
            {
                "index": "id",
                "expected": expected,
                "scope": {"build": build},
                "query": {"select": "id", "where": {"build": build}, "mode": "count"},
            }
        )

    def receipt(self, delivery):
        """Only the trusted producer should issue this value."""
        token = self._inventory.receipt(delivery)
        if set(delivery) != {"complete", "rows"} or not coherent(delivery["rows"]):
            raise ValueError("invalid history")
        return token

    def ask(self, question, delivery, receipt):
        """Inputs must be stable for the duration of the call."""
        keys = interpretations(question, self._build, vocabulary=self._vocabulary)
        if not keys:
            return {"status": "defer", "reason": "unrecognized"}
        menu = self.checked_menu(delivery, receipt)
        if menu is None:
            return {"status": "defer", "reason": "history"}
        return menu.resolve(keys)

    def checked_menu(self, delivery, receipt):
        """For authorized callers. Only a consistent, complete history yields a menu."""
        result = self._inventory.verify(delivery, receipt)
        if result["status"] != "answer":
            return None
        if set(delivery) != {"complete", "rows"} or not coherent(delivery["rows"]):
            return None
        queries = {
            key: {"select": "job", "where": {"state": state}, "optional": {"latest": True}}
            for key, state in STATES.items()
        }
        try:
            return ReadMenu(delivery | {"queries": queries})
        except ValueError:
            # Even a valid delivery may leave too little space for four queries.
            return None
