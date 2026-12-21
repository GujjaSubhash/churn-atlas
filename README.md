# Churn Atlas · Telecom customer churn prediction and retention analysis

A reproducible data-science portfolio project by **GujjaSubhash** using IBM Telco Customer Churn. The workflow turns raw customer records into SQL features, validated churn scores, model explanations, and an interactive dashboard. An explicitly simulated retention experiment demonstrates statistical testing and power planning.

**Python · SQLite · scikit-learn · XGBoost · SHAP · statsmodels · React · TypeScript · Vite · FastAPI**

![React dashboard: historical customer overview](reports/figures/dashboard_overview.png)

## Business problem

Which customers should a retention team review when missing a churner costs more than an unnecessary contact? This project chooses a validation-based policy under an assumed 5:1 error-cost ratio. Risk prediction and intervention impact are different questions: a high score does not establish that an offer will persuade a customer to stay.

## Actual results

The saved split contains **5,634 training** and **1,409 test customers**. These test results are **retrospective**: the cohort was inspected during development, including the calibration diagnosis. Independent confirmation remains necessary.

| Model and policy | Threshold | ROC-AUC | Precision | Recall | F1 | Brier ↓ | Assumed cost ↓ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Weighted Logistic Regression, default | 0.50 | 0.8443 | 0.5121 | 0.7914 | 0.6218 | 0.1653 | 672 |
| Weighted Logistic Regression, validation cost | 0.33 | 0.8443 | 0.4396 | 0.9144 | 0.5938 | 0.1653 | 596 |
| **Calibrated Logistic Regression, final policy** | **0.16** | **0.8443** | **0.4414** | **0.9064** | **0.5937** | **0.1365** | **604** |
| XGBoost, validation cost | 0.20 | 0.8482 | 0.4800 | 0.8663 | 0.6177 | 0.1348 | 601 |

The original validation-cost comparison selected Logistic Regression. Calibration was selected by validation Brier score and its threshold by validation cost. Calibration improves probability accuracy, not ranking or test decision cost. The final policy finds 339 churners, misses 35, and generates 429 false alarms. Its cost minus XGBoost cost is 3 units, with paired bootstrap 95% interval [-40, 43]; there is no established cost winner.

Original baseline five-fold training ROC-AUC: **0.8460 ± 0.0128** (mean ± sample standard deviation across folds, not a confidence interval).

See the [full comparison](reports/final_model_comparison.csv), [model card](reports/model_card.md), and [business recommendation](reports/business_recommendation.md).

## Dataset scope

The dashboard uses IBM Telco data and supports scoring one account at a time.
It does not accept other companies’ uploads. A new company would need a defined
churn outcome, compatible features and a model validated on its own history.

## Run locally

The tested environment is **Windows with Python 3.12 and Node.js 24**. Dependencies are pinned in `requirements.txt` and `frontend/package-lock.json`; other operating systems have not been certified. Allow several minutes for 120 XGBoost search fits and notebook figures. Chrome, Chromium, or Edge is needed for Plotly PNG export. Browser tests use installed Microsoft Edge.

