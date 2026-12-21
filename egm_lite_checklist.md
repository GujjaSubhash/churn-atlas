# Framework upgrade and Goldfish review

Baseline: `a4adad3` (clean working tree).

User authorization: upgrade frameworks, perform Goldfish review, and finish the project.

- [x] FastAPI serves verified model artifacts, dashboard data, validated predictions, and built frontend.
- [x] React + TypeScript + Vite provides overview, performance, SHAP, scoring, historical queue, and clearly simulated experiment views.
- [x] Preserve canonical SQL features, model, threshold, actual metrics, and retrospective limitations.
- [x] Responsive, keyboard-accessible interface with local Manrope font, loading/error/empty states, working filters and CSV export.
- [x] Test API boundaries, model parity, frontend interactions, production build, and legacy pipeline verification.
- [x] Update setup, architecture, framework choices, and verification documentation.
- [x] Independent fresh-context Goldfish review covers all changes against baseline, including new files; resolve material findings.

Scope: src/api.py, frontend/, tests/test_api.py, requirements.txt, README.md, DESIGN.md, reports/, .gitignore, this checklist.
Existing Streamlit dashboard remains an optional alternative. No model retraining or production deployment is implied by this framework upgrade.
