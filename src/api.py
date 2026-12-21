"""Local inference API. Run with: python -m uvicorn src.api:app --host 127.0.0.1."""

from contextlib import asynccontextmanager
import hashlib
import json
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import joblib
import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.data_prep import ROOT
from src.features import engineer_customer
from src.train import PREDICTOR_COLUMNS

YesNo = Literal["Yes", "No"]
Addon = Literal["Yes", "No", "No internet service"]


class Customer(BaseModel):
    """Raw account attributes; target, IDs, and engineered fields are forbidden."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    gender: Literal["Female", "Male"]
    SeniorCitizen: Literal[0, 1]
    Partner: YesNo
    Dependents: YesNo
    tenure: int = Field(ge=0, le=72, strict=True)
    PhoneService: YesNo
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: Addon
    OnlineBackup: Addon
    DeviceProtection: Addon
    TechSupport: Addon
    StreamingTV: Addon
    StreamingMovies: Addon
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: YesNo
    PaymentMethod: Literal["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]
    MonthlyCharges: float = Field(ge=0, le=10000, strict=True)
    TotalCharges: float | None = Field(ge=0, le=1000000, strict=True)

    @model_validator(mode="after")
    def consistent_services(self):
        if (self.PhoneService == "No") != (self.MultipleLines == "No phone service"):
            raise ValueError("Multiple lines must agree with phone service availability.")
        for field in ("OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"):
            if (self.InternetService == "No") != (getattr(self, field) == "No internet service"):
                raise ValueError("Internet add-ons must agree with internet service availability.")
        return self


def read_json(name):
    return json.loads((ROOT / "reports" / name).read_text(encoding="utf-8"))


def records(frame):
    # pandas converts numpy scalars and missing values into JSON-safe values.
    return json.loads(frame.to_json(orient="records"))


def load_artifacts():
    settings = read_json("final_model.json")
    comparison = pd.read_csv(ROOT / "reports/final_model_comparison.csv")
    selected = comparison.loc[
        comparison["model"].eq(settings["selected_model"])
        & comparison["policy"].eq("Validation cost")
    ]
    if len(selected) != 1 or selected.iloc[0]["threshold"] != settings["selected_threshold"]:
        raise ValueError("Missing or inconsistent selected policy in model comparison")
    for relative, expected in settings["artifact_sha256"].items():
        if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Artifact fingerprint mismatch: {relative}")
    model = joblib.load(ROOT / "models" / settings["selected_model_file"])
    data = pd.read_csv(ROOT / "data/processed/customer_features.csv")
    test = data.loc[data.split.eq("test")].copy()
    test["score"] = model.predict_proba(test[PREDICTOR_COLUMNS])[:, 1]
    queue = test.loc[test.score.ge(settings["selected_threshold"])].sort_values(
        ["score", "customerID"], ascending=[False, True]
    )
    payload = {
        "settings": settings,
        "population": records(data[["Contract", "InternetService", "tenure", "tenure_bucket", "PaymentMethod", "MonthlyCharges", "Churn"]]),
        "comparison": records(comparison),
        "importance": records(pd.read_csv(ROOT / "reports/shap_feature_importance.csv")),
        "explanations": read_json("shap_explanations.json"),
        "experiment": read_json("simulated_ab_analysis.json"),
        "arms": records(pd.read_csv(ROOT / "reports/simulated_ab_arms.csv")),
        "queue": records(queue[["customerID", "score", "Contract", "tenure", "InternetService", "MonthlyCharges"]]),
    }
    return model, payload


@asynccontextmanager
async def lifespan(app):
    try:
        app.state.model, app.state.dashboard = load_artifacts()
        app.state.ready = True
    except (OSError, ValueError, KeyError) as error:
        # Keep the interface available to explain how to recover missing outputs.
        import logging
        logging.getLogger(__name__).exception("Unable to load dashboard artifacts: %s", error)
        app.state.ready = False
    yield


app = FastAPI(title="Telco retention API", version="1.0.0", lifespan=lifespan)


def require_ready(request):
    if not getattr(request.app.state, "ready", False):
        raise HTTPException(503, "Model outputs are missing or inconsistent. Run python -m src.pipeline, then restart the server.")


@app.get("/api/health")
def health(request: Request):
    require_ready(request)
    return {"status": "ready", "model": request.app.state.dashboard["settings"]["selected_model"]}


@app.get("/api/dashboard")
def dashboard(request: Request):
    require_ready(request)
    return request.app.state.dashboard


@app.post("/api/predict")
def predict(customer: Customer, request: Request):
    require_ready(request)
    row = engineer_customer({"customerID": "manual", **customer.model_dump()})
    score = float(request.app.state.model.predict_proba(row[PREDICTOR_COLUMNS])[0, 1])
    threshold = request.app.state.dashboard["settings"]["selected_threshold"]
    return {"score": score, "threshold": threshold, "flagged": score >= threshold,
            "features": records(row[["tenure_bucket", "num_subscribed_services", "avg_monthly_spend", "monthly_to_average_ratio", "has_support_services", "contract_risk"]])[0]}


@app.get("/api/figures/{name}")
def figure(name: str):
    allowed = {"07_shap_summary.png"}
    try:
        allowed.update(f"07_customer_{case['customerID']}.png" for case in read_json("shap_explanations.json")["cases"])
    except OSError:
        pass
    if name not in allowed or not (ROOT / "reports/figures" / name).is_file():
        raise HTTPException(404, "Explanation image is unavailable.")
    return FileResponse(ROOT / "reports/figures" / name)


DIST = ROOT / "frontend/dist"
if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
else:
    @app.get("/")
    def missing_frontend():
        raise HTTPException(503, "Build the frontend with npm ci and npm run build inside frontend/, then restart the server.")
