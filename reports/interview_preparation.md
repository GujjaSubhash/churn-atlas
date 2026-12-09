# Eight interview questions and sample answers

## 1. What problem did you solve, and how would you measure business success?

I built a reproducible workflow that identifies customers associated with higher historical churn risk. It combines SQLite features, classification, calibrated probabilities, SHAP explanations, a simulated experiment, and a dashboard. Model recall measures coverage of churners, but business success would be incremental retained contribution after outreach and incentive costs, measured in a real randomized trial. A risk score alone does not tell us who will respond to an offer.

## 2. How did you prevent data leakage?

I saved a stratified 80/20 split by customer ID before fitting transformations. EDA used training customers. Imputation, scaling, encoding, and classification are inside a Pipeline, so each CV fold learns its own preprocessing. SQL features are deterministic row-level calculations. Model tuning, calibration selection, and threshold choice use training subdivisions. I also disclose that I inspected the test cohort during development and calibration diagnosis: final results are retrospective and need fresh-data confirmation.

## 3. Why engineer features in SQL?

SQL makes the feature definitions explicit, reviewable, and reusable. I created tenure groups, service counts, historical average spending, a current-to-average spending ratio, support-service flags, and a contract flag. The prediction form executes the same SQL as the offline export, and verification compares the two paths. Zero tenure and missing charges produce NULL rather than fabricated zeros; the training-fitted imputer handles them.

## 4. Why did you choose Logistic Regression when XGBoost has a higher ROC-AUC?

The original validation-cost comparison selected Logistic Regression under an assumed 5:1 missed-churner-to-false-alarm cost. I retained that model family and selected sigmoid calibration using validation Brier score. On the previously inspected test cohort, XGBoost has AUC 0.8482 versus 0.8443, and costs 601 versus the final policy's 604 units. The paired cost-difference interval [-40, 43] includes zero, so I do not claim that Logistic Regression is the true business winner. It is the recorded validation-selected policy.

## 5. How did you handle imbalance, and why calibrate?

The weighted baseline gives more influence to the minority churn class. XGBoost searches positive-class weights along with other hyperparameters. I did not add synthetic oversampling because it was unnecessary to demonstrate effective imbalance handling. Weighted Logistic Regression overestimated absolute risk: mean test score was 41.08% against 26.54% observed churn. Sigmoid calibration fitted to out-of-fold training margins reduced Brier score from 0.1653 to 0.1365. It preserved ranking but improved probability accuracy.

## 6. How did you choose the 0.16 threshold?

I minimized 5 × false negatives + false positives on validation customers, searching a fixed 0.01 grid and an explicit contact-nobody option. Equal-cost choices favor fewer contacts. I applied the selected threshold after refitting on all training customers. The final test policy finds 339 of 374 churners, with 429 false alarms and 35 misses. That is 90.64% recall and 44.14% precision. The costs are assumptions; real capacity, offer costs, customer margin, and treatment response could justify a different policy.

## 7. What does SHAP tell you, and what does it not tell you?

SHAP attributes the model's output relative to a training-data background. Tenure, internet service, contract status, and spending are influential. For the sigmoid-calibrated linear model, I scale the raw coefficients and shift the intercept to express contributions in calibrated log-odds, then check that their sum reconstructs the probabilities. Correlated and derived features share information. The explanations describe the model; they do not prove that changing a service or contract causes lower churn.

## 8. Is your A/B test evidence that retention offers work?

No. The experiment is explicitly simulated, with independent outcomes assuming 40% control churn and 32% treatment churn over an assumed 90-day horizon. The generated p-value describes that artificial sample, not a real intervention. Power planning for the assumed eight-point effect requires roughly 564 customers per arm at 80% power and 5% two-sided significance. A real follow-up would predefine eligibility, randomize eligible active customers, analyze intention-to-treat outcomes, account for missing follow-up, and evaluate incremental contribution. Future work includes dated independent validation, subgroup checks, and learning treatment response once randomized data exist.
