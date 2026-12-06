import unittest

from labels import normalize_label


class LabelTests(unittest.TestCase):
    def test_trims_surrounding_whitespace(self):
        self.assertEqual(normalize_label("  build report\t"), "build report")