1. Obtain the CSV from [Kaggle: blastchar/telco-customer-churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn).
2. Save it as `data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv`.
3. Open PowerShell in the project root and run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.pipeline
Set-Location frontend
npm.cmd ci
npm.cmd run build
Set-Location ..
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Open [the dashboard](http://127.0.0.1:8000). If the environment, built frontend, and analysis outputs already exist, only the last command is needed. API documentation is at [localhost:8000/docs](http://127.0.0.1:8000/docs). Alternative Python setup: `uv venv --python 3.12`, then `uv pip sync requirements.txt`.

For frontend development, leave the API running and use `npm.cmd run dev` inside `frontend/` in another terminal. Vite proxies `/api` to port 8000. After editing the frontend, rebuild it for the single-server launch. Restart the API after rebuilding analysis artifacts; startup verifies fingerprints and caches the loaded model and dashboard data.

The original Streamlit dashboard remains available: `.\.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8501`.

The build command loads SQLite, records the SQL audit, executes EDA and the saved split, exports SQL features, executes modeling/calibration, generates SHAP figures, executes the simulated experiment, and verifies the artifacts. Notebook kernels use the same interpreter as the build command. Existing split IDs must match the deterministic split; mismatches fail instead of silently changing the experiment.

Raw data, models, local runtimes, and processed customer files are ignored by Git. Download the source dataset separately and follow its source usage terms. Load only trusted joblib models: those files can execute Python code.

## Verify the project

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m src.verify
.\.venv\Scripts\python.exe -m app.smoke_test
Set-Location frontend
npm.cmd run build
npm.cmd test
Set-Location ..
```

Regression tests cover transactional import, invalid scores, threshold equality, the contact-nobody policy, zero-tenure SQL features, split mismatch rejection, API validation, artifact mismatch, unavailable outputs, and online/offline prediction parity. Artifact verification checks fingerprints, split separation, training-only medians, reproduced metrics, SQL inference parity, SHAP reconstruction, simulation policy, and notebook execution. Browser tests cover six React views, scoring, filters, downloads, recovery, keyboard entry, and mobile layout. The test runner starts the local API if it is not already running; build the frontend first. See [framework verification](reports/framework_upgrade.md), [original clean-build evidence](reports/project_readiness.md), and [original Streamlit review](reports/dashboard_review.md).

## Application architecture

The React interface handles navigation, filtering, presentation, and CSV export. FastAPI validates account inputs and calls the same SQL feature query used for training. The saved scikit-learn pipeline performs preprocessing and inference; the API never fits a model. Static frontend assets and API routes share one local origin, so the normal launch needs one server.

```text
CSV → SQLite → shared SQL features → sklearn pipeline → saved model + analysis reports
                                   ↑                         ↓
React scoring form → FastAPI validation → SQL features → prediction
React evidence views ← FastAPI ← saved evaluation / SHAP / simulation reports
```

[React](https://react.dev/) provides reusable UI components and explicit state. [Vite](https://vite.dev/guide/) builds the TypeScript frontend, while [FastAPI](https://fastapi.tiangolo.com/tutorial/static-files/) serves its assets alongside validated inference endpoints. These tools improve interface control and API testability; they do not improve model accuracy. Semantic HTML and CSS render the simple charts without an additional chart framework.

## Approach and interview rationale

1. **SQL preparation:** strict storage preserves blank total charges as NULL. Transactional replacement protects the previous dataset if an import fails.
2. **Split before fitting:** stratified 80/20 customer IDs are saved before training EDA. Imputation, scaling, encoding, and classification remain inside Pipelines, including each CV fold.
3. **Shared SQL features:** tenure groups, service counts, historical average spend, current-to-average spending ratio, support flag, and contract flag. The scoring form executes the identical query.
4. **Model comparison:** weighted Logistic Regression with five-fold CV; 24 XGBoost configurations with five development folds. Selection uses validation customers inside training, with seed 42.
5. **Calibration:** sigmoid calibration uses out-of-fold training margins. Validation Brier score selects the representation; final fitting uses all training customers without fitting on test data.
6. **Explainability:** SHAP contributions reconstruct calibrated probabilities. Global importance and three customer cases translate the model into business language.
7. **Experiment analysis:** simulated outcomes illustrate a two-proportion z-test, Newcombe interval, effect sizes, and power planning.

Read [implementation details](docs/methodology.md) and [eight interview questions with sample answers](reports/interview_preparation.md).

## Project visuals

![Calibration comparison](reports/figures/06b_calibration_reliability.png)

![Leading churn-score drivers](reports/figures/07_shap_feature_importance.png)

The overview screenshot comes from the built React application. The calibration and SHAP images are generated analysis figures. The dashboard contains segment charts, model evidence, SHAP cases, a scoring form, an exportable customer queue, and a clearly labeled simulated experiment. Its [design system](DESIGN.md) uses locally bundled Manrope typography under the included SIL Open Font License. [Mobile scoring screenshot](reports/figures/dashboard_mobile.png).

## Simulated A/B result

The assumed 90-day control risk is 40%; treatment risk is 32% (20% relative reduction). Synthetic outcomes for 384 records per arm produce 44.79% control versus 31.77% treatment churn: a 13.02-point reduction, 95% interval 6.15–19.72 points, p = 0.000206. This is not evidence about a real offer. Planning for the assumed eight-point effect requires approximately 564 customers per arm for 80% power at a two-sided 5% significance level.

## Repository map

```text
data/raw/               Source CSV (download separately)
data/processed/         SQLite, split IDs, features, simulated records
sql/                    Data audit and reusable feature query
notebooks/              Executed EDA, modeling, SHAP, and A/B analysis
src/                    Data, features, training, evaluation, build, verification, FastAPI
models/                 Generated fitted pipelines (not committed)
frontend/               React/TypeScript UI, Vite build, Playwright browser tests
app/                    Optional Streamlit dashboard, styles, smoke tests, font license
tests/                  Focused regression tests
reports/                Results, figures, model card, recommendations, interview guide
docs/methodology.md     Detailed implementation walkthrough
```

## Limitations and future improvements

- Historical snapshot with no dated feature history or validated future prediction horizon. Confirm that deployed features exist before churn.
- Test reuse makes the final evidence retrospective. Freeze the procedure and evaluate once on a new dated cohort.
- Assumed costs and simulated effects are not revenue forecasts. Run a randomized pilot with actual offer costs, capacity, margin, and follow-up.
- SHAP is descriptive; correlated and derived predictors share information.
- Add subgroup and calibration audits before operations, then drift monitoring and treatment-response modeling when real randomized data exist.
- This is a locally runnable portfolio project, not an authenticated, monitored production service. Hosting and ongoing operations are separate work.
