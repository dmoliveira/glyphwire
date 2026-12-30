import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from bench.binding_delivery import LIST_CASES, BindingCheck, validate
from glyphwire.read_server import bind_files


class ListDelivery(unittest.TestCase):
    def test_supplied_data_and_producer(self):
        with TemporaryDirectory() as folder:
            for mode, (question, expected) in LIST_CASES.items():
                item = BindingCheck("codex", mode)
                target = item.files(Path(folder))
                self.assertEqual(target[::2], ["--reads", "--bind"])
                page = json.loads(Path(target[1]).read_bytes())
                self.assertEqual(len(page["jobs"]), item.rows)
                self.assertEqual(len(page["jobs"]), page["total_count"])
                self.assertEqual(item.question, question)
                self.assertEqual(bind_files(target[1], target[3])[-1], expected)
                self.assertEqual(json.loads(item.expected), expected)

    def test_receipts_are_separate(self):
        prior = json.loads(Path("results/accuracy/clients.jsonl").read_text().splitlines()[0])
        validate([prior], False)
        with self.assertRaises(ValueError):
            validate([prior], False, cases=LIST_CASES)
        example = prior | {"mode": "many_ids", "status": "answer", "rows": 2}
        validate([example], False, cases=LIST_CASES)
        with self.assertRaises(ValueError):
            validate([example], False)
        with self.assertRaises(ValueError):
            validate([example], True, cases=LIST_CASES)
