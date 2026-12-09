# Customer retention: business recommendation

**Decision:** Use the churn model to design a measured retention pilot. Validate it on new customers before committing to a broad campaign. The analysis supports identifying likely churners; it does not establish which customers an offer will persuade to stay.

## Problem and evidence

IBM Telco's historical extract contains 7,043 customers, with 26.54% recorded churn. Descriptive churn is 42.71% for month-to-month contracts versus 2.83% for two-year contracts, and 47.44% in the first 12 months versus 9.51% after 48 months. These are full-extract associations, not measured effects of changing a contract or tenure.

The final calibrated Logistic Regression model uses a validation-selected threshold of 0.16, assuming a missed churner costs five relative units and a false alarm one. On 1,409 previously inspected test customers, ROC-AUC is 0.8443, recall 90.64%, and precision 44.14%. It flags 768 customers (54.5%): 339 recorded churners and 429 non-churners, while missing 35 churners. This is a high-recall policy with substantial outreach workload.

Calibration improves Brier score from 0.1653 to 0.1365, but does not improve test decision cost. Final cost is 604 assumed units versus XGBoost's 601; the paired 95% interval for the difference is [-40, 43]. There is no established cost winner.

## Drivers and proposed actions

SHAP identifies tenure, internet service, contract-risk status, spending, and contract type as leading contributors to model predictions. Correlated features share information; these explanations do not establish causes of churn.

- **Early-tenure customers:** Test onboarding check-ins and rapid resolution of service problems, motivated by the higher historical churn among newer customers.
- **Month-to-month customers:** Test optional, clearly priced renewal offers; measure both retention and the margin lost to incentives.
- **Service and spending concerns:** Investigate service-quality complaints and bill surprises before choosing an offer. Internet-service and spending importance motivate investigation, not an assumption that a specific intervention works.
- **Campaign operations:** Start with a capacity-limited randomized pilot. If capacity or costs require a different threshold, select it using validation data before evaluating new outcomes. Avoid treating all 768 historical flags as customers who need a discount.

## Estimated impact — explicitly simulated

The simulation assumes 90-day churn falls from 40% to 32%: an 8-percentage-point absolute reduction, or 20% relative reduction. Applying that assumed effect to 768 comparable customers would imply **61.44 fewer churns in expectation** (768 × 0.08). This is a scenario, not a forecast or observed retention benefit.

The seeded simulation allocated 384 records per arm and generated 44.79% control versus 31.77% treatment churn: a 13.02-point reduction, 95% interval 6.15–19.72 points, and two-sided p = 0.000206. These synthetic results do not validate the offer. Planning for the assumed 8-point effect requires 564 customers per arm at 80% power and 5% significance; the available simulation sample has approximately 63.8% planned power.

Under these assumptions, net incremental contribution would be 61.44 × contribution per retained customer minus total outreach and offer costs. Monetary ROI cannot be estimated without those inputs.

## Limits and next decision

The test cohort was inspected during development, so reported performance is retrospective. The historical snapshot has no validated prediction horizon; the simulation's 90 days are assumed. Confirm feature availability before churn, evaluate on fresh dated data, and predefine pilot eligibility, outcomes, costs, and analysis before randomization. A real experiment is required to estimate intervention impact.

**Evidence:** [SQL audit](phase_01_sql_audit.txt), [model card](model_card.md), [model comparison](final_model_comparison.csv), [SHAP importance](shap_feature_importance.csv), and [simulated experiment](simulated_ab_analysis.json).
