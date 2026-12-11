import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app/services/python"))
from forecast import summarize


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.as_of = date(2026, 12, 10)

    def series(self, pairs):
        return {self.as_of - timedelta(days=offset): units for offset, units in pairs}

    def test_requires_observation_window(self):
        result = summarize(self.series([(31, 7), (20, 2), (13, 3), (0, 4)]), self.as_of, 5, 1)
        self.assertEqual(result["observed_days"], 32)
        self.assertIsNone(result["suggested_units"])

    def test_requires_four_selling_days_and_handles_empty_history(self):
        result = summarize(self.series([(83, 1), (35, 2), (7, 3), (0, 4)]), self.as_of, 5, 1)
        self.assertEqual(result["observed_days"], 84)
        self.assertIsNone(result["predicted_28d"])
        self.assertEqual(summarize({}, self.as_of, 5, 0)["observed_days"], 0)

    def test_estimates_trend_demand_anomaly_and_replenishment(self):
        result = summarize(self.series([(60, 2), (54, 2), (44, 2), (26, 2), (11, 12), (1, 2)]), self.as_of, 5, 3)
        self.assertEqual(result, {
            "predicted_28d": 13, "suggested_units": 15, "trend_pct": 300.0,
            "anomaly_days": 1, "observed_days": 61,
        })

    def test_zero_previous_window_and_no_replenishment(self):
        result = summarize(self.series([(80, 2), (24, 1), (18, 1), (6, 1), (2, 1)]), self.as_of, 3, 10)
        self.assertIsNone(result["trend_pct"])
        self.assertEqual(result["predicted_28d"], 3)
        self.assertEqual(result["suggested_units"], 0)
