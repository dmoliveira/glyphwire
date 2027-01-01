"""Exploratory zero-inference control. Compare the visible name with every legal choice."""

import json

from .study import cases, visible_name


def predict(record):
    name = visible_name(record["value"])
    return name if name in record["choices"] else None


def control():
    groups = {}
    errors = []
    for task, batch in cases().items():
        group = groups.setdefault(
            "Repeated" if task.startswith("repeat-") else "New", dict(correct=0, wrong=0, review=0)
        )
        for _, record in batch:
            label = predict(record)
            outcome = (
                "review" if label is None else "correct" if label == record["truth"] else "wrong"
            )
            group[outcome] += 1
            if outcome == "wrong":
                errors.append(
                    dict(
                        task=task,
                        file=record["file"],
                        line=record["line"],
                        answer=label,
                        expected=record["truth"],
                    )
                )
    return dict(groups=groups, errors=errors)


if __name__ == "__main__":
    print(json.dumps(control(), indent=2))
