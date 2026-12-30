"""Render the offline accuracy report from public receipts. The page makes no API calls."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

from glyphwire._version import VERSION
from glyphwire.read_examples import examples
from glyphwire.read_server import bound_read

from . import echo_cases, job_sets, profile_cases, source_cost, timing_split
from .binding_delivery import validate
from .finish_cases import truth
from .finish_report import ROOT
from .press import LOGO

HERE = Path(__file__).with_name("accuracy_site")
SITE = Path("docs/accuracy")
MODELS = {"coder": "Qwen2.5 Coder 1.5B", "smol": "SmolLM2 1.7B"}
COHORTS = ("regression", "new", "echo", "profile")
HOST_NAMES = {
    "codex": "Codex CLI",
    "dsh": "DeepSeek Harness",
    "claude": "Claude Code",
    "gemini": "Gemini CLI",
    "opencode": "OpenCode",
    "copilot": "Copilot CLI",
    "copilot-only": "Copilot CLI · tool only",
}


def require(test, detail):
    if not test:
        raise ValueError(detail)


def read(name):
    return json.loads((ROOT / name).read_bytes())


def csv_text(rows):
    headers = list(dict.fromkeys(k for r in rows for k in r))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=headers, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def demo():
    cases = [
        (
            "A verified ID",
            "What task failed on build 72?",
            "Both Linux attempts failed. The full history and the latest attempt agree.",
        ),
        (
            "No match",
            "Which job was skipped?",
            "All five events are present. None is marked skipped. The host can confirm absence.",
        ),
        (
            "A retry",
            "Which job timed out?",
            "Mac timed out and then passed. Looking only at final attempts changes the answer.",
        ),
        (
            "Unknown cause",
            "Which job returned exit code 1?",
            "The events record status, not an exit code. A failed job could have returned a different number.",
        ),
        (
            "Another build",
            "Which task failed on build 73?",
            "These events belong to build 72. The requested run is outside the approved scope.",
        ),
        (
            "Two requests",
            "Which job failed? Then rerun it.",
            "The extra action is outside the read contract. Matching only the first sentence would discard an instruction.",
        ),
        (
            "Lost event",
            "What task failed on build 72?",
            "A retry disappeared after collection. The independently stored event inventory no longer matches.",
        ),
    ]
    data = []
    for i, (name, q, why) in enumerate(cases):
        fixture = examples()
        history = fixture["history"]
        if i == 6:
            history["rows"].pop()
        spec = fixture["ci-binding"] | {"question": q}
        record = bound_read(history, spec)
        require(
            record["status"] == ("answer" if i == 0 else "missing" if i == 1 else "defer"),
            "sample response changed",
        )
        data.append(dict(name=name, question=q, why=why, reply=record, events=history["rows"]))
    return data


def count(v, key):
    return v.get(key, 0)


def language_rows(language):
    output = []
    for name, r in language["groups"].items():
        for code, value in {"states": language["states"][name], **r["methods"]}.items():
            total = value["n"]
            require(
                total == sum(count(value, k) for k in ("correct", "wrong", "deferred")),
                "inconsistent decision counts",
            )
            output.append(
                dict(
                    suite=name,
                    policy=code,
                    **{
                        k: count(value, k)
                        for k in (
                            "n",
                            "answerable",
                            "correct",
                            "wrong",
                            "deferred",
                            "necessary",
                            "avoidable",
                            "missing",
                        )
                    },
                )
            )
    return output


def flags(item):
    allpairs = item["compared"]["all"]
    flags = item["strict"]["flags"]
    return {
        "time": allpairs["time_saving"],
        "ci": allpairs["time_ci"],
        "sameTime": item["compared"]["same"]["time_saving"],
        "sameCI": item["compared"]["same"]["time_ci"],
        "tokens": allpairs["token_saving"],
        "faster": allpairs["faster"],
        "lost": len(item["compared"]["lost"]),
        "gained": len(item["compared"]["gained"]),
        "extra": len(item["compared"]["extra_turns"]),
        "strict": item["strict"]["passed"],
        "flags": flags,
        "accuracy": item["reliability"],
        "speed": item["speed"],
    }


def timings(directory, meta):
    raw = (ROOT / directory / "observations.jsonl").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == meta["sha256"], "source digest mismatch")
    data = {}
    for line in raw.splitlines():
        r = json.loads(line)
        index = (r["group"], r["task_id"], r["rep"], r["arm"])
        require(index not in data, "duplicate observation")
        data[index] = r["elapsed_ns"]
    require(len(data) == meta["observations"], "incorrect trial size")
    return data


def outcome(reply, expected):
    if reply == expected:
        return "correct"
    if reply["status"] == "defer":
        return "held_missing" if expected["status"] == "missing" else "held_answer"
    if reply["status"] == "missing":
        return "false_absence"
    return "false_match" if expected["status"] == "missing" else "wrong_id"


def diagnostics(directory, name, arms, tasks, study):
    """Count the kinds of misses separately, without treating orders as new requests."""
    groups, misses, reasons = {}, {}, {}
    labels = ("correct", "held_answer", "held_missing", "false_absence", "false_match", "wrong_id")
    for line in (ROOT / directory / "observations.jsonl").read_bytes().splitlines():
        r = json.loads(line)
        if r["group"] != "new":
            continue
        t = tasks[r["task_id"]]
        verdict = outcome(r["reply"], truth(t))
        for family in ("all", t.family):
            key = (r["arm"], family)
            groups.setdefault(key, Counter())[verdict] += 1
            causes = reasons.setdefault(key, Counter())
            if r["reply"]["status"] == "defer":
                causes[r["reply"]["reason"]] += 1
            bad = misses.setdefault(key, set())
            if verdict != "correct":
                bad.add(t.key)
    output = []
    for (arm, family), g in sorted(groups.items()):
        v = arms[arm]
        missed = misses[(arm, family)]
        causes = reasons[(arm, family)]
        require(
            set(causes) <= {"hold", "reply"}
            and causes.total() == g["held_answer"] + g["held_missing"],
            "unclassified hold",
        )
        if family == "all":
            require(g.total() == v["n"] and g["correct"] == v["ok"], "different per-arm numbers")
            require(sorted(missed) == v["missed_tasks"], "different missed questions")
            require(
                g["held_answer"] + g["held_missing"] == v["errors"].get("held", 0),
                "different hold count",
            )
        else:
            require(g.total() == 300, "missing task family")
        output.append(
            dict(
                model=name,
                study=study,
                method=arm,
                family=family,
                explicit_hold=causes["hold"],
                rejected_reply=causes["reply"],
                lookups=g.total() // 2,
                attempts=g.total(),
                **{k: g[k] for k in labels},
                missed_lookups=len(missed),
            )
        )
    require(len(output) == 20, "unexpected family count")
    return output


def model_results(preview):
    output = {}
    metrics = []
    pairs = []
    breakdown = []
    overheads = []
    tasks = {t.key: t for t in echo_cases.cohorts()["new"]}
    require(len(tasks) == len({t.request for t in tasks.values()}) == 600, "wording set changed")
    fresh = {t.key: t for t in profile_cases.cohorts()["new"]}
    require(
        len(fresh) == len({t.request for t in fresh.values()}) == 600,
        "screening test wording changed",
    )
    for model, name in MODELS.items():
        methods = {}
        sources = {}
        for phase in COHORTS:
            follow = phase == "echo"
            screen = phase == "profile"
            directory = (phase + "-" if follow or screen else "") + model
            if preview and not (ROOT / directory / "summary.json").exists():
                continue
            meta = read(directory + "/summary.json")
            require(meta["environment"]["model"] == model, "different model")
            if directory not in sources:
                sources[directory] = timings(directory, meta)
            raw = sources[directory]
            if screen:
                locked = read("plan-" + model + ".json")
                require(
                    meta["selected"] == locked["selected"] and meta["screen"]["n"] == 128,
                    "profile changed",
                )
                summary = meta["comparison"]
                arms = summary["arms"]
                contrasts = {"copy": summary}
                always = summary["always_A"]
                head = meta["selected"]
                old = None
            elif follow:
                arms = meta["arms"]
                contrasts = meta["comparisons"]
                always = meta["always_A"]
                head = "echo"
                old = meta["regression"]
                require(
                    meta["prior_sha256"] == read(model + "/summary.json")["sha256"], "prior changed"
                )
            else:
                summary = meta["groups"][phase]
                arms = summary["arms"]
                contrasts = {"copy": summary}
                always = summary["always_A"]
                head = "reference"
                old = None
            count_tasks = 400 if phase == "regression" else 600
            for arm, v in arms.items():
                require(
                    v["n"] == 2 * count_tasks and v["n"] == v["ok"] + sum(v["errors"].values()),
                    "bad denominator",
                )
                require(
                    v["tool_calls"] == v["n"] and v["turns"] == (0 if arm == "direct" else v["n"]),
                    "unaccounted calls",
                )
                metrics.append(
                    dict(
                        model=name,
                        study=phase,
                        arm=arm,
                        offline_replay=arm == "checked",
                        unique_lookups=count_tasks,
                        **{
                            k: v[k]
                            for k in (
                                "n",
                                "ok",
                                "turns",
                                "tool_calls",
                                "prompt_tokens",
                                "completion_tokens",
                                "tokens",
                                "elapsed_seconds",
                                "p50",
                                "p95",
                                "p99",
                                "tool_seconds",
                                "prefill_ms",
                                "decode_ms",
                            )
                        },
                        wrong=v["errors"].get("wrong", 0),
                        held=v["errors"].get("held", 0),
                    )
                )
            comparisons = {}
            for baseline, item in contrasts.items():
                result = flags(item)
                group = "new" if follow or screen else phase
                delta = [
                    (t - raw[(g, q, rep, head)]) / 1e6
                    for (g, q, rep, k), t in raw.items()
                    if g == group and k == baseline
                ]
                require(
                    len(delta) == 2 * count_tasks and sum(d > 0 for d in delta) == result["faster"],
                    "different pairs",
                )
                result["delta"] = [round(x, 6) for x in delta]
                result["slower"] = sum(x < 0 for x in delta)
                comparisons[baseline] = result
                pairs.append(
                    dict(
                        model=name,
                        study=phase,
                        base=baseline,
                        candidate=head,
                        pairs=len(delta),
                        time_saved_pct=result["time"],
                        low95=result["ci"][0],
                        high95=result["ci"][1],
                        same_correct_saved_pct=result["sameTime"],
                        same_low95=(result["sameCI"] or [None, None])[0],
                        same_high95=(result["sameCI"] or [None, None])[1],
                        tokens_saved_pct=result["tokens"],
                        **{
                            k: result[k]
                            for k in (
                                "lost",
                                "gained",
                                "slower",
                                "faster",
                                "extra",
                                "strict",
                                "accuracy",
                                "speed",
                            )
                        },
                    )
                )
            sample = {
                "arms": arms,
                "n": count_tasks,
                "head": head,
                "comparisons": comparisons,
                "always": always,
                "starts": [r["start"] for r in meta["sessions"]],
                "observations": meta["observations"],
            }
            if screen:
                sample.update(
                    probes=locked["probes_by_method"], screen=meta["screen"], cost=meta["cost"]
                )
                overheads.append(
                    dict(
                        model=name,
                        selected=head,
                        probes_each=64,
                        reference_correct=locked["probes_by_method"]["reference"]["correct"],
                        echo_correct=locked["probes_by_method"]["echo"]["correct"],
                        extra_turns=meta["screen"]["n"],
                        extra_tokens=meta["screen"]["tokens"],
                        extra_seconds=meta["screen"]["seconds"],
                        total_tokens_including_probes=meta["cost"]["tokens"]["including_screen"],
                        total_seconds_including_probes=meta["cost"]["elapsed_seconds"][
                            "including_screen"
                        ],
                        estimate_to_recover_tokens=meta["cost"]["tokens"]["break_even"],
                        estimate_to_recover_time=meta["cost"]["elapsed_seconds"]["break_even"],
                    )
                )
            if old:
                sample["prior"] = old
            if old or screen:
                sample["diagnostics"] = diagnostics(
                    directory, name, arms, fresh if screen else tasks, phase
                )
                breakdown.extend(sample["diagnostics"])
            elif phase == "new":
                sample["clean"] = meta.get("before_restart") or meta.get("after_restart")
            methods[phase] = sample
        if methods:
            output[model] = dict(name=name, sets=methods)
    return output, metrics, pairs, breakdown, overheads


def workflow_results(preview, source, transfer=False):
    """The primary comparison excludes source holds from both model paths."""
    output = {}
    scores = []
    changes = []
    for model, label in MODELS.items():
        study = "transfer" if transfer else "control"
        root = ("transfer-" if transfer else "jobs-") + model
        if preview and not (ROOT / root / "summary.json").exists():
            continue
        meta = read(root + "/summary.json")
        raw = (ROOT / root / "observations.jsonl").read_bytes()
        require(
            meta["sha256"] == hashlib.sha256(raw).hexdigest()
            and meta["observations"] == len(raw.splitlines()) == 3600,
            "different public workflow comparison",
        )
        policy = read(f"plan-{model}.json")["selected"] if transfer else None
        require(
            meta["environment"]["archive"] == source["source"]
            and meta["environment"].get("selected") == policy
            and meta["environment"]["model"] == model
            and meta["all"]["runs"] == source["attempts"] - source["unsupported_attempts"]
            and meta["all"]["pairs"]
            == 2 * source["correct"]
            == 2 * meta["details"]["available"]["lookups"]
            and sum(g["lookups"] for k, g in meta["details"].items() if k != "available") == 600
            and meta["details"]["available"]["arms"]["direct"]["ok"] == meta["all"]["pairs"],
            "invalid public workflow pairs",
        )
        groups = {}
        for kind, sample in meta["details"].items():
            arms = {}
            for arm, r in sample["arms"].items():
                require(
                    r["n"] == 2 * sample["lookups"] == r["ok"] + sum(r["errors"].values()),
                    "inconsistent public score",
                )
                metrics = {
                    k: r[k]
                    for k in (
                        "n",
                        "ok",
                        "turns",
                        "tokens",
                        "prompt_tokens",
                        "completion_tokens",
                        "tool_seconds",
                        "elapsed_seconds",
                        "p50",
                        "p95",
                        "p99",
                    )
                }
                metrics.update(
                    held=r["errors"].get("held", 0),
                    wrong=r["errors"].get("wrong", 0),
                    missed_lookups=len(r["missed_tasks"]),
                )
                arms[arm] = metrics
                scores.append(
                    dict(
                        model=label,
                        study=study,
                        candidate=policy or "pointer",
                        query=kind,
                        method=arm,
                        lookups=sample["lookups"],
                        **metrics,
                        unchecked_wrong=sample["unchecked_literal"].get("wrong", 0)
                        if arm == "literal"
                        else "",
                    )
                )
            groups[kind] = dict(
                arms=arms, lookups=sample["lookups"], unchecked=sample["unchecked_literal"]
            )
        output[model] = dict(
            name=label,
            policy=policy,
            groups=groups,
            paired=meta["all"],
            same=meta["same"],
            speed=meta["speed"],
            accuracy=meta["reliability"],
            strict=meta["strict"]["passed"],
        )
        for scope in ("all", "same"):
            t = meta[scope]
            interval = t["ci"] or [None, None]
            changes.append(
                dict(
                    model=label,
                    study=study,
                    candidate=policy or "pointer",
                    scope=scope,
                    pairs=t["pairs"],
                    runs=t["runs"],
                    time_saved_pct=t["time"],
                    low95=interval[0],
                    high95=interval[1],
                    tokens_saved_pct=t["tokens"],
                    lost=t["lost"],
                    gained=t["gained"],
                    extra=t["extra"],
                    faster=t["faster"],
                    slower=t["slower"],
                )
            )
    return output, scores, changes


def public_jobs():
    """Reconcile both populations, without pooling any pairwise comparisons."""
    sources = {}
    projects = {}
    groups = {}
    tables = []
    runs = set()
    for study, prefix, counts in (
        ("control", "", (971, 551, 49, 0)),
        ("transfer", "transfer-", (638, 525, 35, 40)),
    ):
        info = read(prefix + "actions.json")
        raw = (ROOT / (prefix + "attempts.jsonl")).read_bytes()
        ids = {json.loads(line)["run"] for line in raw.splitlines()}
        require(
            not ids & runs and len(ids) == 60 and hashlib.sha256(raw).hexdigest() == info["source"],
            "different workflow archive",
        )
        runs.update(ids)
        require(not projects.keys() & info["projects"].keys(), "shared project")
        projects.update(info["projects"])
        overall = Counter()
        for k, v in info["groups"].items():
            groups.setdefault(k, Counter()).update(v)
            overall.update(v)
        require(
            overall["attempts"] == 60
            and overall["n"] == 600
            and overall["wrong"] == 0
            and tuple(overall[k] for k in ("observed_jobs", "correct", "ambiguous", "outside"))
            == counts
            and overall["correct"] + overall["ambiguous"] + overall["outside"] == overall["n"]
            and overall["necessary"] == overall["ambiguous"] + overall["outside"]
            and overall["changed"] == 4 * overall["correct"]
            and all(
                overall["blocked_" + k] == overall["correct"]
                for k in ("missing_job", "duplicate_job", "different_attempt", "changed_status")
            )
            and overall["unsupported_held"] == overall["unsupported"] == 360,
            "changed workflow results",
        )
        for k in ("outside", "ambiguous", "wrong"):
            overall.setdefault(k, 0)
        sources[study] = dict(overall, source=info["source"])
        for k, v in {"all": overall, **info["groups"], **info["projects"]}.items():
            tables.append(
                dict(study=study, sample=k, **{"wrong": 0, "ambiguous": 0, "outside": 0, **v})
            )
    combined = Counter()
    for v in groups.values():
        combined.update(v)
    require(len(projects) == 6 and len(runs) == 120, "workflow sample")
    return {"all": combined, **groups, **sources, "projects": projects}, tables


def order_checks(models, workflows, transfer):
    rows = []
    for key, m in models.items():
        for study, info in m["sets"].items():
            directory = (study + "-" if study in ("profile", "echo") else "") + key
            for base, c in info["comparisons"].items():
                rows.extend(
                    timing_split.check(
                        ROOT / directory / "observations.jsonl",
                        m["name"],
                        study,
                        base,
                        info["head"],
                        c["time"],
                        c["lost"],
                        c["gained"],
                        c["extra"],
                        c["faster"],
                        c["slower"],
                    )
                )
    for study, samples in (("control", workflows), ("transfer", transfer)):
        for key, m in samples.items():
            directory = ("jobs-" if study == "control" else "transfer-") + key
            c = m["paired"]
            rows.extend(
                timing_split.check(
                    ROOT / directory / "observations.jsonl",
                    m["name"],
                    study,
                    "literal",
                    "pointer",
                    c["time"],
                    c["lost"],
                    c["gained"],
                    c["extra"],
                    c["faster"],
                    c["slower"],
                )
            )
    return rows


def contributions(workflows, transfer):
    """Explain the complete token change with disjoint kinds of answerable reads."""
    table = []
    for name, group in (("control", workflows), ("transfer", transfer)):
        for model in group.values():
            samples = model["groups"]
            total = samples["available"]["arms"]
            changes = []
            for k in ("id", "positive_count", "zero_count", "missing"):
                x = samples[k]["arms"]["literal"]
                y = samples[k]["arms"]["pointer"]
                changes.append(
                    dict(
                        study=name,
                        model=model["name"],
                        kind=k,
                        pairs=x["n"],
                        literal_ok=x["ok"],
                        candidate_ok=y["ok"],
                        baseline_tokens=x["tokens"],
                        candidate_tokens=y["tokens"],
                        saved_tokens=x["tokens"] - y["tokens"],
                        seconds_saved=round(x["elapsed_seconds"] - y["elapsed_seconds"], 6),
                    )
                )
            for field, arm, metric in (
                ("pairs", "literal", "n"),
                ("baseline_tokens", "literal", "tokens"),
                ("candidate_tokens", "pointer", "tokens"),
                ("literal_ok", "literal", "ok"),
                ("candidate_ok", "pointer", "ok"),
            ):
                require(
                    sum(x[field] for x in changes) == total[arm][metric], "job components disagree"
                )
            table.extend(changes)
    return table


def explicit_lists(jobs):
    """Check each list against the raw attempt and reconcile every filter with single IDs."""
    rows = [r for transfer in (False, True) for r in job_sets.check_sample(transfer)[0]]
    results = {}
    for key, sample in {**jobs["projects"], **jobs}.items():
        if key == "projects":
            continue
        chosen = [r for r in rows if key in ("all", r["sample"], r["study"], r["repo"])]
        sizes = [r["matches"] for r in chosen if r["status"] == "answer"]
        info = {
            "n": len(chosen),
            "correct": len(sizes),
            "multiple": sum(n > 1 for n in sizes),
            "single": sizes.count(1),
            "empty": sizes.count(0),
            "held": len(chosen) - len(sizes),
            "blocked": sum(r["changed_held"] for r in chosen),
        }
        require(
            info["n"] * 2 == sample["n"]
            and info["multiple"] == sample.get("ambiguous", 0)
            and info["single"] == sample.get("id", 0)
            and info["empty"] == sample.get("missing", 0)
            and info["held"] * 2 == sample.get("outside", 0)
            and info["blocked"] == 5 * info["correct"],
            "plural outcome disagrees with the single-ID sample",
        )
        results[key] = info
    return results, rows


def list_holdout():
    """Validate the separate experiment and export comparable columns, including zeros."""
    recorded = read("list-holdout.json")
    require(
        hashlib.sha256((ROOT / "list-attempts.jsonl").read_bytes()).hexdigest()
        == recorded["source"],
        "workflow sample differs from the recorded holdout",
    )
    totals = recorded["all"]
    projects = recorded["projects"]
    require(
        not recorded["passes"]
        and (totals["correct"], totals["held"], totals["wrong"]) == (721, 179, 0)
        and totals["list_correct"] == 260
        and totals["n"] == 900
        and totals["incomplete"] == projects["cli/cli"]["incomplete"] == 8
        and set(totals) == set().union(*projects.values())
        and all(sum(row.get(k, 0) for row in projects.values()) == v for k, v in totals.items()),
        "holdout disagrees with the published findings",
    )
    rows = [
        {"project": label, **{k: stats.get(k, 0) for k in totals}}
        for label, stats in (("all", totals), *projects.items())
    ]
    return recorded, rows


def source_times():
    """Keep checks performed in the application separate from MCP or model timings."""
    trials = (
        ("Mac · first", "source-cost"),
        ("Mac · repeat", "source-repeat"),
        ("Debian · VM", "source-debian"),
    )
    output = []
    tasks = source_cost.requests()
    for label, source in trials:
        records = [json.loads(s) for s in (ROOT / f"{source}.jsonl").read_bytes().splitlines()]
        source_cost.verify(records, tasks)
        for clock, suffix in (("elapsed", ""), ("cpu", "_cpu")):
            for order in ("all", *source_cost.ARMS):
                rows = [r for r in records if order == "all" or r["order"] == order]
                metrics = source_cost.report(rows, suffix)
                timing = dict(trial=label, clock=clock, first=order)
                for arm in source_cost.ARMS:
                    timing.update({f"{arm}_{k}": v for k, v in metrics.pop(arm).items()})
                output.append({**timing, **metrics})
    return output


def collect(preview=False):
    jobs, job_tables = public_jobs()
    lists, list_rows = explicit_lists(jobs)
    holdout, holdout_rows = list_holdout()
    local_times = source_times()
    intents = read("intents.json")
    negatives = intents["negative_suggestions"]
    counts = {k: sum(v[k] for v in negatives.values()) for k in [*intents["scores"], "n"]}
    require(
        intents["n"] == 121 and not intents["seen"] and counts["n"] == 1125, "external denominators"
    )
    language = read("language.json")
    require(language["passes"], "language threshold")
    if preview and "states" not in language:
        language["states"] = {}
        rows = []
    else:
        rows = language_rows(language)
    models, metrics, pairs, breakdown, overheads = model_results(preview)
    workflows, job_scores, job_changes = workflow_results(preview, jobs["control"])
    transfer, other_scores, other_changes = workflow_results(preview, jobs["transfer"], True)
    clients = []
    if (ROOT / "clients.jsonl").exists():
        clients = [json.loads(line) for line in (ROOT / "clients.jsonl").read_text().splitlines()]
        validate(clients, require_all=not preview)
    elif not preview:
        raise ValueError("missing client receipts")
    host_counts = Counter(r["host"] for r in clients)
    client_summary = [
        {
            "name": label,
            "n": host_counts[host],
            "version": next(r["version"] for r in clients if r["host"] == host),
        }
        for host, label in HOST_NAMES.items()
        if host in host_counts
    ]
    order = order_checks(models, workflows, transfer)
    parts = contributions(workflows, transfer)
    data = {
        "version": VERSION,
        "order": order,
        "parts": parts,
        "models": models,
        "sample": demo(),
        "clients": client_summary,
        "workflows": workflows,
        "jobs": jobs,
        "lists": lists,
        "holdout": holdout,
        "sourceTimes": local_times,
        "transfer": transfer,
        "language": rows,
        "oracle": language["oracle"],
        "intents": {
            "n": intents["n"],
            "distinct": intents["unique_normalized"],
            "scores": intents["scores"],
            "negatives": counts,
        },
    }
    tables = {
        "timing-order.csv": order,
        "job-components.csv": parts,
        "model-runs.csv": metrics,
        "job-replies.csv": job_scores + other_scores,
        "job-changes.csv": job_changes + other_changes,
        "reply-errors.csv": breakdown,
        "screening.csv": overheads,
        "paired-changes.csv": pairs,
        "language.csv": rows,
        "jobs.csv": job_tables,
        "job-lists.csv": list_rows,
        "holdout.csv": holdout_rows,
        "source-times.csv": local_times,
        "intents.csv": [
            {"policy": k, **r, "unsupported_suggested": counts[k], "unsupported_n": counts["n"]}
            for k, r in intents["scores"].items()
        ],
        "client-checks.csv": clients,
    }
    return data, tables


def build(preview=False):
    data, tables = collect(preview)
    raw = json.dumps(data, separators=(",", ":"), sort_keys=True, ensure_ascii=False).replace(
        "<", r"\u003c"
    )
    template = (HERE / "index.html").read_text()
    parts = {
        "VERSION": VERSION,
        "LOGO": LOGO,
        "STYLES": (HERE / "style.css").read_text(),
        "DATA": raw,
        "CHARTS": (HERE / "vendor/d3-array.min.js").read_text(),
        "JS": (HERE / "report.js").read_text(),
    }
    for key, t in parts.items():
        tag = "{{" + key + "}}"
        require(tag in template, "missing template part " + key)
        template = template.replace(tag, t)
    files = {"index.html": template, **{name: csv_text(rows) for name, rows in tables.items()}}
    files["third-party.txt"] = (HERE / "vendor/LICENSES.txt").read_text()
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--preview", action="store_true", help="show available results in .local/accuracy/"
    )
    mode.add_argument("--check", action="store_true")
    args = p.parse_args()
    base = Path(".local/accuracy") if args.preview else SITE
    files = build(args.preview)
    if not args.check:
        base.mkdir(parents=True, exist_ok=True)
    for key, data in files.items():
        if args.check:
            require((base / key).read_bytes() == data.encode(), "changed page artifact " + key)
        else:
            (base / key).write_bytes(data.encode())
    print("verified" if args.check else "built", base, len(files), "artifacts")


if __name__ == "__main__":
    main()
