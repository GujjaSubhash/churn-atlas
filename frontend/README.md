# Telco retention frontend

React + TypeScript + Vite. Run commands here after installing Node.js 24:

```powershell
npm.cmd ci
npm.cmd run build
npm.cmd test
```

The API must have generated model artifacts; see the root README. Playwright uses installed Edge and starts the API when port 8000 is available. To develop, run the API from the project root and `npm.cmd run dev` here. The Vite server proxies API calls; the built application is served directly by FastAPI.

`src/main.tsx` owns loading, errors, navigation, and the workspace shell. `views.tsx` renders historical analysis and exports the displayed queue. `score.tsx` submits validated account attributes. `types.ts` describes the API data. No training occurs in the browser. Manrope is bundled under the SIL Open Font License in `public/`.
