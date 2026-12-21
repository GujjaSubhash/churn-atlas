# Churn Atlas frontend

React + TypeScript + Vite. Run commands here after installing Node.js 24:

```powershell
npm.cmd ci
npm.cmd run build
npm.cmd test
```

The API must have generated model artifacts; see the root README. Playwright uses installed Edge and starts the API when port 8000 is available. To develop, run the API from the project root and `npm.cmd run dev` here. The Vite server proxies API calls; the built application is served directly by FastAPI.

`src/main.tsx` owns loading, errors, navigation, and the workspace shell. `views.tsx` renders historical analysis and exports the displayed queue. `score.tsx` submits validated account attributes. `types.ts` describes the API data. No training occurs in the browser. Manrope is bundled under the SIL Open Font License in `public/`.

## Static demo

From the repository root, after running the analysis pipeline with the IBM dataset, run the following commands with Node.js 24 and the project Python environment.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build:pages
.\.venv\Scripts\python.exe -m src.export_demo
```

Publish only `frontend/dist-pages/` after both build and export succeed. This directory contains public model coefficients, grouped outcomes, historical queue details under demo IDs and the same SHAP examples as the repository. Rebuild and republish when the model changes. The hosted copy is independent of GitHub pushes.

Run the signed-out browser check with Microsoft Edge installed.

```powershell
node frontend/check-demo.mjs https://churn-atlas.opentoad4096.chatgpt.site
```
