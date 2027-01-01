"""Regression cases exposed by the Study 18 single-operator sweep."""

import unittest

from glyphwire import ReadReply
from glyphwire.fields import _parts


class OperatorRegressions(unittest.TestCase):
    def test_each_path_component_is_checked(self):
        self.assertEqual(_parts("job.status"), ["job", "status"])
        for path in ("job.0", "!bad.status", "job..name", "job.ok.!bad"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                _parts(path)

    def test_internal_duplicate_before_a_larger_id(self):
        for values in ([1, 1, 2], ["A", "A", "B"], [0, 1, 1, 2]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                ReadReply({"status": "answer", "value": values})
        valid = {"status": "answer", "value": [1, 2]}
        self.assertEqual(ReadReply(valid).finish("A"), valid)
