export type Population = {
  Contract: string;
  InternetService: string;
  tenure: number;
  tenure_bucket: string;
  PaymentMethod: string;
  MonthlyCharges: number;
  Churn: string;
};
export type Candidate = {
  customerID: string;
  score: number;
  Contract: string;
  tenure: number;
  InternetService: string;
  MonthlyCharges: number;
};
export type Comparison = {
  model: string;
  policy: string;
  threshold: number;
  roc_auc: number;
  precision: number;
  recall: number;
  f1: number;
  brier_score: number;
  cost: number;
  tn: number;
  fp: number;
  fn: number;
  tp: number;
};
export type Explanation = {
  case: string;
  customerID: string;
  score: number;
  flagged: boolean;
  top_increases: Record<string, number>;
  top_decreases: Record<string, number>;
};
export type Dashboard = {
  settings: {
    selected_model: string;
    selected_threshold: number;
    test_customers: number;
    test_usage: string;
  };
  population?: Population[];
  groups?: (Omit<Population, "Churn" | "MonthlyCharges"> & {
    count: number;
    departed: number;
    charges: number;
  })[];
  queue: Candidate[];
  comparison: Comparison[];
  importance: { feature: string; mean_absolute_shap: number }[];
  explanations: { cases: Explanation[] };
  experiment: {
    p_value: number;
    difference_treatment_minus_control: number;
    difference_ci_lower: number;
    difference_ci_upper: number;
    required_per_arm: number;
    required_total: number;
    power_at_available_sample: number;
    assumed_control_churn: number;
    assumed_treatment_churn: number;
    assumed_relative_reduction: number;
    assumed_horizon_days: number;
  };
  arms: {
    arm: string;
    customers: number;
    churned: number;
    churn_rate: number;
  }[];
};
export const percent = (n: number, digits = 1) =>
  new Intl.NumberFormat("en-US", {
    style: "percent",
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  }).format(n);
export const number = (n: number) => new Intl.NumberFormat("en-US").format(n);
export const friendly = (value: string) =>
  ({
    tenure: "Tenure",
    InternetService: "Internet service",
    contract_risk: "Month-to-month flag",
    avg_monthly_spend: "Average monthly spend",
    Contract: "Contract",
    TotalCharges: "Total charges",
    num_subscribed_services: "Subscribed services",
    has_support_services: "Support services",
    tenure_bucket: "Tenure group",
    PaymentMethod: "Payment method",
    PaperlessBilling: "Paperless billing",
    MonthlyCharges: "Monthly charges",
  })[value] ?? value;
