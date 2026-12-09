"""Explain the selected Logistic Regression pipeline with training-reference SHAP."""

import json

import joblib
import numpy as np
import pandas as pd
import shap
from scipy.special import expit
from sklearn.calibration import CalibratedClassifierCV

from src.data_prep import ROOT
from src.train import NUMERIC_COLUMNS, load_modeling_data


def explain_selected():
    configuration = json.loads((ROOT / "reports/final_model.json").read_text())
    if not configuration["selected_model"].endswith("Logistic Regression"):
        raise ValueError("This explanation uses LinearExplainer and requires Logistic Regression.")
    model = joblib.load(ROOT / "models" / configuration["selected_model_file"])
    pipeline = model
    slope, offset = 1.0, 0.0
    if isinstance(model, CalibratedClassifierCV):
        calibrated = model.calibrated_classifiers_[0]
        pipeline = calibrated.estimator
        sigmoid = calibrated.calibrators[0]
        # sigmoid calibration gives final log-odds = -a * raw margin - b.
        slope, offset = -float(sigmoid.a_), -float(sigmoid.b_)
    x_train, x_test, _, y_test = load_modeling_data()
    preprocessing = pipeline.named_steps["preprocess"]
    background = preprocessing.transform(x_train)
    transformed = preprocessing.transform(x_test)
    names = preprocessing.get_feature_names_out()
    masker = shap.maskers.Independent(background, max_samples=len(background))
    classifier = pipeline.named_steps["classifier"]
    explainer = shap.LinearExplainer(
        (slope * classifier.coef_.ravel(), slope * float(classifier.intercept_[0]) + offset), masker
    )
    explanations = explainer(transformed)
    explanations.feature_names = names.tolist()
    margin = explanations.base_values + explanations.values.sum(axis=1)
    scores = model.predict_proba(x_test)[:, 1]
    np.testing.assert_allclose(margin, slope * pipeline.decision_function(x_test) + offset, atol=1e-10)
    np.testing.assert_allclose(expit(margin), scores, atol=1e-10)

    # Aggregate all one-hot indicators for a field before taking absolute values.
    grouped = pd.DataFrame(index=x_test.index)
    for field in x_test.columns:
        if field in NUMERIC_COLUMNS:
            columns = [i for i, name in enumerate(names) if name == f"numeric__{field}"]
        else:
            columns = [i for i, name in enumerate(names) if name.startswith(f"categorical__{field}_")]
        if not columns:
            raise ValueError(f"No transformed columns found for {field}.")
        grouped[field] = explanations.values[:, columns].sum(axis=1)
    np.testing.assert_allclose(grouped.sum(axis=1), explanations.values.sum(axis=1), atol=1e-10)
    importance = grouped.abs().mean().sort_values(ascending=False).rename("mean_absolute_shap")
    threshold = configuration["selected_threshold"]
    cases = {
        "Highest score": int(np.argmax(scores)),
        "Nearest threshold": int(np.argmin(abs(scores - threshold))),
        "Lowest score": int(np.argmin(scores)),
    }
    details = []
    records = []
    for role, position in cases.items():
        customer = x_test.index[position]
        contributions = grouped.iloc[position]
        details.append({
            "case": role, "customerID": customer, "score": float(scores[position]),
            "flagged": bool(scores[position] >= threshold),
            "actual_churn": int(y_test.iloc[position]),
            "base_log_odds": float(explanations.base_values[position]),
            "final_log_odds": float(margin[position]),
            "top_increases": contributions.nlargest(3).to_dict(),
            "top_decreases": contributions.nsmallest(3).to_dict(),
        })
        for feature, contribution in contributions.items():
            records.append({
                "case": role, "customerID": customer, "feature": feature,
                "observed_value": x_test.loc[customer, feature],
                "shap_log_odds": float(contribution),
            })
    importance.to_csv(ROOT / "reports/shap_feature_importance.csv", index_label="feature")
    pd.DataFrame(records).to_csv(ROOT / "reports/customer_explanations.csv", index=False)
    report = {
        "model": configuration["selected_model"], "threshold": threshold,
        "background_customers": len(x_train), "explained_customers": len(x_test),
        "units": "log-odds", "method": "LinearExplainer with independent training background",
        "calibration_slope": slope, "calibration_offset": offset,
        "cases": details,
    }
    (ROOT / "reports/shap_explanations.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return explanations, transformed, grouped, importance, report


if __name__ == "__main__":
    _, _, _, importance, report = explain_selected()
    print(importance.head(10).round(4).to_string())
    print(json.dumps(report, indent=2))
