# Churn Atlas

Churn Atlas ranks telecom accounts for retention review and shows how the choice of score threshold affects the team's workload. It uses 7,043 historical accounts from the IBM Telco Customer Churn dataset.

At a **16% review threshold**, the model flagged **768 of 1,409** test accounts. It identified **339 of the 374 customers who left**. The other **429 flagged customers stayed**. A team using this policy would review just over half its accounts to find 90.6% of departures.

[Open live dashboard](https://churn-atlas.opentoad4096.chatgpt.site) · [Business recommendation](reports/business_recommendation.md) · [Model card](reports/model_card.md) · [Run locally](#run-locally) · [Mobile preview](reports/figures/dashboard_mobile.png)

![Churn Atlas dashboard showing churn rates by contract type and each segment's share of departures](reports/figures/dashboard_overview.png)

## Where customers left

Month-to-month customers accounted for **55.0% of accounts** and **88.6% of departures**. The distinction matters when deciding where to start a retention pilot.

| Contract | Customers | Departures | Churn rate |
|---|---:|---:|---:|
| Month-to-month | 3,875 | 1,655 | 42.7% |
| One year | 1,473 | 166 | 11.3% |
| Two year | 1,695 | 48 | 2.8% |

These differences suggest a group to investigate. Customers who choose longer contracts may already be more inclined to stay. A randomized trial would help test whether a contract offer changes their behavior.

## How the model was selected

The analysis assumes that missing a departure costs five times as much as reviewing an account that stays. The validation set favored logistic regression under that assumption. Sigmoid calibration improved the probability estimates, and the calibrated model reached its lowest validation cost at 16%.

| Model | Threshold | ROC-AUC | Precision | Recall | F1 | Brier score | Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Weighted logistic regression | 50% | 0.8443 | 51.2% | 79.1% | 0.6218 | 0.1653 | 672 |
| Weighted logistic regression | 33% | 0.8443 | 44.0% | 91.4% | 0.5938 | 0.1653 | 596 |
| **Calibrated logistic regression** | **16%** | **0.8443** | **44.1%** | **90.6%** | **0.5937** | **0.1365** | **604** |
| XGBoost | 20% | 0.8482 | 48.0% | 86.6% | 0.6177 | 0.1348 | 601 |

Lower Brier scores indicate more accurate probabilities. Cost is measured in relative units. The selected model missed 35 departures and raised 429 false alarms, giving `5 × 35 + 429 = 604`.

XGBoost cost three units less on the test set. The paired bootstrap 95% interval for the difference was −40 to +43 units, so the comparison gives no clear cost winner. The test cohort was inspected during development. Treat these results as retrospective until the policy is evaluated on a new, dated cohort.

[Full comparison](reports/final_model_comparison.csv) · [Calibration plot](reports/figures/06b_calibration_reliability.png) · [SHAP feature importance](reports/figures/07_shap_feature_importance.png)

## Reproduce the analysis

| Stage | Implementation |
|---|---|
| [Data exploration](notebooks/01_eda.ipynb) | SQLite preserves missing charges as NULL. A stratified split reserves 1,409 test accounts and leaves 5,634 for training. |
| [Feature engineering](sql/02_customer_features.sql) | Training and single-account scoring share the same SQL for tenure groups, service counts, spending ratios and support flags. |
| [Model comparison](notebooks/02_modeling.ipynb) | Scikit-learn pipelines fit preprocessing within each fold. The search compares 24 XGBoost configurations across five folds. The split and search use seed 42. |
| [Explanations](notebooks/03_explainability.ipynb) | SHAP contributions reconstruct the calibrated scores. Three examples cover the highest score, the lowest score and the account closest to the threshold. |
| [Simulated experiment](notebooks/04_ab_test.ipynb) | A two-proportion test, confidence interval and power calculation illustrate how to evaluate an offer. |

The dataset contains no real treatment outcomes. The simulation assumes 90-day churn of 40% in control and 32% with an offer. With 384 accounts per group, the simulated reduction was 13.02 percentage points (95% CI 6.15–19.72, p = 0.000206). Planning for the assumed eight-point effect requires about **564 accounts per group** for 80% power at a two-sided 5% significance level. The simulation cannot establish the impact of a real offer.

## Hosted demo

The [public dashboard](https://churn-atlas.opentoad4096.chatgpt.site) runs in the browser. Start with the prefilled account under **Score a customer**, then change the contract and compare the scores. The difference describes model behavior. It cannot establish the effect of an offer.

The demo uses grouped historical data and replaces review queue IDs with demo identifiers. Account details entered in the form stay in the browser. The [exporter](src/export_demo.py) checks every browser score against the fitted Python pipeline before packaging the site. The local version below uses FastAPI and SQLite.

## Run locally

Tested on Windows with Python 3.12 and Node.js 24. Plotly needs Chrome, Chromium or Edge to export notebook figures. The browser tests use Microsoft Edge.

```powershell
git clone https://github.com/GujjaSubhash/churn-atlas.git
Set-Location churn-atlas
```

Download [IBM Telco Customer Churn from Kaggle](https://www.kaggle.com/datasets/blastchar/telco-customer-churn) and save the extracted file as `data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv`. The raw CSV, processed records and fitted models are excluded from Git.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.pipeline
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Open the [dashboard](http://127.0.0.1:8000) or [API documentation](http://127.0.0.1:8000/docs). The first build executes four notebooks and 120 tuning fits. On later visits, run only the Uvicorn command. Restart the server after regenerating the model.

The [React interface](frontend/) supports segment filters, individual scoring and CSV export of the displayed review queue. [FastAPI](src/api.py) validates account details and loads the fitted pipeline. The scoring form expects the IBM schema. Other companies would need their own churn definition, historical data and validation before using the model.

## Live monitoring

[GitHub Actions](https://github.com/GujjaSubhash/churn-atlas/actions/workflows/demo-health.yml) checks the public dashboard daily in a signed-out browser. The [automated log](reports/demo-health.csv) records the first completed probe each UTC day, including its duration and run link. A successful check covers the example score, charts, filters, mobile layout and CSV export. It does not measure continuous uptime.

## Verification

Run these commands from the repository root after the build.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.verify
npm.cmd --prefix frontend test
```

The [release checks](reports/framework_upgrade.md) reproduced all 1,409 test scores exactly. They also cover SQL feature parity, calibration, SHAP reconstruction, API validation and browser interactions. The [methodology](docs/methodology.md) describes the individual pipeline stages.
