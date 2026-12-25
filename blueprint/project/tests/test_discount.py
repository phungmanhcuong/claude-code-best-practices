import unittest
from decimal import Decimal

from shop.discount import percent_off


class PercentOff(unittest.TestCase):
    def test_half_a_cent_rounds_up(self):
        self.assertEqual(percent_off(Decimal("0.25"), 10), Decimal("0.03"))

    def test_the_limits_are_allowed(self):
        self.assertEqual(percent_off(Decimal("9.99"), 0), Decimal("0.00"))
        self.assertEqual(percent_off(Decimal("9.99"), 100), Decimal("9.99"))

    def test_outside_the_limits_is_refused(self):
        for percent in (-1, 101):
            with self.subTest(percent=percent), self.assertRaisesRegex(ValueError, "0 to 100"):
                percent_off(Decimal("1.00"), percent)
