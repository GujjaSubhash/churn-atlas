"""Package the IBM demo for static hosting after the Vite pages build."""

import json
import shutil
import subprocess

import numpy as np
import pandas as pd

from src.api import Customer, load_artifacts, records
from src.data_prep import ROOT
from src.train import NUMERIC_COLUMNS, CATEGORICAL_COLUMNS, PREDICTOR_COLUMNS


def export_model(model, threshold):
    calibrated = model.calibrated_classifiers_[0]
    sigmoid = calibrated.calibrators[0]
    pipeline = calibrated.estimator
    transforms = pipeline["preprocess"].named_transformers_
    numeric = transforms["numeric"]
    classifier = pipeline["classifier"]
    # Fold the fitted sigmoid into the coefficients for the browser.
    weights = iter(-float(sigmoid.a_) * classifier.coef_[0])
    terms = {}
    for i, name in enumerate(NUMERIC_COLUMNS):
        terms[name] = dict(median=numeric["impute"].statistics_[i],
                           mean=numeric["scale"].mean_[i], scale=numeric["scale"].scale_[i],
                           coefficient=next(weights))
    categories = {
        field: {str(value): next(weights) for value in levels}
        for field, levels in zip(CATEGORICAL_COLUMNS, transforms["categorical"]["encode"].categories_, strict=True)
    }
    assert next(weights, None) is None
    return dict(intercept=-sigmoid.a_ * classifier.intercept_[0] - sigmoid.b_,
                numeric=terms, categories=categories, threshold=threshold)


def check_scores(model, exported):
    data = pd.read_csv(ROOT / "data/processed/customer_features.csv")
    expected = model.predict_proba(data[PREDICTOR_COLUMNS])[:, 1]
    # Raw validation rows travel only over stdin, never into the deploy directory.
    script = """
    import {predict} from './frontend/src/browserModel.ts';
    import {readFileSync} from 'node:fs';
    const {rows,model}=JSON.parse(readFileSync(0,'utf8'));
    console.log(JSON.stringify(rows.map(row=>predict(row,model).score)));
    """
    payload = dict(rows=records(data[list(Customer.model_fields)]), model=exported)
    result = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT,
                            input=json.dumps(payload, allow_nan=False), text=True,
                            stdout=subprocess.PIPE, check=True)
    actual = np.array(json.loads(result.stdout))
    np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=0)
    np.testing.assert_array_equal(actual >= exported["threshold"], expected >= exported["threshold"])
    print(f"{len(actual)} scores checked, max absolute error {np.max(abs(actual-expected)):.3g}")


def main():
    dest = ROOT / "frontend/dist-pages"
    if not (dest / "index.html").exists():
        raise SystemExit("Run npm --prefix frontend run build:pages first.")
    model, dashboard = load_artifacts()
    settings = dashboard["settings"]
    exported = export_model(model, settings["selected_threshold"])
    check_scores(model, exported)
    # Retain only the aggregates needed for the interactive overview.
    columns = ["Contract", "InternetService", "tenure", "tenure_bucket", "PaymentMethod"]
    frame = pd.DataFrame(dashboard.pop("population"))
    groups = frame.groupby(columns, as_index=False).agg(
        count=("Churn","size"), departed=("Churn",lambda x: int(x.eq("Yes").sum())),
        charges=("MonthlyCharges","sum"))
    dashboard["groups"] = records(groups)
    dashboard["settings"] = {k: settings[k] for k in ("selected_model","selected_threshold","test_customers","test_usage")}
    for i, customer in enumerate(dashboard["queue"], start=1):
        customer["customerID"] = f"DEMO-{i:04d}"
    for name, payload in [("dashboard",dashboard),("model",exported)]:
        (dest / f"{name}.json").write_text(json.dumps(payload,allow_nan=False,separators=(",",":")),encoding="utf8")
    figures = dest / "figures"
    figures.mkdir(exist_ok=True)
    for name in ["07_shap_summary.png", *[f"07_customer_{c['customerID']}.png" for c in dashboard["explanations"]["cases"]]]:
        shutil.copyfile(ROOT / "reports/figures" / name, figures / name)
    (dest / ".nojekyll").touch()


if __name__ == "__main__":
    main()
