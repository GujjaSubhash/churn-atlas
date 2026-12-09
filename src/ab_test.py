"""Simulate a retention experiment on historically scored customer records."""

import json
import math

import joblib
import numpy as np
import pandas as pd
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (
    confint_proportions_2indep, proportion_confint, proportion_effectsize, proportions_ztest,
)

from src.data_prep import ROOT
from src.train import SEED, load_modeling_data

CONTROL_CHURN = 0.40
RELATIVE_REDUCTION = 0.20
ALPHA = 0.05
TARGET_POWER = 0.80


def run_simulation():
    settings = json.loads((ROOT / "reports/final_model.json").read_text())
    model = joblib.load(ROOT / "models" / settings["selected_model_file"])
    _, x_test, _, _ = load_modeling_data()
    scores = pd.Series(model.predict_proba(x_test)[:, 1], index=x_test.index, name="model_score")
    experiment = scores.loc[scores.ge(settings["selected_threshold"])].sort_index().to_frame()
    if len(experiment) < 4:
        raise ValueError("At least four flagged customer records are needed.")
    allocation_seed, outcome_seed = np.random.SeedSequence(SEED).spawn(2)
    allocation_rng = np.random.default_rng(allocation_seed)
    outcome_rng = np.random.default_rng(outcome_seed)
    n_control = len(experiment) // 2
    arms = np.array(["Control"] * n_control + ["Treatment"] * (len(experiment) - n_control))
    experiment["arm"] = allocation_rng.permutation(arms)
    treatment_churn = CONTROL_CHURN * (1 - RELATIVE_REDUCTION)
    experiment["assumed_churn_probability"] = np.where(
        experiment.arm.eq("Control"), CONTROL_CHURN, treatment_churn
    )
    experiment["simulated_churn"] = outcome_rng.binomial(
        1, experiment["assumed_churn_probability"].to_numpy()
    )
    experiment["simulated"] = True
    summary = experiment.groupby("arm")["simulated_churn"].agg(customers="size", churned="sum")
    summary["churn_rate"] = summary.churned / summary.customers
    low, high = proportion_confint(summary.churned, summary.customers, alpha=ALPHA, method="wilson")
    summary["ci_lower"], summary["ci_upper"] = low, high
    control, treatment = summary.loc["Control"], summary.loc["Treatment"]
    z_statistic, p_value = proportions_ztest(
        [treatment.churned, control.churned], [treatment.customers, control.customers],
        value=0, alternative="two-sided",
    )
    ci_low, ci_high = confint_proportions_2indep(
        treatment.churned, treatment.customers, control.churned, control.customers,
        compare="diff", method="newcomb", alpha=ALPHA,
    )
    power_model = NormalIndPower()
    planning = []
    for relative_effect in [0.10, RELATIVE_REDUCTION, 0.30]:
        assumed_treatment = CONTROL_CHURN * (1 - relative_effect)
        effect_size = float(proportion_effectsize(CONTROL_CHURN, assumed_treatment))
        required = math.ceil(power_model.solve_power(
            effect_size=effect_size, alpha=ALPHA, power=TARGET_POWER, ratio=1,
            alternative="two-sided",
        ))
        available_power = power_model.power(
            effect_size=effect_size, nobs1=control.customers,
            ratio=treatment.customers / control.customers,
            alpha=ALPHA, alternative="two-sided",
        )
        planning.append({
            "assumed_relative_reduction": relative_effect,
            "assumed_control_rate": CONTROL_CHURN, "assumed_treatment_rate": assumed_treatment,
            "cohens_h": effect_size, "required_per_arm": required,
            "required_total": 2 * required, "power_at_available_sample": float(available_power),
        })
    planning = pd.DataFrame(planning)
    primary_plan = planning.loc[planning.assumed_relative_reduction.eq(RELATIVE_REDUCTION)].iloc[0]
    report = {
        "simulated": True, "seed": SEED, "assumed_horizon_days": 90,
        "model": settings["selected_model"], "risk_threshold": settings["selected_threshold"],
        "eligible_historical_records": len(experiment),
        "assumed_control_churn": CONTROL_CHURN, "assumed_treatment_churn": treatment_churn,
        "assumed_relative_reduction": RELATIVE_REDUCTION, "alpha": ALPHA,
        "test": "Two-sided pooled two-proportion z-test",
        "z_statistic": float(z_statistic), "p_value": float(p_value),
        "difference_treatment_minus_control": float(treatment.churn_rate - control.churn_rate),
        "difference_ci_method": "Newcombe 95% confidence interval",
        "difference_ci_lower": float(ci_low), "difference_ci_upper": float(ci_high),
        "observed_relative_reduction": (
            float(1 - treatment.churn_rate / control.churn_rate) if control.churn_rate > 0 else None
        ),
        "target_power": TARGET_POWER, "required_per_arm": int(primary_plan.required_per_arm),
        "required_total": int(primary_plan.required_total),
        "power_at_available_sample": float(primary_plan.power_at_available_sample),
        "assumptions": "Independent Bernoulli outcomes, constant risk within each arm, complete follow-up, "
                       "no spillovers, fixed analysis after 90 days. Historical Churn labels are unused.",
    }
    experiment.to_csv(ROOT / "data/processed/simulated_experiment.csv")
    summary.to_csv(ROOT / "reports/simulated_ab_arms.csv")
    planning.to_csv(ROOT / "reports/simulated_ab_power.csv", index=False)
    (ROOT / "reports/simulated_ab_analysis.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print("SIMULATED RETENTION EXPERIMENT")
    print(summary.round(4).to_string())
    print(json.dumps(report, indent=2))
    return experiment, summary, planning, report


if __name__ == "__main__":
    run_simulation()
