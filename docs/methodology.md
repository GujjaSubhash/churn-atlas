# Customer Churn Prediction

This project analyzes IBM Telco Customer Churn using SQL features, classification pipelines,
SHAP explanations, and an explicitly simulated retention experiment.

## Current final ML policy

The final artifact is `models/final_model.joblib`. Its model name, calibrated representation,
decision threshold, input fingerprints, and evaluation limitations are recorded in
[final_model.json](../reports/final_model.json). The [final comparison](../reports/final_model_comparison.csv)
is the current performance table. The [model card](../reports/model_card.md) explains selection,
results, assumptions, and limitations. Phase 5 and Phase 6 files preserve the earlier experiments.

The final model family remains Logistic Regression, selected by the original validation-cost
comparison. Raw and sigmoid-calibrated representations are compared using validation Brier
score. The contact threshold is then chosen by validation error cost, with false negatives
costing 5 relative units and false positives costing 1. Sigmoid calibration uses five
training folds with independently fitted preprocessing in each fold.

The test cohort has already been examined during development. Final test results are
retrospective checks, and fresh-data confirmation remains necessary.
The cost-difference interval uses paired resampling with fitted models and thresholds fixed.

After the Phase 2 split and Phase 3 features exist, regenerate the ML work in this order.

```powershell
.\.venv\Scripts\python.exe -m src.train --baseline
.\.venv\Scripts\python.exe -m src.tune
.\.venv\Scripts\python.exe -m src.calibrate
.\.venv\Scripts\python.exe -m src.explain
.\.venv\Scripts\python.exe -m src.ab_test
```

To refresh all saved notebook outputs, execute `02_modeling.ipynb`, then
`03_explainability.ipynb`, then `04_ab_test.ipynb`. The modeling notebook includes
the final calibration stage. The explanation notebook verifies that calibrated SHAP
contributions reconstruct the final probabilities. The simulation and dashboard load
the same final policy.

## Run the audit

