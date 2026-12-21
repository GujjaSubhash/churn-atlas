# Portfolio readiness

This report records the original ML and Streamlit clean build. The primary
interface is now React with FastAPI; see [framework upgrade verification](framework_upgrade.md)
for the newer dependency counts, API checks, browser tests, and screenshots.

The local project builds from the raw Kaggle CSV through SQLite, saved splits,
SQL features, model comparison, calibration, SHAP, simulated A/B analysis,
and the dashboard. Run instructions are in the root README.

## Evidence

- An isolated build started with source files and the raw CSV, with no existing
  processed data, fitted models, or reports. All four notebooks executed successfully.
- Artifact verification and all five dashboard views passed in that clean build.
- Five key tables match the existing project outputs. The rebuilt and saved final
  models have a maximum absolute prediction difference of 0.0 on the test cohort.
- Six regression tests pass, covering data integrity and decision-policy boundaries.
- The final dashboard smoke test passes scoring, unknown charges, empty filters,
  and comparison of the registered CSV payload with the displayed customers.
- Dependency compatibility check: all 125 installed packages are compatible.
- README links resolve locally; the model card, business recommendation, design
  system, and eight interview questions are included.

See [clean build evidence](clean_build_verification.json),
[artifact checks](verification.json), and [dashboard review](dashboard_review.md).

## Scope

The clean build used the existing pinned Windows/Python 3.12.10 environment;
it was not a fresh dependency installation. Browser layouts were reviewed at
desktop, tablet, and phone widths. Cross-browser certification and a full
screen-reader audit were not performed. The browser download save interaction
timed out, although the actual registered CSV payload is now tested.

This is a reproducible local portfolio project. GitHub publication and public
hosting are not part of the verified local deployment. Production use still
requires dated independent validation, confirmed feature availability before
churn, real campaign economics, an actual randomized retention experiment,
access control, and monitoring. The reported test metrics remain retrospective
and the A/B results remain explicitly simulated.
