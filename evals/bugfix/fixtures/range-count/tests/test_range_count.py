import unittest

from range_count import count_inclusive


class RangeCountTests(unittest.TestCase):
    def test_both_endpoints_count(self):
        self.assertEqual(count_inclusive(-1, 1), 3)

    def test_single_value(self):
        self.assertEqual(count_inclusive(4, 4), 1)

    def test_reversed_interval_is_empty(self):
        self.assertEqual(count_inclusive(5, 4), 0)
