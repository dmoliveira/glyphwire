"""Independent invariants for the cross-study CSV and the delivery disclosures."""

import csv
import json
import re
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from bench import delivery_report, summary

ROOT = Path(__file__).resolve().parents[1]


class SummaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "docs/summary/benchmarks.csv").open(encoding="utf-8", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.receipts = json.loads(delivery_report.ARCHIVE.read_text())

    def test_inventory(self):
        self.assertEqual(len(self.rows), 760)
        self.assertEqual(len({r["study"] for r in self.rows}), 32)
        grouped = defaultdict(dict)
        for r in self.rows:
            identity = (r["study"], r["group"], r["base"], r["candidate"])
            self.assertNotIn(r["scope"], grouped[identity])
            grouped[identity][r["scope"]] = r
            for name in identity:
                self.assertRegex(name, r"^[A-Za-z0-9][A-Za-z0-9_ .-]*$")
        self.assertEqual(len(grouped), 380)
        self.assertEqual(sum(r["primary"] == "1" and r["scope"] == "all" for r in self.rows), 32)
        self.assertEqual(sum(r["primary"] == "1" and r["scope"] == "same" for r in self.rows), 32)
        root = ROOT / "docs/summary"
        links = re.findall(r"\]\((?!https?://)([^)]+)\)", (root / "README.md").read_text())
        self.assertGreaterEqual(len(links), 32)
        for link in links:
            self.assertTrue((root / link.split("#")[0]).is_file(), link)
        for scopes in grouped.values():
            self.assertEqual(set(scopes), {"all", "same"})
            a, b = scopes["all"], scopes["same"]
            both = int(b["base_n"])
            self.assertEqual(int(a["base_ok"]) - int(a["lost"]), both)
            self.assertEqual(int(a["candidate_ok"]) - int(a["gained"]), both)
            self.assertEqual(int(b["base_ok"]), both)
            self.assertEqual(int(b["candidate_ok"]), both)
            self.assertTrue(all(not b[k] for k in summary.FLAGS))
            self.assertEqual(b["comparison_verdict"], a["comparison_verdict"])

    def test_calculations(self):
        for r in self.rows:
            self.assertEqual(r["base_n"], r["candidate_n"])
            self.assertLessEqual(int(r["faster_pairs"]), int(r["base_n"]))
            for side in ["base_", "candidate_"]:
                self.assertEqual(
                    int(r[side + "tokens"]),
                    int(r[side + "prompt_tokens"]) + int(r[side + "completion_tokens"]),
                )
                times = [r[side + key] for key in ("p50", "p95", "p99")]
                if int(r["base_n"]):
                    self.assertEqual(list(map(float, times)), sorted(map(float, times)))
                else:
                    self.assertEqual(times, ["", "", ""])
            for metric, key in [
                ("tokens", "tokens_saved_pct"),
                ("elapsed_seconds", "time_saved_pct"),
            ]:
                before = float(r["base_" + metric])
                after = float(r["candidate_" + metric])
                if not before:
                    self.assertEqual(r[key], "")
                else:
                    self.assertAlmostEqual(float(r[key]), 100 * (1 - after / before), delta=0.00051)
            if r["scope"] == "all":
                self.assertAlmostEqual(
                    float(r["baseline_first_seconds_saved"])
                    + float(r["candidate_first_seconds_saved"]),
                    float(r["base_elapsed_seconds"]) - float(r["candidate_elapsed_seconds"]),
                    delta=0.00001,
                )
            else:
                self.assertFalse(
                    r["baseline_first_seconds_saved"] or r["candidate_first_seconds_saved"]
                )
            if r["comparison_verdict"] == "positive":
                self.assertGreater(float(r["time_low_pct"]), 0)
                self.assertGreater(float(r["time_saved_pct"]), 0)
                self.assertGreater(float(r["tokens_saved_pct"]), 0)
                if r["scope"] == "all":
                    for flag in ("lost", "new_unsafe", "extra_turns"):
                        self.assertEqual(int(r[flag]), 0)

    def test_screening_counts(self):
        primary = [r for r in self.rows if r["scope"] == "all" and r["primary"] == "1"]
        both = [
            r
            for r in primary
            if int(r["base_tokens"]) > int(r["candidate_tokens"])
            and float(r["base_elapsed_seconds"]) > float(r["candidate_elapsed_seconds"])
        ]
        failed = [r for r in both if any(int(r[k]) for k in ("lost", "new_unsafe", "extra_turns"))]
        hidden = [
            r for r in primary if int(r["lost"]) and int(r["candidate_ok"]) >= int(r["base_ok"])
        ]
        self.assertEqual((len(both), len(failed), len(hidden)), (28, 18, 8))
        html = (ROOT / "docs/summary/index.html").read_text()
        self.assertIn(f"Both totals fell in {len(both)}. Of those, {len(failed)}", html)

    def test_totals_count_observations_once(self):
        attempts = 10020
        turns = 11566
        tokens = 4268038
        for study in ("native-cli", "native-navigation", "native-diagnostics"):
            for s in summary.read(study)["summary"].values():
                attempts += s["n"]
                turns += s["turns"]
                tokens += s["tokens"]
        self.assertEqual(attempts, 10876)
        html = (ROOT / "docs/summary/index.html").read_text()
        self.assertIn(
            f"{attempts:,} scored attempts · {turns:,} turns · {tokens:,} total tokens", html
        )
        outcomes = Counter(
            r["comparison_verdict"]
            for r in self.rows
            if r["primary"] == "1" and r["scope"] == "all"
        )
        self.assertEqual(sum(outcomes.values()), 32)
        for key, text in (
            ("positive", "passed"),
            ("inconclusive", "had uncertain timing"),
            ("failed", "failed"),
        ):
            self.assertIn(f"<span>{outcomes[key]} {text}</span>", html)
        self.assertNotIn("<script", html.lower())
        self.assertFalse(re.search(r"__[A-Z_]+__", html))

    def test_separate_default_wait_pilot(self):
        run = json.loads((ROOT / "results/client-pilot.json").read_text())
        self.assertEqual(run["tokenizer_wait_seconds"], 5)
        self.assertEqual(len(run["completed"]), 14)
        for r in run["completed"]:
            delivery_report.check_keys(r)
            self.assertEqual(r["rows"], 12)
            self.assertEqual(r["model_calls"], 0)
        self.assertEqual(run["failed"]["host"], "copilot-only")
        self.assertEqual(run["failed"]["mode"], "filtered")
        self.assertEqual(run["failed"]["error"], "expected exact tool result once")
        with self.assertRaises(ValueError):
            delivery_report.check_keys(dict(run["completed"][0], version="opencode v2.6.7"))

    def test_delivery_archive(self):
        counts = Counter()
        for capture in self.receipts:
            for r in capture["observations"]:
                delivery_report.check_keys(r)
                counts[capture["release"], r["mode"] == "denied"] += 1
                self.assertEqual(r["model_calls"], 0)
                if r["mode"] != "denied":
                    a, b = delivery_report.projected(r)
                    self.assertGreater(a, b)
                    self.assertTrue(r["restored"])
                else:
                    self.assertTrue(r["denied"])
        self.assertEqual(
            counts,
            {
                ("0.2.0", False): 28,
                ("0.2.0", True): 6,
                ("0.2.1", False): 16,
                ("0.2.1", True): 4,
                ("0.3.0", False): 32,
                ("0.3.0", True): 4,
            },
        )
        self.assertIn(delivery_report.markdown(self.receipts), delivery_report.REPORT.read_text())

    def test_unexpected_fields(self):
        row = self.receipts[0]["observations"][0]
        for bad in [dict(row, prompts=[]), dict(row, version="/tmp/not-a-version")]:
            with self.assertRaises(ValueError):
                delivery_report.check_keys(bad)
