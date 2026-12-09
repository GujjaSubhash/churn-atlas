"""Training-only sigmoid calibration of the validation-selected model family."""

import json
import hashlib

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss
from sklearn.model_selection import StratifiedKFold, train_test_split

from src.data_prep import ROOT
from src.evaluate import evaluate_binary, threshold_costs
from src.train import SEED, build_baseline, load_modeling_data


def probability_metrics(target, scores):
    return {
        "average_precision": float(average_precision_score(target, scores)),
        "brier_score": float(brier_score_loss(target, scores)),
        "log_loss": float(log_loss(target, scores)),
        "mean_score": float(np.mean(scores)),
        "observed_churn": float(np.mean(target)),
    }


def run_calibration():
    x_train, x_test, y_train, y_test = load_modeling_data()
    x_develop, x_valid, y_develop, y_valid = train_test_split(
        x_train, y_train, test_size=.20, stratify=y_train, random_state=SEED,
    )
    prior = json.loads((ROOT / "reports/xgboost_evaluation.json").read_text())
    if prior["selected_model"] != "Logistic Regression":
        raise ValueError("Revisit calibration design if the previously selected family changes.")
    candidates = {
        "Logistic Regression": build_baseline(),
        "Calibrated Logistic Regression": CalibratedClassifierCV(
            build_baseline(), method="sigmoid",
            cv=StratifiedKFold(5, shuffle=True, random_state=SEED), ensemble=False, n_jobs=1,
        ),
    }
    validations, thresholds, curves = [], {}, []
    for name, estimator in candidates.items():
        print(f"Fitting validation candidate: {name}", flush=True)
        estimator.fit(x_develop, y_develop)
        scores = estimator.predict_proba(x_valid)[:, 1]
        curve = threshold_costs(y_valid, scores)
        best = curve.sort_values(["cost", "flagged", "threshold"], ascending=[True, True, False]).iloc[0]
        thresholds[name] = float(best.threshold)
        validations.append({
            "model": name, "threshold": thresholds[name], "cost": int(best.cost),
            **evaluate_binary(y_valid, scores, thresholds[name]), **probability_metrics(y_valid, scores),
        })
        curves.append(curve.assign(model=name))
    # Select probability representation on validation Brier score, before test scoring.
    selected_name = min(validations, key=lambda row: row["brier_score"])["model"]
    selected_threshold = thresholds[selected_name]
    rows, reliability, test_costs = [], [], {}
    final_models = {}
    for name, estimator in candidates.items():
        final_models[name] = clone(estimator).fit(x_train, y_train)
    final_models["XGBoost"] = joblib.load(ROOT / "models/xgboost.joblib")
    thresholds["XGBoost"] = prior["thresholds"]["XGBoost"]
    for name, estimator in final_models.items():
        scores = estimator.predict_proba(x_test)[:, 1]
        for policy, threshold in [("Default", .5), ("Validation cost", thresholds[name])]:
            metrics = evaluate_binary(y_test, scores, threshold)
            rows.append({
                "model": name, "policy": policy, "threshold": threshold, **metrics,
                **probability_metrics(y_test, scores), "cost": 5 * metrics["fn"] + metrics["fp"],
            })
        prediction = scores >= thresholds[name]
        test_costs[name] = np.where((y_test.to_numpy() == 1) & ~prediction, 5,
                                   np.where((y_test.to_numpy() == 0) & prediction, 1, 0))
        bins = pd.cut(scores, np.linspace(0, 1, 6), include_lowest=True)
        table = pd.DataFrame({"bin": bins, "score": scores, "churn": y_test.to_numpy()})
        table = table.groupby("bin", observed=True).agg(
            customers=("score", "size"), mean_score=("score", "mean"), observed_churn=("churn", "mean")
        ).reset_index()
        reliability.append(table.assign(model=name))
    rng = np.random.default_rng(SEED)
    indices = rng.integers(0, len(y_test), size=(2000, len(y_test)))
    difference = test_costs[selected_name] - test_costs["XGBoost"]
    low, high = np.quantile(difference[indices].sum(axis=1), [.025, .975])
    report = {
        "selected_model": selected_name, "selected_model_file": "final_model.joblib",
        "selected_threshold": selected_threshold, "seed": SEED,
        "calibration": "sigmoid" if selected_name.startswith("Calibrated") else "none",
        "family_selection": "Logistic Regression retained from Phase 6 validation cost selection.",
        "calibration_selection": "Minimum validation Brier score among raw and sigmoid representations.",
        "threshold_selection": "Minimum validation cost at FN=5 and FP=1. Ties favor fewer contacts.",
        "development_customers": len(x_develop), "validation_customers": len(x_valid),
        "final_training_customers": len(x_train), "test_customers": len(x_test),
        "false_negative_cost": 5, "false_positive_cost": 1,
        "test_usage": "Previously inspected test cohort. Retrospective evaluation, with fresh-data confirmation pending.",
        "cost_difference_vs_xgboost": int(difference.sum()),
        "cost_difference_bootstrap_95": [float(low), float(high)],
        "bootstrap_scope": "2000 paired test-row resamples with fixed fitted models and thresholds.",
    }
    joblib.dump(final_models[selected_name], ROOT / "models/final_model.joblib")
    report["sklearn_version"] = sklearn.__version__
    report["artifact_sha256"] = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in ["models/final_model.joblib", "data/processed/customer_features.csv",
                     "data/processed/customer_split.csv"]
    }
    pd.DataFrame(validations).to_csv(ROOT / "reports/calibration_validation.csv", index=False)
    pd.concat(curves).to_csv(ROOT / "reports/calibration_thresholds.csv", index=False)
    pd.DataFrame(rows).to_csv(ROOT / "reports/final_model_comparison.csv", index=False)
    pd.concat(reliability).to_csv(ROOT / "reports/calibration_reliability.csv", index=False)
    (ROOT / "reports/final_model.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    selected_metrics = next(
        row for row in rows if row["model"] == selected_name and row["policy"] == "Validation cost"
    )
    card = f"""# Final model card

The final model is {selected_name}, with review threshold {selected_threshold:.2f}.
Its canonical artifact is models/final_model.joblib and its policy is reports/final_model.json.

## Data and selection

The saved stratified split contains {len(x_train):,} training customers and {len(x_test):,} test customers.
Inside training, {len(x_develop):,} development customers fit candidate models and
{len(x_valid):,} validation customers select calibration and the threshold.
Logistic Regression is the family previously selected by validation cost.
Raw and sigmoid-calibrated representations are compared using validation Brier score.
The sigmoid is fitted from five-fold out-of-fold training margins. Each fold fits
its own imputation, encoding, scaling, and classifier.

The final estimator repeats this calibration procedure on all training customers.
The policy assumes a missed churner costs five units and a false alarm one unit.
Thresholds are selected on a 0.01 grid, with equal-cost ties favoring fewer contacts.

## Retrospective test results

| Metric | Final value |
| --- | ---: |
| ROC-AUC | {selected_metrics['roc_auc']:.4f} |
| Average precision | {selected_metrics['average_precision']:.4f} |
| Precision | {selected_metrics['precision']:.4f} |
| Recall | {selected_metrics['recall']:.4f} |
| F1 | {selected_metrics['f1']:.4f} |
| Brier score | {selected_metrics['brier_score']:.4f} |
| Log loss | {selected_metrics['log_loss']:.4f} |
| Missed churners | {selected_metrics['fn']} |
| False alarms | {selected_metrics['fp']} |
| Assumed error cost | {selected_metrics['cost']} |

Mean predicted probability is {selected_metrics['mean_score']:.2%}, compared with
{selected_metrics['observed_churn']:.2%} observed churn. The calibration-reliability
table also compares these quantities within probability bins.

Final-model cost minus XGBoost cost is {int(difference.sum())} units.
The paired 95% bootstrap interval is [{low:.0f}, {high:.0f}] units.
It holds fitted models and thresholds fixed and excludes their selection uncertainty.

## Limits and reproducibility

The test cohort was inspected during initial development and the calibration diagnosis.
These are retrospective checks. New independent data are required for confirmation.
The source is a historical snapshot with no dated feature history or validated future horizon.
Costs are assumptions, and the retention experiment uses explicitly simulated outcomes.
SHAP describes model behavior with correlated predictors sharing information.

The pinned environment, seed 42, saved customer IDs, model and input SHA-256 hashes,
validation results, and full comparison table record the run. Downstream analysis
loads the canonical final policy. Original baseline and tuning artifacts retain the
experimental history.
"""
    (ROOT / "reports/model_card.md").write_text(card, encoding="utf-8")
    print(pd.DataFrame(validations).round(4).to_string(index=False), flush=True)
    print(pd.DataFrame(rows).round(4).to_string(index=False), flush=True)
    print(json.dumps(report, indent=2), flush=True)
    return pd.DataFrame(rows), report


if __name__ == "__main__":
    run_calibration()
