"""Tune XGBoost and choose thresholds using a validation group inside training."""

import json

import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from xgboost import XGBClassifier

from src.data_prep import ROOT
from src.evaluate import evaluate_binary, threshold_costs
from src.train import SEED, build_baseline, build_pipeline, load_modeling_data

FALSE_NEGATIVE_COST = 5
FALSE_POSITIVE_COST = 1


def build_xgboost():
    pipeline = build_pipeline()
    pipeline.steps.append(("classifier", XGBClassifier(
        objective="binary:logistic", eval_metric="logloss",
        tree_method="hist", n_jobs=2, random_state=SEED,
    )))
    return pipeline


def run_tuning():
    x_train, x_test, y_train, y_test = load_modeling_data()
    x_develop, x_valid, y_develop, y_valid = train_test_split(
        x_train, y_train, test_size=0.20, stratify=y_train, random_state=SEED,
    )
    parameters = {
        "classifier__n_estimators": [150, 300, 500],
        "classifier__max_depth": [2, 3, 4, 5],
        "classifier__learning_rate": [0.025, 0.05, 0.1],
        "classifier__min_child_weight": [1, 5, 10],
        "classifier__subsample": [0.75, 1.0],
        "classifier__colsample_bytree": [0.75, 1.0],
        "classifier__reg_lambda": [1, 5, 10],
        "classifier__scale_pos_weight": [1, 2, 3],
    }
    search = RandomizedSearchCV(
        build_xgboost(), parameters, n_iter=24, scoring="roc_auc",
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED),
        random_state=SEED, n_jobs=1, refit=True, error_score="raise",
    )
    print(f"Searching 24 candidates across five folds of {len(x_develop):,} customers.", flush=True)
    search.fit(x_develop, y_develop)
    candidates = {
        "Logistic Regression": build_baseline().fit(x_develop, y_develop),
        "XGBoost": search.best_estimator_,
    }
    thresholds, curves, validation_rows = {}, [], []
    validation_scores = pd.DataFrame({"Churn": y_valid})
    for name, model in candidates.items():
        scores = model.predict_proba(x_valid)[:, 1]
        validation_scores[name] = scores
        curve = threshold_costs(y_valid, scores, FALSE_NEGATIVE_COST, FALSE_POSITIVE_COST)
        # Resolve equal costs by contacting fewer customers, then by higher threshold.
        best = curve.sort_values(
            ["cost", "flagged", "threshold"], ascending=[True, True, False]
        ).iloc[0]
        thresholds[name] = float(best["threshold"])
        validation_rows.append({
            "model": name, "threshold": thresholds[name], "cost": int(best["cost"]),
            **evaluate_binary(y_valid, scores, thresholds[name]),
        })
        curves.append(curve.assign(model=name))
    # Commit the model choice using validation cost before inspecting test outcomes.
    selected_model = min(validation_rows, key=lambda row: row["cost"])["model"]
    print(f"Validation selected {selected_model}. Refitting on all training customers.", flush=True)
    model_files = {
        "Logistic Regression": "logistic_regression.joblib",
        "XGBoost": "xgboost.joblib",
    }
    comparison_rows = []
    final_models = {}
    for name, candidate in candidates.items():
        fitted = clone(candidate).fit(x_train, y_train)
        final_models[name] = fitted
        scores = fitted.predict_proba(x_test)[:, 1]
        for policy, threshold in [("Default", 0.5), ("Validation cost", thresholds[name])]:
            metrics = evaluate_binary(y_test, scores, threshold)
            comparison_rows.append({
                "model": name, "policy": policy, "threshold": threshold, **metrics,
                "cost": FALSE_NEGATIVE_COST * metrics["fn"] + FALSE_POSITIVE_COST * metrics["fp"],
            })
    comparison = pd.DataFrame(comparison_rows)
    report = {
        "seed": SEED, "development_customers": len(x_develop),
        "validation_customers": len(x_valid), "final_training_customers": len(x_train),
        "test_customers": len(x_test), "search_candidates": search.n_iter, "cv_folds": 5,
        "best_cv_roc_auc": float(search.best_score_),
        "best_cv_std": float(search.cv_results_["std_test_score"][search.best_index_]),
        "best_parameters": search.best_params_,
        "false_negative_cost": FALSE_NEGATIVE_COST, "false_positive_cost": FALSE_POSITIVE_COST,
        "thresholds": thresholds, "selected_model": selected_model,
        "selected_model_file": model_files[selected_model],
        "selected_threshold": thresholds[selected_model],
        "selection_rule": "Minimum validation cost. Model ties favor Logistic Regression.",
        "cost_interpretation": "Assumed relative error costs. Correct predictions have zero cost.",
    }
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    (ROOT / "models").mkdir(exist_ok=True)
    for name, model in final_models.items():
        joblib.dump(model, ROOT / "models" / model_files[name])
    pd.DataFrame(search.cv_results_).to_csv(reports / "xgboost_search.csv", index=False)
    pd.concat(curves, ignore_index=True).to_csv(reports / "threshold_validation.csv", index=False)
    pd.DataFrame(validation_rows).to_csv(reports / "model_validation.csv", index=False)
    comparison.to_csv(reports / "model_comparison.csv", index=False)
    (reports / "xgboost_evaluation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    validation_scores.to_csv(ROOT / "data/processed/threshold_validation_scores.csv")
    print(comparison.round(4).to_string(index=False), flush=True)
    return comparison, report


if __name__ == "__main__":
    run_tuning()
