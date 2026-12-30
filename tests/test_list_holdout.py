import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from bench.list_holdout import NEGATIVES, main, score
from glyphwire.read_examples import examples


class HoldoutTests(unittest.TestCase):
    def setUp(self):
        self.row = {"repo": "fixture", "run": 63, "attempt": 2, "response": examples()["jobs"]}

    def sample(self):
        result, decisions = score(self.row, None, None, set())
        self.assertEqual(len(decisions), 15)
        self.assertEqual(len(NEGATIVES), 10)
        return result

    def test_three_questions(self):
        data = self.sample()
        self.assertEqual((data["correct"], data["held"], data["wrong"]), (15, 0, 0))
        self.assertEqual((data["verified"], data["blocked"], data["declined"]), (15, 75, 10))
        self.assertEqual((data["list_empty"], data["list_single"], data["one_missing"]), (3, 2, 3))
        self.row["response"]["jobs"][0]["conclusion"] = "failure"
        data = self.sample()
        self.assertEqual((data["correct"], data["held"], data["wrong"]), (14, 1, 0))
        self.assertEqual((data["one_ambiguous"], data["list_multiple"]), (1, 1))
        self.assertEqual((data["verified"], data["blocked"], data["declined"]), (14, 70, 10))

    def test_incomplete(self):
        self.row["response"]["total_count"] = 3
        data = self.sample()
        self.assertEqual((data["correct"], data["held"], data["unexpected_binding"]), (0, 15, 0))
        self.assertEqual(data["list_unavailable"], 5)

    def test_reject_wrong_type(self):
        with patch("bench.list_holdout.answer", return_value={"status": "answer", "value": False}):
            data = self.sample()
        self.assertEqual((data["wrong"], data["declined"]), (15, 0))

    def test_exact_replay_preserves_missed_target(self):
        original = {"passes": False, "all": {"wrong": 0}, "selection": {}}
        with TemporaryDirectory() as folder:
            archive = Path(folder) / "holdout.json"
            archive.write_text(json.dumps(original, sort_keys=True, indent=2) + "\n")
            with (
                patch("bench.list_holdout.evaluate", return_value=original),
                patch("bench.list_holdout.RAW", archive),
                patch("bench.list_holdout.REPORT", archive),
                redirect_stdout(io.StringIO()) as output,
            ):
                with patch("sys.argv", ["holdout"]), self.assertRaisesRegex(SystemExit, "missed"):
                    main()
                with patch("sys.argv", ["holdout", "--replay"]):
                    main()
                    self.assertIn("exact replay of a missed target", output.getvalue())
                    archive.write_text(archive.read_text().replace("false", "0"))
                    with self.assertRaisesRegex(ValueError, "holdout changed"):
                        main()
