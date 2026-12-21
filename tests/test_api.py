"""Boundary tests against the saved model, not mocked prediction values."""

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import pandas as pd

from src.api import app, load_artifacts
from src.data_prep import ROOT
from src.train import PREDICTOR_COLUMNS


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context = TestClient(app)
        cls.client = cls.context.__enter__()
        cls.data = pd.read_csv(ROOT / "data/processed/customer_features.csv")
        cls.row = cls.data.iloc[0]
        from src.api import Customer
        cls.raw = {name: cls.row[name].item() if hasattr(cls.row[name], "item") else cls.row[name]
                   for name in Customer.model_fields}
        if pd.isna(cls.raw["TotalCharges"]):
            cls.raw["TotalCharges"] = None

    @classmethod
    def tearDownClass(cls):
        cls.context.__exit__(None, None, None)

    def test_health_dashboard_and_queue_match_saved_model(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        payload = self.client.get("/api/dashboard").json()
        self.assertEqual(len(payload["population"]), len(self.data))
        test = self.data.loc[self.data.split.eq("test")]
        scores = app.state.model.predict_proba(test[PREDICTOR_COLUMNS])[:, 1]
        expected = dict(zip(test.customerID, scores))
        threshold = payload["settings"]["selected_threshold"]
        self.assertEqual(len(payload["queue"]), int((scores >= threshold).sum()))
        self.assertEqual([r["score"] for r in payload["queue"]], sorted([r["score"] for r in payload["queue"]], reverse=True))
        for row in payload["queue"]:
            self.assertAlmostEqual(row["score"], expected[row["customerID"]], places=9)

    def test_prediction_matches_offline_pipeline(self):
        response = self.client.post("/api/predict", json=self.raw)
        self.assertEqual(response.status_code, 200, response.text)
        expected = app.state.model.predict_proba(self.row.to_frame().T[PREDICTOR_COLUMNS])[0, 1]
        self.assertAlmostEqual(response.json()["score"], expected, places=12)

    def test_unknown_charges_zero_tenure_and_unavailable_services(self):
        raw = {**self.raw, "TotalCharges": None, "tenure": 0, "PhoneService": "No", "MultipleLines": "No phone service", "InternetService": "No"}
        for name in ("OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"):
            raw[name] = "No internet service"
        result = self.client.post("/api/predict", json=raw)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertIsNone(result.json()["features"]["avg_monthly_spend"])
        self.assertEqual(result.json()["features"]["num_subscribed_services"], 0)
        self.assertTrue(0 <= result.json()["score"] <= 1)

    def test_rejects_bad_inputs_and_target_leakage(self):
        for change in ({"tenure": -1}, {"tenure": 1.5}, {"tenure": 73}, {"MonthlyCharges": -2}, {"TotalCharges": "NaN"}, {"Contract": "unknown"}, {"Churn": "Yes"}, {"PhoneService": "No", "MultipleLines": "Yes"}, {"InternetService": "No", "OnlineSecurity": "Yes"}):
            with self.subTest(change=change):
                self.assertEqual(self.client.post("/api/predict", json={**self.raw, **change}).status_code, 422)
        self.assertEqual(self.client.post("/api/predict", json={}).status_code, 422)

    def test_boolean_charges_are_invalid(self):
        for field in ("MonthlyCharges", "TotalCharges"):
            for value in (True, False):
                response = self.client.post("/api/predict", json={**self.raw, field: value})
                self.assertEqual(response.status_code, 422)

    def test_invalid_comparison_prevents_startup(self):
        comparison = pd.read_csv(ROOT / "reports/final_model_comparison.csv")
        policy = comparison.policy.eq("Validation cost")
        for invalid in (comparison.loc[~policy], comparison.assign(threshold=0.99)):
            with patch("src.api.pd.read_csv", return_value=invalid):
                with self.assertRaisesRegex(ValueError, "selected policy"):
                    load_artifacts()

    def test_missing_artifacts_give_actionable_service_error(self):
        with patch.object(app.state, "ready", False):
            self.assertEqual(self.client.get("/api/health").status_code, 503)
            response = self.client.get("/api/dashboard")
            self.assertEqual(response.status_code, 503)
            self.assertIn("src.pipeline", response.json()["detail"])
            self.assertEqual(self.client.post("/api/predict", json=self.raw).status_code, 503)

    def test_artifact_fingerprint_mismatch_is_rejected(self):
        with patch("src.api.hashlib.sha256") as digest:
            digest.return_value.hexdigest.return_value = "incorrect"
            with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
                load_artifacts()

    def test_only_explanation_images_are_served(self):
        response = self.client.get("/api/figures/07_shap_summary.png")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "image/png")
        self.assertEqual(self.client.get("/api/figures/final_model.json").status_code, 404)


if __name__ == "__main__":
    unittest.main()
