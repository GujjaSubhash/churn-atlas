"""Small regression tests for data integrity and decision-policy boundaries."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_prep import CSV_PATH, load_customers, read_customers
from src.evaluate import threshold_costs
from src.features import engineer_customer
from src.train import load_modeling_data


class PipelineTests(unittest.TestCase):
    def test_threshold_equality_flags_customer(self):
        rows = threshold_costs([1, 0], [.5, .5])
        row = rows.loc[np.isclose(rows.threshold, .5)].iloc[0]
        self.assertEqual((row.fn, row.fp, row.cost), (0, 1, 1))

    def test_grid_includes_contact_nobody(self):
        row = threshold_costs([1, 0], [1., 1.]).iloc[-1]
        self.assertGreater(row.threshold, 1)
        self.assertEqual((row.flagged, row.fn, row.cost), (0, 1, 5))

    def test_invalid_scores_fail(self):
        for scores in [[np.nan, .1], [-.1, .1], [1.1, .1]]:
            with self.assertRaises(ValueError):
                threshold_costs([0, 1], scores)

    def test_sql_feature_zero_tenure(self):
        raw = {"customerID": "test", "tenure": 0, "MonthlyCharges": 50., "TotalCharges": None,
               "PhoneService": "No", "MultipleLines": "No phone service", "InternetService": "No",
               "OnlineSecurity": "No internet service", "OnlineBackup": "No internet service",
               "DeviceProtection": "No internet service", "TechSupport": "No internet service",
               "StreamingTV": "No internet service", "StreamingMovies": "No internet service",
               "Contract": "Month-to-month"}
        row = engineer_customer(raw).iloc[0]
        self.assertEqual(row.num_subscribed_services, 0)
        self.assertEqual(row.has_support_services, 0)
        self.assertEqual(row.contract_risk, 1)
        self.assertTrue(pd.isna(row.avg_monthly_spend) and pd.isna(row.monthly_to_average_ratio))

    @unittest.skipUnless(CSV_PATH.is_file(), "Raw dataset required for the transactional import test")
    def test_failed_reload_preserves_existing_data(self):
        customer = read_customers(CSV_PATH)[0]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.sqlite"
            load_customers([customer], path)
            with self.assertRaises(sqlite3.IntegrityError):
                load_customers([customer, customer], path)
            with closing(sqlite3.connect(path)) as connection:
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM customers").fetchone()[0], 1)

    def test_split_mismatch_fails_before_training(self):
        with tempfile.TemporaryDirectory() as directory:
            features, split = Path(directory) / "features.csv", Path(directory) / "split.csv"
            pd.DataFrame({"customerID": ["a", "b"], "split": ["train", "test"]}).to_csv(features, index=False)
            pd.DataFrame({"customerID": ["a", "c"], "split": ["train", "test"]}).to_csv(split, index=False)
            with self.assertRaisesRegex(ValueError, "Feature customers differ"):
                load_modeling_data(features, split)


if __name__ == "__main__":
    unittest.main()
