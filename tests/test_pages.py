"""Keep the offline report, executive claims and static bundle tied to the archive."""

import json
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from bench import pages

ROOT = Path(__file__).resolve().parents[1]


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "docs/index.html").read_text()
        cls.data = json.loads(
            cls.html.split('<script type="application/json" id="archive">', 1)[1].split(
                "</script>", 1
            )[0]
        )
        cls.runs = {item["id"]: item for item in cls.data["runs"]}

    def test_inventory(self):
        self.assertEqual(
            self.data["totals"],
            {"attempts": 3684, "turns": 4942, "input": 963044, "output": 32730, "experiments": 13},
        )
        self.assertEqual(sum(r["attempts"] for r in self.runs.values()), 3684)
        self.assertEqual(
            [r["id"] for r in self.runs.values() if r["main"]["verdict"] == "positive"],
            ["selection", "records"],
        )
        self.assertEqual(
            sum(len(b) for r in self.runs.values() for b in r["summary"].values()), 138
        )
        for r in self.runs.values():
            self.assertEqual(r["main"], r["summary"][r["group"]]["brief"])
            self.assertEqual(sum(len(rec["runs"]) for rec in r["records"]), r["attempts"])
            for rec in r["records"]:
                for k, v in rec["runs"].items():
                    for key in (r["id"], rec["family"], rec["task"], k, v["outcome"]):
                        self.assertRegex(key, r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
                    self.assertEqual(v["input"] + v["output"], v["tokens"])
                    self.assertEqual(v["turns"], len(v["responses"]))

    def test_highlights(self):
        def check(name, baseline, expected):
            run = self.runs[name]
            s = run["summary"][run["group"]][baseline]["all"]
            self.assertEqual(
                (
                    s["base"]["ok"],
                    s["candidate"]["ok"],
                    s["base"]["n"],
                    round(s["token_saving"], 1),
                    round(s["time_saving"], 1),
                ),
                expected,
            )

        check("selection", "brief", (92, 96, 96, 6.9, 17.5))
        check("selection", "english", (96, 96, 96, 19.1, 48.4))
        check("records", "brief", (48, 48, 48, 38.2, 23.4))
        for name, values in {
            "confirmation": (58, 40, 72),
            "instructions": (42, 52, 96),
            "guided": (66, 62, 96),
            "holdout": (56, 56, 80),
        }.items():
            s = self.runs[name]["main"]["all"]
            self.assertEqual((s["base"]["ok"], s["candidate"]["ok"], s["base"]["n"]), values)
        hold = self.runs["holdout"]["main"]
        self.assertEqual((hold["lost"], hold["gained"], hold["extra"]), (8, 8, 6))
        self.assertEqual(hold["all"]["candidate"]["turns"] - hold["all"]["base"]["turns"], 10)
        self.assertEqual(self.runs["instructions"]["echo"]["wire"]["projected_correct"], 94)
        self.assertEqual(self.runs["guided"]["echo"]["plain"]["projected_correct"], 96)

    def test_self_contained_and_escaped(self):
        self.assertNotRegex(self.html, r'(?i)(?:src|href)\s*=\s*["\'](?:https?:|//)')
        self.assertIn("default-src 'none'", self.html)
        self.assertEqual(self.html.count("</script>"), 2)
        self.assertIsNone(re.search(r"__(?:BRIEF|EVIDENCE|CSS|JS|PRINT)__", self.html))
        data = {"untrusted": "</script><script>throw 'injected'</script>"}
        with patch.object(pages, "collect", return_value=data):
            html = pages.build()
        self.assertEqual(html.count("</script>"), 2)
        self.assertNotIn(data["untrusted"], html)
        encoded = html.split('id="archive">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(encoded), data)

    def test_reproducible_minimal_bundle(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "deep" / "site.zip"
            pages.bundle(dest, self.html)
            first = dest.read_bytes()
            pages.bundle(dest, self.html)
            self.assertEqual(first, dest.read_bytes())
            with ZipFile(dest) as z:
                self.assertEqual(z.namelist(), ["index.html", ".nojekyll"])
                self.assertEqual(z.read("index.html"), self.html.encode())
                self.assertEqual(z.read(".nojekyll"), b"")
