"""Experimental route suggestions for ten benchmark intents. No tool invocation."""

import math
import re
from collections import Counter, defaultdict


def normalize(text):
    return " ".join(text.lower().split()).rstrip(".?")


def features(text, view):
    if view == "characters":
        s = " " + text + " "
        return Counter(s[i : i + 3] for i in range(len(s) - 2))
    return Counter(re.findall(r"[a-z]+|\d+", text))


def unit(counts, weights, unseen):
    v = {k: (1 + math.log(n)) * weights.get(k, unseen) for k, n in counts.items()}
    length = math.sqrt(sum(x * x for x in v.values()))
    return {k: x / length for k, x in v.items()} if length else {}


class Neighbor:
    """Nearest training example by cosine, with a margin over the next distinct class."""

    def __init__(self, train, view):
        self.view = view
        docs = [(features(normalize(q), view), k) for q, k in train]
        freq = Counter(x for terms, _ in docs for x in terms)
        self.unseen = 1 + math.log(1 + len(docs))
        self.idf = {k: self.unseen - math.log(1 + n) for k, n in freq.items()}
        self.labels = [k for _, k in docs]
        self.index = defaultdict(list)
        for i, (terms, _) in enumerate(docs):
            for word, weight in unit(terms, self.idf, self.unseen).items():
                self.index[word].append((i, weight))

    def rank(self, s):
        scores = defaultdict(float)
        for k, x in unit(features(s, self.view), self.idf, self.unseen).items():
            for i, y in self.index.get(k, ()):
                scores[i] += x * y
        tops = {k: 0.0 for k in self.labels}
        for i, v in scores.items():
            label = self.labels[i]
            tops[label] = max(v, tops[label])
        top, other = sorted(tops, key=lambda k: (-tops[k], k))[:2]
        return top, tops[top], tops[top] - tops[other]


# The suggestion must have a compatible subject, a question about the
# requested property, and evidence for any needed argument in the raw text.
COUNT = "GetNumberOfCommitByDate"
BODY = "GetCommitBodyByDatePeriod"
HISTORY = "GetCommitsInfoAboutSpecificClass"
WORK = "MostDeveloperHasOpenedBugs"
FILES = "MostFileContainsBugs"
FAULT = "BuggyCommitsByDate"
FRACTION = "FixingCommitsIntroducedBugs"
EXPERT = "GetDevelopersWhoHasExperianceToFixBug"
FIX = "FixingCommitsForBugTicket"
CAUSE = "IntroducedBugsByCommit"
CLASSES = {COUNT, BODY, HISTORY, WORK, FILES, FAULT, FRACTION, EXPERT, FIX, CAUSE}

_SHA = re.compile(r"\b[0-9a-f]{7,40}\b")
_FILE = re.compile(r"(?<![\w.])[\w$./-]+\.(?:java|scala|py|rb|xml|c|cc|h|kt)\b")
_CAMEL = re.compile(r"\b(?=[A-Za-z0-9]*[a-z])[A-Z][a-zA-Z0-9]*[A-Z][a-zA-Z0-9]*\b")
_ISSUE = re.compile(
    r"\b[a-z]{2,16}-[0-9]+\b|\b(?:kafka|ticket|bug|issue|problem|defect|jira)\s*(?:id\s*)?#?\d+\b|#\d+\b"
)
_DATE = re.compile(r"\b(?:19|20)\d{2}\b|\b\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}\b")
_TIME = set(
    "today yesterday week weeks month months year years days day monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december jan feb mar apr jun jul aug sep sept oct nov dec".split()
)
_BUG = set(
    "bug bugs buggy problem problems issue issues fault faults defect defects defective error errors".split()
)
_FIX = set(
    "fix fixed fixes fixing fixer solved solve resolved resolve resolving addressed address removed removing".split()
)
_CAUSE = set(
    "introduced introducing introduce creates created caused causing added induced inducing generated because due produces produced insert inserted".split()
)
_ACTOR = set(
    "developers developer dev devs who contributor contributors programmer person engineer engineers".split()
)
_COMMITS = set("commit commits change changes revisions revision history logs log".split())
_DENY = set(
    "never not no except without only ignore instead excluding exclude excluding remove reset revert translate example cancel start create deploy assign close edit push run then delete drop stop skip showme different other another unless across also compare".split()
)
_EXTRA = set(
    """
a an the of to for in and by from on between all this these those which whose what how who give show display name fetch find tell get return provide can you could please i my me us would want like need know list during within over last previous past date period as s since until regarding related about are were is was most maximum highest number many count total affected specific top percentage percent proportion ratio often more has have had introduced responsible experienced experience fixed fixes fixed busiest workload summary recent project repository issue ticket id kafka jira class classes file files filename code source change changes commit commits new patched time history log much fixing buggy buggier common frequently buggiest assigned open currently opened pending full information body with into made done happened occurred pushed do does did belong an other than long both their details working worked work on them ones ever there information number top having caused contains contain having assigned any amount text message messages through between range per regression
""".split()
)


