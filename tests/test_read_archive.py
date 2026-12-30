"""Keep release numbers tied to the records and the frozen repository experiment."""

import csv
import hashlib
import json
import struct
import unittest
from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path

from bench import read_external as external
from bench import read_page as report

# The archived commands must install the version that produced these observations.
ARCHIVE_VERSION = "0.4.0"


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.downloads = []
        self.targets = []
        self.ids = set()
        self.external = []

    def handle_starttag(self, tag, attrs):
        kv = dict(attrs)
        if "id" in kv:
            if kv["id"] in self.ids:
                raise ValueError("duplicate DOM id")
            self.ids.add(kv["id"])
        if tag in ("script", "iframe", "img") and "src" in kv:
            self.external.append(kv["src"])
        if tag == "a":
            if kv["href"].startswith("#"):
                self.targets.append(kv["href"][1:])
            if "download" in kv:
                self.downloads.append(kv["href"])


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.tables = report.payload()

    def test_report_files_and_targets(self):
        html = (report.SITE / "index.html").read_text()
        parser = Markup()
        parser.feed(html)
        parser.close()
        self.assertTrue(set(parser.targets) <= parser.ids)
        self.assertFalse(parser.external)
        self.assertEqual(len(parser.downloads), len(set(parser.downloads)))
        self.assertEqual(
            set(parser.downloads),
            set(self.tables)
            | {"linkedin.txt", "glyphwire-reads.pdf", "glyphwire-reads-linkedin.pdf"},
        )
        for file in parser.downloads:
            target = report.SITE / file
            self.assertTrue(target.is_file() and not target.is_symlink())
            if file.endswith(".pdf"):
                b = target.read_bytes()
                self.assertTrue(b.startswith(b"%PDF") and b.rstrip().endswith(b"%%EOF"))
        png = (report.SITE / "cover.png").read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", png[16:24]), (1200, 630))
        self.assertIn(
            f"/v{ARCHIVE_VERSION}/glyphwire-{ARCHIVE_VERSION}-py3-none-any.whl glyphwire read --demo",
            html,
        )
        raw = html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[
            0
        ]
        self.assertEqual(json.loads(raw), json.loads(json.dumps(self.data)))

    def test_csv_roundtrip(self):
        counts = {
            "read-results.csv": 84,
            "read-speed.csv": 16,
            "read-integrity.csv": 68,
            "read-git.csv": 12,
            "read-projects.csv": 6,
            "read-direct.csv": 4,
        }
        self.assertEqual(set(counts), set(self.tables))
        for name, text in self.tables.items():
            self.assertEqual((report.SITE / name).read_bytes(), text.encode())
            records = list(csv.DictReader(text.splitlines()))
            self.assertEqual(len(records), counts[name])
            for r in records:
                self.assertNotIn(None, r)
                self.assertFalse(any(v.startswith(("=", "@", "+")) for v in r.values()))

    def test_model_failures_are_visible(self):
        for model, correct, wrong, stress in [("smol", 246, 0, 17), ("coder", 357, 5, 25)]:
            data = self.data["models"][model]
            self.assertEqual(data["primary"]["route"]["correct"], correct)
            self.assertEqual(data["primary"]["route"]["wrong"], wrong)
            self.assertFalse(data["primary"]["route"]["target_met"])
            self.assertEqual(data["challenge"]["route"]["wrong"], stress)
        r = self.data["paired"]["fresh"]["first"]
        self.assertEqual(
            [
                r[k]["correct"]
                for k in ("original", "verified", "agreement", "local_lookup", "local_verified")
            ],
            [180, 399, 399, 400, 400],
        )
        self.assertEqual((r["agreement"]["wrong"], r["agreement"]["deferred"]), (0, 1))
        self.assertEqual(self.data["copied"], {"id": "fresh-144", "model": "STOP", "source": "N"})
        all_rows = [
            r for r in self.data["timing"] if r["study"] == "mcp-fresh" and r["scope"] == "all"
        ]
        self.assertEqual(len(all_rows), 1)
        a = all_rows[0]
        self.assertEqual(
            (a["verdict"], a["lost_all"], a["gained_all"], a["extra_turns_all"]),
            ("failed", 2, 440, 0),
        )
        self.assertEqual((a["before_tokens"], a["after_tokens"]), (609238, 106400))
        self.assertLess(self.data["paired"]["fresh"]["direct"]["time_ci"][0], 0)
        self.assertGreater(self.data["paired"]["fresh"]["direct"]["time_ci"][1], 0)

    def test_source_and_phrase_limits(self):
        self.assertEqual(self.data["receipts"]["outside"]["pinned"]["wrong_value"], 2400)
        self.assertEqual(self.data["vocabulary"]["challenge"]["book"]["correct"], 0)
        self.assertEqual(self.data["new_phrase"]["answerable"], 547)
        self.assertEqual(self.data["worlds"], 493934)
        self.assertEqual(len(self.data["clients"]), 21)
        for bound in self.data["bounds"].values():
            self.assertTrue(bound["passed"])
            self.assertLessEqual(bound["risk_upper_pct"], 0.25)
            self.assertGreaterEqual(bound["useful_lower_pct"], 75)


class OtherRepositories(unittest.TestCase):
    def test_external_metadata(self):
        observed = json.loads(external.OUT.read_bytes())
        external.validate(observed)
        for file, digest in external.PINS.items():
            self.assertEqual(hashlib.sha256(Path(file).read_bytes()).hexdigest(), digest)
        expected = [(269, 161, 214), (431, 154, 246), (369, 149, 326)]
        for p, (changes, hits, plain) in zip(observed["projects"].values(), expected, strict=True):
            self.assertEqual(p["entries"], changes)
            self.assertEqual(p["literal"]["score"]["correct"], plain)
            self.assertFalse(p["literal"]["score"]["passed"])
            self.assertEqual(p["indexed"]["faults"], {"accepted": 0, "rejected": 400})
            s = p["indexed"]["score"]
            self.assertEqual(
                (s["nonempty"], s["correct"], s["wrong"], s["necessary"], s["avoidable"]),
                (hits, 398, 0, 2, 0),
            )
            self.assertTrue(s["passed"])
        bad = deepcopy(observed)
        bad["projects"]["psf/requests"]["indexed"]["methods"]["paths"]["positive"] -= 1
        self.assertRaises(ValueError, external.validate, bad)
        bad = deepcopy(observed)
        del bad["projects"]["pallets/flask"]
        self.assertRaises(ValueError, external.validate, bad)

    def test_oracle_does_not_reward_unsupported_types(self):
        blob = (b"100644", b"blob", b"a")
        executable = (b"100755", b"blob", b"b")
        link = (b"120000", b"blob", b"c")
        a = {b"tests/a.py": blob}
        b = {b"tests/a.py": executable}
        self.assertEqual(
            external.oracle(a, b),
            {"paths": 1, "added_py": 0, "tests": [b"tests/a.py"], "changed_py": [b"tests/a.py"]},
        )
        self.assertIsNone(external.oracle(a, {b"tests/a.py": link})["changed_py"])
        self.assertEqual(external.oracle(a, a)["paths"], 0)
        self.assertEqual(external.grade(None, {"status": "defer"}), "needed")
        self.assertEqual(external.grade([], {"status": "defer"}), "missed")
        self.assertEqual(external.grade([], {"status": "answer", "value": []}), "empty")
        self.assertEqual(external.grade(0, {"status": "answer", "value": False}), "wrong")
        self.assertEqual(external.grade([b"a"], {"status": "answer", "value": ["a"]}), "positive")
