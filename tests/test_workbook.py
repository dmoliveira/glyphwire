"""Check the distributed workbook against the experiment and client archives offline."""

import csv
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "docs/summary"
NAMES = ["Studies", "Vocabulary", "Clients", "Detail", "Log tools"]
VERDICT = {"positive": "Passed", "failed": "Failed", "inconclusive": "Unclear"}


def read(sheet):
    """The workbook stores text directly and caches all formulas."""
    values, formulas = {}, {}
    for c in sheet.findall(".//{*}c"):
        address = c.get("r")
        if c.get("t") == "e":
            raise ValueError(f"Excel error in {address}")
        value = c.findtext("{*}v")
        if value not in (None, ""):
            values[address] = float(value) if c.get("t", "n") == "n" else value
        f = c.findtext("{*}f")
        if f:
            formulas[address] = f
    return values, formulas


def scalar(value):
    return float(value) if value != "" else None


class WorkbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(SNAPSHOT / "glyphwire-results.xlsx") as book:
            cls.manifest = ET.fromstring(book.read("xl/workbook.xml"))
            cls.tabs = {}
            for i, name in enumerate(NAMES, 1):
                sheet = ET.fromstring(book.read(f"xl/worksheets/sheet{i}.xml"))
                table = ET.fromstring(book.read(f"xl/tables/table{i}.xml"))
                cls.tabs[name] = (*read(sheet), sheet, table)
        with (SNAPSHOT / "benchmarks.csv").open(encoding="utf-8", newline="") as stream:
            cls.rows = list(csv.DictReader(stream))

    def test_tabs_filters_and_sources(self):
        names = [x.get("name") for x in self.manifest.findall(".//{*}sheet")]
        self.assertEqual(names, NAMES)
        for name, address, corner in (
            ("Studies", "B11:AB43", "C12"),
            ("Vocabulary", "B7:K16", None),
            ("Clients", "B7:J21", "C8"),
            ("Detail", "B8:Y736", "C9"),
            ("Log tools", "B7:M13", None),
        ):
            values, formulas, sheet, table = self.tabs[name]
            self.assertEqual(values["B3"], name)
            self.assertEqual(table.get("ref"), address)
            self.assertEqual(table.find("{*}autoFilter").get("ref"), address)
            self.assertEqual(
                [p.get("topLeftCell") for p in sheet.findall(".//{*}pane")],
                [corner] if corner else [],
            )
            links = [v for v in formulas.values() if v.startswith("HYPERLINK(")]
            self.assertGreaterEqual(len(links), 2)
            for link in links:
                self.assertRegex(
                    link,
                    r'^HYPERLINK\("https://github.com/dmoliveira/glyphwire/(blob|tree)/v0\.3\.0/',
                )
                path = link.split('"')[1].split("/v0.3.0/")[1].split("#")[0]
                self.assertTrue((ROOT / path).exists(), path)

    def test_inventories_and_comparisons(self):
        studies, formulas, *_ = self.tabs["Studies"]
        self.assertEqual(
            [studies[x + "8"] for x in "BCDEFGH"], [32, 7, 3, 22, 10876, 13288, 5628657]
        )
        self.assertEqual([studies[x + "52"] for x in "BCDEFGH"], [32, 30, 30, 28, 18, 3, 7])
        self.assertTrue(all(f"{c}8" in formulas for c in "BCDEFGH"))
        expected = {
            (r["study"], r["group"], r["base"], r["candidate"], r["scope"]): r for r in self.rows
        }
        for name, start, count, labels, metrics in (
            ("Studies", 12, 32, ("V", "W", "X", "Y"), "DEFGHIJKLMNOPQRSTU"),
            ("Detail", 9, 728, ("B", "C", "D", "E"), "HIJKLMNOPQRSTUVWXY"),
        ):
            values, formulas, *_ = self.tabs[name]
            for i in range(start, start + count):
                scope = "same" if name == "Detail" and values[f"F{i}"] == "Both correct" else "all"
                key = tuple(values[f"{col}{i}"] for col in labels) + (scope,)
                r = expected.pop(key)
                self.assertEqual(name == "Studies", r["primary"] == "1" and scope == "all")
                verdict = "C" if name == "Studies" else "G"
                self.assertEqual(values[f"{verdict}{i}"], VERDICT[r["comparison_verdict"]])
                for col, field in zip(
                    metrics,
                    (
                        "base_n",
                        "base_ok",
                        "candidate_ok",
                        "tokens_saved_pct",
                        "time_saved_pct",
                        "time_high_pct",
                        "time_low_pct",
                        "lost",
                        "gained",
                        "extra_turns",
                        "new_unsafe",
                        "base_tokens",
                        "candidate_tokens",
                        "base_elapsed_seconds",
                        "candidate_elapsed_seconds",
                        "base_turns",
                        "candidate_turns",
                        "faster_pairs",
                    ),
                    strict=True,
                ):
                    cell = f"{col}{i}"
                    actual, target = values.get(cell), scalar(r[field])
                    if field.endswith("_saved_pct"):
                        self.assertIn(cell, formulas)
                    if field.endswith("_pct") and target is not None:
                        # The workbook reports signed changes, the CSV reports savings.
                        self.assertAlmostEqual(actual, -target / 100, delta=0.0000051, msg=cell)
                    elif target is None and field.endswith("_saved_pct"):
                        self.assertEqual(actual, "n.a.")
                    else:
                        self.assertEqual(actual, target, cell)
        self.assertFalse(expected)

    def test_log_components(self):
        values, *_ = self.tabs["Log tools"]
        data = json.loads((ROOT / "results/labellogs/summary.json").read_text())["All tasks"]
        for i, arm in enumerate(["brief", "engine", "trim", "rtk", "lines", "wire"], 8):
            s = data["summary"][arm]
            self.assertAlmostEqual(values[f"E{i}"], s["ok"] / s["n"])
            for col, key in zip(
                "CDFGHIJK",
                ["n", "ok", "turns", "tokens", "elapsed_seconds", "p50", "p95", "p99"],
                strict=True,
            ):
                self.assertEqual(values[f"{col}{i}"], s[key])
            for column, key in (("L", "lost"), ("M", "gained")):
                expected = len(data["comparisons"][arm][key]) if arm != "wire" else None
                self.assertEqual(values.get(f"{column}{i}"), expected)

    def test_clients_and_vocabulary(self):
        clients, _, *_ = self.tabs["Clients"]
        runs = json.loads((ROOT / "results/client-delivery.json").read_text())
        mac = next(r for r in runs if r["platform"] == "macOS arm64" and r["release"] == "0.3.0")
        cases = {(r["host"], r["rows"]): r for r in mac["observations"] if r["mode"] == "filtered"}
        hosts = ("codex", "claude", "dsh", "gemini", "opencode", "copilot", "copilot-only")
        for i in range(8, 22):
            record = cases.pop((hosts[(i - 8) // 2], clients[f"C{i}"]))
            shared = record["first_request_probe"] + record.get("auxiliary_probe", 0)
            before = shared + record["raw_followup_probe"]
            after = shared + record["compact_followup_probe"]
            self.assertEqual(clients[f"D{i}"], record["requests"])
            self.assertEqual((clients[f"E{i}"], clients[f"F{i}"]), (before, after))
            self.assertAlmostEqual(clients[f"G{i}"], after / before - 1)
            self.assertEqual(clients[f"I{i}"], record["content_probe"])
            self.assertAlmostEqual(clients[f"J{i}"], record["content_probe"] / clients[f"H{i}"] - 1)
        self.assertFalse(cases)
        vocab, _, *_ = self.tabs["Vocabulary"]
        for study, start, arms in [
            ("selection", 8, ["english", "json", "brief", "bare", "wire"]),
            ("instructions", 13, ["brief", "bare", "wire", "skill"]),
        ]:
            data = json.loads((ROOT / f"results/{study}/summary.json").read_text())
            for i, arm in enumerate(arms, start):
                r = data["All tasks"]["summary"][arm]
                self.assertAlmostEqual(vocab[f"F{i}"], r["ok"] / r["n"])
                keys = ["n", "ok", "invalid", "turns", "tokens", "elapsed_seconds", "p95"]
                self.assertEqual([vocab[f"{k}{i}"] for k in "DEGHIJK"], [r[k] for k in keys])
