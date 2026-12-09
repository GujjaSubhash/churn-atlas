"""Load the saved modeling split and construct unfitted preprocessing."""

import argparse
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import make_scorer, precision_score, recall_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.features import OUTPUT_PATH, SPLIT_PATH
from src.data_prep import ROOT
from src.evaluate import evaluate_binary

SEED = 42
NUMERIC_COLUMNS = [
    "SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges",
    "num_subscribed_services", "avg_monthly_spend", "has_support_services",
    "contract_risk", "monthly_to_average_ratio",
]
CATEGORICAL_COLUMNS = [
    "gender", "Partner", "Dependents", "PhoneService", "MultipleLines",
    "InternetService", "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies", "Contract",
    "PaperlessBilling", "PaymentMethod", "tenure_bucket",
]
PREDICTOR_COLUMNS = NUMERIC_COLUMNS + CATEGORICAL_COLUMNS


def load_modeling_data(feature_path=OUTPUT_PATH, split_path=SPLIT_PATH):
    """Return raw predictors and labels using the Phase 2 customer assignment."""
    data = pd.read_csv(feature_path, dtype={"customerID": str}).set_index("customerID")
    saved = pd.read_csv(split_path, dtype={"customerID": str}).set_index("customerID")
    for name, frame in [("features", data), ("split", saved)]:
        if frame.empty or frame.index.hasnans or not frame.index.is_unique:
            raise ValueError(f"The {name} data require unique, nonmissing customer IDs.")
    if set(data.index) != set(saved.index):
        raise ValueError("Feature customers differ from the saved split.")
    saved = saved.reindex(data.index)
    if not saved["split"].isin(["train", "test"]).all():
        raise ValueError("Saved split values must be train or test.")
    if not data["split"].eq(saved["split"]).all():
        raise ValueError("Exported split assignments differ from the saved split.")
    if set(saved["split"]) != {"train", "test"}:
        raise ValueError("Both training and test customers are required.")
    if not data["Churn"].isin(["Yes", "No"]).all():
        raise ValueError("Churn must contain Yes or No.")

    predictors = data[PREDICTOR_COLUMNS].copy()
    predictors[NUMERIC_COLUMNS] = predictors[NUMERIC_COLUMNS].apply(pd.to_numeric, errors="raise")
    if np.isinf(predictors[NUMERIC_COLUMNS].to_numpy(dtype=float)).any():
        raise ValueError("Numeric predictors contain an infinite value.")
    # sklearn imputers use np.nan for missing strings across pandas versions.
    categories = predictors[CATEGORICAL_COLUMNS].astype(object)
    predictors[CATEGORICAL_COLUMNS] = categories.where(categories.notna(), np.nan)
    target = data["Churn"].map({"Yes": 1, "No": 0}).astype(int)
    train_mask = saved["split"].eq("train")
    return (
        predictors.loc[train_mask], predictors.loc[~train_mask],
        target.loc[train_mask], target.loc[~train_mask],
    )


def build_pipeline():
    """Create fresh transformers so each future CV fold can fit its own state."""
    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
        ("scale", StandardScaler()),
    ])
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
        ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    preprocessor = ColumnTransformer([
        ("numeric", numeric, NUMERIC_COLUMNS),
        ("categorical", categorical, CATEGORICAL_COLUMNS),
    ], remainder="drop")
    return Pipeline([("preprocess", preprocessor)])


def build_baseline():
    """Append weighted Logistic Regression to fresh preprocessing."""
    pipeline = build_pipeline()
    pipeline.steps.append(("classifier", LogisticRegression(
        C=1.0, solver="lbfgs", max_iter=2000, class_weight="balanced", random_state=SEED,
    )))
    return pipeline


def run_baseline():
    """Evaluate on five training folds, then fit once and evaluate on the test set."""
    x_train, x_test, y_train, y_test = load_modeling_data()
    pipeline = build_baseline()
    scoring = {
        "roc_auc": "roc_auc",
        "precision": make_scorer(precision_score, zero_division=0),
        "recall": make_scorer(recall_score, zero_division=0),
        "f1": make_scorer(f1_score, zero_division=0),
    }
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    result = cross_validate(
        pipeline, x_train, y_train, cv=cv, scoring=scoring, n_jobs=1,
        return_estimator=True, return_indices=True, error_score="raise",
    )
    rows = []
    for fold, (estimator, indices) in enumerate(
        zip(result["estimator"], result["indices"]["test"]), start=1
    ):
        scores = estimator.predict_proba(x_train.iloc[indices])[:, 1]
        metrics = evaluate_binary(y_train.iloc[indices], scores)
        rows.append({"fold": fold, "customers": len(indices), **metrics})
    folds = pd.DataFrame(rows)
    pipeline.fit(x_train, y_train)
    test = evaluate_binary(y_test, pipeline.predict_proba(x_test)[:, 1])
    summary = pd.DataFrame({
        "cv_mean": folds[list(scoring)].mean(),
        "cv_std": folds[list(scoring)].std(ddof=1),
        "test": pd.Series({name: test[name] for name in scoring}),
    }).rename_axis("metric")
    cv_counts = folds[["tn", "fp", "fn", "tp"]].sum().astype(int).to_dict()
    report = {
        "model": "Logistic Regression", "class_weight": "balanced", "threshold": 0.5,
        "seed": SEED, "train_customers": len(x_train), "test_customers": len(x_test),
        "cv_confusion": cv_counts, "test": test,
    }
    # Save the complete fitted pipeline so prediction applies the same preprocessing.
    (ROOT / "models").mkdir(exist_ok=True)
    (ROOT / "reports").mkdir(exist_ok=True)
    joblib.dump(pipeline, ROOT / "models/logistic_regression.joblib")
    folds.to_csv(ROOT / "reports/baseline_cv_folds.csv", index=False)
    summary.to_csv(ROOT / "reports/baseline_metrics.csv")
    (ROOT / "reports/baseline_evaluation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return summary, folds, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true", help="Run Phase 5 evaluation.")
    args = parser.parse_args()
    if args.baseline:
        summary, _, report = run_baseline()
        print(summary.round(4).to_string())
        print(json.dumps(report, indent=2))
        return
    x_train, x_test, y_train, _ = load_modeling_data()
    pipeline = build_pipeline()
    train_values = pipeline.fit_transform(x_train, y_train)
    test_values = pipeline.transform(x_test)
    print(f"Raw predictors: {x_train.shape[1]}")
    print(f"Transformed train shape: {train_values.shape}")
    print(f"Transformed test shape: {test_values.shape}")
    print(f"Finite training values: {np.isfinite(train_values).all()}")
    print(f"Finite test values: {np.isfinite(test_values).all()}")


if __name__ == "__main__":
    main()
