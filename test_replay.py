import unittest
from decimal import Decimal

from replay import replay


class ReplayTest(unittest.TestCase):
    def test_next_close_and_both_fees(self):
        result = replay([100, 110, 105, 102])
        self.assertEqual(result["fills"], [
            (2, "BUY", 105, Decimal("0.105")),
            (3, "SELL", 102, Decimal("0.102")),
        ])
        self.assertEqual(result["cash"], Decimal("996.793"))
        self.assertEqual(result["units"], 0)

    def test_future_prices_cannot_rewrite_prior_fills(self):
        prefix = [100, 110, 105]
        self.assertEqual(replay(prefix)["fills"], replay(prefix + [999])["fills"][:1])

    def test_open_position_marked_to_market(self):
        result = replay([1, 2, 3, 4], fee_bps=0)
        self.assertEqual(result["equity"], 1001)
        self.assertEqual(len(result["fills"]), 1)

    def test_no_borrowing_or_shorting(self):
        self.assertFalse(replay([1, 2, 3], starting_cash=3)["fills"])
        self.assertFalse(replay([3, 2, 1])["fills"])

    def test_invalid_prices(self):
        for series in ([], [0], [-1], ["NaN"], ["Infinity"]):
            with self.subTest(series=series), self.assertRaises(ValueError):
                replay(series)
