"""Local dashboard for historical Telco analysis and model demonstrations."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.features import engineer_customer
from src.train import PREDICTOR_COLUMNS
from app.ui import apply_style, header, metrics, note

st.set_page_config(page_title="Telco retention", layout="wide")
apply_style()

REQUIRED = [
    "data/processed/customer_features.csv", "reports/final_model.json",
    "reports/final_model_comparison.csv", "reports/shap_feature_importance.csv",
    "reports/shap_explanations.json", "reports/customer_explanations.csv",
    "models/final_model.joblib",
]
missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
if missing:
    st.error("Required project outputs are missing. Run feature preparation, calibration, and explanations, then reload.")
    st.code("\n".join(missing))
    st.stop()


@st.cache_data
def load_csv(path, modified):
    return pd.read_csv(path)


def read_table(relative):
    path = ROOT / relative
    return load_csv(str(path), path.stat().st_mtime_ns)


@st.cache_resource
def load_model(path, modified):
    return joblib.load(path)


def style_chart(fig, height=410):
    fig.update_layout(
        template="plotly_white", height=height,
        font=dict(family="Manrope, Segoe UI, sans-serif", color="#526670", size=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=25, t=20, b=35),
    )
    fig.update_xaxes(gridcolor="#e5ecee", zeroline=False)
    fig.update_yaxes(gridcolor="#e5ecee", zeroline=False)
    return fig


settings = json.loads((ROOT / "reports/final_model.json").read_text())
model_path = ROOT / "models" / settings["selected_model_file"]
model = load_model(str(model_path), model_path.stat().st_mtime_ns)
threshold = settings["selected_threshold"]
data = read_table("data/processed/customer_features.csv")
with st.sidebar:
    st.markdown('<div class="brand">Telco retention</div><div class="brand-detail">Customer intelligence workspace</div>', unsafe_allow_html=True)
    page = st.radio("Explore", [
        "Segments", "Model performance", "Churn drivers", "Score a customer", "At-risk customers",
    ])
    st.divider()
    st.markdown(f'<div class="sidebar-policy">Decision policy<strong>{settings["selected_model"]}</strong>Review threshold · {threshold:.0%}<br><br>IBM Telco Customer Churn<br>Portfolio research project</div>', unsafe_allow_html=True)

page_info = {
    "Segments": ("Customer overview", "Explore where churn is concentrated and compare the customers behind each segment."),
    "Model performance": ("Model performance", "Understand the trade-off between finding churners and unnecessary outreach."),
    "Churn drivers": ("What drives churn scores", "Explore the signals behind the model, then inspect an individual customer explanation."),
    "Score a customer": ("Score a customer", "Enter account details to calculate a calibrated churn score and review recommendation."),
    "At-risk customers": ("Customer review queue", "Prioritize historical accounts by model score and export a focused review list."),
}
header(*page_info[page])

if page == "Segments":
    st.caption("Full historical dataset · filters update the overview, charts, and segment table.")
    left, middle, right = st.columns(3)
    contracts = left.multiselect("Contract", sorted(data.Contract.unique()),
                                default=sorted(data.Contract.unique()))
    internet = middle.multiselect("Internet service", sorted(data.InternetService.unique()),
                                  default=sorted(data.InternetService.unique()))
    tenure = right.slider("Tenure in months", 0, int(data.tenure.max()), (0, int(data.tenure.max())))
    selected = data.loc[data.Contract.isin(contracts) & data.InternetService.isin(internet)
                        & data.tenure.between(*tenure)].copy()
    if selected.empty:
        st.info("No customers match these filters. Select a contract and internet service or widen tenure.")
    else:
        count = selected.Churn.eq("Yes").sum()
        metrics([
            ("Customers", f"{len(selected):,}", "In the selected population"),
            ("Historical churn", f"{count / len(selected):.1%}", f"{count:,} recorded churners"),
            ("Average tenure", f"{selected.tenure.mean():.1f} mo", "Length of customer relationship"),
            ("Monthly charges", f"${selected.MonthlyCharges.mean():.2f}", "Average per customer"),
        ])
        st.header("Churn by customer segment")
        field = st.selectbox("Group churn by", ["Contract", "tenure_bucket", "PaymentMethod", "InternetService"],
                             format_func=lambda value: {"tenure_bucket": "Tenure bucket",
                             "PaymentMethod": "Payment method", "InternetService": "Internet service"}.get(value, value))
        groups = selected.assign(churned=selected.Churn.eq("Yes")).groupby(field).agg(
            Customers=("customerID", "size"), Churned=("churned", "sum"),
        )
        groups["Churn rate"] = groups.Churned / groups.Customers
        groups = groups.sort_values("Churn rate", ascending=False).reset_index()
        fig = px.bar(groups, y=field, x="Churn rate", orientation="h", text_auto=".1%",
                     hover_data=["Customers", "Churned"], color_discrete_sequence=["#176C70"])
        fig.update_xaxes(tickformat=".0%", range=[0, min(1, max(.2, groups['Churn rate'].max() * 1.3))], title_text="Historical churn rate")
        fig.update_yaxes(title_text=None, autorange="reversed")
        fig.update_traces(textposition="outside", cliponaxis=False)
        chart, context = st.columns([2, 1], gap="large")
        with chart:
            st.plotly_chart(style_chart(fig, 330), width="stretch")
        with context:
            st.header("Customer outcomes")
            donut = go.Figure(go.Pie(labels=["Churned", "Stayed"], values=[int(count), len(selected)-int(count)],
                                    hole=.72, marker_colors=["#176C70", "#dce6e8"], sort=False,
                                    textinfo="none", hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>"))
            donut.update_layout(annotations=[dict(text=f"{count / len(selected):.1%}", x=.5,y=.5,showarrow=False,font_size=27)],
                                legend=dict(orientation="h",y=-.05,x=.5,xanchor="center"))
            st.plotly_chart(style_chart(donut, 270), width="stretch")
        st.header("Segment detail")
        st.dataframe(groups, hide_index=True, width="stretch",
                     column_config={"Churn rate": st.column_config.NumberColumn(format="percent")})

elif page == "Model performance":
    st.caption("Retrospective results on 1,409 test customers previously inspected during development. Thresholds use validation data.")
    comparison = read_table("reports/final_model_comparison.csv")
    selected = comparison.loc[comparison.model.eq(settings["selected_model"])
                              & comparison.policy.eq("Validation cost")].iloc[0]
    metrics([
        ("ROC-AUC", f"{selected.roc_auc:.3f}", "Ranking across all thresholds"),
        ("Recall", f"{selected.recall:.1%}", f"{int(selected.tp)} of {int(selected.tp + selected.fn)} churners found"),
        ("Precision", f"{selected.precision:.1%}", "Churners among flagged accounts"),
        ("Brier score", f"{selected.brier_score:.3f}", "Probability error · lower is better"),
    ])
    note("Current decision policy", f"{settings['selected_model']} · {threshold:.0%} review threshold. The model family and threshold use validation cost; calibration uses validation Brier score. Fresh-data confirmation is still required.")
    st.header("Compare models and thresholds")
    show = comparison[["model", "policy", "threshold", "roc_auc", "precision", "recall", "f1", "brier_score", "cost"]].copy()
    show.columns = ["Model", "Threshold policy", "Threshold", "ROC-AUC", "Precision", "Recall", "F1", "Brier score", "Error cost"]
    st.dataframe(show.round(4), hide_index=True, width="stretch", column_config={
        name: st.column_config.NumberColumn(format="percent")
        for name in ["Threshold", "Precision", "Recall"]
    })
    st.caption("Assumed error cost = 5 × missed churners + false alarms. Values are relative units.")
    st.header("Where the model gets it right — and wrong")
    matrix = [[int(selected.tn), int(selected.fp)], [int(selected.fn), int(selected.tp)]]
    fig = go.Figure(go.Heatmap(
        z=matrix, x=["Stayed", "Churned"], y=["Stayed", "Churned"], text=matrix, texttemplate="%{text}",
        colorscale=[[0, "#F0F5F5"], [1, "#176C70"]], showscale=False, xgap=4, ygap=4,
    ))
    fig.update_xaxes(title_text="Predicted outcome")
    fig.update_yaxes(title_text="Actual outcome", autorange="reversed")
    st.plotly_chart(style_chart(fig, 350), width="stretch")
    with st.expander("How to read the results"):
        st.write("ROC-AUC measures ranking across thresholds. Precision describes the share of flagged "
                 "customers who churned. Recall measures the share of churners found. F1 combines precision "
                 "and recall. Changing the threshold affects the last three metrics.")

elif page == "Churn drivers":
    st.caption(f"SHAP contributions for {settings['selected_model']} across 1,409 test customers.")
    importance = read_table("reports/shap_feature_importance.csv").head(12).sort_values("mean_absolute_shap")
    friendly = {"tenure":"Tenure", "InternetService":"Internet service", "contract_risk":"Month-to-month flag",
                "avg_monthly_spend":"Average monthly spend", "Contract":"Contract", "TotalCharges":"Total charges",
                "num_subscribed_services":"Subscribed services", "has_support_services":"Support services",
                "tenure_bucket":"Tenure group", "PaymentMethod":"Payment method", "PaperlessBilling":"Paperless billing", "MonthlyCharges":"Monthly charges"}
    importance["feature"] = importance.feature.map(lambda name: friendly.get(name, name))
    st.header("Most influential account attributes")
    fig = px.bar(importance, x="mean_absolute_shap", y="feature", orientation="h",
                 color_discrete_sequence=["#176C70"], text_auto=".3f")
    fig.update_xaxes(title_text="Mean absolute SHAP contribution in log-odds")
    fig.update_yaxes(title_text=None)
    st.plotly_chart(style_chart(fig, 470), width="stretch")
    st.write("Shorter tenure, fiber-optic service, and month-to-month contracts generally raise this model's "
             "scores. Related predictors share information, so individual contributions depend on the representation.")
    note("Explanation, not cause", "SHAP explains the model's predictions. A real experiment is needed to establish whether an offer changes retention.")
    st.header("Inside one customer's score")
    cases = json.loads((ROOT / "reports/shap_explanations.json").read_text())["cases"]
    case_name = st.selectbox("Customer explanation", [item["case"] for item in cases])
    case = next(item for item in cases if item["case"] == case_name)
    st.write(f"Customer **{case['customerID']}** · score **{case['score']:.4f}** · "
             f"{'Flagged' if case['flagged'] else 'Below threshold'}")
    st.image(str(ROOT / f"reports/figures/07_customer_{case['customerID']}.png"), width="stretch")
    with st.expander("SHAP summary across customers"):
        st.image(str(ROOT / "reports/figures/07_shap_summary.png"), width="stretch")

elif page == "Score a customer":
    st.caption("Example inputs are prefilled. Edit the account details and calculate its model score.")
    with st.form("customer"):
        a, b, c = st.columns(3)
        with a:
            st.header("Account")
            gender = st.selectbox("Gender", ["Female", "Male"])
            senior = st.checkbox("Senior citizen")
            partner = st.checkbox("Has a partner")
            dependents = st.checkbox("Has dependents")
            tenure = st.number_input("Tenure in months", min_value=0, max_value=72, value=3, step=1)
            contract = st.selectbox("Contract", ["Month-to-month", "One year", "Two year"])
        with b:
            st.header("Billing")
            monthly = st.number_input("Monthly charges", min_value=0.0, value=94.60, step=1.0)
            total = st.number_input("Total charges", min_value=0.0, value=279.55, step=10.0)
            missing_total = st.checkbox("Total charges are unknown")
            payment = st.selectbox("Payment method", ["Electronic check", "Mailed check",
                                   "Bank transfer (automatic)", "Credit card (automatic)"])
            paperless = st.checkbox("Paperless billing", value=True)
        with c:
            st.header("Services")
            phone = st.checkbox("Phone service", value=True)
            lines = st.checkbox("Multiple lines")
            internet = st.selectbox("Internet service", ["Fiber optic", "DSL", "No"])
            addons = {}
            for field, label in [
                ("OnlineSecurity", "Online security"), ("OnlineBackup", "Online backup"),
                ("DeviceProtection", "Device protection"), ("TechSupport", "Tech support"),
                ("StreamingTV", "Streaming TV"), ("StreamingMovies", "Streaming movies"),
            ]:
                addons[field] = st.checkbox(label)
        st.caption("Extra lines require phone service. Internet add-ons are recorded as unavailable when internet is No.")
        submitted = st.form_submit_button("Calculate churn score", type="primary")
    if submitted:
        yes_no = lambda value: "Yes" if value else "No"
        raw = {
            "customerID": "manual", "gender": gender, "SeniorCitizen": int(senior),
            "Partner": yes_no(partner), "Dependents": yes_no(dependents), "tenure": tenure,
            "PhoneService": yes_no(phone), "MultipleLines": yes_no(lines) if phone else "No phone service",
            "InternetService": internet, "Contract": contract, "PaperlessBilling": yes_no(paperless),
            "PaymentMethod": payment, "MonthlyCharges": monthly,
            "TotalCharges": None if missing_total else total,
            **{field: yes_no(value) if internet != "No" else "No internet service"
               for field, value in addons.items()},
        }
        row = engineer_customer(raw)
        score = float(model.predict_proba(row[PREDICTOR_COLUMNS])[:, 1][0])
        outcome = "Flagged for review" if score >= threshold else "Below the review threshold"
        note(outcome, f"Calibrated churn score: {score:.1%}. The review threshold is {threshold:.0%}. This is a model estimate, not a confirmed future outcome.")
        st.caption("This estimate uses the final probability representation. Reliability on future customers needs fresh-data validation.")
        with st.expander("Derived account features"):
            st.dataframe(row[["tenure_bucket", "num_subscribed_services", "avg_monthly_spend",
                              "monthly_to_average_ratio", "has_support_services", "contract_risk"]],
                         hide_index=True, width="stretch")

else:
    st.caption("Scores for the 1,409 historical test customers. This is a demonstration review list.")
    test = data.loc[data["split"].eq("test")].copy()
    test["Model score"] = model.predict_proba(test[PREDICTOR_COLUMNS])[:, 1]
    flagged = test.loc[test["Model score"].ge(threshold)].sort_values(
        ["Model score", "customerID"], ascending=[False, True]
    )
    metrics([
        ("Review candidates", f"{len(flagged):,}", "Before contract filters"),
        ("Review threshold", f"{threshold:.0%}", "Selected using validation costs"),
        ("Test customers", f"{len(test):,}", "Historical demonstration cohort"),
        ("Highest score", f"{test['Model score'].max():.1%}", "Estimated churn probability"),
    ])
    contract_filter = st.multiselect("Contracts in the review list", sorted(test.Contract.unique()),
                                     default=sorted(test.Contract.unique()))
    flagged = flagged.loc[flagged.Contract.isin(contract_filter)]
    limit = st.selectbox("Customers to show", [25, 50, 100, "All"])
    if flagged.empty:
        st.info("No flagged customers match these contracts. Select another contract.")
    else:
        st.write(f"**{len(flagged):,} flagged customers** match these contracts at threshold **{threshold:.2f}**.")
        columns = ["customerID", "Model score", "Contract", "tenure", "InternetService", "MonthlyCharges"]
        review = flagged[columns] if limit == "All" else flagged[columns].head(limit)
        st.dataframe(review, hide_index=True, width="stretch",
                     column_config={"Model score": st.column_config.ProgressColumn(format="percent", min_value=0,max_value=1),
                                    "customerID":"Customer", "tenure":"Tenure (months)", "InternetService":"Internet service",
                                    "MonthlyCharges":st.column_config.NumberColumn("Monthly charges",format="$%.2f")})
        st.download_button("Download displayed customers", review.to_csv(index=False).encode("utf-8"),
                           file_name="historical_customer_review.csv", mime="text/csv")
    st.caption("A live retention workflow would use eligible active customers and attributes recorded before outreach.")
