"""Verify saved artifacts without retraining or changing the decision policy."""

import hashlib
import json
import sqlite3
from contextlib import closing

import joblib
import nbformat
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.metrics import brier_score_loss

from src.data_prep import ROOT, DB_PATH, COLUMNS
from src.evaluate import evaluate_binary
from src.features import FEATURE_COLUMNS, engineer_customer
from src.train import NUMERIC_COLUMNS, PREDICTOR_COLUMNS, load_modeling_data


def verify():
    policy = json.loads((ROOT / "reports/final_model.json").read_text())
    for name, expected in policy["artifact_sha256"].items():
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        assert actual == expected, f"Stale artifact: {name}; rebuild the project."
    train, test, y_train, y_test = load_modeling_data()
    assert set(train.index).isdisjoint(test.index)
    assert not {"customerID", "split", "Churn"}.intersection(PREDICTOR_COLUMNS)
    model = joblib.load(ROOT / "models" / policy["selected_model_file"])
    scores = model.predict_proba(test)[:, 1]
    comparison = pd.read_csv(ROOT / "reports/final_model_comparison.csv")
    selected = comparison.loc[comparison.model.eq(policy["selected_model"]) & comparison.policy.eq("Validation cost")].iloc[0]
    assert np.isclose(selected.threshold, policy["selected_threshold"])
    for name, value in evaluate_binary(y_test, scores, policy["selected_threshold"]).items():
        assert np.isclose(value, selected[name]), name
    assert np.isclose(brier_score_loss(y_test, scores), selected.brier_score)
    assert selected.cost == selected.fn * policy['false_negative_cost'] + selected.fp * policy['false_positive_cost']
    pipeline = model.calibrated_classifiers_[0].estimator if hasattr(model, "calibrated_classifiers_") else model
    imputer = pipeline.named_steps["preprocess"].named_transformers_["numeric"].named_steps["impute"]
    np.testing.assert_allclose(imputer.statistics_, train[NUMERIC_COLUMNS].median().to_numpy())
    with closing(sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)) as db:
        raw = pd.read_sql_query("SELECT * FROM customers ORDER BY customerID", db)
    exported = pd.read_csv(ROOT / "data/processed/customer_features.csv").set_index("customerID")
    # Compare online SQL features for diverse and missing-charge accounts.
    sample = pd.concat([raw.head(20), raw.loc[raw.TotalCharges.isna()]]).drop_duplicates("customerID")
    for _, customer in sample.iterrows():
        online = engineer_customer(customer[list(COLUMNS)].to_dict()).iloc[0]
        offline = exported.loc[customer.customerID]
        for name in FEATURE_COLUMNS:
            left, right = online[name], offline[name]
            assert (pd.isna(left) and pd.isna(right)) or left == right or (
                isinstance(left, (int, float, np.number)) and np.isclose(left, right)
            ), f"Training/inference feature mismatch: {name}"
    explanations = json.loads((ROOT / "reports/shap_explanations.json").read_text())
    assert explanations["model"] == policy["selected_model"]
    assert explanations["threshold"] == policy["selected_threshold"]
    contributions = pd.read_csv(ROOT / "reports/customer_explanations.csv")
    for case in explanations["cases"]:
        score = scores[test.index.get_loc(case["customerID"])]
        assert np.isclose(case["score"], score)
        values = contributions.loc[contributions.customerID.eq(case["customerID"]), "shap_log_odds"]
        assert np.isclose(expit(case["base_log_odds"] + values.sum()), score)
        assert (ROOT / f"reports/figures/07_customer_{case['customerID']}.png").is_file()
    experiment = json.loads((ROOT / "reports/simulated_ab_analysis.json").read_text())
    assert experiment["simulated"] is True
    assert experiment["model"] == policy["selected_model"]
    assert experiment["risk_threshold"] == policy["selected_threshold"]
    assert experiment["eligible_historical_records"] == int((scores >= policy["selected_threshold"]).sum())
    for path in sorted((ROOT / "notebooks").glob("*.ipynb")):
        notebook = nbformat.read(path, as_version=4)
        cells = [cell for cell in notebook.cells if cell.cell_type == "code" and cell.source.strip()]
        assert all(cell.execution_count is not None for cell in cells), path.name
        assert not any(out.output_type == "error" for cell in cells for out in cell.outputs), path.name
    result = {"status": "passed", "train_customers": len(train), "test_customers": len(test),
              "model": policy["selected_model"], "threshold": policy["selected_threshold"],
              "checks": ["artifact fingerprints", "split isolation", "excluded identifiers and target",
                         "saved metrics", "training-only imputation", "SQL inference parity",
                         "SHAP probability reconstruction", "simulation policy", "executed notebooks"]}
    (ROOT / "reports/verification.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    verify()
