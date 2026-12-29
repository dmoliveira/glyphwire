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
            {
                "attempts": 10020,
                "turns": 11566,
                "input": 4215868,
                "output": 52170,
                "experiments": 29,
            },
        )
        self.assertEqual(sum(r["attempts"] for r in self.runs.values()), 10020)
        self.assertEqual(
            [r["id"] for r in self.runs.values() if r["main"]["verdict"] == "positive"],
            [
                "selection",
                "records",
                "rowgrids",
                "labellogs",
                "logclient",
                "lookclient",
                "workflow",
            ],
        )
        self.assertEqual(
            sum(len(b) for r in self.runs.values() for b in r["summary"].values()), 350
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
        check("transfer", "brief", (188, 180, 192, 40.7, 12.4))
        check("selective", "brief", (284, 284, 288, 25.5, 4.0))
        check("grids", "brief", (96, 50, 96, 57.3, 34.9))
        check("journal", "brief", (94, 86, 96, 62.8, 50.2))
        check("rowgrids", "brief", (96, 96, 96, 61.4, 33.4))
        check("rowlogs", "brief", (88, 88, 96, 75.8, 38.1))
        check("labellogs", "brief", (90, 92, 96, 67.3, 55.2))
        check("host", "brief", (96, 94, 96, 60.7, 42.7))
        check("guarded", "brief", (96, 94, 96, 48.9, 25.4))
        check("logclient", "brief", (96, 96, 96, 67.0, 56.0))
        check("lookclient", "brief", (96, 96, 96, 45.3, 28.8))
        check("symbols", "brief", (92, 92, 96, 31.3, 23.9))
        check("workflow", "tsv", (86, 96, 96, 11.9, 6.1))
        check("workflow", "brief", (96, 96, 96, 23.9, 8.7))
        check("coder-logs", "brief", (58, 58, 96, 66.7, 36.9))
        check("coder-lookup", "brief", (42, 34, 96, 45.0, 27.6))
        check("coder-git", "brief", (46, 48, 96, 31.0, -99.8))
        check("coder-git", "text", (56, 48, 96, -23.7, -17.9))
        check("symbols", "text", (90, 92, 96, -24.1, -0.8))
        self.assertEqual(
            (self.runs["symbols"]["main"]["lost"], self.runs["symbols"]["main"]["gained"]), (4, 4)
        )
        self.assertEqual(len(self.runs["lookclient"]["where"]), 48)
        self.assertEqual(self.runs["lookclient"]["where"]["metrics-03"], {"status_code": 429})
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
        self.assertNotRegex(
            self.html,
            r'(?i)(?:src|<link\b[^>]*rel="stylesheet"[^>]*href)\s*=\s*["\'](?:https?:|//)',
        )
        self.assertIn(
            'property="og:image" content="https://dmoliveira.github.io/glyphwire/assets/social.png"',
            self.html,
        )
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