Use Python 3.12 and uv. The dependency versions in `requirements.txt` were resolved on Windows. Download `WA_Fn-UseC_-Telco-Customer-Churn.csv` from [Kaggle](https://www.kaggle.com/datasets/blastchar/telco-customer-churn) to `data/raw/`. Run these commands from the project root in PowerShell.

```powershell
uv venv --python 3.12
uv pip sync requirements.txt
.\.venv\Scripts\python.exe src/data_prep.py
.\.venv\Scripts\python.exe -m src.audit
```

See [the recorded SQL audit](../reports/phase_01_sql_audit.txt) for row counts, missing charges, and churn rates by segment.

The raw CSV and generated database are ignored by Git. Blank total charges remain SQL NULL. Later phases will use a random seed of 42 for stochastic steps and fit preprocessing on training data.

## Explore the training data

Open the [executed EDA notebook](../notebooks/01_eda.ipynb) for six figures and five findings. The notebook saves the stratified 80/20 assignment by customer ID in `data/processed/customer_split.csv`. Reuse those IDs in modeling. The Phase 1 SQL audit describes the whole extract, and the EDA describes only the training customers.

To reproduce the notebook and the [PNG figures](../reports/figures/), run the command below from the project root. Kaleido uses a locally installed Chrome, Chromium, or Edge browser for PNG export. The saved notebook already contains the rendered figures.

```powershell
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace notebooks/01_eda.ipynb --ExecutePreprocessor.timeout=120
```

## Build SQL features

Run the feature export from the project root after the EDA notebook has saved the split.

```powershell
.\.venv\Scripts\python.exe -m src.features
```

The [SQL query](../sql/02_customer_features.sql) produces one row per customer.
The [exporter](../src/features.py) writes `data/processed/customer_features.csv` with the original
columns, six engineered features, and the saved split. During modeling, select predictors
after removing `customerID`, `split`, and the target `Churn`.

| Feature | Definition and reason |
| --- | --- |
| `tenure_bucket` | Fixed ranges of 0–12, 13–24, 25–48, and 49+ months allow different churn patterns across stages of a customer's relationship. |
| `num_subscribed_services` | Count of nine service indicators. This summarizes how many services a customer uses and may capture switching effort or bundle complexity. |
| `avg_monthly_spend` | Total charges divided by tenure estimates historical monthly billing. It provides context for the current monthly charge. |
| `monthly_to_average_ratio` | Current monthly charge divided by estimated historical monthly billing. Values above 1 indicate a current charge above the historical average. This may reflect plan changes, discounts, or billing timing. |
| `has_support_services` | 1 when tech support or online security is subscribed. This summarizes access to those two services. |
| `contract_risk` | 1 for month-to-month contracts. This represents the contract group with higher observed training churn. |

The service count includes phone, multiple lines, internet access, online security, online backup,
device protection, tech support, streaming TV, and streaming movies. Extra phone lines count
as one additional service. “No internet service” and “No phone service” contribute zero.
The support flag uses tech support and online security as its explicit definition.

Zero tenure and missing total charges leave the historical average and ratio missing.
A zero historical average also leaves the ratio missing. Training-fitted imputation will
handle these values in Phase 4.

These formulas are deterministic and use only each customer's attributes, so they can be applied
to both saved partitions without fitting population statistics. Their predictive value will
be evaluated during modeling. The snapshot has no dated feature history, so the availability
of these attributes before a future churn event remains an assumption.

## Prepare model inputs

The [modeling notebook](../notebooks/02_modeling.ipynb) demonstrates the Phase 4 pipeline.
Run the same preprocessing from the project root with

```powershell
.\.venv\Scripts\python.exe -m src.train
```

The loader checks the feature export against the saved customer assignments and returns
raw train/test predictors and binary targets. Nine numeric columns receive median
imputation and standard scaling. Sixteen categorical columns receive most-frequent
imputation and one-hot encoding. Unknown categories become all-zero indicator groups.
The dense output is practical for this dataset's small number of categories.

The demonstration fits preprocessing on training rows and transforms test rows with the
learned parameters. The Phase 5 classifier is appended to a fresh pipeline and
cross-validation receives raw training rows. That lets every fold learn its own
imputation, scaling, and category vocabulary.

## Evaluate the baseline

Run five-fold stratified cross-validation and the saved test evaluation with

```powershell
.\.venv\Scripts\python.exe -m src.train --baseline
```

The executed modeling notebook also runs this evaluation and displays confusion matrices.
Logistic Regression uses balanced class weights, C = 1.0, and a fixed threshold of 0.5.
The solver allows up to 2,000 iterations. Each CV fold fits its preprocessing and class
weights from that fold's training customers. Final fitting uses all training customers.

The original baseline pipeline is saved to `models/logistic_regression.joblib`.
The [metric summary](../reports/baseline_metrics.csv) contains CV means, sample standard
deviations across folds, and test scores. [Per-fold results](../reports/baseline_cv_folds.csv)
and [evaluation details](../reports/baseline_evaluation.json) contain the confusion counts.
The pooled CV confusion matrix counts each training customer once using its held-out fold prediction.

Class weighting can improve attention to churners while increasing false alarms.
The fitted scores require calibration assessment before use as absolute risk estimates.
Phase 6 tunes model parameters and decision thresholds within the original training cohort.

## Tune XGBoost and choose a decision threshold

Run Phase 6 from the project root with

```powershell
.\.venv\Scripts\python.exe -m src.tune
```

The modeling notebook executes the same [tuning code](../src/tune.py) and includes a
cost curve and sensitivity analysis. The original training cohort is split into
80% development customers and 20% threshold-validation customers, stratified with seed 42.
RandomizedSearchCV evaluates 24 XGBoost configurations with five development folds,
using ROC-AUC. Positive-class weight is searched over 1, 2, and 3.

Both models receive thresholds chosen on the same validation customers. The assumed
cost is 5 units per missed churner plus 1 unit per false alarm. Correct predictions
have zero error cost. Thresholds are selected from a 0.01 grid plus an option to
flag nobody. Equal-cost thresholds favor fewer contacts and then the higher threshold.
Model selection uses validation cost, with model ties favoring Logistic Regression.

After fixing the configuration, model, and thresholds, both pipelines are refitted
on all original training customers. The [test comparison](../reports/model_comparison.csv)
reports ROC-AUC, precision, recall, F1, confusion counts, and assumed cost at the default
and selected thresholds. The [search results](../reports/xgboost_search.csv),
[validation results](../reports/model_validation.csv), and
[threshold curves](../reports/threshold_validation.csv) preserve the selection evidence.

The [Phase 6 evaluation metadata](../reports/xgboost_evaluation.json) records that experiment's
model, threshold, search parameters, and cost assumptions. The current policy is in
`reports/final_model.json` after the calibration stage.
Pipelines are saved to `models/logistic_regression.joblib` and `models/xgboost.joblib`.
Use the selected threshold explicitly when converting its positive-class scores to predictions.
The notebook also explores 2-to-1 and 10-to-1 cost assumptions on validation scores.

The validation minimum is optimistic because it determines the policy. Refitting
can shift scores, and the cost assumptions require business confirmation. These error
costs do not establish retention revenue or treatment effects. Phase 6's search CV
uses a smaller cohort than Phase 5's baseline CV, so the common test set provides
the direct final comparison.

## Explain the selected model

The [executed explainability notebook](../notebooks/03_explainability.ipynb) contains
a SHAP summary, grouped feature importance, three customer waterfalls, and business
interpretations. It explains the final model, using all training customers as the reference group.

```powershell
.\.venv\Scripts\python.exe -m src.explain
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace notebooks/03_explainability.ipynb --ExecutePreprocessor.timeout=180
```

The [explanation code](../src/explain.py) uses SHAP LinearExplainer with an independent
background. Contributions are in log-odds and reconstruct the saved pipeline's
probabilities for every test customer. For sigmoid-calibrated Logistic Regression,
the raw margin is scaled and shifted before attribution, giving contributions in final
calibrated log-odds. The reference is the expected calibrated log-odds.
Categorical contributions are summed per original field before computing mean
absolute importance. Correlated and derived predictors can share information,
so individual contributions depend on the fitted model and feature representation.
SHAP describes model behavior and does not establish the effect of changing a service.

The [importance table](../reports/shap_feature_importance.csv),
[customer contributions](../reports/customer_explanations.csv), and
[explanation metadata](../reports/shap_explanations.json) contain the actual computed results.
Cases were selected by highest, nearest-threshold, and lowest scores.
Observed outcomes are used only as explanatory context.

## Analyze a simulated retention experiment

The [A/B notebook](../notebooks/04_ab_test.ipynb) and [simulation code](../src/ab_test.py)
use historical test records flagged at the selected model threshold.
Seed 42 controls random allocation and generated outcomes through separate random streams.

```powershell
.\.venv\Scripts\python.exe -m src.ab_test
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace notebooks/04_ab_test.ipynb --ExecutePreprocessor.timeout=180
```

This experiment is simulated. Assumptions are 90-day follow-up, 40% control churn,
and a 20% relative reduction to 32% treatment churn. Outcomes are independent
Bernoulli draws with a constant probability within each arm.
Historical churn labels are excluded from the simulated outcomes.

The analysis reports a two-sided pooled two-proportion z-test, a Newcombe 95%
interval for treatment minus control, observed absolute and relative effects,
and approximate sample sizes for 80% power at alpha = 0.05.
The notebook includes sensitivity to assumed relative reductions of 10%, 20%, and 30%.

See the [arm results](../reports/simulated_ab_arms.csv),
[analysis and assumptions](../reports/simulated_ab_analysis.json), and
[power calculations](../reports/simulated_ab_power.csv).
Customer assignments and generated outcomes are saved in
`data/processed/simulated_experiment.csv`. Every figure is labeled as simulated.
The treatment effect is imposed by the data-generating assumptions. Actual retention
impact would require a prospective experiment among eligible active customers.

## Run the dashboard

From the project root, start the [Streamlit app](../app/streamlit_app.py) with

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py --server.address=127.0.0.1 --server.port=8501
```

Open [the local dashboard](http://127.0.0.1:8501). Its five views cover historical churn
by segment, the saved test metrics, SHAP drivers and customer examples, a customer
prediction form, and a sortable list of flagged test customers with a CSV download.

The prediction form applies the same SQL feature query used during training before
calling the saved pipeline. Unknown total charges pass through its learned imputation.
Phone and internet availability determine which optional services can be recorded.
The selected model and threshold are read from `reports/final_model.json`.

Segments describe the full historical dataset. Performance and the review list use
the held-out test customers. The review list is a historical demonstration. Live
retention work would require eligible active customers with current features.
The app uses locally bundled Manrope typography, a dark navigation sidebar, a light
canvas, and coordinated teal charts. Layouts adapt to desktop, tablet, and phone
widths. See [the design system](../DESIGN.md) for styling and font-license details.

Run the functional dashboard checks from the project root:

```powershell
.\.venv\Scripts\python.exe -m app.smoke_test
```

These checks cover all five views, customer scoring, unknown total charges, and
empty filters. They do not replace browser layout or download checks.
