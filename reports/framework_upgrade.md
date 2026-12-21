# React and FastAPI verification

The primary dashboard now uses React 19, TypeScript 7, Vite 8, and FastAPI.
Exact dependencies are pinned in the Python requirements and npm lockfile.
The original Streamlit application remains available as an alternative.

## Architecture and invariants

- FastAPI loads the canonical saved pipeline once at startup. SHA-256 checks
  protect against mixing the model with different features or split artifacts.
- Account inputs use a Pydantic schema that rejects target fields, unknown
  categories, non-finite charges, invalid tenure, and contradictory services.
- Online scoring runs the same SQL query as offline feature engineering and
  then calls the fitted pipeline. It does not fit or recalibrate anything.
- React presents actual saved results. Historical populations, retrospective
  metrics, SHAP associations, and simulated experiment results are labeled.
- The production frontend and API use one local origin. Vite proxies API
  calls during development. Restart the API after regenerating artifacts.

## Executed checks

On Windows, Python 3.12, Node.js 24, and installed Microsoft Edge:

- `python -m unittest discover -s tests -v`: 15 tests passed, including nine
  API tests and six existing data/model regression tests.
- `python -m src.verify`: all nine artifact/model verification checks passed.
- `python -m app.smoke_test`: all five optional Streamlit pages passed,
  including unknown charges, empty filters, and CSV payload comparison.
- `uv pip check`: all 132 installed Python packages compatible.
- `npm run build`: TypeScript checks and production bundling passed.
- `npm test`: seven Edge browser tests passed from a cold start. Coverage includes overview
  filtering against actual data, evidence views and loaded SHAP images,
  scoring parity for the default example, unavailable services, missing
  charges, clearing stale results, exact downloaded CSV row IDs, empty queue,
  API-error recovery, local font loading, keyboard skip-link entry, and near-threshold precision.
- Browser screenshots captured at 1440px desktop and 390px mobile widths.
  Screenshots were visually inspected; the mobile page has no document overflow.

The default example score is 65.5%, obtained through the actual inference API.
The review queue contains 768 historical test customers at the unchanged 16%
threshold. The React CSV download was read from disk and matched to displayed
customer IDs; unlike the earlier Streamlit browser attempt, this download
interaction completed successfully.

## Review and limits

An independent Goldfish review found four issues. The test server now resolves
the application from the repository root. Startup rejects missing or inconsistent
policy rows. Billing fields reject booleans. Near-threshold scores show extra
precision so that 15.9753% stays visibly below 16%. This upgrade does not change the trained model or its reported metrics.

## Release verification · 21 December 2026

An isolated copy of the tracked source and the raw IBM CSV rebuilt SQLite,
features, all four notebooks, models and analysis reports using the existing
Python 3.12 environment. All nine pipeline checks passed. Every one of the
1,409 test scores matched the original exactly. The feature, split, model
comparison and calibration tables matched. The SHAP importance, customer
explanations, simulated arm counts and simulation summary were byte-identical.

A separate fresh environment installed all 132 pinned Python packages.
It passed the 15 regression tests and Streamlit smoke checks on the original
outputs. The isolated frontend installed with `npm ci` and built successfully.
All seven Edge tests passed against a separate FastAPI process on port 8126
using the fresh environment and rebuilt outputs.

This is a local portfolio application, without authentication or public hosting.
The API defaults to loopback in all documented commands. Do not interpret local
verification as production certification. No new dated test cohort or real
retention experiment exists. Cross-browser and full screen-reader audits remain
outside this verification scope.
