"""Optional split calibration for a fixed, fully scored menu, including a reject key."""

import math
from dataclasses import dataclass
from fractions import Fraction


def margins(scores):
    """Nonconformity of each possible target. Lower means stronger support."""
    if type(scores) is not dict or not 2 <= len(scores) <= 32:
        raise ValueError("expected two to 32 probabilities")
    for key, s in scores.items():
        if (
            type(key) is not str
            or not key
            or len(key) > 64
            or type(s) not in (float, int)
            or not 0 <= s <= 1
        ):
            raise ValueError("invalid key or probability")
    if abs(math.fsum(scores.values()) - 1) > 1e-5:
        raise ValueError("expected the full distribution")
    return {i: max(v for j, v in scores.items() if i != j) - p for i, p in scores.items()}


@dataclass(frozen=True)
class CalibratedMenu:
    """A per-profile prediction set. Calibrate afresh on model, prompt or menu changes."""

    profile: str
    keys: tuple[str, ...]
    reject: str
    threshold: float
    samples: int

    @classmethod
    def fit(cls, examples, *, profile, reject, alpha=0.01):
        """examples yields (all menu probabilities, true key), from a separate sample."""
        if (
            type(alpha) is not float
            or not 0 < alpha < 1
            or type(profile) is not str
            or not profile
            or type(reject) is not str
        ):
            raise ValueError("expected a profile, reject key and probability")
        values = []
        keys = ()
        for scores, truth in examples:
            measure = margins(scores)
            if not keys:
                keys = tuple(sorted(measure))
            if (
                tuple(sorted(measure)) != keys
                or type(truth) is not str
                or truth not in keys
                or reject not in keys
            ):
                raise ValueError("inconsistent calibration data")
            values.append(measure[truth])
        if not values:
            raise ValueError("calibration data required")
        n = len(values)
        rank = math.ceil((n + 1) * (1 - Fraction(str(alpha))))
        # With too little data the full menu including rejection is plausible.
        threshold = sorted(values)[rank - 1] if rank <= n else 1.0
        return cls(profile, keys, reject, threshold, n)

    def plausible(self, scores, *, profile):
        if profile != self.profile:
            raise ValueError("changed profile")
        values = margins(scores)
        if tuple(sorted(values)) != self.keys:
            raise ValueError("changed menu")
        return tuple(k for k in self.keys if values[k] <= self.threshold)

    def resolve(self, menu, scores, *, profile):
        from .reads import defer

        try:
            if set(self.keys) != set(menu.keys) | {self.reject} or self.reject in menu.keys:
                return defer("profile")
            plausible = self.plausible(scores, profile=profile)
        except ValueError:
            return defer("profile")
        if not plausible or self.reject in plausible:
            return defer("uncertain")
        return menu.resolve(plausible)
