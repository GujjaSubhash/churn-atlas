# Final model card

The final model is Calibrated Logistic Regression, with review threshold 0.16.
Its canonical artifact is models/final_model.joblib and its policy is reports/final_model.json.

## Data and selection

The saved stratified split contains 5,634 training customers and 1,409 test customers.
Inside training, 4,507 development customers fit candidate models and
1,127 validation customers select calibration and the threshold.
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
| ROC-AUC | 0.8443 |
| Average precision | 0.6660 |
| Precision | 0.4414 |
| Recall | 0.9064 |
| F1 | 0.5937 |
| Brier score | 0.1365 |
| Log loss | 0.4158 |
| Missed churners | 35 |
| False alarms | 429 |
| Assumed error cost | 604 |

Mean predicted probability is 26.42%, compared with
26.54% observed churn. The calibration-reliability
table also compares these quantities within probability bins.

Final-model cost minus XGBoost cost is 3 units.
The paired 95% bootstrap interval is [-40, 43] units.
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