def words(s):
    return set(re.findall(r"[a-z]+", s))


def evidence(raw, vocab):
    if not 0 < len(raw) <= 384 or not raw.isascii() or not raw.isprintable():
        return None
    s = " ".join(raw.lower().split())
    if s.endswith(("?", ".")):
        s = s[:-1]
    if not re.fullmatch(r"[a-z0-9 #$./,%_-]+", s) or re.search(r"\.\s", s):
        return None
    w = words(s)
    if w & _DENY:
        return None
    hashes = [
        h
        for h in _SHA.findall(s)
        if len(h) == 40 or (not h.isdigit() and any(x.isdigit() for x in h))
    ]
    files = _FILE.findall(s)
    if not files:
        files = _CAMEL.findall(raw)
    issues = _ISSUE.findall(s)
    if not (files or issues or hashes):
        tail = re.search(r"\b(?:for|in|to|of|on) ([A-Z][a-zA-Z0-9]+)(?: file)?[.?]?$", raw)
        if tail and tail[1].lower() not in _TIME | _ACTOR | _BUG | _COMMITS | _FIX | _CAUSE:
            files = [tail[1]]
    if max(len(files), len(issues), len(hashes)) > 1:
        return None
    masked = s
    for v in hashes + files + issues:
        masked = masked.replace(v.lower(), " ")
    temporal = bool(words(masked) & _TIME or _DATE.search(masked))
    if sum(map(bool, (files, issues, hashes, temporal))) > 1:
        return None
    if words(masked) - vocab:
        return None
    bug, fix, cause, person, commit = map(
        lambda bag: bool(w & bag), (_BUG, _FIX, _CAUSE, _ACTOR, _COMMITS)
    )
    maxed = bool(
        w
        & {
            "most",
            "highest",
            "more",
            "top",
            "maximum",
            "busiest",
            "buggiest",
            "buggier",
            "frequently",
        }
    )
    number = bool(w & {"number", "many", "count", "amount", "total"})
    ratio = bool(
        w & {"percentage", "percent", "ratio", "share", "portion", "proportion"} or "%" in s
    )
    if hashes:
        return CAUSE if (bug or cause) and not fix and not number else None
    if issues:
        return FIX if (commit or fix) and not number and not person else None
    if files:
        if (person or "fixer" in w) and (fix or bug or "experience" in w):
            return EXPERT
        if not (bug or fix or number or person) and commit:
            return HISTORY
        return None
    if temporal:
        if fix and w & {"break", "broke", "broken"} and (ratio or number):
            return FRACTION
        if ratio or (fix and bug and cause):
            return FRACTION if commit or (fix and bug) else None
        if (
            bug
            and (commit or "inducing" in w)
            and not fix
            and (cause or w & {"buggy", "defective"})
        ):
            return FAULT
        if commit and not (bug or fix or person or cause):
            return COUNT if number else BODY
        return None
    assigned = w & {"assignments", "assigned", "workload", "busiest", "open", "opened"}
    if (
        person
        and not (cause or commit)
        and (not fix or (w & {"to"} and w & {"fix", "address", "resolve"}))
        and (
            (assigned and (maxed or "workload" in w))
            or (bug and maxed and w & {"have", "has", "more"})
        )
    ):
        return WORK
    if (
        w & {"file", "files", "classes", "class"}
        and (bug or "buggiest" in w)
        and not person
        and maxed
    ):
        return FILES
    return None


class Router:
    def __init__(self, train):
        if {k for _, k in train} != CLASSES:
            raise ValueError("unexpected training labels")
        self.exact = defaultdict(set)
        self.vocab = _TIME | _BUG | _FIX | _CAUSE | _ACTOR | _COMMITS | _EXTRA
        for q, k in train:
            self.exact[normalize(q)].add(k)
            self.vocab.update(words(_FILE.sub(" ", _SHA.sub(" ", q.lower()))))
        self.chars = Neighbor(train, "characters")
        self.bag = Neighbor(train, "words")

    def classify(self, raw):
        s = normalize(raw)
        exact = self.exact.get(s, set())
        literal = next(iter(exact)) if len(exact) == 1 else None
        near, score, gap = self.chars.rank(s)
        second, other, margin = self.bag.rank(s)
        witness = evidence(raw, self.vocab)
        return {
            "literal": literal,
            "nearest": near,
            "margin": near
            if near == second and min(gap, margin) >= 0.08 and min(score, other) >= 0.4
            else None,
            "typed": witness,
            "checked": witness if witness in (near, second) else None,
        }
