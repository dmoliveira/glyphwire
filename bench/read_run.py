"""One-token CI decisions on a local server. Run and retain both presentation orders."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from glyphwire._json import dump
from glyphwire.calibration import CalibratedMenu, margins
from glyphwire.compact import compact
from glyphwire.reads import ReadMenu
from glyphwire.records import counter

from .local import Local
from .read_challenge import challenges
from .read_tasks import ROUTES, WORDS, anchor, case, choices, examples, messages, schedule

ALPHA = 0.01
PROFILES = ("smol", "coder")
MODEL_HASHES = {
    "smol": "decd2598bc2c8ed08c19adc3c8fdd461ee19ed5708679d1c54ef54a5a30d4f33",
    "coder": "cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046",
}
ROOT = Path("results/reads")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def profile(name):
    files = (
        "bench/read_tasks.py",
        "bench/read_run.py",
        "bench/read_challenge.py",
        "glyphwire/calibration.py",
        "glyphwire/reads.py",
    )
    return sha(b"".join(Path(f).read_bytes() for f in files) + MODEL_HASHES[name].encode())


def request(t, arm, count, tokens):
    packet = compact(t.raw, count, format="rows") if arm == "table" else None
    prompt = messages(t, arm, packet.text if packet else None)
    ids = [tokens[key] for key in choices(t, arm)]
    grammar = "root ::= " + " | ".join(f"<[{token}]>" for token in ids)
    # Equal bias keeps all post-sampling mass inside the alphabet even on the
    # server's fast path. We verify the full support and normalization below.
    return dict(
        model="glyphwire-local",
        messages=prompt,
        temperature=1.0,
        seed=72,
        max_tokens=1,
        cache_prompt=False,
        stream=False,
        grammar=grammar,
        logit_bias={str(k): 100 for k in ids},
        top_k=0,
        top_p=1,
        min_p=0,
        logprobs=True,
        post_sampling_probs=True,
        top_logprobs=len(choices(t, arm)),
    )


def decode(response, allowed, tokens):
    usage = response["usage"]
    if usage["completion_tokens"] != 1 or usage["prompt_tokens_details"]["cached_tokens"] != 0:
        raise ValueError("expected one new output token without cached inputs")
    details = response["choices"][0]["logprobs"]["content"]
    if len(details) != 1:
        raise ValueError("expected one distribution")
    options = details[0]["top_probs"]
    scores = {item["token"]: item["prob"] for item in options}
    if len(scores) != len(options) or set(scores) != set(allowed):
        raise ValueError("incomplete distribution")
    if any(tokens[item["token"]] != item["id"] for item in options):
        raise ValueError("unexpected label ID")
    margins(scores)
    if allowed == WORDS:
        return {k: scores[w] for k, w in zip(ROUTES, WORDS, strict=True)}
    return {k: scores[k] for k in allowed}


def mix(question, scores):
    """A predeclared secondary control. Give a single matching phrase 75% of the mass."""
    phrase = anchor(question)
    if phrase == "H":
        return scores
    return {k: 0.25 * p + 0.75 * (k == phrase) for k, p in scores.items()}


def winner(scores):
    return max(scores, key=scores.get)


def frame_code(response):
    if response["status"] == "missing":
        return "N"
    if response["status"] == "defer":
        return "H"
    return response["value"]


def fit(records, identity):
    tasks = list(examples(True))
    if len(records) != len(tasks):
        raise ValueError("missing calibration data")
    result = {}
    for tag in ("model", "mixed"):
        entries = []
        for t, row in zip(tasks, records, strict=True):
            if row["name"] != t.name:
                raise ValueError("unexpected calibration order")
            raw = row["scores"]
            entries.append((raw if tag == "model" else mix(t.question, raw), t.key))
        result[tag] = CalibratedMenu.fit(entries, profile=identity + tag, reject="H", alpha=ALPHA)
    return result


def decision(menu, model, identity, scores):
    return frame_code(model.resolve(menu, scores, profile=identity))


def trial(client, t, arm, count, identity, tokens, models=None):
    start = time.perf_counter_ns()
    body = request(t, arm, count, tokens)
    response = client.request("/v1/chat/completions", body)
    scores = decode(response, choices(t, arm), tokens)
    top = winner(scores)
    answers = {}
    if arm == "route" and models:
        menu = ReadMenu(t.snapshot())
        answers["route"] = decision(menu, models["model"], identity + "model", scores)
    stop = time.perf_counter_ns()
    elapsed = (stop - start) / 1e9
    if arm == "route" and models:
        answers["top"] = frame_code(menu.resolve([top]))
        answers["mixed"] = decision(
            menu, models["mixed"], identity + "mixed", mix(t.question, scores)
        )
    elif arm != "route":
        answers[arm] = top
    stats = response["timings"]
    return {
        "name": t.name,
        "arm": arm,
        "input": response["usage"]["prompt_tokens"],
        "output": 1,
        "cached": 0,
        "request": sha(dump(body).encode()),
        "scores": scores,
        "answers": answers,
        "seconds": elapsed,
        "prefill_ms": stats["prompt_ms"],
        "decode_ms": stats["predicted_ms"],
    }


def inputs(calibration):
    if calibration == "challenge":
        for t in challenges():
            yield t, 0, 0, "route"
    elif calibration:
        for t in examples(True):
            yield t, 0, 0, "route"
    else:
        yield from schedule()


def read_records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def run(name, development):
    ident = profile(name)
    client = Local()
    info = client.request("/props")
    path = Path(info["model_path"])
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != MODEL_HASHES[name]:
            raise ValueError("unexpected local checkpoint")
    count = counter()
    tokens = {}
    for label in (*"ABCDEFGHIJKLMNOPQRSTUVWXYZ", *WORDS):
        ids = client.tokens(label)
        if len(ids) != 1 or type(ids[0]) is not int or ids[0] in tokens.values():
            raise ValueError("each label must use one distinct token")
        tokens[label] = ids[0]
    # Development and warm-up use separate seeds from calibration and testing.
    for arm in ("route", "raw", "table"):
        t = case(10007, 0)
        first = trial(client, t, arm, count, ident, tokens)
        print("warm-up", arm, first["input"], first["seconds"], flush=True)
    if development:
        for i in range(10):
            t = case(10007, i + 1)
            row = trial(client, t, "route", count, ident, tokens)
            print(t.question, t.key, winner(row["scores"]), round(max(row["scores"].values()), 3))
        return
    out = ROOT / name
    out.mkdir(exist_ok=True, parents=True)
    meta = {
        "token_ids": tokens,
        "checkpoint": name,
        "sha256": MODEL_HASHES[name],
        "profile": ident,
        "llama_cpp": info["build_info"],
        "alpha": ALPHA,
        "slots": info["total_slots"],
    }
    env = out / "environment.json"
    if env.exists() and json.loads(env.read_text()) != meta:
        raise ValueError("do not mix profiles")
    env.write_text(json.dumps(meta, indent=2) + "\n")
    models = None
    for cal, file in [(True, "calibration"), (False, "observations"), ("challenge", "challenge")]:
        dest = out / (file + ".jsonl")
        prior = read_records(dest) if dest.exists() else []
        with dest.open("a", encoding="utf-8") as f:
            for j, (t, rep, pos, arm) in enumerate(inputs(cal)):
                if j < len(prior):
                    prev = prior[j]
                    if (prev["name"], prev["rep"], prev["pos"], prev["arm"]) != (
                        t.name,
                        rep,
                        pos,
                        arm,
                    ):
                        raise ValueError("broken resume point")
                    continue
                try:
                    row = trial(client, t, arm, count, ident, tokens, models)
                except Exception as exc:
                    with (out / "stops.jsonl").open("a", encoding="utf-8") as log:
                        log.write(
                            dump(
                                dict(
                                    stage=file,
                                    name=t.name,
                                    rep=rep,
                                    pos=pos,
                                    arm=arm,
                                    error=type(exc).__name__,
                                )
                            )
                            + "\n"
                        )
                    raise
                row.update(rep=rep, pos=pos)
                f.write(dump(row) + "\n")
                f.flush()
                if (j + 1) % 50 == 0:
                    print(file, j + 1, flush=True)
        if cal is True:
            models = fit(read_records(dest), ident)
            print("calibration complete", [(k, v.threshold) for k, v in models.items()], flush=True)
    print("SCORED", name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=PROFILES)
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    run(args.model, args.development)
