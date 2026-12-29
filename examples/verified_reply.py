"""Match the one-ID model reply against the host result in the paired lookup experiment."""

import re


def check_copy(verified, candidate):
    """For this benchmark only, IDs are A through Z and STOP means absence.

    Prefer displaying the original typed result when the host can finish directly.
    The first argument must come from the host's own verified read on this request.
    No model-written text is forwarded, even on a match.
    """
    refusal = {"status": "defer", "reason": "copy"}
    if type(verified) is not dict or type(candidate) is not str or len(candidate) > 64:
        return refusal
    token = candidate.strip(" \t\n\r")
    if token == "STOP" and verified == {"status": "missing"}:
        return {"status": "missing"}
    if re.fullmatch("[A-Z]", token) and verified == {"status": "answer", "value": token}:
        return {"status": "answer", "value": verified["value"]}
    return refusal
