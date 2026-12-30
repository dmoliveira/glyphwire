"""Run with python -m examples.ci_questions from the source tree."""

from copy import deepcopy

from glyphwire import CIHistory
from glyphwire.read_examples import examples


def main():
    # A real producer obtains this inventory independently of the received file.
    data = examples()
    original = data["history"]
    spec = data["ci-binding"]["ci"]
    history = CIHistory(spec["build"], spec["expected"])
    receipt = history.receipt(original)
    incoming = deepcopy(original)
    for question in (
        "What task failed?",
        "Which task timed out?",
        "Which task failed on build 73?",
        "Rerun the failed job.",
    ):
        print(question, history.ask(question, incoming, receipt))
    incoming["rows"].pop()
    print("Missing event", history.ask("Which job failed?", incoming, receipt))


if __name__ == "__main__":
    main()
